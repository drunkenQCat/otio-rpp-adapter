"""
Item element parser.
"""

import math
from typing import Any, Optional

from otio_rpp_adapter._tree import Element

from otio_rpp_adapter.models import ItemData, FadeData
from otio_rpp_adapter.config import DEFAULTS
from otio_rpp_adapter.parsers.source_parser import parse_source_element
from otio_rpp_adapter.utils import find_all, get_value, to_float, to_str


def parse_item_data(item_element: Element) -> ItemData:
    """
    Parse an RPP ITEM element and extract all relevant data.

    Args:
        item_element: The ITEM element from the RPP file.

    Returns:
        ItemData with all parsed information.
    """
    data = ItemData()

    # Get basic item properties
    data.position = to_float(
        get_value(item_element, "POSITION"),
        DEFAULTS.POSITION,
    )
    data.length = to_float(
        get_value(item_element, "LENGTH"),
        DEFAULTS.LENGTH,
    )
    data.name = to_str(
        get_value(item_element, "NAME"),
        DEFAULTS.NAME,
    )
    data.source_offset = to_float(
        get_value(item_element, "SOFFS"),
        DEFAULTS.SOURCE_OFFSET,
    )
    data.muted = to_float(get_value(item_element, "MUTE"), 0.0) != 0

    # Get source information
    source_elements = find_all(item_element, "SOURCE")
    source_element = source_elements[0] if source_elements else None
    source_info = parse_source_element(source_element)

    data.target_url = source_info.file_path
    data.available_duration = data.length
    data.source_type = source_info.source_type

    # If no name but we have a file path, use the filename as name
    if not data.name and source_info.filename:
        data.name = source_info.filename

    # Parse FADEIN parameters
    fade_in_elems = find_all(item_element, "FADEIN")
    if fade_in_elems:
        data.fade_in = parse_fade_parameters(fade_in_elems[0])

    # Parse FADEOUT parameters
    fade_out_elems = find_all(item_element, "FADEOUT")
    if fade_out_elems:
        data.fade_out = parse_fade_parameters(fade_out_elems[0])

    return data


def parse_fade_parameters(value: Any) -> Optional[FadeData]:
    """
    Parse FADEIN or FADEOUT parameters.

    FADEIN/FADEOUT format (7 values):
    FADEIN <preset> <original_fade_length> <crossfade_length>
           <original_fade_preset> <paired_item_preset>
           <crossfade_curve> <original_fade_curve>
    FADEOUT <preset> <original_fade_length> <crossfade_length>
            <original_fade_preset> <paired_item_preset>
            <crossfade_curve> <original_fade_curve>

    参数含义:
    [0] preset - 预设类型（0=直线，1=双曲线，4=正抛物线等）
    [1] original_fade_length - 原始 fade 长度（非 crossfade 时使用）
    [2] crossfade_length - crossfade 长度（crossfade 状态时才不为 0）
    [3] original_fade_preset - 原始 fade 的 preset
    [4] paired_item_preset - 配对 item 的 preset（crossfade 时使用）
    [5] crossfade_curve - crossfade curve
    [6] original_fade_curve - 原始 fade curve

    Note: A fade is considered "enabled" if the fade_length > 0.

    Args:
        value: The fade parameter list from RPP.

    Returns:
        FadeData with parsed parameters or None if parsing fails.
    """
    if value is None:
        return None

    try:
        # Handle Element format (tests use this)
        if isinstance(value, Element):
            # Skip the tag name and use the attrib list
            parts = value.attrib[1:] if len(value.attrib) > 1 else value.attrib
        elif isinstance(value, list):
            # Skip the tag name (value[0]) and parse the rest
            parts = value[1:] if len(value) > 1 else []
        else:
            # Handle string format (space-separated)
            parts = str(value).split()

        # 需要至少 7 个参数
        if len(parts) >= 7:
            preset = float(parts[0])  # [0] preset - 预设类型
            original_fade_length = float(parts[1])  # [1] 原始 fade 长度
            crossfade_length = float(parts[2])  # [2] crossfade 长度
            original_fade_preset = float(parts[3])  # [3] 原始 fade preset
            paired_item_preset = float(parts[4])  # [4] 配对 item preset
            crossfade_curve = float(parts[5])  # [5] crossfade curve
            original_fade_curve = float(parts[6])  # [6] 原始 fade curve

            if not all(math.isfinite(float(part)) for part in parts[:7]):
                return None

            # 判断是否是 crossfade 状态：crossfade_length > 0
            is_crossfade = crossfade_length > 0

            # 实际使用的 fade 长度：
            # - 如果是 crossfade 状态，使用 crossfade_length
            # - 否则使用 original_fade_length (fallback 值)
            fade_length = crossfade_length if is_crossfade else original_fade_length

            # A fade is "enabled" if the fade length > 0
            enabled = fade_length > 0

            return FadeData(
                enabled=enabled,
                preset=preset,
                original_fade_length=original_fade_length,
                crossfade_length=crossfade_length,
                original_fade_preset=original_fade_preset,
                paired_item_preset=paired_item_preset,
                crossfade_curve=crossfade_curve,
                original_fade_curve=original_fade_curve,
                is_crossfade=is_crossfade,
                fade_length=fade_length,
            )
    except (ValueError, TypeError, IndexError):
        pass

    return None
