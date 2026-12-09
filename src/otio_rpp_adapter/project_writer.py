"""Map OTIO editorial timing to REAPER project, track and item blocks."""

import math
from pathlib import PureWindowsPath
from urllib.parse import unquote, urlsplit
from uuid import NAMESPACE_URL, UUID, uuid5

import opentimelineio as otio

from otio_rpp_adapter._tree import Element
from otio_rpp_adapter.config import DEFAULTS, MEDIA_TYPES_CONFIG
from otio_rpp_adapter.diagnostics import location_for, warn_loss
from otio_rpp_adapter.effects.constants import FADE_SHAPE_MAP
from otio_rpp_adapter.timecode import timecode_row

_SOURCE_TYPES = {
    ".wav": "WAVE",
    ".wave": "WAVE",
    ".mp3": "MP3",
    ".flac": "FLAC",
    ".ogg": "OGG",
    ".mid": "MIDI",
    ".midi": "MIDI",
    ".aif": "AIFF",
    ".aiff": "AIFF",
    ".opus": "OPUS",
}
_FADE_FIELDS = (
    "preset", "original_fade_length", "crossfade_length", "original_fade_preset",
    "paired_item_preset", "crossfade_curve", "original_fade_curve",
)
_TOLERANCE = 1e-9


def _number(value, label, nonnegative=False):
    value = float(value)
    if not math.isfinite(value) or (nonnegative and value < 0):
        raise ValueError(f"Invalid {label}: {value}")
    return value


def _seconds(time, label, nonnegative=False):
    if time.rate <= 0 or not math.isfinite(time.rate):
        raise ValueError(f"Invalid frame rate for {label}: {time.rate}")
    return _number(time.to_seconds(), label, nonnegative)


def _media_source(clip, kind, location):
    reference = clip.media_reference
    if isinstance(reference, otio.schema.MissingReference):
        return Element("SOURCE", ("EMPTY",))
    if not isinstance(reference, otio.schema.ExternalReference):
        warn_loss(location, f"{type(reference).__name__} becomes a missing-media placeholder")
        return Element("SOURCE", ("EMPTY",))
    path = reference.target_url
    if path.lower().startswith("file:"):
        url = urlsplit(path)
        if url.query or url.fragment:
            raise ValueError(f"File URL includes a query or fragment: {path!r}")
        path = unquote(url.path)
        if url.netloc and url.netloc.lower() != "localhost":
            path = "//" + url.netloc + path
        elif len(path) > 2 and path[0] == "/" and path[2] == ":":
            path = path[1:]
    elif "://" in path:
        raise ValueError(f"REAPER requires a local media path: {path!r}")
    if not path:
        raise ValueError(f"External reference has no media path for {clip.name!r}")
    source_type = clip.metadata.get("RPP_OTIO", {}).get("SourceType", "").upper()
    if source_type == "WAV":
        source_type = "WAVE"
    if not MEDIA_TYPES_CONFIG.is_media(source_type):
        default = "WAVE" if kind == DEFAULTS.TRACK_KIND_AUDIO else "VIDEO"
        source_type = _SOURCE_TYPES.get(PureWindowsPath(path).suffix.lower(), default)
    return Element("SOURCE", (source_type,), [["FILE", path]])


def _fade_parameters(clip, direction):
    metadata = clip.metadata.get("RPP_OTIO", {}).get("Fade" + direction)
    if metadata is not None:
        fields = [_number(metadata.get(key, 0), key) for key in _FADE_FIELDS]
        # A crossfade needs a paired transition. Use the manual fade as fallback.
        fields[2] = 0
        return fields
    for effect in clip.effects:
        metadata = effect.metadata.get("Resolve_OTIO", {})
        if getattr(effect, "enabled", True) and metadata.get("Fade" + direction + "Enabled"):
            shape = metadata.get("Fade" + direction + "Shape", "Linear")
            preset = next((key for key, name in FADE_SHAPE_MAP.items() if name == shape), 0)
            duration = _number(metadata["Fade" + direction + "Duration"], "fade length", True)
            return [preset, duration, 0, preset, 0, 0, 0]
    return [0] * len(_FADE_FIELDS)


def _warn_unmapped(item, location):
    if getattr(item, "markers", ()):
        warn_loss(location, "markers are omitted")
    effects = []
    for effect in getattr(item, "effects", ()):
        if not getattr(effect, "enabled", True) or isinstance(effect, otio.schema.TimeEffect):
            continue
        resolve = effect.metadata.get("Resolve_OTIO", {})
        # The generated Resolve compatibility effects carry default parameters.
        if effect.effect_name in ("Resolve Effect", "Fairlight Effect") and not resolve.get("Parameters"):
            continue
        effects.append(resolve.get("Effect Name") or effect.effect_name or effect.name or type(effect).__name__)
    if effects:
        warn_loss(location, "unmapped effects omitted: " + ", ".join(effects))
    metadata = sorted(set(item.metadata) - {"RPP_OTIO", "Resolve_OTIO"})
    if metadata:
        warn_loss(location, "unmapped metadata omitted: " + ", ".join(metadata))


def _has_retime(item):
    return any(
        isinstance(effect, otio.schema.TimeEffect) and getattr(effect, "enabled", True)
        for effect in item.effects
    )


def _clip_item(clip, kind, position, location):
    _warn_unmapped(clip, location)
    if _has_retime(clip):
        raise ValueError(f"{location}: unsupported retime")
    try:
        span = clip.trimmed_range()
    except ValueError as exc:
        raise ValueError(f"{location}: cannot determine clip timing: {exc}") from exc
    length = _seconds(span.duration, "clip duration", True)
    if length == 0:
        raise ValueError(f"{location}: REAPER media items need a positive duration")
    offset = _seconds(span.start_time, "source offset")
    if not math.isfinite(offset + length):
        raise ValueError(f"{location}: source span is outside the supported range")
    return Element("ITEM", (), [
        ["POSITION", position],
        ["LENGTH", length],
        ["LOOP", "0"],
        ["FADEIN", *_fade_parameters(clip, "In")],
        ["FADEOUT", *_fade_parameters(clip, "Out")],
        ["NAME", clip.name],
        ["SOFFS", offset],
        ["PLAYRATE", "1", "1", "0", "-1", "0", "0.0025"],
        ["MUTE", "0" if clip.enabled else "1", "0"],
        _media_source(clip, kind, location),
    ])


def _apply_transition(transition, left, right, location):
    if transition.transition_type != otio.schema.TransitionTypes.SMPTE_Dissolve:
        warn_loss(location, f"{transition.transition_type} is replaced by a hard cut")
        return
    before = _seconds(transition.in_offset, "transition in offset", True)
    after = _seconds(transition.out_offset, "transition out offset", True)
    if left is None and right is not None:
        if before:
            warn_loss(location, "incoming edge transition uses only its visible fade-in")
        right.children[3][2] = right.children[3][2] or after
    elif left is not None and right is None:
        if after:
            warn_loss(location, "outgoing edge transition uses only its visible fade-out")
        left.children[4][2] = left.children[4][2] or before
    elif left is not None and right is not None:
        incoming = right.children
        outgoing = left.children
        handle = min(before, after)
        if not math.isclose(before, after, abs_tol=_TOLERANCE):
            warn_loss(location, f"asymmetric dissolve {before:g}s/{after:g}s uses {handle:g}s on each side")
        if handle <= _TOLERANCE:
            return
        if incoming[6][1] >= 0 and handle > incoming[6][1] + _TOLERANCE:
            warn_loss(location, "dissolve needs media before the source start and is replaced by a hard cut")
            return
        if handle >= min(outgoing[1][1], incoming[1][1]) - _TOLERANCE:
            warn_loss(location, "dissolve exceeds the usable item span and is replaced by a hard cut")
            return
        outgoing[1][1] += handle
        incoming[0][1] -= handle
        incoming[1][1] += handle
        incoming[6][1] -= handle
        for fade in (outgoing[4], incoming[3]):
            fade[1] = fade[1] or 1.1
            fade[3] = handle * 2
            fade[5] = fade[5] or 1
    else:
        warn_loss(location, "transition between spaces is omitted")


def _track_items(track, location):
    if track.source_range is not None or _has_retime(track):
        raise ValueError(f"{location}: trimmed or time-remapped tracks have no reliable timing mapping")
    if track.kind not in (DEFAULTS.TRACK_KIND_AUDIO, DEFAULTS.TRACK_KIND_VIDEO):
        warn_loss(location, f"track kind {track.kind!r} is treated as Video")
    _warn_unmapped(track, location)
    kind = track.kind if track.kind == DEFAULTS.TRACK_KIND_AUDIO else DEFAULTS.TRACK_KIND_VIDEO
    position = 0.0
    items = {}
    for index, child in enumerate(track):
        child_location = location_for(location, type(child).__name__, index, child.name)
        if isinstance(child, otio.schema.Clip):
            items[index] = _clip_item(child, kind, position, child_location)
            position += items[index].children[1][1]
        elif isinstance(child, otio.schema.Gap):
            _warn_unmapped(child, child_location)
            position += _seconds(child.duration(), "gap duration", True)
        elif not isinstance(child, otio.schema.Transition):
            if not isinstance(child, otio.core.Item) or _has_retime(child):
                raise ValueError(f"{child_location}: cannot determine reliable placeholder timing")
            length = _seconds(child.duration(), f"{child_location} duration", True)
            warn_loss(child_location, f"nested or unsupported item becomes a {length:g}s gap")
            position += length
    for index, child in enumerate(track):
        if isinstance(child, otio.schema.Transition):
            child_location = location_for(location, "Transition", index, child.name)
            _apply_transition(child, items.get(index - 1), items.get(index + 1), child_location)
    for index, item in items.items():
        child = track[index]
        raw = child.metadata.get("RPP_OTIO", {})
        for direction, field in (("In", 3), ("Out", 4)):
            if raw.get("Fade" + direction, {}).get("crossfade_length") and not item.children[field][3]:
                warn_loss(location_for(location, "Clip", index, child.name),
                          f"unpaired fade-{direction.lower()} crossfade uses its manual fade")
    return list(items.values()), position


def _flat_tracks(stack, location):
    for index, item in enumerate(stack):
        child_location = location_for(location, type(item).__name__, index, item.name)
        if isinstance(item, otio.schema.Track):
            yield item, child_location
        elif isinstance(item, otio.schema.Stack) and item.source_range is None and not item.effects and item.enabled:
            warn_loss(child_location, "nested parallel stack is flattened into project tracks")
            _warn_unmapped(item, child_location)
            yield from _flat_tracks(item, child_location)
        else:
            raise ValueError(f"{child_location}: cannot place this nested composition reliably")


def _track_guid(value, identity, used):
    try:
        guid = UUID(value)
    except (AttributeError, TypeError, ValueError):
        guid = uuid5(NAMESPACE_URL, identity)
    if guid in used:
        guid = uuid5(NAMESPACE_URL, identity)
    while guid in used:
        guid = uuid5(guid, identity)
    used.add(guid)
    return "{" + str(guid).upper() + "}"


def _project_rate(timeline):
    if timeline.global_start_time is not None:
        return timeline.global_start_time.rate
    for kind in (DEFAULTS.TRACK_KIND_VIDEO, DEFAULTS.TRACK_KIND_AUDIO):
        for track in timeline.tracks:
            if not isinstance(track, otio.schema.Track) or track.kind != kind:
                continue
            for child in track:
                if isinstance(child, otio.schema.Clip):
                    rate = child.duration().rate
                    if rate <= 1000:
                        return rate
                    # Sample-based audio media does not define the ruler frame rate.
                    break
    return DEFAULTS.FRAME_RATE


def build_project(timeline):
    if not isinstance(timeline, otio.schema.Timeline):
        raise TypeError("RPP export requires an OTIO Timeline")
    if timeline.tracks.source_range is not None:
        raise ValueError("Cannot export a trimmed timeline stack")
    location = f"Timeline {timeline.name!r}"
    _warn_unmapped(timeline, location)
    _warn_unmapped(timeline.tracks, location)
    start = timeline.global_start_time
    metadata = timeline.metadata.get("RPP_OTIO", {})
    rows = [
        ["RIPPLE", "0", "0"],
        ["GROUPOVERRIDE", "0", "0", "0", "0"],
        ["PROJOFFS", _seconds(start, "project start") if start is not None else 0, "0", "0"],
        timecode_row(_project_rate(timeline), metadata.get("DropFrame", False)),
        ["TIMELOCKMODE", "0"],
    ]
    previous = None
    previous_extension = None
    used_guids = set()
    for index, (track, track_location) in enumerate(_flat_tracks(timeline.tracks, location)):
        items, end = _track_items(track, track_location)
        metadata = track.metadata.get("RPP_OTIO", {})
        original_id = metadata.get("TrackUUID", "")
        signature = (original_id, track.name, items, end)
        if metadata.get("Companion") and signature == previous:
            previous_extension.children.append(["OTIO_RPP_ADAPTER_COMPANION", "1"])
            previous = None
            continue
        previous = signature
        guid = _track_guid(
            original_id, f"otio-rpp-adapter:{timeline.name}:{index}:{track.name}", used_guids
        )
        track_extension = Element("EXT", (), [
            ["OTIO_RPP_ADAPTER_KIND", "Audio" if track.kind == "Audio" else "Video"],
            ["OTIO_RPP_ADAPTER_END", end],
        ])
        previous_extension = track_extension
        rows.append(Element("TRACK", (guid,), [
            ["NAME", track.name], ["TRACKID", guid], ["MUTESOLO", "0" if track.enabled else "1", "0", "0"],
            track_extension, *items,
        ]))
    return Element("REAPER_PROJECT", (
        metadata.get("ProjectVersion") or "0.1",
        metadata.get("ReaperVersion") or "7.00",
        metadata.get("Timestamp") or "0",
        "0",
    ), _stringify_rows(rows))


def _stringify_rows(children):
    for index, child in enumerate(children):
        if isinstance(child, Element):
            _stringify_rows(child.children)
        else:
            children[index] = [str(field) for field in child]
    return children
