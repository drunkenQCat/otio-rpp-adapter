"""
Crossfade and Transition handling for the RPP adapter.

This module provides the framework for handling crossfades and
transitions between clips. It converts RPP FADEIN/FADEOUT
parameters to OTIO Transition objects.

Transition Types:
1. Fade In: Clip with FADEIN at track start or after gap
2. Fade Out: Clip with FADEOUT at track end or before gap
3. Crossfade: Overlapping clips with FADEOUT/FADEIN
"""

from __future__ import annotations

from opentimelineio.core import Composable

import math
from dataclasses import dataclass
from typing import List, Optional
from collections import defaultdict

import opentimelineio as otio
from otio_rpp_adapter.diagnostics import warn_loss

from otio_rpp_adapter.models import ItemData, FadeData

# =============================================================================
# Data Structures
# =============================================================================


@dataclass
class TransitionData:
    """
    Data structure to hold transition information.

    Attributes:
        transition_type: Type of transition
            ("fade_in", "fade_out", "crossfade")
        duration_seconds: Duration of the transition in seconds
        duration_frames: Duration of the transition in frames (calculated)
        in_offset_frames: In offset in frames (for OTIO Transition)
        out_offset_frames: Out offset in frames (for OTIO Transition)
        clip_index: Index of the clip this transition applies to
        next_clip_index: Index of the next clip (for crossfade)
        fade_params: Original RPP fade parameters
    """

    transition_type: str
    duration_seconds: float
    duration_frames: int
    in_offset_frames: int
    out_offset_frames: int
    clip_index: int
    next_clip_index: Optional[int] = None
    fade_params: Optional[FadeData] = None

    def __post_init__(self):
        """Validate transition data."""
        assert self.transition_type in ["fade_in", "fade_out", "crossfade"]
        assert self.duration_frames >= 0
        assert self.in_offset_frames >= 0
        assert self.out_offset_frames >= 0


# =============================================================================
# Transition Detection
# =============================================================================


def has_crossfade(left: ItemData, right: ItemData) -> bool:
    """Check the fade flags used for a two-item REAPER crossfade."""
    return bool(
        left.fade_out and left.fade_out.enabled and left.fade_out.is_crossfade
        and left.fade_out.crossfade_length > 0
        and right.fade_in and right.fade_in.enabled
    )


def detect_transitions(
    item_data_list: List[ItemData],
    frame_rate: float,
    location: str = "",
) -> List[TransitionData]:
    """
    Detect transitions (fade in/out/crossfade) from item data.

    根据 CROSSFADE_TODO.md 文档：
    - FADEIN/FADEOUT 有 7 个参数：preset, duration, crossfade_len,
      curve_a, preset_a, curve_b, preset_b
    - crossfade_len > 0 表示处于 crossfade 状态
    - crossfade_len = 0 表示普通 fade，使用 duration 作为 fallback 值

    Args:
        item_data_list: List of ItemData objects representing clips on a track.
        frame_rate: The project frame rate.

    Returns:
        List of TransitionData objects describing detected transitions.
    """
    transitions = []

    for i, item in enumerate(item_data_list):
        # 检查是否有 FADEIN
        if item.fade_in:
            fade_in_params = item.fade_in
            is_crossfade = fade_in_params.is_crossfade
            crossfade_length = fade_in_params.crossfade_length
            original_fade_length = fade_in_params.original_fade_length

            # 实际使用的 fade 长度
            fade_in_duration = (
                crossfade_length if is_crossfade else original_fade_length
            )

            if fade_in_params.enabled and fade_in_duration > 0:
                # 检查是否是 crossfade 状态
                if is_crossfade and i < len(item_data_list) - 1:
                    # crossfade 状态：与下一个 clip 重叠
                    # crossfade 在下面的统一处理
                    pass
                else:
                    # 普通 fade in：检查是否在 track 开始或 gap 之后
                    is_at_start = i == 0
                    has_gap_before = False

                    if not is_at_start:
                        prev_item = item_data_list[i - 1]
                        prev_end = prev_item.position + prev_item.length
                        if item.position > prev_end:
                            has_gap_before = True

                    if is_at_start or has_gap_before:
                        # Create Fade In transition
                        duration_frames = math.floor(fade_in_duration * frame_rate)
                        transition = TransitionData(
                            transition_type="fade_in",
                            duration_seconds=fade_in_duration,
                            duration_frames=duration_frames,
                            in_offset_frames=0,  # Fixed for fade in
                            out_offset_frames=duration_frames,
                            clip_index=i,
                            fade_params=item.fade_in,
                        )
                        transitions.append(transition)

        # 检查是否有 FADEOUT
        if item.fade_out:
            fade_out_params = item.fade_out
            is_crossfade = fade_out_params.is_crossfade
            crossfade_length = fade_out_params.crossfade_length
            original_fade_length = fade_out_params.original_fade_length

            # 实际使用的 fade 长度
            fade_out_duration = (
                crossfade_length if is_crossfade else original_fade_length
            )

            if fade_out_params.enabled and fade_out_duration > 0:
                # 检查是否是 crossfade 状态
                if is_crossfade and i < len(item_data_list) - 1:
                    next_item = item_data_list[i + 1]
                    # 检查是否真的有重叠
                    item_end = item.position + item.length
                    if next_item.position < item_end - 1e-9:
                        # 真正的 crossfade：两个 clip 重叠
                        if has_crossfade(item, next_item):
                            # The actual overlap fixes the edit geometry.
                            crossfade_duration = item_end - next_item.position
                            if location and not math.isclose(crossfade_duration, crossfade_length, abs_tol=1e-9):
                                warn_loss(
                                    location,
                                    f"ITEM {item.name!r} → {next_item.name!r}: "
                                    "fade duration differs from item overlap; using the actual overlap",
                                )

                            # Calculate transition duration in frames
                            duration_frames_exact = crossfade_duration * frame_rate
                            duration_frames = round(duration_frames_exact)

                            # Verify that clips have enough source material
                            clip_a_available = item.length * frame_rate
                            clip_b_available = next_item.length * frame_rate

                            # If not enough material, use floor instead
                            if (
                                duration_frames > clip_a_available
                                or duration_frames > clip_b_available
                            ):
                                duration_frames = math.floor(duration_frames_exact)

                            transition = TransitionData(
                                transition_type="crossfade",
                                duration_seconds=crossfade_duration,
                                duration_frames=duration_frames,
                                in_offset_frames=duration_frames_exact / 2,
                                out_offset_frames=duration_frames_exact / 2,
                                clip_index=i,
                                next_clip_index=i + 1,
                                fade_params=item.fade_out,
                            )
                            transitions.append(transition)
                    else:
                        # 有 crossfade 标记但没有重叠，当作普通 fade out 处理
                        is_at_end = i == len(item_data_list) - 1
                        has_gap_after = False

                        if not is_at_end:
                            next_item = item_data_list[i + 1]
                            item_end = item.position + item.length
                            if next_item.position > item_end:
                                has_gap_after = True

                        if is_at_end or has_gap_after:
                            # Create Fade Out transition (fallback 模式)
                            duration_frames = math.floor(
                                original_fade_length * frame_rate
                            )
                            transition = TransitionData(
                                transition_type="fade_out",
                                duration_seconds=original_fade_length,
                                duration_frames=duration_frames,
                                in_offset_frames=0,
                                out_offset_frames=duration_frames,
                                clip_index=i,
                                fade_params=item.fade_out,
                            )
                            transitions.append(transition)
                else:
                    # 普通 fade out：检查是否在 track 末尾或 gap 之前
                    is_at_end = i == len(item_data_list) - 1
                    has_gap_after = False

                    if not is_at_end:
                        next_item = item_data_list[i + 1]
                        item_end = item.position + item.length
                        if next_item.position > item_end:
                            has_gap_after = True

                    if is_at_end or has_gap_after:
                        # Create Fade Out transition
                        duration_frames = math.floor(fade_out_duration * frame_rate)
                        transition = TransitionData(
                            transition_type="fade_out",
                            duration_seconds=fade_out_duration,
                            duration_frames=duration_frames,
                            in_offset_frames=0,
                            out_offset_frames=duration_frames,
                            clip_index=i,
                            fade_params=item.fade_out,
                        )
                        transitions.append(transition)

    return transitions


# =============================================================================
# Transition Creation
# =============================================================================


def create_transition(
    transition_data: TransitionData,
    frame_rate: float,
) -> otio.schema.Transition:
    """
    Create an OTIO Transition object from TransitionData.

    Args:
        transition_data: TransitionData describing the transition.
        frame_rate: The project frame rate.

    Returns:
        An OTIO Transition object with Resolve-compatible metadata.
    """
    # Create Resolve-compatible metadata
    duration_frames = transition_data.duration_frames

    metadata = {
        "Resolve_OTIO": {
            "Effects": {
                "Effect Name": "Cross Dissolve",
                "Enabled": True,
                "Name": "交叉叠化",
                "Parameters": [
                    {
                        "Default Parameter Value": 0.0,
                        "Key Frames": {
                            "0": {
                                "Value": 0.0,
                                "Variant Type": "Double",
                            },
                            str(duration_frames): {
                                "Value": 1.0,
                                "Variant Type": "Double",
                            },
                        },
                        "Parameter ID": "transitionCustomCurvesKeyframes",
                        "Parameter Value": 0.0,
                        "Variant Type": "Double",
                        "maxValue": 1.0,
                        "minValue": 0.0,
                    },
                ],
                "Type": 9,
            },
            "Transition Type": "Cross Dissolve",
        },
    }

    if transition_data.transition_type == "fade_out":
        # Exchange the in and out offset
        transition_data.in_offset_frames, transition_data.out_offset_frames = (
            transition_data.out_offset_frames,
            transition_data.in_offset_frames,
        )
    # Create the transition
    transition = otio.schema.Transition(
        name="交叉叠化",
        transition_type="SMPTE_Dissolve",
        in_offset=otio.opentime.RationalTime(
            transition_data.in_offset_frames, frame_rate
        ),
        out_offset=otio.opentime.RationalTime(
            transition_data.out_offset_frames, frame_rate
        ),
        metadata=metadata,
    )

    return transition


# =============================================================================
# Track Integration
# =============================================================================


def _find_clip_track_index(
    children: list[Composable],
    clip_index: int,
) -> int:
    """
    Find the track index of a clip by its clip_index.

    Args:
        children: List of track children (Clips, Gaps, Transitions).
        clip_index: The index of the clip in the item_data_list.

    Returns:
        The track index of the clip, or -1 if not found.
    """
    count = 0
    for i, child in enumerate(children):
        if isinstance(child, otio.schema.Clip):
            if count == clip_index:
                return i
            count += 1
    return -1


def insert_transitions_into_track(
    track: otio.core.Track,
    item_data_list: List[ItemData],
    transitions: List[TransitionData],
    frame_rate: float,
) -> None:
    """
    Insert transitions into a track at the appropriate positions.

    This function modifies the track in-place, inserting Transition
    objects between clips where appropriate.

    Args:
        track: The OTIO Track to modify.
        item_data_list: List of ItemData objects.
        transitions: List of TransitionData objects.
        frame_rate: The project frame rate.
    """
    if not transitions:
        return

    # Get current track children
    children = list(track)

    # Group transitions by clip_index
    transitions_by_clip: defaultdict[int, list[TransitionData]] = defaultdict(list)
    for t in transitions:
        transitions_by_clip[t.clip_index].append(t)

    # Process clips from last to first (to preserve indices)
    # For each clip, insert fade_out first (after clip),
    # then fade_in (before clip)
    for clip_index in sorted(transitions_by_clip.keys(), reverse=True):
        ts = transitions_by_clip[clip_index]

        # Dynamically find the clip's current track position
        clip_track_index = _find_clip_track_index(children, clip_index)
        if clip_track_index < 0:
            continue

        # Insert fade_out/crossfade transitions (after the clip)
        fade_out_ts = [t for t in ts if t.transition_type in ["fade_out", "crossfade"]]
        for t in fade_out_ts:
            transition = create_transition(t, frame_rate)
            children.insert(clip_track_index + 1, transition)

        # Insert fade_in transitions (before the clip)
        # Note: Need to recalculate clip position after inserting fade_out
        fade_in_ts = [t for t in ts if t.transition_type == "fade_in"]
        if fade_in_ts:
            clip_track_index = _find_clip_track_index(children, clip_index)
            for t in fade_in_ts:
                transition = create_transition(t, frame_rate)
                children.insert(clip_track_index, transition)

    # Clear and rebuild the track
    track.clear()
    for child in children:
        track.append(child)


def process_transitions(
    track: otio.core.Track,
    item_data_list: List[ItemData],
    frame_rate: float,
) -> List[TransitionData]:
    """
    Process a track to add transitions for fades.

    This is the main entry point for transition processing. It:
    1. Detects transitions from item data
    2. Creates OTIO Transition objects
    3. Inserts transitions into the track

    Args:
        track: The OTIO Track to modify.
        item_data_list: List of ItemData objects.
        frame_rate: The project frame rate.

    Returns:
        List of detected TransitionData objects.
    """
    # Step 1: Detect transitions
    transitions = detect_transitions(item_data_list, frame_rate)

    # Step 2: Insert transitions into track
    insert_transitions_into_track(track, item_data_list, transitions, frame_rate)

    return transitions
