"""
Timeline building utilities for the RPP adapter.

This module handles the creation of OTIO Timeline objects from parsed RPP projects.
"""

import opentimelineio as otio
import rpp

from otio_rpp_adapter.config import DEFAULTS
from otio_rpp_adapter.builders.track_builder import convert_track
from otio_rpp_adapter.effects import create_timeline_metadata
from otio_rpp_adapter.utils import find_all


def get_frame_rate(project: rpp.Element) -> float:
    """
    Extract the frame rate from the project.

    Reaper projects don't have a direct frame rate setting, but we can
    infer it or use a default. For video projects, common rates are
    24, 25, 30, 48, 50, 60 fps.

    Args:
        project: The root REAPER_PROJECT element.

    Returns:
        Frame rate as a float (default 24.0).
    """
    # Default to 24 fps for video projects
    return DEFAULTS.FRAME_RATE


def create_timeline_from_project(
    project: rpp.Element,
    frame_rate: float,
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
    }

    # Process all tracks in the project
    tracks = find_all(project, "TRACK")

    for track_element in tracks:
        # Convert the video track
        video_track = convert_track(track_element, frame_rate, is_audio_track=False)
        if video_track is not None:
            timeline.tracks.append(video_track)

            # Create a corresponding audio track with the same name
            audio_track = convert_track(track_element, frame_rate, is_audio_track=True)
            if audio_track is not None:
                # Set audio track kind
                audio_track.kind = otio.schema.TrackKind.Audio
                timeline.tracks.append(audio_track)

    return timeline
