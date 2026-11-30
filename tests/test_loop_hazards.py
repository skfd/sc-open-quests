"""The world loop's hazards fixed in Python (design/topics/the-world-loop-in-rust-what-it-must-keep.md, section 7;
owner, 11-30: H1-H5 and H7-H9 into the live loop). Each test failed on the loop before its fix.
Run: python -m unittest tests.test_loop_hazards"""
import inspect
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import test_loop_rules as TLR  # noqa: E402

sys.path.insert(0, str(ROOT / "tools" / "stream"))
import day_cache as DC  # noqa: E402
import planet_store_day as PSD  # noqa: E402
import world_day as WD  # noqa: E402


class Start(TLR.RunStartAndEnd):
    def test_h1_a_stop_written_during_the_waits_refuses(self):
        """H1: STOPPED written while the run waits for the daily run: refused after the waits, nothing started"""
        going = iter([True, False])

        def daily():
            g = next(going)
            if g:
                PSD.STOPPED.write_text("2026-11-30T14:50:00 stopped by hand\n")
            return g
        with mock.patch.object(PSD, "daily_run_going", daily), mock.patch.object(PSD, "inputs_going", lambda: False), \
                mock.patch.object(PSD, "monthly_going", lambda: False), mock.patch.object(PSD.time, "sleep", lambda s: None):
            with self.assertRaises(SystemExit) as e:
                self.main()
        self.assertEqual(e.exception.code, 1)
        self.assertEqual(self.calls, [])
        self.assertFalse(PSD.RUNNING.exists())
        self.assertIn("refusing:", self.text())

    @unittest.skipUnless(sys.platform == "win32", "tasklist")
    def test_h2_running_is_made_exclusively(self):
        """H2: a run's RUNNING is created only if none is there: a second claim beside a live run is refused and
        leaves the first's file as it is"""
        self.assertTrue(PSD.claim_running())
        first = PSD.RUNNING.read_text(encoding="utf-8")
        self.assertEqual(PSD.running_pid(first), os.getpid())
        self.assertFalse(PSD.claim_running())
        self.assertEqual(PSD.RUNNING.read_text(encoding="utf-8"), first)
        self.assertIn("not starting", self.text())

    @unittest.skipUnless(sys.platform == "win32", "tasklist")
    def test_h2_of_two_taking_over_a_dead_run_one_goes_on(self):
        """H2: while this run ends a dead run's orphans, another run takes RUNNING over first and writes its own:
        this one does not go on, and the other's RUNNING is left in place"""
        PSD.RUNNING.write_text("2026-11-29T14:45:00 999999\n")   # a pid no process has
        other = f"2026-11-30T14:45:01 {os.getpid()}\n"

        def other_takes_over(pid):
            PSD.RUNNING.unlink()
            PSD.RUNNING.write_text(other)
        with mock.patch.object(PSD, "end_orphans", other_takes_over):
            self.assertFalse(PSD.claim_running())
        self.assertEqual(PSD.RUNNING.read_text(), other)
        self.assertIn("took", self.text())
        self.assertEqual(sorted(p.name for p in self.d.iterdir() if p.name.startswith("RUNNING")), ["RUNNING"])

    @unittest.skipUnless(sys.platform == "win32", "tasklist")
    def test_h2_a_dead_runs_running_is_taken_over_and_made_anew(self):
        PSD.RUNNING.write_text("2026-11-29T14:45:00 999999\n")
        self.assertTrue(PSD.claim_running())
        self.assertEqual(PSD.running_pid(PSD.RUNNING.read_text()), os.getpid())
        self.assertIn(("orphans", 999999), self.calls)
        self.assertEqual(sorted(p.name for p in self.d.iterdir() if p.name.startswith("RUNNING")), ["RUNNING"])

    def test_h2_a_failed_copy_of_the_binary_leaves_no_running(self):
        PSD.EXE_SRC.unlink()
        with self.assertRaises(OSError):
            self.main("--no-wait")
        self.assertFalse(PSD.RUNNING.exists())


class Days(TLR.Loop):
    def setUp(self):
        super().setUp()
        (self.d / "tilestore.exe").write_bytes(b"exe")
        self.patch(PSD, publish=lambda: None)

    def main(self):
        with mock.patch.object(sys, "argv", ["planet_store_day.py", "--console", "--no-wait"]):
            return PSD.main()

    def test_h4_the_ended_line_counts_the_days_done_before_a_stop(self):
        steps = iter([True, "stop"])

        def day():
            if next(steps) == "stop":
                PSD.stop("compact failed (exit 101)")
            return True
        with mock.patch.object(PSD, "one_day", day), self.assertRaises(SystemExit):
            self.main()
        self.assertIn("planet store run ended: 1 days", self.text())
        self.assertNotIn("ended: 0 days", self.text())

    def test_h4_the_ended_line_without_a_stop(self):
        steps = iter([True, True, False])
        with mock.patch.object(PSD, "one_day", lambda: next(steps)):
            self.main()
        self.assertIn("planet store run ended: 2 days", self.text())

    def test_h9_once_a_day_is_taken_its_tail_and_the_kept_diff_are_guarded(self):
        """H9: what ran outside `guarded` once a day was taken (store_tail's JSON reads, record_work's copy, the
        diff's hard link) is a step now: a failure there writes STOPPED with its reason (L7)"""
        import re
        src = inspect.getsource(PSD.one_day)
        self.assertEqual(re.findall(r"(?<!guarded\(f\"store tail \{\w{3}\}\", )store_tail\(", src), [])
        self.assertEqual(len(re.findall(r'guarded\(f"store tail \{\w+\}", store_tail, ', src)), 3)
        self.assertIn('guarded(f"keep the diff {seq}", keep_diff, osc)', src)

    def test_h9_a_tail_that_fails_writes_stopped(self):
        def tail(*a):
            raise OSError("[WinError 32] the file is in use: day.json")
        with mock.patch.object(PSD, "store_tail", tail), self.assertRaises(SystemExit) as e:
            PSD.guarded("store tail 2026-11-30", PSD.store_tail, None)
        self.assertEqual(e.exception.code, 1)
        self.assertIn("store tail 2026-11-30 failed: OSError: [WinError 32]", PSD.STOPPED.read_text())

    def test_h9_a_failed_read_before_a_day_is_taken_is_no_stop(self):
        """not H9: a read before a day is taken (store.json, the diff list) leaves nothing half done; it exits as it
        did, with no STOPPED, and the next run tries again"""
        def day():
            raise OSError("[WinError 32] the file is in use: store.json")
        with mock.patch.object(PSD, "one_day", day), self.assertRaises(OSError):
            self.main()
        self.assertFalse(PSD.STOPPED.exists())
        self.assertIn("planet store run ended: 0 days", self.text())

    def test_h9_paused_and_memory_busy_are_no_stop(self):
        for e in (DC.Paused("PAUSE found"), PSD.WG.run.MemoryBusy("not enough memory")):
            def day(e=e):
                raise e
            self.assertEqual(PSD.days(40, day), 0)
            self.assertFalse(PSD.STOPPED.exists())


class WorldDayLog(TLR.Loop):
    def test_h5_the_world_days_own_lines_reach_the_loops_log_during_a_run(self):
        (self.d / "tilestore.exe").write_bytes(b"exe")

        def day():
            WD._log("tilestore rows held: 1.2 s")
            return False
        with mock.patch.object(PSD, "one_day", day), mock.patch.object(PSD, "publish", lambda: None), \
                mock.patch.object(sys, "argv", ["planet_store_day.py", "--console", "--no-wait"]):
            PSD.main()
        self.assertIn("tilestore rows held: 1.2 s", self.lines)

    def test_h5_importing_the_loop_sets_no_hook(self):
        import importlib
        import subprocess
        code = ("import sys; sys.path.insert(0, 'tools/stream'); import planet_store_day, world_day; "
                "print(world_day.LOG_HOOK)")
        out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), "None", out.stderr[-500:])
        del importlib

    def test_h5_without_the_loop_they_are_printed(self):
        with mock.patch.object(WD, "LOG_HOOK", None), mock.patch("builtins.print") as p:
            WD._log("alone")
        self.assertIn("alone", p.call_args[0][0])


class Records(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        d = Path(self.t.name)
        self.w, self.work, self.t2w = d / "w", d / "work", d / "work" / "t2"
        for x in (self.w, self.t2w):
            x.mkdir(parents=True)
        self.old = {"clock": "2026-11-29T00:00:00Z", "days": [{"today": "2026-11-29T00:00:00Z"}]}
        (self.w / "world.json").write_text(json.dumps(self.old, indent=1), encoding="utf-8")
        np.save(self.w / "touched.npy", np.array([1, 5], np.int64))
        np.save(self.w / "rects.npy", np.ones((1, 5)))
        np.save(self.t2w / "rects.npy", np.full((2, 5), 2.0))

    def record(self):
        meta = json.loads((self.w / "world.json").read_text(encoding="utf-8"))
        meta["clock"] = "2026-11-30T00:00:00Z"
        rec = {"today": "2026-11-30T00:00:00Z", "seconds": {"cover": 1.0}}
        return WD.record_day(self.w, self.work, self.t2w, meta, rec, {}, lambda: np.array([3, 5], np.int64))

    def test_h8_day_json_has_the_touched_and_rects_seconds(self):
        rec = self.record()
        day = json.loads((self.work / "day.json").read_text(encoding="utf-8"))
        self.assertIn("touched and rects", day["seconds"])
        self.assertEqual(day, rec)
        world = json.loads((self.w / "world.json").read_text(encoding="utf-8"))
        self.assertEqual(world["days"][-1], {"today": "2026-11-30T00:00:00Z", "seconds": {"cover": 1.0}})
        self.assertEqual(world["clock"], "2026-11-30T00:00:00Z")
        self.assertEqual(np.load(self.w / "touched.npy").tolist(), [1, 3, 5])
        self.assertEqual(np.load(self.w / "rects.npy").shape, (3, 5))
        self.assertEqual([p.name for p in self.w.iterdir() if p.name.endswith(".writing")], [])

    def test_h8_a_stop_after_world_json_finds_day_json(self):
        """day.json is written beside world.json first, as it always was: a stop before the seconds leaves it"""
        def fails(*a, **k):
            raise OSError("disk full")
        with mock.patch.object(WD.np, "save", fails), self.assertRaises(OSError):
            self.record()
        day = json.loads((self.work / "day.json").read_text(encoding="utf-8"))
        self.assertEqual(day, {"today": "2026-11-30T00:00:00Z", "seconds": {"cover": 1.0}})

    def test_h3_a_write_that_fails_leaves_world_json_whole(self):
        def fails(src, dst):
            raise OSError("disk full")
        with mock.patch.object(WD.os, "replace", fails), self.assertRaises(OSError):
            self.record()
        self.assertEqual(json.loads((self.w / "world.json").read_text(encoding="utf-8")), self.old)
        self.assertFalse((self.work / "day.json").exists())

    def test_h3_finish_writes_through_record_day(self):
        src = inspect.getsource(WD.finish)
        self.assertIn("record_day(", src)
        self.assertNotIn("WORLD_META).write_text", src)
        self.assertNotIn('"day.json").write_text', src)


class CoverMarker(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.t2w = Path(self.t.name) / "t2"
        self.clock = "2026-11-30T00:00:00Z"

    def test_h7_the_marker_names_its_files_and_is_none_without_them(self):
        DC.mark(self.t2w, {"clock": self.clock, **WD.T2_FILES})
        for f in WD.T2_FILES.values():
            (self.t2w / f).write_text("x")
        self.assertIsNotNone(DC.done(self.t2w, self.clock, needs=WD.T2_NEEDS))
        (self.t2w / "rects.npy").unlink()
        self.assertIsNone(DC.done(self.t2w, self.clock, needs=WD.T2_NEEDS))

    def test_h7_a_marker_of_before_the_fix_is_none(self):
        """a marker written by the loop before H7 names no files: the cover runs again, as with no marker"""
        DC.mark(self.t2w, {"clock": self.clock, "cstats": {}, "rinfo": {}, "seconds": {}})
        self.assertIsNone(DC.done(self.t2w, self.clock, needs=WD.T2_NEEDS))

    def test_h7_finish_marks_and_asks_with_the_files(self):
        src = inspect.getsource(WD.finish)
        self.assertIn("DC.done(t2w, day.today, needs=T2_NEEDS)", src)
        self.assertIn("**T2_FILES})", src)
        self.assertEqual(set(WD.T2_FILES.values()), {"codes.npy", "rects.npy", "cities.json"})


if __name__ == "__main__":
    unittest.main()
