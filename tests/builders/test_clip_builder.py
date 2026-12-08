"""
Tests for the clip builder module.
"""

import opentimelineio as otio

from otio_rpp_adapter.builders.clip_builder import (
    create_gap,
    create_clip,
    _create_external_reference,
)
from otio_rpp_adapter.models.item_data import ItemData, FadeData


class TestCreateGap:
    """Tests for the create_gap function."""

    def test_gap_creation(self, default_frame_rate: float):
        """Test Gap object creation."""
        gap = create_gap(duration=1.0, frame_rate=default_frame_rate)

        assert isinstance(gap, otio.schema.Gap)
        assert gap.source_range is not None

    def test_gap_duration(self, default_frame_rate: float):
        """Test Gap duration is set correctly."""
        duration = 2.5
        gap = create_gap(duration=duration, frame_rate=default_frame_rate)

        # Duration should be in frames (duration * frame_rate)
        expected_duration_frames = duration * default_frame_rate
        assert gap.source_range.duration.value == expected_duration_frames

    def test_gap_source_range(self, default_frame_rate: float):
        """Test Gap source_range start_time is 0."""
        gap = create_gap(duration=1.0, frame_rate=default_frame_rate)

        assert gap.source_range.start_time.value == 0
        assert gap.source_range.start_time.rate == default_frame_rate

    def test_gap_with_different_frame_rates(self):
        """Test Gap creation with different frame rates."""
        gap_24 = create_gap(duration=1.0, frame_rate=24.0)
        gap_30 = create_gap(duration=1.0, frame_rate=30.0)

        assert gap_24.source_range.duration.rate == 24.0
        assert gap_30.source_range.duration.rate == 30.0
        # Duration in frames should be different
        assert gap_24.source_range.duration.value == 24.0
        assert gap_30.source_range.duration.value == 30.0


class TestCreateExternalReference:
    """Tests for the _create_external_reference function."""

    def test_external_reference_creation(self, default_frame_rate: float):
        """Test ExternalReference object creation."""
        ref = _create_external_reference(
            target_url="/path/to/file.mp4",
            duration=5.0,
            frame_rate=default_frame_rate,
        )

        assert isinstance(ref, otio.schema.ExternalReference)
        assert ref.target_url == "/path/to/file.mp4"

    def test_target_url(self, default_frame_rate: float):
        """Test target_url is set correctly."""
        url = "C:\\Users\\test\\file.mp4"
        ref = _create_external_reference(
            target_url=url,
            duration=5.0,
            frame_rate=default_frame_rate,
        )

        assert ref.target_url == url

    def test_available_range(self, default_frame_rate: float):
        """Test available_range is set correctly."""
        duration = 10.0
        ref = _create_external_reference(
            target_url="/test.mp4",
            duration=duration,
            frame_rate=default_frame_rate,
        )

        assert ref.available_range is not None
        assert ref.available_range.start_time.value == 0
        assert ref.available_range.duration.value == duration * default_frame_rate


class TestCreateClip:
    """Tests for the create_clip function."""

    def test_clip_creation(self, default_frame_rate: float):
        """Test Clip object creation."""
        item_data = ItemData(
            position=0.0,
            length=1.0,
            name="Test Clip",
        )

        clip = create_clip(item_data, frame_rate=default_frame_rate)

        assert isinstance(clip, otio.schema.Clip)
        assert clip.name == "Test Clip"

    def test_clip_name(self, default_frame_rate: float):
        """Test Clip name is set from item_data."""
        item_data = ItemData(
            position=0.0,
            length=1.0,
            name="My Clip",
        )

        clip = create_clip(item_data, frame_rate=default_frame_rate)

        assert clip.name == "My Clip"

    def test_clip_source_range(self, default_frame_rate: float):
        """Test Clip source_range is set correctly."""
        item_data = ItemData(
            position=0.0,
            length=2.0,
            source_offset=0.5,
        )

        clip = create_clip(item_data, frame_rate=default_frame_rate)

        assert clip.source_range is not None
        # Duration should be length * frame_rate
        assert clip.source_range.duration.value == 2.0 * default_frame_rate
        # Start time should be source_offset * frame_rate
        assert clip.source_range.start_time.value == 0.5 * default_frame_rate

    def test_clip_media_reference(self, default_frame_rate: float):
        """Test Clip media_reference is set from target_url."""
        item_data = ItemData(
            position=0.0,
            length=1.0,
            target_url="/path/to/file.mp4",
            available_duration=5.0,
        )

        clip = create_clip(item_data, frame_rate=default_frame_rate)

        assert clip.media_reference is not None
        assert isinstance(clip.media_reference, otio.schema.ExternalReference)
        assert clip.media_reference.target_url == "/path/to/file.mp4"

    def test_clip_missing_media_reference(self, default_frame_rate: float):
        """Test Clip uses MissingReference when no target_url."""
        item_data = ItemData(
            position=0.0,
            length=1.0,
            target_url="",
        )

        clip = create_clip(item_data, frame_rate=default_frame_rate)

        assert clip.media_reference is not None
        assert isinstance(clip.media_reference, otio.schema.MissingReference)

    def test_clip_metadata(self, default_frame_rate: float):
        """Test Clip metadata is set."""
        item_data = ItemData(
            position=0.0,
            length=1.0,
            name="Test Clip",
            source_type="VIDEO",
        )

        clip = create_clip(item_data, frame_rate=default_frame_rate)

        assert "RPP_OTIO" in clip.metadata
        assert clip.metadata["RPP_OTIO"]["Position"] == 0.0
        assert clip.metadata["RPP_OTIO"]["Length"] == 1.0
        assert clip.metadata["RPP_OTIO"]["SourceType"] == "VIDEO"

    def test_clip_with_fade_in(self, default_frame_rate: float):
        """Test Clip with fade-in metadata."""
        fade_in = FadeData(enabled=True, fade_length=0.5, preset=1.0)
        item_data = ItemData(
            position=0.0,
            length=1.0,
            fade_in=fade_in,
        )

        clip = create_clip(item_data, frame_rate=default_frame_rate)

        assert "RPP_OTIO" in clip.metadata
        assert "FadeIn" in clip.metadata["RPP_OTIO"]
        assert clip.metadata["RPP_OTIO"]["FadeIn"]["enabled"] is True
        assert clip.metadata["RPP_OTIO"]["FadeIn"]["fade_length"] == 0.5

    def test_clip_with_fade_out(self, default_frame_rate: float):
        """Test Clip with fade-out metadata."""
        fade_out = FadeData(enabled=True, fade_length=0.3, preset=1.1)
        item_data = ItemData(
            position=0.0,
            length=1.0,
            fade_out=fade_out,
        )

        clip = create_clip(item_data, frame_rate=default_frame_rate)

        assert "RPP_OTIO" in clip.metadata
        assert "FadeOut" in clip.metadata["RPP_OTIO"]
        assert clip.metadata["RPP_OTIO"]["FadeOut"]["enabled"] is True

    def test_clip_effects(self, default_frame_rate: float):
        """Test Clip has effects added."""
        item_data = ItemData(
            position=0.0,
            length=1.0,
            name="Test Clip",
        )

        clip = create_clip(item_data, frame_rate=default_frame_rate)

        # Should have effects (Video Faders, etc.)
        assert len(clip.effects) > 0

    def test_clip_audio_track(self, default_frame_rate: float):
        """Test Clip creation for audio track."""
        item_data = ItemData(
            position=0.0,
            length=1.0,
            name="Audio Clip",
            source_type="WAV",
            target_url="/audio/file.wav",
        )

        clip = create_clip(
            item_data, frame_rate=default_frame_rate, is_audio_track=True
        )

        assert isinstance(clip, otio.schema.Clip)
        assert clip.name == "Audio Clip"
        # Audio clips should have audio-specific effects
