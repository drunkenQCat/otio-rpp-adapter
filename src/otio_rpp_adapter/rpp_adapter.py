"""
OpenTimelineIO adapter for Reaper project files (.rpp).

This adapter converts Reaper project files to OpenTimelineIO format.
"""

import re

import opentimelineio as otio
import rpp

from otio_rpp_adapter.config import PATH_TAG_CONFIG
from otio_rpp_adapter.builders import (
    create_timeline_from_project,
    get_frame_rate,
)


def _preprocess_rpp(input_str: str) -> str:
    r"""
    Preprocess RPP content to fix common parsing issues.

    Issues handled:
    1. Windows paths with backslashes (e.g., C:\\Users\\file.mp4)
    2. Unquoted paths containing special characters

    Args:
        input_str: Raw RPP file content.

    Returns:
        Preprocessed RPP content with fixed paths.
    """
    content = input_str

    def quote_windows_path(match: re.Match) -> str:
        prefix = match.group(1)
        path = match.group(2)
        return f'{prefix}"{path}"'

    # Match tags followed by Windows path (C:\\ or D:\\ etc.)
    content = re.sub(
        rf"(({PATH_TAG_CONFIG.pattern})\s+)([A-Za-z]:\\[^\s\n]+)",
        quote_windows_path,
        content,
    )

    # Also handle paths that start with backslash (relative paths)
    content = re.sub(
        rf"(({PATH_TAG_CONFIG.pattern})\s+)\\([^\s\n]+)",
        lambda m: f'{m.group(1)}"\\{m.group(2)}"',
        content,
    )

    return content


def read_from_string(input_str: str) -> otio.schema.Timeline:
    """
    Parse an RPP string and convert it to an OTIO Timeline.

    Args:
        input_str: The RPP file content as a string.

    Returns:
        An OTIO Timeline object representing the Reaper project.
    """
    # Preprocess to fix common parsing issues
    input_str = _preprocess_rpp(input_str)

    # Parse the RPP string using the rpp library
    try:
        project = rpp.loads(input_str)
    except Exception:
        # If parsing still fails, create a minimal timeline
        return otio.schema.Timeline(name="")

    # Extract project frame rate
    frame_rate = get_frame_rate(project)

    # Create timeline from project
    return create_timeline_from_project(project, frame_rate)


def write_to_string(timeline: otio.schema.Timeline) -> str:
    """
    Convert an OTIO Timeline to an RPP string.

    Note: This is a placeholder implementation. Full write support
    would require more comprehensive mapping of OTIO features to RPP.

    Args:
        timeline: The OTIO Timeline to convert.

    Returns:
        An RPP format string.
    """
    lines = [
        '<REAPER_PROJECT 0.1 "7.00" 1234567890',
        "  RIPPLE 0",
        "  GROUPOVERRIDE 0 0 0",
        ">",
    ]

    return "\n".join(lines)
