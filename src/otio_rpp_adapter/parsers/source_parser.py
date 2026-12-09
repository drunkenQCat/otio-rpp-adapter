"""
Source element parser.
"""

from typing import Union

from otio_rpp_adapter._tree import Element

from otio_rpp_adapter.models import SourceTypeInfo
from otio_rpp_adapter.config import MEDIA_TYPES_CONFIG
from otio_rpp_adapter.utils import find_all


def parse_source_element(
    source_element: Union[Element, list, None],
) -> SourceTypeInfo:
    """
    Parse a SOURCE element and extract type and file information.

    Args:
        source_element: The SOURCE element from RPP.

    Returns:
        SourceTypeInfo with extracted information.
    """
    if source_element is None:
        return SourceTypeInfo()

    # Get source type
    if isinstance(source_element, list) and len(source_element) > 1:
        source_type = str(source_element[1])
    elif isinstance(source_element, Element) and source_element.attrib:
        source_type = str(source_element.attrib[0])
    else:
        source_type = ""

    # Get file path for media references
    file_path = ""
    if MEDIA_TYPES_CONFIG.is_media(source_type):
        # Only Element supports findall, not list
        if isinstance(source_element, Element):
            file_elements = find_all(source_element, "FILE")
            if file_elements:
                file_element = file_elements[0]
                if isinstance(file_element, list) and len(file_element) > 1:
                    file_path = str(file_element[1])
                elif isinstance(file_element, Element) and file_element.attrib:
                    file_path = str(file_element.attrib[0])

    return SourceTypeInfo(
        source_type=source_type,
        file_path=file_path,
    )
