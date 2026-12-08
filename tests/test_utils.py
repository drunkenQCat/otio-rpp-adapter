"""
Tests for the utils module.
"""

import rpp

from otio_rpp_adapter.utils import (
    get_value,
    get_element,
    find_all,
    to_float,
    to_str,
)


class TestFindAll:
    """Tests for the find_all function."""

    def test_find_all_elements(self):
        """Test finding all matching elements."""
        element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("ITEM", [], []),
                rpp.Element("ITEM", [], []),
                rpp.Element("NAME", ["Test"]),
            ],
        )

        items = find_all(element, "ITEM")

        assert len(items) == 2

    def test_find_all_no_matches(self):
        """Test finding elements with no matches."""
        element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Test"]),
            ],
        )

        items = find_all(element, "ITEM")

        assert len(items) == 0

    def test_find_all_none_element(self):
        """Test find_all with None element."""
        result = find_all(None, "ITEM")

        assert result == []


class TestGetElement:
    """Tests for the get_element function."""

    def test_get_element_found(self):
        """Test getting an existing element."""
        element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Test Track"]),
                rpp.Element("ITEM", [], []),
            ],
        )

        name_elem = get_element(element, "NAME")

        assert name_elem is not None
        assert name_elem.tag == "NAME"

    def test_get_element_not_found(self):
        """Test getting a non-existing element."""
        element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Test"]),
            ],
        )

        item_elem = get_element(element, "ITEM")

        assert item_elem is None

    def test_get_element_none_element(self):
        """Test get_element with None parent."""
        result = get_element(None, "NAME")

        assert result is None

    def test_get_element_list_child(self):
        """Test getting element that is a list."""
        element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                ["NAME", "Test Track"],
            ],
        )

        name_elem = get_element(element, "NAME")

        assert name_elem is not None
        assert isinstance(name_elem, list)
        assert name_elem[0] == "NAME"


class TestGetValue:
    """Tests for the get_value function."""

    def test_get_value_found(self):
        """Test getting an existing value."""
        element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Test Track"]),
            ],
        )

        value = get_value(element, "NAME")

        assert value == "Test Track"

    def test_get_value_not_found(self):
        """Test getting a non-existing value."""
        element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                rpp.Element("NAME", ["Test"]),
            ],
        )

        value = get_value(element, "POSITION")

        assert value is None

    def test_get_value_default(self):
        """Test getting value with default."""
        element = rpp.Element("TRACK", ["{123}"], [])

        value = get_value(element, "POSITION", default=0.0)

        assert value == 0.0

    def test_get_value_none_element(self):
        """Test get_value with None parent."""
        value = get_value(None, "NAME", default="default")

        assert value == "default"

    def test_get_value_list_child(self):
        """Test getting value from list child."""
        element = rpp.Element(
            "TRACK",
            ["{123}"],
            [
                ["POSITION", 10.5],
            ],
        )

        value = get_value(element, "POSITION")

        assert value == 10.5


class TestToStr:
    """Tests for the to_str function."""

    def test_to_str_string_input(self):
        """Test to_str with string input."""
        result = to_str("hello")

        assert result == "hello"

    def test_to_str_none_input(self):
        """Test to_str with None input."""
        result = to_str(None)

        assert result == ""

    def test_to_str_default(self):
        """Test to_str with custom default."""
        result = to_str(None, default="default_value")

        assert result == "default_value"

    def test_to_str_number_input(self):
        """Test to_str with number input."""
        result = to_str(123)

        assert result == "123"


class TestToFloat:
    """Tests for the to_float function."""

    def test_to_float_string_input(self):
        """Test to_float with string input."""
        result = to_float("10.5")

        assert result == 10.5

    def test_to_float_none_input(self):
        """Test to_float with None input."""
        result = to_float(None)

        assert result == 0.0

    def test_to_float_default(self):
        """Test to_float with custom default."""
        result = to_float(None, default=5.0)

        assert result == 5.0

    def test_to_float_invalid_string(self):
        """Test to_float with invalid string."""
        result = to_float("invalid")

        assert result == 0.0

    def test_to_float_number_input(self):
        """Test to_float with number input."""
        result = to_float(10)

        assert result == 10.0

    def test_to_float_zero(self):
        """Test to_float with zero."""
        result = to_float(0)

        assert result == 0.0
