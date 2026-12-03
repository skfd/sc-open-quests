"""Speed stage 2b, the launcher's proof and its timings (2026-12-03): the world day's tier 2 step both ways on the
Europe rehearsal day's rectangles (.scratch/r1/eu, read only): its 16 groups and 3,453 rectangles, their parts, the
rehearsal store and the rehearsal world's place sets.

  t2paired_launcher.py run off|on N [sized] [changed]
                                           the step once into runs-launcher/<off|on>-N: world_day.rect_rows for D-1
                                           and then for D (off), or world_day.rect_rows_paired (on), with the real
                                           reads, engines, engine room, markers, CPU watcher and ingest; its own
                                           process. sized: the heaps from off-1's peaks, as a day with history.
                                           changed: D-1's map data changed under the same ids after its read
                                           (t2paired_mutate.py), in both ways alike
  t2paired_launcher.py compare A B            two runs held against each other (e.g. off-1 on-1; off-1 off-2 is the
                                           control: what two runs of the same way differ in)
  t2paired_launcher.py resume N               the paired step stopped by a PAUSE part-way
  t2paired_launcher.py resume N second        ... one finished group's D side and another's D-1 side taken away, and
                                           the step run again: compare off-1 resumed-N
  t2paired_launcher.py trim A                 a compared run's dumps deleted (its rows, place sets and run.json stay)
  t2paired_launcher.py table                  the runs' seconds

The rehearsal store holds one generation (D, 2026-11-10; generation 0 was compacted away), so both dates read that
generation. D-1's read takes a ring of 120 m in place of 300 m, in both ways alike; that gives another file (fewer
elements around the rectangles) but the same rows within them, so in those runs the two sides differ by the clock
alone. The `changed` runs are the ones where the sides' map data differ as a real day's do: the same ids, other
tags, ways gone, nodes moved. A launch that gave a side the other's map data, clock or folder shows there.

Compared: the rows the step hands to the delta (D-1's and D's) and the place sets after the ingest, the step's own
statistics (seconds aside), and per group and side the dump as records with their place sets, the dump's side file,
the marker (its seconds aside), the files left in the folder, and which numbers day_metrics.harvest finds for the
engine. The rows and the place sets are compared by content: each row with the parts of its place set, sorted, and
the place sets as a set of sets. Whether the three files are also the same byte for byte is said beside it. They
are whenever the runs meet no place set new to the world (every run without `changed`). A new set gets its number
in the order the engine's threads first met it (StateDump numbers a dump's sets so, placesets.remap interns them in
that order), which is a run's own in the two phases too: the control for the `changed` runs is two runs of the two
phases held against each other.
"""
import hashlib
import json
import os
import shutil
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

WT = Path(__file__).resolve().parents[3]   # the checkout this file is in: its engine build, its tools
HERE = WT / ".scratch/t2p"                 # what the proof writes: map data, runs, results
MAIN = Path("C:/Users/kk/Code/sc-open-quests")
R1 = MAIN / ".scratch/r1/eu"
KEPT = R1 / "days/2026-11-10/t2"
RUNS = HERE / "runs-launcher"
D0, D1 = "2026-11-09T00:00:00Z", "2026-11-10T00:00:00Z"
FLOOR_GIB = 125.0
HEAP_GB = 8
WORKERS = 4
REC = np.dtype([("key", "<i8"), ("lat", "<i4"), ("lon", "<i4"), ("quest", "<u2"), ("flags", "u1"), ("kind", "u1"), ("due", "<i4")])
FIELDS = ("total s", "pass s", "startup s", "heap MB", "given MB", "cpu s", "map data s", "areas", "cities", "parts")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


class Disk(threading.Thread):
    """the map data files standing under a folder, sampled: the most at once"""

    def __init__(self, root: Path):
        super().__init__(daemon=True)
        self.root, self.peak_mb, self.peak_files, self.end = root, 0.0, 0, threading.Event()

    def run(self):
        while not self.end.wait(0.5):
            mb, n = 0.0, 0
            for p in self.root.glob("*/*.osm.pbf"):
                try:
                    mb += p.stat().st_size / 1e6
                    n += 1
                except OSError:
                    pass
            if mb > self.peak_mb:
                self.peak_mb, self.peak_files = mb, n


def step(mode: str, base: Path, pause_after: int | None = None, sized: bool = False, changed: bool = False) -> dict:
    """the tier 2 step into `base`; pause_after: write a PAUSE once that many engine launches have started"""
    os.environ["SCOQ_T2_PAIRED"] = "1" if mode == "on" else "0"
    os.environ["WORLD_T2_WORKERS"] = str(WORKERS)
    os.environ["SCOQ_QOS"] = "default"   # nothing set on the processes; their CPU seconds recorded (cpu.json)
    os.environ.pop("WORLD_T2_KEEP_PBF", None)
    os.environ.pop("SCOQ_ROOM_SIZED", None)
    sys.path.insert(0, str(WT / "tools" / "stream"))
    import day_cache as DC
    import day_metrics
    import engine_room
    import placesets as P
    import qos
    import stream as S
    import world_day as WD
    assert WD.T2_PAIRED == (mode == "on") and WD.T2_WORKERS == WORKERS and engine_room.SIZED
    HERE.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(HERE).free / 2**30 < FLOOR_GIB:
        raise SystemExit(f"under {FLOOR_GIB} GiB free, stopping")
    WD.EXE = MAIN / "tilestore/target/release/tilestore.exe"   # the live binary, reading the rehearsal store
    WD.ROOT = MAIN                                              # the engines' base: the boundaries hang on the repo
    WD.quiet = lambda *a, **k: None                             # the city run's window: nothing to wait for here
    DC.PAUSE = base / "PAUSE"
    qos.start(log=lambda m: None)
    real = WD.tilestore

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import t2paired_mutate
    mutated = {}

    def tilestore(*args, log=WD._log):
        args = [str(a) for a in args]
        old = args[0] == "read" and args[args.index("--stamp") + 1] == D0
        if old and not changed:   # D-1's map data: another ring
            args[args.index("--ring") + 1] = "120"
        r = real(*args, log=log)
        if old and changed:       # D-1's map data: D's, changed under the same ids
            out = Path(args[args.index("--out") + 1])
            for k, v in t2paired_mutate.mutate(out, out).items():
                mutated[k] = mutated.get(k, 0) + v
        return r

    WD.tilestore = tilestore
    launches = {"n": 0}
    if pause_after is not None:
        for name in ("engine_jobs", "engine"):
            inner = getattr(S, name)

            def counted(*a, _inner=inner, **k):
                launches["n"] += 1
                if launches["n"] == pause_after:
                    DC.PAUSE.write_text("the proof's own", encoding="utf-8")
                return _inner(*a, **k)
            setattr(S, name, counted)

    work = base / "work"
    w = base / "w"
    w.mkdir(parents=True, exist_ok=True)
    shutil.copy2(R1 / "world/place-sets.json", w / "place-sets.json")
    if sized:   # a day before with engines.json: the heaps sized from it (engine_room.peaks)
        first = json.loads((RUNS / "off-1/run.json").read_text(encoding="utf-8"))["engines"]
        d = w / "days" / D0[:10]
        d.mkdir(parents=True, exist_ok=True)
        (d / "engines.json").write_text(json.dumps({"engines": {k: {"heap MB": e["heap MB"]} for k, e in first.items()}}),
                                        encoding="utf-8", newline="\n")
    sets = P.PlaceSets(w / "place-sets.json")
    names = list(json.loads((R1 / "world/world.json").read_text(encoding="utf-8"))["quests"])
    lines = []

    def daylog(msg):
        lines.append(msg)
        log(msg)

    S.log = lambda msg: None
    store_gen = WD.gens(R1 / "store")[-1]["gen"]
    day = SimpleNamespace(work=work, w=w, today=D1, prev=D0, heap_gb=HEAP_GB, log=daylog,
                          engine=WT / "engine/build/install/sc-open-quests-engine/bin/sc-open-quests-engine.bat",
                          store=R1 / "store", gen_before=store_gen)
    t2w = work / "t2"
    (t2w / "groups").mkdir(parents=True, exist_ok=True)
    opts = f"-Dopenquests.areaPaddingM={WD.RING_M:.0f}"
    engine_room.ROOM.phase()
    disk = Disk(t2w / "groups")
    disk.start()
    t = time.time()
    try:
        if mode == "on":
            old, gst_old, new, gst_new = WD.rect_rows_paired(day, KEPT / "cities.json", KEPT / "parts",
                                                             (store_gen, D0, D0), (store_gen, D1, D1), t2w / "groups",
                                                             sets, names, opts)
        else:
            old, gst_old = WD.rect_rows(day, KEPT / "cities.json", KEPT / "parts", store_gen, D0, D0, "old",
                                        t2w / "groups", sets, names, opts)
            new, gst_new = WD.rect_rows(day, KEPT / "cities.json", KEPT / "parts", store_gen, D1, D1, "new",
                                        t2w / "groups", sets, names, opts)
    finally:
        disk.end.set()
    wall = time.time() - t
    sets.save()
    np.save(base / "old.npy", old)
    np.save(base / "new.npy", new)
    rec = {"mode": mode, "sized": sized, "changed": mutated if changed else None, "wall s": round(wall, 1), "reads s": round(gst_old["read s"] + gst_new["read s"], 1),
           "old": gst_old, "new": gst_new, "rows": [len(old), len(new)],
           "pbf peak MB": round(disk.peak_mb, 1), "pbf peak files": disk.peak_files,
           "pbf left": sorted(p.name for p in work.rglob("*.osm.pbf")), "lines": lines}
    (base / "run.json").write_text(json.dumps(rec, indent=1), encoding="utf-8", newline="\n")
    harvest = day_metrics.harvest(work)
    rec["phases"] = harvest["phases"]
    rec["unfinished"] = harvest["unfinished"]
    rec["engines"] = {k: {x: e.get(x) for x in FIELDS} for k, e in harvest["engines"].items()}
    rec["jobs"] = {p.parent.relative_to(work).as_posix(): json.loads(p.read_text(encoding="utf-8"))
                   for p in sorted(work.rglob("job.json"))}
    (base / "run.json").write_text(json.dumps(rec, indent=1), encoding="utf-8", newline="\n")
    log(f"{mode}: tier 2 in {wall:.1f} s (reads {rec['reads s']}); rows {rec['rows']}; map data at most "
        f"{rec['pbf peak MB']} MB in {rec['pbf peak files']} files")
    return rec


def canon(out: Path) -> dict:
    dump = out / "state.bin"
    rows = np.fromfile(dump, dtype=REC)
    local = np.fromfile(str(dump) + ".places", dtype="<u4")
    side = json.loads(Path(str(dump) + ".places.json").read_text(encoding="utf-8"))
    names = [",".join(sorted(side["parts"][p] for p in s)) for s in side["sets"]]
    dig = np.array([int.from_bytes(hashlib.sha256(n.encode()).digest()[:8], "little") for n in names], dtype=np.uint64)
    full = np.zeros(len(rows), dtype=REC.descr + [("set", "<u8")])
    for n in REC.names:
        full[n] = rows[n]
    full["set"] = dig[local]
    full.sort(order=["key", "quest", "kind", "due", "flags", "lat", "lon", "set"])
    marker = json.loads((out / "done.json").read_text(encoding="utf-8"))
    return {"records": hashlib.sha256(full.tobytes()).hexdigest(), "n": len(rows),
            "side": hashlib.sha256(Path(str(dump) + ".json").read_bytes()).hexdigest(),
            "marker": {k: v for k, v in marker.items() if k not in ("seconds", "launch", "engine", "at")},
            "files": sorted(p.name for p in out.iterdir() if p.is_file() and p.name != "job.json")}


def world_rows(run: Path) -> dict:
    """a run's rows and place sets by content: the digest of each date's rows with their sets' parts, the place sets
    as a set of sets, and which new sets' numbers the rows use"""
    ps = json.loads((run / "w/place-sets.json").read_text(encoding="utf-8"))
    parts = ps["parts"]
    names = [",".join(sorted(parts[p] for p in s)) for s in ps["sets"]]
    dig = np.array([int.from_bytes(hashlib.sha256(n.encode()).digest()[:8], "little") for n in names], dtype=np.uint64)
    out = {"sets": hashlib.sha256("\n".join(sorted(names)).encode()).hexdigest(), "n sets": len(names)}
    for n in ("old", "new"):
        rows = np.load(run / f"{n}.npy")
        rest = [x for x in rows.dtype.names if x != "place"]
        full = np.zeros(len(rows), dtype=[(x, rows.dtype[x]) for x in rest] + [("set", "<u8")])
        for x in rest:
            full[x] = rows[x]
        full["set"] = dig[rows["place"]]
        v = np.ascontiguousarray(full).view(f"V{full.dtype.itemsize}").ravel()
        v.sort()
        out[n] = hashlib.sha256(v.tobytes()).hexdigest()
    return out


def compare(a: str, b: str) -> dict:
    A, B = RUNS / a, RUNS / b
    rep = {"a": a, "b": b, "same": 0, "differ": []}

    def same(what, x, y):
        if x == y:
            rep["same"] += 1
        else:
            rep["differ"].append(what)

    wa, wb = world_rows(A), world_rows(B)
    same("the rows at D-1, with their place sets' parts", wa["old"], wb["old"])
    same("the rows at D, with their place sets' parts", wa["new"], wb["new"])
    same("the place sets, as a set of sets", wa["sets"], wb["sets"])
    first = len(json.loads((R1 / "world/place-sets.json").read_text(encoding="utf-8"))["sets"])
    rep["place sets new to the world"] = [wa["n sets"] - first, wb["n sets"] - first]
    rep["byte for byte"] = {n: (A / n).read_bytes() == (B / n).read_bytes()
                            for n in ("old.npy", "new.npy", "w/place-sets.json")}
    ra, rb = (json.loads((x / "run.json").read_text(encoding="utf-8")) for x in (A, B))
    resumed = any(r[s]["kept"] for r in (ra, rb) for s in ("old", "new"))
    for s in ("old", "new"):
        drop = ("read s", "kept", "pbf MB") if resumed else ("read s",)
        same(f"statistics {s}", *({k: v for k, v in r[s].items() if k not in drop} for r in (ra, rb)))
    same("rows", ra["rows"], rb["rows"])
    same("engine names", sorted(ra["engines"]), sorted(rb["engines"]))
    same("nothing unfinished", ra["unfinished"] + rb["unfinished"], [])
    for k in sorted(set(ra["engines"]) & set(rb["engines"])):
        same(f"{k}: the numbers harvest finds",
             *(sorted(x for x, v in r["engines"][k].items() if v is not None) for r in (ra, rb)))
    same("no map data left", ra["pbf left"] + rb["pbf left"], [])
    ga = sorted(p.name for p in (A / "work/t2/groups").iterdir())
    same("groups", ga, sorted(p.name for p in (B / "work/t2/groups").iterdir()))
    distinct = 0
    if (A / "work/t2/groups" / ga[0] / "old/state.bin").exists() and (B / "work/t2/groups" / ga[0] / "old/state.bin").exists():
        for g in ga:
            same(f"{g}/cities.json", (A / "work/t2/groups" / g / "cities.json").read_bytes(),
                 (B / "work/t2/groups" / g / "cities.json").read_bytes())
            cs = {}
            for side in ("old", "new"):
                ca, cb = canon(A / "work/t2/groups" / g / side), canon(B / "work/t2/groups" / g / side)
                cs[side] = ca
                for k in ca:
                    same(f"{g}/{side}: {k}", ca[k], cb[k])
            distinct += cs["old"]["records"] != cs["new"]["records"]
        rep["groups whose D-1 and D records differ"] = f"{distinct} of {len(ga)}"
    else:
        rep["dumps"] = "trimmed: the rows, the place sets and the statistics only"
    rep["equal"] = not rep["differ"]
    rep["rows"] = ra["rows"]
    (RUNS / f"compare-{a}-{b}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(rep, indent=1))
    return rep


def table():
    rows = []
    for d in sorted(RUNS.iterdir()):
        f = d / "run.json"
        if not f.exists():
            continue
        r = json.loads(f.read_text(encoding="utf-8"))
        e = r["engines"].values()
        cpu = [v["cpu s"] for v in e if v["cpu s"] is not None]
        rows.append({"run": d.name, "sized": r.get("sized"), "wall s": r["wall s"], "reads s": r["reads s"],
                     "engines' total s": round(sum(v["total s"] for v in e), 1),
                     "engines' startup s": round(sum(v["startup s"] or 0 for v in e), 1),
                     "engines' cpu s": round(sum(cpu), 1), "with cpu": len(cpu),
                     "max heap MB": max(v["heap MB"] for v in e), "given MB": sorted({v["given MB"] for v in e}, key=str),
                     "pbf peak MB": r["pbf peak MB"], "pbf peak files": r["pbf peak files"],
                     "room": [x for x in r["lines"] if "engine room" in x or "at once" in x][-2:]})
    print(json.dumps(rows, indent=1))
    (RUNS / "table.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "run":
        base = RUNS / f"{sys.argv[2]}-{sys.argv[3]}"
        shutil.rmtree(base, ignore_errors=True)
        step(sys.argv[2], base, sized="sized" in sys.argv[4:], changed="changed" in sys.argv[4:])
    elif cmd == "resume":
        base = RUNS / f"resumed-{sys.argv[2]}"
        if len(sys.argv) > 3 and sys.argv[3] == "second":
            (base / "PAUSE").unlink()
            gs = sorted((base / "work/t2/groups").iterdir(), key=lambda p: int(p.name[1:]))
            both = [g for g in gs if (g / "old/done.json").exists() and (g / "new/done.json").exists()]
            log(f"after the PAUSE: {len(both)} of {len(gs)} groups have both sides ({[g.name for g in both]}), "
                f"{sum((g / 'old/done.json').exists() != (g / 'new/done.json').exists() for g in gs)} one")
            shutil.rmtree(both[0] / "new")   # a day that stopped in a pair's second job leaves this
            shutil.rmtree(both[1] / "old")   # and the other way round, for the lone D-1 engine
            log(f"taken away: {both[0].name}/new and {both[1].name}/old")
            step("on", base)
        else:
            shutil.rmtree(base, ignore_errors=True)
            try:
                step("on", base, pause_after=3)
                raise SystemExit("the PAUSE did not stop the step")
            except Exception as e:  # noqa: BLE001
                if type(e).__name__ != "Paused":
                    raise
                log(f"stopped: {e}")
    elif cmd == "compare":
        sys.exit(0 if compare(sys.argv[2], sys.argv[3])["equal"] else 1)
    elif cmd == "trim":
        for g in (RUNS / sys.argv[2] / "work/t2/groups").iterdir():
            for side in ("old", "new"):
                shutil.rmtree(g / side, ignore_errors=True)
        log(f"trimmed {sys.argv[2]}")
    elif cmd == "table":
        table()
    else:
        raise SystemExit(__doc__)
