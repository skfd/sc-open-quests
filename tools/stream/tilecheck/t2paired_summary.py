"""Speed stage 2b: the proofs' results in one file (.scratch/t2p/results.json; the 2026-12-03 run's is kept in main's
.scratch/speed/t2-paired/): the engine's equality and timings (results-engine.json), the launcher's
comparisons (runs-launcher/compare-*.json), its runs' seconds (runs-launcher/*/run.json), the jobs files the paired
runs wrote (every line's map data, clock and folders name one side), and each engine's peak heap both ways."""
import json
import statistics
from pathlib import Path

WT = Path(__file__).resolve().parents[3]   # the checkout this file is in: its engine build, its tools
HERE = WT / ".scratch/t2p"                 # what the proof writes: map data, runs, results
RUNS = HERE / "runs-launcher"
CLOCK = {"old": "2026-11-09T00:00:00Z", "new": "2026-11-10T00:00:00Z"}
out = {"written": "2026-12-03", "branch": "speed-t2-paired"}

e = json.loads((HERE / "results-engine.json").read_text(encoding="utf-8"))
checks = [c for g in e["equal"].values() for c in g["checks"]]
out["engine equality"] = {
    "groups": len(e["equal"]), "checks": len(checks), "equal": sum(c["equal"] for c in checks),
    "not equal": [f"{g}: {c['what']} side {c['side']}: {c['differs']}" for g, v in e["equal"].items()
                  for c in v["checks"] if not c["equal"]],
    "records": sum(s["records"] for g in e["equal"].values() for s in g["sides"].values()),
    "groups where a, b and c are not all the same rows (the clock)": sum(g["distinct sides"] > 1 for g in e["equal"].values()),
    "groups where c's rows are b's (the ring changes nothing within)": sum(
        g["sides"]["b"]["rows"] == g["sides"]["c"]["rows"] for g in e["equal"].values())}
m = e.get("mutated", {})
checks = [c for g in m.values() for c in g["checks"]]
out["engine equality, the map data changed under the same ids"] = {
    "groups": len(m), "checks": len(checks), "equal": sum(c["equal"] for c in checks),
    "not equal": [f"{g}: {c['what']} side {c['side']}: {c['differs']}" for g, v in m.items() for c in v["checks"]
                  if not c["equal"]],
    "groups where v's rows are neither a's nor b's": sum(g["v's rows are not b's"] and g["v's rows are not a's"]
                                                         for g in m.values()),
    "records, b and v": [sum(g["sides"][s]["records"] for g in m.values()) for s in "bv"],
    "changed": {k: sum(g["changed"][k] for g in m.values()) for k in next(iter(m.values()))["changed"]} if m else {}}
t = {}
for g, rounds in e["timing"].items():
    two = [r["two launches"] for r in rounds]
    one = [r["one launch"] for r in rounds]
    t[g] = {"rounds": len(rounds),
            "two launches wall s": [r["wall s"] for r in two], "one launch wall s": [r["wall s"] for r in one],
            "two launches cpu s": [r["cpu s"] for r in two], "one launch cpu s": [r["cpu s"] for r in one],
            "wall saved s (per round)": [round(a["wall s"] - b["wall s"], 2) for a, b in zip(two, one)],
            "cpu saved s (per round)": [round(a["cpu s"] - b["cpu s"], 1) for a, b in zip(two, one)],
            "second job total s against its own launch's": [[r["one launch"]["b"]["total s"], r["two launches"]["b"]["total s"]]
                                                           for r in rounds],
            "peak heap MB, one launch a b against two": [[r["one launch"]["a"]["heap MB"], r["one launch"]["b"]["heap MB"],
                                                         r["two launches"]["a"]["heap MB"], r["two launches"]["b"]["heap MB"]]
                                                        for r in rounds]}
out["engine timing"] = t

cmp_ = {}
for f in sorted(RUNS.glob("compare-*.json")):
    c = json.loads(f.read_text(encoding="utf-8"))
    cmp_[f"{c['a']} against {c['b']}"] = {k: c[k] for k in c if k not in ("a", "b")}
out["launcher equality"] = cmp_

files = lines = bad = 0
for f in sorted(RUNS.glob("on-*/work/t2/groups/*/pair.jobs.tsv")):
    files += 1
    rows = [x.split("\t") for x in f.read_text(encoding="utf-8").splitlines() if x]
    bad += len(rows) != 2
    for side, r in zip(("old", "new"), rows):
        lines += 1
        a = {r[i]: r[i + 1] for i in range(1, len(r) - 1, 2)}
        g = f.parent
        bad += not (r[0] == "count" and Path(a["--pbf"]) == g / f"{side}.osm.pbf" and a["--today"] == CLOCK[side]
                    and Path(a["--out"]) == g / side / "out" and Path(a["--dump-state"]) == g / side / "state.bin"
                    and Path(a["--log"]) == g / side / "engine.log" and Path(a["--done"]) == g / side / "job.json"
                    and Path(a["--cities"]) == g / "cities.json")
out["launcher jobs files: each line's map data, clock, folder, dump, log and done file one side's, D-1 first"] = {
    "files": files, "lines": lines, "wrong": bad}

runs, heap = {}, {}
for d in sorted(RUNS.iterdir()):
    f = d / "run.json"
    if not f.exists():
        continue
    r = json.loads(f.read_text(encoding="utf-8"))
    es = r["engines"].values()
    runs[d.name] = {"sized": r.get("sized"), "changed": r.get("changed"), "wall s": r["wall s"], "reads s": r["reads s"],
                    "rows": r["rows"],
                    "engines' total s": round(sum(v["total s"] for v in es), 1),
                    "engines' startup s": round(sum(v["startup s"] or 0 for v in es), 1),
                    "engines' cpu s": round(sum(v["cpu s"] or 0 for v in es), 1),
                    "max heap MB": max(v["heap MB"] for v in es),
                    "given MB": sorted({v["given MB"] for v in es}),
                    "map data at most MB": r["pbf peak MB"], "in files": r["pbf peak files"],
                    "room": [x for x in r["lines"] if x.startswith("engine room: tier 2")]}
    if r.get("sized") and not r.get("changed") and d.name.startswith(("off-", "on-")):
        for k, v in r["engines"].items():
            heap.setdefault(k, {}).setdefault(r["mode"], []).append(v["heap MB"])
out["launcher runs"] = runs
pairs = {}
for n in sorted({k.split("-")[1] for k in runs if k.startswith(("off-", "on-"))}):
    if f"off-{n}" in runs and f"on-{n}" in runs:
        a, b = runs[f"off-{n}"], runs[f"on-{n}"]
        pairs[n] = {k: [a[k], b[k], round(a[k] - b[k], 1), f"{100 * (a[k] - b[k]) / a[k]:.1f} %"]
                    for k in ("wall s", "reads s", "engines' total s", "engines' startup s", "engines' cpu s")}
out["launcher rounds: off, on, saved, share"] = pairs
timed = [p for n, p in pairs.items() if runs[f"off-{n}"]["sized"] and not runs[f"off-{n}"]["changed"]]
if timed:
    out["launcher sized rounds: saved, median (least to most)"] = {
        k: [round(statistics.median(p[k][2] for p in timed), 1), min(p[k][2] for p in timed), max(p[k][2] for p in timed)]
        for k in ("wall s", "engines' total s", "engines' startup s", "engines' cpu s")}
hp = {}
for side in ("old", "new"):   # a paired launch's second job against a launch of its own: does its peak grow?
    xs = sorted((max(v["on"]) / max(v["off"]), k, max(v["off"]), max(v["on"])) for k, v in heap.items()
                if k.endswith("/" + side) and "on" in v and "off" in v)
    if xs:
        hp[side] = {"engines": len(xs), "paired peak over the two phases' (each the highest of the sized rounds): least":
                    round(xs[0][0], 2), "median": round(xs[len(xs) // 2][0], 2), "most": round(xs[-1][0], 2),
                    "the most's": {"key": xs[-1][1], "two phases MB": xs[-1][2], "paired MB": xs[-1][3]},
                    "highest peak MB, two phases": max(x[2] for x in xs), "highest peak MB, paired": max(x[3] for x in xs)}
out["launcher peak heap per engine"] = hp
(HERE / "results.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
print(json.dumps({k: v for k, v in out.items() if k not in ("launcher runs", "engine timing")}, indent=1))
