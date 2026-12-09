"""
Timeline building utilities for the RPP adapter.

This module handles the creation of OTIO Timeline objects from
parsed RPP projects.
"""

import math

import opentimelineio as otio
from otio_rpp_adapter._tree import Element

from otio_rpp_adapter.config import DEFAULTS
from otio_rpp_adapter.diagnostics import location_for
from otio_rpp_adapter.builders.track_builder import convert_track
from otio_rpp_adapter.effects import create_timeline_metadata
from otio_rpp_adapter.timecode import read_timecode
from otio_rpp_adapter.utils import find_all, get_element, get_value, to_float


def get_frame_rate(project: Element) -> float:
    """Read the project ruler frame rate."""
    return read_timecode(project)[0]


def create_timeline_from_project(
    project: Element,
    frame_rate: float,
    location: str = "RPP",
) -> otio.schema.Timeline:
    """
    Create an OTIO Timeline from a parsed RPP project.

    For each video track in Reaper, creates both a video track and
    a corresponding audio track (to match DaVinci Resolve's model).

    Args:
        project: The root REAPER_PROJECT element.
        frame_rate: The project frame rate.

    Returns:
        An OTIO Timeline object.
    """
    timeline = otio.schema.Timeline(name="")
    start = to_float(get_value(project, "PROJOFFS"))
    if math.isfinite(start) and get_element(project, "PROJOFFS") is not None:
        timeline.global_start_time = otio.opentime.RationalTime(start * frame_rate, frame_rate)

    # Set metadata - Resolve_OTIO must be preserved
    timeline.metadata.update(create_timeline_metadata())

    # Add RPP project information to RPP_OTIO namespace
    project_version = project.attrib[0] if len(project.attrib) > 0 else ""
    reaper_version = project.attrib[1] if len(project.attrib) > 1 else ""
    timestamp = project.attrib[2] if len(project.attrib) > 2 else ""

    timeline.metadata["RPP_OTIO"] = {
        "ProjectVersion": project_version,
        "ReaperVersion": reaper_version,
        "Timestamp": timestamp,
        "DropFrame": read_timecode(project)[1],
    }

    # Process all tracks in the project
    tracks = find_all(project, "TRACK")

    for index, track_element in enumerate(tracks):
        if not isinstance(track_element, Element):
            continue
        extension = get_element(track_element, "EXT")
        track_location = location_for(location, "TRACK", index, get_value(track_element, "NAME", ""))
        kind = get_value(extension, "OTIO_RPP_ADAPTER_KIND") if isinstance(extension, Element) else None
        if kind in (DEFAULTS.TRACK_KIND_AUDIO, DEFAULTS.TRACK_KIND_VIDEO):
            track = convert_track(track_element, frame_rate, kind == DEFAULTS.TRACK_KIND_AUDIO, track_location)
            track.kind = kind
            track.metadata["RPP_OTIO"]["Kind"] = kind
            timeline.tracks.append(track)
            if get_value(extension, "OTIO_RPP_ADAPTER_COMPANION") != "1":
                continue
        else:
            timeline.tracks.append(convert_track(track_element, frame_rate, location=track_location))
        # Native REAPER projects use a paired audio track in the Resolve view.
        # The editorial approximation is identical in both views. Report it
        # once using the source track's location.
        audio_track = convert_track(track_element, frame_rate, is_audio_track=True)
        audio_track.metadata["RPP_OTIO"]["Companion"] = True
        timeline.tracks.append(audio_track)

    return timeline
