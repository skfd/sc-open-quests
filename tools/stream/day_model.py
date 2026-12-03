"""The kept days measured: what a step costs whatever the day's change, which step ran long, how busy the cores were
in each step, whether the power-throttling opt-out helped, and where the publish spends its time.

Why (design/topics/speed-after-release-1-the-build-plan.md, stage 0): a change to the day is to be judged against a
model of the day, not against another day (days ran 6,201 to 8,675 s in one week), and "55 times its median" should be
said by a tool. Reads only: W/days/<D>/{steps,day,engines,qos}.json and cores.csv, logs/planet-store.log and
logs/site.log. Nothing here is imported by the loop.

    python tools/stream/day_model.py model     each step's seconds as a line against the day's size (Theil-Sen)
    python tools/stream/day_model.py limits [--day D]   median + 3 robust spreads per step; what lies beyond
    python tools/stream/day_model.py cores     cores.csv cut at the steps' times (the loop's log has the times)
    python tools/stream/day_model.py qos       the power-throttling trial, paired per engine key
    python tools/stream/day_model.py publish   the publish's own split, from logs/site.log

Each takes --json, --world W (repeatable; by default every world-*/days beside the world of data/world.json, an older
world first: a file is taken from the first world that has it), --since D and --until D. A day with no steps.json
or with `resumes` in it was stopped and resumed: it is left out of every fit and limit, and named.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import re
import statistics
import sys
from pathlib import Path

import numpy as np

import day_metrics as dm

ROOT = dm.ROOT
SINCE = "2026-11-14"      # the first day with an engines.json; the steps.json of 11-02..11-13 are of a replay
K, SIGMA = 3.0, 1.4826    # a limit is the median + K robust standard deviations (SIGMA x MAD)
FLOOR_S = 30.0            # and at least this far over the median: a step of 1-3 s has no spread to speak of
MIN_N = 5                 # under this many days a line is not fitted
CLEARLY = 0.75            # a line is kept when its median |residual| is under this share of the plain spread
BOOT, SEED = 2000, 1
CLEAR_TIMES = 2.0         # qos: the pairs of days across the arms must differ this many times what pairs inside one do
ROOM = re.compile(r"^engine room: (tier 1|tier 2 old|tier 2 new|notes): most ")
GROUP = re.compile(r"^tier 2 (old|new): group (f\d+) \(([\d,.]+) MB\) engine")
SITE = re.compile(r"^\[(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)[^\]]*\] (.*)$")
INNER = re.compile(r"^\[world\] \[(\d\d:\d\d:\d\d)\] (.*)$")
T = dt.datetime.fromisoformat


# --- the kept days ---------------------------------------------------------------------------------------------------

def default_worlds() -> list[Path]:
    """every world folder beside the current one that keeps days, the current one last"""
    cur = dm.WORLD
    return sorted(p.parent for p in cur.parent.glob("world-*/days") if p.parent != cur) + [cur]


def day_file(worlds: list[Path], day: str, name: str) -> Path | None:
    for w in worlds:
        f = w / "days" / day / name
        if f.is_file():
            return f
    return None


def _json(f: Path | None):
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f else None
    except (OSError, ValueError):
        return None


def sizes(day: dict | None, engines: dict | None) -> dict[str, float]:
    """the day's size, each way it can be said"""
    out = {}
    if day:
        if "changedKeys" in day:
            out["M changed keys"] = day["changedKeys"] / 1e6
        r = day.get("rectangles") or {}
        if "rectangles" in r:
            out["k rectangles"] = r["rectangles"] / 1e3
        if "rectKm2" in r:
            out["k km2"] = r["rectKm2"] / 1e3
    reads = (engines or {}).get("reads") or {}
    if reads:
        out["k tiles read"] = sum(v.get("tiles", 0) for v in reads.values()) / 1e3
        out["GB of PBF read"] = sum(v.get("pbfBytes", 0) for v in reads.values()) / 1e9
    return out


def values(rec: dict) -> dict[str, float]:
    """every timed thing of a day by one name: the loop's steps, the gate, what no step holds, prepare's and
    finish's own parts, and the wall"""
    out = {k: float(v["s"]) for k, v in rec.get("steps", {}).items()}
    if rec.get("gate"):
        out["gate"] = float(sum(rec["gate"].values()))
    if "unaccounted s" in rec:
        out["in no step"] = float(rec["unaccounted s"])
    mine = set(rec.get("prepare") or {})
    for k, v in (rec.get("finish") or {}).items():       # finish's record carries prepare's parts too
        out[("prepare: " if k in mine else "finish: ") + k] = float(v)
    if "wall s" in rec:
        out["wall"] = float(rec["wall s"])
    return out


def top_level(rec: dict) -> list[str]:
    """the names that add up to the wall"""
    return [k for k in values(rec) if ": " not in k and k != "wall"]


def read_days(worlds: list[Path], since: str | None = SINCE, until: str | None = None, engines: bool = False) -> list[dict]:
    names = sorted({d.name for w in worlds if (w / "days").is_dir() for d in (w / "days").iterdir()
                    if d.is_dir() and re.fullmatch(r"\d{4}-\d\d-\d\d", d.name)})
    out = []
    for d in names:
        if (since and d < since) or (until and d > until):
            continue
        rec, e = _json(day_file(worlds, d, dm.STEPS)), _json(day_file(worlds, d, dm.NAME))
        day = {"day": d, "steps": rec, "sizes": sizes(_json(day_file(worlds, d, "day.json")), e),
               "qos": _json(day_file(worlds, d, "qos.json")), "cores": day_file(worlds, d, "cores.csv"),
               "left out": "" if rec and not rec.get("resumes") else
               (f"resumed {rec['resumes']} times" if rec else f"no {dm.STEPS} (a resumed or unfinished day)")}
        if engines:
            day["engines"] = e
        out.append(day)
    return out


def kept(days: list[dict]) -> list[dict]:
    return [d for d in days if not d["left out"]]


def mad(v) -> tuple[float, float]:
    """(median, median absolute deviation)"""
    med = statistics.median(v)
    return med, statistics.median(abs(x - med) for x in v)


# --- model: a robust line per step -------------------------------------------------------------------------------------

def theil_sen(x, y) -> dict:
    """the median of the slopes between every two points, the intercept as the median of what is left; `low` and
    `high` are the intercepts for the quartiles of those slopes (the intercept is read far outside the days' range)"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    i, j = np.triu_indices(len(x), 1)
    dx = x[j] - x[i]
    s = (y[j] - y[i])[dx != 0] / dx[dx != 0]
    if not len(s):
        return {"slope": 0.0, "intercept": float(np.median(y)), "low": float(np.median(y)), "high": float(np.median(y))}
    q25, slope, q75 = np.percentile(s, [25, 50, 75])
    at = lambda k: float(np.median(y - k * x))  # noqa: E731
    return {"slope": float(slope), "intercept": at(slope), "low": at(q75), "high": at(q25)}


def fit(ys: dict[str, float], xs: dict[str, dict[str, float]]) -> dict:
    """one step over its days: the size measure whose line leaves the smallest median |residual|, and whether that
    line says anything the median does not. `fixed` is the cost that does not follow the change, as far as these
    days can tell: the intercept of a line that holds, the whole median when none does."""
    days = sorted(ys)
    y = [ys[d] for d in days]
    med, spread = mad(y)
    out = {"n": len(y), "median s": med, "mad s": spread, "measure": None, "fixed s": med, "why": "",
           "residuals": {d: round(ys[d] - med, 1) for d in days}}
    if len(y) < MIN_N:
        out["why"] = f"n < {MIN_N}: no line fitted"
        return out
    best = None
    for m in sorted({k for d in days for k in xs.get(d, {})}):
        if any(m not in xs.get(d, {}) for d in days):
            continue
        x = [xs[d][m] for d in days]
        f = theil_sen(x, y)
        res = [b - f["intercept"] - f["slope"] * a for a, b in zip(x, y)]
        f.update(measure=m, mar=statistics.median(abs(r) for r in res), res=res)
        if best is None or f["mar"] < best["mar"]:
            best = f
    if best is None:
        out["why"] = "no size measure on every one of its days"
    elif best["slope"] <= 0:
        out["why"] = f"follows no size measure (the best line, on {best['measure']}, falls as the day grows)"
    elif best["mar"] > CLEARLY * spread:
        out["why"] = (f"follows no size measure (the best line, on {best['measure']}, leaves {best['mar']:,.0f} s; "
                      f"the plain median leaves {spread:,.0f} s)")
    elif best["mar"] >= 0.5 * med:
        out["why"] = f"its residuals ({best['mar']:,.0f} s) are as large as its values"
    else:
        out.update(measure=best["measure"], slope=best["slope"], intercept=best["intercept"],
                   low=best["low"], high=best["high"], mar=best["mar"],
                   residuals={d: round(r, 1) for d, r in zip(days, best["res"])})
        out["fixed s"] = min(max(best["intercept"], 0.0), med)
        if best["intercept"] < 0:
            out["why"] = "intercept below zero, counted as 0"
    return out


def model(days: list[dict]) -> dict:
    use = kept(days)
    xs = {d["day"]: d["sizes"] for d in use}
    names: dict[str, float] = {}
    for d in use:
        for k, v in values(d["steps"]).items():
            names[k] = max(names.get(k, 0.0), v)
    steps = {k: fit({d["day"]: values(d["steps"])[k] for d in use if k in values(d["steps"])}, xs)
             for k in sorted(names, key=lambda k: (k != "wall", -names[k]))}
    tops = sorted({k for d in use for k in top_level(d["steps"])})
    # the finest split that still adds up to the wall: the loop's steps, with finish and prepare as their own parts
    leaves = [k for k in tops if k not in ("world finish", "world prepare")] + [
        k for k in steps if (k.startswith("finish: ") and k.count(": ") == 1) or k.startswith("prepare: ")]
    res = {"days": {d["day"]: {"ran": (d["steps"].get("started") or "")[:10], **d["sizes"]} for d in use},
           "left out": {d["day"]: d["left out"] for d in days if d["left out"]}, "steps": steps, "totals": {}}
    if use:
        wall = steps["wall"]["median s"]
        low, mid, high = (sum(span(steps[k])[i] for k in leaves) for i in range(3))
        res["totals"] = {"fixed s": round(mid, 1), "low": round(low, 1), "high": round(high, 1), "median wall s": wall,
                         "share": round(mid / wall, 3) if wall else None,
                         "of it from steps with no line": round(sum(steps[k]["fixed s"] for k in leaves if not steps[k]["measure"]), 1),
                         "the wall's own line": [round(v, 1) for v in span(steps["wall"])]}
    return res


def span(s: dict) -> tuple[float, float, float]:
    """a step's fixed cost as (low, middle, high), each held between 0 and its median; one number when no line holds"""
    if not s["measure"]:
        return (s["fixed s"],) * 3
    lo, hi = sorted(min(max(s[k], 0.0), s["median s"]) for k in ("low", "high"))
    return min(lo, s["fixed s"]), s["fixed s"], max(hi, s["fixed s"])


def print_model(r: dict) -> None:
    n = len(r["days"])
    print(f"{n} days fitted; left out: " + ("; ".join(f"{d} ({w})" for d, w in r["left out"].items()) or "none"))
    off = [d for d, v in r["days"].items() if v["ran"] and v["ran"] != d]
    if off:
        print(f"  {len(off)} of them ran on a later date, catching up (other engines at once, other load): " + ", ".join(d[5:] for d in off))
    for d, v in r["days"].items():
        print(f"  {d}  " + "  ".join(f"{v[k]:,.1f} {k}" for k in v if k != "ran"))
    print(f"a line is kept when n >= {MIN_N}, it rises, and its median |residual| is under {CLEARLY:.0%} of the spread "
          f"about the median; the best of five measures is chosen on the same {n} days, so a kept line is a reading, "
          "not a proof. The intercept is read at a day of size zero, far outside the days' range: its bracket (from "
          "the quartiles of the pairwise slopes) is the honest width.")
    print()
    print(f"{'step':34} {'n':>2} {'median':>7} {'fixed s':>8} {'bracket':>15} {'share':>6}  {'per unit':>9}  measure / why not")
    for k, s in r["steps"].items():
        if s["measure"]:
            how = f"{s['slope']:>9,.1f}  {s['measure']} (leaves {s['mar']:,.0f} s)" + (f"; {s['why']}" if s["why"] else "")
            br = f"{s['low']:,.0f}..{s['high']:,.0f}"
        else:
            how, br = f"{'':>9}  {s['why']}", ""
        share = f"{s['fixed s'] / s['median s']:.0%}" if s["median s"] else ""
        print(f"{k[:34]:34} {s['n']:>2} {s['median s']:>7,.0f} {s['fixed s']:>8,.0f} {br:>15} {share:>6}  {how}")
        print("      residuals: " + " ".join(f"{d[5:]} {v:+,.0f}" for d, v in s["residuals"].items()))
    t = r["totals"]
    if t:
        w = t["the wall's own line"]
        print()
        print(f"totals: the fixed cost of the loop's steps (finish and prepare by their parts), summed, is {t['fixed s']:,.0f} s "
              f"of a median wall of {t['median wall s']:,.0f} s ({t['share']:.0%}), anywhere from {t['low']:,.0f} to "
              f"{t['high']:,.0f} s by the brackets; {t['of it from steps with no line']:,.0f} s of it is from steps with no "
              "line, counted whole.")
        print(f"        the wall's own line puts it at {w[1]:,.0f} s ({w[0]:,.0f} to {w[2]:,.0f}).")
        if t["high"] - t["low"] > 0.5 * t["median wall s"] or not (t["low"] <= w[2] and w[0] <= t["high"]) or n < 2 * MIN_N:
            print(f"        n = {n}, and the two do not agree or are wide: these days do not yet split the wall into a "
                  "fixed part and a part that follows the change. Days run one way (--since) are too few.")


# --- limits: what ran long -------------------------------------------------------------------------------------------

def limits(days: list[dict], day: str | None = None, k: float = K, floor: float = FLOOR_S) -> dict:
    """per step the median and the limit (median + k x 1.4826 x MAD, at least `floor` s over the median) of the kept
    days; with `day`, of the kept days before it, and only that day is checked"""
    use = kept(days)
    vals = {d["day"]: values(d["steps"]) for d in use}
    basis = [d for d in vals if day is None or d < day]
    check = list(vals) if day is None else [day]
    if day is not None and day not in vals:
        rec = next((d["steps"] for d in days if d["day"] == day and d["steps"]), None)
        if rec:
            vals[day] = values(rec)        # a resumed day can be asked about; it is never part of a limit
    rows, beyond = {}, []
    for name in sorted({n for d in basis for n in vals[d]}):
        v = [vals[d][name] for d in basis if name in vals[d]]
        if len(v) < 3:
            continue
        med, spread = mad(v)
        lim = med + max(k * SIGMA * spread, floor)
        rows[name] = {"n": len(v), "median s": med, "mad s": spread, "limit s": round(lim, 1)}
        for d in check:
            s = vals.get(d, {}).get(name)
            if s is not None and s > lim:
                beyond.append({"day": d, "step": name, "s": s, "limit s": round(lim, 1), "median s": med,
                               "times": round(s / med, 1) if med else None})
    beyond.sort(key=lambda b: (b["day"], -(b["s"] - b["limit s"])))
    return {"basis": basis, "checked": check, "left out": {d["day"]: d["left out"] for d in days if d["left out"]},
            "limits": rows, "beyond": beyond}


def print_limits(r: dict) -> None:
    print(f"limits from {len(r['basis'])} days ({r['basis'][0] if r['basis'] else '-'} to {r['basis'][-1] if r['basis'] else '-'}): "
          f"median + {K:g} x {SIGMA} x MAD, and at least {FLOOR_S:g} s over the median; needs 3 days")
    print("left out: " + ("; ".join(f"{d} ({w})" for d, w in r["left out"].items()) or "none"))
    print(f"{'step':34} {'n':>2} {'median':>8} {'MAD':>7} {'limit':>8}")
    for k, v in sorted(r["limits"].items(), key=lambda kv: -kv[1]["median s"]):
        print(f"{k[:34]:34} {v['n']:>2} {v['median s']:>8,.0f} {v['mad s']:>7,.0f} {v['limit s']:>8,.0f}")
    print()
    print(f"beyond its limit ({len(r['beyond'])}), of the days checked ({', '.join(d[5:] for d in r['checked'])}):")
    for b in r["beyond"]:
        times = f"{b['times']:g} times its median" if b["times"] else "its median is 0"
        print(f"  {b['day']}  {b['step'][:34]:34} {b['s']:>8,.0f} s  limit {b['limit s']:>7,.0f}  {times} ({b['median s']:,.0f} s)")


# --- cores: cores.csv cut at the steps' times ------------------------------------------------------------------------

def log_lines(path: Path) -> list[str]:
    with open(path, encoding="utf-8", errors="replace") as f:
        return [l.rstrip("\r\n") for l in f]


def block(lines: list[str], day: str) -> list[str]:
    """the lines of `day`'s last run in the loop's log, cut as day_metrics.day_steps cuts them"""
    starts = [i for i, l in enumerate(lines) if f"] == day {day}: diff " in l] or \
             [i for i, l in enumerate(lines) if f"] == day {day}: " in l][:1]
    out = []
    for l in lines[starts[-1]:] if starts else []:
        m = dm.STAMP.match(l)
        if m and m[2].startswith("== day ") and not m[2].startswith(f"== day {day}"):
            break
        out.append(l)
        if m and m[2].startswith(f"== day {day} done"):
            break
    return out


def windows(lines: list[str], finish_parts: dict | None = None) -> dict[str, list[tuple]]:
    """name -> [(from, to)] off a day's lines. The log stamps a step at its end, so a step runs from its stamp less
    its seconds. Tier 2 is cut at its `tilestore read:` lines and the engine room's closing line of each side.
    Finish's other parts have no stamp: with `finish_parts` (name -> seconds, in the order run) they are laid end to
    end from the finish's start and named with a `~`, a reckoning that drifts by some seconds."""
    w: dict[str, list[tuple]] = {}
    sec = lambda s: dt.timedelta(seconds=float(s))  # noqa: E731
    add = lambda name, a, b: w.setdefault(name, []).append((a, b))  # noqa: E731
    reads, ends, first, last, finish = [], {}, None, None, None
    for l in lines:
        m = dm.STAMP.match(l)
        if not m:
            continue
        t, body = T(m[1]), m[2]
        first, last = first or t, t
        if (x := dm.EXIT.match(body)):
            add(dm.step_name(x[1]), t - sec(x[3]), t)
        elif (x := dm.WORLD_STEP.match(body)):
            add(f"world {x[1]}", t - sec(x[2]), t)
            if x[1] == "finish":
                finish = t - sec(x[2])
        elif (x := dm.GATE.match(body)):
            add("gate", t - sec(x[2]), t)
        elif (x := dm.READ.match(body)):
            reads.append((t - sec(x[1]), t))
        elif (x := ROOM.match(body)):
            ends[x[1]] = t
    if first is None:
        return w
    add("the day", first, last)
    old_end, new_end = ends.get("tier 2 old"), ends.get("tier 2 new")
    sides = {"old": [r for r in reads if old_end and r[1] <= old_end],
             "new": [r for r in reads if old_end and new_end and r[0] >= old_end and r[1] <= new_end]}
    if sides["old"] and sides["new"]:
        add("before tier 2", first, sides["old"][0][0])
        for side, end in (("old", old_end), ("new", new_end)):
            a, b = sides[side][0][0], sides[side][-1][1]
            add(f"tier 2 {side}", a, end)
            add(f"tier 2 {side}: reads going", a, b)
            add(f"tier 2 {side}: engines only", b, end)
        add("tier 2, both sides", sides["old"][0][0], new_end)
        add("after tier 2", new_end, last)
    t = finish
    for name, s in (finish_parts or {}).items() if finish else ():
        if name not in ("tier 2 reads", "tier 2 engine"):   # they run through each other: cut above
            add(f"~ {name}", t, t + sec(s))
        t += sec(s)
    return w


def read_cores(path: Path) -> list[tuple]:
    """(time, fast %, slow %) per sample; a sample is the load of the 15 s before its time"""
    out = []
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            try:
                out.append((T(row["time"]), float(row["fast %"]), float(row["slow %"])))
            except (KeyError, ValueError):
                continue
    return out


def cut_cores(rows: list[tuple], w: dict[str, list[tuple]]) -> list[dict]:
    """per window the samples that fall in it and their mean load, in the order the windows begin"""
    out = []
    if rows and "the day" in w and rows[0][0] < w["the day"][0][0]:
        w = {"before the day's first line": [(rows[0][0] - dt.timedelta(seconds=1), w["the day"][0][0])], **w}
    for name, spans in sorted(w.items(), key=lambda kv: (kv[1][0][0], -(kv[1][-1][1] - kv[1][0][0]).total_seconds())):
        mine = [r for r in rows if any(a < r[0] <= b for a, b in spans)]
        out.append({"window": name, "from": spans[0][0].isoformat(), "to": spans[-1][1].isoformat(),
                    "s": round(sum((b - a).total_seconds() for a, b in spans)), "samples": len(mine),
                    "fast %": round(sum(r[1] for r in mine) / len(mine), 1) if mine else None,
                    "slow %": round(sum(r[2] for r in mine) / len(mine), 1) if mine else None})
    return out


def finish_parts(rec: dict | None) -> dict:
    """finish's parts that follow one another: not prepare's, not a part of a part"""
    mine = set((rec or {}).get("prepare") or {})
    return {k: v for k, v in ((rec or {}).get("finish") or {}).items() if k not in mine and ": " not in k}


def cores(days: list[dict], lines: list[str]) -> dict:
    out = {}
    for d in days:
        if not d["cores"]:
            continue
        w = windows(block(lines, d["day"]), finish_parts(d["steps"]))
        out[d["day"]] = {"mode": (d["qos"] or {}).get("mode"), "left out": d["left out"],
                         "windows": cut_cores(read_cores(d["cores"]), w)}
    return out


def print_cores(r: dict) -> None:
    print("mean busy % of the fast cores (logical 0-7) and the slow ones, a sample every 15 s; `~` windows are reckoned "
          "from the parts' seconds laid end to end, not stamped")
    for day, v in r.items():
        print()
        print(f"{day}  qos {v['mode']}" + (f"  ({v['left out']}: its windows are of the last run only)" if v["left out"] else ""))
        print(f"  {'window':32} {'from':>8} {'to':>8} {'s':>6} {'n':>4} {'fast %':>6} {'slow %':>6}")
        for x in v["windows"]:
            f, s = (f"{x['fast %']:.1f}", f"{x['slow %']:.1f}") if x["samples"] else ("-", "-")
            print(f"  {x['window'][:32]:32} {x['from'][11:19]:>8} {x['to'][11:19]:>8} {x['s']:>6,} {x['samples']:>4} {f:>6} {s:>6}")


# --- qos: the power-throttling trial -----------------------------------------------------------------------------------

def group_mb(lines: list[str]) -> dict[str, float]:
    """engine key -> the MB of map data its tier 2 group was given, off the loop's `tier 2 old: group f0 (79 MB)` lines"""
    out = {}
    for l in lines:
        m = dm.STAMP.match(l)
        x = GROUP.match(m[2]) if m else None
        if x:
            out[f"t2/groups/{x[2]}/{x[1]}"] = float(x[3].replace(",", ""))
    return out


def boot(v, seed: int = SEED) -> dict:
    """the median of `v` (log-ratios) as a ratio, with a bootstrap 95% interval over its items"""
    v = np.asarray(v, float)
    if not len(v):
        return {"n": 0}
    rng = np.random.default_rng(seed)
    meds = np.median(v[rng.integers(0, len(v), (BOOT, len(v)))], axis=1)
    lo, hi = np.percentile(meds, [2.5, 97.5])
    return {"n": int(len(v)), "ratio": round(math.exp(float(np.median(v))), 4),
            "low": round(math.exp(float(lo)), 4), "high": round(math.exp(float(hi)), 4)}


def qos(days: list[dict], mbs: dict[str, dict[str, float]]) -> dict:
    """high over default. Per engine key present on every trial day: the log of its CPU seconds and of its total
    seconds, per MB of map data where the log gives it (tier 2), plain otherwise (tier 1 and the note runs read the
    same plan file every day; engines.json keeps no size for them). The verdict compares the pairs of days across
    the arms with the pairs inside an arm: the keys of a day share that day, so the interval over keys is not the
    trial's uncertainty."""
    trial = [d for d in days if (d["qos"] or {}).get("mode") in ("high", "default") and d.get("engines")]
    arm = {d["day"]: d["qos"]["mode"] for d in trial}
    logs: dict[str, dict[str, dict[str, dict[str, float]]]] = {}    # phase -> metric -> day -> key -> log value
    sized = {}
    for d in trial:
        mb = mbs.get(d["day"], {})
        for key, e in d["engines"]["engines"].items():
            ph = dm.phase_of(key)
            size = mb.get(key) if ph.startswith("t2") else 1.0
            sized[ph] = "per MB of map data" if ph.startswith("t2") else "plain (no size kept)"
            for metric, v in (("cpu s", e.get("cpu s")), ("total s", e.get("total s"))):
                if v and size and v > 0 and size > 0:
                    logs.setdefault(ph, {}).setdefault(metric, {}).setdefault(d["day"], {})[key] = math.log(v / size)
    hi, lo = [d for d in arm if arm[d] == "high"], [d for d in arm if arm[d] == "default"]
    res = {"days": {d["day"]: {"mode": arm[d["day"]], "fast % mean": d["qos"].get("fast % mean"),
                               "slow % mean": d["qos"].get("slow % mean"), "wall s": (d["steps"] or {}).get("wall s"),
                               "left out": d["left out"]} for d in trial},
           "phases": {}, "steps": {}, "verdict": ""}
    if not hi or not lo:
        res["verdict"] = "cannot tell: the kept days hold only one arm"
        return res
    told = []
    for ph in sorted(logs):
        for metric, by_day in sorted(logs[ph].items()):
            keys = sorted(set.intersection(*(set(by_day.get(d, {})) for d in arm)))
            pair = lambda a, b: float(np.median([by_day[a][k] - by_day[b][k] for k in keys])) if keys else 0.0  # noqa: E731
            eff = [statistics.fmean(by_day[d][k] for d in hi) - statistics.fmean(by_day[d][k] for d in lo) for k in keys]
            across = {f"{a[5:]}/{b[5:]}": round(math.exp(pair(a, b)), 4) for a in hi for b in lo}
            inside = {f"{b[5:]}/{a[5:]}": round(math.exp(pair(b, a)), 4)
                      for g in (hi, lo) for i, a in enumerate(g) for b in g[i + 1:]}
            la, li = [math.log(v) for v in across.values()], [abs(math.log(v)) for v in inside.values()]
            # clear of the days: every pair across the arms on one side, the nearest of them twice as far from 1
            # as the farthest pair inside an arm
            clear = (bool(keys) and bool(li) and (all(v > 0 for v in la) or all(v < 0 for v in la))
                     and min(map(abs, la)) > CLEAR_TIMES * max(li))
            row = {**boot(eff), "size": sized[ph], "across the arms": across, "inside an arm": inside, "clear": clear}
            res["phases"][f"{ph}, {metric}"] = row
            if clear:
                told.append(f"{ph} {metric} {row['ratio']:.2f}x ({'more' if row['ratio'] > 1 else 'less'} under high)")
    # for contrast, the day's own steps: mean of the high days over mean of the default days
    vals = {d["day"]: values(d["steps"]) for d in trial if d["steps"]}
    if all(d in vals for d in arm):
        for name in sorted(set.intersection(*(set(v) for v in vals.values()))):
            a, b = statistics.fmean(vals[d][name] for d in hi), statistics.fmean(vals[d][name] for d in lo)
            if a > 0 and b > 0 and min(a, b) >= FLOOR_S:
                res["steps"][name] = round(a / b, 3)
        res["steps over all"] = boot([math.log(v) for v in res["steps"].values()])
    n = f"{len(hi)} high and {len(lo)} default days"
    chance = math.comb(len(hi) + len(lo), len(hi)) / 2     # one arm's days all above the other's: 2 orderings of these
    rest = len(res["phases"]) - len(told)
    res["verdict"] = (f"a difference shows in: {'; '.join(told)}: there every pair of days across the arms agrees and "
                      f"is {CLEAR_TIMES:g} times as far from 1 as any pair inside an arm. Cannot tell in the other {rest} "
                      f"measures. With {n}, one arm's days all landing on one side of the other's happens 1 time in "
                      f"{chance:g} by chance: a lead, not a proof; and `high` is the opt-out and a lower priority "
                      "together, so the trial does not say which. This is the engines' own clocks and CPU only: whether "
                      "the day is shorter is the steps' line above, which compares days of different sizes" if told else
                      f"cannot tell: with {n}, no phase's pairs across the arms stand clear of the pairs inside an arm")
    return res


def print_qos(r: dict) -> None:
    print("the trial's days:")
    for d, v in r["days"].items():
        wall = f"{v['wall s']:,.0f} s" if v["wall s"] else "-"
        print(f"  {d}  {v['mode']:8} wall {wall:>8}  cores busy: fast {v['fast % mean']}%, slow {v['slow % mean']}%"
              + (f"  ({v['left out']})" if v["left out"] else ""))
    print()
    print("high over default, per engine key on every trial day (the median over keys; the 95% interval is a bootstrap "
          "over keys and speaks only for the spread between engines, not for the days):")
    for name, p in r["phases"].items():
        if not p.get("n"):
            print(f"  {name}: no key on every day")
            continue
        print(f"  {name:18} {p['size']:22} n {p['n']:>3}  ratio {p['ratio']:.3f}  [{p['low']:.3f}, {p['high']:.3f}]"
              f"  {'CLEAR of the days' if p['clear'] else 'not clear of the days'}")
        print("      across the arms: " + ", ".join(f"{k} {v:.3f}" for k, v in p["across the arms"].items())
              + "   inside an arm: " + ", ".join(f"{k} {v:.3f}" for k, v in p["inside an arm"].items()))
    if r["steps"]:
        print()
        print("for contrast, the day's steps (mean of the high days over mean of the default days; steps of 30 s and more):")
        top = sorted(r["steps"].items(), key=lambda kv: -abs(math.log(kv[1])))
        print("  " + ", ".join(f"{k} {v:.2f}" for k, v in top[:12]) + (", ..." if len(top) > 12 else ""))
        a = r["steps over all"]
        print(f"  over {a['n']} steps: median ratio {a['ratio']:.3f} [{a['low']:.3f}, {a['high']:.3f}]: the steps of a day "
              "share the day's size, so this is the days compared, not the modes")
    print()
    print("verdict: " + r["verdict"])


# --- publish: the publish's own split ----------------------------------------------------------------------------------

def publish_runs(lines: list[str]) -> list[dict]:
    """every run of the publish that built the world's site, off logs/site.log. A run's `[world]` lines are written
    at once when that part ends (one outer stamp) and carry their own clock; the lines after them are stamped as they
    come. Timed by the log: the build (its own seconds, with the day's pairs, place/ and children/ inside), verify
    (from `built` to `verify:`), the plan and spend check, the upload (`rclone copy` to `uploaded`), the check of the
    bucket, then history, git and cloud by their `===` lines."""
    runs, cur, prev_world = [], None, False
    for l in lines:
        m = SITE.match(l)
        if not m:
            continue
        outer, body = T(m[1]), m[2]
        x = INNER.match(body)
        is_world = body.startswith("[world]")
        if (is_world and not prev_world) or (body.startswith("site: ") and not prev_world):
            cur = {"marks": [], "tail": [], "outer": outer}
            runs.append(cur)
        prev_world = is_world
        if cur is None:
            continue
        cur["end"] = outer
        if x:
            t = dt.datetime.combine(outer.date(), dt.time.fromisoformat(x[1]))
            cur["marks"].append((t - dt.timedelta(days=1) if t > outer else t, x[2]))
        elif not is_world:
            cur["tail"].append((outer, body))
    out = []
    for r in runs:
        at = lambda start: next((t for t, b in r["marks"] if b.startswith(start)), None)  # noqa: E731
        find = lambda pat: next((m for _, b in r["marks"] if (m := re.search(pat, b))), None)  # noqa: E731
        gap = lambda a, b: round((b - a).total_seconds()) if a and b else None  # noqa: E731
        built = find(r"^built .* for (\S+) \(v \w+\) in ([\d.]+) s")
        if not built:
            continue
        tail = lambda start: next((t for t, b in r["tail"] if b.startswith(start)), None)  # noqa: E731
        num = lambda pat: (lambda m: float(m[1]) if m else None)(find(pat))  # noqa: E731
        plan = find(r"^plan: ([\d,]+) files to upload")
        hist, git, cloud = tail("=== history ==="), tail("=== publish ==="), tail("=== cloud ===")
        row = {"run": r["marks"][0][0].isoformat(), "day": built[1], "uploaded": at("uploaded ") is not None,
               "build s": float(built[2]), "build: day's pairs s": num(r"^\d{4}-\d\d-\d\d: .*\(([\d.]+) s\)$"),
               "build: place/ s": num(r"^place/: .*\(([\d.]+) s\)$"), "build: children/ s": num(r"^children/: .*\(([\d.]+) s\)$"),
               "verify s": gap(at("built "), at("verify: ")), "plan s": gap(at("verify: "), at("rclone copy: ")),
               "files to upload": int(plan[1].replace(",", "")) if plan else None,
               "upload s": gap(at("rclone copy: "), at("uploaded ")), "check s": gap(at("uploaded "), at("check: ")),
               "history s": gap(hist, git), "git s": gap(git, cloud or r["end"]) if git else None,
               "cloud s": gap(cloud, r["end"]),
               "total s": round((r["end"] - r["marks"][0][0]).total_seconds() + float(built[2])
                                - (at("built ") - r["marks"][0][0]).total_seconds())}
        named = sum(row[k] or 0 for k in ("build s", "verify s", "plan s", "upload s", "check s", "history s", "git s", "cloud s"))
        row["in none of these s"] = round(row["total s"] - named)
        out.append(row)
    return out


def publish(site_lines: list[str], loop_lines: list[str] | None = None, last: int = 8) -> dict:
    runs = publish_runs(site_lines)[-last:]
    ends = []                                             # the loop's own word on the publish, where it ran it
    for l in loop_lines or []:
        m = dm.STAMP.match(l)
        x = re.match(r"^publish: exit (-?\d+) in ([\d.]+) s", m[2]) if m else None
        if x:
            ends.append((T(m[1]), float(x[2])))
    for r in runs:
        start = T(r["run"])
        r["the loop's s"] = next((s for t, s in ends if abs((t - dt.timedelta(seconds=s) - start).total_seconds()) < 120), None)
    return {"runs": runs,
            "not timed by the log": ["the hashing of the built files (inside the build's seconds)",
                                     "the build's start: registry, the gated days read (build less its three parts)",
                                     "the bucket's listing against the transfer inside the upload",
                                     "the plan, apart from the spend check beside it",
                                     "a run that uploads nothing ends at `nothing new`: no verify, no upload"]}


def print_publish(r: dict) -> None:
    cols = ["build s", "build: day's pairs s", "build: place/ s", "build: children/ s", "verify s", "plan s", "upload s",
            "check s", "history s", "git s", "cloud s", "in none of these s", "total s", "the loop's s"]
    heads = ["build", "pairs", "place/", "child/", "verify", "plan", "upload", "check", "history", "git", "cloud", "other",
             "total", "loop's"]
    print("the publish's runs that built the world's site (seconds; `-` is a part the run did not have):")
    print(f"{'run began':16} {'day':10} {'files up':>8} " + " ".join(f"{h:>7}" for h in heads))
    for x in r["runs"]:
        files = f"{x['files to upload']:,}" if x["uploaded"] and x["files to upload"] else "-"
        print(f"{x['run'][:16]:16} {x['day']:10} {files:>8} "
              + " ".join(f"{x[c]:>7,.0f}" if x.get(c) is not None else f"{'-':>7}" for c in cols))
    up = [x for x in r["runs"] if x["uploaded"]]
    if up:
        med = lambda c: statistics.median(x[c] or 0 for x in up)  # noqa: E731
        print(f"median of the {len(up)} runs that uploaded: build {med('build s'):,.0f}, verify {med('verify s'):,.0f}, "
              f"upload {med('upload s'):,.0f}, history + git + cloud "
              f"{med('history s') + med('git s') + med('cloud s'):,.0f}, total {med('total s'):,.0f} s")
    print("pairs, place/ and child/ are inside build. Not timed by the log: " + "; ".join(r["not timed by the log"]) + ".")


# --- the command -----------------------------------------------------------------------------------------------------

def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("model", "limits", "cores", "qos", "publish"):
        s = sub.add_parser(name)
        s.add_argument("--json", action="store_true", help="a JSON object in place of the text")
        s.add_argument("--world", type=Path, action="append", help="a world folder (repeatable); default: every one kept")
        s.add_argument("--since", default=SINCE, help=f"the first day read (default {SINCE})")
        s.add_argument("--until", help="the last day read")
        s.add_argument("--log", type=Path, default=ROOT / "logs" / "planet-store.log")
        if name == "limits":
            s.add_argument("--day", help="check this day against the kept days before it")
        if name == "publish":
            s.add_argument("--site-log", type=Path, default=ROOT / "logs" / "site.log")
            s.add_argument("--last", type=int, default=8, help="how many runs (default 8)")
    a = p.parse_args(argv)
    worlds = a.world or default_worlds()
    if a.cmd == "publish":
        res, show = publish(log_lines(a.site_log), log_lines(a.log) if a.log.is_file() else None, a.last), print_publish
    else:
        days = read_days(worlds, a.since, a.until, engines=a.cmd == "qos")
        if a.cmd == "model":
            res, show = model(days), print_model
        elif a.cmd == "limits":
            res, show = limits(days, a.day), print_limits
        elif a.cmd == "cores":
            res, show = cores(days, log_lines(a.log)), print_cores
        else:
            lines = log_lines(a.log) if a.log.is_file() else []
            trial = [d["day"] for d in days if d["qos"]]
            res, show = qos(days, {d: group_mb(block(lines, d)) for d in trial}), print_qos
    if a.json:
        print(json.dumps(res, indent=1, default=str))
    else:
        show(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
