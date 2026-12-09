"""
Configuration data structures for the RPP adapter.

This module contains all configuration constants and data classes
that define how RPP files are parsed and converted.
"""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class PathTagConfig:
    """Configuration for RPP path tags that need quoting."""

    tags: Tuple[str, ...] = (
        "FILE",
        "ORIGINAL_FILENAME",
        "RESOURCEPATH",
    )

    @property
    def pattern(self) -> str:
        """Build regex pattern for path tags."""
        return "|".join(self.tags)


@dataclass(frozen=True)
class MediaTypesConfig:
    """Configuration for media source types."""

    VIDEO: Tuple[str, ...] = ("VIDEO",)
    AUDIO: Tuple[str, ...] = ("WAVE", "WAV", "MP3", "FLAC", "OGG", "MIDI", "AIFF", "OPUS")

    @property
    def all_media(self) -> Tuple[str, ...]:
        """All media types combined."""
        return self.VIDEO + self.AUDIO

    def is_video(self, source_type: str) -> bool:
        """Check if source type is video."""
        return source_type.upper() in self.VIDEO

    def is_audio(self, source_type: str) -> bool:
        """Check if source type is audio."""
        return source_type.upper() in self.AUDIO

    def is_media(self, source_type: str) -> bool:
        """Check if source type is any media type."""
        return source_type.upper() in self.all_media


@dataclass(frozen=True)
class DefaultValues:
    """Default values for RPP parsing."""

    FRAME_RATE: float = 24.0
    POSITION: float = 0.0
    LENGTH: float = 0.0
    NAME: str = ""
    SOURCE_OFFSET: float = 0.0
    TRACK_KIND_VIDEO: str = "Video"
    TRACK_KIND_AUDIO: str = "Audio"


# Global configuration instances
PATH_TAG_CONFIG = PathTagConfig()
MEDIA_TYPES_CONFIG = MediaTypesConfig()
DEFAULTS = DefaultValues()
