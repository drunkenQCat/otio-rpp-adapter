"""
OpenTimelineIO adapter for Reaper project files (.rpp).
"""

# Make the adapter functions available at package level
from otio_rpp_adapter.rpp_adapter import read_from_string, write_to_string


def plugin_info():
    """
    Return plugin information for OTIO to load this adapter.
    """
    return {
        "name": "rpp_adapter",
        "version": "0.0.1",
        "description": "Reaper project file (.rpp) adapter",
    }


__all__ = ["read_from_string", "write_to_string", "plugin_info"]
