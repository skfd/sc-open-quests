"""Both sides of a tier 2 group in one engine launch (on unless SCOQ_T2_PAIRED=0; world_day.rect_rows_paired, engine_pair;
stream.engine_jobs; engine_room.in_room_jobs): what a day keeps is what the two phases keep. A dump, a log and a
marker per side; the rows ingested D-1 first, each in group order; a side kept from a run that stopped is neither
read nor run, and its group's other side runs as a lone engine; a side whose read found no tile runs no engine; a launch that fails in its second job leaves the
first side marked; the reads stay a few groups ahead of the engines; PAUSE stops before a read and before a launch;
a launch that fails for memory on less than the day's heap is run again for the jobs that did not end; a launch's
CPU seconds are shared among its jobs. Run: python -m unittest"""
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "stream"))
import day_cache as DC  # noqa: E402
import engine_room as ER  # noqa: E402
import stream as S  # noqa: E402
import world_day as WD  # noqa: E402

D0, D1 = "2026-11-25T00:00:00Z", "2026-11-26T00:00:00Z"


def write_job(out: Path, n: int, of: int, cpu: float = 1.0, seconds: float = 2.0):
    """what the engine leaves of a job that ended well"""
    out.mkdir(parents=True, exist_ok=True)
    (out / "state.bin").write_bytes(out.name.encode())
    (out / "state.bin.json").write_text("{}")
    (out / "engine.log").write_text("pass 1.0 s, total 2.0 s; peak heap (sum of pool peaks) 100 MB\n")
    (out / S.JOB_DONE).write_text(json.dumps({"job": n, "of": of, "seconds": seconds, "cpu s": cpu, "kept": []}))


class Base(unittest.TestCase):
    groups = ("f1", "f2", "f3")

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.d = Path(self.t.name)
        self.day = SimpleNamespace(work=self.d / "work", w=self.d / "w", today=D1, heap_gb=8, log=None, engine=None,
                                   store=self.d / "store")
        self.out = self.day.work / "t2" / "groups"
        self.cities = self.day.work / "t2" / "cities.json"
        self.cities.parent.mkdir(parents=True)
        self.cities.write_text(json.dumps({"cities": [{"id": f"{g}c1-0", "box": [0, 0, 0.1, 0.1]} for g in self.groups]}))
        self.reads, self.launches, self.lone, self.ingested = [], [], [], []
        self.fail_in = {}     # group -> the job (1 or 2) its launch fails in
        self.empty = set()    # (group, side) whose read finds no tile

        def read(*args, **kw):
            pbf = Path(args[args.index("--out") + 1])
            self.reads.append((pbf.parent.name, pbf.name.split(".")[0], args[args.index("--gen") + 1],
                               args[args.index("--stamp") + 1]))
            pbf.write_bytes(b"x" * 1000)
            n = 0 if self.reads[-1][:2] in self.empty else 3
            Path(str(pbf) + ".json").write_text(json.dumps({"tiles": n, "nodes": n, "ways": 0, "relations": 0}))

        def jobs(jobs, launch, zone, area_pass, heap_gb=8, base=None, extra_opts="", exe=None, on_start=None):
            g = Path(launch).parent.name
            self.launches.append((g, [(Path(j["out"]).name, j["today"], Path(j["pbf"]).name) for j in jobs], heap_gb,
                                  extra_opts))
            for j in jobs:
                self.assertTrue(Path(j["pbf"]).exists(), "the map data is there when its engine starts")
            for n, j in enumerate(jobs, 1):
                if self.fail_in.get(g) == n:
                    raise SystemExit(f"engine failed (1), see {Path(j['out']) / 'engine.log'}")
                write_job(Path(j["out"]), n, len(jobs))
            return [Path(j["out"]) / "state.bin" for j in jobs]

        def lone(day, pbf, out, clock, cities, parts, area_pass, extra_opts, key):
            self.lone.append((key, clock))
            out.mkdir(parents=True, exist_ok=True)
            (out / "state.bin").write_bytes(b"rows")
            (out / "state.bin.json").write_text("{}")
            return out / "state.bin"

        def in_room_jobs(run, outs, launch_log, key, heap_gb, day_heap_gb, say=None, room=None, cwd=None):
            return run(heap_gb, None, "", outs)

        def rows(dump, sets, names, rects=False):
            self.ingested.append(f"{dump.parent.parent.name}/{dump.parent.name}")
            return WD.np.zeros(0, WD.P.WREC)

        for target, name, value in ((DC, "PAUSE", self.d / "PAUSE"), (WD, "quiet", lambda *a, **k: None),
                                    (WD, "tilestore", read), (WD.S, "engine_jobs", jobs), (WD, "_engine_dump", lone),
                                    (WD.engine_room, "in_room_jobs", in_room_jobs), (WD, "dump_rows", rows),
                                    (WD.engine_room, "heap_for", lambda w, today, key, day_gb: 6 if key.endswith("new") else 4),
                                    (WD.P, "parts_cache", lambda w: None)):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.dict(os.environ, {"SCOQ_DAY_CACHE": ""})
        p.start()
        self.addCleanup(p.stop)

    def paired(self, workers=1, ahead=2):
        return WD.rect_rows_paired(self.day, self.cities, self.d / "parts", (6, D0, D0), (7, D1, D1), self.out, None, [],
                                   "-Dx=1", workers=workers, ahead=ahead)

    def marker(self, g, side):
        return DC.done(self.out / g / side, {"old": D0, "new": D1}[side], needs=("dump", "side"))


class Paired(Base):
    def test_one_launch_a_group_with_the_two_sides_as_two_phases_leave_them(self):
        old, st_old, new, st_new = self.paired()
        # both dates read per group, D-1 first, each on its own generation and stamp
        self.assertEqual(self.reads, [(g, s, gen, stamp) for g in self.groups for s, gen, stamp in
                                      (("old", 6, D0), ("new", 7, D1))])
        # one launch per group: D-1 then D, the larger of the two heaps, the day's options
        self.assertEqual(self.launches, [(g, [("old", D0, "old.osm.pbf"), ("new", D1, "new.osm.pbf")], 6, "-Dx=1")
                                         for g in self.groups])
        self.assertEqual(self.lone, [])
        # every D-1 dump in group order, then every D dump: the place sets number as in the two phases
        self.assertEqual(self.ingested, [f"{g}/old" for g in self.groups] + [f"{g}/new" for g in self.groups])
        for g in self.groups:
            for side, clock in (("old", D0), ("new", D1)):
                rec = self.marker(g, side)
                self.assertEqual((rec["clock"], rec["dump"], rec["side"], rec["opts"], rec["pbf MB"]),
                                 (clock, "state.bin", "state.bin.json", "-Dx=1", 0.001))
                self.assertFalse((self.out / g / f"{side}.osm.pbf").exists(), "the map data goes after its launch")
        self.assertEqual((st_old["groups"], st_old["kept"], st_old["pbf MB"]), (3, 0, 0.0))   # 3 x 0.001, rounded
        self.assertEqual((st_new["groups"], st_new["kept"]), (3, 0))
        self.assertEqual((len(old), len(new)), (0, 0))

    def test_what_is_kept_is_neither_read_nor_run_and_a_single_side_is_a_lone_engine(self):
        for g, sides in (("f1", ("old", "new")), ("f2", ("old",))):   # f1 whole, f2's D-1 side: a run that stopped
            for side in sides:
                o = self.out / g / side
                DC.mark(o, {"clock": {"old": D0, "new": D1}[side], "dump": "state.bin", "side": "state.bin.json",
                            "pbf MB": 2.5})
                (o / "state.bin").write_bytes(b"rows")
                (o / "state.bin.json").write_text("{}")
        _, st_old, _, st_new = self.paired()
        self.assertEqual(self.reads, [("f2", "new", 7, D1), ("f3", "old", 6, D0), ("f3", "new", 7, D1)])
        self.assertEqual(self.lone, [("t2/groups/f2/new", D1)])
        self.assertEqual([la[0] for la in self.launches], ["f3"])
        self.assertEqual((st_old["kept"], st_new["kept"], st_old["pbf MB"]), (2, 1, 5.0))
        self.assertEqual(self.ingested, [f"{g}/old" for g in self.groups] + [f"{g}/new" for g in self.groups])

    def test_a_side_whose_read_found_no_tiles_runs_no_engine(self):
        """12-07's f71 in the paired order: empty at D-1 only, at D only, at both; the reads never wait for a group
        that runs nothing (ahead=0, one worker: a room not given back would hang)"""
        self.empty = {("f1", "old"), ("f2", "new"), ("f3", "old"), ("f3", "new")}
        old, st_old, new, st_new = self.paired(ahead=0)
        self.assertEqual(len(self.reads), 6)
        self.assertEqual(self.launches, [])
        self.assertEqual(self.lone, [("t2/groups/f1/new", D1), ("t2/groups/f2/old", D0)])
        self.assertEqual(self.ingested, ["f2/old", "f1/new"])
        self.assertEqual((st_old["empty"], st_new["empty"], st_old["groups"]), (2, 2, 3))
        for g, side in self.empty:
            self.assertIsNone(self.marker(g, side))
            self.assertFalse((self.out / g / f"{side}.osm.pbf").exists())

    def test_a_kept_side_beside_an_empty_one(self):
        self.empty = {("f1", "new")}
        o = self.out / "f1" / "old"
        DC.mark(o, {"clock": D0, "dump": "state.bin", "side": "state.bin.json", "pbf MB": 2.5})
        (o / "state.bin").write_bytes(b"rows")
        (o / "state.bin.json").write_text("{}")
        self.paired()
        self.assertEqual(self.lone, [])
        self.assertEqual(self.ingested, ["f1/old", "f2/old", "f3/old", "f2/new", "f3/new"])

    def test_a_launch_that_fails_in_its_second_job_leaves_the_first_side_marked(self):
        self.fail_in["f2"] = 2
        with self.assertRaises(SystemExit):
            self.paired()
        self.assertIsNotNone(self.marker("f1", "old"))
        self.assertIsNotNone(self.marker("f1", "new"))
        self.assertIsNotNone(self.marker("f2", "old"), "the job that ended keeps its marker")
        self.assertIsNone(self.marker("f2", "new"))
        # the day again: f1 kept, f2's D side alone, f3 as a pair
        self.fail_in.clear()
        self.reads.clear(), self.launches.clear(), self.ingested.clear()
        self.paired()
        self.assertEqual(self.lone, [("t2/groups/f2/new", D1)])
        self.assertEqual([r[:2] for r in self.reads if r[0] != "f3"], [("f2", "new")])
        self.assertEqual(self.ingested, [f"{g}/old" for g in self.groups] + [f"{g}/new" for g in self.groups])

    def test_a_launch_that_fails_in_its_first_job_marks_nothing(self):
        self.fail_in["f1"] = 1
        with self.assertRaises(SystemExit):
            self.paired()
        self.assertIsNone(self.marker("f1", "old"))
        self.assertIsNone(self.marker("f1", "new"))

    def test_the_switch_ignores_the_markers(self):
        self.paired()
        with mock.patch.dict(os.environ, {"SCOQ_DAY_CACHE": "0"}):
            self.launches.clear()
            self.paired()
        self.assertEqual(len(self.launches), 3)

    def test_pause_stops_before_a_read_and_before_a_launch(self):
        DC.PAUSE.write_text("owner: laptop busy")
        with self.assertRaises(DC.Paused):
            self.paired()
        self.assertEqual((self.reads, self.launches), ([], []))
        DC.PAUSE.unlink()
        with mock.patch.object(WD, "tilestore", side_effect=lambda *a, **k: (DC.PAUSE.write_text("now"),
                                                                             Path(a[a.index("--out") + 1]).write_bytes(b"x"))):
            with self.assertRaises(DC.Paused):   # the next group's read or the first group's launch: both stop
                self.paired()
        self.assertEqual(self.launches, [])
        self.assertEqual(len({r for r in (self.out / "f1").iterdir() if r.suffix == ".pbf"}), 2, "one group was read")

    def test_the_reads_wait_for_the_engines(self):
        """with one engine at a time and one group ahead, the third group is not read while the first is counted"""
        started, go = threading.Event(), threading.Event()
        seen = []
        real = WD.S.engine_jobs

        def slow(jobs, launch, *a, **k):
            if Path(launch).parent.name == "f1":
                started.set()
                go.wait(10)
                seen.append(sorted({r[0] for r in self.reads}))
            return real(jobs, launch, *a, **k)

        def release():
            started.wait(10)
            import time
            time.sleep(0.3)    # time enough for a read that is not held back
            go.set()

        t = threading.Thread(target=release)
        t.start()
        with mock.patch.object(WD.S, "engine_jobs", slow):
            self.paired(workers=1, ahead=1)
        t.join()
        self.assertEqual(seen, [["f1", "f2"]])
        self.assertEqual(len(self.launches), 3)


class Switch(unittest.TestCase):
    def test_on_unless_turned_off(self):
        import importlib
        import subprocess
        code = ("import sys; sys.path.insert(0, r'%s'); import world_day as WD; print(WD.T2_PAIRED)" % (ROOT / "tools" / "stream"))
        for value, want in ((None, "True"), ("", "True"), ("0", "False"), (" 0 ", "False"), ("1", "True")):
            env = {k: v for k, v in os.environ.items() if k != "SCOQ_T2_PAIRED"}
            if value is not None:
                env["SCOQ_T2_PAIRED"] = value
            out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(out.stdout.strip(), want, out.stderr[-500:])
        del importlib


class Jobs(unittest.TestCase):
    """stream.engine_jobs with an engine that is a function"""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.d = Path(self.t.name)
        (self.d / "base/data/quests").mkdir(parents=True)
        (self.d / "base/data/quests/v1.json").write_text("{}")
        self.jobs = [{"pbf": self.d / f"{s}.osm.pbf", "out": self.d / "g" / s, "today": c, "cities": self.d / "g/cities.json",
                      "parts": self.d / "parts", "parts_cache": None} for s, c in (("old", D0), ("new", D1))]

    def run_jobs(self, ended=2, rc=0, **kw):
        calls = []

        def started(args, on_start=None, **k):
            calls.append((args, k))
            lines = Path(args[args.index("--file") + 1]).read_text(encoding="utf-8").splitlines()
            for n, line in enumerate(lines[:ended], 1):
                f = line.split("\t")
                write_job(Path(f[f.index("--done") + 1]).parent, n, len(lines))
            return rc

        with mock.patch.object(S, "run_started", started), mock.patch.object(S, "log", lambda *a: None):
            dumps = S.engine_jobs(self.jobs, self.d / "g" / "pair", "UTC", True, heap_gb=5, base=self.d / "base",
                                  extra_opts="-Dx=1", exe=Path("engine.bat"), **kw)
        return dumps, calls

    def test_a_jobs_file_of_counts_and_one_launch(self):
        dumps, calls = self.run_jobs()
        self.assertEqual(dumps, [(self.d / "g" / s / "state.bin").resolve() for s in ("old", "new")])
        (args, kw), = calls
        self.assertEqual(args[:3], ["engine.bat", "jobs", "--file"])
        self.assertIn("-Xmx5g", kw["env"]["JAVA_OPTS"])
        self.assertIn("-Dx=1", kw["env"]["JAVA_OPTS"])
        self.assertNotIn("areaPass=false", kw["env"]["JAVA_OPTS"])
        lines = (self.d / "g" / "pair.jobs.tsv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        for line, side, clock in zip(lines, ("old", "new"), (D0, D1)):
            f = line.split("\t")
            out = (self.d / "g" / side).resolve()
            self.assertEqual(f[0], "count")
            # the count's own arguments are the ones a lone engine gets
            lone = S.count_args((self.d / f"{side}.osm.pbf").resolve(), out, clock, (self.d / "g/cities.json").resolve(),
                                None, None, (self.d / "base").resolve(), self.d / "parts", None)
            self.assertEqual(f[1:1 + len(lone)], lone)
            self.assertEqual(f[1 + len(lone):], ["--log", str(out / "engine.log"), "--done", str(out / S.JOB_DONE)])
        self.assertTrue((self.d / "g" / "pair.log").exists())

    def test_a_failed_launch_raises_as_an_engine_does_and_names_the_job_that_did_not_end(self):
        with self.assertRaises(SystemExit) as e:
            self.run_jobs(ended=1, rc=1)
        self.assertTrue(str(e.exception).startswith("engine failed (1), see "))
        self.assertIn(str(Path("new") / "engine.log"), str(e.exception))
        self.assertIsNotNone(S.job_done(self.d / "g" / "old"))
        self.assertIsNone(S.job_done(self.d / "g" / "new"))

    def test_an_old_done_file_is_not_this_launchs(self):
        write_job(self.d / "g" / "new", 2, 2)
        with self.assertRaises(SystemExit):
            self.run_jobs(ended=1, rc=1)
        self.assertIsNone(S.job_done(self.d / "g" / "new"))


class RoomJobs(unittest.TestCase):
    """engine_room.in_room_jobs with a launch that is a function"""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.d = Path(self.t.name)
        self.outs = [self.d / "old", self.d / "new"]
        self.room = ER.Room(status=lambda: (50.0, 60.0, 88.0), sized=True, commit=lambda pid: None)
        self.said, self.runs = [], []

    def go(self, heap, day, fail=None, sign="java.lang.OutOfMemoryError: Java heap space", in_launch_log=False):
        """fail: the job (1 or 2) the first launch fails in"""
        def run(heap_gb, started, more, outs):
            self.runs.append((heap_gb, more, [o.name for o in outs]))
            first = len(self.runs) == 1
            for n, o in enumerate(outs, 1):
                if first and fail == n:
                    o.mkdir(parents=True, exist_ok=True)
                    (self.d / "pair.log" if in_launch_log else o / "engine.log").write_text(sign)
                    raise SystemExit(f"engine failed (1), see {o / 'engine.log'}")
                write_job(o, n, len(outs))
            return "dumps"
        return ER.in_room_jobs(run, self.outs, self.d / "pair.log", "t2/groups/f1/old+new", heap, day, self.said.append,
                               room=self.room, cwd=self.d)

    def test_a_launch_that_ends_well_runs_once_on_its_heap(self):
        self.assertEqual(self.go(4, 8), "dumps")
        self.assertEqual(self.runs, [(4, ER.SIZED_OPTS, ["old", "new"])])
        for o in self.outs:
            self.assertEqual(json.loads((o / ER.GIVEN).read_text())["given MB"], 4096)
        self.assertEqual(self.room.slots, [])

    def test_a_memory_failure_in_the_second_job_runs_only_that_job_again_at_the_days_heap(self):
        self.assertEqual(self.go(4, 8, fail=2), "dumps")
        self.assertEqual(self.runs, [(4, ER.SIZED_OPTS, ["old", "new"]), (8, "", ["new"])])
        self.assertEqual(json.loads((self.outs[0] / ER.GIVEN).read_text()), {"given MB": 4096})
        self.assertEqual(json.loads((self.outs[1] / ER.GIVEN).read_text()), {"given MB": 8192, "first given MB": 4096})
        self.assertTrue((self.outs[1] / ER.FAILED_LOG).exists())
        self.assertTrue((self.outs[0] / "state.bin").exists(), "the job that ended keeps its output")
        self.assertIn("1 of 2 jobs", self.said[-1])

    def test_the_jvms_own_word_in_the_launchs_log_counts(self):
        self.assertEqual(self.go(4, 8, fail=1, sign="Terminating due to java.lang.OutOfMemoryError", in_launch_log=True), "dumps")
        self.assertEqual(self.runs[1], (8, "", ["old", "new"]))

    def test_any_other_failure_and_a_failure_at_the_days_heap_stay(self):
        with self.assertRaises(SystemExit):
            self.go(4, 8, fail=2, sign="error: bad input")
        self.assertEqual(len(self.runs), 1)
        self.runs.clear()
        with self.assertRaises(SystemExit):
            self.go(8, 8, fail=1)
        self.assertEqual(len(self.runs), 1)
        self.assertEqual(self.room.slots, [])

    def test_a_launchs_cpu_is_shared_among_its_jobs(self):
        self.assertEqual(ER.split_cpu(100.0, [60.0, 30.0]), [70.0, 30.0])   # the launch's own 10 s on the first
        self.assertEqual(ER.split_cpu(100.0, [60.0, None]), [100.0, None])  # a job that did not end has none
        self.assertEqual(ER.split_cpu(100.0, [None, None]), [None, None])
        import qos
        watcher = SimpleNamespace(tree_cpu=lambda pid: {"cpu s": 50.0, "processes": 3, "qos": "high", "names": ["java.exe"]})
        for n, o in enumerate(self.outs, 1):
            write_job(o, n, 2, cpu=20.0)
        with mock.patch.object(qos, "WATCHER", watcher):
            ER._cpu_jobs(self.outs, SimpleNamespace(pid=7))
        got = [json.loads((o / "cpu.json").read_text()) for o in self.outs]
        self.assertEqual([g["cpu s"] for g in got], [30.0, 20.0])
        self.assertEqual({g["qos"] for g in got}, {"high"})
        self.assertEqual({g["launch cpu s"] for g in got}, {50.0})


if __name__ == "__main__":
    unittest.main()
