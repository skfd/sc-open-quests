"""The oracle check: today's engine against StreetComplete's own quest classes, element for element, for one city.

    python tools/oracle_check.py guelph [bremerhaven ...] [--cities FILE ...] [--pbf FILE] [--work DIR]
        [--engine DIR] [--sc DIR] [--heap GB] [--quests FILE] [--kind custom|filter|all] [--only Name,Name]
        [--engine-opts "-D..."] [--today ISO] [--gate] [--via-gradle] [--steps engine,oracle,diff]

For each city:
1. engine: the installed engine counts the city alone (`--area-unit city`), with `--dump-elements`/`--dump-city`
   (the city's whole map data, the oracle's input) and `--dump-matches` for every quest of `--kind` (custom: the 52
   hand-ported and generated ones, the default; filter: the filter quests, which SC's checkout runs through its own
   unpatched filter code; all: both), at `--today` now; the JVM in the city's zone. The engine's log gives the area
   pass's bounding box.
2. oracle: `:app:checkCustomQuests` in the SC checkout (tools/sc-harness/README.md) on that input, with that box as
   `-PcheckBbox` and the city's zone as `-PcheckZone`.
3. diff: per quest, the engine's set against the oracle's. Without `--gate` the oracle applies no country gating, so
   a quest that is off in the city's `countryCodes` (its `enabledInCountries` in the registry, as the engine's
   Gating.kt decides it) must be empty on the engine's side and is reported as gated, not as a difference. With
   `--gate` the oracle gates by SC's own boundaries at each quest's position (`-Dsc.gate=true`), and every set must be
   equal as it is: this also checks the engine's gating instead of trusting the hand-typed codes.

Verdict per city: PASS (every quest's set equal), DIFF (any quest differs; the elements are in <work>/diff.tsv),
CLOCK (the two sides read the clock in different quarter-days of the city's zone, see below), FAIL (a step failed).
Exit code 0 only if every city passes.

**Same quarter-day, not just the same day.** SC turns `-1 years` into 365.25 days and `-1 months` into 30.5, and
RelativeDate subtracts that in whole hours from now before taking the date: `older today -1 years` is the date of
now minus 365 days and 6 hours. So an age filter's cut-off date moves at 00:00, 06:00, 12:00 and 18:00 local time,
and the engine's `--today` and the oracle's wall clock must fall in the same one of those four quarters. The engine
runs first with `--today` = its start; the oracle must start and end in that quarter, or the verdict is CLOCK. In a
zone with daylight saving time an interval that reaches back across a change moves a mark by an hour (23:00 for
05:00 in winter), so there each instant must also be an hour clear of a mark.

The engine is the installed one (`engine/build/install/sc-open-quests-engine`, `--engine` for another, e.g. main's
from a worktree); it runs on Android Studio's JDK 21, the SC side on the JDK 25 Gradle downloaded. Work files go to
`--work` (default `.scratch/oracle/<city>`). Cities come from config/cities.json, tools/oracle_cities.json (Matsuyama
on the Geofabrik `shikoku` extract, Washington on `district-of-columbia`) and any `--cities` file (same shape, e.g.
one written by `tools/add_city.py --out`); the extract is the city's region's newest in the shared store
unless `--pbf` names one.

The oracle's JVM: build the checkout once (the first `checkCustomQuests` compiles the app, about 13 min), then
`gradlew :app:writeCheckClasspath` (tools/sc-harness's snippet) writes the task's classpath, and this script starts
`CheckCustomQuestsKt` itself from `app/` with the task's system properties. No Gradle daemon is involved: another
checkout's `gradlew --stop` stops every daemon of that Gradle version, a single-use one mid-run too (it killed the
first Matsuyama run, 11-28), and none is left to shrink the next engine's heap. Without the classpath file (or with
`--via-gradle`) it runs the Gradle task with `--no-daemon`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OSM_DATA_DIR = Path(os.environ.get("OSM_DATA_DIR") or Path.home() / "Code" / ".osm-data")
ENGINE_INSTALL = ROOT / "engine" / "build" / "install" / "sc-open-quests-engine"
ENGINE_JAVA_HOME = r"C:\Program Files\Android\Android Studio\jbr"
SC_CHECKOUT = Path(os.environ.get("SCOQ_SC_CHECKOUT") or Path.home() / "AppData" / "Local" / "sc-oracle" / "sc-v64.1")
SC_JAVA_HOME = Path.home() / ".gradle" / "jdks" / "eclipse_adoptium-25-amd64-windows.2"
QUESTS_DIR = ROOT / "data" / "quests"
# cities only the oracle counts (outside Canada and Europe; not on the site): written by tools/add_city.py --out
ORACLE_CITIES = ROOT / "tools" / "oracle_cities.json"

ENGINE_HEADER = ["quest", "type", "id", "version", "timestamp_ms", "city", "lat", "lon", "agedOnly"]


def log(msg: str) -> None:
    print(f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {msg}", flush=True)


# --- pure parts (tests/test_oracle_check.py) ------------------------------------------------------------------------

def quarter(instant: datetime, zone: str) -> tuple[str, int]:
    """(local date, quarter 0-3) of an aware instant in a zone: the span in which SC's age filters give one answer"""
    local = instant.astimezone(ZoneInfo(zone))
    return local.date().isoformat(), local.hour // 6


def has_dst(zone: str, year: int) -> bool:
    z = ZoneInfo(zone)
    return datetime(year, 1, 15, tzinfo=z).utcoffset() != datetime(year, 7, 15, tzinfo=z).utcoffset()


def quarters_of(instants: list[datetime], zone: str) -> set[tuple[str, int]]:
    """the quarter-days the instants fall in; in a zone with DST each instant counts an hour either side too"""
    margin = [-3600, 0, 3600] if has_dst(zone, instants[0].year) else [0]
    return {quarter(datetime.fromtimestamp(t.timestamp() + m, timezone.utc), zone) for t in instants for m in margin}


def is_enabled(countries: dict | None, region_ids: list[str]) -> bool:
    """A quest's `enabledInCountries` (registry JSON) against a city's countryCodes, as the engine's Countries does"""
    if not countries or countries.get("type") == "AllCountries":
        return True
    codes = countries.get("codes", [])
    if countries["type"] == "AllCountriesExcept":
        return not any(c in region_ids for c in codes)
    if countries["type"] == "NoCountriesExcept":
        return any(c in region_ids for c in codes)
    raise ValueError(f"unknown enabledInCountries type {countries['type']}")


_NUM = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def area_bbox(engine_log: str, city: str) -> tuple[float, float, float, float] | None:
    """south, west, north, east of the area pass's map data for the city, from the engine's log line
    `area: dumping <city>'s map data, bbox BoundingBox(min=LatLon(latitude=.., longitude=..), max=LatLon(...))`"""
    for line in engine_log.splitlines():
        m = re.search(r"area: dumping (\S+)'s map data, bbox (.*)$", line)
        if m and m.group(1) == city:
            nums = [float(x) for x in _NUM.findall(m.group(2))]
            if len(nums) == 4:
                return nums[0], nums[1], nums[2], nums[3]
    return None


def read_engine_matches(text: str, city: str) -> dict[str, dict[tuple[str, int], list[str]]]:
    """{quest: {(type, id): row}} of the engine's --dump-matches TSV, the city's rows only"""
    out: dict[str, dict[tuple[str, int], list[str]]] = {}
    lines = text.splitlines()
    if not lines or lines[0].split("\t") != ENGINE_HEADER:
        raise ValueError(f"engine dump: unexpected header {lines[:1]}")
    for line in lines[1:]:
        if not line:
            continue
        f = line.split("\t")
        if f[5] != city:
            continue
        out.setdefault(f[0], {})[(f[1], int(f[2]))] = f
    return out


def read_oracle(text: str) -> dict[str, set[tuple[str, int]]]:
    """{quest: {(type, id)}} of checkCustomQuests' TSV (quest, type, id, with a header row)"""
    out: dict[str, set[tuple[str, int]]] = {}
    lines = text.splitlines()
    if not lines or lines[0].split("\t")[:3] != ["quest", "type", "id"]:
        raise ValueError(f"oracle output: unexpected header {lines[:1]}")
    for line in lines[1:]:
        if not line:
            continue
        q, t, i = line.split("\t")[:3]
        out.setdefault(q, set()).add((t, int(i)))
    return out


def compare(quests: list[str], gating: dict[str, bool], engine: dict[str, dict[tuple[str, int], list[str]]],
            oracle: dict[str, set[tuple[str, int]]], oracle_gated: bool = False
            ) -> tuple[list[dict], list[tuple[str, str, str, int]]]:
    """(one summary row per quest, the differing elements as (quest, side, type, id)). A gated-off quest is equal when
    the engine has nothing for it, whatever the oracle lists, unless the oracle gated by itself (`oracle_gated`,
    sc.gate): then every set must be equal as it is."""
    rows, diffs = [], []
    for q in quests:
        e = set(engine.get(q, {}))
        o = oracle.get(q, set())
        on = gating.get(q, True)
        if on or oracle_gated:
            only_e, only_o = sorted(e - o), sorted(o - e)
        else:
            only_e, only_o = sorted(e), []
        diffs += [(q, "engine_only", t, i) for t, i in only_e] + [(q, "oracle_only", t, i) for t, i in only_o]
        rows.append({"quest": q, "enabled": on, "engine": len(e), "oracle": len(o),
                     "engine_only": len(only_e), "oracle_only": len(only_o),
                     "equal": not only_e and not only_o})
    return rows, diffs


def verdict(rows: list[dict], same_quarter: bool) -> str:
    if not same_quarter:
        return "CLOCK"
    return "PASS" if all(r["equal"] for r in rows) else "DIFF"


# --- running -------------------------------------------------------------------------------------------------------

def newest_quests_file() -> Path:
    def key(p: Path):
        return tuple(int(x) for x in re.findall(r"\d+", p.stem))
    return max(QUESTS_DIR.glob("v*.json"), key=key)


def load_cities(files: list[Path]) -> dict[str, dict]:
    cities: dict[str, dict] = {}
    for f in files:
        for c in json.loads(f.read_text(encoding="utf-8"))["cities"]:
            cities[c["id"]] = c
    return cities


def newest_extract(region: str) -> Path:
    d = OSM_DATA_DIR / region
    latest = d / "latest.json"
    if not latest.exists():
        raise FileNotFoundError(f"no {latest}; fetch the region with ~/Code/osm-extracts or pass --pbf")
    return d / json.loads(latest.read_text(encoding="utf-8"))["file"]


def run_engine(args, city: dict, work: Path, quests: list[str], quests_file: Path) -> datetime:
    cities_file = work / "cities.json"
    cities_file.write_text(json.dumps({"cities": [city]}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                           newline="\n")
    pbf = Path(args.pbf).resolve() if args.pbf else newest_extract(city["region"])
    today = (datetime.fromisoformat(args.today.replace("Z", "+00:00")) if args.today else
             datetime.now(timezone.utc)).replace(microsecond=0)
    bat = Path(args.engine) / "bin" / ("sc-open-quests-engine.bat" if os.name == "nt" else "sc-open-quests-engine")
    cmd = [str(bat), "count", "--pbf", str(pbf), "--quests", str(quests_file), "--cities", str(cities_file),
           "--out", str(work / "out"), "--today", today.isoformat().replace("+00:00", "Z"),
           "--dump-matches", str(work / "engine.tsv"), "--dump-quests", ",".join(quests),
           "--dump-elements", str(work / "elements.jsonl"), "--dump-city", city["id"], "--area-unit", "city"]
    env = dict(os.environ)
    if os.path.isdir(ENGINE_JAVA_HOME):
        env["JAVA_HOME"] = ENGINE_JAVA_HOME
    env["JAVA_OPTS"] = f"-Xmx{args.heap}g -Duser.timezone={city['timeZone']} {args.engine_opts}".strip()
    log(f"{city['id']}: engine on {pbf.name}, today {today.isoformat()}, JAVA_OPTS {env['JAVA_OPTS']}")
    (work / "engine.cmd.txt").write_text(" ".join(cmd) + "\n", encoding="utf-8", newline="\n")
    t0 = time.monotonic()
    with open(work / "engine.log", "w", encoding="utf-8", newline="\n") as f:
        r = subprocess.run(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
    log(f"{city['id']}: engine exit {r.returncode} in {time.monotonic() - t0:.0f} s")
    if r.returncode != 0:
        raise RuntimeError(f"engine failed, see {work / 'engine.log'}")
    (work / "engine.today.txt").write_text(today.isoformat() + "\n", encoding="utf-8", newline="\n")
    return today


def gradle(args, task_args: list[str], log_file: Path | None) -> int:
    gradlew = Path(args.sc) / ("gradlew.bat" if os.name == "nt" else "gradlew")
    env = dict(os.environ)
    if SC_JAVA_HOME.is_dir():
        env["JAVA_HOME"] = str(SC_JAVA_HOME)
    cmd = [str(gradlew), "--console=plain", "--no-daemon", *task_args]
    if log_file is None:
        return subprocess.run(cmd, cwd=args.sc, env=env, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode
    with open(log_file, "a", encoding="utf-8", newline="\n") as f:
        return subprocess.run(cmd, cwd=args.sc, env=env, stdout=f, stderr=subprocess.STDOUT).returncode


def run_oracle(args, city: dict, work: Path, quests: list[str]) -> tuple[datetime, datetime]:
    bbox = area_bbox((work / "engine.log").read_text(encoding="utf-8", errors="replace"), city["id"])
    if bbox is None:
        raise RuntimeError(f"no area bbox for {city['id']} in {work / 'engine.log'}")
    box = ",".join(repr(x) for x in bbox)
    (work / "oracle.log").write_text("", encoding="utf-8")
    props = {"in": work / "elements.jsonl", "quests": ",".join(quests), "out": work / "oracle.tsv", "bbox": box}
    if args.gate:
        props["gate"] = "true"
    (work / "oracle.gate.txt").unlink(missing_ok=True)
    cp_file = Path(args.sc) / "app" / "build" / "sc-open-quests" / "check-classpath.txt"
    via = "java" if cp_file.exists() and not args.via_gradle else "gradle"
    log(f"{city['id']}: oracle via {via}, bbox {box}, zone {city['timeZone']}")
    start = datetime.now(timezone.utc)
    if via == "java":
        # what the checkCustomQuests JavaExec runs, without a Gradle daemon (writeCheckClasspath wrote the classpath)
        paths = [p for p in cp_file.read_text(encoding="utf-8").splitlines() if p]
        argfile = work / "oracle.classpath.args"
        argfile.write_text('-cp "' + ";".join(p.replace("\\", "/") for p in paths) + '"\n', encoding="utf-8",
                           newline="\n")
        java = SC_JAVA_HOME / "bin" / ("java.exe" if os.name == "nt" else "java")
        cmd = [str(java), "-Xmx20g", "-Dfile.encoding=UTF-8", "-Duser.language=en", "-Duser.country=CA",
               f"-Duser.timezone={city['timeZone']}", *(f"-Dsc.{k}={v}" for k, v in props.items()),
               f"@{argfile}", "de.westnordost.streetcomplete.CheckCustomQuestsKt"]
        with open(work / "oracle.log", "a", encoding="utf-8", newline="\n") as f:
            code = subprocess.run(cmd, cwd=Path(args.sc) / "app", stdout=f, stderr=subprocess.STDOUT).returncode
    else:
        code = gradle(args, [":app:checkCustomQuests", *(f"-Pcheck{k.title()}={v}" for k, v in props.items()),
                             f"-PcheckZone={city['timeZone']}"], work / "oracle.log")
    end = datetime.now(timezone.utc)
    log(f"{city['id']}: oracle exit {code} in {(end - start).total_seconds():.0f} s")
    if code != 0:
        raise RuntimeError(f"oracle failed, see {work / 'oracle.log'}")
    (work / "oracle.clock.txt").write_text(f"{start.isoformat()}\n{end.isoformat()}\n", encoding="utf-8",
                                           newline="\n")
    if args.gate:
        (work / "oracle.gate.txt").write_text("sc.gate=true\n", encoding="utf-8", newline="\n")
    return start, end


def diff(city: dict, work: Path, quests: list[str], registry: dict[str, dict]) -> dict:
    zone = city["timeZone"]
    today = datetime.fromisoformat((work / "engine.today.txt").read_text().strip())
    start, end = (datetime.fromisoformat(x) for x in (work / "oracle.clock.txt").read_text().split())
    quarters = quarters_of([today, start, end], zone)
    region_ids = city.get("countryCodes") or []
    gating = {q: is_enabled(registry[q].get("enabledInCountries"), region_ids) for q in quests}
    engine = read_engine_matches((work / "engine.tsv").read_text(encoding="utf-8"), city["id"])
    oracle = read_oracle((work / "oracle.tsv").read_text(encoding="utf-8"))
    gated = (work / "oracle.gate.txt").exists()
    rows, diffs = compare(quests, gating, engine, oracle, gated)
    with open(work / "diff.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("quest\tside\ttype\tid\tengine_row\n")
        for q, side, t, i in diffs:
            row = engine.get(q, {}).get((t, i))
            f.write(f"{q}\t{side}\t{t}\t{i}\t{' '.join(row[3:]) if row else ''}\n")
    v = verdict(rows, len(quarters) == 1)
    result = {"city": city["id"], "verdict": v, "zone": zone, "countryCodes": region_ids, "oracleGated": gated,
              "engineToday": today.isoformat(), "oracleStart": start.isoformat(), "oracleEnd": end.isoformat(),
              "quarters": sorted(quarters), "engineTotal": sum(r["engine"] for r in rows),
              "oracleTotal": sum(r["oracle"] for r in rows),
              "oracleGatedOff": sum(r["oracle"] for r in rows if not r["enabled"]), "quests": rows}
    (work / "verdict.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    return result


def print_result(r: dict) -> None:
    print(f"\n{r['city']}: {r['verdict']}  engine {r['engineTotal']:,}, oracle {r['oracleTotal']:,} "
          + ("(the oracle gated by SC's boundaries)" if r["oracleGated"] else
             f"(of which {r['oracleGatedOff']:,} in quests off in {','.join(r['countryCodes']) or '?'})")
          + f"; quarter-days {r['quarters']}")
    print(f"  {'quest':<28}{'engine':>9}{'oracle':>9}  result")
    for q in r["quests"]:
        res = "equal" if q["equal"] else f"DIFF +{q['engine_only']} engine only, +{q['oracle_only']} oracle only"
        if not q["enabled"]:
            res += " (off here" + ("" if r["oracleGated"] else ": the engine skips it, the oracle does not gate") + ")"
        print(f"  {q['quest']:<28}{q['engine']:>9,}{q['oracle']:>9,}  {res}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cities", nargs="+")
    ap.add_argument("--cities", dest="city_files", action="append", default=[],
                    help="extra cities files besides config/cities.json")
    ap.add_argument("--pbf", help="the extract (default: the region's newest in the shared store); one city only")
    ap.add_argument("--work", help="work folder (default .scratch/oracle/<city>); with several cities, <work>/<city>")
    ap.add_argument("--engine", default=str(ENGINE_INSTALL))
    ap.add_argument("--sc", default=str(SC_CHECKOUT))
    ap.add_argument("--heap", type=int, default=24)
    ap.add_argument("--quests", help="the registry (default: the newest data/quests/v*.json)")
    ap.add_argument("--kind", choices=["custom", "filter", "all"], default="custom")
    ap.add_argument("--only", help="these quests instead of every one of --kind")
    ap.add_argument("--engine-opts", default="", help="extra JVM options for the engine")
    ap.add_argument("--today", help="the engine's clock, an ISO instant with zone (default: now); the oracle reads the "
                                    "wall clock, so this must fall in the quarter-day the oracle will run in")
    ap.add_argument("--steps", default="engine,oracle,diff")
    ap.add_argument("--gate", action="store_true",
                    help="the oracle gates by enabledInCountries itself (sc.gate, SC's boundaries); then every set "
                         "must be equal as it is, with no allowance for quests off in the city's countryCodes")
    ap.add_argument("--via-gradle", action="store_true",
                    help="run the oracle as the Gradle task even when app/build/sc-open-quests/check-classpath.txt exists")
    args = ap.parse_args(argv)
    if args.pbf and len(args.cities) > 1:
        ap.error("--pbf takes one city")
    steps = set(args.steps.split(","))
    quests_file = Path(args.quests) if args.quests else newest_quests_file()
    registry = {q["name"]: q for q in json.loads(quests_file.read_text(encoding="utf-8"))["quests"]}
    kinds = {"custom": {"custom"}, "filter": {"filter"}, "all": {"custom", "filter"}}[args.kind]
    quests = [q for q, d in registry.items() if d["kind"] in kinds]
    if args.only:
        wanted = args.only.split(",")
        unknown = [q for q in wanted if q not in quests]
        if unknown:
            ap.error(f"not {args.kind} quests in {quests_file.name}: {unknown}")
        quests = wanted
    cities = load_cities([ROOT / "config" / "cities.json", ORACLE_CITIES, *map(Path, args.city_files)])
    results, code = [], 0
    for cid in args.cities:
        if cid not in cities:
            ap.error(f"no city {cid}")
        city = cities[cid]
        work = (Path(args.work) / cid if args.work and len(args.cities) > 1 else
                Path(args.work) if args.work else ROOT / ".scratch" / "oracle" / cid).resolve()
        work.mkdir(parents=True, exist_ok=True)
        try:
            if "engine" in steps:
                run_engine(args, city, work, quests, quests_file)
                (work / "quests.txt").write_text(",".join(quests) + "\n", encoding="utf-8", newline="\n")
            # the later steps take the quests the engine dumped
            done = (work / "quests.txt").read_text(encoding="utf-8").strip().split(",")
            if "oracle" in steps:
                run_oracle(args, city, work, done)
            if "diff" in steps:
                r = diff(city, work, done, registry)
                print_result(r)
                results.append(r)
                code |= r["verdict"] != "PASS"
        except (RuntimeError, OSError, ValueError) as e:
            log(f"{cid}: FAIL: {e}")
            results.append({"city": cid, "verdict": "FAIL", "error": str(e)})
            code = 1
    print("\n" + "  ".join(f"{r['city']} {r['verdict']}" for r in results))
    return code


if __name__ == "__main__":
    sys.exit(main())
