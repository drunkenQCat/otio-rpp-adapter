"""
Data models for the RPP adapter.

This package contains data classes that represent parsed RPP data
before conversion to OTIO objects.
"""

from otio_rpp_adapter.models.source_info import SourceTypeInfo
from otio_rpp_adapter.models.item_data import ItemData, FadeData

__all__ = ["SourceTypeInfo", "ItemData", "FadeData"]
