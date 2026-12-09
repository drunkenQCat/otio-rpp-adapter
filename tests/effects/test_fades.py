"""
Tests for the fades module.
"""

import opentimelineio as otio

from otio_rpp_adapter.effects.fades import (
    update_video_faders_for_fade,
    apply_fades_to_clip,
    _map_fade_shape,
)
from otio_rpp_adapter.models.item_data import FadeData
from otio_rpp_adapter.effects.factories import create_resolve_effect
from otio_rpp_adapter.effects.constants import VIDEO_FADERS_TYPE


class TestUpdateVideoFadersForFade:
    """Tests for the update_video_faders_for_fade function."""

    def test_fade_in_update(self, default_frame_rate: float):
        """Test updating effect with fade-in parameters."""
        # Create Video Faders effect
        effect = create_resolve_effect("Video Faders", VIDEO_FADERS_TYPE)

        fade_data = FadeData(
            enabled=True,
            preset=1.0,
            fade_length=0.5,
        )

        update_video_faders_for_fade(effect, "in", fade_data)

        resolve_metadata = effect.metadata["Resolve_OTIO"]
        assert resolve_metadata["FadeInDuration"] == 0.5
        assert resolve_metadata["FadeInShape"] == "S-Curve"
        assert resolve_metadata["FadeInEnabled"] is True

    def test_fade_out_update(self, default_frame_rate: float):
        """Test updating effect with fade-out parameters."""
        effect = create_resolve_effect("Video Faders", VIDEO_FADERS_TYPE)

        fade_data = FadeData(
            enabled=True,
            preset=0.0,
            fade_length=0.3,
        )

        update_video_faders_for_fade(effect, "out", fade_data)

        resolve_metadata = effect.metadata["Resolve_OTIO"]
        assert resolve_metadata["FadeOutDuration"] == 0.3
        assert resolve_metadata["FadeOutShape"] == "Linear"
        assert resolve_metadata["FadeOutEnabled"] is True

    def test_disabled_fade(self, default_frame_rate: float):
        """Test that disabled fade doesn't update effect."""
        effect = create_resolve_effect("Video Faders", VIDEO_FADERS_TYPE)

        fade_data = FadeData(
            enabled=False,
            fade_length=0.0,
        )

        update_video_faders_for_fade(effect, "in", fade_data)

        # Should not add fade metadata for disabled fade
        resolve_metadata = effect.metadata["Resolve_OTIO"]
        assert "FadeInDuration" not in resolve_metadata


class TestMapFadeShape:
    """Tests for the _map_fade_shape function."""

    def test_linear_shape(self):
        """Test linear shape mapping (preset 0)."""
        assert _map_fade_shape(0) == "Linear"

    def test_scurve_shape(self):
        """Test S-curve shape mapping (preset 1)."""
        assert _map_fade_shape(1) == "S-Curve"

    def test_exponential_shape(self):
        """Test exponential shape mapping (preset 2)."""
        assert _map_fade_shape(2) == "Exponential"

    def test_logarithmic_shape(self):
        """Test logarithmic shape mapping (preset 3)."""
        assert _map_fade_shape(3) == "Logarithmic"

    def test_inverted_scurve_shape(self):
        """Test inverted S-curve shape mapping (preset 4)."""
        assert _map_fade_shape(4) == "Inverted S-Curve"

    def test_fast_in_shape(self):
        """Test fast in shape mapping (preset 5)."""
        assert _map_fade_shape(5) == "Fast In"

    def test_fast_out_shape(self):
        """Test fast out shape mapping (preset 6)."""
        assert _map_fade_shape(6) == "Fast Out"

    def test_unknown_shape_defaults_to_linear(self):
        """Test unknown shape defaults to Linear."""
        assert _map_fade_shape(99) == "Linear"
        assert _map_fade_shape(-1) == "Linear"


class TestApplyFadesToClip:
    """Tests for the apply_fades_to_clip function."""

    def test_apply_fade_in(self, default_frame_rate: float):
        """Test applying fade-in to clip."""
        # Create clip with Video Faders effect
        clip = otio.schema.Clip(name="Test Clip")
        clip.source_range = otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, default_frame_rate),
            duration=otio.opentime.RationalTime(24, default_frame_rate),
        )

        # Add Video Faders effect
        video_faders = create_resolve_effect("Video Faders", VIDEO_FADERS_TYPE)
        clip.effects.append(video_faders)

        fade_in = FadeData(
            enabled=True,
            preset=1.0,
            fade_length=0.5,
        )

        apply_fades_to_clip(clip, fade_in=fade_in)

        # Find Video Faders effect and check metadata
        for effect in clip.effects:
            effect_name = effect.metadata.get("Resolve_OTIO", {}).get("Effect Name")
            if effect_name == "Video Faders":
                resolve_metadata = effect.metadata["Resolve_OTIO"]
                assert "FadeInDuration" in resolve_metadata
                assert resolve_metadata["FadeInDuration"] == 0.5
                break

    def test_apply_fade_out(self, default_frame_rate: float):
        """Test applying fade-out to clip."""
        clip = otio.schema.Clip(name="Test Clip")
        clip.source_range = otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, default_frame_rate),
            duration=otio.opentime.RationalTime(24, default_frame_rate),
        )

        video_faders = create_resolve_effect("Video Faders", VIDEO_FADERS_TYPE)
        clip.effects.append(video_faders)

        fade_out = FadeData(
            enabled=True,
            preset=0.0,
            fade_length=0.3,
        )

        apply_fades_to_clip(clip, fade_out=fade_out)

        for effect in clip.effects:
            effect_name = effect.metadata.get("Resolve_OTIO", {}).get("Effect Name")
            if effect_name == "Video Faders":
                resolve_metadata = effect.metadata["Resolve_OTIO"]
                assert "FadeOutDuration" in resolve_metadata
                assert resolve_metadata["FadeOutDuration"] == 0.3
                break

    def test_apply_both_fades(self, default_frame_rate: float):
        """Test applying both fade-in and fade-out to clip."""
        clip = otio.schema.Clip(name="Test Clip")
        clip.source_range = otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, default_frame_rate),
            duration=otio.opentime.RationalTime(24, default_frame_rate),
        )

        video_faders = create_resolve_effect("Video Faders", VIDEO_FADERS_TYPE)
        clip.effects.append(video_faders)

        fade_in = FadeData(enabled=True, preset=1.0, fade_length=0.5)
        fade_out = FadeData(enabled=True, preset=0.0, fade_length=0.3)

        apply_fades_to_clip(clip, fade_in=fade_in, fade_out=fade_out)

        for effect in clip.effects:
            effect_name = effect.metadata.get("Resolve_OTIO", {}).get("Effect Name")
            if effect_name == "Video Faders":
                resolve_metadata = effect.metadata["Resolve_OTIO"]
                assert "FadeInDuration" in resolve_metadata
                assert "FadeOutDuration" in resolve_metadata
                assert resolve_metadata["FadeInDuration"] == 0.5
                assert resolve_metadata["FadeOutDuration"] == 0.3
                break
