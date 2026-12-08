"""
Tests for the item parser module.
"""

import rpp

from otio_rpp_adapter.parsers.item_parser import parse_item_data, parse_fade_parameters
from otio_rpp_adapter.models.item_data import ItemData


class TestParseItemData:
    """Tests for the parse_item_data function."""

    def test_basic_item_parsing(self):
        """Test basic ITEM element parsing."""
        item = rpp.Element(
            "ITEM",
            [],
            [
                rpp.Element("POSITION", [0.0]),
                rpp.Element("LENGTH", [1.0]),
                rpp.Element("NAME", ["Test Clip"]),
            ],
        )

        data = parse_item_data(item)

        assert isinstance(data, ItemData)
        assert data.position == 0.0
        assert data.length == 1.0
        assert data.name == "Test Clip"

    def test_item_with_position_and_length(self):
        """Test ITEM with position and length values."""
        item = rpp.Element(
            "ITEM",
            [],
            [
                rpp.Element("POSITION", [10.5]),
                rpp.Element("LENGTH", [2.5]),
            ],
        )

        data = parse_item_data(item)

        assert data.position == 10.5
        assert data.length == 2.5

    def test_item_with_source_offset(self):
        """Test ITEM with source offset (SOFFS)."""
        item = rpp.Element(
            "ITEM",
            [],
            [
                rpp.Element("POSITION", [0.0]),
                rpp.Element("LENGTH", [1.0]),
                rpp.Element("SOFFS", [0.625]),
            ],
        )

        data = parse_item_data(item)

        assert data.source_offset == 0.625

    def test_item_with_name(self):
        """Test ITEM with name."""
        item = rpp.Element(
            "ITEM",
            [],
            [
                rpp.Element("POSITION", [0.0]),
                rpp.Element("LENGTH", [1.0]),
                rpp.Element("NAME", ["Film Grain-.mp4"]),
            ],
        )

        data = parse_item_data(item)

        assert data.name == "Film Grain-.mp4"

    def test_item_with_source_file(self):
        """Test ITEM with SOURCE FILE element."""
        item = rpp.Element(
            "ITEM",
            [],
            [
                rpp.Element("POSITION", [0.0]),
                rpp.Element("LENGTH", [1.0]),
                rpp.Element("NAME", ["test.mp4"]),
                rpp.Element(
                    "SOURCE",
                    ["VIDEO"],
                    [
                        rpp.Element("FILE", ["Audio Files\\test.mp4"]),
                    ],
                ),
            ],
        )

        data = parse_item_data(item)

        assert data.target_url == "Audio Files\\test.mp4"
        assert data.source_type == "VIDEO"

    def test_item_without_name_uses_filename(self):
        """Test ITEM without name uses filename as fallback."""
        item = rpp.Element(
            "ITEM",
            [],
            [
                rpp.Element("POSITION", [0.0]),
                rpp.Element("LENGTH", [1.0]),
                rpp.Element(
                    "SOURCE",
                    ["VIDEO"],
                    [
                        rpp.Element("FILE", ["Audio Files\\my_clip.mp4"]),
                    ],
                ),
            ],
        )

        data = parse_item_data(item)

        # Should use filename as name
        assert data.name == "my_clip.mp4"

    def test_item_with_fade_in(self):
        """Test ITEM with FADEIN element."""
        # FADEIN format: [tag, preset, original_fade_length, crossfade_length, ...]
        item = rpp.Element(
            "ITEM",
            [],
            [
                rpp.Element("POSITION", [0.0]),
                rpp.Element("LENGTH", [1.0]),
                rpp.Element("FADEIN", ["FADEIN", 1.1, 0.0, 0.333, 0.0, 1.0, 0.0, 0.0]),
            ],
        )

        data = parse_item_data(item)

        assert data.fade_in is not None
        assert data.fade_in.enabled is True
        assert data.fade_in.preset == 1.1
        assert data.fade_in.crossfade_length == 0.333

    def test_item_with_fade_out(self):
        """Test ITEM with FADEOUT element."""
        item = rpp.Element(
            "ITEM",
            [],
            [
                rpp.Element("POSITION", [0.0]),
                rpp.Element("LENGTH", [1.0]),
                rpp.Element(
                    "FADEOUT", ["FADEOUT", 1.1, 0.0, 0.333, 0.0, 1.0, 0.0, 0.0]
                ),
            ],
        )

        data = parse_item_data(item)

        assert data.fade_out is not None
        assert data.fade_out.enabled is True
        assert data.fade_out.preset == 1.1

    def test_item_with_crossfade(self):
        """Test ITEM with crossfade (crossfade_length > 0)."""
        item = rpp.Element(
            "ITEM",
            [],
            [
                rpp.Element("POSITION", [4.0]),
                rpp.Element("LENGTH", [1.0]),
                rpp.Element(
                    "FADEOUT", ["FADEOUT", 1.1, 0.0, 0.333, 0.0, 1.0, 0.0, 0.0]
                ),
            ],
        )

        data = parse_item_data(item)

        assert data.fade_out is not None
        assert data.fade_out.is_crossfade is True
        assert data.fade_out.fade_length == 0.333

    def test_item_without_fades(self):
        """Test ITEM without FADEIN/FADEOUT elements."""
        item = rpp.Element(
            "ITEM",
            [],
            [
                rpp.Element("POSITION", [0.0]),
                rpp.Element("LENGTH", [1.0]),
                rpp.Element("NAME", ["No Fades"]),
            ],
        )

        data = parse_item_data(item)

        assert data.fade_in is None
        assert data.fade_out is None

    def test_item_with_zero_fade(self):
        """Test ITEM with zero-length fade."""
        item = rpp.Element(
            "ITEM",
            [],
            [
                rpp.Element("POSITION", [0.0]),
                rpp.Element("LENGTH", [1.0]),
                rpp.Element("FADEIN", ["FADEIN", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
            ],
        )

        data = parse_item_data(item)

        assert data.fade_in is not None
        assert data.fade_in.enabled is False
        assert data.fade_in.fade_length == 0.0


class TestParseFadeParameters:
    """Tests for the parse_fade_parameters function."""

    def test_fade_in_linear(self):
        """Test linear fade-in parsing."""
        # FADEIN 0 0 0 0 0 0 0 - linear, no fade
        value = ["FADEIN", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        result = parse_fade_parameters(value)

        assert result is not None
        assert result.preset == 0.0
        assert result.enabled is False

    def test_fade_in_scurve(self):
        """Test S-curve fade-in parsing."""
        # FADEIN 1 0.5 0 0 0 0 0 - S-curve, 0.5s fade
        value = ["FADEIN", 1.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0]
        result = parse_fade_parameters(value)

        assert result is not None
        assert result.preset == 1.0
        assert result.original_fade_length == 0.5
        assert result.fade_length == 0.5
        assert result.enabled is True

    def test_fade_out_parameters(self):
        """Test fade-out parameter parsing."""
        # FADEOUT 1.1 0 0.333 0 1 0 0 - crossfade
        value = ["FADEOUT", 1.1, 0.0, 0.333, 0.0, 1.0, 0.0, 0.0]
        result = parse_fade_parameters(value)

        assert result is not None
        assert result.preset == 1.1
        assert result.crossfade_length == 0.333
        assert result.is_crossfade is True
        assert result.fade_length == 0.333

    def test_crossfade_detection(self):
        """Test crossfade is detected when crossfade_length > 0."""
        # With crossfade
        value_cross = ["FADEIN", 1.1, 0.0, 0.333, 0.0, 1.0, 0.0, 0.0]
        result_cross = parse_fade_parameters(value_cross)

        assert result_cross is not None
        assert result_cross.is_crossfade is True
        assert result_cross.fade_length == 0.333

        # Without crossfade
        value_no_cross = ["FADEIN", 1.1, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0]
        result_no_cross = parse_fade_parameters(value_no_cross)

        assert result_no_cross is not None
        assert result_no_cross.is_crossfade is False
        assert result_no_cross.fade_length == 0.5

    def test_zero_fade_length(self):
        """Test fade with zero length is disabled."""
        value = ["FADEIN", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        result = parse_fade_parameters(value)

        assert result is not None
        assert result.enabled is False
        assert result.fade_length == 0.0

    def test_none_value(self):
        """Test handling of None value."""
        result = parse_fade_parameters(None)
        assert result is None

    def test_insufficient_parameters(self):
        """Test handling of insufficient parameters."""
        # Less than 7 values
        value = ["FADEIN", 1.0, 0.5]
        result = parse_fade_parameters(value)

        # Should return None for insufficient parameters
        assert result is None

    def test_string_format_input(self):
        """Test parsing string format input."""
        # String format doesn't include the tag name
        value = "1.1 0.5 0.0 0.0 0.0 0.0 0.0"
        result = parse_fade_parameters(value)

        assert result is not None
        assert result.preset == 1.1
        assert result.original_fade_length == 0.5
