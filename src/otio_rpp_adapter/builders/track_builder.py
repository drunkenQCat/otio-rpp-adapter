"""
Track building utilities for the RPP adapter.

This module handles the conversion of RPP TRACK elements to
OTIO Track objects.
"""

from dataclasses import replace
import math
from typing import List, Tuple

import opentimelineio as otio
from otio_rpp_adapter._tree import Element

from otio_rpp_adapter.config import DEFAULTS
from otio_rpp_adapter.builders.clip_builder import create_clip, create_gap
from otio_rpp_adapter.builders.crossfade import (
    detect_transitions,
    has_crossfade,
    insert_transitions_into_track,
)
from otio_rpp_adapter.diagnostics import location_for, warn_loss
from otio_rpp_adapter.effects import create_track_metadata
from otio_rpp_adapter.models import FadeData, ItemData
from otio_rpp_adapter.utils import find_all, get_element, get_value, to_float, to_str

_TIMING_TOLERANCE = 1e-9


def _determine_track_kind(track_element: Element) -> str:
    """
    Determine if a track is Video or Audio based on its items.

    Video takes priority over Audio if both are present.

    Args:
        track_element: The TRACK element.

    Returns:
        "Video" or "Audio".
    """
    from otio_rpp_adapter.parsers import parse_source_element

    items = find_all(track_element, "ITEM")

    has_video = False
    has_audio = False

    for item in items:
        source_element = find_all(item, "SOURCE")
        if source_element:
            source_info = parse_source_element(source_element[0])
            if source_info.is_video:
                has_video = True
            elif source_info.is_audio:
                has_audio = True

    # Video takes priority
    if has_video:
        return DEFAULTS.TRACK_KIND_VIDEO
    elif has_audio:
        return DEFAULTS.TRACK_KIND_AUDIO

    # Default to Video if unknown
    return DEFAULTS.TRACK_KIND_VIDEO


def _build_track_with_gaps(
    track: otio.core.Track,
    item_data: List[Tuple[float, float, otio.schema.Clip]],
    frame_rate: float,
) -> None:
    """
    Build a track by adding items with gaps between them.

    Args:
        track: The track to build.
        item_data: List of (position, length, clip) tuples.
        frame_rate: The project frame rate.
    """
    current_time = 0.0

    for position, length, clip in item_data:
        # Add gap if there's space before this item
        if position > current_time + _TIMING_TOLERANCE:
            gap_duration = position - current_time
            gap = create_gap(gap_duration, frame_rate)
            track.append(gap)

        # Add the clip
        track.append(clip)
        current_time = position + length


def _manual_fade(fade: FadeData, duration: float) -> FadeData:
    return replace(
        fade, enabled=duration > 0, fade_length=duration,
        original_fade_length=duration, crossfade_length=0, is_crossfade=False,
        preset=fade.original_fade_preset if fade.is_crossfade else fade.preset,
    )


def _keep_visible_items(items: List[Tuple[int, ItemData]], location: str) -> List[ItemData]:
    """Resolve ordinary overlaps before assigning OTIO transition indices."""
    visible = []
    unpaired_out = set()
    crossfade_end = 0.0
    for index, item in items:
        if visible:
            previous = visible[-1]
            boundary = previous.position + previous.length
            overlap = boundary - item.position
            if overlap > _TIMING_TOLERANCE:
                end = item.position + item.length
                paired_fades = has_crossfade(previous, item)
                if (
                    paired_fades
                    and item.position >= max(previous.position, crossfade_end)
                    and end >= boundary
                ):
                    # Leave this pair intact for transition detection. Another
                    # dissolve cannot begin inside the same physical overlap.
                    crossfade_end = boundary
                    unpaired_out.discard(len(visible) - 1)
                    visible.append(item)
                    continue
                if paired_fades:
                    unpaired_out.add(len(visible) - 1)

                item_location = location_for(location, "ITEM", index, item.name)
                if end <= boundary + _TIMING_TOLERANCE:
                    if location:
                        warn_loss(item_location, "omitted because earlier ITEMs cover its entire span")
                    continue
                if location:
                    warn_loss(item_location, f"cropped {overlap:g}s covered by earlier ITEMs; kept tail to {end:g}s")
                item.position = boundary
                item.length = end - boundary
                item.source_offset += overlap
                if item.fade_in and item.fade_in.enabled:
                    fade = item.fade_in
                    # The hidden part of the incoming fade has already elapsed.
                    item.fade_in = _manual_fade(fade, max(0, min(item.length, fade.original_fade_length - overlap)))
                fade = item.fade_out
                if fade and fade.enabled and not fade.is_crossfade and fade.fade_length > item.length:
                    item.fade_out = _manual_fade(fade, item.length)
        crossfade_end = 0.0
        visible.append(item)
    for index in unpaired_out:
        item = visible[index]
        fade = item.fade_out
        item.fade_out = _manual_fade(fade, min(fade.original_fade_length, item.length))
    return visible


def convert_track(
    track_element: Element,
    frame_rate: float,
    is_audio_track: bool = False,
    location: str = "",
) -> otio.core.Track:
    """
    Convert an RPP TRACK element to an OTIO Track.

    Args:
        track_element: The TRACK element from the RPP file.
        frame_rate: The project frame rate.
        is_audio_track: Whether to create an audio track.

    Returns:
        An OTIO Track object, or None if conversion fails.
    """
    # Get track name
    track_name = to_str(
        get_value(track_element, "NAME"),
        DEFAULTS.NAME,
    )

    # Get track UUID from the TRACK element attribute
    track_uuid = track_element.attrib[0] if track_element.attrib else ""

    # Determine track kind (Video or Audio) based on content
    if is_audio_track:
        track_kind = DEFAULTS.TRACK_KIND_AUDIO
    else:
        track_kind = _determine_track_kind(track_element)

    # Create the track
    track = otio.core.Track(name=track_name, kind=track_kind)
    track.enabled = to_float(get_value(track_element, "MUTESOLO"), 0.0) == 0

    # Set metadata - Resolve_OTIO must be preserved
    track.metadata.update(create_track_metadata())

    # Add RPP-specific data to RPP_OTIO namespace
    track.metadata["RPP_OTIO"] = {
        "TrackUUID": track_uuid,
        "OriginalName": track_name,
        "Kind": track_kind,
    }

    # Process all items in the track
    items = find_all(track_element, "ITEM")

    # Parse all items into ItemData objects
    from otio_rpp_adapter.parsers.item_parser import parse_item_data

    ordered_items = sorted(
        ((index, parse_item_data(item)) for index, item in enumerate(items) if isinstance(item, Element)),
        key=lambda entry: entry[1].position,
    )
    item_data_list = _keep_visible_items(ordered_items, location)

    # Detect crossfades and adjust clip source_ranges
    transitions = detect_transitions(item_data_list, frame_rate, location)

    # Adjust clip durations for crossfades
    # For each crossfade, both clips lose half the transition duration
    for transition in transitions:
        if (
            transition.transition_type == "crossfade"
            and transition.next_clip_index is not None
        ):
            # Half the transition duration in seconds
            half_transition_seconds = transition.duration_seconds / 2

            # Clip A (fade out): reduce duration, keep start_time
            clip_a = item_data_list[transition.clip_index]
            clip_a.length = clip_a.length - half_transition_seconds

            # Clip B (fade in): reduce duration, adjust start_time
            # source_out = source_offset + length (before adjustment)
            # After: source_offset_new = source_offset + half_transition
            clip_b = item_data_list[transition.next_clip_index]
            clip_b.length = clip_b.length - half_transition_seconds
            clip_b.position += half_transition_seconds
            # Adjust source_offset to shift the source out point
            clip_b.source_offset += half_transition_seconds

    # Convert all items to Clips
    clip_data_list: List[Tuple[float, float, otio.schema.Clip]] = []
    for item_data in item_data_list:
        position = item_data.position
        length = item_data.length
        clip = create_clip(item_data, frame_rate, is_audio_track)
        if clip is not None:
            clip_data_list.append((position, length, clip))

    # Build the track with gaps between items
    _build_track_with_gaps(track, clip_data_list, frame_rate)
    extension = get_element(track_element, "EXT")
    if isinstance(extension, Element):
        end = to_float(get_value(extension, "OTIO_RPP_ADAPTER_END"))
        current_end = track.duration().to_seconds()
        if math.isfinite(end) and end > current_end + 1e-9:
            track.append(create_gap(end - current_end, frame_rate))

    # Insert transitions into the track
    insert_transitions_into_track(track, item_data_list, transitions, frame_rate)

    return track
