"""
Tests for SourceTypeInfo model.
"""

from otio_rpp_adapter.models.source_info import SourceTypeInfo


class TestSourceTypeInfo:
    """Tests for the SourceTypeInfo dataclass."""

    def test_default_values(self):
        """Test SourceTypeInfo default values."""
        info = SourceTypeInfo()

        assert info.source_type == ""
        assert info.file_path == ""
        assert info.is_video is False
        assert info.is_audio is False
        assert info.is_media is False
        assert info.filename == ""

    def test_create_with_values(self):
        """Test creating SourceTypeInfo with custom values."""
        info = SourceTypeInfo(
            source_type="VIDEO",
            file_path="/path/to/file.mp4",
        )

        assert info.source_type == "VIDEO"
        assert info.file_path == "/path/to/file.mp4"

    def test_is_video_property(self):
        """Test is_video property detection."""
        # Video types
        assert SourceTypeInfo(source_type="VIDEO").is_video is True
        assert SourceTypeInfo(source_type="video").is_video is True

        # Non-video types
        assert SourceTypeInfo(source_type="WAV").is_video is False
        assert SourceTypeInfo(source_type="MP3").is_video is False
        assert SourceTypeInfo(source_type="").is_video is False

    def test_is_audio_property(self):
        """Test is_audio property detection."""
        # Audio types
        assert SourceTypeInfo(source_type="WAV").is_audio is True
        assert SourceTypeInfo(source_type="wav").is_audio is True
        assert SourceTypeInfo(source_type="MP3").is_audio is True
        assert SourceTypeInfo(source_type="FLAC").is_audio is True
        assert SourceTypeInfo(source_type="OGG").is_audio is True
        assert SourceTypeInfo(source_type="MIDI").is_audio is True

        # Non-audio types
        assert SourceTypeInfo(source_type="VIDEO").is_audio is False
        assert SourceTypeInfo(source_type="").is_audio is False

    def test_is_media_property(self):
        """Test is_media property detection."""
        # Media types (video or audio)
        assert SourceTypeInfo(source_type="VIDEO").is_media is True
        assert SourceTypeInfo(source_type="WAV").is_media is True
        assert SourceTypeInfo(source_type="MP3").is_media is True

        # Non-media types
        assert SourceTypeInfo(source_type="UNKNOWN").is_media is False
        assert SourceTypeInfo(source_type="").is_media is False

    def test_filename_extraction(self):
        """Test filename extraction from file path."""
        # Windows path
        assert (
            SourceTypeInfo(file_path="C:\\Users\\test\\file.mp4").filename == "file.mp4"
        )

        # Unix path
        assert SourceTypeInfo(file_path="/home/user/file.mp4").filename == "file.mp4"

        # Relative path
        assert SourceTypeInfo(file_path="Audio Files/file.wav").filename == "file.wav"

        # Empty path
        assert SourceTypeInfo(file_path="").filename == ""

    def test_filename_with_spaces(self):
        """Test filename extraction with spaces in path."""
        info = SourceTypeInfo(file_path="C:\\Users\\test\\Audio Files\\my file.mp4")
        assert info.filename == "my file.mp4"

    def test_filename_unicode(self):
        """Test filename extraction with Unicode characters."""
        info = SourceTypeInfo(file_path="/home/user/文件/测试.mp4")
        assert info.filename == "测试.mp4"

    def test_frozen_dataclass(self):
        """Test that SourceTypeInfo is frozen (immutable)."""
        info = SourceTypeInfo(source_type="VIDEO", file_path="/test.mp4")

        # Should raise FrozenInstanceError when trying to modify
        from dataclasses import FrozenInstanceError
        import pytest

        with pytest.raises(FrozenInstanceError):
            info.source_type = "AUDIO"
