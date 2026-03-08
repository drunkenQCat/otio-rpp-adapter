"""
Item data model for parsed RPP ITEM elements.
"""

from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class ItemData:
    """Parsed data from an RPP ITEM element."""

    position: float = 0.0
    length: float = 0.0
    name: str = ""
    source_offset: float = 0.0
    target_url: str = ""
    available_duration: float = 0.0
    source_type: str = ""
    fade_in: Optional[Dict[str, Any]] = None
    fade_out: Optional[Dict[str, Any]] = None
