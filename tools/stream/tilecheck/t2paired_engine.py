"""Speed stage 2b, the engine's proof (2026-12-03): two jobs in one launch against two launches, on tier 2 groups of
the Europe rehearsal day (.scratch/r1/eu, read only).

  t2paired_engine.py read G [G..]     three PBFs per group from the rehearsal store: a (ring 300, stamp D-1),
                                   b (ring 300, stamp D), c (ring 120, stamp D: fewer elements around the same
                                   rectangles; the rows within them turned out to be b's, so a, b and c differ
                                   by the clock alone, and runv is the run where the map data differs)
  t2paired_engine.py run G [G..]      per group: the base engine's lone counts, the new engine's lone counts, and the
                                   new engine's pairs (a,b), (a,c), (c,a); every dump held against the base's
  t2paired_engine.py runv G [G..]     per group: a fourth side v, D's map data changed under the same ids
                                   (t2paired_mutate.py: tags dropped and set, ways gone, nodes moved), at D's clock;
                                   the base engine's lone counts of a and v, and the new engine's pairs (a,v), (v,a)
  t2paired_engine.py time G [G..]     per group, ROUNDS times, alternating: two launches (a then b) and one launch of
                                   both; wall and CPU

The base engine is the install built from 8b26a4280 before the change, copied to .scratch/t2p/engine-base (build
it in a checkout of that commit: engine/gradlew installDist, then copy engine/build/install/sc-open-quests-engine);
the new one is this checkout's install. .scratch/t2p is made here, and what is written goes there. A dump is compared as its records with the ids of their place sets, sorted (the order of
the records and the numbering of the sets are a run's own, between two launches of one engine too), its side file
byte for byte, its snapshot without runSeconds and engineCommit (the head of the repository the engine runs in,
which moves when someone commits there while this runs), its quests.json byte for byte.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

WT = Path(__file__).resolve().parents[3]   # the checkout this file is in: its engine build, its tools
HERE = WT / ".scratch/t2p"                 # what the proof writes: map data, runs, results
MAIN = Path("C:/Users/kk/Code/sc-open-quests")
R1 = MAIN / ".scratch/r1/eu"
KEPT = R1 / "days/2026-11-10/t2"
TILESTORE = MAIN / "tilestore/target/release/tilestore.exe"
BASE = HERE / "engine-base/bin/sc-open-quests-engine.bat"
NEW = WT / "engine/build/install/sc-open-quests-engine/bin/sc-open-quests-engine.bat"
QUESTS = MAIN / "data/quests/v64.1.json"
PBF = HERE / "pbf"
RUNS = HERE / "runs"
OUT = HERE / "results-engine.json"
D0, D1 = "2026-11-09T00:00:00Z", "2026-11-10T00:00:00Z"
SIDES = {"a": (300, D0), "b": (300, D1), "c": (120, D1)}   # c: fewer elements around, the same rows within
CLOCK = {"a": D0, "b": D1, "c": D1, "v": D1}                # v: b changed under the same ids (runv)
FLOOR_GIB = 125.0
HEAP_GB = 8
ROUNDS = 3
REC = np.dtype([("key", "<i8"), ("lat", "<i4"), ("lon", "<i4"), ("quest", "<u2"), ("flags", "u1"), ("kind", "u1"), ("due", "<i4")])


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def free() -> float:
    return shutil.disk_usage(HERE).free / 2**30


def floor():
    f = free()
    if f < FLOOR_GIB:
        raise SystemExit(f"{f:.1f} GiB free: under {FLOOR_GIB}, stopping")


def read(group: str):
    PBF.mkdir(parents=True, exist_ok=True)
    for side, (ring, stamp) in SIDES.items():
        out = PBF / f"{group}.{side}.osm.pbf"
        if out.exists():
            continue
        floor()
        t = time.perf_counter()
        r = subprocess.run([str(TILESTORE), "read", "--store", str(R1 / "store"), "--gen", "-1", "--cities",
                            str(KEPT / "groups" / group / "cities.json"), "--base", str(MAIN), "--ring", str(ring),
                            "--out", str(out), "--stamp", stamp], cwd=MAIN, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"read failed ({r.returncode}): {r.stderr[-1500:]}")
        log(f"{out.name}: {out.stat().st_size / 1e6:.1f} MB in {time.perf_counter() - t:.1f} s")


def count_args(group: str, side: str, out: Path) -> list[str]:
    return ["--pbf", str(PBF / f"{group}.{side}.osm.pbf"), "--quests", str(QUESTS), "--cities",
            str(KEPT / "groups" / group / "cities.json"), "--out", str(out / "out"), "--today", CLOCK[side],
            "--dump-state", str(out / "state.bin"), "--parts", str(KEPT / "parts")]


def env() -> dict:
    return dict(os.environ, JAVA_HOME=os.environ.get("JAVA_HOME", r"C:\Program Files\Android\Android Studio\jbr"),
                JAVA_OPTS=f"-Duser.timezone=UTC -Duser.language=en -Duser.country=CA -Xmx{HEAP_GB}g "
                          f"-Dopenquests.areaPaddingM=300")


def lone(exe: Path, group: str, side: str, out: Path) -> float:
    """one `count` in a launch of its own, as stream.engine starts it; its wall seconds"""
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    t = time.perf_counter()
    with open(out / "engine.log", "w", encoding="utf-8") as f:
        rc = subprocess.run([str(exe), "count", *count_args(group, side, out)], cwd=MAIN, env=env(), stdout=f,
                            stderr=subprocess.STDOUT).returncode
    if rc:
        raise SystemExit(f"engine failed ({rc}), see {out / 'engine.log'}")
    return time.perf_counter() - t


def jobs(group: str, sides: str, outs: list[Path]) -> float:
    """the sides as the jobs of one launch of the new engine; the launch's wall seconds"""
    for o in outs:
        shutil.rmtree(o, ignore_errors=True)
        o.mkdir(parents=True)
    jf = outs[0].parent / (outs[0].name + ".jobs.tsv")
    jf.write_text("".join("\t".join(["count", *count_args(group, s, o), "--log", str(o / "engine.log"), "--done",
                                      str(o / "job.json")]) + "\n" for s, o in zip(sides, outs)),
                  encoding="utf-8", newline="\n")
    t = time.perf_counter()
    with open(outs[0].parent / (outs[0].name + ".launch.log"), "w", encoding="utf-8") as f:
        rc = subprocess.run([str(NEW), "jobs", "--file", str(jf)], cwd=MAIN, env=env(), stdout=f,
                            stderr=subprocess.STDOUT).returncode
    if rc:
        raise SystemExit(f"engine jobs failed ({rc}), see {outs[0].parent}")
    return time.perf_counter() - t


def canon(out: Path) -> dict:
    """a run's outputs as what must be equal"""
    dump = out / "state.bin"
    rows = np.fromfile(dump, dtype=REC)
    local = np.fromfile(str(dump) + ".places", dtype="<u4")
    assert len(local) == len(rows)
    side = json.loads(Path(str(dump) + ".places.json").read_text(encoding="utf-8"))
    names = [",".join(sorted(side["parts"][p] for p in s)) for s in side["sets"]]
    order = np.argsort(np.array(names, dtype=object), kind="stable")
    # each set as the digest of its ids: the same set has the same number in any run
    dig = np.array([int.from_bytes(hashlib.sha256(n.encode()).digest()[:8], "little") for n in names], dtype=np.uint64)
    full = np.zeros(len(rows), dtype=REC.descr + [("set", "<u8")])
    for n in REC.names:
        full[n] = rows[n]
    full["set"] = dig[local]
    full.sort(order=["key", "quest", "kind", "due", "flags", "lat", "lon", "set"])
    snaps = sorted((out / "out/snapshots").glob("*.json"))
    assert len(snaps) == 1
    snap = json.loads(snaps[0].read_text(encoding="utf-8"))
    snap.pop("runSeconds")
    # the head of the repository the engine runs in (gitHead of its base, here main, where others commit while this
    # runs): f3, f4 and f8 said DIFFERS ['snapshot'] at 08:19, 08:21 and 08:36, the seconds main's head moved
    snap.pop("engineCommit")
    del order
    return {"records": len(rows), "sets used": int(len(np.unique(local))),
            "rows": hashlib.sha256(full.tobytes()).hexdigest(),
            "side": hashlib.sha256(Path(str(dump) + ".json").read_bytes()).hexdigest(),
            "snapshot": snaps[0].name + " " + hashlib.sha256(json.dumps(snap, sort_keys=True).encode()).hexdigest(),
            "quests": hashlib.sha256((out / "out/quests.json").read_bytes()).hexdigest()}


def log_numbers(out: Path) -> dict:
    import re
    text = (out / "engine.log").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^pass ([\d.]+) s, total ([\d.]+) s; peak heap \(sum of pool peaks\) (\d+) MB", text, re.M)
    s = re.search(r"^startup: registry and cities ([\d.]+) s, parts ([\d.]+) s.*engine and its indexes ([\d.]+) s", text, re.M)
    r = {"pass s": float(m[1]), "total s": float(m[2]), "heap MB": int(m[3]),
         "startup s": round(float(s[1]) + float(s[2]) + float(s[3]), 1)}
    j = out / "job.json"
    if j.exists():
        r["job"] = json.loads(j.read_text(encoding="utf-8"))
    return r


def save(res: dict):
    OUT.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def load() -> dict:
    return json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"equal": {}, "timing": {}}


def run(group: str, res: dict):
    floor()
    g = RUNS / group
    rec = {"sides": {}, "checks": []}
    base = {}
    for side in SIDES:
        w = lone(BASE, group, side, g / f"base-{side}")
        base[side] = canon(g / f"base-{side}")
        rec["sides"][side] = {**base[side], "pbf MB": round((PBF / f"{group}.{side}.osm.pbf").stat().st_size / 1e6, 1),
                              "base wall s": round(w, 1)}

    def check(name: str, side: str, out: Path):
        c = canon(out)
        ok = c == base[side]
        rec["checks"].append({"what": name, "side": side, "equal": ok,
                              **({} if ok else {"differs": [k for k in c if c[k] != base[side][k]]})})
        log(f"{group} {name} side {side}: {'equal' if ok else 'DIFFERS ' + str([k for k in c if c[k] != base[side][k]])}")

    for side in SIDES:   # a lone count of the new engine
        lone(NEW, group, side, g / f"new-{side}")
        check("new engine, lone count", side, g / f"new-{side}")
    for pair in ("ab", "ac", "ca"):
        outs = [g / f"pair-{pair}-{n}-{s}" for n, s in enumerate(pair)]
        jobs(group, pair, outs)
        for s, o in zip(pair, outs):
            check(f"new engine, jobs {pair[0]} then {pair[1]}", s, o)
        kept = json.loads((outs[1] / "job.json").read_text(encoding="utf-8"))["kept"]
        assert len(kept) == 4, kept
    rec["distinct sides"] = len({(v["rows"], v["side"]) for v in base.values()})
    res["equal"][group] = rec
    save(res)
    shutil.rmtree(g, ignore_errors=True)


def runv(group: str, res: dict):
    """the pair a real day has: D-1's map data, then D's with the same ids and other content, and the other way"""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import t2paired_mutate
    floor()
    v = PBF / f"{group}.v.osm.pbf"
    changed = t2paired_mutate.mutate(PBF / f"{group}.b.osm.pbf", v)
    g = RUNS / ("v-" + group)
    base = {}
    for side in "abv":
        lone(BASE, group, side, g / f"base-{side}")
        base[side] = canon(g / f"base-{side}")
    rec = {"changed": changed, "sides": base, "checks": [],
           "v's rows are not b's": base["v"]["rows"] != base["b"]["rows"],
           "v's rows are not a's": base["v"]["rows"] != base["a"]["rows"]}
    for pair in ("av", "va"):
        outs = [g / f"pair-{pair}-{n}-{s}" for n, s in enumerate(pair)]
        jobs(group, pair, outs)
        for s, o in zip(pair, outs):
            c = canon(o)
            ok = c == base[s]
            rec["checks"].append({"what": f"new engine, jobs {pair[0]} then {pair[1]}", "side": s, "equal": ok,
                                  **({} if ok else {"differs": [k for k in c if c[k] != base[s][k]]})})
            log(f"{group} jobs {pair[0]} then {pair[1]} side {s}: {'equal' if ok else 'DIFFERS'}; v has "
                f"{base['v']['records']:,} records, b {base['b']['records']:,}")
    res.setdefault("mutated", {})[group] = rec
    save(res)
    shutil.rmtree(g, ignore_errors=True)
    v.unlink()


def timed(group: str, res: dict):
    floor()
    g = RUNS / ("time-" + group)
    rounds = []
    for i in range(ROUNDS):
        r = {}
        order = ("two", "one") if i % 2 == 0 else ("one", "two")
        for mode in order:
            if mode == "two":   # two launches, each a jobs file of one job (the job's file gives the process's CPU)
                oa, ob = g / "two-a", g / "two-b"
                wa = jobs(group, "a", [oa])
                wb = jobs(group, "b", [ob])
                na, nb = log_numbers(oa), log_numbers(ob)
                r["two launches"] = {"wall s": round(wa + wb, 2), "cpu s": round(na["job"]["cpu s"] + nb["job"]["cpu s"], 1),
                                     "a": {"wall s": round(wa, 2), **na}, "b": {"wall s": round(wb, 2), **nb}}
            else:
                oa, ob = g / "one-a", g / "one-b"
                w = jobs(group, "ab", [oa, ob])
                na, nb = log_numbers(oa), log_numbers(ob)
                r["one launch"] = {"wall s": round(w, 2), "cpu s": round(na["job"]["cpu s"] + nb["job"]["cpu s"], 1),
                                   "a": na, "b": nb}
        rounds.append(r)
        log(f"{group} round {i + 1}: two launches {r['two launches']['wall s']} s wall, {r['two launches']['cpu s']} s CPU; "
            f"one launch {r['one launch']['wall s']} s wall, {r['one launch']['cpu s']} s CPU")
    res["timing"][group] = rounds
    save(res)
    shutil.rmtree(g, ignore_errors=True)


if __name__ == "__main__":
    cmd, groups = sys.argv[1], sys.argv[2:]
    res = load()
    for gr in groups:
        if cmd == "read":
            read(gr)
        elif cmd == "run":
            run(gr, res)
        elif cmd == "runv":
            runv(gr, res)
        elif cmd == "time":
            timed(gr, res)
        else:
            raise SystemExit(__doc__)
