"""The engine guard (tools/stream/engine_guard.py; design/topics/engine-fixes-ride-the-monthly-reseed.md): an
installed engine's identity (the same after a rebuild or a copy, another after a change), the world's record, the
declarations, the verdict, the loop's refusal (rule L31: a log line, no STOPPED, nothing written, before the resume
branches), the commands, and the seed's record. Every path is a folder of the test's own; no engine is built or run.
Run: python -m unittest tests.test_engine_guard"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "stream"))
import day_cache as DC  # noqa: E402
import engine_guard as EG  # noqa: E402
import planet_store_day as PSD  # noqa: E402

D1, D2 = "2026-11-28", "2026-11-29"
SRC_A, SRC_B = "a" * 64, "b" * 64
BAT = b"@rem start\r\nset DEFAULT_JVM_OPTS=\"-Xmx40g\" \"-Duser.timezone=America/Toronto\"\r\n"


def jar(path: Path, entries: dict, when=(2026, 11, 26, 9, 8, 0), order=None, deflate=True) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED if deflate else zipfile.ZIP_STORED) as z:
        for name in (order or list(entries)):
            z.writestr(zipfile.ZipInfo(name, when), entries[name])


def install(d: Path, stamp: str | None = SRC_A, klass: bytes = b"class Main v1", dep: bytes = b"dep v1",
            bat: bytes = BAT, **kw) -> Path:
    """an installed engine as installDist leaves it: lib/ with the engine's jar and a dependency, bin/ with scripts"""
    own = {"META-INF/MANIFEST.MF": b"Manifest-Version: 1.0\r\n", "openquests/MainKt.class": klass,
           "sc/presets.yml": b"presets"}
    if stamp:
        own[EG.STAMP] = (stamp + "\n").encode()
    jar(d / "lib" / EG.OWN_JAR, own, **kw)
    jar(d / "lib" / "osmpbf-1.8.0.jar", {"crosby/Fileformat.class": dep}, **kw)
    (d / "bin").mkdir(parents=True, exist_ok=True)
    (d / "bin" / "sc-open-quests-engine.bat").write_bytes(bat)
    (d / "bin" / "sc-open-quests-engine").write_bytes(b"#!/bin/sh\nexec java\n")
    return d


class Tmp(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def patch(self, target, **kw):
        for name, value in kw.items():
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)


class Identity(Tmp):
    def test_the_same_after_a_rebuild_of_the_same_sources(self):
        """another day's build: other times in the jars, entries packed in another order, even another class file
        (the two orders of ArrayMapData's bridge methods): the sources' hash is what counts"""
        a = install(self.d / "a")
        b = install(self.d / "b", klass=b"class Main v1, bridge methods swapped", when=(2026, 12, 3, 3, 30, 0),
                    order=None, deflate=False)
        self.assertEqual(EG.identify(a), EG.identify(b))
        self.assertEqual(EG.identify(a)["kind"], "source")

    def test_the_same_after_a_copy_and_with_other_line_ends_in_the_scripts(self):
        a = install(self.d / "a")
        shutil.copytree(a, self.d / "copy")
        lf = install(self.d / "lf", bat=BAT.replace(b"\r\n", b"\n"))
        self.assertEqual(EG.identity(a), EG.identity(self.d / "copy"))
        self.assertEqual(EG.identity(a), EG.identity(lf))

    def test_another_after_a_change(self):
        a = EG.identity(install(self.d / "a"))
        for name, kw in (("sources", {"stamp": SRC_B}), ("a dependency", {"dep": b"dep v2"}),
                         ("the JVM's options", {"bat": BAT.replace(b"America/Toronto", b"UTC")})):
            with self.subTest(name):
                self.assertNotEqual(a, EG.identity(install(self.d / name.replace(" ", "-"), **kw)))

    def test_a_new_dependency_jar_changes_it(self):
        a = install(self.d / "a")
        before = EG.identity(a)
        jar(a / "lib" / "extra-1.0.jar", {"x/Y.class": b"y"})
        self.assertNotEqual(before, EG.identity(a))

    def test_an_engine_built_before_the_hash_is_taken_by_its_jars_entries(self):
        """kind `built`: the same after a repack and a copy, another when a class changed"""
        a = install(self.d / "a", stamp=None)
        b = install(self.d / "b", stamp=None, when=(2026, 12, 3, 3, 30, 0), deflate=False)
        c = install(self.d / "c", stamp=None, klass=b"class Main v2")
        self.assertEqual(EG.identify(a), EG.identify(b))
        self.assertEqual(EG.identify(a)["kind"], "built")
        self.assertNotEqual(EG.identity(a), EG.identity(c))
        self.assertNotEqual(EG.identity(a), EG.identity(install(self.d / "s")))   # never taken for a stamped one

    def test_the_manifest_is_not_part_of_it(self):
        a = install(self.d / "a", stamp=None)
        before = EG.identity(a)
        own = a / "lib" / EG.OWN_JAR
        with zipfile.ZipFile(own) as z:
            entries = {n: z.read(n) for n in z.namelist()}
        entries["META-INF/MANIFEST.MF"] = b"Manifest-Version: 1.0\r\nBuilt-At: later\r\n"
        jar(own, entries)
        self.assertEqual(before, EG.identity(a))

    def test_no_engine_or_a_broken_one_is_a_guard_error(self):
        with self.assertRaises(EG.GuardError):
            EG.identity(self.d / "nothing")
        a = install(self.d / "a")
        (a / "lib" / "osmpbf-1.8.0.jar").write_bytes(b"not a zip")
        with self.assertRaises(EG.GuardError):
            EG.identity(a)
        with self.assertRaises(EG.GuardError):
            EG.identity(install(self.d / "b", stamp="not a hash"))


class Record(Tmp):
    def world(self, **meta) -> Path:
        w = self.d / "world-x"
        w.mkdir(exist_ok=True)
        (w / "world.json").write_text(json.dumps({"clock": f"{D1}T00:00:00Z", "quests": ["a"], **meta}))
        return w

    def test_a_world_seeded_before_the_guard_has_no_record(self):
        self.assertIsNone(EG.world_engine(self.world()))

    def test_the_record_is_written_whole_beside_the_other_keys_and_the_old_file_keeps_its_bytes(self):
        """`before/` holds a hard link to the day's world.json: the write replaces the file, never edits it"""
        w = self.world(days=[1, 2])
        old = (w / "world.json").read_bytes()
        os.link(w / "world.json", self.d / "before-world.json")
        EG.write_record(w, {"id": SRC_A, "kind": "source", "by": "seed"})
        meta = json.loads((w / "world.json").read_text())
        self.assertEqual(meta["engine"]["id"], SRC_A)
        self.assertEqual((meta["clock"], meta["quests"], meta["days"]), (f"{D1}T00:00:00Z", ["a"], [1, 2]))
        self.assertEqual((self.d / "before-world.json").read_bytes(), old)
        self.assertEqual(EG.world_engine(w)["by"], "seed")

    def test_the_days_record_keeps_it(self):
        """world_day.record_day writes world.json from the meta it read: the seed's engine stays through a day"""
        import world_day as WD
        w = self.world(engine={"id": SRC_A}, days=[], applied=[])
        (self.d / "work").mkdir()
        (self.d / "t2").mkdir()
        meta = json.loads((w / "world.json").read_text())
        import numpy as np
        WD.record_day(w, self.d / "work", self.d / "t2", meta, {"day": D2, "seconds": {}}, {},
                      lambda: np.zeros(0, dtype=np.int64))
        self.assertEqual(json.loads((w / "world.json").read_text())["engine"], {"id": SRC_A})


class Declarations(Tmp):
    A, B, C, X = "1" * 64, "2" * 64, "3" * 64, "9" * 64

    def test_joined_directly_backwards_and_through_a_third(self):
        rows = [{"from": self.A, "to": self.B}, {"from": self.C, "to": self.B}]
        self.assertEqual(len(EG.path_between(self.A, self.B, rows)), 1)
        self.assertEqual(len(EG.path_between(self.B, self.A, rows)), 1)   # the engine put back
        self.assertEqual(len(EG.path_between(self.A, self.C, rows)), 2)   # the seed's, a speed-up, the next one
        self.assertIsNone(EG.path_between(self.A, self.X, rows))
        self.assertEqual(EG.path_between(self.A, self.A, []), [])

    def test_declare_appends_and_reads_back(self):
        f = self.d / "engine-neutral.json"
        self.assertEqual(EG.declarations(f), [])
        EG.declare(self.A, self.B, "a session", "the read's blobs", "replayday, 6,947 outputs equal", f)
        EG.declare(self.B, self.C, "kk", "one launch a group", "replayday", f)
        rows = EG.declarations(f)
        self.assertEqual([(r["from"], r["to"], r["by"]) for r in rows],
                         [(self.A, self.B, "a session"), (self.B, self.C, "kk")])
        self.assertTrue(all(r["at"] and r["why"] and r["proof"] for r in rows))
        self.assertNotIn(b"\r", f.read_bytes())

    def test_a_file_that_cannot_be_read_is_a_guard_error(self):
        f = self.d / "engine-neutral.json"
        for text in ("{", '{"neutral": [{"from": "x"}]}', '{"other": []}'):
            f.write_text(text)
            with self.assertRaises(EG.GuardError):
                EG.declarations(f)


class Armed(Tmp):
    """an installed engine, another one's identity, a world, the declarations and the off file"""

    def setUp(self):
        super().setUp()
        self.inst = install(self.d / "install")
        self.id = EG.identity(self.inst)
        self.other = EG.identity(install(self.d / "seed-install", stamp=SRC_B))
        self.neutral, self.off = self.d / "engine-neutral.json", self.d / "ENGINE-GUARD-OFF"
        self.w = self.d / "world-2026-11-18.0"
        self.w.mkdir()
        self.patch(EG, commit=lambda root=None: {"commit": "c" * 40, "dirty": False})

    def seeded(self, i=None):
        meta = {"clock": f"{D1}T00:00:00Z"}
        if i:
            meta["engine"] = {"id": i, "kind": "source", "at": "2026-12-01T22:40:00", "by": "seed"}
        (self.w / "world.json").write_text(json.dumps(meta))

    def verdict(self, env=None):
        return EG.verdict(self.w, self.inst, self.neutral, self.off, env or {})

class Verdict(Armed):
    def test_no_record_is_not_checked_and_no_engine_is_read(self):
        self.seeded()
        with mock.patch.object(EG, "identify", side_effect=AssertionError("not read")):
            v = self.verdict()
        self.assertEqual(v["state"], "unarmed")
        self.assertIn("adopt", v["line"])
        self.assertIsNone(EG.refusal(self.w, self.inst, self.neutral, self.off, {}))

    def test_the_seeds_engine(self):
        self.seeded(self.id)
        self.assertEqual(self.verdict()["state"], "same")

    def test_a_changed_engine_refuses_with_what_to_do(self):
        self.seeded(self.other)
        v = self.verdict()
        line = EG.refusal(self.w, self.inst, self.neutral, self.off, {})
        self.assertEqual((v["state"], v["line"]), ("changed", line))
        self.assertTrue(line.startswith("no day taken or resumed: the installed engine " + self.id[:12]))
        for part in (self.other[:12], "world-2026-11-18.0", "ccccccccc", "No STOPPED", "engine_guard.py neutral",
                     "the reseed on the 1st"):
            self.assertIn(part, line)
        self.assertNotIn("STOPPED:", line)   # L8: that text in the log means a run ended by a stop

    def test_a_declared_engine_passes_whichever_way_the_line_was_written(self):
        self.seeded(self.other)
        EG.declare(self.id, self.other, "kk", "a speed-up", "replayday", self.neutral)
        v = self.verdict()
        self.assertEqual(v["state"], "neutral")
        self.assertIn("declared count-neutral", v["line"])
        self.assertIn("kk", v["line"])

    def test_off_by_the_environment_or_the_file(self):
        self.seeded(self.other)
        self.assertEqual(self.verdict({"SCOQ_ENGINE_GUARD": "0"})["state"], "off")
        self.assertEqual(self.verdict({"SCOQ_ENGINE_GUARD": "1"})["state"], "changed")
        self.off.write_text("kk 12-05: the guard refused a rebuilt engine; looking\n")
        v = self.verdict()
        self.assertEqual(v["state"], "off")
        self.assertIn("looking", v["line"])

    def test_an_engine_or_a_declarations_file_that_cannot_be_read_refuses(self):
        self.seeded(self.other)
        self.neutral.write_text("{")
        self.assertEqual(self.verdict()["state"], "unreadable")
        self.neutral.unlink()
        shutil.rmtree(self.inst / "lib")
        line = EG.refusal(self.w, self.inst, self.neutral, self.off, {})
        self.assertTrue(line.startswith("no day taken or resumed: engine guard: no engine installed"))
        self.assertNotIn("STOPPED:", line)


class Loop(Armed):
    """planet_store_day.one_day with its steps recorded, not run (as tests/test_loop_rules.py's OneDayBase)"""

    def setUp(self):
        super().setUp()
        d, self.lines, self.calls = self.d, [], []
        for sub in ("store", "work/world-days"):
            (d / sub).mkdir(parents=True)
        self.patch(PSD, STORE=d / "store", STOPPED=d / "STOPPED", HOLD=d / "HOLD", RUNNING=d / "RUNNING",
                   LOG=d / "log.txt", LOC=d / "planet.loc", WORK=d / "work", WDAYS=d / "work" / "world-days",
                   WORLD=self.w, ENGINE_GUARD_OFF=self.off, log=self.lines.append,
                   pin_ahead=lambda day: None, europe_of=lambda s: d / "europe.osm.pbf",
                   diff_ends=lambda: {5191: (f"{D2}T00:00:00Z", d / "5191.osc.gz")},
                   world_finish=lambda dd, day: self.calls.append("finish"),
                   world_gate=lambda dd, day, o: self.calls.append("gate"),
                   store_tail=lambda dd, day, s, o, oracle, g: self.calls.append("tail"))
        self.patch(DC, PAUSE=d / "PAUSE")
        self.patch(EG, INSTALL=self.inst, NEUTRAL=self.neutral)
        self.patch(os, environ={k: v for k, v in os.environ.items() if k != "SCOQ_ENGINE_GUARD"})
        # a day stopped after its update: the store at D2, the node file and the world at D1
        (d / "store" / "store.json").write_text(json.dumps({"generations": [{"gen": 28, "day": D2}]}))
        (d / "planet.loc.state").write_text(f"{D1}T00:00:00Z\n")
        dd = PSD.WDAYS / D2
        dd.mkdir()
        (dd / "day.pkl").write_bytes(b"day")

    def files(self):
        return sorted(str(p.relative_to(self.d)) for p in self.d.rglob("*") if p.is_file()
                      and "install" not in p.parts[len(self.d.parts)])

    def test_a_changed_engine_takes_and_resumes_no_day_and_writes_nothing(self):
        """L31: before the resume branches, as the HOLD: a log line, no STOPPED, False, nothing written"""
        self.seeded(self.other)
        before = self.files()
        self.assertFalse(PSD.one_day())
        self.assertEqual(self.calls, [])
        self.assertEqual(len(self.lines), 1)
        self.assertTrue(self.lines[0].startswith("no day taken or resumed: the installed engine"))
        self.assertFalse(PSD.STOPPED.exists())
        self.assertEqual(self.files(), before)

    def test_days_ends_the_run_there_with_no_stop(self):
        self.seeded(self.other)
        self.assertEqual(PSD.days(40), 0)
        self.assertFalse(PSD.STOPPED.exists())

    def test_the_seeds_engine_a_declared_one_and_a_world_with_no_record_go_on(self):
        for name, seed, declared in (("same", self.id, False), ("declared", self.other, True), ("no record", None, False)):
            with self.subTest(name):
                self.calls.clear()
                self.neutral.unlink(missing_ok=True)
                (PSD.WDAYS / D2 / "finished").unlink(missing_ok=True)
                self.seeded(seed)
                if declared:
                    EG.declare(self.other, self.id, "kk", "a speed-up", "replayday", self.neutral)
                self.assertTrue(PSD.one_day())
                self.assertEqual(self.calls, ["finish", "gate", "tail"])

    def test_the_off_file_beside_the_store_lets_the_day_go_on(self):
        self.seeded(self.other)
        self.off.write_text("kk: looking\n")
        self.assertTrue(PSD.one_day())

    def test_hold_and_pause_come_first(self):
        self.seeded(self.other)
        PSD.HOLD.write_text("a reader")
        self.assertFalse(PSD.one_day())
        self.assertTrue(self.lines[-1].startswith("held:"))

    def test_the_runs_line_says_which_engine_and_never_stops_the_run(self):
        for seed, word in ((self.id, "is the one"), (None, "has no engine record")):
            self.seeded(seed)
            PSD.engine_guard_line()
            self.assertIn(word, self.lines[-1])
        self.seeded(self.other)
        n = len(self.lines)
        PSD.engine_guard_line()          # a changed engine is said by one_day, once
        self.assertEqual(len(self.lines), n)
        (self.w / "world.json").unlink()
        PSD.engine_guard_line()
        self.assertIn("not read at the run's start", self.lines[-1])


class Commands(Armed):
    def setUp(self):
        super().setUp()
        self.patch(EG, INSTALL=self.inst, NEUTRAL=self.neutral, RUNNING=self.d / "RUNNING",
                   live_world=lambda: self.w)

    def run_cmd(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = EG.main(list(argv))
        return code, out.getvalue()

    def test_adopt_records_the_installed_engine_once(self):
        self.seeded()
        code, out = self.run_cmd("adopt", "--by", "kk", "--why", "installed 11-26, the seed of 12-01 counted with it")
        rec = EG.world_engine(self.w)
        self.assertEqual((code, rec["id"], rec["kind"], rec["by"]), (0, self.id, "source", "adopt: kk"))
        self.assertEqual(rec["commit"], "c" * 40)
        self.assertEqual(self.verdict()["state"], "same")
        with self.assertRaises(SystemExit) as e:        # never a way to bless a changed engine
            self.run_cmd("adopt", "--by", "kk", "--why", "again")
        self.assertIn("has an engine record already", str(e.exception))

    def test_adopt_waits_for_a_run_to_end(self):
        self.seeded()
        EG.RUNNING.write_text("2026-12-03T14:45:02 1234\n")
        with self.assertRaises(SystemExit) as e:
            self.run_cmd("adopt", "--by", "kk", "--why", "x")
        self.assertIn("a run is going", str(e.exception))
        self.assertIsNone(EG.world_engine(self.w))

    def test_neutral_declares_from_the_worlds_seed_to_the_installed_engine(self):
        self.seeded(self.other)
        code, out = self.run_cmd("neutral", "--by", "kk", "--why", "both sides of a group in one launch",
                                 "--proof", "replayday on .scratch/r1/eu, 6,947 outputs equal")
        row = EG.declarations(self.neutral)[0]
        self.assertEqual((code, row["from"], row["to"]), (0, self.other, self.id))
        self.assertEqual(self.verdict()["state"], "neutral")
        with self.assertRaises(SystemExit) as e:
            self.run_cmd("neutral", "--by", "kk", "--why", "again", "--proof", "p")
        self.assertIn("already joined", str(e.exception))

    def test_neutral_takes_a_proven_builds_identity_and_refuses_what_is_none(self):
        """declared from the worktree's proven build before main is rebuilt: the rebuild must come out the same"""
        self.seeded(self.other)
        third = EG.identity(install(self.d / "worktree-install", stamp="c" * 64))
        self.run_cmd("neutral", "--by", "kk", "--why", "w", "--proof", "p", "--to", third)
        self.assertEqual(self.verdict()["state"], "changed")      # main's install is still another engine
        for args, word in ((["--to", self.other], "nothing to declare"), (["--to", "abc"], "not an identity")):
            with self.assertRaises(SystemExit) as e:
                self.run_cmd("neutral", "--by", "kk", "--why", "w", "--proof", "p", *args)
            self.assertIn(word, str(e.exception))
        self.seeded()
        with self.assertRaises(SystemExit) as e:
            self.run_cmd("neutral", "--by", "kk", "--why", "w", "--proof", "p")
        self.assertIn("no engine record", str(e.exception))

    def test_status_and_id(self):
        self.seeded(self.other)
        code, out = self.run_cmd("status")
        self.assertEqual(code, 1)
        self.assertIn("verdict   changed", out)
        self.seeded(self.id)
        self.assertEqual(self.run_cmd("status")[0], 0)
        self.assertEqual(self.run_cmd("id", "--install", str(self.inst)), (0, self.id + "\n"))


class Seed(Armed):
    """overture_switch's two steps: the engine kept before the count, recorded after the seed"""

    def setUp(self):
        super().setUp()
        import overture_switch as OS
        self.OS = OS
        self.patch(EG, INSTALL=self.inst)
        self.p = SimpleNamespace(release="2026-12-16.0", world=self.w, marks=self.w / "switch")
        self.seeded()

    def test_the_seed_records_the_engine_it_was_counted_with(self):
        self.OS.step(self.p, "engine", self.OS.engine_before)
        self.assertEqual(json.loads((self.p.marks / "engine.done").read_text())["id"], self.id)
        self.OS.step(self.p, "engine-record", self.OS.engine_record, self.p)
        rec = EG.world_engine(self.w)
        self.assertEqual((rec["id"], rec["by"], rec["why"]), (self.id, "seed", "overture_switch cutover 2026-12-16.0"))
        self.assertEqual(self.verdict()["state"], "same")

    def test_an_engine_installed_during_the_count_fails_the_cutover(self):
        self.OS.step(self.p, "engine", self.OS.engine_before)
        install(self.inst, stamp=SRC_B)
        with self.assertRaises(SystemExit) as e:
            self.OS.step(self.p, "engine-record", self.OS.engine_record, self.p)
        self.assertIn("changed during the cutover", str(e.exception))
        self.assertIsNone(EG.world_engine(self.w))
        self.assertFalse((self.p.marks / "engine-record.done").exists())


if __name__ == "__main__":
    unittest.main()
