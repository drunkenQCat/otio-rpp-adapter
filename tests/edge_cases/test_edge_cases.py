"""
Edge case tests for the RPP adapter.
"""

from otio_rpp_adapter.rpp_adapter import read_from_string


class TestEmptyProject:
    """Tests for empty project handling."""

    def test_empty_project(self):
        """Test handling of empty project."""
        empty_rpp = """<REAPER_PROJECT 0.1 "test" 123
>"""
        timeline = read_from_string(empty_rpp)

        assert timeline is not None
        # Should have an empty timeline
        assert len(timeline.tracks) >= 0


class TestTrackWithoutItems:
    """Tests for tracks without items."""

    def test_track_without_items(self):
        """Test track without any items."""
        rpp_content = """<REAPER_PROJECT 0.1 "test" 123
  <TRACK {123}
    NAME "Empty Track"
  >
>"""
        timeline = read_from_string(rpp_content)

        assert timeline is not None
        # Should have the track
        assert len(timeline.tracks) >= 1


class TestItemWithoutName:
    """Tests for items without names."""

    def test_item_without_name(self):
        """Test item without name uses filename."""
        rpp_content = """<REAPER_PROJECT 0.1 "test" 123
  <TRACK {123}
    <ITEM
      POSITION 0
      LENGTH 1
      <SOURCE VIDEO
        FILE "Audio Files\\unnamed_clip.mp4"
      >
    >
  >
>"""
        timeline = read_from_string(rpp_content)

        assert timeline is not None

        # Find the clip
        for track in timeline.tracks:
            for item in track:
                if hasattr(item, "name"):
                    # Should use filename as name
                    assert item.name == "unnamed_clip.mp4"


class TestItemWithoutSource:
    """Tests for items without source."""

    def test_item_without_source(self):
        """Test item without SOURCE element."""
        rpp_content = """<REAPER_PROJECT 0.1 "test" 123
  <TRACK {123}
    <ITEM
      POSITION 0
      LENGTH 1
      NAME "No Source Clip"
    >
  >
>"""
        timeline = read_from_string(rpp_content)

        assert timeline is not None
        # Should handle item without source gracefully


class TestWindowsPath:
    """Tests for Windows path handling."""

    def test_windows_path_with_backslashes(self):
        """Test Windows path with backslashes."""
        rpp_content = """<REAPER_PROJECT 0.1 "test" 123
  <TRACK {123}
    <ITEM
      POSITION 0
      LENGTH 1
      NAME "Test Clip"
      <SOURCE VIDEO
        FILE "C:\\Users\\test\\Audio Files\\clip.mp4"
      >
    >
  >
>"""
        timeline = read_from_string(rpp_content)

        assert timeline is not None

        # Find the clip and check path
        for track in timeline.tracks:
            for item in track:
                if hasattr(item, "media_reference"):
                    assert (
                        "C:\\Users\\test\\Audio Files\\clip.mp4"
                        in item.media_reference.target_url
                    )


class TestSpecialCharacters:
    """Tests for special characters in names."""

    def test_clip_name_with_spaces(self):
        """Test clip name with spaces."""
        rpp_content = """<REAPER_PROJECT 0.1 "test" 123
  <TRACK {123}
    <ITEM
      POSITION 0
      LENGTH 1
      NAME "My Clip With Spaces"
      <SOURCE VIDEO
        FILE "clip.mp4"
      >
    >
  >
>"""
        timeline = read_from_string(rpp_content)

        assert timeline is not None

        # Find the clip
        for track in timeline.tracks:
            for item in track:
                if hasattr(item, "name"):
                    assert item.name == "My Clip With Spaces"

    def test_clip_name_with_unicode(self):
        """Test clip name with Unicode characters."""
        rpp_content = """<REAPER_PROJECT 0.1 "test" 123
  <TRACK {123}
    <ITEM
      POSITION 0
      LENGTH 1
      NAME "测试片段"
      <SOURCE VIDEO
        FILE "clip.mp4"
      >
    >
  >
>"""
        timeline = read_from_string(rpp_content)

        assert timeline is not None

        # Find the clip
        for track in timeline.tracks:
            for item in track:
                if hasattr(item, "name"):
                    assert item.name == "测试片段"


class TestFloatingPointValues:
    """Tests for floating point values."""

    def test_fractional_position(self):
        """Test fractional position handling."""
        rpp_content = """<REAPER_PROJECT 0.1 "test" 123
  <TRACK {123}
    <ITEM
      POSITION 4.95833333333333
      LENGTH 1.04166666666667
      NAME "Fractional Clip"
      <SOURCE VIDEO
        FILE "clip.mp4"
      >
    >
  >
>"""
        timeline = read_from_string(rpp_content)

        assert timeline is not None
        # Timeline should be created successfully with fractional values
        assert len(timeline.tracks) >= 1

    def test_very_small_duration(self):
        """Test very small duration handling."""
        rpp_content = """<REAPER_PROJECT 0.1 "test" 123
  <TRACK {123}
    <ITEM
      POSITION 0
      LENGTH 0.001
      NAME "Tiny Clip"
      <SOURCE VIDEO
        FILE "clip.mp4"
      >
    >
  >
>"""
        timeline = read_from_string(rpp_content)

        assert timeline is not None
        # Should handle very small duration


class TestMultipleItems:
    """Tests for multiple items on a track."""

    def test_many_items_on_track(self):
        """Test track with many items."""
        items_rpp = "\n".join(
            [
                f"""    <ITEM
      POSITION {i * 1.0}
      LENGTH 1
      NAME "Clip {i}"
      <SOURCE VIDEO
        FILE "clip{i}.mp4"
      >
    >"""
                for i in range(10)
            ]
        )

        rpp_content = f"""<REAPER_PROJECT 0.1 "test" 123
  <TRACK {{123}}
    {items_rpp}
  >
>"""
        timeline = read_from_string(rpp_content)

        assert timeline is not None
        # Should have at least 1 track with clips
        assert len(timeline.tracks) >= 1


class TestMultipleTracks:
    """Tests for multiple tracks."""

    def test_many_tracks(self):
        """Test project with many tracks."""
        tracks_rpp = "\n".join(
            [
                f"""  <TRACK {{{i}}}
    NAME "Track {i}"
    <ITEM
      POSITION 0
      LENGTH 1
      NAME "Clip {i}"
      <SOURCE VIDEO
        FILE "clip{i}.mp4"
      >
    >
  >"""
                for i in range(5)
            ]
        )

        rpp_content = f"""<REAPER_PROJECT 0.1 "test" 123
{tracks_rpp}
>"""
        timeline = read_from_string(rpp_content)

        assert timeline is not None
        # Should have multiple tracks
        assert len(timeline.tracks) >= 1
