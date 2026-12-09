"""
Effect factory functions for creating Resolve-compatible effects.
"""

from typing import List

import opentimelineio as otio

from otio_rpp_adapter.effects.constants import (
    STANDARD_VIDEO_EFFECTS,
    FAIRLIGHT_AUDIO_EFFECTS,
    EQ_BAND_PARAMS,
)


def create_resolve_effect(
    effect_name: str,
    effect_type: int,
    chinese_name: str = "",
    enabled: bool = True,
) -> otio.schema.Effect:
    """
    Create a standard Resolve effect.

    Args:
        effect_name: Effect name in English.
        effect_type: Effect type ID.
        chinese_name: Effect name in Chinese (optional).
        enabled: Whether the effect is enabled.

    Returns:
        otio.schema.Effect configured for Resolve.
    """
    # Map effect name to Chinese name if not provided
    if not chinese_name:
        for effect in STANDARD_VIDEO_EFFECTS:
            if effect["name"] == effect_name:
                chinese_name = effect["chinese_name"]
                break

    if not chinese_name:
        chinese_name = effect_name

    return otio.schema.Effect(
        name="",
        effect_name="Resolve Effect",
        metadata={
            "Resolve_OTIO": {
                "Effect Name": effect_name,
                "Enabled": enabled,
                "Name": chinese_name,
                "Parameters": [],
                "Type": effect_type,
            }
        },
    )


def create_fairlight_effect(
    effect_name: str,
    effect_type: int,
    chinese_name: str = "",
    enabled: bool = True,
) -> otio.schema.Effect:
    """
    Create a Fairlight audio effect.

    Args:
        effect_name: Effect name in English.
        effect_type: Effect type ID.
        chinese_name: Effect name in Chinese (optional).
        enabled: Whether the effect is enabled.

    Returns:
        otio.schema.Effect configured for Resolve.
    """
    if not chinese_name:
        for effect in FAIRLIGHT_AUDIO_EFFECTS:
            if effect["name"] == effect_name:
                chinese_name = effect["chinese_name"]
                break

    if not chinese_name:
        chinese_name = effect_name

    return otio.schema.Effect(
        name="",
        effect_name="Resolve Effect",
        metadata={
            "Resolve_OTIO": {
                "Effect Name": effect_name,
                "Enabled": enabled,
                "Name": chinese_name,
                "Parameters": [],
                "Type": effect_type,
            }
        },
    )


def create_fairlight_eq_band(
    index: int,
    enabled: bool,
) -> otio.schema.Effect:
    """
    Create a Fairlight EQ band effect.

    Args:
        index: EQ band index (0-3).
        enabled: Whether the band is enabled.

    Returns:
        otio.schema.Effect configured for Resolve.
    """
    return otio.schema.Effect(
        name="",
        effect_name="Resolve Effect",
        metadata={
            "Resolve_OTIO": {
                "Effect Name": "Fairlight Equaliser Band",
                "Enabled": enabled,
                "Name": "均衡器段",
                "Parameters": [
                    {
                        "Default Parameter Value": index,
                        "Parameter ID": "eq band index",
                        "Parameter Value": index,
                        "Variant Type": "Int",
                        "maxValue": 3.0,
                        "minValue": -1.0,
                    }
                ],
                "Type": 63,
            }
        },
    )


def create_standard_video_effects() -> List[otio.schema.Effect]:
    """
    Create the standard list of 7 video effects required by Resolve.

    Returns:
        List of otio.schema.Effect objects.
    """
    effects: List[otio.schema.Effect] = []
    for effect in STANDARD_VIDEO_EFFECTS:
        effects.append(
            create_resolve_effect(
                effect["name"],
                effect["type"],
                effect["chinese_name"],
            )
        )
    return effects


def create_fairlight_audio_effects() -> List[otio.schema.Effect]:
    """
    Create the Fairlight audio effects for audio clips.

    Returns:
        List of otio.schema.Effect objects
        (8 effects: volume/pan/pitch/eq + 4 eq bands).
    """
    effects: List[otio.schema.Effect] = []

    # Add main Fairlight effects
    for effect in FAIRLIGHT_AUDIO_EFFECTS:
        effects.append(
            create_fairlight_effect(
                effect["name"],
                effect["type"],
                effect["chinese_name"],
            )
        )

    # Add 4 EQ bands
    for band in EQ_BAND_PARAMS:
        effects.append(create_fairlight_eq_band(band["index"], band["enabled"]))

    return effects


def create_all_effects_for_clip(
    is_audio_track: bool = False,
) -> List[otio.schema.Effect]:
    """
    Create all effects needed for a clip.

    Args:
        is_audio_track: Whether this is an audio track
            (adds Fairlight effects).

    Returns:
        List of otio.schema.Effect objects.
    """
    effects: List[otio.schema.Effect] = []

    # Add Fairlight effects for audio tracks
    if is_audio_track:
        effects.extend(create_fairlight_audio_effects())

    # Add standard video effects (always needed)
    effects.extend(create_standard_video_effects())

    return effects
