"""Compare the real StreetComplete app's stored quests with the engine on the same box. Python standard library only.

Check 3 of design/topics/checking-counts-against-streetcomplete.md. The app (a debug build, run in an Android
emulator) downloads a few z16 tiles; this reads its database, fetches the same box from the OSM API, runs the
engine on it and diffs per (quest type, element). The steps, after the app has downloaded (see the journal
2026-11-28-the-app-on-the-emulator.md for building and driving the app):

  python tools/app_check.py pull    --dir <work>   # the app's database (adb run-as), its download box and time
  python tools/app_check.py fetch   --dir <work>   # map (tiles + 20 m) and open notes (tiles) from the OSM API
  python tools/app_check.py engine  --dir <work>   # PBF, a city that is the tile box, notes clip; two engine runs
  python tools/app_check.py compare --dir <work>   # writes <work>/report.txt and prints it

Run `pull` and `fetch` right after the app's download, so that an edit between the two is unlikely; `compare`
lists every element whose version differs between the app's database and the API answer anyway.

What is compared (OsmQuestController, SC v64.1): `osm_quests` holds every quest `createQuestsForBBox` made, of
every quest type, default-disabled ones too, before notes hide any (that happens when the map reads them). So:
  1. the table against the engine without --notes, per (type, element type, id) and position;
  2. the quests the app hides at note positions (truncated to 6 decimals) against the engine with --notes;
  3. the note quests (shouldShowAsQuest on the stored notes) against the engine's OsmNoteQuestType count.

Options: --serial (default emulator-5554), --package (default de.westnordost.streetcomplete.debug),
--engine (default main's installed engine), --zone (default: the emulator's persist.sys.timezone, read by pull).
Never touches docs/ or the repo's data: everything goes to --dir.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sqlite3
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MAIN = REPO.parent.parent.parent if REPO.parent.name == "worktrees" else REPO  # a worktree's main checkout
ADB = Path.home() / "AppData/Local/Android/Sdk/platform-tools/adb.exe"
JAVA_HOME = r"C:\Program Files\Android\Android Studio\jbr"
API = "https://api.openstreetmap.org/api/0.6/"
USER_AGENT = "sc-open-quests-app-check/1"
DB = "streetcomplete_v2.db"
ZOOM = 16
EARTH_RADIUS = 6371000.0
PADDING_M = 20.0  # ApplicationConstants.QUEST_FILTER_PADDING
NOTE_QUEST = "OsmNoteQuestType"
TYPES = {"node": "NODE", "way": "WAY", "relation": "RELATION"}


# --- SC's geometry, as in v64.1 (TilesRect.kt, SphericalEarthMath.kt, Double.kt) -----------------------------

def tile2lon(x: int) -> float:
    return 360.0 * x / (1 << ZOOM) - 180.0


def tile2lat(y: int) -> float:
    v = 180.0 / math.pi * math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / (1 << ZOOM))))
    return math.nextafter(v, -math.inf)


def tiles_bbox(left: int, top: int, right: int, bottom: int) -> tuple[float, float, float, float]:
    """TilesRect.asBoundingBox: (minLat, minLon, maxLat, maxLon)."""
    return (tile2lat(bottom + 1) + 1e-12, tile2lon(left), tile2lat(top), tile2lon(right + 1) - 1e-12)


def translate(lat: float, lon: float, distance: float, angle: float) -> tuple[float, float]:
    p1, l1, a1, s12 = math.radians(lat), math.radians(lon), math.radians(angle), distance / EARTH_RADIUS
    y = math.sin(p1) * math.cos(s12) + math.cos(p1) * math.sin(s12) * math.cos(a1)
    a = math.cos(p1) * math.cos(s12) - math.sin(p1) * math.sin(s12) * math.cos(a1)
    b = math.sin(s12) * math.sin(a1)
    return math.degrees(math.atan2(y, math.hypot(a, b))), math.degrees(l1 + math.atan2(b, a))


def enlarged(bbox, radius: float):
    s, w = translate(bbox[0], bbox[1], radius, 225.0)
    n, e = translate(bbox[2], bbox[3], radius, 45.0)
    return (s, w, n, e)


def trunc(v: float, decimals: int) -> float:
    f = 10.0 ** decimals
    return float(int(v * f)) / f


def api_bbox(bbox) -> str:
    """BoundingBox.toOsmApiString: lon,lat,lon,lat, each Double.format(7) (truncated, Kotlin's toString)."""
    s, w, n, e = bbox
    return ",".join(repr(trunc(v, 7)) for v in (w, s, e, n))


def in_box(bbox, lat: float, lon: float) -> bool:
    return bbox[0] <= lat <= bbox[2] and bbox[1] <= lon <= bbox[3]


# --- small helpers -----------------------------------------------------------------------------------------------

def adb(args: argparse.Namespace, *cmd: str, binary: bool = False):
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    out = subprocess.run([str(ADB), "-s", args.serial, *cmd], capture_output=True, env=env, check=True).stdout
    return out if binary else out.decode("utf-8", "replace").replace("\r", "").strip()


def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def load_state(d: Path) -> dict:
    p = d / "state.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save_state(d: Path, state: dict) -> None:
    write_text(d / "state.json", json.dumps(state, indent=1, sort_keys=True) + "\n")


def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=300) as r:
        dest.write_bytes(r.read())


# --- pull ---------------------------------------------------------------------------------------------------------

def cmd_pull(args: argparse.Namespace) -> None:
    d = args.dir
    d.mkdir(parents=True, exist_ok=True)
    state = load_state(d)
    state["deviceZone"] = adb(args, "shell", "getprop", "persist.sys.timezone")
    state["deviceClockMs"] = int(adb(args, "shell", "date", "+%s")) * 1000
    # the emulator's clock can lag the host's by minutes: the app's "today" is the device's, the API fetch the host's
    state["deviceSkewMs"] = state["deviceClockMs"] - int(time.time() * 1000)
    state["deviceLocale"] = adb(args, "shell", "getprop", "persist.sys.locale") or adb(args, "shell", "getprop", "ro.product.locale")
    try:
        state["appLocales"] = adb(args, "shell", "cmd", "locale", "get-app-locales", args.package)
    except subprocess.CalledProcessError:
        state["appLocales"] = None
    # stop the app so that SQLite's WAL is checkpointed; copy the WAL and SHM anyway
    adb(args, "shell", "am", "force-stop", args.package)
    time.sleep(1)
    for suffix in ("", "-wal", "-shm"):
        try:
            data = adb(args, "exec-out", "run-as", args.package, "cat", f"databases/{DB}{suffix}", binary=True)
        except subprocess.CalledProcessError:
            data = b""
        target = d / f"app{'.db' if not suffix else '.db' + suffix}"
        if data and not data.startswith(b"cat:"):
            target.write_bytes(data)
        elif target.exists():
            target.unlink()
    con = sqlite3.connect(d / "app.db")
    tiles = con.execute("select x, y, date from downloaded_tiles").fetchall()
    if not tiles:
        sys.exit("the app has downloaded no tiles")
    xs, ys, dates = [t[0] for t in tiles], [t[1] for t in tiles], {t[2] for t in tiles}
    left, right, top, bottom = min(xs), max(xs), min(ys), max(ys)
    full = (right - left + 1) * (bottom - top + 1)
    state["tiles"] = [left, top, right, bottom]
    state["tileCount"] = len(tiles)
    state["tilesFillRect"] = len(tiles) == full
    state["downloadDates"] = sorted(dates)
    state["downloadMs"] = max(dates)
    state["downloadIso"] = iso(max(dates))
    state["appQuests"] = con.execute("select count(*) from osm_quests").fetchone()[0]
    save_state(d, state)
    print(json.dumps({k: state[k] for k in ("tiles", "tileCount", "tilesFillRect", "downloadDates", "downloadIso",
                                            "deviceZone", "deviceLocale", "appLocales", "appQuests")}, indent=1))
    if len(dates) != 1 or not state["tilesFillRect"]:
        print("WARNING: more than one download or not one rectangle of tiles: the comparison assumes one download")


# --- fetch --------------------------------------------------------------------------------------------------------

def cmd_fetch(args: argparse.Namespace) -> None:
    d = args.dir
    state = load_state(d)
    if args.tiles:
        state["tiles"] = [int(v) for v in args.tiles.split(",")]
    box = tiles_bbox(*state["tiles"])
    padded = enlarged(box, PADDING_M)
    state["tilesBbox"], state["paddedBbox"] = box, padded
    state["fetchStartMs"] = int(time.time() * 1000)
    get(API + "map?bbox=" + api_bbox(padded), d / "map.osm")
    get(API + "notes?" + urllib.parse.urlencode({"bbox": api_bbox(box), "limit": 10000, "closed": 0}), d / "notes.xml")
    state["fetchEndMs"] = int(time.time() * 1000)
    save_state(d, state)
    print(f"fetched map {api_bbox(padded)} ({(d / 'map.osm').stat().st_size} bytes) and notes {api_bbox(box)}; "
          f"{gap_s(state):.0f} s after the app's download")


def gap_s(state: dict) -> float:
    """Seconds from the app's download (device clock) to the API fetch (host clock), skew removed."""
    download_host = state.get("downloadMs", state["fetchStartMs"]) - state.get("deviceSkewMs", 0)
    return (state["fetchStartMs"] - download_host) / 1000


# --- engine -------------------------------------------------------------------------------------------------------

def notes_from_xml(path: Path) -> list[dict]:
    """The API's notes as the planet dump's clip lines (tools/clip_notes.py), dropping notes without comments
    as NotesDownloader does."""
    notes = []
    for n in ET.parse(path).getroot().iter("note"):
        comments = []
        for c in n.find("comments").iter("comment"):
            item = {"action": c.findtext("action"), "timestamp": api_time(c.findtext("date"))}
            if c.findtext("uid"):
                item["uid"] = int(c.findtext("uid"))
            item["text"] = c.findtext("text") or ""
            comments.append(item)
        if not comments:
            continue
        notes.append({"id": int(n.findtext("id")), "lat": n.get("lat"), "lon": n.get("lon"),
                      "created": api_time(n.findtext("date_created")), "comments": comments})
    return sorted(notes, key=lambda x: x["id"])


def api_time(s: str) -> str:
    """'2026-11-28 18:00:00 UTC' -> '2026-11-28T18:00:00Z'"""
    return s.replace(" UTC", "Z").replace(" ", "T")


def cmd_engine(args: argparse.Namespace) -> None:
    d = args.dir.resolve()
    state = load_state(d)
    box = state["tilesBbox"]
    zone = args.zone or state.get("deviceZone") or "America/Toronto"
    today = state.get("downloadIso") or iso(state["fetchStartMs"])
    # PBF: sorted, with a replication timestamp in the header (the engine requires one; --today overrides it)
    pbf = d / "map.osm.pbf"
    subprocess.run(["osmium", "sort", "--overwrite", "-o", str(pbf), f"--output-header=osmosis_replication_timestamp={iso(state['fetchStartMs'])}",
                    str(d / "map.osm")], check=True)
    # the city: exactly the tile box, gated by position as the app (no countryCodes)
    s, w, n, e = box
    ring = [(s, w), (s, e), (n, e), (n, w), (s, w)]
    boundary = {"type": "relation", "id": 1, "members": [
        {"type": "way", "ref": 1, "role": "outer", "geometry": [{"lat": a, "lon": b} for a, b in ring]}]}
    write_text(d / "boundary.json", json.dumps(boundary) + "\n")
    city = {"cities": [{"id": "appbox", "name": "The app's download", "relation": 1, "adminLevel": 8,
                        "timeZone": zone, "boundary": "boundary.json", "region": "appcheck"}]}
    write_text(d / "city.json", json.dumps(city, indent=1) + "\n")
    notes = notes_from_xml(d / "notes.xml")
    header = {"schema": 1, "source": "api notes?bbox " + api_bbox(box), "sha256": "-", "until": iso(state["fetchEndMs"]),
              "bbox": [w, s, e, n], "poly": None, "notes": len(notes)}
    write_text(d / "notes.jsonl", "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in [header, *notes]))
    quests_file = MAIN / "data/quests/v64.1.json"
    names = [q["name"] for q in json.loads(quests_file.read_text(encoding="utf-8"))["quests"]]
    engine = Path(args.engine) if args.engine else MAIN / "engine/build/install/sc-open-quests-engine/bin/sc-open-quests-engine.bat"
    opts = f"-Xmx4g -Duser.timezone={zone} -Duser.language=en -Duser.country=CA"
    # "appbox": the area quests' map data box as the app's (SC moves the tile box's corners 20 m at 225 and 45
    # degrees, 14.142 m per axis, on a sphere of 6371 km; the engine pads by metres / 111,320 per degree), so that
    # quests whose answer depends on the box (LatLonRaster's cells start at its corner) see the app's box
    app_pad = PADDING_M / math.sqrt(2) * 111_320.0 / (EARTH_RADIUS * math.pi / 180)
    runs = (("plain", [], ""), ("notes", ["--notes", str(d / "notes.jsonl")], ""),
            ("appbox", [], f" -Dopenquests.areaPaddingM={app_pad:.4f}"))
    for run, extra, more in runs:
        env = dict(os.environ, JAVA_HOME=JAVA_HOME, JAVA_OPTS=opts + more)
        out = d / f"engine-{run}"
        out.mkdir(exist_ok=True)
        cmd = [str(engine), "count", "--pbf", str(pbf), "--quests", str(quests_file), "--cities", str(d / "city.json"),
               "--out", str(out), "--today", today, "--area-unit", "city",
               "--dump-matches", str(out / "matches.tsv"), "--dump-quests", ",".join(names), *extra]
        with open(out / "log.txt", "w", encoding="utf-8", newline="\n") as log:
            r = subprocess.run(cmd, cwd=str(d), env=env, stdout=log, stderr=subprocess.STDOUT)
        print(f"engine ({run}): exit {r.returncode}, log {out / 'log.txt'}")
        if r.returncode:
            sys.exit(1)
    state["engineToday"], state["engineZone"] = today, zone
    save_state(d, state)


# --- compare ------------------------------------------------------------------------------------------------------

def read_matches(path: Path) -> dict:
    res = {}
    with open(path, encoding="utf-8") as f:
        next(f)
        for line in f:
            q, t, i, _v, _ts, _c, lat, lon, _aged = line.rstrip("\n").split("\t")
            res[(q, TYPES[t], int(i))] = (float(lat), float(lon))
    return res


def api_versions(path: Path) -> dict:
    res = {}
    for el in ET.parse(path).getroot():
        if el.tag in TYPES:
            tags = {t.get("k"): t.get("v") for t in el.iter("tag")}
            res[(TYPES[el.tag], int(el.get("id")))] = (int(el.get("version")), tags)
    return res


def ignore_relation(tags: dict) -> bool:
    """ApplicationConstants.ignoreRelation (SC v64.1), as engine/src/main/kotlin/openquests/IgnoreRelation.kt."""
    t = tags.get("type")
    if t is None:
        return False
    if t == "route":
        return tags.get("route") != "ferry"
    return t in {"route_master", "superroute", "network", "disused:route", "boundary", "water", "waterway",
                 "watershed", "collection", "person", "power", "pipeline", "railway"}


QUESTION_MARKS = ["?", "¿", "\u037e", ";", "\u061f", "\u055e", "\u1367", "\ua60f", "\uff1f"]


def shows_as_quest(comments: list[dict]) -> bool:
    """OsmNoteQuestController.shouldShowAsQuest for a user who is not logged in, "show all notes" off."""
    def marker(c):
        t = (c.get("text") or "").lower()
        return "#surveyme" in t or "#surveyneeded" in t
    first = (comments[0].get("text") if comments else None) or ""
    question = any(first.rfind(m) != -1 for m in QUESTION_MARKS)
    return question or any(marker(c) for c in comments)


def cmd_compare(args: argparse.Namespace) -> None:
    d = args.dir.resolve()
    state = load_state(d)
    box = state["tilesBbox"]
    con = sqlite3.connect(d / "app.db")
    lines: list[str] = []
    say = lines.append

    app = {(q, t, i): (lat, lon) for q, i, t, lat, lon in
           con.execute("select quest_type, element_id, element_type, latitude, longitude from osm_quests")}
    plain = read_matches(d / "engine-plain/matches.tsv")
    noted = read_matches(d / "engine-notes/matches.tsv")
    say(f"tiles z16 {state['tiles']} = bbox {api_bbox(box)}; app download {state.get('downloadIso')} "
        f"(device zone {state.get('deviceZone')}, locale {state.get('deviceLocale')}, app locales {state.get('appLocales')!r}); "
        f"API fetch {iso(state['fetchStartMs'])}, {gap_s(state):.0f} s later (device clock {state.get('deviceSkewMs', 0) / 1000:+.0f} s off the host's); "
        f"engine --today {state.get('engineToday')} in {state.get('engineZone')}")
    outside = [k for k, (lat, lon) in app.items() if not in_box(box, lat, lon)]
    say(f"app quests: {len(app)} rows in osm_quests ({len(outside)} with a position outside the tile box)")

    # 0. same input?
    appv = {}
    for table, t in (("osm_nodes", "NODE"), ("osm_ways", "WAY"), ("osm_relations", "RELATION")):
        for i, v in con.execute(f"select id, version from {table}"):
            appv[(t, i)] = v
    apiv = api_versions(d / "map.osm")
    dropped = {k for k, (v, tags) in apiv.items() if k[0] == "RELATION" and ignore_relation(tags)}
    only_api = sorted(set(apiv) - set(appv) - dropped)
    only_app = sorted(set(appv) - set(apiv))
    changed = sorted(k for k in set(appv) & set(apiv) if appv[k] != apiv[k][0])
    say(f"\n== input: app database {len(appv)} elements, API answer {len(apiv)} ({len(dropped)} relations ignoreRelation drops)")
    say(f"   only in the API answer: {len(only_api)} {only_api[:20]}")
    say(f"   only in the app: {len(only_app)} {only_app[:20]}")
    say(f"   different version: {len(changed)} " + str([(k, appv[k], apiv[k][0]) for k in changed[:20]]))
    edited = set(only_api) | set(only_app) | set(changed)

    # 1. osm_quests against the engine without notes
    types = sorted({k[0] for k in app} | {k[0] for k in plain})
    say("\n== quests per type: app osm_quests vs engine (no notes)")
    say(f"{'quest type':40} {'app':>6} {'engine':>6} {'only app':>8} {'only eng':>8}")
    for qt in types:
        a = {k for k in app if k[0] == qt}
        e = {k for k in plain if k[0] == qt}
        mark = "" if a == e else "  <--"
        say(f"{qt:40} {len(a):6} {len(e):6} {len(a - e):8} {len(e - a):8}{mark}")
    say(f"{'total':40} {len(app):6} {len(plain):6} {len(set(app) - set(plain)):8} {len(set(plain) - set(app)):8}")
    say("\n== every difference (quest, element, position app / engine, element edited between the downloads?)")
    for k in sorted(set(app) ^ set(plain)):
        side = "only app   " if k in app else "only engine"
        pos = app.get(k) or plain.get(k)
        say(f"{side} {k[0]} {k[1].lower()}/{k[2]} at {pos[0]:.7f},{pos[1]:.7f}{'  EDITED' if (k[1], k[2]) in edited else ''}")
    moved = [(k, app[k], plain[k]) for k in set(app) & set(plain)
             if abs(app[k][0] - plain[k][0]) > 1e-7 or abs(app[k][1] - plain[k][1]) > 1e-7]
    say(f"\n== same quest, different position (> 1e-7 deg): {len(moved)}")
    for k, a, e in sorted(moved)[:50]:
        say(f"   {k[0]} {k[1].lower()}/{k[2]} app {a[0]:.7f},{a[1]:.7f} engine {e[0]:.7f},{e[1]:.7f}")
    appbox_file = d / "engine-appbox/matches.tsv"
    if appbox_file.exists():
        appbox = read_matches(appbox_file)
        say(f"\n== engine with the app's map data box (area padding 14 m instead of 1 km): {len(appbox)} quests; "
            f"only app {len(set(app) - set(appbox))}, only engine {len(set(appbox) - set(app))}")
        for k in sorted(set(app) ^ set(appbox)):
            say(f"   {'only app   ' if k in app else 'only engine'} {k[0]} {k[1].lower()}/{k[2]}")
        for k in sorted(set(plain) ^ set(appbox)):
            say(f"   box-dependent (1 km box {'has' if k in plain else 'lacks'} it): {k[0]} {k[1].lower()}/{k[2]}")

    # 2. notes
    app_notes = {}
    for nid, lat, lon, comments in con.execute("select note_id, latitude, longitude, comments from osm_notes"):
        app_notes[nid] = (lat, lon, json.loads(comments))
    api_notes = {x["id"]: x for x in notes_from_xml(d / "notes.xml")}
    say(f"\n== notes: app {len(app_notes)} {sorted(app_notes)}, API {len(api_notes)} {sorted(api_notes)}")
    hidden_pos = {(trunc(lat, 6), trunc(lon, 6)) for lat, lon, _ in app_notes.values()}
    app_visible = {k for k, (lat, lon) in app.items() if (trunc(lat, 6), trunc(lon, 6)) not in hidden_pos}
    say(f"   app quests at a note's position (hidden on the map): {len(app) - len(app_visible)}; "
        f"engine with --notes: {len(noted)} matches vs {len(plain)} without")
    say(f"   app after hiding vs engine --notes: only app {len(app_visible - set(noted))}, only engine {len(set(noted) - app_visible)}")
    app_note_quests = sorted(nid for nid, (_, _, cs) in app_notes.items()
                             if shows_as_quest([{"text": c.get("text")} for c in cs]))
    snap = sorted((d / "engine-notes/snapshots").glob("*.json"))
    eng_note = None
    if snap:
        s = json.loads(snap[-1].read_text(encoding="utf-8"))
        eng_note = find_count(s, NOTE_QUEST)
    say(f"   note quests: app (shouldShowAsQuest on osm_notes) {len(app_note_quests)} {app_note_quests}; engine {eng_note}")

    # the app's own log lines, if the debug build wrote them to its log table
    try:
        rows = con.execute("select message from logs where tag in ('Download', 'OsmQuestController', 'MapDataDownload', "
                           "'NotesDownload') order by timestamp").fetchall()
        if rows:
            say("\n== the app's log")
            for (m,) in rows:
                if "Found 0 quests" not in m:
                    say("   " + m)
    except sqlite3.Error:
        pass
    report = "\n".join(lines) + "\n"
    write_text(d / "report.txt", report)
    sys.stdout.buffer.write(report.encode("utf-8"))


def find_count(snapshot: dict, quest: str):
    """The open count of [quest] in the snapshot's one city, wherever DATA-FORMAT.md puts it."""
    def walk(o):
        if isinstance(o, dict):
            if quest in o:
                v = o[quest]
                return v.get("open", v) if isinstance(v, dict) else v
            for v in o.values():
                r = walk(v)
                if r is not None:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = walk(v)
                if r is not None:
                    return r
        return None
    return walk(snapshot)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("step", choices=["pull", "fetch", "engine", "compare"])
    p.add_argument("--dir", type=Path, required=True)
    p.add_argument("--serial", default="emulator-5554")
    p.add_argument("--package", default="de.westnordost.streetcomplete.debug")
    p.add_argument("--tiles", help="fetch: left,top,right,bottom z16 tiles instead of the pulled ones")
    p.add_argument("--engine")
    p.add_argument("--zone")
    args = p.parse_args()
    {"pull": cmd_pull, "fetch": cmd_fetch, "engine": cmd_engine, "compare": cmd_compare}[args.step](args)


if __name__ == "__main__":
    main()
