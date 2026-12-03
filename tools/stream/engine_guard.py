"""The engine guard: a world is counted day after day by the engine it was seeded with, or by one declared
count-neutral with it (design/topics/engine-fixes-ride-the-monthly-reseed.md; owner, 2026-12-01: "Ride the monthly
reseed"). Each day only what the diff touched is recounted, so an engine that moves a count would turn the world
into a blend of two logics. The seed writes the engine's identity into W/world.json (`engine`); the loop
(planet_store_day.one_day) takes or resumes no day when the installed engine has another identity, unless a line in
data/engine-neutral.json says the two count the same.

  python tools/stream/engine_guard.py status                  the world's engine, the installed one, the verdict
  python tools/stream/engine_guard.py id [--install DIR]      an install's identity (a worktree's proven build)
  python tools/stream/engine_guard.py neutral --by WHO --why TEXT --proof TEXT [--from ID] [--to ID]
                                                              declare two engines count-neutral: a line in
                                                              data/engine-neutral.json, to be committed
  python tools/stream/engine_guard.py adopt --by WHO --why TEXT
                                                              record the installed engine as the seed's, for a world
                                                              seeded before the guard (it has no record)

The identity is a sha256 over what is installed in engine/build/install/sc-open-quests-engine:
- the engine's own jar by the hash of its sources that the build packs into it (openquests/engine-source-id.txt,
  from engine/build.gradle.kts: every file of engine/src/main and the build files), not by its class files: two
  builds of one source gave one class with two bridge methods in another order (ArrayMapData, 2026-12-03);
- every other jar in lib/ (the dependencies) by its name and each entry's name and bytes;
- each start script in bin/ with its line ends as LF (the scripts hold the JVM's time zone and locale, which SC's
  date filters and presets read).
So it is the same after `gradlew clean installDist` of the same sources, in any folder, and after the install is
copied; it changes with any source file, resource, build file, dependency or default JVM option. The JDK is not
part of it. An engine built before the build wrote that file (kind "built", the others are "source") is taken by
its jar's entries instead (their names and bytes, not the jar's own bytes, which carry the build's times): the same
after a copy, not promised the same after a rebuild.

Not checked, and said so in the run's first lines: a world with no record (seeded before the guard), and a guard
turned off: SCOQ_ENGINE_GUARD=0 in the environment, or a file ENGINE-GUARD-OFF beside the store (its text the
reason), which is the way back for the scheduled task. A refusal is not a stop: nothing is wrong with the store or
the world and nothing is written, so there is no STOPPED and the next run takes the day once the engine is put back
or the change is declared."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INSTALL = ROOT / "engine" / "build" / "install" / "sc-open-quests-engine"
NEUTRAL = ROOT / "data" / "engine-neutral.json"      # committed: who proved which two engines equal, and how
OFF = ROOT / ".scratch" / "planet-cut" / "ENGINE-GUARD-OFF"   # beside the store, as HOLD and PAUSE are
POINTER = ROOT / "data" / "world.json"
RUNNING = ROOT / ".scratch" / "planet-cut" / "RUNNING"
KEY = "engine"                # in W/world.json
SKIP = "META-INF/MANIFEST.MF"  # the one jar entry a build may stamp
OWN_JAR = "sc-open-quests-engine.jar"
STAMP = "openquests/engine-source-id.txt"   # written by engine/build.gradle.kts (engineSourceId)


class GuardError(Exception):
    """the installed engine or the declarations cannot be read"""


def short(i: str | None) -> str:
    return (i or "none")[:12]


# --- the identity --------------------------------------------------------------------------------------------------

def jar_digest(jar: Path) -> bytes:
    """a jar by its entries' names and bytes, in name order: not by its own bytes, which hold the build's times and
    the order the entries were packed in"""
    h = hashlib.sha256()
    with zipfile.ZipFile(jar) as z:
        for name in sorted(set(n for n in z.namelist() if not n.endswith("/") and n.upper() != SKIP)):
            h.update(name.encode("utf-8") + b"\0" + hashlib.sha256(z.read(name)).digest())
    return h.digest()


def source_id(jar: Path) -> str | None:
    """the hash of the engine's sources the build packed into its jar; None for a jar built before that"""
    with zipfile.ZipFile(jar) as z:
        if STAMP not in z.namelist():
            return None
        v = z.read(STAMP).decode("ascii", "replace").strip()
    if len(v) != 64 or any(ch not in "0123456789abcdef" for ch in v):
        raise GuardError(f"{jar}: {STAMP} holds {v[:80]!r}, not a sha256")
    return v


def identify(install: Path | None = None) -> dict:
    """{"id", "kind": "source" | "built"} of an installed engine (the module's docstring); GuardError when there is
    none to read"""
    install = INSTALL if install is None else Path(install)
    try:
        if not (install / "lib" / OWN_JAR).is_file() or not (install / "bin").is_dir():
            raise GuardError(f"no engine installed in {install} (lib/{OWN_JAR} and bin/ are looked for)")
        jars = sorted((install / "lib").glob("*.jar"), key=lambda p: p.name)
        scripts = sorted((p for p in (install / "bin").iterdir() if p.is_file()), key=lambda p: p.name)
        src = source_id(install / "lib" / OWN_JAR)
        kind = "source" if src else "built"
        h = hashlib.sha256(kind.encode("ascii") + b"\0")
        for j in jars:
            mine = bytes.fromhex(src) if src and j.name == OWN_JAR else jar_digest(j)
            h.update(b"lib/" + j.name.encode("utf-8") + b"\0" + mine)
        for s in scripts:
            h.update(b"bin/" + s.name.encode("utf-8") + b"\0"
                     + hashlib.sha256(s.read_bytes().replace(b"\r\n", b"\n")).digest())
        return {"id": h.hexdigest(), "kind": kind}
    except (OSError, zipfile.BadZipFile) as e:
        raise GuardError(f"the engine installed in {install} cannot be read ({type(e).__name__}: {e})") from e


def identity(install: Path | None = None) -> str:
    return identify(install)["id"]


def commit(root: Path | None = None) -> dict:
    """for people, not compared: the last commit that touched engine/ and whether engine/ has uncommitted changes"""
    root = ROOT if root is None else root
    try:
        c = subprocess.run(["git", "log", "-1", "--format=%H", "--", "engine"], cwd=root, capture_output=True,
                           text=True, timeout=60)
        s = subprocess.run(["git", "status", "--porcelain", "--", "engine"], cwd=root, capture_output=True,
                           text=True, timeout=60)
        if c.returncode or s.returncode or not c.stdout.strip():
            return {"commit": None, "dirty": None}
        return {"commit": c.stdout.strip(), "dirty": bool(s.stdout.strip())}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "dirty": None}


def record(by: str, why: str, install: Path | None = None) -> dict:
    """what the seed (or `adopt`) writes into W/world.json"""
    return {**identify(install), **commit(), "at": dt.datetime.now().isoformat(timespec="seconds"),
            "by": by, "why": why}


# --- the world's record ----------------------------------------------------------------------------------------------

def world_engine(world: Path) -> dict | None:
    """the world's `engine` record, None when it was seeded before the guard"""
    e = json.loads((Path(world) / "world.json").read_text(encoding="utf-8")).get(KEY)
    return e if isinstance(e, dict) and e.get("id") else None


def write_record(world: Path, rec: dict) -> None:
    """world.json with the record, written whole and replaced: the open day's `before/` holds a hard link to the old
    file, which must keep its bytes (planet_store_day.snapshot)"""
    p = Path(world) / "world.json"
    meta = json.loads(p.read_text(encoding="utf-8"))
    meta[KEY] = rec
    tmp = p.with_name(p.name + ".writing")
    tmp.write_text(json.dumps(meta, indent=1), encoding="utf-8", newline="\n")
    os.replace(tmp, p)


# --- the declarations ------------------------------------------------------------------------------------------------

def declarations(neutral: Path | None = None) -> list[dict]:
    p = NEUTRAL if neutral is None else Path(neutral)
    if not p.exists():
        return []
    try:
        rows = json.loads(p.read_text(encoding="utf-8"))["neutral"]
        if not all(isinstance(r, dict) and r.get("from") and r.get("to") for r in rows):
            raise ValueError("every entry needs `from` and `to`")
        return rows
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise GuardError(f"{p} cannot be read ({type(e).__name__}: {e})") from e


def path_between(a: str, b: str, rows: list[dict]) -> list[dict] | None:
    """the declarations that join engine a to engine b, in order, or None: counting the same goes both ways and
    through a third engine (the seed's, a speed-up, the next speed-up)"""
    seen, queue = {a: []}, [a]
    while queue:
        x = queue.pop(0)
        if x == b:
            return seen[x]
        for r in rows:
            for u, v in ((r["from"], r["to"]), (r["to"], r["from"])):
                if u == x and v not in seen:
                    seen[v] = seen[x] + [r]
                    queue.append(v)
    return None


def declare(frm: str, to: str, by: str, why: str, proof: str, neutral: Path | None = None) -> dict:
    p = NEUTRAL if neutral is None else Path(neutral)
    rows = declarations(p)
    row = {"from": frm, "to": to, "at": dt.datetime.now().isoformat(timespec="seconds"), "by": by, "why": why,
           "proof": proof}
    doc = {"about": "Engine changes declared count-neutral (tools/stream/engine_guard.py; OPERATING.md section 5). "
                    "Each entry: two engine identities that give the same counts, who says so, and the proof. "
                    "The world loop takes a day on an engine joined to the world's seed engine by these lines.",
           "neutral": rows + [row]}
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".writing")
    tmp.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, p)
    return row


# --- the verdict -----------------------------------------------------------------------------------------------------

def switched_off(env=None, off: Path | None = None) -> str | None:
    """None, or how the guard was turned off"""
    v = ((os.environ if env is None else env).get("SCOQ_ENGINE_GUARD") or "").strip().lower()
    if v in ("0", "off", "no", "false"):
        return f"SCOQ_ENGINE_GUARD={v}"
    off = OFF if off is None else Path(off)
    if off.exists():
        return f"{off} says {off.read_text(encoding='utf-8').strip() or '(nothing)'}"
    return None


def verdict(world: Path, install: Path | None = None, neutral: Path | None = None, off: Path | None = None,
            env=None) -> dict:
    """{"state": unarmed | off | same | neutral | changed | unreadable, "line": for the log, ...}; never raises on
    what the guard reads (a world.json that cannot be read is the loop's own failure, as before)"""
    world = Path(world)
    seed = world_engine(world)
    if seed is None:
        return {"state": "unarmed",
                "line": f"engine guard: {world.name} has no engine record (seeded before the guard): not checked; "
                        f"`python tools/stream/engine_guard.py adopt` records the installed engine as its seed's"}
    how = switched_off(env, off)
    if how:
        return {"state": "off", "seed": seed["id"],
                "line": f"engine guard: off ({how}): the engine is not checked against {world.name}'s "
                        f"{short(seed['id'])}"}
    try:
        have = identity(install)
        if have == seed["id"]:
            return {"state": "same", "seed": have, "installed": have,
                    "line": f"engine guard: the installed engine {short(have)} is the one {world.name} was seeded with"}
        path = path_between(seed["id"], have, declarations(neutral))
    except GuardError as e:
        return {"state": "unreadable", "seed": seed["id"],
                "line": f"no day taken or resumed: engine guard: {e}; {world.name} was seeded with engine "
                        f"{short(seed['id'])}. No STOPPED, done for now: install the engine (engine\\gradlew.bat "
                        f"installDist) and the next run goes on"}
    if path is not None:
        last = path[-1]
        return {"state": "neutral", "seed": seed["id"], "installed": have, "path": path,
                "line": f"engine guard: the installed engine {short(have)} is declared count-neutral with "
                        f"{world.name}'s seed engine {short(seed['id'])} ({len(path)} declaration(s); the last by "
                        f"{last.get('by')} at {last.get('at')}: {last.get('why')})"}
    c = commit()
    at = f", engine/ at commit {c['commit'][:9]}{' with uncommitted changes' if c['dirty'] else ''}" \
        if c["commit"] else ""
    return {"state": "changed", "seed": seed["id"], "installed": have,
            "line": f"no day taken or resumed: the installed engine {short(have)}{at} is not the one {world.name} "
                    f"was seeded with ({short(seed['id'])}, recorded {seed.get('at')} by {seed.get('by')}) and no "
                    f"line in data/{NEUTRAL.name} declares it count-neutral with it. No STOPPED, done for now: put "
                    f"the seed's engine back, or prove the change moves no count and declare it (python "
                    f"tools/stream/engine_guard.py neutral); a change that moves a count waits for the reseed on "
                    f"the 1st (OPERATING.md section 5)"}


def refusal(world: Path, install: Path | None = None, neutral: Path | None = None, off: Path | None = None,
            env=None) -> str | None:
    """None when the loop may take or resume a day on the installed engine; else the line to log instead"""
    v = verdict(world, install, neutral, off, env)
    return v["line"] if v["state"] in ("changed", "unreadable") else None


# --- the commands ----------------------------------------------------------------------------------------------------

def live_world() -> Path:
    return ROOT / json.loads(POINTER.read_text(encoding="utf-8"))["world"]


def cmd_status(a) -> int:
    world = Path(a.world) if a.world else live_world()
    v = verdict(world, a.install)
    seed = world_engine(world)
    print(f"world     {world}")
    print(f"seed      {json.dumps(seed) if seed else 'no record'}")
    try:
        print(f"installed {json.dumps(identify(a.install))}")
    except GuardError as e:
        print(f"installed unreadable: {e}")
    print(f"verdict   {v['state']}: {v['line']}")
    return 1 if v["state"] in ("changed", "unreadable") else 0


def cmd_id(a) -> int:
    print(identity(a.install))
    return 0


def cmd_neutral(a) -> int:
    frm = a.frm
    if not frm:
        seed = world_engine(Path(a.world) if a.world else live_world())
        if seed is None:
            raise SystemExit("the world has no engine record: give --from, or adopt first")
        frm = seed["id"]
    to = a.to or identity(a.install)
    for name, i in (("--from", frm), ("--to", to)):
        if len(i) != 64 or any(ch not in "0123456789abcdef" for ch in i):
            raise SystemExit(f"{name} {i!r} is not an identity (64 hex digits, as `engine_guard.py id` prints)")
    if frm == to:
        raise SystemExit(f"both are {short(frm)}: nothing to declare")
    if path_between(frm, to, declarations()) is not None:
        raise SystemExit(f"{short(frm)} and {short(to)} are already joined by declarations")
    row = declare(frm, to, a.by, a.why, a.proof)
    print(f"declared in {NEUTRAL}: {json.dumps(row)}\ncommit that file; the next run reads it")
    return 0


def cmd_adopt(a) -> int:
    world = Path(a.world) if a.world else live_world()
    seed = world_engine(world)
    if seed is not None:
        raise SystemExit(f"{world.name} has an engine record already ({short(seed['id'])}, by {seed.get('by')}): "
                         f"adopt is only for a world seeded before the guard; a changed engine is declared "
                         f"(neutral) or waits for the reseed")
    if RUNNING.exists() and not a.world:
        raise SystemExit(f"a run is going ({RUNNING}): adopt between days, under a HOLD")
    rec = record(f"adopt: {a.by}", a.why, a.install)
    write_record(world, rec)
    print(f"{world.name}: engine {rec['id']} recorded as its seed's (engine/ at {rec['commit']})")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("status", "id", "neutral", "adopt"):
        p = sub.add_parser(name)
        p.add_argument("--install", type=Path, default=None, help="another install than engine/build/install/...")
        if name != "id":
            p.add_argument("--world", default=None, help="another world folder than data/world.json's")
        if name in ("neutral", "adopt"):
            p.add_argument("--by", required=True, help="who says so")
            p.add_argument("--why", required=True, help="what changed, or why this engine is the seed's")
        if name == "neutral":
            p.add_argument("--proof", required=True, help="how it was proven equal: the data, the tool, the result")
            p.add_argument("--from", dest="frm", default=None, help="an identity; default: the world's seed engine")
            p.add_argument("--to", default=None, help="an identity; default: the installed engine")
    a = ap.parse_args(argv)
    try:
        return {"status": cmd_status, "id": cmd_id, "neutral": cmd_neutral, "adopt": cmd_adopt}[a.cmd](a)
    except GuardError as e:
        raise SystemExit(str(e)) from e


if __name__ == "__main__":
    sys.exit(main())
