"""
Clip and Gap building utilities for the RPP adapter.

This module handles the creation of OTIO Clip and Gap objects
from parsed RPP data.
"""

import opentimelineio as otio

from otio_rpp_adapter.models import ItemData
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

    # Calculate source_range duration
    # For crossfade regions, subtract fade length from duration
    duration = item_data.length
    
    # Subtract fade out length if present (for crossfade)
    if item_data.fade_out and item_data.fade_out.get("Enabled"):
        fade_out_len = item_data.fade_out.get("EndLen", 0)
        duration = duration - fade_out_len
    
    # Subtract fade in length if present (for crossfade)
    if item_data.fade_in and item_data.fade_in.get("Enabled"):
        fade_in_len = item_data.fade_in.get("StartLen", 0)
        duration = duration - fade_in_len
    
    # Ensure duration is not negative
    duration = max(0, duration)
    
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
    rpp_otio_metadata: dict = {
        "Position": item_data.position,
        "Length": item_data.length,
        "SourceType": item_data.source_type,
    }
    clip.metadata["RPP_OTIO"] = rpp_otio_metadata  # type: ignore[assignment]

    # Store fade information if available
    if item_data.fade_in:
        clip.metadata["RPP_OTIO"]["FadeIn"] = item_data.fade_in  # type: ignore[index]
    if item_data.fade_out:
        clip.metadata["RPP_OTIO"]["FadeOut"] = item_data.fade_out  # type: ignore[index]

    # Create standard Resolve effects
    effects_list = create_all_effects_for_clip(is_audio_track)
    for effect in effects_list:
        clip.effects.append(effect)

    # Apply fade parameters to Video Faders effect
    if item_data.fade_in or item_data.fade_out:
        apply_fades_to_clip(clip, item_data.fade_in, item_data.fade_out)

    return clip
