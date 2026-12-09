"""
Track building utilities for the RPP adapter.

This module handles the conversion of RPP TRACK elements to
OTIO Track objects.
"""

import math
from typing import List, Tuple

import opentimelineio as otio
from otio_rpp_adapter._tree import Element

from otio_rpp_adapter.config import DEFAULTS
from otio_rpp_adapter.builders.clip_builder import create_clip, create_gap
from otio_rpp_adapter.effects import create_track_metadata
from otio_rpp_adapter.utils import find_all, get_element, get_value, to_float, to_str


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
    location: str = "",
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
        if position > current_time + 1e-9:
            gap_duration = position - current_time
            gap = create_gap(gap_duration, frame_rate)
            track.append(gap)
        elif location and position < current_time - 1e-9:
            raise ValueError(
                f"{location}: ITEM {clip.name!r} at {position:g}s overlaps an item "
                "without a representable crossfade"
            )

        # Add the clip
        track.append(clip)
        current_time = position + length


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

    item_data_list = sorted(
        (parse_item_data(item) for item in items if isinstance(item, Element)),
        key=lambda item: item.position,
    )

    # Detect crossfades and adjust clip source_ranges
    from otio_rpp_adapter.builders.crossfade import detect_transitions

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
            if location and min(clip_a.length, clip_b.length) <= 0:
                raise ValueError(f"{location}: crossfade consumes ITEM {clip_a.name!r} or {clip_b.name!r}")

    # Convert all items to Clips
    clip_data_list: List[Tuple[float, float, otio.schema.Clip]] = []
    for item_data in item_data_list:
        position = item_data.position
        length = item_data.length
        clip = create_clip(item_data, frame_rate, is_audio_track)
        if clip is not None:
            clip_data_list.append((position, length, clip))

    # Sort by position
    clip_data_list.sort(key=lambda x: x[0])

    # Build the track with gaps between items
    _build_track_with_gaps(track, clip_data_list, frame_rate, location)
    extension = get_element(track_element, "EXT")
    if isinstance(extension, Element):
        end = to_float(get_value(extension, "OTIO_RPP_ADAPTER_END"))
        current_end = track.duration().to_seconds()
        if math.isfinite(end) and end > current_end + 1e-9:
            track.append(create_gap(end - current_end, frame_rate))

    # Insert transitions into the track
    from otio_rpp_adapter.builders.crossfade import insert_transitions_into_track

    insert_transitions_into_track(track, item_data_list, transitions, frame_rate)

    return track
