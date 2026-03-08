"""
Item element parser.
"""

from typing import Any, Dict, Optional

import rpp

from otio_rpp_adapter.models import ItemData
from otio_rpp_adapter.config import DEFAULTS
from otio_rpp_adapter.parsers.source_parser import parse_source_element
from otio_rpp_adapter.utils import find_all, get_value, to_float, to_str


# Constants for fade parameter parsing
FADE_PARAM_COUNT = 6
FADE_FLAG_INDEX = 0
FADE_SHAPE_INDEX = 1
FADE_START_LEN_INDEX = 2
FADE_END_LEN_INDEX = 3
FADE_CURVE_INDEX = 4
FADE_RAMP_INDEX = 5
FADE_ENABLED_THRESHOLD = 1.0


def parse_item_data(item_element: rpp.Element) -> ItemData:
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


def parse_fade_parameters(value: Any) -> Optional[Dict[str, Any]]:
    """
    Parse FADEIN or FADEOUT parameters.

    FADE format (7 values): flag shape startlen endlen curve ramp unused
    - flag: 0 = disabled, 1 = enabled, 1.1 = enabled with special mode
    - shape: 0 = linear, 1 = S-curve, 2 = exponential, 0.5 = special
    - startlen: fade-in length in seconds (for FADEIN)
    - endlen: fade-out length in seconds (for FADEOUT)
    - curve: curve intensity
    - ramp: ramp type
    - unused: unused parameter

    Args:
        value: The fade parameter list from RPP.

    Returns:
        Dictionary with parsed fade parameters or None if parsing fails.
    """
    if value is None:
        return None

    try:
        # Handle list format from rpp library
        if isinstance(value, list):
            # Skip the tag name (value[0]) and parse the rest
            parts = value[1:] if len(value) > 1 else []
        else:
            # Handle string format (space-separated)
            parts = str(value).split()

        if len(parts) >= FADE_PARAM_COUNT:
            # Parse flag - handle both integer and float (1.1 means enabled)
            flag = float(parts[FADE_FLAG_INDEX])
            enabled = flag >= FADE_ENABLED_THRESHOLD

            return {
                "Enabled": enabled,
                "Shape": int(float(parts[FADE_SHAPE_INDEX])),
                "StartLen": float(parts[FADE_START_LEN_INDEX]),
                "EndLen": float(parts[FADE_END_LEN_INDEX]),
                "Curve": float(parts[FADE_CURVE_INDEX]),
                "Ramp": int(parts[FADE_RAMP_INDEX]),
            }
    except (ValueError, TypeError, IndexError):
        pass

    return None
