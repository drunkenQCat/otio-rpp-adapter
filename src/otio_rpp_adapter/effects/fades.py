"""
[Deprecated] Fade effect handling for Resolve compatibility.
"""

from typing import Any, Dict, Optional

import opentimelineio as otio

from otio_rpp_adapter.effects.constants import FADE_SHAPE_MAP
from otio_rpp_adapter.models import FadeData


def update_video_faders_for_fade(
    effect: otio.schema.Effect,
    fade_type: str,
    fade_data: FadeData,
) -> None:
    """
    Update Video Faders effect with fade parameters.

    Args:
        effect: The Video Faders effect to update.
        fade_type: "in" or "out".
        fade_data: FadeData with fade parameters from RPP.
    """
    if not fade_data or not fade_data.enabled:
        return

    # Use preset as shape
    shape = fade_data.preset

    # Use crossfade_length (if crossfade state) or original_fade_length (fallback)
    fade_length = fade_data.fade_length

    # Store fade parameters in the effect metadata
    # Resolve expects these fields in the Resolve_OTIO namespace
    resolve_metadata = effect.metadata.setdefault("Resolve_OTIO", {})  # type: ignore[assignment]
    if fade_type == "in":
        resolve_metadata["FadeInDuration"] = fade_length  # type: ignore[index]
        resolve_metadata["FadeInShape"] = _map_fade_shape(shape)  # type: ignore[index]
        resolve_metadata["FadeInEnabled"] = True  # type: ignore[index]
    else:
        resolve_metadata["FadeOutDuration"] = fade_length  # type: ignore[index]
        resolve_metadata["FadeOutShape"] = _map_fade_shape(shape)  # type: ignore[index]
        resolve_metadata["FadeOutEnabled"] = True


def _map_fade_shape(rpp_shape: int) -> str:
    """
    Map RPP fade shape to Resolve fade shape name.

    RPP shapes:
    - 0 = Linear
    - 1 = S-Curve
    - 2 = Exponential
    - 3 = Logarithmic
    - 4 = Inverted S-Curve
    - 5 = Fast In
    - 6 = Fast Out

    Resolve shapes:
    - Linear
    - S-Curve
    - Exponential

    Args:
        rpp_shape: The RPP fade shape index.

    Returns:
        The Resolve fade shape name.
    """
    return FADE_SHAPE_MAP.get(rpp_shape, "Linear")


def apply_fades_to_clip(
    clip: otio.schema.Clip,
    fade_in: Optional[FadeData] = None,
    fade_out: Optional[FadeData] = None,
) -> None:
    """
    Apply fade parameters to a clip's Video Faders effect.

    Args:
        clip: The clip to update.
        fade_in: Fade-in parameters from RPP.
        fade_out: Fade-out parameters from RPP.
    """
    # Find the Video Faders effect
    for effect in clip.effects:
        effect_name = effect.metadata.get("Resolve_OTIO", {}).get("Effect Name")
        if effect_name == "Video Faders":
            if fade_in:
                update_video_faders_for_fade(effect, "in", fade_in)
            if fade_out:
                update_video_faders_for_fade(effect, "out", fade_out)
            break
