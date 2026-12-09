"""
Tests for the effects metadata module.
"""

from otio_rpp_adapter.effects.metadata import (
    create_clip_metadata,
    create_track_metadata,
    create_timeline_metadata,
)
from otio_rpp_adapter.effects.factories import (
    create_resolve_effect,
    create_fairlight_effect,
    create_fairlight_eq_band,
    create_standard_video_effects,
    create_fairlight_audio_effects,
    create_all_effects_for_clip,
)
from otio_rpp_adapter.effects.constants import (
    STANDARD_VIDEO_EFFECTS,
    VIDEO_FADERS_TYPE,
)


class TestCreateClipMetadata:
    """Tests for the create_clip_metadata function."""

    def test_clip_metadata_creation(self):
        """Test clip metadata creation."""
        metadata = create_clip_metadata()

        assert isinstance(metadata, dict)
        assert "Resolve_OTIO" in metadata
        assert isinstance(metadata["Resolve_OTIO"], dict)


class TestCreateTrackMetadata:
    """Tests for the create_track_metadata function."""

    def test_track_metadata_creation(self):
        """Test track metadata creation."""
        metadata = create_track_metadata()

        assert isinstance(metadata, dict)
        assert "Resolve_OTIO" in metadata
        assert metadata["Resolve_OTIO"]["Locked"] is False


class TestCreateTimelineMetadata:
    """Tests for the create_timeline_metadata function."""

    def test_timeline_metadata_creation(self):
        """Test timeline metadata creation."""
        metadata = create_timeline_metadata()

        assert isinstance(metadata, dict)
        assert "Resolve_OTIO" in metadata
        assert metadata["Resolve_OTIO"]["Resolve OTIO Meta Version"] == "1.0"


class TestCreateResolveEffect:
    """Tests for the create_resolve_effect function."""

    def test_create_effect_basic(self):
        """Test basic effect creation."""
        effect = create_resolve_effect("Transform", 2)

        assert effect.effect_name == "Resolve Effect"
        assert effect.metadata["Resolve_OTIO"]["Effect Name"] == "Transform"
        assert effect.metadata["Resolve_OTIO"]["Type"] == 2
        assert effect.metadata["Resolve_OTIO"]["Enabled"] is True

    def test_create_effect_with_chinese_name(self):
        """Test effect creation with Chinese name."""
        effect = create_resolve_effect("Transform", 2, chinese_name="变换")

        assert effect.metadata["Resolve_OTIO"]["Name"] == "变换"

    def test_create_video_faders(self):
        """Test Video Faders effect creation."""
        effect = create_resolve_effect("Video Faders", VIDEO_FADERS_TYPE)

        assert effect.metadata["Resolve_OTIO"]["Effect Name"] == "Video Faders"
        assert effect.metadata["Resolve_OTIO"]["Type"] == VIDEO_FADERS_TYPE
        assert effect.metadata["Resolve_OTIO"]["Name"] == "视频推子"


class TestCreateFairlightEffect:
    """Tests for the create_fairlight_effect function."""

    def test_create_fairlight_volume(self):
        """Test Fairlight volume effect creation."""
        effect = create_fairlight_effect(
            "Fairlight Clip Volume and Fades", 62, chinese_name="音量"
        )

        assert (
            effect.metadata["Resolve_OTIO"]["Effect Name"]
            == "Fairlight Clip Volume and Fades"
        )
        assert effect.metadata["Resolve_OTIO"]["Type"] == 62

    def test_create_fairlight_pan(self):
        """Test Fairlight pan effect creation."""
        effect = create_fairlight_effect("Fairlight Clip Pan", 72, chinese_name="声像")

        assert effect.metadata["Resolve_OTIO"]["Effect Name"] == "Fairlight Clip Pan"
        assert effect.metadata["Resolve_OTIO"]["Type"] == 72


class TestCreateFairlightEqBand:
    """Tests for the create_fairlight_eq_band function."""

    def test_create_eq_band(self):
        """Test EQ band effect creation."""
        effect = create_fairlight_eq_band(index=1, enabled=True)

        assert (
            effect.metadata["Resolve_OTIO"]["Effect Name"] == "Fairlight Equaliser Band"
        )
        assert effect.metadata["Resolve_OTIO"]["Type"] == 63

        # Check parameters
        params = effect.metadata["Resolve_OTIO"]["Parameters"]
        assert len(params) == 1
        assert params[0]["Parameter Value"] == 1
        assert params[0]["Default Parameter Value"] == 1


class TestCreateStandardVideoEffects:
    """Tests for the create_standard_video_effects function."""

    def test_create_all_standard_effects(self):
        """Test creating all standard video effects."""
        effects = create_standard_video_effects()

        # Should have 7 effects
        assert len(effects) == 7

        # Check effect names
        effect_names = [e.metadata["Resolve_OTIO"]["Effect Name"] for e in effects]
        expected_names = [e["name"] for e in STANDARD_VIDEO_EFFECTS]
        assert effect_names == expected_names

    def test_video_faders_in_list(self):
        """Test Video Faders is in the effects list."""
        effects = create_standard_video_effects()

        video_faders_found = False
        for effect in effects:
            if effect.metadata["Resolve_OTIO"]["Effect Name"] == "Video Faders":
                video_faders_found = True
                break

        assert video_faders_found is True


class TestCreateFairlightAudioEffects:
    """Tests for the create_fairlight_audio_effects function."""

    def test_create_all_fairlight_effects(self):
        """Test creating all Fairlight audio effects."""
        effects = create_fairlight_audio_effects()

        # Should have 8 effects (4 main + 4 EQ bands)
        assert len(effects) == 8

    def test_eq_bands_included(self):
        """Test EQ bands are included in effects."""
        effects = create_fairlight_audio_effects()

        eq_band_count = 0
        for effect in effects:
            if (
                effect.metadata["Resolve_OTIO"]["Effect Name"]
                == "Fairlight Equaliser Band"
            ):
                eq_band_count += 1

        # Should have 4 EQ bands
        assert eq_band_count == 4


class TestCreateAllEffectsForClip:
    """Tests for the create_all_effects_for_clip function."""

    def test_video_effects(self):
        """Test effects for video track."""
        effects = create_all_effects_for_clip(is_audio_track=False)

        # Should have 7 standard video effects
        assert len(effects) == 7

    def test_audio_effects(self):
        """Test effects for audio track."""
        effects = create_all_effects_for_clip(is_audio_track=True)

        # Should have 15 effects (7 video + 8 audio)
        assert len(effects) == 15

    def test_video_faders_always_included(self):
        """Test Video Faders is always included."""
        effects_video = create_all_effects_for_clip(is_audio_track=False)
        effects_audio = create_all_effects_for_clip(is_audio_track=True)

        for effects in [effects_video, effects_audio]:
            video_faders_found = False
            for effect in effects:
                if effect.metadata["Resolve_OTIO"]["Effect Name"] == "Video Faders":
                    video_faders_found = True
                    break
            assert video_faders_found is True
