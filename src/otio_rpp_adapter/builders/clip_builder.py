"""
Clip and Gap building utilities for the RPP adapter.

This module handles the creation of OTIO Clip and Gap objects
from parsed RPP data.
"""

import opentimelineio as otio

from otio_rpp_adapter.models import ItemData, FadeData
from otio_rpp_adapter.effects import (
    create_clip_metadata,
    create_all_effects_for_clip,
    apply_fades_to_clip,
)


def create_gap(duration: float, frame_rate: float) -> otio.schema.Gap:
    """
    Create a Gap object with the specified duration.

    Args:
        duration: Duration in seconds.
        frame_rate: The project frame rate.

    Returns:
        An OTIO Gap object.
    """
    return otio.schema.Gap(
        source_range=otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, frame_rate),
            duration=otio.opentime.RationalTime(duration * frame_rate, frame_rate),
        )
    )


def _create_external_reference(
    target_url: str,
    duration: float,
    frame_rate: float,
) -> otio.schema.ExternalReference:
    """
    Create an ExternalReference for a clip.

    Args:
        target_url: The media file URL/path.
        duration: Available duration in seconds.
        frame_rate: The project frame rate.

    Returns:
        An OTIO ExternalReference object.
    """
    return otio.schema.ExternalReference(
        target_url=target_url,
        available_range=otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, frame_rate),
            duration=otio.opentime.RationalTime(duration * frame_rate, frame_rate),
        ),
    )


def create_clip(
    item_data: ItemData,
    frame_rate: float,
    is_audio_track: bool = False,
) -> otio.schema.Clip:
    """
    Create an OTIO Clip from parsed item data.

    Args:
        item_data: The parsed item data.
        frame_rate: The project frame rate.
        is_audio_track: Whether this clip is on an audio track.

    Returns:
        An OTIO Clip object.
    """
    clip = otio.schema.Clip(name=item_data.name)

    # Set source_range duration from item_data.length
    # Note: For crossfade clips, length has already been adjusted in track_builder
    duration = item_data.length

    # Set source_range (the portion of the media used)
    # start_time = SOFFS × frame_rate (source offset in frames)
    clip.source_range = otio.opentime.TimeRange(
        start_time=otio.opentime.RationalTime(
            item_data.source_offset * frame_rate, frame_rate
        ),
        duration=otio.opentime.RationalTime(duration * frame_rate, frame_rate),
    )

    # Set media reference
    if item_data.target_url:
        clip.media_reference = _create_external_reference(
            item_data.target_url,
            item_data.available_duration,
            frame_rate,
        )
    else:
        # No media reference - use MissingReference
        clip.media_reference = otio.schema.MissingReference()

    # Set metadata - Resolve_OTIO must be preserved
    clip.metadata.update(create_clip_metadata())

    # Add RPP-specific data to RPP_OTIO namespace
    clip.metadata["RPP_OTIO"] = {
        "Position": item_data.position,
        "Length": item_data.length,
        "SourceType": item_data.source_type,
    }

    # Store fade information if available (convert to dict for metadata)
    if item_data.fade_in:
        clip.metadata["RPP_OTIO"]["FadeIn"] = _fade_data_to_dict(item_data.fade_in)  # type: ignore[index]
    if item_data.fade_out:
        clip.metadata["RPP_OTIO"]["FadeOut"] = _fade_data_to_dict(item_data.fade_out)  # type: ignore[index]

    # Create standard Resolve effects
    effects_list = create_all_effects_for_clip(is_audio_track)
    for effect in effects_list:
        clip.effects.append(effect)

    if item_data.name == "Fade_in_out":
        __import__("ipdb").set_trace()
    # Apply fade parameters to Video Faders effect
    if item_data.fade_in or item_data.fade_out:
        apply_fades_to_clip(clip, item_data.fade_in, item_data.fade_out)

    return clip


def _fade_data_to_dict(fade_data: FadeData) -> dict:
    """Convert FadeData to dictionary for metadata storage."""
    return {
        "enabled": fade_data.enabled,
        "preset": fade_data.preset,
        "original_fade_length": fade_data.original_fade_length,
        "crossfade_length": fade_data.crossfade_length,
        "original_fade_preset": fade_data.original_fade_preset,
        "paired_item_preset": fade_data.paired_item_preset,
        "crossfade_curve": fade_data.crossfade_curve,
        "original_fade_curve": fade_data.original_fade_curve,
        "is_crossfade": fade_data.is_crossfade,
        "fade_length": fade_data.fade_length,
    }
