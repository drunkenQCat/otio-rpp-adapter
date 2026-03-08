"""
DaVinci Resolve OTIO Compatibility Layer.

This package provides factory functions for creating Resolve-compatible effects.
All Resolve_OTIO metadata must be preserved exactly as Resolve expects.

Reference: resolve_otio_compatibility.md
"""

from otio_rpp_adapter.effects.constants import (
    STANDARD_VIDEO_EFFECTS,
    FAIRLIGHT_AUDIO_EFFECTS,
    EQ_BAND_PARAMS,
)
from otio_rpp_adapter.effects.factories import (
    create_resolve_effect,
    create_fairlight_effect,
    create_fairlight_eq_band,
    create_standard_video_effects,
    create_fairlight_audio_effects,
    create_all_effects_for_clip,
)
from otio_rpp_adapter.effects.fades import (
    update_video_faders_for_fade,
    apply_fades_to_clip,
)
from otio_rpp_adapter.effects.metadata import (
    create_timeline_metadata,
    create_track_metadata,
    create_clip_metadata,
)

__all__ = [
    "STANDARD_VIDEO_EFFECTS",
    "FAIRLIGHT_AUDIO_EFFECTS",
    "EQ_BAND_PARAMS",
    "create_resolve_effect",
    "create_fairlight_effect",
    "create_fairlight_eq_band",
    "create_standard_video_effects",
    "create_fairlight_audio_effects",
    "create_all_effects_for_clip",
    "update_video_faders_for_fade",
    "apply_fades_to_clip",
    "create_timeline_metadata",
    "create_track_metadata",
    "create_clip_metadata",
]
