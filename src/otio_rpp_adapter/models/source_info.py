"""
Source type information data model.
"""

import os
from dataclasses import dataclass

from otio_rpp_adapter.config import MEDIA_TYPES_CONFIG


@dataclass(frozen=True)
class SourceTypeInfo:
    """Information about a source element."""

    source_type: str = ""
    file_path: str = ""

    @property
    def is_video(self) -> bool:
        """Check if this is a video source."""
        return MEDIA_TYPES_CONFIG.is_video(self.source_type)

    @property
    def is_audio(self) -> bool:
        """Check if this is an audio source."""
        return MEDIA_TYPES_CONFIG.is_audio(self.source_type)

    @property
    def is_media(self) -> bool:
        """Check if this is any media source."""
        return MEDIA_TYPES_CONFIG.is_media(self.source_type)

    @property
    def filename(self) -> str:
        """Get the filename from the file path."""
        return os.path.basename(self.file_path) if self.file_path else ""
