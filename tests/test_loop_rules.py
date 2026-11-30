"""The world loop's rules that no test pinned (design/topics/the-world-loop-in-rust-what-it-must-keep.md, L1-L30):
how a run starts and ends (STOPPED, the waits, RUNNING, the publish), HOLD and PAUSE, the resume state machine, the
order of a new day and of the store's tail, the readers' lock, and the log as an interface (`day_metrics.day_steps`
on a real day's log). They pin the Python loop as it is, hazards included where the rule names one; the Rust loop
must pass them too. Nothing here touches the real store: every path is a folder of the test's own.
Run: python -m unittest tests.test_loop_rules"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "stream"))
import day_cache as DC  # noqa: E402
import day_metrics as DM  # noqa: E402
import planet_store_day as PSD  # noqa: E402
import store_lock as SL  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
D0, D1, D2 = "2026-11-27", "2026-11-28", "2026-11-29"


class Loop(unittest.TestCase):
    """the loop's paths in a folder of the test's own; its log lines kept in self.lines"""

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        d = self.d = Path(self.t.name)
        self.lines = []
        for sub in ("store", "world", "work/world-days", "keep"):
            (d / sub).mkdir(parents=True)
        self.patch(PSD, STORE=d / "store", STOPPED=d / "STOPPED", HOLD=d / "HOLD", RUNNING=d / "RUNNING",
                   LOG=d / "log.txt", LOC=d / "planet.loc", WORK=d / "work", WDAYS=d / "work" / "world-days",
                   WORLD=d / "world", KEEP=d / "keep", EXE=d / "tilestore-daily.exe", EXE_SRC=d / "tilestore.exe",
                   log=self.lines.append, qos=SimpleNamespace(start=lambda log: None, day_done=lambda k, log=None: None))
        self.patch(DC, PAUSE=d / "PAUSE")
        self.patch(PSD.WD, LOG_HOOK=None)   # main() sets it to the loop's log: put back after each test

    def patch(self, target, **kw):
        for name, value in kw.items():
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

    def state(self, store_day, gen, loc_day, world_day, clock=None):
        (self.d / "store" / "store.json").write_text(json.dumps({"generations": [{"gen": gen, "day": store_day}]}))
        (self.d / "planet.loc.state").write_text(f"{loc_day}T00:00:00Z\n")
        (self.d / "world" / "world.json").write_text(json.dumps({"clock": clock or f"{world_day}T00:00:00Z"}))

    def text(self):
        return "\n".join(self.lines)


# --- 1. starting and ending a run (L1-L5) ---------------------------------------------------------------------

class RunStartAndEnd(Loop):
    def setUp(self):
        super().setUp()
        (self.d / "tilestore.exe").write_bytes(b"exe")
        self.calls = []
        self.patch(PSD, days=self.fake_days, publish=lambda: self.calls.append(("publish", PSD.RUNNING.exists())),
                   end_orphans=lambda pid: self.calls.append(("orphans", pid)))

    def fake_days(self, max_days, day=None):
        self.calls.append(("days", PSD.RUNNING.read_text(encoding="utf-8")))
        return 0

    def main(self, *args):
        with mock.patch.object(sys, "argv", ["planet_store_day.py", "--console", *args]):
            return PSD.main()

    def test_stopped_refuses_with_exit_1_and_nothing_else(self):
        """L1: STOPPED: `refusing: ...`, exit 1; no RUNNING, no day, no publish"""
        PSD.STOPPED.write_text("2026-11-29T15:00:00 world gate failed\n")
        with self.assertRaises(SystemExit) as e:
            self.main("--no-wait")
        self.assertEqual(e.exception.code, 1)
        self.assertEqual(self.calls, [])
        self.assertFalse(PSD.RUNNING.exists())
        self.assertIn("refusing:", self.text())
        self.assertIn("world gate failed", self.text())

    def test_running_is_iso_and_pid_and_goes_before_the_ended_line_and_the_publish(self):
        """L4, L5, L6: the binary copied, `started` logged, RUNNING = "<iso> <pid>\\n" while the days run; then
        RUNNING removed, `planet store run ended: <n> days` logged, the publish run (with RUNNING gone)"""
        self.main("--no-wait")
        what, text = self.calls[0]
        self.assertEqual(what, "days")
        self.assertRegex(text, r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d \d+\n$")
        self.assertEqual(int(text.split()[1]), os.getpid())       # PSD's reader
        self.assertEqual(int(text.split()[-1]), os.getpid())      # overture_switch's reader
        self.assertEqual(self.calls[1], ("publish", False))
        self.assertFalse(PSD.RUNNING.exists())
        self.assertEqual(PSD.EXE.read_bytes(), b"exe")
        started = [i for i, x in enumerate(self.lines) if x.startswith("planet store run started")]
        ended = [i for i, x in enumerate(self.lines) if x.startswith("planet store run ended: 0 days")]
        self.assertEqual(len(started), 1)
        self.assertEqual(len(ended), 1)
        self.assertLess(started[0], ended[0])

    def test_a_stop_inside_the_days_still_removes_running_logs_ended_and_publishes(self):
        """L5: the publish runs after a stop too, RUNNING gone first, the ended line logged (0 days: this fake
        `days` counts none; test_loop_hazards counts real ones, H4)"""
        def stopping(max_days, day=None):
            self.calls.append(("days", None))
            raise SystemExit(1)
        with mock.patch.object(PSD, "days", stopping):
            with self.assertRaises(SystemExit):
                self.main("--no-wait")
        self.assertEqual(self.calls, [("days", None), ("publish", False)])
        self.assertFalse(PSD.RUNNING.exists())
        self.assertIn("planet store run ended: 0 days", self.text())

    def test_an_unreadable_running_is_another_run_not_ours(self):
        """L3: RUNNING whose pid cannot be read: not starting, exit 0, no publish, RUNNING left as it was"""
        PSD.RUNNING.write_text("garbage\n")
        self.assertIsNone(self.main("--no-wait"))
        self.assertEqual(self.calls, [])
        self.assertEqual(PSD.RUNNING.read_text(), "garbage\n")
        self.assertIn("not starting", self.text())

    @unittest.skipUnless(sys.platform == "win32", "tasklist")
    def test_a_live_running_is_another_run(self):
        """L3: RUNNING naming a live process (this one): not starting, no publish"""
        PSD.RUNNING.write_text(f"2026-11-29T14:45:00 {os.getpid()}\n")
        self.assertIsNone(self.main("--no-wait"))
        self.assertEqual(self.calls, [])
        self.assertTrue(PSD.RUNNING.exists())

    @unittest.skipUnless(sys.platform == "win32", "tasklist")
    def test_a_dead_running_is_taken_over_after_its_orphans_are_ended(self):
        """L3: RUNNING naming a process that is gone: `taking over`, end_orphans(pid), then the run as usual"""
        p = subprocess.Popen([sys.executable, "-c", "pass"])
        p.wait()
        PSD.RUNNING.write_text(f"2026-11-29T14:45:00 {p.pid}\n")
        self.main("--no-wait")
        self.assertEqual(self.calls[0], ("orphans", p.pid))
        self.assertEqual(self.calls[1][0], "days")
        self.assertEqual(int(self.calls[1][1].split()[1]), os.getpid())
        self.assertEqual(self.calls[2], ("publish", False))
        self.assertIn("taking over", self.text())

    def test_the_monthly_job_past_8_hours_is_no_run(self):
        """L2: the monthly planet job still running after 8 h: no days, no RUNNING, no publish"""
        sleeps = []
        self.patch(PSD, daily_run_going=lambda: False, inputs_going=lambda: False, monthly_going=lambda: True)
        with mock.patch.object(PSD.time, "sleep", sleeps.append):
            self.assertIsNone(self.main())
        self.assertEqual(len(sleeps), 480)
        self.assertEqual(self.calls, [])
        self.assertFalse(PSD.RUNNING.exists())
        self.assertIn("after 8 h: no days this run", self.text())

    def test_the_daily_run_and_the_inputs_are_waited_for_then_the_run_goes_on(self):
        """L2: up to 3 h for the daily run, up to 1 h for the inputs, one line each, then the run"""
        sleeps = []
        self.patch(PSD, daily_run_going=lambda: True, inputs_going=lambda: True, monthly_going=lambda: False)
        with mock.patch.object(PSD.time, "sleep", sleeps.append):
            self.main()
        self.assertEqual(len(sleeps), 180 + 60)
        self.assertEqual([c[0] for c in self.calls], ["days", "publish"])
        self.assertEqual(sum("waiting for it (up to 3 h)" in x for x in self.lines), 1)
        self.assertEqual(sum("waiting for them (up to 1 h)" in x for x in self.lines), 1)


class Guarded(Loop):
    def test_an_earlier_stops_reason_stands(self):
        """L7: a failure after a stop() inside the step goes up as it is; STOPPED keeps the first reason"""
        PSD.STOPPED.write_text("2026-11-29T15:00:00 the first reason\n")

        def fails():
            raise SystemExit(1)
        with self.assertRaises(SystemExit):
            PSD.guarded("a step", fails)
        self.assertEqual(PSD.STOPPED.read_text(), "2026-11-29T15:00:00 the first reason\n")
        self.assertNotIn("STOPPED:", self.text())


# --- 2. HOLD, PAUSE and the resume state machine (L9, L10, L16, L19) ------------------------------------------

class OneDayBase(Loop):
    """one_day with its steps recorded, not run"""

    def setUp(self):
        super().setUp()
        self.calls = []
        osc = self.d / "5191.osc.gz"
        osc.write_bytes(b"osc")
        osc.with_name("5191.state.txt").write_text("timestamp=2026-11-29T00\\:00\\:00Z\n")
        self.osc, self.oracle = osc, self.d / "europe-2026-11-29.osm.pbf"
        self.patch(PSD, pin_ahead=lambda d: None, europe_of=lambda s: self.oracle,
                   diff_ends=lambda: {5191: (f"{D2}T00:00:00Z", self.osc)},
                   world_finish=lambda dd, d: self.calls.append(("finish", d)),
                   world_gate=lambda dd, d, o: self.calls.append(("gate", d, (dd / "finished").exists())),
                   store_tail=lambda dd, d, s, o, oracle, g: self.calls.append(("tail", d, g)))


class OneDay(OneDayBase):
    def test_pause_comes_before_everything_even_the_stores_state(self):
        """L10: PAUSE: `paused: ...`, no day; the store's state is not even read (there is none here)"""
        DC.PAUSE.write_text("by hand")
        PSD.HOLD.write_text("a reader")
        self.assertFalse(PSD.one_day())
        self.assertTrue(self.lines[0].startswith("paused:"))
        self.assertEqual(self.calls, [])

    def test_hold_holds_a_resume_too(self):
        """L9: HOLD is checked before the resume branches: a day stopped after its update is not resumed"""
        self.state(D2, 28, D1, D1)
        (PSD.WDAYS / D2).mkdir()
        (PSD.WDAYS / D2 / "day.pkl").write_bytes(b"day")
        PSD.HOLD.write_text("a reader")
        self.assertFalse(PSD.one_day())
        self.assertEqual(self.calls, [])
        self.assertTrue(self.lines[0].startswith("held:"))

    def test_a_clock_not_at_a_days_start_is_a_stop(self):
        """L11: the world's clock must be a day's start"""
        self.state(D1, 27, D1, D1, clock=f"{D1}T00:00:01Z")
        with self.assertRaises(SystemExit):
            PSD.one_day()
        self.assertIn("not a day's start", PSD.STOPPED.read_text())

    def resumable(self, world_day, finished):
        self.state(D2, 28, D1, world_day)
        dd = PSD.WDAYS / D2
        dd.mkdir()
        (dd / "day.pkl").write_bytes(b"day")
        if finished:
            (dd / "finished").write_text("")
        return dd

    def test_store_at_d_world_at_d_minus_1_resumes_the_finish_then_gate_and_tail(self):
        """L16: store D, node file D-1, world D-1: finish, `finished`, the gate, the tail on the store's generation"""
        dd = self.resumable(D1, finished=False)
        self.assertTrue(PSD.one_day())
        self.assertEqual(self.calls, [("finish", D2), ("gate", D2, True), ("tail", D2, 28)])
        self.assertTrue((dd / "finished").exists())
        self.assertIn(f"== day {D2}: resuming", self.text())

    def test_world_at_d_without_finished_finishes_again(self):
        """L16: world D but no `finished` (killed between world.json and the marker): finish again"""
        self.resumable(D2, finished=False)
        self.assertTrue(PSD.one_day())
        self.assertEqual([c[0] for c in self.calls], ["finish", "gate", "tail"])

    def test_world_at_d_with_finished_goes_on_from_the_gate(self):
        """L16, L19: world D and `finished`: no finish, the gate, the tail"""
        self.resumable(D2, finished=True)
        self.assertTrue(PSD.one_day())
        self.assertEqual(self.calls, [("gate", D2, True), ("tail", D2, 28)])

    def test_a_resume_without_its_day_pkl_is_a_stop(self):
        """L16: the store moved but day.pkl is gone: the day cannot be resumed"""
        self.state(D2, 28, D1, D1)
        with self.assertRaises(SystemExit):
            PSD.one_day()
        self.assertIn("cannot be resumed", PSD.STOPPED.read_text())
        self.assertEqual(self.calls, [])

    def test_any_other_mix_of_clocks_is_a_stop(self):
        """L16: the store at D, the node file at D-2: no state a day starts or resumes from"""
        self.state(D2, 28, D0, D1)
        with self.assertRaises(SystemExit):
            PSD.one_day()
        self.assertIn("not a state a day starts or resumes from", PSD.STOPPED.read_text())

    def test_all_at_d_with_a_finished_day_folder_ends_its_checks_then_looks_for_the_next_day(self):
        """L16: store, node file and world at D, the day's folder with `finished`: the gate and the tail of D, then
        D+1 in the same call (no diff to it here: done for now)"""
        self.state(D2, 28, D2, D2)
        (PSD.WDAYS / D2).mkdir()
        (PSD.WDAYS / D2 / "finished").write_text("")
        self.assertFalse(PSD.one_day())
        self.assertEqual(self.calls, [("gate", D2, True), ("tail", D2, 28)])
        self.assertIn("the store's checks and compaction, resumed", self.text())
        self.assertIn("done for now", self.lines[-1])


class NewDay(OneDayBase):
    """L12: a new day's order, the update's preconditions (day.pkl read back, PAUSE right before it)"""

    def setUp(self):
        super().setUp()
        self.state(D1, 27, D1, D1)
        self.day = SimpleNamespace(diff=self.osc, gen_before=27, today=f"{D2}T00:00:00Z", last_node={}, old_rows=[],
                                   T={})
        real_check = DC.check_pause

        def check_pause(where):
            self.calls.append(("check_pause", where))
            real_check(where)

        def run(args, what, ok_codes=(0,)):
            self.calls.append(("run", what))
            return 0, ""
        self.patch(PSD, day_disk_short=lambda d: None, run_quests=lambda: Path("v64.1.json"), run=run,
                   snapshot=lambda before: self.calls.append(("snapshot", before.name)),
                   write_facts=lambda: self.calls.append(("facts",)))
        self.patch(PSD.DC, check_pause=check_pause)
        self.patch(PSD.DM, write_steps=lambda w, d, log_file, log=None: self.calls.append(("steps", d)))
        self.patch(PSD.WD, notes_until=lambda w: "9999-12-31T00:00:00Z", quiet=lambda m=0: None,
                   prepare=self.prepare, save_day=lambda d, p: self.calls.append(("save_day", p.name)),
                   load_day=lambda p, log=None: self.calls.append(("load_day", p.name)) or self.day)

    def prepare(self, *a, **kw):
        self.calls.append(("prepare",))
        return self.day

    def test_the_order_of_a_new_day(self):
        self.assertTrue(PSD.one_day())
        self.assertEqual(self.calls, [
            ("snapshot", "before"), ("prepare",), ("save_day", "day.pkl"), ("load_day", "day.pkl"),
            ("check_pause", f"the store's update to {D2}"), ("run", "update 5191"), ("finish", D2),
            ("gate", D2, True), ("tail", D2, 28), ("steps", D2), ("facts",)])
        self.assertTrue((PSD.KEEP / "5191.osc.gz").exists())
        self.assertTrue((PSD.KEEP / "5191.state.txt").exists())
        self.assertIn(f"== day {D2}: diff 5191 on generation 27", self.text())

    def test_a_pause_placed_during_prepare_stops_before_the_update(self):
        """L10, L13: PAUSE before the update: the day can begin again from scratch, so it stops there"""
        def prepare(*a, **kw):
            DC.PAUSE.write_text("by hand")
            return self.day
        with mock.patch.object(PSD.WD, "prepare", prepare):
            with self.assertRaises(DC.Paused):
                PSD.one_day()
        self.assertNotIn(("run", "update 5191"), self.calls)
        self.assertFalse(PSD.STOPPED.exists())

    def test_a_day_pkl_that_reads_back_otherwise_is_a_stop_before_the_update(self):
        """L12: day.pkl read back and compared before the update"""
        other = SimpleNamespace(**{**vars(self.day), "gen_before": 26})
        with mock.patch.object(PSD.WD, "load_day", lambda p, log=None: other):
            with self.assertRaises(SystemExit):
                PSD.one_day()
        self.assertNotIn(("run", "update 5191"), self.calls)
        self.assertIn("does not read back", PSD.STOPPED.read_text())


# --- 3. finish and gate markers (L16, L17, L19) ----------------------------------------------------------------

class WorldFinish(Loop):
    def setUp(self):
        super().setUp()
        self.calls = []
        self.dd = PSD.WDAYS / D2
        self.dd.mkdir()
        self.day = SimpleNamespace(today=f"{D2}T00:00:00Z", prev=f"{D1}T00:00:00Z")

        def finish(day):
            self.calls.append(("finish", (self.dd / "finishing").exists()))
            return {"seconds": {}}
        self.patch(PSD, restore=lambda before, d: self.calls.append(("restore", d)))
        self.patch(PSD.WD, load_day=lambda p, log=None: self.day, quiet=lambda m=0: None, finish=finish)

    def test_a_first_finish_writes_finishing_before_it_and_puts_nothing_back(self):
        """L17: world at D-1, no `finishing`: no restore; `finishing` written before WD.finish"""
        self.state(D2, 28, D1, D1)
        PSD.world_finish(self.dd, D2)
        self.assertEqual(self.calls, [("finish", True)])

    def test_finishing_left_by_a_run_that_stopped_puts_the_world_back_first(self):
        """L17: `finishing` there: the world put back from before/, then finish"""
        self.state(D2, 28, D1, D1)
        (self.dd / "finishing").write_text("")
        PSD.world_finish(self.dd, D2)
        self.assertEqual(self.calls, [("restore", D2), ("finish", True)])

    def test_a_world_not_at_d_minus_1_is_put_back_first(self):
        """L17: the world's clock is not the day's prev: put back first"""
        self.state(D2, 28, D1, D2)
        PSD.world_finish(self.dd, D2)
        self.assertEqual(self.calls, [("restore", D2), ("finish", True)])

    def test_a_day_pkl_for_another_day_is_a_stop(self):
        self.state(D2, 28, D1, D1)
        self.day.today = f"{D1}T00:00:00Z"
        with self.assertRaises(SystemExit):
            PSD.world_finish(self.dd, D2)
        self.assertEqual(self.calls, [])


class WorldGate(Loop):
    def setUp(self):
        super().setUp()
        self.dd = PSD.WDAYS / D2
        (self.dd / "gate").mkdir(parents=True)
        self.asked = []

    def gate(self, ok):
        def g(world, day, oracle, out, log=None):
            self.asked.append(day)
            return {"ok": ok, "equal": 31, "cities": 32, "open world": 100, "open clip": 101, "rel": 0.01,
                    "worst city rel": 0.02, "missing": []}
        return mock.patch.object(PSD.WG, "gate", g)

    def test_a_gate_that_passed_is_not_asked_again(self):
        """L19"""
        (self.dd / "gate" / "gate.json").write_text(json.dumps({"ok": True}))
        with self.gate(True):
            PSD.world_gate(self.dd, D2, Path("clip.pbf"))
        self.assertEqual(self.asked, [])

    def test_a_gate_that_failed_before_is_asked_again(self):
        (self.dd / "gate" / "gate.json").write_text(json.dumps({"ok": False}))
        with self.gate(True):
            PSD.world_gate(self.dd, D2, Path("clip.pbf"))
        self.assertEqual(self.asked, [D2])

    def test_a_failing_gate_is_a_stop(self):
        with self.gate(False):
            with self.assertRaises(SystemExit):
                PSD.world_gate(self.dd, D2, Path("clip.pbf"))
        self.assertIn("gate for 2026-11-29 failed", PSD.STOPPED.read_text())


# --- 4. the store's tail (L12, L14) ----------------------------------------------------------------------------

class StoreTail(Loop):
    SUBCMP = {"interior": 10, "same": 10, "differ": 0, "onlyPlanet": 0, "onlyClip": 0}
    WHY = {"explained": 0, "tiles": 0, "extraWays": 0, "notExplained": 0}

    def setUp(self):
        super().setUp()
        self.state(D2, 28, D2, D2)
        self.dd = PSD.WDAYS / D2
        (self.dd / "gate").mkdir(parents=True)
        (self.dd / "gate" / "gate.json").write_text(json.dumps({"ok": True}))
        (self.dd / "finished").write_text("")
        self.keep = PSD.WORLD / "days" / D2
        self.calls = []
        self.subcmp, self.compact_fails = dict(self.SUBCMP), False
        self.patch(PSD, run=self.fake_run, pins_edit=lambda add=(), drop=(): None,
                   record_work=self.record_work, delete_bulk=self.delete_bulk)

    def record_work(self, dd, nxt):
        self.calls.append("record_work")
        self.keep.mkdir(parents=True, exist_ok=True)

    def delete_bulk(self, dd):
        self.calls.append("delete_bulk")
        return SimpleNamespace(join=lambda: self.calls.append("join"), seconds=0.0)

    def fake_run(self, args, what, ok_codes=(0,)):
        name = what.split()[0]
        self.calls.append(name if name != "loc" else " ".join(what.split()[:2]))
        if name == "compact":
            self.calls.append(("gate.json kept", (self.keep / "gate.json").exists()))
            if self.compact_fails:
                PSD.stop("compact failed (exit 1)")
        if name == "subcmp":
            return 0, json.dumps(self.subcmp)
        if name == "why":
            return 0, json.dumps(self.WHY)
        return 0, ""

    def tail(self):
        with mock.patch("shutil.disk_usage", lambda p: SimpleNamespace(free=500 * 2**30)):
            PSD.store_tail(self.dd, D2, 5191, Path("5191.osc.gz"), Path("europe.osm.pbf"), 28)

    def test_the_order_and_gate_json_only_after_compaction(self):
        """L12, L14: checks, record, delete beside compact (joined), only then gate.json into W/days/D; the day's
        folder goes last; the node file already at D: no `loc advance`"""
        self.tail()
        self.assertEqual(self.calls, ["loc check", "cut", "subcmp", "why", "record_work", "delete_bulk", "compact",
                                      ("gate.json kept", False), "join"])
        self.assertTrue((self.keep / "gate.json").exists())
        self.assertFalse(self.dd.exists())
        self.assertTrue(self.lines[-1].startswith(f"== day {D2} done: generation 28") or
                        any(x.startswith(f"== day {D2} done: generation 28") for x in self.lines))

    def test_the_node_file_at_d_minus_1_is_advanced_first(self):
        """L19: `loc advance` only when the node file is not at D yet"""
        (self.d / "planet.loc.state").write_text(f"{D1}T00:00:00Z\n")
        self.tail()
        self.assertEqual(self.calls[:2], ["loc advance", "loc check"])

    def test_a_compaction_that_stops_joins_the_delete_and_leaves_the_day_ungated(self):
        """L12, L14: compact stops the run: the delete thread is joined, gate.json is not in W/days/D, the day's
        folder (finished, gate/) stays for the resume"""
        self.compact_fails = True
        with self.assertRaises(SystemExit):
            self.tail()
        self.assertEqual(self.calls[-1], "join")
        self.assertFalse((self.keep / "gate.json").exists())
        self.assertTrue((self.dd / "finished").exists())
        self.assertTrue((self.dd / "gate" / "gate.json").exists())

    def test_a_tile_only_in_the_clip_is_a_stop_before_anything_is_recorded(self):
        self.subcmp["onlyClip"] = 3
        with self.assertRaises(SystemExit):
            self.tail()
        self.assertNotIn("record_work", self.calls)
        self.assertIn("tiles only in the clip", PSD.STOPPED.read_text())


# --- 5. the readers' lock (SL) and the log as an interface (L8, L28) -------------------------------------------

class StoreLock(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        d = self.d = Path(self.t.name)
        for name in ("HOLD", "RUNNING", "STOPPED"):
            p = mock.patch.object(SL, name, d / name)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(SL, "LOG", d / "planet-store.log")
        p.start()
        self.addCleanup(p.stop)

    def log(self, *lines):
        SL.LOG.write_text("".join(f"[2026-11-29T14:45:0{i}] {x}\n" for i, x in enumerate(lines)), encoding="utf-8")

    def test_running_is_a_run_going(self):
        SL.RUNNING.write_text("2026-11-29T14:45:00 123\n")
        self.assertTrue(SL.run_going())

    def test_the_log_says_a_run_is_going_until_ended_or_stopped(self):
        """L5, L8: started without ended is a run going; `ended` or `STOPPED:` after it is a run's end"""
        self.assertFalse(SL.run_going())
        self.log("planet store run started; binary x copied")
        self.assertTrue(SL.run_going())
        self.log("planet store run started; binary x copied", "planet store run ended: 1 days")
        self.assertFalse(SL.run_going())
        self.log("planet store run started; binary x copied", "STOPPED: compact failed (exit 1) (remove ...)")
        self.assertFalse(SL.run_going())

    def test_a_stopped_store_is_not_read(self):
        SL.STOPPED.write_text("2026-11-29T15:00:00 why\n")
        with self.assertRaises(SystemExit):
            with SL.reading("a test"):
                pass
        self.assertFalse(SL.HOLD.exists())

    def test_a_reader_adds_and_removes_its_own_hold_and_waits_for_a_run(self):
        going = [True, True, False]
        sleeps = []
        with mock.patch.object(SL, "run_going", lambda: going.pop(0)), \
                mock.patch.object(SL.time, "sleep", sleeps.append):
            with SL.reading("a test"):
                self.assertIn("a test", SL.HOLD.read_text())
        self.assertEqual(len(sleeps), 2)
        self.assertFalse(SL.HOLD.exists())

    def test_a_hold_someone_else_set_is_left_in_place(self):
        SL.HOLD.write_text("seed day\n")
        with SL.reading("a test"):
            pass
        self.assertEqual(SL.HOLD.read_text(), "seed day\n")


class DayStepsOnARealLog(unittest.TestCase):
    """L28: the log as an interface. 11-29's day as the live loop logged it (tests/fixtures/planet-store-2026-11-29
    .log, its own lines and tilestore's stderr), read by day_metrics.day_steps, is the steps.json the day kept
    (fixtures/steps-2026-11-29.json, `watch` aside: it compares with earlier days). A loop whose lines drift fails
    here, where hand-written fixtures would not."""

    def test_the_day_reads_as_it_did(self):
        rec = DM.day_steps((FIX / "planet-store-2026-11-29.log").read_text(encoding="utf-8"), D2)
        kept = json.loads((FIX / "steps-2026-11-29.json").read_text(encoding="utf-8"))
        kept.pop("watch")
        self.assertEqual(rec, kept)

    def test_the_parts_every_day_has(self):
        rec = DM.day_steps((FIX / "planet-store-2026-11-29.log").read_text(encoding="utf-8"), D2)
        for step in ("update", "compact", "subcmp", "why", "cut"):
            self.assertIn(step, rec["steps"], step)
        self.assertTrue(rec["gate"])
        self.assertIn("finish", rec)
        self.assertIn("prepare", rec)
        self.assertRegex(rec["ended"], r"^2026-11-29T\d\d:\d\d:\d\d$")


if __name__ == "__main__":
    unittest.main()
