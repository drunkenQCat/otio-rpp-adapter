"""
Builders for creating OTIO objects from RPP data.

This package contains functions for building OTIO Clip, Track, and Timeline objects.
"""

from otio_rpp_adapter.builders.clip_builder import create_gap, create_clip
from otio_rpp_adapter.builders.track_builder import convert_track
from otio_rpp_adapter.builders.timeline_builder import (
    create_timeline_from_project,
    get_frame_rate,
)
from otio_rpp_adapter.builders import crossfade

__all__ = [
    "create_gap",
    "create_clip",
    "convert_track",
    "create_timeline_from_project",
    "get_frame_rate",
    "crossfade",
]
