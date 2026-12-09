"""
Tests for the config module.
"""

from otio_rpp_adapter.config import (
    PathTagConfig,
    MediaTypesConfig,
    DefaultValues,
    PATH_TAG_CONFIG,
    MEDIA_TYPES_CONFIG,
    DEFAULTS,
)


class TestPathTagConfig:
    """Tests for the PathTagConfig class."""

    def test_tags_property(self):
        """Test tags property contains expected values."""
        config = PathTagConfig()

        assert "FILE" in config.tags
        assert "ORIGINAL_FILENAME" in config.tags
        assert "RESOURCEPATH" in config.tags

    def test_pattern_property(self):
        """Test pattern property generates correct regex."""
        config = PathTagConfig()

        pattern = config.pattern

        # Pattern should contain all tags separated by |
        assert "FILE" in pattern
        assert "ORIGINAL_FILENAME" in pattern
        assert "RESOURCEPATH" in pattern
        assert "|" in pattern

    def test_global_instance(self):
        """Test global PATH_TAG_CONFIG instance."""
        assert PATH_TAG_CONFIG is not None
        assert isinstance(PATH_TAG_CONFIG, PathTagConfig)


class TestMediaTypesConfig:
    """Tests for the MediaTypesConfig class."""

    def test_video_types(self):
        """Test video types configuration."""
        config = MediaTypesConfig()

        assert "VIDEO" in config.VIDEO

    def test_audio_types(self):
        """Test audio types configuration."""
        config = MediaTypesConfig()

        assert "WAV" in config.AUDIO
        assert "MP3" in config.AUDIO
        assert "FLAC" in config.AUDIO
        assert "OGG" in config.AUDIO
        assert "MIDI" in config.AUDIO

    def test_all_media_property(self):
        """Test all_media property combines video and audio."""
        config = MediaTypesConfig()

        all_media = config.all_media

        assert "VIDEO" in all_media
        assert "WAV" in all_media
        assert "MP3" in all_media

    def test_is_video(self):
        """Test is_video method."""
        config = MediaTypesConfig()

        assert config.is_video("VIDEO") is True
        assert config.is_video("video") is True
        assert config.is_video("WAV") is False
        assert config.is_video("UNKNOWN") is False

    def test_is_audio(self):
        """Test is_audio method."""
        config = MediaTypesConfig()

        assert config.is_audio("WAV") is True
        assert config.is_audio("wav") is True
        assert config.is_audio("MP3") is True
        assert config.is_audio("VIDEO") is False
        assert config.is_audio("UNKNOWN") is False

    def test_is_media(self):
        """Test is_media method."""
        config = MediaTypesConfig()

        assert config.is_media("VIDEO") is True
        assert config.is_media("WAV") is True
        assert config.is_media("MP3") is True
        assert config.is_media("UNKNOWN") is False
        assert config.is_media("") is False

    def test_global_instance(self):
        """Test global MEDIA_TYPES_CONFIG instance."""
        assert MEDIA_TYPES_CONFIG is not None
        assert isinstance(MEDIA_TYPES_CONFIG, MediaTypesConfig)


class TestDefaultValues:
    """Tests for the DefaultValues class."""

    def test_default_values(self):
        """Test default values configuration."""
        config = DefaultValues()

        assert config.FRAME_RATE == 24.0
        assert config.POSITION == 0.0
        assert config.LENGTH == 0.0
        assert config.NAME == ""
        assert config.SOURCE_OFFSET == 0.0
        assert config.TRACK_KIND_VIDEO == "Video"
        assert config.TRACK_KIND_AUDIO == "Audio"

    def test_global_instance(self):
        """Test global DEFAULTS instance."""
        assert DEFAULTS is not None
        assert isinstance(DEFAULTS, DefaultValues)

    def test_frozen_dataclass(self):
        """Test that config classes are frozen."""
        from dataclasses import FrozenInstanceError
        import pytest

        with pytest.raises(FrozenInstanceError):
            PathTagConfig().tags = ()

        with pytest.raises(FrozenInstanceError):
            MediaTypesConfig().VIDEO = ()

        with pytest.raises(FrozenInstanceError):
            DEFAULTS.FRAME_RATE = 30.0
