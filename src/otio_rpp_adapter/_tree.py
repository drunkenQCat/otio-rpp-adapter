"""The adapter's private representation of blocks, field rows, and pipe text."""

from dataclasses import dataclass, field
from typing import Any, List, Sequence, Union

from otio_rpp_adapter import _rpp_native


@dataclass
class Element:
    tag: str
    attrib: Sequence[Any] = ()
    children: List[Union["Element", List[Any], str]] = field(default_factory=list)


def loads(text: str) -> Element:
    return _rpp_native.loads(Element, text)


def dumps(tree: Element) -> str:
    return _rpp_native.dumps(tree)
