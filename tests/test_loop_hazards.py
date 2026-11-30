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

    def test_h9_a_failure_outside_the_steps_is_a_stop(self):
        """H9: an exception outside `guarded` (a JSON read in store_tail, record_work's copy) writes STOPPED with its
        reason, as any failure inside a day does (L7); the run still ends with its line"""
        def day():
            raise OSError("[WinError 32] the file is in use: day.json")
        with mock.patch.object(PSD, "one_day", day), self.assertRaises(SystemExit) as e:
            self.main()
        self.assertEqual(e.exception.code, 1)
        self.assertIn("the day, outside its steps, failed: OSError: [WinError 32]", PSD.STOPPED.read_text())
        self.assertIn("STOPPED: the day, outside its steps, failed", self.text())
        self.assertIn("planet store run ended: 0 days", self.text())

    def test_h9_a_stop_inside_keeps_its_own_reason(self):
        with mock.patch.object(PSD, "one_day", lambda: PSD.stop("compact failed (exit 101)")), \
                self.assertRaises(SystemExit):
            self.main()
        self.assertIn("compact failed (exit 101)", PSD.STOPPED.read_text())
        self.assertNotIn("outside its steps", PSD.STOPPED.read_text())

    def test_h9_paused_and_memory_busy_are_no_stop(self):
        for e in (DC.Paused("PAUSE found"), PSD.WG.run.MemoryBusy("not enough memory")):
            def day(e=e):
                raise e
            self.assertEqual(PSD.days(40, day), 0)
            self.assertFalse(PSD.STOPPED.exists())





if __name__ == "__main__":
    unittest.main()
