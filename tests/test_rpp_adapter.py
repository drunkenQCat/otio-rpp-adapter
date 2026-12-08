"""
Tests for the main RPP adapter module.
"""

from otio_rpp_adapter.rpp_adapter import read_from_string, _preprocess_rpp


class TestPreprocessRpp:
    """Tests for RPP preprocessing functions."""

    def test_windows_path_quoting(self):
        """Test Windows path with backslashes is quoted."""
        rpp_content = """<REAPER_PROJECT 0.1 "test" 123
  <TRACK {123}
    <ITEM
      POSITION 0
      LENGTH 1
      <SOURCE VIDEO
        FILE C:\\Users\\test\\file.mp4
      >
    >
  >
>"""
        result = _preprocess_rpp(rpp_content)
        # Path should be quoted - the regex matches FILE tag followed by Windows path
        # The path gets quoted in the result
        assert 'FILE "' in result

    def test_relative_path_quoting(self):
        """Test relative path starting with backslash is quoted."""
        rpp_content = """<REAPER_PROJECT 0.1 "test" 123
  <TRACK {123}
    <ITEM
      POSITION 0
      LENGTH 1
      <SOURCE VIDEO
        FILE \\relative\\path\\file.mp4
      >
    >
  >
>"""
        result = _preprocess_rpp(rpp_content)
        # Path should be quoted
        assert 'FILE "' in result

    def test_already_quoted_path_unchanged(self):
        """Test already quoted path remains unchanged."""
        rpp_content = """<REAPER_PROJECT 0.1 "test" 123
  <TRACK {123}
    <ITEM
      POSITION 0
      LENGTH 1
      <SOURCE VIDEO
        FILE "already/quoted/file.mp4"
      >
    >
  >
>"""
        result = _preprocess_rpp(rpp_content)
        # Should remain quoted
        assert 'FILE "already/quoted/file.mp4"' in result

    def test_unix_style_path(self):
        """Test Unix-style path handling."""
        rpp_content = """<REAPER_PROJECT 0.1 "test" 123
  <TRACK {123}
    <ITEM
      POSITION 0
      LENGTH 1
      <SOURCE VIDEO
        FILE /home/user/file.mp4
      >
    >
  >
>"""
        result = _preprocess_rpp(rpp_content)
        # Unix paths without spaces should remain as-is
        assert "FILE /home/user/file.mp4" in result


class TestReadFromString:
    """Tests for the read_from_string function."""

    def test_invalid_rpp_handling(self):
        """Test handling of invalid RPP content."""
        invalid_rpp = "this is not valid RPP content"

        timeline = read_from_string(invalid_rpp)

        # Should return a Timeline (even if minimal)
        assert timeline is not None

    def test_empty_rpp_handling(self):
        """Test handling of empty RPP content."""
        empty_rpp = '<REAPER_PROJECT 0.1 "test" 123\n>'

        timeline = read_from_string(empty_rpp)

        # Should return a Timeline
        assert timeline is not None


class TestWriteToString:
    """Tests for the write_to_string function."""

    def test_write_to_string_returns_string(self):
        """Test write_to_string returns a string."""
        import opentimelineio as otio

        timeline = otio.schema.Timeline(name="Test Timeline")

        from otio_rpp_adapter.rpp_adapter import write_to_string

        result = write_to_string(timeline)

        # Should return a string
        assert isinstance(result, str)
        # Should contain REAPER_PROJECT header
        assert "<REAPER_PROJECT" in result
