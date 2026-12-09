"""Validate timing before conversion and report RPP data the mapping skips."""

import math

from otio_rpp_adapter._tree import Element
from otio_rpp_adapter.config import MEDIA_TYPES_CONFIG
from otio_rpp_adapter.diagnostics import location_for, warn_loss
from otio_rpp_adapter.parsers.item_parser import parse_fade_parameters
from otio_rpp_adapter.utils import find_all, get_value

_PROJECT_FIELDS = {"TRACK", "PROJOFFS", "TIMEMODE"}
_TRACK_FIELDS = {"ITEM", "NAME", "TRACKID", "EXT", "MUTESOLO"}
_ITEM_FIELDS = {"POSITION", "LENGTH", "SOFFS", "PLAYRATE", "NAME", "SOURCE", "FADEIN", "FADEOUT", "MUTE"}
_EXT_FIELDS = {"OTIO_RPP_ADAPTER_KIND", "OTIO_RPP_ADAPTER_END", "OTIO_RPP_ADAPTER_COMPANION"}


def _ignored_fields(node, mapped, location):
    ignored = set()
    for child in node.children:
        if isinstance(child, Element):
            if child.tag not in mapped:
                ignored.add(child.tag)
        elif isinstance(child, list):
            if child[0] not in mapped and not (
                child[0] in {"RIPPLE", "GROUPOVERRIDE", "TIMELOCKMODE"} and all(value == "0" for value in child[1:])
            ):
                ignored.add(child[0])
        else:
            ignored.add("pipe text")
    if ignored:
        warn_loss(location, "RPP fields or blocks omitted: " + ", ".join(sorted(ignored)))


def _number(node, field, location, default=None, minimum=None):
    values = find_all(node, field)
    if not values and default is not None:
        return default
    row = values[0] if values else None
    if not isinstance(row, list) or len(row) < 2:
        raise ValueError(f"{location}: expected a {field} field with a numeric value")
    try:
        value = float(row[1])
    except ValueError as exc:
        raise ValueError(f"{location}: invalid {field} value {row[1]!r}") from exc
    if not math.isfinite(value) or (minimum is not None and value < minimum):
        raise ValueError(f"{location}: invalid {field} value {row[1]!r}")
    return value


def _validate_item(item, location):
    position = _number(item, "POSITION", location, default=0.0, minimum=0.0)
    length = _number(item, "LENGTH", location)
    offset = _number(item, "SOFFS", location, default=0.0)
    if length <= 0 or not math.isfinite(offset + length) or not math.isfinite(position + length):
        raise ValueError(f"{location}: unsupported LENGTH for the source span")
    if _number(item, "PLAYRATE", location, default=1.0) != 1:
        raise ValueError(f"{location}: non-unit item PLAYRATE cannot be mapped to source timing")
    if any(find_all(item, tag) for tag in ("SM", "STRETCHMARKER", "STRETCHMARKERS")):
        raise ValueError(f"{location}: REAPER stretch markers require a time map")
    playrate = find_all(item, "PLAYRATE")
    if playrate and playrate[0][2:] != ["1", "0", "-1", "0", "0.0025"][:len(playrate[0]) - 2]:
        warn_loss(location, "PLAYRATE pitch or stretch settings are omitted")
    for fade in ("FADEIN", "FADEOUT"):
        found = find_all(item, fade)
        if found:
            fields = found[0]
            if parse_fade_parameters(fields) is None:
                warn_loss(location, f"unmapped {fade} parameters are omitted")
            elif isinstance(fields, list) and len(fields) > 8:
                warn_loss(location, f"extra {fade} fields are omitted")
    _ignored_fields(item, _ITEM_FIELDS, location)
    sources = find_all(item, "SOURCE")
    if len(sources) > 1:
        warn_loss(location, "alternate SOURCE blocks are omitted; the first source is used")
    if sources:
        source = sources[0]
        if not isinstance(source, Element) or not source.attrib:
            raise ValueError(f"{location}: expected a SOURCE block with a type")
        source_type = source.attrib[0]
        if source_type.upper() == "RPP_PROJECT":
            path = get_value(source, "FILE")
            reference = f"REAPER subproject {path!r}" if path else "REAPER subproject with no FILE"
            warn_loss(location, f"{reference} (SOURCE RPP_PROJECT) is kept as a missing-media clip")
        elif source_type != "EMPTY" and not MEDIA_TYPES_CONFIG.is_media(source_type):
            warn_loss(location, f"SOURCE {source_type!r} is exported to OTIO as a missing reference")
        elif source_type != "EMPTY" and not get_value(source, "FILE"):
            warn_loss(location, f"SOURCE {source_type!r} has no FILE mapping; using a missing reference")
        _ignored_fields(source, {"FILE"}, f"{location}/SOURCE {source_type!r}")


def validate_project(project, location):
    if project.tag != "REAPER_PROJECT":
        raise ValueError(f"{location}: expected a REAPER_PROJECT root block")
    if _number(project, "PLAYRATE", location, default=1.0) != 1:
        raise ValueError(f"{location}: non-unit project PLAYRATE cannot be mapped to clip timing")
    _number(project, "PROJOFFS", location, default=0.0)
    _ignored_fields(project, _PROJECT_FIELDS, location)
    for track_index, track in enumerate(find_all(project, "TRACK")):
        if not isinstance(track, Element):
            raise ValueError(f"{location}/TRACK[{track_index + 1}]: expected a TRACK block")
        track_location = location_for(location, "TRACK", track_index, get_value(track, "NAME", ""))
        _ignored_fields(track, _TRACK_FIELDS, track_location)
        mute_solo = find_all(track, "MUTESOLO")
        if mute_solo and isinstance(mute_solo[0], list) and any(value != "0" for value in mute_solo[0][2:]):
            warn_loss(track_location, "MUTESOLO solo or solo-defeat settings are omitted")
        for extension in find_all(track, "EXT"):
            if isinstance(extension, Element):
                _ignored_fields(extension, _EXT_FIELDS, f"{track_location}/EXT")
        for item_index, item in enumerate(find_all(track, "ITEM")):
            if not isinstance(item, Element):
                raise ValueError(f"{track_location}/ITEM[{item_index + 1}]: expected an ITEM block")
            _validate_item(item, location_for(track_location, "ITEM", item_index, get_value(item, "NAME", "")))
