"""OpenTimelineIO adapter for REAPER projects."""

from pathlib import Path

import opentimelineio as otio

from otio_rpp_adapter import _tree
from otio_rpp_adapter.builders import create_timeline_from_project, get_frame_rate
from otio_rpp_adapter.project_writer import build_project
from otio_rpp_adapter.project_validation import validate_project


def read_from_string(input_str: str) -> otio.schema.Timeline:
    """Read a project and raise ValueError if it cannot be converted reliably."""
    return _read_project(input_str, "RPP")


def read_from_file(filepath: str) -> otio.schema.Timeline:
    """Read a UTF-8 project and include the filename in diagnostics."""
    path = Path(filepath)
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path}: invalid UTF-8 at byte {exc.start}") from exc
    return _read_project(text, str(path))


def _read_project(text, location):
    try:
        project = _tree.loads(text)
    except ValueError as exc:
        raise ValueError(f"{location}: {exc}") from exc
    validate_project(project, location)
    return create_timeline_from_project(project, get_frame_rate(project), location)


def write_to_string(input_otio: otio.schema.Timeline) -> str:
    """Convert an OTIO Timeline to a REAPER project."""
    return _tree.dumps(build_project(input_otio))
