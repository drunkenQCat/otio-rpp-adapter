"""Regression tests through the installed OTIO plugin and its native codec."""

import opentimelineio as otio
import pytest

from otio_rpp_adapter import _tree
from otio_rpp_adapter.diagnostics import RPPConversionWarning
from otio_rpp_adapter.utils import get_value


ADAPTER = "rpp_adapter"


def read(text):
    return otio.adapters.read_from_string(text, ADAPTER)


def time_range(start, duration, rate=24):
    return otio.opentime.TimeRange(
        otio.opentime.RationalTime(start, rate),
        otio.opentime.RationalTime(duration, rate),
    )


@pytest.mark.parametrize("path", [
    r"C:\Users\test\file.mp4",
    r"\relative\path\file.mp4",
    r"\\server\share\file.mp4",
    "/home/user/file.mp4",
    '"already quoted/file.mp4"',
    "'a folder/with \"quotes\".mp4'",
    '`with "quotes" and an apostrophe\' here.mp4`',
])
def test_read_paths(path):
    project = f"<REAPER_PROJECT\n<TRACK\n<ITEM\nLENGTH 1\n<SOURCE VIDEO\nFILE {path}\n>\n>\n>\n>"
    clip = read(project).tracks[0][0]
    assert clip.media_reference.target_url == (path[1:-1] if path[0] in ('"', "'", "`") else path)


def test_native_blank_tab_raw_and_unknown_block():
    text = ('\ufeff<REAPER_PROJECT\t0.1\r\n\t\r\n  <UNKNOWN\t"a\tb"\r\n'
            '    |keep\t "everything"  \r\n\r\n    DATA\t\t"second field"\r\n'
            '    aGVsbG8=\r\n  >\r\n  <TRACK\r\n    NAME\tKnown\r\n  >\r\n>\r\n')
    tree = _tree.loads(text)
    block = tree.children[0]
    assert block.attrib == ("a\tb",)
    assert block.children == ['|keep\t "everything"  ', ["DATA", "second field"], ["aGVsbG8="]]
    assert _tree.loads(_tree.dumps(tree)) == tree
    assert read(text).tracks[0].name == "Known"


@pytest.mark.parametrize("text", (
    "this is not valid RPP content",
    "<REAPER_PROJECT\n <TRACK\n>",           # missing close
    '<REAPER_PROJECT\n <TRACK "bad\n>\n>',  # malformed opening
    "<REAPER_PROJECT\n> garbage",
    "<REAPER_PROJECT\n>\n<ANOTHER\n>",
    "<TRACK\n>",
    "<REAPER_PROJECT\n" + "<EXT\n" * 250 + ">\n" * 251,
))
def test_bad_input_fails_in_public_string_and_file_adapters(text, tmp_path):
    with pytest.raises(ValueError, match="RPP|REAPER_PROJECT"):
        read(text)
    path = tmp_path / "bad.rpp"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="bad.rpp"):
        otio.adapters.read_from_file(str(path))


def test_valid_empty_project():
    timeline = read('<REAPER_PROJECT 0.1 "test" 123\n>')
    assert timeline.metadata["RPP_OTIO"]["ReaperVersion"] == "test"
    assert len(timeline.tracks) == 0


def test_public_string_and_file_round_trip(tmp_path):
    rate = 25
    timeline = otio.schema.Timeline(global_start_time=otio.opentime.RationalTime(90000, rate))
    video = otio.schema.Track(name='画面 "A"\tB', kind="Video")
    audio = otio.schema.Track(name="空轨", kind="Audio")
    media_path = r"C:\Space Folder\it's \"an edit\".mp4"
    clip = otio.schema.Clip(
        name="clip with spaces",
        source_range=time_range(10, 50, rate),
        media_reference=otio.schema.ExternalReference(target_url=media_path),
    )
    clip.metadata["RPP_OTIO"] = {"FadeIn": {"preset": 4, "original_fade_length": 0.25}}
    video.extend([otio.schema.Gap(source_range=time_range(0, 25, rate)),
                  clip, otio.schema.Gap(source_range=time_range(0, 12, rate))])
    timeline.tracks.extend([video, audio])

    text = otio.adapters.write_to_string(timeline, ADAPTER)
    assert "TIMEMODE 5 2 -1 25 0" in text
    path = str(tmp_path / "非 ASCII.rpp")
    otio.adapters.write_to_file(timeline, path)
    for result in (read(text), otio.adapters.read_from_file(path)):
        assert result.global_start_time == timeline.global_start_time
        assert [(track.name, track.kind) for track in result.tracks] == [
            (video.name, "Video"), (audio.name, "Audio")]
        track = result.tracks[0]
        assert track.duration() == video.duration()
        assert isinstance(track[0], otio.schema.Gap)
        assert track[0].duration().to_seconds() == 1
        copy = next(iter(result.find_clips()))
        assert copy.name == clip.name
        assert copy.source_range == clip.source_range
        assert copy.media_reference.target_url == media_path
        assert copy.metadata["RPP_OTIO"]["FadeIn"]["fade_length"] == 0.25
        assert track[-1].duration().to_seconds() == pytest.approx(12 / rate)


def test_fixture_rpp_round_trip_preserves_physical_items(sample_rpp_path):
    timeline = otio.adapters.read_from_file(str(sample_rpp_path))
    text = otio.adapters.write_to_string(timeline, ADAPTER)
    original = _tree.loads(sample_rpp_path.read_text(encoding="utf-8"))
    result = _tree.loads(text)

    def tracks(root):
        return [node for node in root.children if isinstance(node, _tree.Element) and node.tag == "TRACK"]

    def items(track):
        return [node for node in track.children if isinstance(node, _tree.Element) and node.tag == "ITEM"]

    assert [len(items(track)) for track in tracks(result)] == [len(items(track)) for track in tracks(original)]
    for track_a, track_b in zip(tracks(original), tracks(result)):
        for a, b in zip(items(track_a), items(track_b)):
            from otio_rpp_adapter.utils import get_value

            for key in ("POSITION", "LENGTH", "SOFFS"):
                assert float(get_value(a, key)) == pytest.approx(float(get_value(b, key)))
    round_trip = read(text)
    assert len(round_trip.tracks) == len(timeline.tracks)
    assert any(isinstance(child, otio.schema.Transition) for track in round_trip.tracks for child in track)


def test_drop_frame_ruler_is_independent_of_external_sync():
    timeline = read("<REAPER_PROJECT\nTIMEMODE 5 3 -1 30 1 -1 -1 0\n"
                    "SMPTESYNC 0 23.976024\nPROJOFFS 3600 0 0\n>")
    start = timeline.global_start_time
    assert start.to_seconds() == pytest.approx(3600)
    assert start.rate == pytest.approx(30000 / 1001)
    assert timeline.metadata["RPP_OTIO"]["DropFrame"]
    text = otio.adapters.write_to_string(timeline, ADAPTER)
    assert "TIMEMODE 5 3 -1 30 1" in text


def test_reject_unrepresentable_field():
    with pytest.raises(ValueError, match="three delimiters"):
        _tree.dumps(_tree.Element("TRACK", (), [["NAME", 'a "`\' b']]))


@pytest.mark.parametrize("row", ["LENGTH nan", "LENGTH invalid", "LENGTH -2",
                                 "LENGTH 1\nPLAYRATE 0", "LENGTH 1\nPLAYRATE 2"])
def test_bad_rpp_item_timing_fails_with_location(row):
    with pytest.raises(ValueError, match=r"TRACK\[1\].*ITEM\[1\] 'broken'"):
        read(f"<REAPER_PROJECT\n<TRACK\nNAME Track\n<ITEM\nNAME broken\n{row}\n>\n>\n>")


def _track(*children):
    timeline = otio.schema.Timeline(name="Edit")
    track = otio.schema.Track(name="Picture", children=list(children))
    timeline.tracks.append(track)
    return timeline, track


def _clip(name, start=48, length=48, effects=()):
    clip = otio.schema.Clip(
        name=name,
        source_range=time_range(start, length),
        media_reference=otio.schema.ExternalReference(target_url="video.mov"),
    )
    clip.effects.extend(effect.deepcopy() for effect in effects)
    return clip


def test_asymmetric_crossfade_keeps_edit_and_shortens_overlap():
    left = _clip("left")
    right = _clip("right")
    transition = otio.schema.Transition(
        name="shortened", transition_type=otio.schema.TransitionTypes.SMPTE_Dissolve,
        in_offset=otio.opentime.RationalTime(6, 24), out_offset=otio.opentime.RationalTime(12, 24),
    )
    timeline, _ = _track(left, transition, right)
    with pytest.warns(RPPConversionWarning, match=r"Track\[1\].*Transition\[2\].*asymmetric"):
        text = otio.adapters.write_to_string(timeline, ADAPTER)
    project = _tree.loads(text)
    track = next(x for x in project.children if isinstance(x, _tree.Element))
    outgoing, incoming = (x for x in track.children if isinstance(x, _tree.Element) and x.tag == "ITEM")
    assert float(get_value(outgoing, "LENGTH")) == 2.25
    assert float(get_value(incoming, "POSITION")) == 1.75
    assert float(get_value(incoming, "SOFFS")) == 1.75
    result = read(text)
    clips = list(result.find_clips())
    assert clips[1].source_range == right.source_range
    assert clips[1].range_in_parent().start_time.to_seconds() == 2


def test_nested_clip_sequence_is_a_located_gap_and_preserves_following_edit():
    nested = otio.schema.Stack(name="Compound", children=[otio.schema.Track(children=[_clip("inside")])])
    timeline, _ = _track(_clip("before"), nested, _clip("after"))
    with pytest.warns(RPPConversionWarning, match=r"Stack\[2\] 'Compound'.*2s gap"):
        exported = otio.adapters.write_to_string(timeline, ADAPTER)
    result = read(exported)
    assert [clip.name for clip in result.find_clips()] == ["before", "after"]
    assert result.tracks[0][2].range_in_parent().start_time.to_seconds() == 4


@pytest.mark.parametrize("effects", [
    [otio.schema.FreezeFrame()],
    [otio.schema.LinearTimeWarp(time_scalar=-1)],
    [otio.schema.LinearTimeWarp(time_scalar=2)],
    [otio.schema.LinearTimeWarp(time_scalar=2), otio.schema.LinearTimeWarp(time_scalar=0.5)],
])
def test_unsupported_retime_fails_with_location_and_leaves_no_file(effects, tmp_path):
    timeline, _ = _track(_clip("cannot retime", effects=effects))
    path = tmp_path / "no-result.rpp"
    with pytest.raises(ValueError, match=r"Clip\[1\].*unsupported retime"):
        otio.adapters.write_to_file(timeline, str(path))
    assert not path.exists()


def test_unknown_rpp_fields_warn_and_keep_valid_media():
    project = ('<REAPER_PROJECT\n<TRACK\nNAME Notes\nAUXRECV 1\n<ITEM\n'
               'NAME Clip\nLENGTH 1\n<SOURCE VIDEO\nFILE clip.mov\n>\n>\n>\n>')
    with pytest.warns(RPPConversionWarning, match=r"TRACK\[1\] 'Notes'.*AUXRECV"):
        timeline = read(project)
    assert next(iter(timeline.find_clips())).media_reference.target_url == "clip.mov"


def test_overlaps_without_fade_do_not_shift_a_clip_silently():
    project = ("<REAPER_PROJECT\n<TRACK\nNAME Picture\n<ITEM\nNAME A\n"
               "POSITION 0\nLENGTH 2\n>\n<ITEM\nNAME B\nPOSITION 1\nLENGTH 2\n>\n>\n>")
    with pytest.raises(ValueError, match="ITEM 'B'.*overlaps"):
        read(project)


def test_clip_effect_and_markers_warn_with_location_and_keep_duration():
    clip = _clip("Styled", effects=[otio.schema.Effect(effect_name="Unmapped blur")])
    clip.markers.append(otio.schema.Marker(name="Reference"))
    timeline, _ = _track(clip)
    with pytest.warns(RPPConversionWarning, match=r"Clip\[1\] 'Styled'") as seen:
        exported = otio.adapters.write_to_string(timeline, ADAPTER)
    assert any("Unmapped blur" in str(w.message) for w in seen)
    assert any("markers" in str(w.message) for w in seen)
    result = read(exported)
    assert result.tracks[0][0].duration() == clip.duration()
