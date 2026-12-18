"""Tier 2's groups of the world's last day counted twice from the same map data: by the live engine over a boundary and a
parts file for each rectangle, and by this checkout's engine over the rectangles within cities.json. The engines' rows
with their place sets must be equal as the day reads them (same_rows), and the snapshots but for their seconds and the commit they name; what
differs in the raw files is listed. --control runs the live engine on the files twice instead: what differs by itself. --old-form runs this checkout's engine on the files against the live engine (what an install
changes for files written before it); --only names the groups; each side's peak heap is kept.

  python tools/stream/tilecheck/inlineproof.py [--groups N] [--workers 4] [--stop HH:MM]

Reads main's live store and world, writes only main's .scratch/inline-proof (a group's data goes once it is compared;
result.jsonl and proof.log stay). Stops before a new group when the live loop's RUNNING is there or at --stop.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "stream"))
import engine_room  # noqa: E402
import placesets as P  # noqa: E402
import stream as S  # noqa: E402
import world_day as WD  # noqa: E402
import world_tier2 as T2  # noqa: E402

MAIN = Path(r"C:\Users\kk\Code\sc-open-quests")
WORLD = MAIN / json.loads((MAIN / "data" / "world.json").read_text(encoding="utf-8"))["world"]
CUT = MAIN / ".scratch" / "planet-cut"
OUT = MAIN / ".scratch" / "inline-proof"
BIN = Path("engine/build/install/sc-open-quests-engine/bin/sc-open-quests-engine.bat")
TS = MAIN / "tilestore" / "target" / "release" / "tilestore.exe"
lock = threading.Lock()


def log(m):
    with lock:
        line = f"[{time.strftime('%Y-%m-%dT%H:%M:%S')}] {m}"
        print(line, flush=True)
        with open(OUT / "proof.log", "a", encoding="utf-8", newline="\n") as f:
            f.write(line + "\n")


def outputs(d: Path) -> dict:
    """every result file of an engine's folder by its hash: the raw rows and place sets as they are, JSON without the
    fields that name the run (when it was made, from which files and commit)"""
    got = {}
    for p in sorted(d.rglob("*")):
        if not p.is_file() or p.suffix == ".log" or p.name in ("given.json", "done.json"):
            continue
        b = p.read_bytes()
        got[p.relative_to(d).as_posix()] = (hashlib.sha256(b).hexdigest(), len(b), b if p.suffix == ".json" else None)
    return got


def differing(a: dict, b: dict) -> list[str]:
    out = []
    for k in sorted(a.keys() | b.keys()):
        if k not in a or k not in b:
            out.append(f"{k}: on one side only")
        elif a[k][0] != b[k][0]:
            if a[k][2] is None:
                out.append(k)
                continue
            x, y = json.loads(a[k][2]), json.loads(b[k][2])
            if isinstance(x, dict) and isinstance(y, dict):
                out += [f"{k}:{f}" for f in sorted(x.keys() | y.keys()) if x.get(f) != y.get(f)]
            else:
                out.append(k)
    return out


def same_rows(a: Path, b: Path) -> tuple[bool, int]:
    """the two dumps as the day reads them: place sets by their parts (an engine numbers its sets as its threads meet
    them), rows sorted; every field of every row, repeated rows included"""
    sets = P.PlaceSets(OUT / "no-such-file.json")
    x, y = P.ingest(a, sets), P.ingest(b, sets)
    names = list(P.WREC.names)
    x, y = x[np.lexsort([x[n] for n in names])], y[np.lexsort([y[n] for n in names])]
    return len(x) == len(y) and all(np.array_equal(x[n], y[n]) for n in names), len(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", type=int)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--stop", default="")
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--old-form", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    t_stop = time.time() + 12 * 3600
    if a.stop:
        h = time.mktime(time.strptime(time.strftime("%Y-%m-%d ") + a.stop, "%Y-%m-%d %H:%M"))
        t_stop = h if h > time.time() else h + 86400
    meta = json.loads((WORLD / "world.json").read_text(encoding="utf-8"))
    day = meta["days"][-1]
    clock, n = meta["clock"], day["rectangles"]["rectangles"]
    gen = json.loads((CUT / "store" / "store.json").read_text(encoding="utf-8"))["generations"][-1]["gen"]
    r = np.load(WORLD / "rects.npy", mmap_mode="r")[-n:]
    order = list(dict.fromkeys(r[:, 0].astype(int).tolist()))
    rects = {k: np.array(r[r[:, 0] == k][:, 1:]) for k in order}
    plan = json.loads((WORLD / "plan.json").read_text(encoding="utf-8"))
    z = np.load(WORLD / "place-bboxes.npz", allow_pickle=True)
    boxes = T2.PartBoxes(z["ids"], z["bbox"], plan.get("cityParts") or [])
    cells, secs, gs, dirs = T2.plan_cells(plan), {}, {}, {}
    for name, inline in (("files", False), ("inline", True)):
        t = time.time()
        cf, dirs[name], st = T2.write_engine_files(rects, cells, WORLD, OUT / name, MAIN, boxes, inline=inline)
        secs[name] = round(time.time() - t, 1)
        gs[name] = dict(WD.rect_groups(cf, OUT / name / "groups"))
        log(f"{name}: written in {secs[name]} s; {cf.stat().st_size / 1e6:.0f} MB of cities.json; {st}")
    assert list(gs["files"]) == list(gs["inline"])
    ids = list(gs["files"])[:: max(1, len(gs["files"]) // a.groups) if a.groups else 1]
    if a.only:
        ids = [g for g in a.only.split(",") if g in gs["files"]]
    log(f"{len(ids)} of {len(gs['files'])} groups; generation {gen} at {clock}")
    engines = {"files": MAIN / BIN, "inline": MAIN / BIN if a.control else ROOT / BIN}
    if a.control:
        gs["inline"], dirs["inline"] = gs["files"], dirs["files"]
        log("CONTROL: both sides are the live engine on the files")
    if a.old_form:
        gs["inline"], dirs["inline"] = gs["files"], dirs["files"]
        log("OLD FORM: the live engine and this checkout's on the same files")
    total = {"files": 0.0, "inline": 0.0}
    bad, done = [], 0

    def one(i, gid, pbf):
        nonlocal done
        got, sec = {}, {}
        for side in (("files", "inline") if i % 2 else ("inline", "files")):
            out = OUT / "runs" / gid / side
            key = f"t2/groups/{gid}/new"
            gb = engine_room.heap_for(WORLD, clock, key, 8)
            t = time.time()

            def run(heap, on_start, more):
                return S.engine(pbf, out, clock, gs[side][gid], "UTC", None, area_pass=True, heap_gb=heap, base=MAIN,
                                extra_opts=" ".join(o for o in (f"-Dopenquests.areaPaddingM={WD.RING_M:.0f}", more) if o),
                                parts=dirs[side], parts_cache=P.parts_cache(WORLD), exe=engines[side], on_start=on_start)

            engine_room.in_room(run, out, key, gb, 8, cwd=MAIN)
            sec[side] = round(time.time() - t, 1)
            got[side] = outputs(out)
            txt = (out / "engine.log").read_text(encoding="utf-8", errors="replace")
            m = re.search(r"timing: startup: (.*)", txt)
            sec[side + " startup"] = m.group(1) if m else ""
            sec[side + " heap MB"] = max((int(x) for x in re.findall(r"peak heap \(sum of pool peaks\) (\d+) MB", txt)), default=None)
        d = differing(got["files"], got["inline"])
        equal, rows = same_rows(*(OUT / "runs" / gid / s / "state.bin" for s in ("files", "inline")))
        snap = [x for x in d if x.startswith("out/") and not x.endswith((":runSeconds", ":engineCommit"))]
        with lock:
            done += 1
            for s in total:
                total[s] += sec[s]
            with open(OUT / "result.jsonl", "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps({"group": gid, "rows": rows, "rowsEqual": equal, "snapshotDiffers": snap, "rawDiffers": d, "control": a.control, "oldForm": a.old_form, "files": len(got["files"]), **sec}) + "\n")
            if not equal or snap:
                bad.append(gid)
        log(f"{gid}: files {sec['files']} s, inline {sec['inline']} s; heap MB {sec['files heap MB']} / {sec['inline heap MB']}; {rows:,} rows, equal {equal}; snapshot differs {snap[:5]}; {done} done")
        shutil.rmtree(OUT / "runs" / gid, ignore_errors=True)
        pbf.unlink()

    with ThreadPoolExecutor(a.workers) as ex:
        futs = []
        for i, gid in enumerate(ids):
            while sum(not f.done() for f in futs) > a.workers:
                time.sleep(1)
            if (CUT / "RUNNING").exists() or time.time() > t_stop or shutil.disk_usage(OUT).free < 120 * 2**30:
                log("stopped before its end: the loop runs, the time is up or the disk is short")
                break
            pbf = OUT / "pbf" / f"{gid}.osm.pbf"
            pbf.parent.mkdir(exist_ok=True)
            subprocess.run([str(TS), "read", "--store", str(CUT / "store"), "--gen", str(gen), "--cities",
                            str(gs["inline"][gid]), "--base", str(MAIN), "--ring", f"{WD.RING_M:.0f}", "--out", str(pbf),
                            "--stamp", clock, "--blobs", "zlib1"], check=True, capture_output=True)
            futs.append(ex.submit(one, i, gid, pbf))
        for f in futs:
            f.result()
    log(f"END: {done} groups; rows or snapshot differ in {bad}; written {secs}; engines' seconds summed "
        f"{ {k: round(v) for k, v in total.items()} }")


if __name__ == "__main__":
    try:
        main()
    except BaseException:
        log("FAILED\n" + traceback.format_exc())
        raise
