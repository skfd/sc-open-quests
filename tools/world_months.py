"""The world's monthly backfill: every place's counts on the 1st of each month from 2017-01 to 2026-10, out of one
planet history file (design/topics/the-worlds-monthly-backfill.md; how it was proved on Berlin:
journal/2026-12-17-the-month-driver.md).

  python tools/world_months.py init  [--base CHECKOUT] [--world W] [--engine DIR] [--quests FILE] [--notes-dump FILE]
                                     [--only f4,f113] [--check-cities berlin,...]
  python tools/world_months.py trim  --history FILE | --history - --expect-bytes N | --expect-md5 HEX
  python tools/world_months.py cut   [--drop-trim]
  python tools/world_months.py run   [--months 2017-01,2020-01] [--engines 2] [--heap-gb 30] [--keep-work]
  python tools/world_months.py sum   --months 2017-01
  python tools/world_months.py check --months 2017-01 [--heap-gb 30]
  python tools/world_months.py status

Every command takes --root DIR, the driver's own folder (default .scratch/world-months). Each step goes on at its
markers: run it again after a stop. One process works on a root at a time (ROOT/driver.pid).

- **init**: what all 118 months share, copied into the root so that nothing done to the checkout splits the series:
  the installed engine, the newest quests file, the live world's plan (its files, cells, parts and outlines), the
  check's cities, and a clip of the newest notes dump per plan file. Hashes of them go to init.json; their digest, the
  pin, is in every marker, and a month counted under another pin is refused. --base is the checkout they come from
  and whose daily loop is kept clear of. --only keeps these plan files (a canary, a proof).
- **trim**: the history file from a day before the first month on, with version and timestamp as the only metadata.
  From a file, or from stdin ("-"), where the bytes or the md5 the source names must be given: a download that breaks
  off between two blocks would otherwise pass for a whole file. This tool downloads nothing.
- **cut**: first each check city's own clip out of the trimmed file, then the plan's files in two stages, regions and
  files, all with history (world_cells.cut). After it nothing reads the trimmed file: --drop-trim deletes it.
- **run**: the months in order (the Januaries, the Julys, April and October, the rest). A thread slices the files at
  the month, at most AHEAD ahead of the engines; the engines start as memory allows (world_cells.schedule); a counted
  file's slice is deleted. Then `sum` and `check`; a month that passes loses its work folder, one that fails stops the
  run.
- **sum**: the month's cells added up by part into months/<YYYY-MM-01>/counts.{json,npz}. Refused while a plan file is
  uncounted, counted under another pin, or lacks a part or a quest the others have.
- **check**: the check cities counted whole, each out of its own clip, against the month's osm-<city> parts; the bar is
  world_gate's. Writes months/<YYYY-MM-01>/check.json, "ok" true or false.
- **status**: one screen.

Heavy work runs only in the loop's gap: `closed` says why not now. ROOT/PAUSE (its text the reason) holds this driver
alone: no new slice and no new engine starts while it exists.
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "tools", ROOT / "tools" / "stream"):
    sys.path.insert(0, str(_p))
import day_cache  # noqa: E402
import overture_switch  # noqa: E402
import run as runmod  # noqa: E402
import store_lock  # noqa: E402
import world_cells as wc  # noqa: E402

FIRST, LAST = (2017, 1), (2026, 10)      # the world's own days start 2026-11-01
TRIM_FROM = "2016-12-31T00:00:00Z"       # a day before the first month
TRIM_TO = "2027-01-01T00:00:00Z"         # past the last month: a finer grid of dates can follow from the same files
CHECK_CITIES = ["toronto", "vancouver", "berlin", "paris", "london-gb", "moscow", "istanbul", "stockholm"]
IMAGE = "name-ru-repair-osmium"
AHEAD = 2              # slices waiting for an engine, at most
BAR = 0.001            # the owner's bar, as tools/stream/world_gate.py
MIN_FREE_GB = 60       # on the root's disk: tilestore's 40 GiB floor and room for the slices
MEASURES = ["open", "agedOnly"]
CUT_BYTES_S = 15e6     # bytes in a second through a history cut or trim (Berlin, 2026-11-27): how far ahead to look


# --- the loop's gap ------------------------------------------------------------------------------------------------

DAILY = (19, 45)                     # kk-SCOpenQuests-planetstore, 14:45 at a fixed -05:00 (OPERATING.md section 1)
LEAD = timedelta(minutes=40)         # nothing starts this close before it
LIMIT = timedelta(hours=12)          # the task's own limit; overture_switch calls the publish lock stale after as long
MAX_AHEAD = timedelta(hours=16)      # a longer step could never start: the gap is about 20 h


@dataclass(frozen=True)
class Markers:
    """where a checkout's loop says what it does"""
    running: Path
    pause: Path
    publish_lock: Path
    shadow: Path
    log: Path

    @classmethod
    def of(cls, base: Path) -> "Markers":
        """the loop's own paths, read from its code, in the checkout `base` (a worktree's are not the loop's)"""
        def at(p: Path) -> Path:
            return Path(base) / p.relative_to(ROOT)
        return cls(at(store_lock.RUNNING), at(day_cache.PAUSE), at(overture_switch.PUBLISH_LOCK),
                   Path(base) / ".scratch" / "rust-shadow", at(store_lock.LOG))


def loop_log(log: Path, tail: int = 1 << 20) -> list[tuple[datetime, str]]:
    """the loop's own lines at the log's end, (time, text); their times are written in local time"""
    if not log.exists():
        return []
    with open(log, "rb") as fh:
        fh.seek(max(0, log.stat().st_size - tail))
        text = fh.read().decode("utf-8", errors="replace")
    return [(datetime.fromisoformat(m[1]).astimezone(), m[2])
            for m in re.finditer(r"^\[(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)\] (.*?)\r?$", text, re.M)]


def closed(now: datetime, m: Markers, lines: list[tuple[datetime, str]] | None = None,
           ahead: timedelta = timedelta(0)) -> str | None:
    """why heavy work may not start now, or None: the gap between the loop's publish and 40 minutes before its next
    run. `now` has a zone; `lines`: loop_log's (read from the log when None); `ahead`: how long the step takes, at
    most MAX_AHEAD of it counted.

    The markers do not say all of it. RUNNING goes before the publish, the publish lock is there only inside
    world_publish, and a started task may wait hours for its inputs before it claims RUNNING. So from the daily start
    on, the log must say that the run is over: its `publish:` line, or `refusing:` (a STOPPED: no run, no publish).
    `not starting` says only that another run is at it, whose publish line comes. A run that never says it counts as
    gone after the task's 12 h limit."""
    for p, what in ((m.pause, "the loop's PAUSE"), (m.running, "the loop is running (RUNNING)"),
                    (m.shadow, "a Rust shadow day (rust-shadow)")):
        if p.exists():
            return what
    try:
        if now.timestamp() - m.publish_lock.stat().st_mtime < LIMIT.total_seconds():
            return "the world's publish (daily.lock)"
    except FileNotFoundError:
        pass
    utc = now.astimezone(timezone.utc)
    start = utc.replace(hour=DAILY[0], minute=DAILY[1], second=0, microsecond=0)
    after = start if start > utc else start + timedelta(days=1)      # the next daily start, and the last one
    before = after - timedelta(days=1)
    if utc >= after - LEAD - min(ahead, MAX_AHEAD):
        return f"too close to the daily run at {after.astimezone():%H:%M}" + (
            f" for a step of {ahead.total_seconds() / 3600:.1f} h" if ahead else "")
    started, over = None, False       # the last run that has not published yet; today's run is over
    for t, text in loop_log(m.log) if lines is None else lines:
        if text.startswith("planet store run started"):
            started = t
        elif text.startswith("publish:"):
            started = None
            over = over or t >= before
        elif text.startswith("refusing:"):
            over = over or t >= before
    if started and now - started < LIMIT:
        return "the loop's run has not published yet"
    if not over and utc - before < LIMIT:
        return f"the daily run of {before.astimezone():%m-%d %H:%M} has not published yet"
    return None


# --- the root ------------------------------------------------------------------------------------------------------

def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    os.replace(tmp, p)


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def sha(p: Path) -> str:
    with open(p, "rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def stamp(p: Path) -> list[int]:
    st = p.stat()
    return [st.st_size, st.st_mtime_ns]


class Root:
    """the driver's folder: its paths, its log, and its wait for the gap"""

    def __init__(self, path: Path):
        self.path = Path(path).resolve()
        self.cut = self.path / "cut"
        self.history = self.path / "trim" / "history.osh.pbf"
        self.progress = self.path / "progress.jsonl"
        self.bat = self.path / "engine" / "bin" / runmod.ENGINE_BAT.name
        self.stop = threading.Event()
        self._said: str | None = None
        self._lock = threading.Lock()

    @property
    def init(self) -> dict:
        p = self.path / "init.json"
        if not p.exists():
            raise SystemExit(f"{self.path} has no init.json: run `init` first")
        return read_json(p)

    @property
    def plan(self) -> dict:
        return read_json(self.path / "plan.json")

    @property
    def quests(self) -> Path:
        return self.path / "quests" / self.init["quests"]

    def work(self, month: str) -> Path:
        return self.path / "work" / month

    def month(self, month: str) -> Path:
        return self.path / "months" / month

    def rel(self, p: Path) -> str:
        return Path(p).resolve().relative_to(self.path).as_posix()

    def log(self, msg: str) -> None:
        line = f"[{now_iso()}] {msg}"
        print(line, flush=True)
        with open(self.path / "world-months.log", "a", encoding="utf-8", newline="\n") as fh:
            fh.write(line + "\n")

    def note(self, step: str, secs: float, **more) -> None:
        """a finished step with its seconds, kept for `status` and for the estimates"""
        with self._lock, open(self.progress, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps({"at": now_iso(), "step": step, "seconds": round(secs, 1), **more}) + "\n")

    def waits(self, ahead: timedelta = timedelta(0)) -> str | None:
        """why this driver does not start its next step now, or None"""
        if (self.path / "PAUSE").exists():
            return f"{self.path / 'PAUSE'}: {(self.path / 'PAUSE').read_text(encoding='utf-8').strip()}"
        if why := closed(datetime.now().astimezone(), Markers.of(Path(self.init["base"])), ahead=ahead):
            return why
        free = shutil.disk_usage(self.path).free / 2**30
        return f"{free:.0f} GiB free on the disk, under {MIN_FREE_GB}" if free < MIN_FREE_GB else None

    def gate(self, ahead: timedelta = timedelta(0)) -> None:
        """returns once the next step may start"""
        while True:
            if self.stop.is_set():
                raise Stopped
            why = self.waits(ahead)
            with self._lock:
                said, self._said = self._said, why
            if why != said:
                self.log(f"waiting: {why}" if why else "going on")
            if why is None:
                return
            self.stop.wait(60)

    def gate_for(self, src: Path) -> None:
        """before a pass over src: there must be time for the whole pass"""
        self.gate(timedelta(seconds=src.stat().st_size / CUT_BYTES_S))

    @contextlib.contextmanager
    def held(self):
        """one driver on a root at a time; a driver.pid left by one that is gone is taken over"""
        p = self.path / "driver.pid"
        self.path.mkdir(parents=True, exist_ok=True)
        for _ in range(2):
            try:
                with open(p, "x", encoding="utf-8") as fh:
                    fh.write(str(os.getpid()))
                break
            except FileExistsError:
                pid = p.read_text(encoding="utf-8").strip()
                if not pid.isdigit() or runmod.pid_alive(int(pid)):
                    raise SystemExit(f"another driver works here (pid {pid}, {p})")
                p.unlink(missing_ok=True)
        else:
            raise SystemExit(f"{p} could not be made")
        try:
            yield
        finally:
            p.unlink(missing_ok=True)


class Stopped(Exception):
    """the run is ending: its slicer stops waiting"""


def osmium(root: Root, args: list[str], step: str, log: Path, mounts: dict[Path, str] | None = None,
           stdin=None) -> subprocess.Popen:
    """osmium in docker, the root at /w, its lines into `log`. The container has a name of this root's own, so one
    left by a driver that died is ended first."""
    name = f"world-months-{hashlib.sha256(str(root.path).encode()).hexdigest()[:8]}-{step}"
    env = {**os.environ, "MSYS_NO_PATHCONV": "1"}
    subprocess.run(["docker", "rm", "-f", name], capture_output=True, env=env)
    cmd = ["docker", "run", "--rm", "--name", name, *(["-i"] if stdin else []), "-v", f"{root.path}:/w"]
    for p, at in (mounts or {}).items():
        cmd += ["-v", f"{Path(p).resolve()}:{at}:ro"]
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "w", encoding="utf-8") as fh:
        return subprocess.Popen([*cmd, "--entrypoint", "osmium", IMAGE, *args], env=env, stdin=stdin, stdout=fh,
                                stderr=subprocess.STDOUT)


def peak_mb(log: Path) -> int | None:
    """osmium -v's own peak memory"""
    m = re.findall(r"Peak memory used: (\d+) MBytes", log.read_text(encoding="utf-8", errors="replace"))
    return int(m[-1]) if m else None


# --- init ----------------------------------------------------------------------------------------------------------

def cache_index(cache: Path) -> dict[str, tuple[int, int, int, int]]:
    """parts.cache's index (PartsCache.kt): outline path -> source size, source time, offset, length"""
    with open(cache, "rb") as fh:
        magic, version, count, at = struct.unpack("<iiiq", fh.read(20))
        if magic != 0x4350514F or version != 1:
            raise SystemExit(f"{cache}: not a parts cache of version 1")
        fh.seek(at)
        b = fh.read()
    out, i = {}, 0
    for _ in range(count):
        n = int.from_bytes(b[i:i + 4], "little")
        path = b[i + 4:i + 4 + n].decode("utf-8")
        out[path] = struct.unpack_from("<qqqi", b, i + 4 + n)
        i += 4 + n + 28
    return out


def subset_cache(cache: Path, index: dict, wanted: set[str], out: Path) -> None:
    """a parts cache of these outlines only, their bytes as they are in `cache`"""
    rows, offset = [], 20
    with open(cache, "rb") as src, open(out, "wb") as dst:
        dst.write(b"\0" * 20)
        for path in sorted(wanted, key=lambda p: p.encode("utf-8")):     # the order the engine's search needs
            size, mtime, at, n = index[path]
            src.seek(at)
            dst.write(src.read(n))
            raw = path.encode("utf-8")
            rows.append(struct.pack("<i", len(raw)) + raw + struct.pack("<qqqi", size, mtime, offset, n))
            offset += n
        dst.write(b"".join(rows))
        dst.seek(0)
        dst.write(struct.pack("<iiiq", 0x4350514F, 1, len(rows), offset))


def plan_digest(root: Root) -> str:
    """one hash over the plan: plan.json, every file's cells, parts registries and cities.json, the check's cities"""
    h = hashlib.sha256()
    files = [root.path / "plan.json", *sorted((root.path / "files").glob("*/cities.json")),
             *sorted((root.path / "files").glob("*/cells/*.json")), *sorted((root.path / "files").glob("*/parts/*.json")),
             *sorted((root.path / "check").glob("*.json"))]
    for p in files:
        h.update(root.rel(p).encode() + b"\0" + sha(p).encode() + b"\0")
    return h.hexdigest()


def stamped(root: Root) -> dict[str, list[int]]:
    """the pinned files too large to hash at every start, by size and time"""
    return {root.rel(p): stamp(p) for p in (root.path / "parts.cache", root.path / "notes-cities.jsonl",
                                            *sorted((root.path / "files").glob("*/notes.jsonl")))}


def pin_of(hashes: dict) -> str:
    return hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()


def current_hashes(root: Root, quests: str) -> dict:
    return {"engine": {root.rel(p): sha(p) for p in sorted((root.path / "engine").rglob("*")) if p.is_file()},
            "quests": sha(root.path / "quests" / quests), "plan": plan_digest(root), "stamps": stamped(root)}


def verify(root: Root) -> str:
    """the pin, after every pinned file was found as `init` left it"""
    rec = root.init
    have = current_hashes(root, rec["quests"])
    for k, want in rec["hashes"].items():
        if have[k] != want:
            odd = sorted(x for x in set(want) | set(have[k]) if want.get(x) != have[k].get(x)) if isinstance(want, dict) else [k]
            raise SystemExit(f"{root.path}: the pinned {k} is not what init recorded ({', '.join(odd[:5])}): refused")
    return rec["pin"]


def copy_plan(root: Root, base: Path, world: Path, only: list[str] | None, cities: list[str]) -> None:
    """the world's plan files: the cells' boundaries copied and named relative to the root, the parts registries as
    they are. Their outlines' paths are the keys of parts.cache, so they stay as written and every outline must be
    in it; no GeoJSON is copied or opened. The whole plan's cache is hard-linked (5.8 GB, only ever replaced, never
    rewritten), a subset's is written small."""
    import placesets
    p = read_json(world / "plan.json")
    files = [f for f in p["files"] if not only or f["id"] in only]
    if only and len(files) != len(set(only)):
        raise SystemExit(f"--only: not in the plan: {sorted(set(only) - {f['id'] for f in files})}")
    ids = {f["id"] for f in files}
    outlines: set[str] = set()
    parts_seen: set[str] = set()
    for f in files:
        src, dst = world / "files" / f["id"], root.path / "files" / f["id"]
        (dst / "cells").mkdir(parents=True, exist_ok=True)
        (dst / "parts").mkdir(parents=True, exist_ok=True)
        conf = read_json(src / "cities.json")
        for c in conf["cities"]:
            cell = dst / "cells" / f"{c['id']}.json"
            shutil.copyfile(base / c["boundary"], cell)
            c["boundary"] = root.rel(cell)
            reg = src / "parts" / f"{c['id']}.json"
            shutil.copyfile(reg, dst / "parts" / reg.name)
            for e in read_json(reg)["parts"]:
                outlines.add(e["geometry"])
                parts_seen.add(e["id"])
        write_json(dst / "cities.json", conf)
    cache = placesets.parts_cache(world)
    if not cache:
        raise SystemExit(f"{world} has no current parts.cache (world_cells.py partcache --out {world})")
    index = cache_index(cache)
    if missing := outlines - index.keys():
        raise SystemExit(f"{len(missing)} outlines are not in {cache}, such as {sorted(missing)[0]}")
    own = root.path / "parts.cache"
    own.unlink(missing_ok=True)
    if only:
        subset_cache(cache, index, outlines, own)
    else:
        try:
            os.link(cache, own)
        except OSError:
            shutil.copyfile(cache, own)
    if lost := [c for c in cities if f"osm-{c}" not in parts_seen]:
        raise SystemExit(f"check cities the plan has no part for: {', '.join(lost)}")
    regions = [{**r, "files": [x for x in r["files"] if x in ids]} for r in p["regions"]]
    write_json(root.path / "plan.json", {**p, "files": files, "regions": [r for r in regions if r["files"]],
                                         "cityParts": [c for c in p["cityParts"] if c["city"] in cities]})


def copy_cities(root: Root, base: Path, cities: list[str]) -> None:
    """each check city as the daily city run counts it, its typed country codes and own zone: check/<city>.json"""
    conf = {c["id"]: c for c in read_json(base / "config" / "cities.json")["cities"]}
    for c in cities:
        b = root.path / "check" / "boundaries" / f"{c}.json"
        b.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(base / conf[c]["boundary"], b)
        write_json(root.path / "check" / f"{c}.json", {"cities": [{**conf[c], "boundary": root.rel(b), "region": "check"}]})


def init(root: Root, base: Path, world: Path | None, engine: Path | None, quests: Path | None, dump: Path | None,
         only: list[str] | None, cities: list[str]) -> None:
    if (root.path / "init.json").exists():
        raise SystemExit(f"{root.path} is made already ({root.init['made']}); a new engine or plan needs a new root")
    if not cities:
        raise SystemExit("no check cities: a month without a check is never published")
    base = base.resolve()
    world = (world or base / read_json(base / "data" / "world.json")["world"]).resolve()
    engine = engine or base / runmod.ENGINE_INSTALL.relative_to(ROOT)
    quests = quests or runmod.newest_quests_file(base / runmod.QUESTS_DIR.relative_to(ROOT))
    dump = dump or runmod.notes_dump()
    if dump is None or not dump.exists():
        raise SystemExit(f"no notes dump ({dump}): the note quest could not be counted")
    root.path.mkdir(parents=True, exist_ok=True)
    root.log(f"init from {base}: world {world.name}, engine {engine}, {quests.name}, {dump.name}")
    shutil.rmtree(root.path / "engine", ignore_errors=True)
    shutil.copytree(engine, root.path / "engine")
    (root.path / "quests").mkdir(exist_ok=True)
    shutil.copyfile(quests, root.path / "quests" / quests.name)
    t = time.time()
    copy_plan(root, base, world, only, cities)
    copy_cities(root, base, cities)
    root.note("init plan", time.time() - t)
    t = time.time()
    wc.notes(root.path, dump)
    for f in root.plan["files"]:     # clip_notes writes each clip's head first: an unreadable one is found here
        with open(root.path / "files" / f["id"] / "notes.jsonl", encoding="utf-8") as fh:
            if json.loads(fh.readline())["source"] != dump.name:
                raise SystemExit(f"{f['id']}: the notes clip is not of {dump.name}")
    root.note("init notes", time.time() - t)
    hashes = current_hashes(root, quests.name)
    write_json(root.path / "init.json", {
        "made": now_iso(), "base": str(base), "world": world.name, "quests": quests.name,
        "scVersion": read_json(quests)["scVersion"], "notes": dump.name, "checkCities": cities, "only": only,
        "hashes": hashes, "pin": pin_of(hashes)})
    root.log(f"init done: {len(root.plan['files'])} plan files, SC {root.init['scVersion']}, pin {root.init['pin'][:12]}")


# --- trim and cut --------------------------------------------------------------------------------------------------

def pump(src, dst, expect_bytes: int | None, expect_md5: str | None) -> tuple[int, str]:
    """src into dst, counted and hashed: (bytes, md5). A source that is not the whole file raises."""
    n, h = 0, hashlib.md5()
    while chunk := src.read(1 << 22):
        dst.write(chunk)
        h.update(chunk)
        n += len(chunk)
    if expect_bytes is not None and n != expect_bytes:
        raise SystemExit(f"stdin gave {n:,} bytes, not {expect_bytes:,}: not the whole file")
    if expect_md5 is not None and h.hexdigest() != expect_md5.lower():
        raise SystemExit(f"stdin's md5 is {h.hexdigest()}, not {expect_md5}: not the file meant")
    return n, h.hexdigest()


def trim(root: Root, history: str, expect_bytes: int | None = None, expect_md5: str | None = None,
         source=None) -> None:
    """trim/history.osh.pbf; `source`: the stream "-" reads (stdin)"""
    if root.history.exists():
        root.log(f"trim: done before, {root.history.stat().st_size:,} bytes")
        return
    piped = history == "-"
    if piped and expect_bytes is None and expect_md5 is None:
        raise SystemExit("--history - needs --expect-bytes or --expect-md5: a broken download must not pass for a whole one")
    src = None if piped else Path(history).resolve()
    if src and expect_bytes is not None and src.stat().st_size != expect_bytes:
        raise SystemExit(f"{src} holds {src.stat().st_size:,} bytes, not {expect_bytes:,}")
    size = src.stat().st_size if src else expect_bytes or 0
    root.history.parent.mkdir(parents=True, exist_ok=True)
    part = root.history.with_name(root.history.name + ".part")
    free = shutil.disk_usage(root.path).free
    if free < 0.8 * size + MIN_FREE_GB * 2**30:
        raise SystemExit(f"trim: {free / 2**30:.0f} GiB free, and {0.8 * size / 2**30 + MIN_FREE_GB:.0f} are needed")
    root.gate(timedelta(seconds=size / CUT_BYTES_S))
    log = root.history.with_name("trim.log")
    args = ["time-filter", "-v", "-F", "osh.pbf", "-" if piped else f"/in/{src.name}", TRIM_FROM, TRIM_TO,
            "-o", f"/w/{root.rel(part)}", "-f", wc.HISTORY_FORMAT, "--overwrite"]
    t = time.time()
    root.log(f"trim: {'stdin' if piped else src} from {TRIM_FROM} to {TRIM_TO}")
    proc = osmium(root, args, "trim", log, {} if piped else {src.parent: "/in"}, subprocess.PIPE if piped else None)
    md5 = None
    if piped:
        try:
            size, md5 = pump(source or sys.stdin.buffer, proc.stdin, expect_bytes, expect_md5)
        except OSError as e:       # osmium ended before its input did
            root.log(f"trim: the pipe broke ({e})")
            proc.kill()
        finally:
            with contextlib.suppress(OSError):
                proc.stdin.close()
            proc.wait()
    if proc.wait():
        raise SystemExit(f"trim failed ({proc.returncode}), see {log}")
    secs = time.time() - t
    os.replace(part, root.history)
    out = root.history.stat().st_size
    rec = {"input": "stdin" if piped else str(src), "inputBytes": size, "md5": md5, "from": TRIM_FROM, "to": TRIM_TO,
           "bytes": out, "seconds": round(secs, 1), "peakMB": peak_mb(log)}
    write_json(root.history.with_name("trim.json"), rec)
    root.note("trim", secs, inputBytes=size, bytes=out, peakMB=rec["peakMB"])
    root.log(f"trim: {size:,} bytes to {out:,} ({out / max(size, 1):.1%}) in {secs:.0f} s, peak {rec['peakMB']} MB")


def city_clip(city: str) -> str:
    return f"check-{city}.osh.pbf"


def padded(box: list[float]) -> list[float]:
    """a city's box with world_cells.PAD_M all round"""
    import math
    w, s, e, n = box
    dlat = wc.PAD_M / 111_320.0
    dlon = dlat / math.cos(math.radians(min(85.0, max(abs(s), abs(n)))))
    return [max(-180.0, w - dlon), max(-90.0, s - dlat), min(180.0, e + dlon), min(90.0, n + dlat)]


def cut(root: Root, drop_trim: bool = False) -> None:
    """the check cities' clips, then the plan's files, all out of the trimmed file"""
    p = root.plan
    want = [root.cut / f"{f['id']}.osh.pbf" for f in p["files"]] + [root.cut / city_clip(c["city"]) for c in p["cityParts"]]
    if not all(x.exists() for x in want):
        if not root.history.exists():
            raise SystemExit(f"no {root.history}: run `trim` first")
        need = 1.05 * root.history.stat().st_size - sum(x.stat().st_size for x in root.cut.rglob("*.osh.pbf"))
        free = shutil.disk_usage(root.path).free
        if free < need + MIN_FREE_GB * 2**30:
            raise SystemExit(f"cut: {free / 2**30:.0f} GiB free, and {need / 2**30 + MIN_FREE_GB:.0f} are needed")
        t = time.time()
        wc.extract(root.history, root.cut, [(city_clip(c["city"]), padded(c["bbox"])) for c in p["cityParts"]],
                   "check", history=True, gate=root.gate_for)
        wc.cut(root.history, root.path, history=True, gate=root.gate_for)
        size = {x.name: x.stat().st_size for x in want}
        peaks = {x.stem: peak_mb(x) for x in sorted([*root.cut.glob("*.log"), *(root.cut / "regions").glob("*.log")])}
        root.note("cut", time.time() - t, inputBytes=root.history.stat().st_size, bytes=sum(size.values()), peakMB=peaks)
        root.log(f"cut: {len(want)} files, {sum(size.values()):,} bytes in {time.time() - t:.0f} s, peak MB {peaks}")
    if not root.history.exists():
        return
    if drop_trim:
        root.history.unlink()
        root.log("cut: the trimmed file is deleted (--drop-trim)")
    else:
        root.log(f"cut: done; nothing reads {root.history} any more ({root.history.stat().st_size / 2**30:.0f} GiB): "
                 f"`cut --drop-trim` deletes it")


# --- a month -------------------------------------------------------------------------------------------------------

def all_months() -> list[str]:
    """2017-01-01 to 2026-10-01 in the order they are counted: the Januaries, the Julys, April and October, the rest"""
    ms = [(y, m) for y in range(FIRST[0], LAST[0] + 1) for m in range(1, 13) if FIRST <= (y, m) <= LAST]
    rank = {1: 0, 7: 1, 4: 2, 10: 2}
    return [f"{y}-{m:02}-01" for y, m in sorted(ms, key=lambda ym: (rank.get(ym[1], 3), ym))]


def clock(month: str) -> str:
    return f"{month}T00:00:00Z"


def slice_(root: Root, src: Path, month: str, dst: Path, step: str = "slice") -> float:
    """src as it was at the month's clock, written as .part and renamed. Docker fails now and then: three tries."""
    part = dst.with_name(dst.name + ".part")
    dst.parent.mkdir(parents=True, exist_ok=True)
    log = dst.with_suffix(".log")
    at = clock(month)
    for attempt in range(3):
        t = time.time()
        code = osmium(root, ["time-filter", "-F", "osh.pbf", f"/w/{root.rel(src)}", at, "-o", f"/w/{root.rel(part)}",
                             "-f", "pbf,add_metadata=version+timestamp",
                             f"--output-header=osmosis_replication_timestamp={at}", "--overwrite"], step, log).wait()
        if not code:
            os.replace(part, dst)
            log.unlink()
            return time.time() - t
        root.log(f"slice {src.name} at {at}: failed ({code}), try {attempt + 1} of 3: "
                 f"{log.read_text(encoding='utf-8', errors='replace').strip()[-300:]}")
        root.stop.wait(30)
    raise SystemExit(f"slice of {src.name} at {at} failed, see {log}")


def snapshot(out: Path) -> dict:
    return read_json(next(iter(sorted((out / "snapshots").glob("*.json")))))


def engine_run(root: Root, pbf: Path, cities: Path, notes: Path, out: Path, log: Path, tz: str, heap_gb: int,
               parts: Path | None, month: str) -> tuple[str | None, float]:
    """the pinned engine over one slice: (what went wrong or None, its seconds). The output is written beside `out`
    and renamed once it is there, at the month's clock and of the pinned quests"""
    tmp = out.with_name(f"{out.name}.part-{os.getpid()}")
    for old in out.parent.glob(f"{out.name}*"):
        shutil.rmtree(old)
    out.parent.mkdir(parents=True, exist_ok=True)
    args = ["count", "--pbf", root.rel(pbf), "--quests", root.rel(root.quests), "--cities", root.rel(cities),
            "--out", root.rel(tmp), "--notes", root.rel(notes)]
    if parts:
        args += ["--parts", root.rel(parts), "--parts-cache", "parts.cache"]
    code, secs = wc.engine(args, tz, heap_gb, log, commit_all=True, bat=root.bat, cwd=root.path)
    if bad := wc.failure(code, log):
        return bad, secs
    s = snapshot(tmp)
    if s["asOf"] != clock(month) or s["scVersion"] != root.init["scVersion"] or not s["notes"]:
        return f"FAILED: counted at {s['asOf']} with SC {s['scVersion']}, notes {s['notes']}", secs
    os.replace(tmp, out)
    return None, secs


def counted(root: Root, month: str, fid: str, pin: str) -> bool:
    """the file's marker for the month is there; one of another pin is refused"""
    m = root.work(month) / "files" / fid / "done.json"
    if not m.exists():
        return False
    if read_json(m)["pin"] != pin:
        raise SystemExit(f"{m}: counted with another engine, quests file or plan: refused (delete the month's work folder)")
    return True


class Slicer(threading.Thread):
    """the month's slices in the queue's order, at most AHEAD of them waiting for an engine"""

    def __init__(self, root: Root, month: str, fids: list[str]):
        super().__init__(daemon=True)
        self.root, self.month, self.fids = root, month, fids
        self.room = threading.Semaphore(AHEAD)
        self.done: dict[str, float] = {}
        self.error: BaseException | None = None

    def path(self, fid: str) -> Path:
        return self.root.work(self.month) / "slices" / f"{fid}.osm.pbf"

    def run(self) -> None:
        try:
            for fid in self.fids:
                while not self.room.acquire(timeout=1):
                    if self.root.stop.is_set():
                        return
                dst = self.path(fid)
                secs = 0.0
                if not dst.exists():       # one left by a run that stopped is whole: it was renamed
                    self.root.gate()
                    secs = slice_(self.root, self.root.cut / f"{fid}.osh.pbf", self.month, dst)
                self.done[fid] = secs
        except Stopped:
            pass
        except BaseException as e:  # noqa: BLE001  (handed to the run, which stops on it)
            self.error = e

    def ready(self, f: dict) -> bool:
        if self.error:
            raise SystemExit(f"the slicer stopped: {self.error}")
        return f["id"] in self.done


def count_month(root: Root, month: str, pin: str, engines: int, heap_gb: int) -> None:
    p = root.plan
    todo = [f for f in p["files"] if not counted(root, month, f["id"], pin)]
    root.log(f"{month}: {len(todo)} of {len(p['files'])} files to count")
    if not todo:
        return
    if lost := [f["id"] for f in todo if not (root.cut / f"{f['id']}.osh.pbf").exists()]:
        raise SystemExit(f"not cut: {', '.join(lost[:10])}: run `cut` first")
    t = time.time()
    slicer = Slicer(root, month, [f["id"] for f in todo])
    taken: set[str] = set()

    def one(f):
        fid = f["id"]
        d, pbf, src = root.work(month) / "files" / fid, slicer.path(fid), root.path / "files" / fid
        if fid not in taken:               # a file Windows refused memory comes here again, its slice still there
            taken.add(fid)
            slicer.room.release()
        d.mkdir(parents=True, exist_ok=True)
        bad, secs = engine_run(root, pbf, src / "cities.json", src / "notes.jsonl", d / "out", d / "log.txt",
                               p["timeZone"], heap_gb, src / "parts", month)
        if bad:
            return f, bad
        size = pbf.stat().st_size
        write_json(d / "done.json", {"pin": pin, "at": clock(month), "finished": now_iso(), "sliceBytes": size,
                                     "sliceSeconds": round(slicer.done[fid], 1), "engineSeconds": round(secs, 1)})
        root.note("file", secs, month=month, file=fid, sliceBytes=size, sliceSeconds=round(slicer.done[fid], 1))
        pbf.unlink()
        return f, f"{secs:.0f} s"

    root.stop.clear()
    slicer.start()
    try:
        failed = wc.schedule(collections.deque(todo), one, engines, heap_gb, give_up_s=float("inf"), gate=root.gate,
                             ready=slicer.ready)
    finally:
        root.stop.set()
        slicer.join()
        root.stop.clear()
    if failed:
        raise SystemExit(f"{month}: {len(failed)} file(s) failed: {', '.join(failed)}")
    root.note("count", time.time() - t, month=month, files=len(todo))


def plan_parts(root: Root) -> list[str]:
    """every part the plan counts, with or without anything open there: the places and cities, sorted, then each cell
    as `city:<cell>`, as a world day names them. The same list for every month: it is read off the plan alone"""
    places, cells = set(), []
    for f in root.plan["files"]:
        for c in f["cells"]:
            cells.append(f"city:{c['id']}")
            places |= {e["id"] for e in read_json(root.path / "files" / f["id"] / "parts" / f"{c['id']}.json")["parts"]}
    return sorted(places) + sorted(cells)


def sum_month(root: Root, month: str, pin: str) -> None:
    """months/<M>/counts.{json,npz}, the form of a world day's (tools/stream/place_counts.py): a row for each (part,
    quest) with something open; `parts` is the plan's whole list and `quests` every quest the engine counted, so a 0
    (listed, no row) is told from a part or quest not counted (not listed)"""
    import numpy as np
    import place_counts as pc
    files = root.plan["files"]
    if lost := [f["id"] for f in files if not counted(root, month, f["id"], pin)]:
        raise SystemExit(f"{month}: {len(lost)} of {len(files)} plan files are not counted ({', '.join(lost[:10])}): no sum")
    t = time.time()
    parts = plan_parts(root)
    pindex = {p: i for i, p in enumerate(parts)}
    quests: list[str] = []
    per = []
    for f in files:
        d = root.work(month) / "files" / f["id"] / "out"
        mine = [q["name"] for q in read_json(d / "quests.json")["quests"] if q["support"] == "supported"]
        quests = quests or mine
        if mine != quests or "OsmNoteQuestType" not in mine:
            raise SystemExit(f"{month} {f['id']}: its counted quests are not the other files' ones with the note quest")
        snap = snapshot(d)
        if snap["asOf"] != clock(month) or snap["scVersion"] != root.init["scVersion"]:
            raise SystemExit(f"{month} {f['id']}: counted at {snap['asOf']} with SC {snap['scVersion']}")
        qindex = {q: i for i, q in enumerate(quests)}
        if set(snap["cities"]) != {c["id"] for c in f["cells"]}:
            raise SystemExit(f"{month} {f['id']}: its cells are not the plan's")
        codes, opens, aged = [], [], []

        def add(part: str, quest: str, o: int, a: int) -> None:
            if o or a:
                codes.append(pindex[part] * len(quests) + qindex[quest])
                opens.append(o)
                aged.append(a)

        for cid, c in snap["cities"].items():
            reg = {e["id"] for e in read_json(root.path / "files" / f["id"] / "parts" / f"{cid}.json")["parts"]}
            if reg != set(c.get("parts", {})):
                raise SystemExit(f"{month} {cid}: the snapshot's parts are not its registry's")
            for q, v in c["quests"].items():
                add(f"city:{cid}", q, v["open"], v["agedOnly"])
            for pid, qs in c.get("parts", {}).items():
                old = c["partsAged"][pid]
                if not old.keys() <= qs.keys():
                    raise SystemExit(f"{month} {cid} {pid}: aged quests that are not open")
                for q, n in qs.items():
                    add(pid, q, n, old.get(q, 0))
        per.append((np.array(codes, np.int64), np.array([opens, aged], np.int64).T.reshape(-1, 2)))
    codes, sums = pc.add_up(per) if any(len(c) for c, _ in per) else (np.zeros(0, np.int64), np.zeros((0, 2), np.int64))
    out = root.month(month)
    new = out / "new"
    pc.write(new, codes, sums, len(quests), clock(month), quests, parts, MEASURES,
             {"scVersion": root.init["scVersion"], "pin": pin})
    (out / "check.json").unlink(missing_ok=True)      # a check is of the counts it was made with
    for n in ("counts.npz", "counts.json"):
        os.replace(new / n, out / n)
    new.rmdir()
    root.note("sum", time.time() - t, month=month, rows=len(codes), bytes=(out / "counts.npz").stat().st_size)
    root.log(f"{month}: summed, {len(codes):,} rows over {len(parts):,} parts and {len(quests)} quests in {time.time() - t:.0f} s")


# --- check ---------------------------------------------------------------------------------------------------------

def part_counts(month_dir: Path, wanted: set[str]) -> dict[str, dict[str, tuple[int, int]]]:
    """{part: {quest: (open, agedOnly)}} of the wanted parts of a month; a part it does not list is absent"""
    import numpy as np
    meta = read_json(month_dir / "counts.json")
    ids = {i: p for i, p in enumerate(meta["parts"]) if p in wanted}
    out: dict = {p: {} for p in ids.values()}
    with np.load(month_dir / "counts.npz") as z:
        part, quest, m = z["part"], z["quest"], z["m"]
    sel = np.isin(part, list(ids))
    o, a = meta["measures"].index("open"), meta["measures"].index("agedOnly")
    for p, q, row in zip(part[sel].tolist(), quest[sel].tolist(), m[sel].tolist()):
        out[ids[p]][meta["quests"][q]] = (row[o], row[a])
    return out


def judge(whole: dict[str, dict[str, tuple[int, int]]], cells: dict[str, dict[str, tuple[int, int]]]) -> dict:
    """each city counted whole against its part summed over the cells ({city: {quest: (open, agedOnly)}}): ok when the
    open quests are within BAR in every city and over all, as world_gate.compare. No city, or one counted as nothing,
    is not ok"""
    per, tot_w, tot_c, worst = {}, 0, 0, 0.0
    for city in sorted(whole):
        a, b = whole[city], cells.get(city)
        if b is None:
            per[city] = {"missing": True}
            continue
        diff = {q: [list(a.get(q, (0, 0))), list(b.get(q, (0, 0)))] for q in sorted(set(a) | set(b))
                if a.get(q, (0, 0)) != b.get(q, (0, 0))}
        oa, ob = sum(v[0] for v in a.values()), sum(v[0] for v in b.values())
        rel = abs(ob - oa) / oa if oa else 1.0
        per[city] = {"open whole": oa, "open cells": ob, "rel": rel, "quests differing": diff}
        worst, tot_w, tot_c = max(worst, rel), tot_w + oa, tot_c + ob
    rel = abs(tot_c - tot_w) / tot_w if tot_w else 1.0
    ok = bool(whole) and not any(c.get("missing") for c in per.values()) and rel <= BAR and worst <= BAR
    return {"ok": ok, "bar": BAR, "open whole": tot_w, "open cells": tot_c, "rel": rel, "worst city rel": worst,
            "cities": per}


def check_month(root: Root, month: str, pin: str, heap_gb: int) -> bool:
    """months/<M>/check.json"""
    t = time.time()
    cities = root.init["checkCities"]
    if read_json(root.month(month) / "counts.json")["pin"] != pin:
        raise SystemExit(f"{month}: its counts are of another pin: refused")
    work = root.work(month) / "check"
    for c in cities:
        dst = work / f"{c}.osm.pbf"
        if not dst.exists() and not (work / c / "out").exists():
            root.gate()
            slice_(root, root.cut / city_clip(c), month, dst, "check")

    def one(f):
        c = f["id"]
        conf = root.path / "check" / f"{c}.json"
        d = work / c
        d.mkdir(parents=True, exist_ok=True)
        bad, secs = engine_run(root, work / f"{c}.osm.pbf", conf, root.path / "notes-cities.jsonl", d / "out",
                               d / "log.txt", read_json(conf)["cities"][0]["timeZone"], heap_gb, None, month)
        if not bad:
            (work / f"{c}.osm.pbf").unlink()
        return f, bad or f"{secs:.0f} s"

    todo = collections.deque({"id": c} for c in cities if not (work / c / "out").exists())
    if todo and (failed := wc.schedule(todo, one, 1, heap_gb, give_up_s=float("inf"), gate=root.gate)):
        raise SystemExit(f"{month}: the check's count of {', '.join(failed)} failed")
    whole = {}
    for c in cities:
        qs = snapshot(work / c / "out")["cities"][c]["quests"]
        whole[c] = {q: (v["open"], v["agedOnly"]) for q, v in qs.items() if v["open"] or v["agedOnly"]}
    cells = {p.removeprefix("osm-"): v for p, v in part_counts(root.month(month), {f"osm-{c}" for c in cities}).items()}
    res = {"month": month, **judge(whole, cells), "pin": pin, "checked": now_iso()}
    write_json(root.month(month) / "check.json", res)
    root.note("check", time.time() - t, month=month)
    root.log(f"{month}: check {'PASS' if res['ok'] else 'FAIL'}: {len(cities)} cities whole {res['open whole']:,} open, "
             f"cells {res['open cells']:,}; worst city {res['worst city rel']:.4%}; {time.time() - t:.0f} s")
    return res["ok"]


def checked(root: Root, month: str, pin: str) -> bool:
    """the month is done: its check passed. One of another pin is refused"""
    p = root.month(month) / "check.json"
    if not p.exists():
        return False
    rec = read_json(p)
    if rec["pin"] != pin:
        raise SystemExit(f"{p}: of another engine, quests file or plan: refused")
    return rec["ok"]


def run_months(root: Root, months: list[str], engines: int, heap_gb: int, keep_work: bool) -> None:
    pin = root.init["pin"]
    for m in months:
        if checked(root, m, pin):
            if not keep_work:      # a stop between the check and the deletion below
                shutil.rmtree(root.work(m), ignore_errors=True)
            continue
        t = time.time()
        write_json(root.path / "state.json", {"month": m, "since": now_iso()})
        verify(root)
        if not (root.month(m) / "counts.json").exists():
            count_month(root, m, pin, engines, heap_gb)
            root.gate()
            sum_month(root, m, pin)
        if not check_month(root, m, pin, heap_gb):
            raise SystemExit(f"{m}: the check failed, see {root.month(m) / 'check.json'}; the run stops and the month's "
                             f"work stays. Counts to be made again: delete months/{m} and work/{m}")
        if not keep_work:
            shutil.rmtree(root.work(m))
        root.note("month", time.time() - t, month=m)
        root.log(f"{m}: done in {(time.time() - t) / 3600:.2f} h")
    root.log(f"run: {len(months)} month(s) done")


# --- status --------------------------------------------------------------------------------------------------------

def status(root: Root, now: datetime | None = None) -> str:
    now = now or datetime.now().astimezone()
    rec, months = root.init, all_months()
    files = len(root.plan["files"])
    done = [m for m in months if checked(root, m, rec["pin"])]
    lines = [f"world months: {len(done)} of {len(months)} done; SC {rec['scVersion']}, world {rec['world']}, "
             f"{files} plan files, pin {rec['pin'][:12]}"]
    cut_ = sum((root.cut / f"{f['id']}.osh.pbf").exists() for f in root.plan["files"])
    lines.append(f"history: trimmed file {'there' if root.history.exists() else 'not there'}, {cut_} of {files} files cut")
    if bad := [m for m in months if (p := root.month(m) / "check.json").exists() and not read_json(p)["ok"]]:
        lines.append(f"CHECK FAILED: {', '.join(bad)}")
    state = root.path / "state.json"
    m = read_json(state)["month"] if state.exists() else None
    if m and m not in done:
        n = len(list((root.work(m) / "files").glob("*/done.json")))
        step = "to check" if (root.month(m) / "counts.json").exists() else f"{n} of {files} files counted"
        lines.append(f"in work: {m}, {step}")
    steps = [json.loads(x) for x in root.progress.read_text(encoding="utf-8").splitlines()] if root.progress.exists() else []
    day = [s for s in steps if s["step"] == "file" and now - datetime.fromisoformat(s["at"]) < timedelta(days=1)]
    if day:
        left = (len(months) - len(done)) * files - (len(list((root.work(m) / "files").glob("*/done.json"))) if m and m not in done else 0)
        lines.append(f"rate: {len(day)} files in the last 24 h, {sum(s['seconds'] for s in day) / len(day):.0f} s of engine "
                     f"each; at that rate {left / len(day):.1f} days left")
    pid = root.path / "driver.pid"
    alive = pid.exists() and (t := pid.read_text().strip()).isdigit() and runmod.pid_alive(int(t))
    lines.append(f"driver: {'working, pid ' + pid.read_text().strip() if alive else 'not running'}")
    why = root.waits()
    lines.append(f"waiting for: {why}" if why else "waiting for: nothing, the gap is open")
    lines.append(f"disk: {shutil.disk_usage(root.path).free / 2**30:.0f} GiB free")
    return "\n".join(lines)


def month_list(arg: str | None) -> list[str]:
    """--months as the driver names them, in its own order; every month without it"""
    if not arg:
        return all_months()
    want = {x if len(x) == 10 else f"{x}-01" for x in arg.split(",")}
    if odd := want - set(all_months()):
        raise SystemExit(f"--months: not among the {len(all_months())}: {', '.join(sorted(odd))}")
    return [m for m in all_months() if m in want]


def main(argv=None) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    cmds = {c: sub.add_parser(c) for c in ("init", "trim", "cut", "run", "sum", "check", "status")}
    for c in cmds.values():
        c.add_argument("--root", type=Path, default=ROOT / ".scratch" / "world-months")
    a = cmds["init"]
    a.add_argument("--base", type=Path, default=ROOT, help="the checkout with the live world and the daily loop")
    a.add_argument("--world", type=Path, help="default: the base's data/world.json")
    a.add_argument("--engine", type=Path, help="default: the base's installed engine")
    a.add_argument("--quests", type=Path, help="default: the base's newest")
    a.add_argument("--notes-dump", type=Path, help="default: the store's newest")
    a.add_argument("--only", help="comma-separated plan files: a canary or a proof")
    a.add_argument("--check-cities", default=",".join(CHECK_CITIES))
    a = cmds["trim"]
    a.add_argument("--history", required=True, help="the planet history file, or - for stdin")
    a.add_argument("--expect-bytes", type=int)
    a.add_argument("--expect-md5")
    cmds["cut"].add_argument("--drop-trim", action="store_true", help="delete the trimmed file once all is cut")
    for c in ("run", "sum", "check"):
        cmds[c].add_argument("--months", required=c != "run", help="such as 2017-01,2020-01; run without it: all")
    cmds["run"].add_argument("--engines", type=int, default=2)
    cmds["run"].add_argument("--keep-work", action="store_true", help="keep a done month's snapshots (a proof)")
    for c in ("run", "check"):
        cmds[c].add_argument("--heap-gb", type=int, default=30)
    o = ap.parse_args(argv)
    root = Root(o.root)
    if o.cmd == "status":
        print(status(root))
        return
    with root.held():
        if o.cmd == "init":
            init(root, o.base, o.world, o.engine, o.quests, o.notes_dump, o.only.split(",") if o.only else None,
                 [c for c in o.check_cities.split(",") if c])
        elif o.cmd == "trim":
            trim(root, o.history, o.expect_bytes, o.expect_md5)
        elif o.cmd == "cut":
            cut(root, o.drop_trim)
        elif o.cmd == "run":
            run_months(root, month_list(o.months), o.engines, o.heap_gb, o.keep_work)
        else:
            pin = verify(root)
            for m in month_list(o.months):
                if o.cmd == "sum":
                    sum_month(root, m, pin)
                elif not check_month(root, m, pin, o.heap_gb):
                    raise SystemExit(f"{m}: the check failed")


if __name__ == "__main__":
    main()
