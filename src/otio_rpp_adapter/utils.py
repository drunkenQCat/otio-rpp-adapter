"""
Utility functions for the RPP adapter.

This module provides low-level utilities for accessing RPP elements
and converting values to proper types.
"""

from typing import Any, List, Optional, Union

from otio_rpp_adapter._tree import Element


def get_value(
    element: Optional[Element],
    tag: str,
    default: Any = None,
) -> Any:
    """
    Get the value of a child element by tag.

    Handles both Element children and list children.

    Args:
        element: The parent element.
        tag: The tag to search for.
        default: Default value if not found.

    Returns:
        The value or default.
    """
    if element is None:
        return default

    child = get_element(element, tag)
    if child is None:
        return default

    if isinstance(child, list):
        return child[1] if len(child) > 1 else default
    elif isinstance(child, Element):
        return child.attrib[0] if child.attrib else default
    return default


def get_element(
    element: Optional[Element],
    tag: str,
) -> Optional[Any]:
    """
    Get a child element by tag.

    Args:
        element: The parent element.
        tag: The tag to search for.

    Returns:
        The child element (Element or list) or None.
    """
    if element is None:
        return None

    for child in element.children:
        if isinstance(child, list) and len(child) > 0 and child[0] == tag:
            return child
        elif isinstance(child, Element) and child.tag == tag:
            return child
    return None


def find_all(
    element: Optional[Element],
    tag: str,
) -> List[Union[Element, list]]:
    """
    Find all child elements with the given tag.

    Args:
        element: The parent element.
        tag: The tag to search for.

    Returns:
        List of matching elements.
    """
    if element is None:
        return []
    return [
        child
        for child in element.children
        if (isinstance(child, Element) and child.tag == tag)
        or (isinstance(child, list) and child and child[0] == tag)
    ]


def to_float(value: Any, default: float = 0.0) -> float:
    """Convert a value to float safely."""
    if value is None:
        return default
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def to_str(value: Any, default: str = "") -> str:
    """Convert a value to string safely."""
    if value is None:
        return default
    return str(value)
