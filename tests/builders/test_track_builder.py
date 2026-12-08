"""
Tests for the track builder module.
"""

import rpp
import opentimelineio as otio

from otio_rpp_adapter.builders.track_builder import (
    convert_track,
    _determine_track_kind,
    _build_track_with_gaps,
)


class TestDetermineTrackKind:
    """Tests for the _determine_track_kind function."""

    def test_video_track_kind(self, default_frame_rate: float):
        """Test track with VIDEO items is detected as Video."""
        track_element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Video Track"]),
                rpp.Element(
                    "ITEM",
                    [],
                    [
                        rpp.Element("POSITION", [0.0]),
                        rpp.Element("LENGTH", [1.0]),
                        rpp.Element("SOURCE", ["VIDEO"]),
                    ],
                ),
            ],
        )

        kind = _determine_track_kind(track_element)

        assert kind == "Video"

    def test_audio_track_kind(self, default_frame_rate: float):
        """Test track with WAV items is detected as Audio."""
        track_element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Audio Track"]),
                rpp.Element(
                    "ITEM",
                    [],
                    [
                        rpp.Element("POSITION", [0.0]),
                        rpp.Element("LENGTH", [1.0]),
                        rpp.Element("SOURCE", ["WAV"]),
                    ],
                ),
            ],
        )

        kind = _determine_track_kind(track_element)

        assert kind == "Audio"

    def test_mixed_content_video_priority(self, default_frame_rate: float):
        """Test track with mixed content defaults to Video."""
        track_element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Mixed Track"]),
                rpp.Element(
                    "ITEM",
                    [],
                    [
                        rpp.Element("POSITION", [0.0]),
                        rpp.Element("LENGTH", [1.0]),
                        rpp.Element("SOURCE", ["WAV"]),
                    ],
                ),
                rpp.Element(
                    "ITEM",
                    [],
                    [
                        rpp.Element("POSITION", [1.0]),
                        rpp.Element("LENGTH", [1.0]),
                        rpp.Element("SOURCE", ["VIDEO"]),
                    ],
                ),
            ],
        )

        kind = _determine_track_kind(track_element)

        # Video takes priority
        assert kind == "Video"

    def test_empty_track_kind(self, default_frame_rate: float):
        """Test empty track defaults to Video."""
        track_element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Empty Track"]),
            ],
        )

        kind = _determine_track_kind(track_element)

        assert kind == "Video"


class TestBuildTrackWithGaps:
    """Tests for the _build_track_with_gaps function."""

    def test_single_clip(self, default_frame_rate: float):
        """Test track with single clip at position 0."""
        track = otio.core.Track(name="Test Track", kind="Video")

        clip = otio.schema.Clip(name="Clip 1")
        clip.source_range = otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, default_frame_rate),
            duration=otio.opentime.RationalTime(24, default_frame_rate),
        )

        item_data = [(0.0, 1.0, clip)]
        _build_track_with_gaps(track, item_data, default_frame_rate)

        assert len(track) == 1
        assert track[0].name == "Clip 1"

    def test_multiple_clips_with_gaps(self, default_frame_rate: float):
        """Test track with multiple clips and gaps between them."""
        track = otio.core.Track(name="Test Track", kind="Video")

        clip1 = otio.schema.Clip(name="Clip 1")
        clip1.source_range = otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, default_frame_rate),
            duration=otio.opentime.RationalTime(24, default_frame_rate),
        )

        clip2 = otio.schema.Clip(name="Clip 2")
        clip2.source_range = otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, default_frame_rate),
            duration=otio.opentime.RationalTime(24, default_frame_rate),
        )

        # Clip 1 at position 0, Clip 2 at position 3 (gap of 2 seconds)
        item_data = [(0.0, 1.0, clip1), (3.0, 1.0, clip2)]
        _build_track_with_gaps(track, item_data, default_frame_rate)

        # Should have: clip1, gap, clip2
        assert len(track) == 3
        assert track[0].name == "Clip 1"
        assert isinstance(track[1], otio.schema.Gap)
        assert track[2].name == "Clip 2"

    def test_consecutive_clips(self, default_frame_rate: float):
        """Test track with consecutive clips (no gaps)."""
        track = otio.core.Track(name="Test Track", kind="Video")

        clip1 = otio.schema.Clip(name="Clip 1")
        clip1.source_range = otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, default_frame_rate),
            duration=otio.opentime.RationalTime(24, default_frame_rate),
        )

        clip2 = otio.schema.Clip(name="Clip 2")
        clip2.source_range = otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, default_frame_rate),
            duration=otio.opentime.RationalTime(24, default_frame_rate),
        )

        # Clip 1 at position 0 (length 1s), Clip 2 at position 1 (no gap)
        item_data = [(0.0, 1.0, clip1), (1.0, 1.0, clip2)]
        _build_track_with_gaps(track, item_data, default_frame_rate)

        # Should have: clip1, clip2 (no gap)
        assert len(track) == 2


class TestConvertTrack:
    """Tests for the convert_track function."""

    def test_track_conversion(self, default_frame_rate: float):
        """Test basic track conversion."""
        track_element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Test Track"]),
                rpp.Element(
                    "ITEM",
                    [],
                    [
                        rpp.Element("POSITION", [0.0]),
                        rpp.Element("LENGTH", [1.0]),
                        rpp.Element("NAME", ["Clip 1"]),
                        rpp.Element(
                            "SOURCE",
                            ["VIDEO"],
                            [
                                rpp.Element("FILE", ["test.mp4"]),
                            ],
                        ),
                    ],
                ),
            ],
        )

        track = convert_track(track_element, frame_rate=default_frame_rate)

        assert track is not None
        assert isinstance(track, otio.core.Track)
        assert track.name == "Test Track"

    def test_track_name(self, default_frame_rate: float):
        """Test track name is extracted correctly."""
        track_element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Film Grain"]),
            ],
        )

        track = convert_track(track_element, frame_rate=default_frame_rate)

        assert track is not None
        assert track.name == "Film Grain"

    def test_track_kind(self, default_frame_rate: float):
        """Test track kind is set correctly."""
        track_element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Audio Track"]),
                rpp.Element(
                    "ITEM",
                    [],
                    [
                        rpp.Element("POSITION", [0.0]),
                        rpp.Element("LENGTH", [1.0]),
                        rpp.Element("SOURCE", ["WAV"]),
                    ],
                ),
            ],
        )

        track = convert_track(track_element, frame_rate=default_frame_rate)

        assert track is not None
        assert track.kind == "Audio"

    def test_track_metadata(self, default_frame_rate: float):
        """Test track metadata is set."""
        track_element = rpp.Element(
            "TRACK",
            ["{test-uuid}"],
            [
                rpp.Element("NAME", ["Test Track"]),
            ],
        )

        track = convert_track(track_element, frame_rate=default_frame_rate)

        assert track is not None
        assert "RPP_OTIO" in track.metadata
        # TrackUUID includes the braces from the RPP element
        assert track.metadata["RPP_OTIO"]["TrackUUID"] == "{test-uuid}"
        assert track.metadata["RPP_OTIO"]["OriginalName"] == "Test Track"

    def test_empty_track(self, default_frame_rate: float):
        """Test conversion of empty track (no items)."""
        track_element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Empty Track"]),
            ],
        )

        track = convert_track(track_element, frame_rate=default_frame_rate)

        assert track is not None
        assert len(track) == 0
        assert track.name == "Empty Track"

    def test_track_with_multiple_items(self, default_frame_rate: float):
        """Test track with multiple items."""
        track_element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Multi Clip Track"]),
                rpp.Element(
                    "ITEM",
                    [],
                    [
                        rpp.Element("POSITION", [0.0]),
                        rpp.Element("LENGTH", [1.0]),
                        rpp.Element("NAME", ["Clip 1"]),
                        rpp.Element(
                            "SOURCE",
                            ["VIDEO"],
                            [
                                rpp.Element("FILE", ["clip1.mp4"]),
                            ],
                        ),
                    ],
                ),
                rpp.Element(
                    "ITEM",
                    [],
                    [
                        rpp.Element("POSITION", [2.0]),
                        rpp.Element("LENGTH", [1.0]),
                        rpp.Element("NAME", ["Clip 2"]),
                        rpp.Element(
                            "SOURCE",
                            ["VIDEO"],
                            [
                                rpp.Element("FILE", ["clip2.mp4"]),
                            ],
                        ),
                    ],
                ),
            ],
        )

        track = convert_track(track_element, frame_rate=default_frame_rate)

        assert track is not None
        # Should have: clip1, gap, clip2
        assert len(track) == 3

    def test_audio_track_flag(self, default_frame_rate: float):
        """Test track conversion with is_audio_track flag."""
        track_element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Audio Track"]),
            ],
        )

        track = convert_track(
            track_element,
            frame_rate=default_frame_rate,
            is_audio_track=True,
        )

        assert track is not None
        assert track.kind == "Audio"
