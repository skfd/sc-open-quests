"""The driver of the world's monthly backfill (tools/world_months.py)."""
import io
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import world_cells as wc  # noqa: E402
import world_months as wm  # noqa: E402

M = "2017-01-01"


# --- the gap -------------------------------------------------------------------------------------------------------

def utc(day, h, m=0):
    return datetime(2027, 1, day, h, m, tzinfo=timezone.utc)


@pytest.fixture
def marks(tmp_path):
    m = wm.Markers.of(tmp_path)
    for p in (m.running, m.pause, m.publish_lock, m.shadow, m.log):
        p.parent.mkdir(parents=True, exist_ok=True)
    return m


def day_of(d):
    """a healthy day's lines: the run 19:45Z to 22:44Z, its publish over at 23:02Z"""
    return [(utc(d, 19, 45), "planet store run started; binary x copied"), (utc(d, 22, 44), "planet store run ended: 1 days"),
            (utc(d, 23, 2), "publish: exit 0 in 1068 s (logs/site.log)")]


def test_the_markers_are_the_loops_own_paths_in_the_checkout_named():
    base = Path("C:/elsewhere") if os.name == "nt" else Path("/elsewhere")
    m = wm.Markers.of(base)
    assert m.running == base / ".scratch/planet-cut/RUNNING"
    assert m.pause == base / ".scratch/planet-cut/PAUSE"
    assert m.publish_lock == base / ".scratch/world-publish/work/daily.lock"
    assert m.shadow == base / ".scratch/rust-shadow"
    assert m.log == base / "logs/planet-store.log"
    sys.path.insert(0, str(wm.ROOT / "tools/stream"))
    import planet_store_day as psd     # the loop itself
    assert wm.Markers.of(wm.ROOT).running == psd.RUNNING
    assert wm.Markers.of(wm.ROOT).log == psd.LOG


def test_open_from_the_publish_to_forty_minutes_before_the_next_run(marks):
    lines = day_of(4)
    assert wm.closed(utc(4, 23, 3), marks, lines) is None
    assert wm.closed(utc(5, 3), marks, lines) is None
    assert wm.closed(utc(5, 19, 4), marks, lines) is None
    assert "too close" in wm.closed(utc(5, 19, 5), marks, lines)
    assert "too close" in wm.closed(utc(5, 19, 44), marks, lines)


def test_closed_while_the_daily_run_has_not_published(marks):
    old = day_of(4)
    assert "not published" in wm.closed(utc(5, 19, 46), marks, old)                 # started, or waiting for its inputs
    today = day_of(5)
    assert "not published" in wm.closed(utc(5, 22, 50), marks, old + today[:2])     # RUNNING is gone, the publish not begun
    assert wm.closed(utc(5, 23, 3), marks, old + today) is None
    # past midnight a late day is still closed
    assert "not published" in wm.closed(utc(6, 1), marks, old + today[:1])


def test_a_run_that_is_refused_or_never_comes_back(marks):
    old = day_of(4)
    assert wm.closed(utc(5, 19, 50), marks, old + [(utc(5, 19, 45), "refusing: STOPPED says x")]) is None
    # `not starting` is said beside a run that is at it, whose publish line is to come
    assert "not published" in wm.closed(utc(5, 19, 50), marks, old + [(utc(5, 19, 45), "another run holds RUNNING: not starting")])
    assert "not published" in wm.closed(utc(6, 7, 44), marks, old)
    assert wm.closed(utc(6, 7, 46), marks, old) is None                              # the task's 12 h are over
    assert wm.closed(utc(6, 7, 46), marks, []) is None                               # no log at all
    # yesterday's refusal says nothing of today's run
    assert "not published" in wm.closed(utc(5, 19, 50), marks, old + [(utc(4, 23, 30), "refusing: x")])


def test_a_run_started_by_hand_in_the_gap_closes_it(marks):
    lines = day_of(4) + [(utc(5, 10), "planet store run started; binary x copied"), (utc(5, 12), "planet store run ended: 1 days")]
    assert "not published" in wm.closed(utc(5, 12, 5), marks, lines)
    assert wm.closed(utc(5, 12, 5), marks, lines + [(utc(5, 12, 4), "publish: exit 0 in 9 s")]) is None


def test_each_marker_closes_the_gap(marks):
    now, lines = utc(5, 3), day_of(4)
    assert wm.closed(now, marks, lines) is None
    marks.running.write_text("2027-01-05T03:00:00 1")
    assert "RUNNING" in wm.closed(now, marks, lines)
    marks.running.unlink()
    marks.pause.write_text("owner")
    assert "PAUSE" in wm.closed(now, marks, lines)
    marks.pause.unlink()
    marks.shadow.mkdir()
    assert "rust-shadow" in wm.closed(now, marks, lines)
    marks.shadow.rmdir()
    marks.publish_lock.write_text("1")
    os.utime(marks.publish_lock, (now.timestamp() - 3600,) * 2)
    assert "daily.lock" in wm.closed(now, marks, lines)
    os.utime(marks.publish_lock, (now.timestamp() - 13 * 3600,) * 2)                 # left by a publish that died
    assert wm.closed(now, marks, lines) is None


def test_a_long_step_looks_ahead(marks):
    lines = day_of(4)
    assert wm.closed(utc(5, 14), marks, lines, ahead=timedelta(hours=5)) is None
    assert "5.0 h" in wm.closed(utc(5, 14, 6), marks, lines, ahead=timedelta(hours=5))
    # a step longer than the gap starts at its beginning rather than never
    assert wm.closed(utc(4, 23, 3), marks, lines, ahead=timedelta(hours=40)) is None


def test_the_loops_log_is_read(marks):
    local = utc(4, 23, 2).astimezone().replace(tzinfo=None).isoformat(timespec="seconds")
    marks.log.write_text(f"noise\ncarried: 1 ways\n[{local}] publish: exit 0 in 5 s (logs/site.log)\n", encoding="utf-8")
    assert wm.loop_log(marks.log) == [(utc(4, 23, 2), "publish: exit 0 in 5 s (logs/site.log)")]
    assert wm.closed(utc(5, 3), marks) is None


# --- the months ----------------------------------------------------------------------------------------------------

def test_the_months_and_their_order():
    ms = wm.all_months()
    assert len(ms) == len(set(ms)) == 118
    assert ms[:10] == [f"{y}-01-01" for y in range(2017, 2027)]
    assert ms[10:20] == [f"{y}-07-01" for y in range(2017, 2027)]
    assert {m[5:7] for m in ms[20:40]} == {"04", "10"}
    assert max(ms) == "2026-10-01" and min(ms) == "2017-01-01"
    assert wm.month_list("2020-01,2017-07-01,2017-01") == ["2017-01-01", "2020-01-01", "2017-07-01"]
    with pytest.raises(SystemExit, match="2016-12"):
        wm.month_list("2016-12")


# --- a root with two small plan files and an engine that is not one ------------------------------------------------

QUESTS = ["OsmNoteQuestType", "AddRoofShape", "AddNever"]
CELLS = {"f0": {"f0c0": ["aaaaaaaaaaaa", "bbbbbbbbbbbb"], "f0c1": ["bbbbbbbbbbbb", "osm-town"]}, "f1": {"f1c0": ["osm-town", "cccccccccccc"]}}


def snapshot(month, cities, sc="64.1"):
    return {"asOf": f"{month}T00:00:00Z", "scVersion": sc, "notes": {"open": 1}, "cities": cities}


def cell(quests, parts):
    """quests and parts as {name: (open, aged)}; a cell's snapshot lists every quest, a part only what is open"""
    return {"quests": {q: dict(zip(("open", "agedOnly"), quests.get(q, (0, 0)))) for q in QUESTS},
            "parts": {p: {q: o for q, (o, _) in v.items()} for p, v in parts.items()},
            "partsAged": {p: {q: a for q, (_, a) in v.items() if a} for p, v in parts.items()}}


SNAPS = {
    "f0": {"f0c0": cell({"AddRoofShape": (5, 2)}, {"aaaaaaaaaaaa": {}, "bbbbbbbbbbbb": {"AddRoofShape": (5, 2)}}),
           "f0c1": cell({"AddRoofShape": (3, 0), "OsmNoteQuestType": (1, 0)},
                        {"bbbbbbbbbbbb": {"AddRoofShape": (2, 0), "OsmNoteQuestType": (1, 0)}, "osm-town": {"AddRoofShape": (3, 0)}})},
    "f1": {"f1c0": cell({"AddRoofShape": (7, 1)}, {"osm-town": {"AddRoofShape": (7, 1)}, "cccccccccccc": {}})},
}


def make_root(path, base):
    root = wm.Root(path)
    (path / "engine" / "bin").mkdir(parents=True)
    root.bat.write_text("engine")
    (path / "parts.cache").write_text("cache")
    (path / "notes-cities.jsonl").write_text("notes")
    wm.write_json(path / "quests" / "v64.1.json", {"scVersion": "64.1"})
    for f, cells in CELLS.items():
        (path / "files" / f).mkdir(parents=True)
        (path / "files" / f / "notes.jsonl").write_text("notes")
        wm.write_json(path / "files" / f / "cities.json", {"cities": [{"id": c} for c in cells]})
        for c, ps in cells.items():
            wm.write_json(path / "files" / f / "parts" / f"{c}.json", {"city": c, "parts": [{"id": p, "geometry": p} for p in ps]})
    wm.write_json(path / "check" / "town.json", {"cities": [{"id": "town", "timeZone": "UTC"}]})
    wm.write_json(path / "plan.json", {"timeZone": "UTC", "cityParts": [{"city": "town", "bbox": [1, 1, 2, 2]}],
                                       "files": [{"id": f, "cells": [{"id": c} for c in cells]} for f, cells in CELLS.items()]})
    hashes = wm.current_hashes(root, "v64.1.json")
    wm.write_json(path / "init.json", {"made": "x", "base": str(base), "world": "w", "quests": "v64.1.json",
                                       "scVersion": "64.1", "checkCities": ["town"], "hashes": hashes, "pin": wm.pin_of(hashes)})
    for f in [*CELLS, "check-town"]:
        (root.cut / f"{f}.osh.pbf").parent.mkdir(exist_ok=True)
        (root.cut / f"{f}.osh.pbf").write_text("history")
    return root


@pytest.fixture
def root(tmp_path, monkeypatch):
    """`root.ran`: the engine's runs; `root.sliced`: the slices; `root.snaps`: what the engine says per file"""
    r = make_root(tmp_path / "wm", tmp_path / "base")
    r.ran, r.sliced, r.most = [], [], 0
    r.snaps = json.loads(json.dumps(SNAPS))
    r.town = {"AddRoofShape": (10, 1)}
    r.sc = "64.1"
    r.outcomes = {}

    def slice_(root_, src, month, dst, step="slice"):
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(month)
        r.sliced.append((src.name, month))
        r.most = max(r.most, len(list(dst.parent.glob("*.osm.pbf"))))
        return 0.1

    def engine(args, tz, heap_gb, log, commit_all=False, bat=None, cwd=None):
        a = dict(zip(args[1::2], args[2::2]))
        assert bat == r.bat and cwd == r.path and (cwd / a["--quests"]).name == "v64.1.json"
        assert (cwd / a["--notes"]).exists()
        fid = Path(a["--pbf"]).name.split(".")[0]
        month = (cwd / a["--pbf"]).read_text()
        r.ran.append((fid, month))
        code, text = r.outcomes[fid].pop(0) if r.outcomes.get(fid) else (0, "ok")
        log.write_text(text)
        if not code:
            snap = snapshot(month, r.snaps[fid] if fid in r.snaps else {"town": cell(r.town, {})}, r.sc)
            wm.write_json(cwd / a["--out"] / "snapshots" / "x.json", snap)
            wm.write_json(cwd / a["--out"] / "quests.json", {"quests": [{"name": q, "support": "supported"} for q in QUESTS]
                                                             + [{"name": "Unported", "support": "unsupported"}]})
        return code, 1.0

    monkeypatch.setattr(wm, "slice_", slice_)
    monkeypatch.setattr(wc, "engine", engine)
    monkeypatch.setattr(wc, "commit_free_gb", lambda: 100.0)
    monkeypatch.setattr(wc, "STARTUP_S", 0)
    monkeypatch.setattr(wc.time, "sleep", lambda s, real=wc.time.sleep: real(0.01))
    monkeypatch.setattr(wm, "closed", lambda *a, **k: None)
    monkeypatch.setattr(wm, "MIN_FREE_GB", 0)
    return r


def test_a_month_from_the_cut_files_to_a_passing_check(root, capsys):
    wm.run_months(root, [M], engines=2, heap_gb=30, keep_work=False)
    meta = json.loads((root.month(M) / "counts.json").read_text(encoding="utf-8"))
    assert (meta["clock"], meta["measures"], meta["scVersion"]) == (f"{M}T00:00:00Z", ["open", "agedOnly"], "64.1")
    z = np.load(root.month(M) / "counts.npz")
    got = {(meta["parts"][p], meta["quests"][q]): tuple(m) for p, q, m in zip(z["part"], z["quest"], z["m"].tolist())}
    assert got == {("bbbbbbbbbbbb", "AddRoofShape"): (7, 2), ("bbbbbbbbbbbb", "OsmNoteQuestType"): (1, 0),
                   ("osm-town", "AddRoofShape"): (10, 1), ("city:f0c0", "AddRoofShape"): (5, 2),
                   ("city:f0c1", "AddRoofShape"): (3, 0), ("city:f0c1", "OsmNoteQuestType"): (1, 0),
                   ("city:f1c0", "AddRoofShape"): (7, 1)}
    check = json.loads((root.month(M) / "check.json").read_text(encoding="utf-8"))
    assert check["ok"] is True and check["cities"]["town"]["quests differing"] == {}
    assert not root.work(M).exists()
    # done: nothing is sliced or counted again
    n = len(root.ran)
    wm.run_months(root, [M], engines=2, heap_gb=30, keep_work=False)
    assert len(root.ran) == n == 3
    assert "1 of 118 done" in wm.status(root)


def test_parts_lists_every_place_of_the_plan_also_with_nothing_open(root):
    wm.run_months(root, [M, "2018-01-01"], 1, 30, False)
    a, b = (json.loads((root.month(m) / "counts.json").read_text(encoding="utf-8"))["parts"] for m in (M, "2018-01-01"))
    assert a == b == ["aaaaaaaaaaaa", "bbbbbbbbbbbb", "cccccccccccc", "osm-town", "city:f0c0", "city:f0c1", "city:f1c0"]


def test_quests_lists_every_counted_quest_also_without_a_row(root):
    wm.run_months(root, [M], 1, 30, False)
    meta = json.loads((root.month(M) / "counts.json").read_text(encoding="utf-8"))
    assert meta["quests"] == QUESTS                # AddNever has no row; Unported is not counted
    sys.path.insert(0, str(wm.ROOT / "tools"))
    import world_publish
    (root.path / "counts").mkdir()
    shutil.copytree(root.month(M), root.path / "counts" / M)
    assert world_publish.counted_quests(root.path, M) == QUESTS
    part, quest, o, a = world_publish._columns(root.month(M) / "counts.npz", meta["measures"])
    assert o.sum() == 7 + 1 + 10 + 5 + 3 + 1 + 7 and a.sum() == 2 + 1 + 2 + 1


def test_the_months_version_is_the_pinned_quests_files(root, tmp_path):
    (tmp_path / "base" / "data" / "quests").mkdir(parents=True)
    (tmp_path / "base" / "data" / "quests" / "v65.1.json").write_text('{"scVersion": "65.1"}')    # main moved on
    wm.run_months(root, [M], 1, 30, False)
    assert json.loads((root.month(M) / "counts.json").read_text(encoding="utf-8"))["scVersion"] == "64.1"
    root.sc = "65.1"                               # an engine run that says another version is no count
    with pytest.raises(SystemExit, match="failed: f0, f1"):
        wm.run_months(root, ["2018-01-01"], 1, 30, False)


def test_no_sum_while_a_plan_file_is_uncounted(root):
    pin = wm.verify(root)
    wm.count_month(root, M, pin, 1, 30)
    shutil.rmtree(root.work(M) / "files" / "f1")
    with pytest.raises(SystemExit, match=r"1 of 2 plan files are not counted \(f1\)"):
        wm.sum_month(root, M, pin)
    assert not (root.month(M) / "counts.json").exists()


def test_no_sum_with_a_part_or_the_note_quest_missing(root):
    pin = wm.verify(root)
    del root.snaps["f1"]["f1c0"]["parts"]["cccccccccccc"]
    wm.count_month(root, M, pin, 1, 30)
    with pytest.raises(SystemExit, match="f1c0.*registry"):
        wm.sum_month(root, M, pin)
    q = root.work(M) / "files" / "f0" / "out" / "quests.json"
    wm.write_json(q, {"quests": [{"name": x, "support": "supported"} for x in QUESTS[1:]]})
    with pytest.raises(SystemExit, match="note quest"):
        wm.sum_month(root, M, pin)


def test_a_stopped_month_goes_on_at_its_markers(root):
    root.outcomes["f1"] = [(1, "OutOfMemoryError")]
    with pytest.raises(SystemExit, match="f1"):
        wm.run_months(root, [M], 1, 30, False)
    assert (root.work(M) / "slices" / "f1.osm.pbf").exists() and not (root.work(M) / "slices" / "f0.osm.pbf").exists()
    wm.run_months(root, [M], 1, 30, False)
    assert [f for f, _ in root.ran] == ["f0", "f1", "f1", "town"]
    assert [s for s, _ in root.sliced] == ["f0.osh.pbf", "f1.osh.pbf", "check-town.osh.pbf"]    # the slice kept was used


def test_a_file_windows_refused_memory_is_counted_again(root):
    root.outcomes["f0"] = [(1, "The paging file is too small for this operation")] * 2
    wm.run_months(root, [M], 2, 30, False)
    assert [f for f, _ in root.ran].count("f0") == 3


def test_slices_stay_a_few_ahead(root, monkeypatch):
    many = [f"f{i}" for i in range(9)]
    wm.write_json(root.path / "plan.json", {"timeZone": "UTC", "cityParts": [], "files": [{"id": f, "cells": []} for f in many]})
    for f in many:
        (root.cut / f"{f}.osh.pbf").write_text("h")
        (root.path / "files" / f).mkdir(exist_ok=True)
        (root.path / "files" / f / "notes.jsonl").write_text("n")
        root.snaps[f] = {}
    wm.count_month(root, M, "pin", 1, 30)
    assert root.most <= wm.AHEAD + 1               # those waiting, and the one the engine reads
    assert not list((root.work(M) / "slices").glob("*"))


def test_a_slicer_that_fails_stops_the_month(root, monkeypatch):
    def bad(*a, **k):
        raise SystemExit("no docker")
    monkeypatch.setattr(wm, "slice_", bad)
    with pytest.raises(SystemExit, match="slicer stopped: no docker"):
        wm.run_months(root, [M], 1, 30, False)


def test_a_changed_engine_quests_file_or_plan_is_refused(root):
    for p, what in ((root.bat, "engine"), (root.quests, "quests"), (root.path / "files/f0/cities.json", "plan"),
                    (root.path / "files/f0/notes.jsonl", "stamps")):
        kept, st = p.read_bytes(), p.stat()
        p.write_bytes(kept + b" ")
        with pytest.raises(SystemExit, match=f"the pinned {what} is not"):
            wm.run_months(root, [M], 1, 30, False)
        p.write_bytes(kept)
        os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
    assert wm.verify(root) == root.init["pin"]
    assert root.ran == []


def test_a_month_of_another_pin_is_refused(root):
    wm.run_months(root, [M], 1, 30, True)
    d = root.work(M) / "files" / "f0" / "done.json"
    wm.write_json(d, {**wm.read_json(d), "pin": "other"})
    with pytest.raises(SystemExit, match="another engine"):
        wm.sum_month(root, M, root.init["pin"])
    c = root.month(M) / "check.json"
    wm.write_json(c, {**wm.read_json(c), "pin": "other"})
    with pytest.raises(SystemExit, match="refused"):
        wm.run_months(root, [M], 1, 30, True)


def test_a_failed_check_stops_the_run_and_keeps_the_work(root):
    root.town = {"AddRoofShape": (11, 1)}
    with pytest.raises(SystemExit, match="check failed"):
        wm.run_months(root, [M, "2018-01-01"], 1, 30, False)
    assert wm.read_json(root.month(M) / "check.json")["ok"] is False
    assert root.work(M).exists() and not root.work("2018-01-01").exists()
    assert "CHECK FAILED: 2017-01-01" in wm.status(root)


def test_the_checks_bar():
    whole = {"a": {"Q": (10_000, 5)}, "b": {"Q": (100_000, 0)}}
    assert wm.judge(whole, {"a": {"Q": (10_010, 5)}, "b": {"Q": (100_000, 0)}})["ok"]
    assert not wm.judge(whole, {"a": {"Q": (10_011, 5)}, "b": {"Q": (100_000, 0)}})["ok"]     # one city over the bar
    assert not wm.judge(whole, {"a": {"Q": (10_000, 5)}})["ok"]                                # one not in the plan
    assert not wm.judge({}, {})["ok"]
    assert not wm.judge({"a": {}}, {"a": {}})["ok"]                                            # nothing counted
    swapped = wm.judge({"a": {"Q": (1, 0), "R": (2, 0)}}, {"a": {"Q": (2, 0), "R": (1, 0)}})
    assert swapped["ok"] and len(swapped["cities"]["a"]["quests differing"]) == 2              # the total alone, as the gate's


def test_the_driver_waits_and_says_for_what(root, monkeypatch):
    (root.path / "PAUSE").write_text("the owner, 18:00")
    assert "the owner, 18:00" in wm.status(root)
    said = []
    monkeypatch.setattr(root, "log", said.append)
    monkeypatch.setattr(root.stop, "wait", lambda s: (root.path / "PAUSE").unlink(missing_ok=True))
    root.gate()
    assert len(said) == 2 and "the owner, 18:00" in said[0] and said[1] == "going on"
    monkeypatch.setattr(wm, "MIN_FREE_GB", 10**9)
    assert "GiB free on the disk" in root.waits()


def test_one_driver_on_a_root(root):
    with root.held():
        with pytest.raises(SystemExit, match="another driver"):
            with wm.Root(root.path).held():
                pass
    (root.path / "driver.pid").write_text("999999999")      # one that is gone
    with root.held():
        assert (root.path / "driver.pid").read_text() == str(os.getpid())


# --- init, trim ----------------------------------------------------------------------------------------------------

def test_a_subset_of_a_parts_cache_holds_the_same_outlines(tmp_path):
    import struct
    body = {b"geo/b.json": b"B" * 12, b"geo/a.json": b"A" * 5, b"geo/z.json": b"Z" * 9}
    data, index, at = b"", b"", 20
    for p in sorted(body):
        index += struct.pack("<i", len(p)) + p + struct.pack("<qqqi", 7, 8, at, len(body[p]))
        data += body[p]
        at += len(body[p])
    src = tmp_path / "all.cache"
    src.write_bytes(struct.pack("<iiiq", 0x4350514F, 1, 3, 20 + len(data)) + data + index)
    out = tmp_path / "some.cache"
    wm.subset_cache(src, wm.cache_index(src), {"geo/z.json", "geo/a.json"}, out)
    got = wm.cache_index(out)
    assert list(got) == ["geo/a.json", "geo/z.json"]
    raw = out.read_bytes()
    assert [raw[o:o + n] for _, _, o, n in got.values()] == [b"A" * 5, b"Z" * 9]


def test_a_broken_download_is_not_a_whole_file(root):
    import hashlib
    b = b"x" * 1000
    assert wm.pump(io.BytesIO(b), io.BytesIO(), 1000, None)[0] == 1000
    wm.pump(io.BytesIO(b), io.BytesIO(), None, hashlib.md5(b).hexdigest().upper())
    with pytest.raises(SystemExit, match="not the whole file"):
        wm.pump(io.BytesIO(b[:999]), io.BytesIO(), 1000, None)
    with pytest.raises(SystemExit, match="md5"):
        wm.pump(io.BytesIO(b[:999]), io.BytesIO(), None, hashlib.md5(b).hexdigest())
    with pytest.raises(SystemExit, match="needs --expect"):
        wm.trim(root, "-")


def _docker() -> bool:
    try:
        return not subprocess.run(["docker", "image", "inspect", wm.IMAGE], capture_output=True, timeout=20).returncode
    except (OSError, subprocess.TimeoutExpired):
        return False


HISTORY = """\
n1 v1 dV c1 t2015-01-01T00:00:00Z i1 ua Tname=old x1 y1
n1 v2 dV c2 t2018-01-01T00:00:00Z i1 ua Tname=new x1 y1
n2 v1 dV c1 t2015-01-01T00:00:00Z i1 ua Tname=gone-before x1 y1
n2 v2 dD c2 t2016-06-01T00:00:00Z i1 ua T x y
n3 v1 dV c1 t2015-01-01T00:00:00Z i1 ua Tname=gone-on-the-last-day x1 y1
n3 v2 dD c2 t2016-12-31T12:00:00Z i1 ua T x y
n4 v1 dV c1 t2016-12-31T23:59:59Z i1 ua Tname=just-before x1 y1
n5 v1 dV c1 t2017-01-01T00:00:00Z i1 ua Tname=at-the-clock x1 y1
n6 v1 dV c1 t2017-01-01T00:00:01Z i1 ua Tname=just-after x1 y1
n7 v1 dV c1 t2015-01-01T00:00:00Z i1 ua Tname=gone-later x1 y1
n7 v2 dD c2 t2017-06-01T00:00:00Z i1 ua T x y
w1 v1 dV c1 t2015-01-01T00:00:00Z i1 ua Thighway=path Nn1,n7
w1 v2 dV c2 t2017-06-01T00:00:00Z i1 ua Thighway=path Nn1,n4
"""


@pytest.mark.skipif(not _docker(), reason="needs docker and the osmium image")
def test_a_slice_of_the_trimmed_file_is_the_slice_of_the_whole(root, tmp_path, monkeypatch):
    """the trim, from a file and through stdin, against the untrimmed file: every object with version and timestamp,
    at the first month (objects created, changed and deleted around its clock), later and at the last month"""
    monkeypatch.undo()                  # the real slice_
    monkeypatch.setattr(wm, "closed", lambda *a, **k: None)
    monkeypatch.setattr(wm, "MIN_FREE_GB", 0)
    env = {**os.environ, "MSYS_NO_PATHCONV": "1"}

    def osmium(*args):
        return subprocess.run(["docker", "run", "--rm", "-v", f"{root.path}:/w", "--entrypoint", "osmium", wm.IMAGE, *args],
                              capture_output=True, text=True, check=True, env=env).stdout

    (root.path / "in.osh.opl").write_text(HISTORY, encoding="utf-8", newline="\n")
    osmium("cat", "/w/in.osh.opl", "-F", "osh.opl", "-o", "/w/cut/whole.osh.pbf", "-f", "osh.pbf")
    whole = root.cut / "whole.osh.pbf"

    def slices(src):
        out = {}
        for m in (M, "2018-01-01", "2026-10-01"):
            dst = root.path / "s.osm.pbf"
            wm.slice_(root, src, m, dst)
            out[m] = osmium("cat", "/w/s.osm.pbf", "-f", "opl,add_metadata=version+timestamp")
        return out

    want = slices(whole)
    assert [ln.split()[0] for ln in want[M].splitlines()] == ["n1", "n4", "n5", "n7", "w1"]
    wm.trim(root, str(whole))
    assert slices(root.history) == want
    assert " ua " not in osmium("cat", f"/w/{root.rel(root.history)}", "-f", "osh.opl") + " "
    root.history.unlink()
    with open(whole, "rb") as fh:
        wm.trim(root, "-", expect_bytes=whole.stat().st_size, source=fh)
    assert slices(root.history) == want
    root.history.unlink()
    with open(whole, "rb") as fh, pytest.raises(SystemExit, match="not the whole file"):
        wm.trim(root, "-", expect_bytes=whole.stat().st_size + 1, source=fh)
    assert not root.history.exists()
