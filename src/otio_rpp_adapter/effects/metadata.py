"""
Metadata factory functions for Resolve compatibility.
"""

from typing import Dict, Any


def create_timeline_metadata() -> Dict[str, Any]:
    """
    Create standard Timeline metadata for Resolve.

    Returns:
        Dictionary with Resolve_OTIO metadata.
    """
    return {"Resolve_OTIO": {"Resolve OTIO Meta Version": "1.0"}}


def create_track_metadata() -> Dict[str, Any]:
    """
    Create standard Track metadata for Resolve.

    Returns:
        Dictionary with Resolve_OTIO metadata.
    """
    return {"Resolve_OTIO": {"Locked": False}}


def create_clip_metadata() -> Dict[str, Any]:
    """
    Create standard Clip metadata for Resolve.

    Returns:
        Dictionary with Resolve_OTIO metadata.
    """
    return {"Resolve_OTIO": {}}
