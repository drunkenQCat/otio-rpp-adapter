"""
Tests for ItemData model.
"""

from otio_rpp_adapter.models.item_data import ItemData, FadeData


class TestItemData:
    """Tests for the ItemData dataclass."""

    def test_default_values(self):
        """Test ItemData default values."""
        item = ItemData()

        assert item.position == 0.0
        assert item.length == 0.0
        assert item.name == ""
        assert item.source_offset == 0.0
        assert item.target_url == ""
        assert item.available_duration == 0.0
        assert item.source_type == ""
        assert item.fade_in is None
        assert item.fade_out is None

    def test_create_with_values(self):
        """Test creating ItemData with custom values."""
        fade_in = FadeData(enabled=True, fade_length=0.5)
        fade_out = FadeData(enabled=True, fade_length=0.3)

        item = ItemData(
            position=10.5,
            length=2.0,
            name="Test Clip",
            source_offset=0.5,
            target_url="/path/to/file.mp4",
            available_duration=5.0,
            source_type="VIDEO",
            fade_in=fade_in,
            fade_out=fade_out,
        )

        assert item.position == 10.5
        assert item.length == 2.0
        assert item.name == "Test Clip"
        assert item.source_offset == 0.5
        assert item.target_url == "/path/to/file.mp4"
        assert item.available_duration == 5.0
        assert item.source_type == "VIDEO"
        assert item.fade_in is not None
        assert item.fade_in.enabled is True
        assert item.fade_out is not None
        assert item.fade_out.enabled is True

    def test_asdict(self):
        """Test converting ItemData to dictionary."""
        from dataclasses import asdict

        item = ItemData(
            position=5.0,
            length=1.5,
            name="Audio Clip",
            target_url="/audio/file.wav",
            source_type="WAV",
        )

        item_dict = asdict(item)

        assert isinstance(item_dict, dict)
        assert item_dict["position"] == 5.0
        assert item_dict["length"] == 1.5
        assert item_dict["name"] == "Audio Clip"
        assert item_dict["target_url"] == "/audio/file.wav"
        assert item_dict["source_type"] == "WAV"

    def test_with_fade_in_only(self):
        """Test ItemData with only fade-in."""
        fade_in = FadeData(enabled=True, fade_length=0.5)

        item = ItemData(
            position=0.0,
            length=1.0,
            name="Fade In Clip",
            fade_in=fade_in,
        )

        assert item.fade_in is not None
        assert item.fade_in.enabled is True
        assert item.fade_out is None

    def test_with_fade_out_only(self):
        """Test ItemData with only fade-out."""
        fade_out = FadeData(enabled=True, fade_length=0.3)

        item = ItemData(
            position=0.0,
            length=1.0,
            name="Fade Out Clip",
            fade_out=fade_out,
        )

        assert item.fade_in is None
        assert item.fade_out is not None
        assert item.fade_out.enabled is True

    def test_with_both_fades(self):
        """Test ItemData with both fade-in and fade-out."""
        fade_in = FadeData(enabled=True, fade_length=0.5)
        fade_out = FadeData(enabled=True, fade_length=0.3)

        item = ItemData(
            position=0.0,
            length=1.0,
            name="Both Fades Clip",
            fade_in=fade_in,
            fade_out=fade_out,
        )

        assert item.fade_in is not None
        assert item.fade_out is not None
        assert item.fade_in.enabled is True
        assert item.fade_out.enabled is True

    def test_without_fades(self):
        """Test ItemData without any fades."""
        item = ItemData(
            position=0.0,
            length=1.0,
            name="No Fades Clip",
        )

        assert item.fade_in is None
        assert item.fade_out is None
