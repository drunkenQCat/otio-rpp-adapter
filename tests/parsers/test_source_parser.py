"""
Tests for the source parser module.
"""

import rpp

from otio_rpp_adapter.parsers.source_parser import parse_source_element
from otio_rpp_adapter.models.source_info import SourceTypeInfo


class TestParseSourceElement:
    """Tests for the parse_source_element function."""

    def test_none_source(self):
        """Test handling of None source element."""
        result = parse_source_element(None)

        assert isinstance(result, SourceTypeInfo)
        assert result.source_type == ""
        assert result.file_path == ""
        assert result.is_video is False
        assert result.is_audio is False

    def test_empty_list_source(self):
        """Test handling of empty list source."""
        result = parse_source_element([])

        assert result.source_type == ""
        assert result.file_path == ""

    def test_video_source(self):
        """Test VIDEO source parsing."""
        # Simulate rpp.Element with VIDEO type
        source = rpp.Element("SOURCE", ["VIDEO"])
        result = parse_source_element(source)

        assert result.source_type == "VIDEO"
        assert result.is_video is True
        assert result.is_audio is False

    def test_wav_source(self):
        """Test WAV source parsing."""
        source = rpp.Element("SOURCE", ["WAV"])
        result = parse_source_element(source)

        assert result.source_type == "WAV"
        assert result.is_audio is True
        assert result.is_video is False

    def test_mp3_source(self):
        """Test MP3 source parsing."""
        source = rpp.Element("SOURCE", ["MP3"])
        result = parse_source_element(source)

        assert result.source_type == "MP3"
        assert result.is_audio is True

    def test_source_with_file_path(self):
        """Test source with FILE element."""
        # Create nested structure: SOURCE -> FILE
        file_elem = rpp.Element("FILE", ["Audio Files\\test.mp4"])
        source = rpp.Element("SOURCE", ["VIDEO"], [file_elem])
        result = parse_source_element(source)

        assert result.source_type == "VIDEO"
        assert result.file_path == "Audio Files\\test.mp4"
        assert result.filename == "test.mp4"

    def test_source_without_file_path(self):
        """Test source without FILE element."""
        source = rpp.Element("SOURCE", ["VIDEO"])
        result = parse_source_element(source)

        assert result.source_type == "VIDEO"
        assert result.file_path == ""
        assert result.filename == ""

    def test_source_with_windows_path(self):
        """Test source with Windows file path."""
        file_elem = rpp.Element("FILE", ["C:\\Users\\test\\Audio Files\\file.mp4"])
        source = rpp.Element("SOURCE", ["VIDEO"], [file_elem])
        result = parse_source_element(source)

        assert result.file_path == "C:\\Users\\test\\Audio Files\\file.mp4"
        assert result.filename == "file.mp4"

    def test_source_with_unix_path(self):
        """Test source with Unix file path."""
        file_elem = rpp.Element("FILE", ["/home/user/audio/file.wav"])
        source = rpp.Element("SOURCE", ["WAV"], [file_elem])
        result = parse_source_element(source)

        assert result.file_path == "/home/user/audio/file.wav"
        assert result.filename == "file.wav"

    def test_source_with_relative_path(self):
        """Test source with relative file path."""
        file_elem = rpp.Element("FILE", ["Audio Files\\recording.wav"])
        source = rpp.Element("SOURCE", ["WAV"], [file_elem])
        result = parse_source_element(source)

        assert result.file_path == "Audio Files\\recording.wav"
        assert result.filename == "recording.wav"

    def test_list_source_format(self):
        """Test parsing list-format source element."""
        # Some rpp versions may return list instead of Element
        source_list = ["SOURCE", "VIDEO", ["FILE", "test.mp4"]]
        result = parse_source_element(source_list)

        # Should handle list format gracefully
        assert isinstance(result, SourceTypeInfo)

    def test_unknown_source_type(self):
        """Test unknown source type handling."""
        source = rpp.Element("SOURCE", ["UNKNOWN_TYPE"])
        result = parse_source_element(source)

        assert result.source_type == "UNKNOWN_TYPE"
        assert result.is_media is False
        assert result.file_path == ""
