"""One planet day by main's own steps on a hard-linked copy, with the engines on Java 25, before the live loop takes
the same diff on Java 21; then the live day watched from outside and the two compared: seconds by step, memory, CPU,
disk, and the results. The owner's test before the v65.1 engine (osmfeatures 9.0.0 and osm-opening-hours 0.5.0, both
compiled for Java 25) goes in at the 01-01 switch (2026-12-29: "A, after a shadow day first").

  python tools/stream/tilecheck/jdkshadow.py all [--deadline 14:15] [--until 12:45]   the shadow, then the live day
  python tools/stream/tilecheck/jdkshadow.py dry DIFF [--deadline HH:MM]    the shadow alone on a diff already applied
  python tools/stream/tilecheck/jdkshadow.py compare DAY                    compare again after both ran

The engine is main's installed one (v64.1, the live world's quests): what is tested is the runtime, its time and its
memory on a whole day. Every engine launch of the day takes JAVA_HOME from the environment (stream.engine_env,
notes_day, t2paired_engine), so the shadow's process sets it and nothing else changes; the java.exe that run under the
shadow are listed by path as they run, to show it.

Made from the shadow of branch rust-world-day (tools/stream/tilecheck/shadowday.py), its switches taken out.
The copy (main's .scratch/jdk-shadow, deleted at the end, also after a failure or the deadline):
- the store: every file hard-linked. `tilestore update` makes new files (pack, rel, idx, pairs, store.json by a rename)
  and removes the shadow's names of the old pairs; nothing is compacted or punched, and planet.loc is read only.
- the world: world.bin hard-linked (the day replaces it, and copies a linked one before it sets flags), as are the big
  files the day only reads or replaces whole; everything written in place (world-keys.npy, touched.npy, rects.npy) and
  everything small is copied.
The live files' sizes and times are taken before and after. If one moved, HOLD is written, so that the live loop takes
no day on it before a person has looked.

Tier 2's dumps go as soon as they are rows (about 18 GiB less at the low); tier 2 runs paired or in two phases as main's
loop does (SCOQ_T2_PAIRED's default, asked of world_day at the start). It does what planet_store_day.one_day does between
its snapshot and its gate: the notes refresh when the live day would make one, prepare, day.pkl saved and read back, the
update, finish. No gate, no store checks, no compaction. Logs and results: main's .scratch/jdk-shadow-out/<day>/.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MAIN = Path(r"C:\Users\kk\Code\sc-open-quests")
ROOT = MAIN
JAVA25 = Path(r"C:\Users\kk\.jdks\temurin-25.0.5.1")   # Temurin 25.0.5.1+2, the one the 01-01 switch would install
CUT = MAIN / ".scratch" / "planet-cut"
STORE = CUT / "store"
LOC = MAIN / ".scratch" / "planet-day" / "planet.loc"
WORLD = MAIN / json.loads((MAIN / "data" / "world.json").read_text(encoding="utf-8"))["world"]
DIFFS = MAIN.parent / ".osm-data" / "planet" / "diffs"
LIVE_LOG = MAIN / "logs" / "planet-store.log"
ENGINE = MAIN / "engine" / "build" / "install" / "sc-open-quests-engine" / "bin" / "sc-open-quests-engine.bat"
EXE = MAIN / "tilestore" / "target" / "release" / "tilestore.exe"   # the live loop's own
SHADOW = MAIN / ".scratch" / "jdk-shadow"
OUT = MAIN / ".scratch" / "jdk-shadow-out"
START_GIB, FLOOR_GIB = 165, 48   # free disk to start at all, and under which the shadow is ended
LINK = {"world.bin", "parts.cache", "places.json", "notes-all.jsonl", "notes-cities.jsonl", "nodegrid.json"}
log_file = None


def log(msg):
    line = f"[{dt.datetime.now().isoformat(timespec='seconds')}] {msg}"
    print(line, flush=True)
    if log_file is not None:
        with open(log_file, "a", encoding="utf-8", newline="\n") as f:
            f.write(line + "\n")


def free_gib() -> float:
    return shutil.disk_usage(MAIN).free / (1 << 30)


def clock() -> str:
    return json.loads((WORLD / "world.json").read_text(encoding="utf-8"))["clock"]


def fingerprint() -> dict:
    """size and time of every live file a shadow's hard link or a wrong path could reach"""
    got = {}
    for base in (STORE, WORLD):
        for p in base.rglob("*"):
            if p.is_file():
                s = p.stat()
                got[str(p)] = (s.st_size, s.st_mtime_ns)
    for p in (LOC, Path(str(LOC) + ".state")):
        s = p.stat()
        got[str(p)] = (s.st_size, s.st_mtime_ns)
    return got


def put(src: Path, dst: Path, link: bool):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if link:
        os.link(src, dst)
    else:
        shutil.copy2(src, dst)


PIDF = MAIN / ".scratch" / "jdk-shadow.pid"   # the run that owns the copy


def pid_alive(pid: int) -> bool:
    import ctypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = ctypes.c_ulong()
    try:
        return bool(k.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
    finally:
        k.CloseHandle(h)


def make():
    """the hard-linked copy; one left by a run that is gone (the PC stopped, 12-16) is deleted first"""
    if SHADOW.exists():
        try:
            owner = int(PIDF.read_text(encoding="utf-8").split()[0])
        except (OSError, ValueError, IndexError):
            owner = None
        if owner is not None and owner != os.getpid() and pid_alive(owner):
            raise SystemExit(f"{SHADOW} exists and its run ({owner}) is alive")
        log(f"{SHADOW} left by a run that is gone ({owner}): deleted first")
        unmake()
        if SHADOW.exists():
            raise SystemExit(f"{SHADOW} could not be deleted")
    PIDF.write_text(f"{os.getpid()}\n", encoding="utf-8", newline="\n")
    t = time.time()
    for p in STORE.iterdir():
        if p.is_file():
            put(p, SHADOW / "store" / p.name, p.suffix in (".bin", ".npy"))
    w = SHADOW / "world"
    for p in WORLD.iterdir():
        if p.is_file() and not p.name.endswith((".writing", ".new")):
            put(p, w / p.name, p.name in LINK)
    for p in (WORLD / "days").rglob("engines.json"):   # the heap rule reads the last days' peaks
        put(p, w / p.relative_to(WORLD), False)
    for d in (WORLD / "files").iterdir():
        for n in ("world.bin", "world-keys.npy", "cities.json", "notes.jsonl", "bbox.poly"):
            if (d / n).exists():
                put(d / n, w / "files" / d.name / n, n in LINK)
        for p in (d / "parts").iterdir():
            put(p, w / "files" / d.name / "parts" / p.name, False)
    log(f"shadow made in {time.time() - t:.0f} s; {free_gib():.0f} GiB free")


def unmake():
    """the shadow's names go; a hard link's bytes stay with the live name"""
    assert SHADOW == MAIN / ".scratch" / "jdk-shadow"
    for _ in range(5):
        if not SHADOW.exists():
            break
        shutil.rmtree(SHADOW, ignore_errors=True)
        time.sleep(2)
    log(f"shadow deleted: {not SHADOW.exists()}; {free_gib():.0f} GiB free")


def main_paired() -> bool:
    """whether main's loop runs tier 2 paired: its world_day.T2_PAIRED, imported there with this variable unset, as the
    scheduled task has it"""
    env = {k: v for k, v in os.environ.items() if k != "SCOQ_T2_PAIRED"}
    code = f"import sys; sys.path.insert(0, r'{MAIN / 'tools' / 'stream'}'); import world_day; print(world_day.T2_PAIRED)"
    r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, env=env, cwd=MAIN)
    said = r.stdout.split()[-1:] or [""]
    if r.returncode or said[0] not in ("True", "False"):
        raise SystemExit(f"main's T2_PAIRED could not be read: {r.stderr[-500:]}")
    return said[0] == "True"


def engine_ok() -> bool:
    """the live loop's engine guard, asked of the engine both sides run: when it refuses, the live loop takes no day"""
    sys.path.insert(0, str(ROOT / "tools" / "stream"))
    import engine_guard as EG
    v = EG.verdict(WORLD, install=ENGINE.parents[1], neutral=MAIN / "data" / "engine-neutral.json",
                   off=CUT / "ENGINE-GUARD-OFF")
    log(v["line"])
    return v["state"] not in ("changed", "unreadable")


def setup():
    """main's world_day as the loop runs it, with the engines' JAVA_HOME on Java 25"""
    if not (JAVA25 / "bin" / "java.exe").exists():
        raise SystemExit(f"no Java 25 at {JAVA25}")
    os.environ["JAVA_HOME"] = str(JAVA25)
    os.environ.setdefault("WORLD_T2_WORKERS", "4")   # planet_store_day's
    os.environ["SCOQ_T2_PAIRED"] = "1" if main_paired() else "0"   # read when world_day is imported
    sys.path.insert(0, str(ROOT / "tools" / "stream"))
    import world_day as WD
    sys.path.insert(0, str(MAIN))
    import run as runmod
    WD.EXE = WD.S.TILESTORE = WD.N.EXE = EXE
    v = subprocess.run([str(JAVA25 / "bin" / "java.exe"), "-version"], capture_output=True, text=True).stderr.splitlines()
    log(f"tier 2 {'paired' if WD.T2_PAIRED else 'in two phases'}, as main's loop runs it; JAVA_HOME {JAVA25} ({v[0] if v else '?'})")
    rect_rows, rect_rows_paired = WD.rect_rows, WD.rect_rows_paired

    def rows_then_drop(day, cities, parts, gen, clock, stamp, which, out, *a, **k):
        got = rect_rows(day, cities, parts, gen, clock, stamp, which, out, *a, **k)
        drop_dumps(Path(out), which)
        return got

    def paired_then_drop(day, cities, parts, old, new, out, *a, **k):
        got = rect_rows_paired(day, cities, parts, old, new, out, *a, **k)
        for which in WD.T2_SIDES:
            drop_dumps(Path(out), which)
        return got

    WD.rect_rows, WD.rect_rows_paired = rows_then_drop, paired_then_drop
    return WD, runmod


def drop_dumps(out: Path, which: str) -> float:
    """tier 2's dumps of one side, kept by the day only for a resume the shadow never makes; logs stay. GiB deleted"""
    n = 0
    for p in out.glob(f"*/{which}/**/*"):
        if p.is_file() and p.suffix != ".log" and p.stat().st_size > 1 << 20:
            n += p.stat().st_size
            p.unlink()
    log(f"tier 2 {which}: {n / (1 << 30):.1f} GiB of engine dumps deleted, they are rows now; {free_gib():.0f} GiB free")
    return n / (1 << 30)


def one(diff: Path, today: str):
    """the day itself, in a process of its own (as the loop is)"""
    import gc
    WD, runmod = setup()
    w, store, dd = SHADOW / "world", SHADOW / "store", SHADOW / "dd"
    dd.mkdir(parents=True, exist_ok=True)
    if today > WD.notes_until(w):
        dump = runmod.notes_dump()
        with open(w / "files" / WD.files_of(w)[0]["id"] / "notes.jsonl", encoding="utf-8") as fh:
            same = json.loads(fh.readline())["source"] == dump.name
        if same:
            log(f"notes end at {WD.notes_until(w)} and {dump.name} is the newest dump: not refreshed")
        else:
            WD.refresh_notes(w, dump, log, None)
    log(f"== shadow day {today[:10]}: {diff.name}")
    t = time.time()
    d_ = WD.prepare(w, store, diff, today, LOC, dd / "work", 8, ENGINE, log)
    ts = time.time()
    WD.save_day(d_, dd / "day.pkl")
    t_save, ts = time.time() - ts, time.time()
    back = WD.load_day(dd / "day.pkl", log)
    log(f"timer: day.pkl save {t_save:.1f} s, read back {time.time() - ts:.1f} s")
    del back
    prep = time.time() - t
    log(f"world prepare: {prep:.0f} s; {json.dumps({k: round(v) for k, v in d_.T.items()})}")
    del d_
    gc.collect()
    t = time.time()
    r = subprocess.run([str(EXE), "update", "--store", str(store), "--diff", str(diff), "--before-loc", str(LOC), "--day",
                        today[:10], "--world", "--group-mib", "512", "--prune-pairs"], capture_output=True, text=True)
    upd = time.time() - t
    log(f"update: exit {r.returncode} in {upd:.0f} s")
    if r.returncode:
        raise SystemExit(r.stderr[-2000:])
    t = time.time()
    day = WD.load_day(dd / "day.pkl", log=log)
    log(f"timer: day.pkl load {time.time() - t:.1f} s")
    t = time.time()
    rec = WD.finish(day)
    fin = time.time() - t
    log(f"world finish: {fin:.0f} s; {json.dumps(rec['seconds'])}")
    (SHADOW / "shadow.json").write_text(json.dumps({"prepare": prep, "update": upd, "finish": fin, "rec": rec}, indent=1),
                                        encoding="utf-8", newline="\n")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 24):
            h.update(b)
    return h.hexdigest()


def results(w: Path, day: str) -> dict:
    """a hash per result of the day; the counts by their arrays (a zip keeps times), the record without seconds"""
    import numpy as np
    paths = [p for d in sorted((w / "files").iterdir()) for p in (d / "world.bin", d / "world-keys.npy")]
    paths += [w / n for n in ("place-sets.json", "touched.npy", "rects.npy")] + [w / "counts" / day / "counts.json"]
    with ThreadPoolExecutor(6) as ex:
        got = dict(zip((p.relative_to(w).as_posix() for p in paths), ex.map(sha, paths)))
    z = np.load(w / "counts" / day / "counts.npz")
    for k in sorted(z.files):
        got[f"counts.npz/{k}"] = hashlib.sha256(z[k].tobytes()).hexdigest()
    rec = next(r for r in json.loads((w / "world.json").read_text(encoding="utf-8"))["days"] if r["today"][:10] == day)
    for k, v in rec.items():
        if k not in ("seconds", "kept"):
            if isinstance(v, dict):
                v = {a: b for a, b in v.items() if a != "seconds"}
            got[f"record/{k}"] = json.dumps(v)
    got.update(by_place(w, day))
    return got


def mix(x):
    """a 64-bit mix of each number (splitmix64's last steps), wrapping"""
    import numpy as np
    x = np.asarray(x, np.uint64).copy()
    x ^= x >> np.uint64(30)
    x *= np.uint64(0xBF58476D1CE4E5B9)
    x ^= x >> np.uint64(27)
    x *= np.uint64(0x94D049BB133111EB)
    x ^= x >> np.uint64(31)
    return x


def by_place(w: Path, day: str) -> dict:
    """the results that name places by the world's numbers, without the numbers: an engine lists its place sets as its
    threads meet them, so two right runs number a day's new sets (and parts) differently, and the rows' bytes, their
    order among equals and place-sets.json with them. Here a part is its id, a set the parts in it, and a file the sum of
    its rows' mixes: the same for the same rows in any order, repeated rows counted."""
    import numpy as np
    sys.path.insert(0, str(ROOT / "tools" / "stream"))
    import placesets as P
    G = np.uint64(0x9E3779B97F4A7C15)
    d = json.loads((w / "place-sets.json").read_text(encoding="utf-8"))
    part = np.array([int.from_bytes(hashlib.blake2b(p.encode(), digest_size=8).digest(), "little") for p in d["parts"]], np.uint64)
    n = np.array([len(s) for s in d["sets"]], np.int64)
    flat = np.fromiter((i for s in d["sets"] for i in s), np.int64, int(n.sum()))
    ends = np.concatenate([[0], np.cumsum(n)])
    run = np.concatenate([np.zeros(1, np.uint64), np.cumsum(mix(part[flat] + G), dtype=np.uint64)])
    sets = mix(run[ends[1:]] - run[ends[:-1]] + n.astype(np.uint64) * G)
    got = {"by place/parts": [len(part), int(np.sum(mix(part), dtype=np.uint64))],
           "by place/sets": [len(sets), int(np.sum(mix(sets), dtype=np.uint64))]}
    names = [f for f in P.WREC.names if f != "place"]
    salt = np.arange(1, len(names) + 1, dtype=np.uint64) * G   # wraps as an array, without a warning

    def file(p):
        """the file's sum, and to tell where two files part: each field's values alone (place as its set), and the
        rows' sums by quest"""
        rows, total = np.memmap(p, P.WREC, mode="r"), np.uint64(0)
        fields = {f: np.uint64(0) for f in ["place"] + names}
        quests = {"n": np.zeros(1 << 16, np.int64), "sum": np.zeros(1 << 16, np.uint64)}
        for i in range(0, len(rows), 4 << 20):
            r = np.array(rows[i:i + (4 << 20)])
            h = sets[r["place"]]
            fields["place"] = np.sum(mix(h), dtype=np.uint64, initial=fields["place"])
            for k, f in enumerate(names):
                v = r[f].astype(np.int64).astype(np.uint64)
                fields[f] = np.sum(mix(v + salt[k]), dtype=np.uint64, initial=fields[f])
                h = mix(h * G + v)
            total = np.sum(h, dtype=np.uint64, initial=total)
            q = r["quest"].astype(np.int64)
            np.add.at(quests["n"], q, 1)
            np.add.at(quests["sum"], q, h)
        used = np.flatnonzero(quests["n"])
        return ([len(rows), int(total)], {f: int(v) for f, v in fields.items()},
                {int(q): [int(quests["n"][q]), int(quests["sum"][q])] for q in used})

    files = [p / "world.bin" for p in sorted((w / "files").iterdir())]
    with ThreadPoolExecutor(6) as ex:
        for p, (v, fields, quests) in zip(files, ex.map(file, files)):
            name = p.relative_to(w).as_posix()
            got[f"by place/{name}"] = v
            got[f"by field/{name}"] = fields
            got[f"by quest/{name}"] = quests
    z = np.load(w / "counts" / day / "counts.npz")
    ids = json.loads((w / "counts" / day / "counts.json").read_text(encoding="utf-8"))
    cp = np.array([int.from_bytes(hashlib.blake2b(p.encode(), digest_size=8).digest(), "little") for p in ids["parts"]], np.uint64)
    qs = np.array([int.from_bytes(hashlib.blake2b(q.encode(), digest_size=8).digest(), "little") for q in ids["quests"]], np.uint64)
    h, m = mix(cp[z["part"]] * G + qs[z["quest"]]), z["m"]
    for j in range(m.shape[1]):
        h = mix(h * G + m[:, j].astype(np.uint64))
    got["by place/counts"] = [len(h), int(np.sum(h, dtype=np.uint64))]
    got["by place/counts' totals"] = m.sum(axis=0).tolist()
    return got


def kill_tree(pid: int):
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    # what outlived its launcher: only processes whose command line names the shadow folder, so never the loop's
    subprocess.run(["pwsh", "-NoProfile", "-Command",
                    "Get-CimInstance Win32_Process -Filter \"name='java.exe' or name='tilestore.exe'\" | "
                    "Where-Object { $_.CommandLine -match 'jdk-shadow' } | "
                    "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -Confirm:$false }"], capture_output=True)


def javas() -> set:
    """the executables of the java.exe now running whose command line names the shadow folder"""
    r = subprocess.run(["pwsh", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process -Filter \"name='java.exe'\" | "
                        "Where-Object { $_.CommandLine -match 'jdk-shadow' } | ForEach-Object { $_.ExecutablePath }"],
                       capture_output=True, text=True)
    return {x.strip() for x in r.stdout.splitlines() if x.strip()}


def deadline_at(hhmm: str, now: dt.datetime, over_midnight: bool) -> dt.datetime:
    """today's HH:MM; a dry run's is the next one, as it may cross midnight"""
    t = dt.datetime.combine(now.date(), dt.time.fromisoformat(hhmm))
    return t + dt.timedelta(days=1) if over_midnight and t <= now else t


def shadow(diff: Path, today: str, deadline: dt.datetime, out: Path) -> bool:
    import memwatch as M
    if free_gib() < START_GIB:
        log(f"{free_gib():.0f} GiB free, under {START_GIB}: no shadow")
        return False
    if not engine_ok():
        log("the live loop will take no day on this engine: no shadow")
        return False
    free0 = free_gib()
    before, low, ok = fingerprint(), [free0], False
    try:
        make()
        p = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "one", str(diff), today, "--log", str(log_file)],
                             cwd=MAIN, stdout=open(out / "shadow.out", "w", encoding="utf-8"), stderr=subprocess.STDOUT)
        why, seen, last = [], set(), [0.0]

        def alive():
            low[0] = min(low[0], free_gib())
            if time.time() - last[0] > 30:
                last[0] = time.time()
                new = javas() - seen
                if new:
                    seen.update(new)
                    log(f"java under the shadow: {sorted(new)}")
            if dt.datetime.now() >= deadline:
                why.append(f"the deadline {deadline:%H:%M}")
            elif low[0] < FLOOR_GIB:
                why.append(f"{low[0]:.0f} GiB free, under {FLOOR_GIB}")
            elif (CUT / "RUNNING").exists():
                why.append("the live loop started")
            return not why and p.poll() is None

        M.watch(p.pid, out / "shadow-mem.json", alive=alive)
        if why:
            log(f"shadow ended early: {why[0]}")
            kill_tree(p.pid)
        rc = p.wait(60)
        log(f"shadow process: exit {rc}; the disk's low {low[0]:.0f} GiB free")
        if rc and not why:   # the copy goes: keep what a failed engine said
            tail = (out / "shadow.out").read_text(encoding="utf-8", errors="replace")[-3000:]
            log("its last words:" + chr(10) + tail[-800:])
            for n, f in enumerate(re.findall("see (.+engine[.]log)", tail)):
                if Path(f).exists():
                    shutil.copy2(f, out / f"failed-engine-{n}.log")
        if rc == 0 and not why:
            s = json.loads((SHADOW / "shadow.json").read_text(encoding="utf-8"))
            s["disk"] = {"free before GiB": round(free0, 1), "low GiB": round(low[0], 1)}
            s["javas"] = sorted(seen)
            if not seen or any(not x.lower().startswith(str(JAVA25).lower()) for x in seen):
                log(f"NOT ONLY JAVA 25 under the shadow: {sorted(seen)}")
            (out / "shadow.json").write_text(json.dumps(s, indent=1), encoding="utf-8", newline="\n")
            t = time.time()
            (out / "shadow-results.json").write_text(json.dumps(results(SHADOW / "world", today[:10]), indent=1),
                                                     encoding="utf-8", newline="\n")
            log(f"shadow results hashed in {time.time() - t:.0f} s")
            ok = True
    except BaseException:
        log("the shadow failed:\n" + traceback.format_exc())
    finally:
        unmake()
        after = fingerprint()
        moved = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
        if moved:
            log(f"LIVE FILES CHANGED under the shadow: {moved[:20]}")
            if not (CUT / "RUNNING").exists() and not (CUT / "HOLD").exists():
                (CUT / "HOLD").write_text(f"{dt.datetime.now().isoformat(timespec='seconds')} shadowday.py: live files changed "
                                          f"while the Java 25 shadow ran, see {log_file}\n", encoding="utf-8")
        else:
            log(f"the live store and world are as they were ({len(before):,} files)")
    return ok


def next_diff(today: str) -> Path | None:
    for st in sorted(DIFFS.glob("*.state.txt")):
        m = re.search(r"timestamp=(\S+)", st.read_text())
        osc = st.with_name(st.name.replace(".state.txt", ".osc.gz"))
        if m and m.group(1).replace("\\", "") == today and osc.exists():
            return osc
    return None


def inputs_going() -> bool:
    sys.path.insert(0, str(MAIN))
    import run as runmod
    try:
        return runmod.pid_alive(int(runmod.INPUTS_LOCK.read_text(encoding="utf-8").strip()))
    except (OSError, ValueError):
        return False


def compare(out: Path, day: str):
    a = json.loads((out / "shadow-results.json").read_text(encoding="utf-8"))
    b = json.loads(json.dumps(results(WORLD, day)))   # as the shadow's side was read back: the quests' keys as text
    (out / "live-results.json").write_text(json.dumps(b, indent=1), encoding="utf-8", newline="\n")
    differ = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k) and not k.startswith(("by field/", "by quest/")))
    s = json.loads((out / "shadow.json").read_text(encoding="utf-8"))
    live = json.loads((WORLD / "days" / day / "steps.json").read_text(encoding="utf-8"))
    same = lambda *ks: all(k in a and a.get(k) == b.get(k) for k in ks)   # noqa: E731

    def numbered(k):
        """a result that differs only in how the places are numbered: its view without the numbers is equal"""
        if k.startswith("files/") and k.endswith("/world.bin"):
            return same(f"by place/{k}")
        if k == "place-sets.json":
            return same("by place/parts", "by place/sets")
        if k.startswith(("counts/", "counts.npz/")):
            return same("by place/counts", "by place/counts' totals")
        return False

    where = {}   # each file whose rows differ: the fields whose values differ, and the quests (index: rows, shadow-live)
    for k in differ:
        if k.startswith("by place/files/"):
            name = k[len("by place/"):]
            fa, fb = a.get(f"by field/{name}", {}), b.get(f"by field/{name}", {})
            qa, qb = a.get(f"by quest/{name}", {}), b.get(f"by quest/{name}", {})
            where[name] = {"rows shadow, live": [a[k][0], b[k][0]],
                           "fields": sorted(f for f in fa.keys() | fb.keys() if fa.get(f) != fb.get(f)),
                           "quests": {q: [qa.get(q, [0])[0], qb.get(q, [0])[0]] for q in sorted(qa.keys() | qb.keys(), key=int)
                                      if qa.get(q) != qb.get(q)}}
    rep = {"day": day, "results": len(a), "differ": differ,
           "differ only by the places' numbers": [k for k in differ if numbered(k)],
           "differ in content": [k for k in differ if not numbered(k)],
           "where the rows differ": where,
           "seconds": {k: {"live java 21": live["steps"].get(f"world {k}" if k != "update" else k, {}).get("s"),
                           "shadow java 25": round(s[k])} for k in ("prepare", "update", "finish")},
           "finish": {k: {"live java 21": live["finish"].get(k), "shadow java 25": v} for k, v in s["rec"]["seconds"].items()},
           "disk": s["disk"], "javas": s.get("javas"), "memory": {}}
    for side in ("shadow", "live"):
        f = out / f"{side}-mem.json"
        if f.exists():
            rep["memory"][side] = json.loads(f.read_text(encoding="utf-8"))
    (out / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8", newline="\n")
    real = rep["differ in content"]
    log(f"compared: {len(a)} results; {len(real)} differ {real[:10]}; {len(differ) - len(real)} more only in how the places "
        f"are numbered; report {out / 'report.json'}")


def main():
    global log_file
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("all", "dry", "one", "compare"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--deadline", default="14:15")
    ap.add_argument("--until", default="12:45", help="the latest start (all)")
    ap.add_argument("--log")
    a = ap.parse_args()
    if a.what == "one":
        log_file = Path(a.log)
        return one(Path(a.args[0]), a.args[1])
    today = (dt.datetime.fromisoformat(clock().replace("Z", "+00:00")) + dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    day = today[:10]
    out = OUT / (f"{day}-dry" if a.what == "dry" else day)
    out.mkdir(parents=True, exist_ok=True)
    log_file = out / "shadow.log"
    if a.what == "compare":
        log_file = OUT / a.args[0] / "shadow.log"
        return compare(OUT / a.args[0], a.args[0])
    if a.what == "dry":
        if (CUT / "RUNNING").exists():
            raise SystemExit("the live loop is running")
        name = out / f"dry-{Path(a.args[0]).name}"   # a name world.json has not applied
        shutil.copyfile(a.args[0], name)
        ok = shadow(name, today, deadline_at(a.deadline, dt.datetime.now(), True), out)
        name.unlink()
        return sys.exit(0 if ok else 1)
    while True:
        diff = next_diff(today)
        if diff is not None and not inputs_going() and not (CUT / "RUNNING").exists():
            break
        if time.strftime("%H:%M") >= a.until:
            log(f"no start by {a.until}: diff {diff}, inputs going {inputs_going()}")
            return sys.exit(1)
        time.sleep(20)
    if (CUT / "STOPPED").exists() or (CUT / "HOLD").exists():
        log("STOPPED or HOLD is there: no shadow")
        return sys.exit(1)
    ok = shadow(diff, today, deadline_at(a.deadline, dt.datetime.now(), False), out)
    # the live day, whatever became of the shadow: its memory and CPU were never measured
    import memwatch as M
    log("waiting for the live day")
    while not (CUT / "RUNNING").exists() and time.strftime("%H:%M") < "15:30":
        time.sleep(2)
    try:
        pid = int((CUT / "RUNNING").read_text(encoding="utf-8").split()[1])
    except OSError:
        log("the live day did not start by 15:30")
        return sys.exit(1)
    M.watch(pid, out / "live-mem.json")
    log(f"the live run ended; the world at {clock()}")
    if ok and clock() == today and not (CUT / "RUNNING").exists():
        compare(out, day)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
