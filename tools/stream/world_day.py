"""One world day: the world state (WREC rows with places, world_state.py) moved from D-1 to D by a day's diff, every
quest (DESIGN.md, "Release 1: the world day"). The order is the store's:

  prepare(W, store, diff, D)   the diff read once; the old geometry of the changed ways looked up in generation D-1
                               (`tilestore ways`), which the store's next `update --prune-pairs` takes away; the node
                               places at D-1 and D; the state's rows of every changed key
  -- the store's update to D (planet_store_day.py's `update`, or `update_store` here in a rehearsal) --
  finish(day)                  the member ways of the changed relations at D; the cover (world_tier2) and its
                               rectangles; tier 1 (the touched elements through the engine with the cells and their
                               parts); tier 2 (the rectangles read from generations D-1 and D, the engine on each at its
                               own clock, only the recount's own changes applied: the delta form, here on WREC rows so
                               the place sets move with the records); notes (hidden flags at D, the note quests by the
                               engine); the counts per place at D; world.json's clock moves to D

`run` does all three for a rehearsal. The node places: a region's sparse index (stream.py nodes; its overlay moves with
each day) or the planet's dense node file, read only (the store's own `loc advance` moves it, after finish).
`check(W, oracle, work)` holds the state and its counts against a whole count of the same plan at D.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import notes_day as N  # noqa: E402
import day_cache as DC  # noqa: E402
import engine_room  # noqa: E402
import file_pool as FP  # noqa: E402
import place_counts as C  # noqa: E402
import placesets as P  # noqa: E402
import stream as S  # noqa: E402
import world_state as WS  # noqa: E402
import world_tier2 as T2  # noqa: E402

EXE = ROOT / "tilestore" / "target" / "release" / "tilestore.exe"
RING_M = 300.0
NOTE_QUEST = "OsmNoteQuestType"
engine_room.ROOM.stop_check = DC.check_pause   # an engine waiting for room stops waiting when PAUSE is placed


LOG_HOOK = None   # the loop's log (planet_store_day sets it): the lines logged by this module's default go there (H5)


def _log(msg):
    if LOG_HOOK is not None:
        LOG_HOOK(msg)
        return
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def write_replace(path: Path, text: str) -> None:
    """a file other steps read written whole: a temporary name beside it, then replaced (H3; as day_cache's markers)"""
    tmp = path.with_name(path.name + ".writing")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


# the cover's marker in t2/ names the files tier 2 and the day's record read from there: a marker whose files are gone
# is no marker, and the cover runs again (H7)
T2_FILES = {"codes": "codes.npy", "rects": "rects.npy", "cities": "cities.json"}
T2_NEEDS = tuple(T2_FILES)


def quiet(ahead_minutes: int = 0):
    """no wait: the world day kept out of the city run's window (world_cells.quiet, backfill_history.QUIET, 11:55-14:15
    local) while that run counted the cities at 12:15; its task was deleted on 2026-11-26 and the world's day counts the
    cities, so the window protects nothing and cost 11-27 2.4 h before the store's update (owner, 11-27: "Remove it").
    Kept as the one place a future window would go; the callers' ahead_minutes say how long each step runs"""
    return None


def files_of(w: Path) -> list[dict]:
    return json.loads((w / "plan.json").read_text(encoding="utf-8"))["files"]


def gens(store: Path) -> list[dict]:
    return json.loads((store / "store.json").read_text())["generations"]


def tilestore(*args, log=_log):
    t = time.time()
    r = subprocess.run([str(EXE), *map(str, args)], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"tilestore {args[0]} failed ({r.returncode}): {r.stderr[-2000:]}")
    log(f"tilestore {args[0]}: {time.time() - t:.1f} s")
    return r


def way_lookup(store: Path, ids: np.ndarray, out: Path, rels: np.ndarray | None = None, gen: int | None = None,
               log=_log) -> dict[int, list[int]]:
    """ways' refs in a generation (`tilestore ways`): id -> refs, for those found"""
    out.mkdir(parents=True, exist_ok=True)
    if not len(ids):
        return {}
    np.save(out / "ids-in.npy", np.asarray(ids, np.int64))
    args = ["ways", "--store", store, "--ids", out / "ids-in.npy", "--out", out]
    if rels is not None and len(rels):
        np.save(out / "rels-in.npy", np.asarray(rels, np.int64))
        args += ["--rels", out / "rels-in.npy"]
    if gen is not None:
        args += ["--gen", gen]
    tilestore(*args, log=log)
    wid, how, offs, refs = (np.load(out / f"{n}.npy") for n in ("ids", "how", "offs", "refs"))
    return {int(w): refs[offs[i]:offs[i + 1]].tolist() for i, w in enumerate(wid.tolist()) if how[i]}


def rows_of_keys(w: Path, keys: np.ndarray) -> np.ndarray:
    """every state row (key, lat, lon) of these keys, from each file's world-keys.npy and world.bin"""
    keys = np.unique(np.asarray(keys, np.int64))
    out = []
    for f in files_of(w):
        d = w / "files" / f["id"]
        fk = np.load(d / WS.WORLD_KEYS)
        if not len(fk):
            continue
        i = np.minimum(np.searchsorted(fk, keys), len(fk) - 1)
        hit = keys[fk[i] == keys]
        if not len(hit):
            continue
        r = np.fromfile(d / WS.WORLD_BIN, P.WREC)
        sel = r[WS.in_keys(r["key"], hit)]
        o = np.zeros(len(sel), T2.ROWPOS)
        for n in T2.ROWPOS.names:
            o[n] = sel[n]
        out.append(o)
    return np.concatenate(out) if out else np.zeros(0, T2.ROWPOS)


def old_rows_of(w: Path, keys: np.ndarray, pool: int | None = None) -> np.ndarray:
    """rows_of_keys, the files read FP.FILE_POOL at a time (world_tier2.old_rows, the same rows in the same order:
    tests/test_file_pool.py); a pool of 1 is rows_of_keys itself"""
    pool = FP.FILE_POOL if pool is None else pool
    if pool <= 1:
        return rows_of_keys(w, keys)
    return T2.old_rows(w, keys, dtype=P.WREC, name=WS.WORLD_BIN, keys_name=WS.WORLD_KEYS, workers=pool)


@dataclass
class Day:
    w: Path
    store: Path
    diff: Path
    today: str
    prev: str
    work: Path
    nodes: Path
    last_node: dict
    last_way: dict
    last_rel: dict
    old_refs: dict
    old_places: object
    new_places: object
    old_rows: np.ndarray
    gen_before: int
    ctx: object = None  # store_context.DayContext: asked at D-1 here, at D in finish (None: the context is not used)
    heap_gb: int = 8
    engine: Path | None = None
    log: object = _log
    T: dict = field(default_factory=dict)
    stats: dict = field(default_factory=dict)


def prepare(w: Path, store: Path, diff: Path, today: str, nodes: Path, work: Path, heap_gb: int = 8,
            engine: Path | None = None, log=_log, keep=None, use_context: bool = True) -> Day:
    """everything that needs the world at D-1: run it before the store's update. `keep(last_node, last_way,
    last_rel, old_places, new_places, old_refs)` narrows the diff (a rehearsal on a clip: `clip_keep`)"""
    meta = json.loads((w / WS.WORLD_META).read_text(encoding="utf-8"))
    if diff.name in meta["applied"]:
        raise SystemExit(f"{diff.name} applied before")
    work.mkdir(parents=True, exist_ok=True)
    T = {}
    t = time.time()
    last_node, last_way, last_rel, _ = S.read_diff(diff)
    T["read diff"] = time.time() - t
    log(f"{diff.name}: {len(last_node):,} nodes, {len(last_way):,} ways, {len(last_rel):,} relations; {T['read diff']:.0f} s")
    t = time.time()
    g0 = gens(store)[-1]["gen"]
    old_refs = way_lookup(store, np.fromiter(last_way, np.int64, len(last_way)), work / "ways-old",
                          rels=np.fromiter(last_rel, np.int64, len(last_rel)), log=log)
    T["old ways"] = time.time() - t
    t = time.time()
    overlay = {n: (v[4] if v[2] else None) for n, v in last_node.items()}
    if nodes.is_file():  # the planet's dense node file, read only
        old_places, new_places = T2.NodeFile(nodes), T2.NodeFile(nodes, overlay=overlay)
    else:  # a region's sparse index, at D-1 until this day saves its overlay
        old_places, new_places = T2.SparsePlaces(nodes), T2.SparsePlaces(nodes, extra=overlay)
    if keep is not None:  # a rehearsal on a clip: only what the clip's extract would hold of the planet's diff
        n0, w0, r0 = len(last_node), len(last_way), len(last_rel)
        last_node, last_way, last_rel = keep(last_node, last_way, last_rel, old_places, new_places, old_refs)
        overlay = {n: (v[4] if v[2] else None) for n, v in last_node.items()}
        if nodes.is_file():
            new_places = T2.NodeFile(nodes, overlay=overlay)
        else:
            new_places = T2.SparsePlaces(nodes, extra=overlay)
        log(f"kept for the clip: {len(last_node):,} of {n0:,} nodes, {len(last_way):,} of {w0:,} ways, "
            f"{len(last_rel):,} of {r0:,} relations")
    keys = T2.changed_keys(last_node, last_way, last_rel)
    T["places and old rows"] = time.time() - t
    ctx = None
    if use_context:
        # the store's answers at D-1 (DayContext.before, BEFORE the update: a generation's pairs go at the next
        # update): old tags, holding relations, containers, the roads under changed bridges, moved nodes' ways
        import store_context as SC
        t = time.time()
        ctx = SC.DayContext.before(EXE, store, g0, last_node, last_way, last_rel, old_places, work / "context",
                                   T2.contained_kind, T2.wanted_relation, log=log, over_road=T2.over_road)
        held = np.array(sorted(ctx.held_by(ctx.b)), np.int64)
        if len(held):  # a relation holding a changed way: its rows at its old quest point (its centre moves)
            keys = np.union1d(keys, held * 4 + 2)
        T["store context before"] = time.time() - t
    t = time.time()
    rows = old_rows_of(w, keys)
    T["places and old rows"] += time.time() - t
    log(f"old ways: {len(old_refs):,} of {len(last_way):,} found at generation {g0}; old rows {len(rows):,} of "
        f"{len(keys):,} changed keys")
    return Day(w, store, diff, today, meta["clock"], work, nodes, last_node, last_way, last_rel, old_refs, old_places,
               new_places, rows, g0, ctx, heap_gb, engine, log, T, {"changedKeys": int(len(keys)), "oldRows": int(len(rows))})


def save_day(day: Day, path: Path) -> None:
    """the prepared day on disk, so `finish` can be run again after the store's update (which takes generation D-1's
    way pairs away: `prepare` cannot run a second time). The node places are not saved (the planet's are a memmap of
    the whole node file): `load_day` opens them again from `day.nodes` with the diff's overlay."""
    import pickle
    state = {k: v for k, v in day.__dict__.items() if k not in ("old_places", "new_places", "log")}
    tmp = path.with_suffix(".writing")
    with open(tmp, "wb") as f:
        pickle.dump(state, f, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, path)


def load_day(path: Path, log=_log) -> Day:
    import pickle
    with open(path, "rb") as f:
        state = pickle.load(f)
    nodes = state["nodes"]
    overlay = {n: (v[4] if v[2] else None) for n, v in state["last_node"].items()}
    if nodes.is_file():
        old_places, new_places = T2.NodeFile(nodes), T2.NodeFile(nodes, overlay=overlay)
    else:
        old_places, new_places = T2.SparsePlaces(nodes), T2.SparsePlaces(nodes, extra=overlay)
    return Day(**state, old_places=old_places, new_places=new_places, log=log)


def clip_keep(polygon: Path):
    """the part of a planet diff a clip's extract (osmium, complete ways) would hold: nodes inside the polygon at D-1
    or D; ways with a node inside at D, or that the clip store held at D-1, and all their nodes; relations with a kept
    member or held before (approximated by a kept member: the store's relation lookup is not asked)"""
    import shapely
    from shapely.geometry import shape
    gj = json.loads(Path(polygon).read_text(encoding="utf-8"))
    geom = (shapely.union_all([shape(f["geometry"]) for f in gj["features"]]) if "features" in gj
            else shape(gj.get("geometry", gj)))
    shapely.prepare(geom)

    def inside(p):
        ok = np.isfinite(p).all(axis=1)
        out = np.zeros(len(p), bool)
        if ok.any():
            out[ok] = shapely.contains_xy(geom, p[ok, 1], p[ok, 0])
        return out

    def keep(last_node, last_way, last_rel, old_places, new_places, old_refs):
        nid = np.fromiter(last_node, np.int64, len(last_node))
        kn = set(nid[inside(new_places.places(nid)) | inside(old_places.places(nid))].tolist())
        # every way's refs at once: one place lookup and one polygon test, reduced per way
        wids = list(last_way)
        lens = np.array([len(last_way[w_][4] or []) for w_ in wids], np.int64)
        allrefs = np.fromiter((r for w_ in wids for r in (last_way[w_][4] or [])), np.int64, int(lens.sum()))
        hit = inside(new_places.places(allrefs)) if len(allrefs) else np.zeros(0, bool)
        starts = np.concatenate([[0], np.cumsum(lens)[:-1]]) if len(lens) else np.zeros(0, np.int64)
        any_in = np.zeros(len(wids), bool)
        nz = lens > 0
        if nz.any():
            any_in[nz] = np.maximum.reduceat(hit, starts[nz])
        kw = set()
        for k, wid in enumerate(wids):
            if any_in[k] or wid in old_refs:
                kw.add(wid)
                kn.update(r for r in (last_way[wid][4] or []) if r in last_node)
        kr = {rid for rid, (_, _, ms) in last_rel.items()
              if any((t == "n" and r in kn) or (t == "w" and (r in kw or r in old_refs)) for t, r in ms)}
        return ({n: last_node[n] for n in kn}, {w_: last_way[w_] for w_ in kw}, {r: last_rel[r] for r in kr})

    return keep


def update_store(day: Day, before_clip: Path | None = None, polygon: Path | None = None, before_loc: Path | None = None):
    """the store's own update to D (a rehearsal's; on the planet planet_store_day.py does it)"""
    t = time.time()
    args = ["update", "--store", day.store, "--diff", day.diff, "--day", day.today[:10], "--prune-pairs"]
    args += ["--before", before_clip] if before_clip else ["--before-loc", before_loc]
    args += ["--polygon", polygon] if polygon else ["--world"]
    tilestore(*args, log=day.log)
    day.T["store update"] = time.time() - t


# --- the engine and the rows ----------------------------------------------------------------------------------

def rect_to_cell(rows: np.ndarray, sets: P.PlaceSets) -> np.ndarray:
    """a rectangle city's pseudo part `city:<cell>-<k>` (the engine adds each city holding a record) as its cell's
    `city:<cell>`, so a cell's totals keep coming from one part"""
    import re
    u = np.unique(rows["place"])
    m = {}
    for s_ in u.tolist():
        ids = sets.ids_of(s_)
        new = [re.sub(r"^(city:.+)-\d+$", r"\1", i) for i in ids]
        m[s_] = s_ if new == ids else sets.intern(new)
    if any(k != v for k, v in m.items()):
        lut_k = np.array(list(m), np.uint32)
        lut_v = np.array([m[k] for k in m.keys()], np.uint32)
        rows["place"] = lut_v[np.searchsorted(lut_k, rows["place"])]
    return rows


def engine_dump(day: Day, pbf: Path, out: Path, clock: str, cities: Path, parts: Path, area_pass: bool,
                extra_opts: str = "", mark_extra: dict | None = None) -> Path:
    """one engine run, its state dump's path (thread-safe: the engine is passed, not set on `stream`). Its output
    is kept across a stop (day_cache): with a marker in `out` for this clock the engine is not run again; without
    one `out` is emptied first. `mark_extra`: more for the marker (tier 2: the size of the map data it read)"""
    key = engine_key(day, out)
    rec = DC.done(out, clock, needs=("dump", "side"))
    if rec is not None:
        return out / rec["dump"]
    DC.check_pause(f"engine {key}")
    DC.clear(out)
    quiet(20)
    t0 = time.time()
    dump = _engine_dump(day, pbf, out, clock, cities, parts, area_pass, extra_opts, key)
    DC.mark(out, {"clock": clock, "dump": dump.name, "side": dump.name + ".json", "opts": extra_opts,
                  "engine": str(day.engine), "seconds": round(time.time() - t0, 1), **(mark_extra or {})})
    return dump


def _engine_dump(day: Day, pbf: Path, out: Path, clock: str, cities: Path, parts: Path, area_pass: bool,
                 extra_opts: str, key: str) -> Path:
    # its heap from what it used on the last kept days (the day's with no history, or with SCOQ_ROOM_SIZED=0)
    heap = engine_room.heap_for(day.w, day.today, key, day.heap_gb)

    def run(heap_gb, on_start, more):
        return S.engine(pbf, out, clock, cities, "UTC", None, area_pass=area_pass, heap_gb=heap_gb, base=ROOT,
                        extra_opts=" ".join(o for o in (extra_opts, more) if o), parts=parts,
                        parts_cache=P.parts_cache(day.w), exe=day.engine, on_start=on_start)

    # in only when the commit charge holds this engine beside the engines alive (four died together on 2026-11-23);
    # one that fails for memory on less than the day's heap runs once more on the day's
    return engine_room.in_room(run, out, key, heap, day.heap_gb, day.log, cwd=ROOT)


def engine_rows(day: Day, pbf: Path, out: Path, clock: str, cities: Path, parts: Path, area_pass: bool,
                sets: P.PlaceSets, names: list[str], extra_opts: str = "", rects: bool = False) -> np.ndarray:
    return dump_rows(engine_dump(day, pbf, out, clock, cities, parts, area_pass, extra_opts), sets, names, rects)


# Tier 2's recount runs one engine per group of rectangles, not one for the day: on a planet day one run would hold
# 128,544 rectangles over about 290,000 km2 of padded map data. A group is one plan file's rectangles (their cells
# share the file's parts), cut further where its padded area passes T2_GROUP_KM2. Engines run T2_WORKERS at a time;
# their dumps are ingested in group order, so the place-set numbering does not depend on which engine ends first.
T2_GROUP_KM2 = float(os.environ.get("WORLD_T2_GROUP_KM2", "inf"))
T2_WORKERS = int(os.environ.get("WORLD_T2_WORKERS", "1"))


def padded_km2(box, ring_m: float = RING_M) -> float:
    """a rectangle city's box (s, w, n, e) grown by the map data's ring on every side, in km2"""
    s, w_, n, e = box
    lat = np.radians((s + n) / 2)
    pad = 2 * ring_m / 1000
    return float(((n - s) * 111.32 + pad) * ((e - w_) * 111.32 * np.cos(lat) + pad))


def rect_groups(cities: Path, out: Path, cap_km2: float = T2_GROUP_KM2, ring_m: float = RING_M) -> list[tuple[str, Path]]:
    """the rectangle cities (ids `f<N>c<M>-<k>`) split per plan file, a file cut where its padded area passes cap_km2;
    one cities file each under out/<group>/, in plan-file order"""
    import re
    by: dict[str, list] = defaultdict(list)
    for e in json.loads(cities.read_text(encoding="utf-8"))["cities"]:
        m = re.match(r"(f\d+)c", e["id"])
        if not m:
            raise SystemExit(f"{cities}: {e['id']} is not a rectangle city of a plan file")
        by[m.group(1)].append(e)
    groups: list[tuple[str, list]] = []
    for f in sorted(by, key=lambda s: int(s[1:])):
        chunks, cur, km2 = [], [], 0.0
        for e in by[f]:  # in the file's order, cell by cell
            a = padded_km2(e["box"], ring_m)
            if cur and km2 + a > cap_km2:
                chunks.append(cur)
                cur, km2 = [], 0.0
            cur.append(e)
            km2 += a
        chunks.append(cur)
        groups += [(f if len(chunks) == 1 else f"{f}-{i}", c) for i, c in enumerate(chunks)]
    res = []
    for gid, cs in groups:
        d = out / gid
        d.mkdir(parents=True, exist_ok=True)
        (d / "cities.json").write_text(json.dumps({"cities": cs}), encoding="utf-8")
        res.append((gid, d / "cities.json"))
    return res


# A group's map data goes once its engine has run (a planet day's is about 8 GB a date); WORLD_T2_KEEP_PBF=1 keeps it
# for a diagnosis (an engine run again on the same read).
T2_KEEP_PBF = os.environ.get("WORLD_T2_KEEP_PBF") == "1"


def read_blobs(env=None) -> list[str]:
    """`tilestore read`'s --blobs for tier 2's map data, from SCOQ_READ_BLOBS. Unset means zlib1 (since 2026-12-05:
    cheaper to write, larger on disk until the group's engine has run; the engine reads it to the same rows); raw
    writes blobs not deflated; zlib6 passes nothing, the old behaviour, which a binary from before the flag also
    gives; anything else stops the run with the reason"""
    v = ((os.environ if env is None else env).get("SCOQ_READ_BLOBS") or "").strip() or "zlib1"
    if v == "zlib6":
        return []
    if v in ("zlib1", "raw"):
        return ["--blobs", v]
    raise SystemExit(f"SCOQ_READ_BLOBS={v!r}: it is zlib1 (the default), zlib6 (the old default) or raw")


read_blobs()  # at import: a wrong value stops the loop before a day is taken, not at tier 2 after the store's update


def _engine_then_drop(day: Day, pbf: Path, out: Path, clock: str, cities: Path, parts: Path, opts: str,
                      mb: float = 0.0) -> Path:
    dump = engine_dump(day, pbf, out, clock, cities, parts, True, opts, mark_extra={"pbf MB": round(mb, 3)})
    if not T2_KEEP_PBF:
        pbf.unlink()
    return dump


def rect_rows(day: Day, cities: Path, parts: Path, gen: int, clock: str, stamp: str, which: str, out: Path,
              sets: P.PlaceSets, names: list[str], opts: str, workers: int = T2_WORKERS,
              cap_km2: float = T2_GROUP_KM2) -> tuple[np.ndarray, dict]:
    """the rectangles recounted on one generation of the store at one clock, group by group: each group's map data
    read on its own (`tilestore read`), its engines `workers` at a time, the rows ingested in group order. A group
    whose engine output is kept from a run that stopped (day_cache) is neither read nor run again"""
    from concurrent.futures import Future, ThreadPoolExecutor
    gs = rect_groups(cities, out, cap_km2)
    blobs = read_blobs()
    st = {"groups": len(gs), "read s": 0.0, "pbf MB": 0.0, "kept": 0}
    with ThreadPoolExecutor(max(1, workers)) as ex:
        futs = []
        for gid, cf in gs:  # reads one at a time (the reader uses the threads), engines start as their read lands
            kept = DC.done(cf.parent / which, clock, needs=("dump", "side"))
            if kept is not None:
                f = Future()
                f.set_result((cf.parent / which / kept["dump"], 0.0))
                st["pbf MB"] += kept.get("pbf MB", 0.0)
                st["kept"] += 1
                futs.append((gid, kept.get("pbf MB", 0.0), f))
                continue
            DC.check_pause(f"tier 2 {which}: the read of group {gid}")
            pbf = cf.parent / f"{which}.osm.pbf"
            t = time.time()
            tilestore("read", "--store", day.store, "--gen", gen, "--cities", cf, "--base", ROOT, "--ring",
                      f"{RING_M:.0f}", "--out", pbf, "--stamp", stamp, *blobs, log=day.log)
            st["read s"] += time.time() - t
            mb = pbf.stat().st_size / 1e6
            st["pbf MB"] += mb
            if read_was_empty(pbf):
                # no tile under the group's boxes and their ring at this generation: no element, so no quest there,
                # and the engine refuses a file with no data (12-07, f71 old: one box in the Yukon mapped on 12-06)
                st["empty"] = st.get("empty", 0) + 1
                if day.log:
                    day.log(f"tier 2 {which}: group {gid} read no tiles at generation {gen}; no engine, no rows")
                if not T2_KEEP_PBF:
                    pbf.unlink()
                f = Future()
                f.set_result((None, 0.0))
                futs.append((gid, mb, f))
                continue
            futs.append((gid, mb, ex.submit(_engine_timed, day, pbf, cf.parent / which, clock, cf, parts, opts, mb)))
        dumps = []
        for i, (gid, mb, f) in enumerate(futs, 1):  # a line per group: tier 2 was hours without one
            d, s = f.result()
            if d is not None:
                dumps.append(d)
            if day.log and s:
                day.log(f"tier 2 {which}: group {gid} ({mb:,.0f} MB) engine {s:.0f} s; {i} of {len(futs)} done")
    if day.log:
        if st["kept"]:
            day.log(f"tier 2 {which}: {st['kept']} of {len(gs)} groups kept from a run that stopped")
        day.log(engine_room.ROOM.phase_line(f"tier 2 {which}"))
    rows = [dump_rows(d, sets, names, rects=True) for d in dumps]
    st = {k: round(v, 1) if isinstance(v, float) else v for k, v in st.items()}
    return (np.unique(np.concatenate(rows)) if rows else np.zeros(0, P.WREC)), st


def read_was_empty(pbf: Path) -> bool:
    """`tilestore read` found no tile and wrote no element (its <pbf>.json says so); a read without that file, or
    with any element, is not empty"""
    try:
        r = json.loads(Path(str(pbf) + ".json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return (isinstance(r, dict) and r.get("tiles") == 0
            and all(r.get(k) == 0 for k in ("nodes", "ways", "relations")))


def _engine_timed(*args) -> tuple[Path, float]:
    t = time.time()
    return _engine_then_drop(*args), time.time() - t


# Both sides of a tier 2 group in one engine launch (design/topics/speed-after-release-1-the-build-plan.md, 2b): a
# group's rectangles, boundaries and parts are the same at D-1 and at D, only the map data and the clock differ, so
# the engine's `jobs` counts D-1 and then D in one JVM and keeps the registry, the cities, the parts and its indexes
# over them for the second count (engine Main.kt). On by default since 2026-12-21 (speed step 6; the scheduled task
# sets no variables); SCOQ_T2_PAIRED=0 is the two phases, every D-1 engine and then every D engine, unchanged. It needs
# an engine built with `jobs` (installed 2026-12-20). What a day keeps is the same either way: a dump, a log and a marker per side (day_cache), the names
# t2/groups/<f>/old and /new in engines.json, the rows ingested D-1 first and in group order.
T2_PAIRED = (os.environ.get("SCOQ_T2_PAIRED") or "1").strip() != "0"
# A pair's two map data files stand on disk until its launch has ended, so the reads go at most this many groups
# ahead of the engines. The two phases let them run ahead freely: on the Europe rehearsal day, where a read takes
# 2 s, 14 or 15 of a date's 16 files stood at once; on a planet day the reads set the pace (2,950 s of tier 2's
# 3,300 s on 2026-11-30) and few wait. With T2_WORKERS engines at once, at most T2_WORKERS + T2_PAIR_AHEAD groups'
# files exist, two each.
T2_PAIR_AHEAD = int(os.environ.get("WORLD_T2_PAIR_AHEAD", "2"))
T2_SIDES = ("old", "new")   # the order of a pair's jobs, and of the ingest: D-1, then D


def engine_key(day: Day, out: Path) -> str:
    """the engine's name in the day's work, as day_metrics.harvest writes it: t1/f12, t2/groups/f12/old"""
    try:
        return out.resolve().relative_to(day.work.resolve()).as_posix()
    except ValueError:
        return f"{out.parent.name}/{out.name}"


def engine_pair(day: Day, g: Path, sides: dict, cities: Path, parts: Path, opts: str, mb: dict) -> tuple[dict, dict]:
    """a group's two engines as the jobs of one launch, D-1 then D: each side's dump path and its seconds. `sides`:
    side -> (generation, clock, stamp); `g`: the group's folder, holding <side>.osm.pbf, and after this <side>/ as a
    lone engine leaves it (engine.log, the dump, given.json, cpu.json) with its marker. A side whose job ended well
    is marked whatever became of the other (the engine's job.json says so: its dump and side file were closed
    before it), so a day that stops in the second job runs only that side again, as a lone engine"""
    outs = {w: g / w for w in T2_SIDES}
    keys = {w: engine_key(day, outs[w]) for w in T2_SIDES}
    DC.check_pause(f"engines {keys['old']} and new")
    for o in outs.values():
        DC.clear(o)
    quiet(20)
    t0 = time.time()
    # one JVM for both: the larger of the heaps the two would get on their own
    heap = max(engine_room.heap_for(day.w, day.today, keys[w], day.heap_gb) for w in T2_SIDES)

    def run(heap_gb, on_start, more, left):
        jobs = [{"pbf": g / f"{w}.osm.pbf", "out": outs[w], "today": sides[w][1], "cities": cities, "parts": parts,
                 "parts_cache": P.parts_cache(day.w)} for w in T2_SIDES if outs[w] in left]
        return S.engine_jobs(jobs, g / "pair", "UTC", True, heap_gb=heap_gb, base=ROOT,
                             extra_opts=" ".join(o for o in (opts, more) if o), exe=day.engine, on_start=on_start)

    secs = {}
    try:
        engine_room.in_room_jobs(run, [outs[w] for w in T2_SIDES], g / "pair.log", f"{keys['old']}+new", heap,
                                 day.heap_gb, day.log, cwd=ROOT)
    finally:
        last = t0
        for w in T2_SIDES:
            d = S.job_done(outs[w])
            if d is None or not (outs[w] / "state.bin").exists() or not (outs[w] / "state.bin.json").exists():
                continue
            ended = (outs[w] / S.JOB_DONE).stat().st_mtime
            secs[w] = max(0.0, ended - last)   # the first also has the wait for room, as a lone engine's seconds do
            last = max(last, ended)
            DC.mark(outs[w], {"clock": sides[w][1], "dump": "state.bin", "side": "state.bin.json", "opts": opts,
                              "engine": str(day.engine), "seconds": round(secs[w], 1), "pbf MB": round(mb[w], 3),
                              "launch": f"job {d['job']} of {d['of']}"})
    return {w: outs[w] / "state.bin" for w in T2_SIDES}, secs


def _engines_then_drop(day: Day, g: Path, todo: list[str], sides: dict, cities: Path, parts: Path, opts: str,
                       mb: dict) -> tuple[dict, dict]:
    """a group's engines for the sides in `todo`, then their map data dropped: both as one launch, one as the lone
    engine the two phases run (the other side is kept from a run that stopped)"""
    if len(todo) == 1:
        w = todo[0]
        t = time.time()
        dump = _engine_then_drop(day, g / f"{w}.osm.pbf", g / w, sides[w][1], cities, parts, opts, mb[w])
        return {w: dump}, {w: time.time() - t}
    dumps, secs = engine_pair(day, g, sides, cities, parts, opts, mb)
    if not T2_KEEP_PBF:
        for w in T2_SIDES:
            (g / f"{w}.osm.pbf").unlink()
    return dumps, secs


def rect_rows_paired(day: Day, cities: Path, parts: Path, old: tuple, new: tuple, out: Path, sets: P.PlaceSets,
                     names: list[str], opts: str, workers: int = T2_WORKERS, cap_km2: float = T2_GROUP_KM2,
                     ahead: int = T2_PAIR_AHEAD) -> tuple[np.ndarray, dict, np.ndarray, dict]:
    """rect_rows for both dates at once: `old` and `new` are (generation, clock, stamp). Group by group both map data
    files are read (`tilestore read`, one at a time) and one engine launch counts D-1 and then D (engine_pair),
    `workers` launches at a time, the reads at most `ahead` groups in front of them. The rows are ingested as the
    two phases ingest them: every group's D-1 dump in group order, then every group's D dump. A side whose output
    is kept from a run that stopped (day_cache) is neither read nor run again; a group with one side kept runs the
    other as a lone engine; so does one with a side whose read found no tile (read_was_empty): that side has no engine
    and no rows. What comes back is what rect_rows gives for `old`, then what it gives for `new`"""
    import threading
    from concurrent.futures import Future, ThreadPoolExecutor
    sides = {"old": old, "new": new}
    gs = rect_groups(cities, out, cap_km2)
    blobs = read_blobs()
    st = {w: {"groups": len(gs), "read s": 0.0, "pbf MB": 0.0, "kept": 0} for w in T2_SIDES}
    room = threading.BoundedSemaphore(max(1, workers) + max(0, ahead))
    with ThreadPoolExecutor(max(1, workers)) as ex:
        futs = []
        for gid, cf in gs:
            g = cf.parent
            kept = {w: DC.done(g / w, sides[w][1], needs=("dump", "side")) for w in T2_SIDES}
            todo = [w for w in T2_SIDES if kept[w] is None]
            mb = {w: kept[w].get("pbf MB", 0.0) for w in T2_SIDES if kept[w] is not None}
            for w in mb:
                st[w]["pbf MB"] += mb[w]
                st[w]["kept"] += 1
            have = {w: g / w / kept[w]["dump"] for w in mb}
            if not todo:
                f = Future()
                f.set_result(({}, {}))
                futs.append((gid, mb, have, f))
                continue
            DC.check_pause(f"tier 2: the read of group {gid}")
            room.acquire()   # until this group's engines have ended: its files are on disk that long
            try:
                DC.check_pause(f"tier 2: the read of group {gid}")
                for w in todo:
                    gen, _, stamp = sides[w]
                    pbf = g / f"{w}.osm.pbf"
                    t = time.time()
                    tilestore("read", "--store", day.store, "--gen", gen, "--cities", cf, "--base", ROOT, "--ring",
                              f"{RING_M:.0f}", "--out", pbf, "--stamp", stamp, *blobs, log=day.log)
                    st[w]["read s"] += time.time() - t
                    mb[w] = pbf.stat().st_size / 1e6
                    st[w]["pbf MB"] += mb[w]
                # no tile at that generation: no quest there, and the engine refuses a file with no data (rect_rows)
                empty = [w for w in todo if read_was_empty(g / f"{w}.osm.pbf")]
                for w in empty:
                    st[w]["empty"] = st[w].get("empty", 0) + 1
                    if day.log:
                        day.log(f"tier 2 {w}: group {gid} read no tiles at generation {sides[w][0]}; no engine, no rows")
                    if not T2_KEEP_PBF:
                        (g / f"{w}.osm.pbf").unlink()
                todo = [w for w in todo if w not in empty]
                if todo:
                    f = ex.submit(_engines_then_drop, day, g, todo, sides, cf, parts, opts, dict(mb))
                else:
                    f = Future()
                    f.set_result(({}, {}))
            except BaseException:
                room.release()
                raise
            f.add_done_callback(lambda _f: room.release())
            futs.append((gid, mb, have, f))
        dumps = {w: [] for w in T2_SIDES}
        for i, (gid, mb, have, f) in enumerate(futs, 1):  # a line per group: tier 2 was hours without one
            ran, secs = f.result()
            for w in T2_SIDES:
                if w in ran or w in have:   # neither: its read was empty
                    dumps[w].append(ran[w] if w in ran else have[w])
            if day.log and secs:
                day.log(f"tier 2: group {gid} ({' + '.join(f'{mb[w]:,.0f}' for w in T2_SIDES)} MB) engines "
                        f"{' + '.join(f'{secs[w]:.0f}' if w in secs else 'kept' if w in have else 'none' for w in T2_SIDES)} s; "
                        f"{i} of {len(futs)} done")
    if day.log:
        for w in T2_SIDES:
            if st[w]["kept"]:
                day.log(f"tier 2 {w}: {st[w]['kept']} of {len(gs)} groups kept from a run that stopped")
        day.log(engine_room.ROOM.phase_line("tier 2"))
    res = []
    for w in T2_SIDES:   # D-1's rows ingested before D's, each in group order: the place sets number as in two phases
        rows = [dump_rows(d, sets, names, rects=True) for d in dumps[w]]
        res.append(np.unique(np.concatenate(rows)) if rows else np.zeros(0, P.WREC))
        res.append({k: round(v, 1) if isinstance(v, float) else v for k, v in st[w].items()})
    return tuple(res)


def dump_rows(dump: Path, sets: P.PlaceSets, names: list[str], rects: bool = False) -> np.ndarray:
    side = json.loads(Path(str(dump) + ".json").read_text(encoding="utf-8"))
    n0 = len(names)
    rows = WS.renumber(P.ingest(dump, sets), side["quests"], names)
    if len(names) != n0:
        raise SystemExit("the engine's quests are not the seed's")
    if rects:
        rows = rect_to_cell(rows, sets)
    rows = np.unique(rows)
    notes_q = [i for i, n in enumerate(names) if n == NOTE_QUEST]
    return rows[~np.isin(rows["quest"], notes_q)] if notes_q else rows


def codes_of(r: np.ndarray) -> np.ndarray:
    return r["key"] * 1024 + r["quest"].astype(np.int64)


def groups(a: np.ndarray) -> dict[int, tuple]:
    g = defaultdict(list)
    for c, b in zip(codes_of(a).tolist(), (a[i].tobytes() for i in range(len(a)))):
        g[c].append(b)
    return {c: tuple(sorted(v)) for c, v in g.items()}


def _mix(x: np.ndarray) -> np.ndarray:
    """splitmix64's finaliser, on uint64 arrays (wrapping)"""
    x = x ^ (x >> np.uint64(30))
    x = x * np.uint64(0xBF58476D1CE4E5B9)
    x = x ^ (x >> np.uint64(27))
    x = x * np.uint64(0x94D049BB133111EB)
    return x ^ (x >> np.uint64(31))


def group_prints(a: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """per (element, quest) code, in code order: the codes and a fingerprint of the group's rows as a multiset (row
    count and two sums of a 64-bit hash of each row's bytes). Two groups with the same fingerprint hold the same rows
    but for a hash collision (about 2**-128): `groups` without a Python object per row (a planet day's recount is
    tens of millions of rows a date)"""
    if not len(a):
        return np.zeros(0, np.int64), np.zeros((0, 3), np.uint64)
    n = len(a)
    words = np.zeros((n, 32), np.uint8)
    words[:, :a.dtype.itemsize] = np.ascontiguousarray(a).view(np.uint8).reshape(n, a.dtype.itemsize)
    words = words.view(np.uint64)  # (n, 4)
    with np.errstate(over="ignore"):
        hs = []
        for seed in (0x9E3779B97F4A7C15, 0xD1B54A32D192ED03):
            h = np.full(n, seed, np.uint64)
            for j in range(words.shape[1]):
                h = _mix(h ^ words[:, j])
            hs.append(h)
    c = codes_of(a)
    o = np.argsort(c, kind="stable")
    cs = c[o]
    starts = np.flatnonzero(np.concatenate([[True], cs[1:] != cs[:-1]]))
    fp = np.zeros((len(starts), 3), np.uint64)
    fp[:, 0] = np.diff(np.append(starts, n)).astype(np.uint64)
    with np.errstate(over="ignore"):
        for k, h in enumerate(hs):
            fp[:, k + 1] = np.add.reduceat(h[o], starts)
    return cs[starts], fp


def changed_groups(old: np.ndarray, new: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """the (element, quest) codes whose rows differ between the two recounts, sorted; and for each, whether the old
    and the new recount hold the group at all"""
    co, fo = group_prints(old)
    cn, fn = group_prints(new)
    both, io, in_ = np.intersect1d(co, cn, assume_unique=True, return_indices=True)
    differ = both[(fo[io] != fn[in_]).any(axis=1)]
    cand = np.union1d(np.union1d(np.setdiff1d(co, cn, assume_unique=True), np.setdiff1d(cn, co, assume_unique=True)),
                      differ)
    return cand, np.isin(cand, co), np.isin(cand, cn)


def tier1_rewrite(w: Path, files: list[dict], parts: list[np.ndarray], touched: np.ndarray, tier1: np.ndarray,
                  new1: np.ndarray, added: dict[str, set], pool: int | None = None) -> tuple[int, int]:
    """tier 1 into the files: in each, the touched elements' tier 1 rows dropped and its part of the new rows put in
    (world_state.replace_in_file). Returns (rows dropped, rows added) and notes the new rows' codes in `added`.
    `pool` files at a time (FP.FILE_POOL when None; 1: one after another, as it was); the sums and `added` are
    made here in the files' order. A worker holds one file as replace_in_file does (its rows, the rows kept and
    the merged rows at its most) and returns two numbers."""
    def one(a):
        f, idx = a
        return WS.replace_in_file(w / "files" / f["id"] / WS.WORLD_BIN, touched, tier1, new1[idx], dtype=P.WREC,
                                  keys_name=WS.WORLD_KEYS)

    d1 = a1 = 0
    for (f, idx), (d_, a_) in zip(zip(files, parts), FP.ordered(one, zip(files, parts), pool)):
        d1, a1 = d1 + d_, a1 + a_
        if len(idx):
            added[f["id"]] |= set(codes_of(new1[idx]).tolist())
    return d1, a1


def delta_w(w: Path, old: np.ndarray, new: np.ndarray, files: list[dict], added: dict[str, set],
            T: dict | None = None, pool: int | None = None) -> dict:
    """tier2.delta on the world's WREC files: per (element, quest), the recount's change from D-1 to D applied; a group
    the recount changed but the state lacks is kept out (a recount-vs-whole disagreement), as tier2.delta does.
    T: the day's seconds, given the delta's own parts (the changed groups, the first pass over the files that finds
    what the state holds, the second that rewrites them, and of the second the writes alone, summed over the
    pool's threads). Both passes take `pool` files at a time (FP.FILE_POOL when None; 1: one after another, as
    they were); what they return is put together here in the files' order. A worker of the first pass holds one
    file's rows and their codes and returns the few codes found; one of the second holds a file as the serial loop
    did (rows, codes, the rows kept, the merged rows) and returns a number."""
    T = {} if T is None else T
    t = time.time()
    cand, has_old, has_new = changed_groups(old, new)
    T["tier 2 delta: changed groups"] = time.time() - t
    t = time.time()
    held: set[int] = set()
    def held_in(f):
        fc = codes_of(np.fromfile(w / "files" / f["id"] / WS.WORLD_BIN, P.WREC))
        return fc[np.isin(fc, cand)]

    if len(cand):
        for h in FP.ordered(held_in, files, pool):
            held |= set(h.tolist())
    T["tier 2 delta: first pass"] = time.time() - t
    st = Counter()
    put, gone = set(), set()
    for c, ho, hn in zip(cand.tolist(), has_old.tolist(), has_new.tolist()):
        if not ho:
            put.add(c); st["added"] += 1
            if c in held:
                st["added, the state had it"] += 1
        elif not hn:
            gone.add(c); st["removed"] += 1
            if c not in held:
                st["removed, the state lacked it"] += 1
        elif c in held:
            put.add(c); st["changed"] += 1
        else:
            st["changed, the state lacked it (kept out)"] += 1
    if not put and not gone:
        return dict(st)
    put_a = np.fromiter(put, np.int64, len(put))
    both = np.fromiter(put | gone, np.int64, len(put | gone))
    add = new[np.isin(codes_of(new), put_a)]
    parts, unrouted = WS.route(add, files)
    st["rows added"], st["unrouted"] = len(add), unrouted
    t = time.time()
    wrote = 0.0

    def rewrite(a):
        """one file: None when nothing of it changes (it is not written), else (rows dropped, seconds writing)"""
        f, idx = a
        p = w / "files" / f["id"] / WS.WORLD_BIN
        r = np.fromfile(p, P.WREC)
        drop = np.isin(codes_of(r), both)
        if not drop.any() and not len(idx):
            return None
        dropped = int(drop.sum())
        r = WS.merge(r[~drop], add[idx])
        tw = time.time()
        WS.write_rows(p, r)
        return dropped, time.time() - tw

    for (f, idx), res in zip(zip(files, parts), FP.ordered(rewrite, zip(files, parts), pool)):
        if res is None:
            continue
        st["rows dropped"] += res[0]
        wrote += res[1]
        added[f["id"]] |= set(codes_of(add[idx]).tolist())
    T["tier 2 delta: second pass"] = time.time() - t
    T["tier 2 delta: rewrite"] = wrote
    return dict(st)


def world_notes(w: Path) -> Path:
    """every file's notes clip as one (notes in several files' boxes once), for the hidden flags and the note quests"""
    out = w / "notes-all.jsonl"
    if out.exists():
        return out
    header, seen, lines = None, set(), []
    for f in files_of(w):
        with open(w / "files" / f["id"] / "notes.jsonl", encoding="utf-8") as fh:
            h = fh.readline()
            header = header or h
            for line in fh:
                if line.strip():
                    nid = json.loads(line)["id"]
                    if nid not in seen:
                        seen.add(nid)
                        lines.append(line if line.endswith("\n") else line + "\n")
    hd = json.loads(header)
    hd.update({"notes": len(lines), "bbox": None, "poly": "the union of the plan files' clips"})
    tmp = out.with_suffix(".writing")
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(hd) + "\n")
        fh.writelines(lines)
    os.replace(tmp, out)
    return out


NOTES_PREV = "notes-prev.jsonl"  # the union clip of the dump before a refresh: the day's D-1 side of the hidden flags


def notes_until(w: Path) -> str:
    """the newest comment of the dump the world's notes clips were cut from: notes are known up to then"""
    with open(w / "files" / files_of(w)[0]["id"] / "notes.jsonl", encoding="utf-8") as fh:
        return json.loads(fh.readline())["until"]


def refresh_notes(w: Path, dump: Path, log=_log, gate_clips: list[dict] | None = None) -> None:
    """every plan file's notes clip cut again from a newer dump (each file's bbox.poly, one pass), the union clip
    rebuilt. The old union clip is kept as NOTES_PREV until the day is done: a note the newer dump no longer holds
    (hidden by a moderator) must still count as open at D-1, or its rows keep their hidden flag. The gate's clips go
    too; with `gate_clips` (world_gate.gate_clips: the entries world_gate would ask clip_notes for) they are cut
    in this same pass and put in place of the old ones, so the gate does not decompress the dump a second time
    (99 s on 11-25); without, world_gate makes them again from the newer dump, as it does any that is missing."""
    files = files_of(w)
    gate_clips = gate_clips or []
    cfg = w / "notes-refresh.json"
    cfg.write_text(json.dumps({"clips": [{"poly": str(w / "files" / f["id"] / "bbox.poly"),
                                          "out": str(w / "files" / f["id"] / "notes.jsonl.new")} for f in files]
                               + [dict(c, out=c["out"] + ".new") for c in gate_clips]}),
                   encoding="utf-8")
    t = time.time()
    subprocess.run([sys.executable, str(ROOT / "tools/clip_notes.py"), str(dump), "--config", str(cfg)], check=True,
                   cwd=ROOT)
    for f in files:
        d = w / "files" / f["id"]
        with open(d / "notes.jsonl.new", encoding="utf-8") as fh:
            if json.loads(fh.readline())["source"] != dump.name:
                raise SystemExit(f"{d / 'notes.jsonl.new'} is not from {dump.name}")
    for c in gate_clips:
        with open(c["out"] + ".new", encoding="utf-8") as fh:
            if json.loads(fh.readline())["source"] != dump.name:
                raise SystemExit(f"{c['out']}.new is not from {dump.name}")
    allc = w / "notes-all.jsonl"
    if allc.exists() and not (w / NOTES_PREV).exists():
        os.replace(allc, w / NOTES_PREV)
    for f in files:  # all clips cut: now put in place
        d = w / "files" / f["id"]
        os.replace(d / "notes.jsonl.new", d / "notes.jsonl")
    for p in [allc, allc.with_name(allc.name + ".table.npz"), *(w / "gate-notes").glob("*.jsonl")]:
        p.unlink(missing_ok=True)
    for c in gate_clips:  # the old ones are gone, whatever their names: now this dump's
        os.replace(c["out"] + ".new", c["out"])
    cfg.unlink()
    world_notes(w)
    log(f"notes: the world's clips cut again from {dump.name} (until {notes_until(w)}) in {time.time() - t:.0f} s")


def counts_at(w: Path, clock: str, sets: P.PlaceSets, names: list[str], work: Path, engine: Path | None = None,
              heap_gb: int = 8, T: dict | None = None) -> Path:
    """the counts per place and per cell at the clock (W/counts/<day>/): the state's rows through place_counts, the
    note quests counted by the engine over the notes alone (notes_day.note_quests) added per place and per cell.
    T: the day's seconds, given this step's own parts (the note engines, the sets' save, the files counted, the save)"""
    T = {} if T is None else T
    t_engines = time.time()
    # one engine run per plan file, its cells and its parts (all of a world's parts in one run do not fit: Europe
    # alone has 502,597 part entries); each note is in one cell, so the files' counts add up
    nq = {"cities": {}, "parts": Counter()}

    def one(f):
        d = w / "files" / f["id"]
        key = f"{work.name}/{f['id']}"   # notes/f12 in a day's work, as day_metrics.harvest writes it
        kept = DC.done(work / f["id"], clock)   # the engine's counts, kept from a run that stopped (day_cache)
        if kept is not None and "result" in kept:
            return kept["result"]
        DC.check_pause(f"note engine {key}")
        DC.clear(work / f["id"])
        quiet(5)

        def run(gb, on_start, more):
            return N.note_quests(d / "cities.json", d / "notes.jsonl", clock, work / f["id"], parts=d / "parts",
                                 engine=engine, heap_gb=gb, parts_cache=P.parts_cache(w), on_start=on_start,
                                 extra_opts=more)

        t0 = time.time()
        r = engine_room.in_room(run, work / f["id"], key, engine_room.heap_for(w, clock, key, heap_gb), heap_gb,
                                cwd=ROOT)
        DC.mark(work / f["id"], {"clock": clock, "result": r, "seconds": round(time.time() - t0, 1)})
        return r

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max(1, T2_WORKERS)) as ex:
        for r in ex.map(one, files_of(w)):  # in file order: the sums do not depend on which run ends first
            nq["cities"].update(r["cities"])
            nq["parts"].update(r["parts"])
    T["counts: note engines"] = time.time() - t_engines
    if NOTE_QUEST not in names:
        names.append(NOTE_QUEST)
    qi = names.index(NOTE_QUEST)
    vec = lambda n: np.array([n] + [0] * (len(C.MEASURES) - 1), np.int64)  # noqa: E731
    extra = [(sets.part(f"city:{cid}"), qi, vec(v["quests"])) for cid, v in nq["cities"].items() if v["quests"]]
    extra += [(sets.part(pid), qi, vec(n)) for pid, n in nq["parts"].items() if n]
    t = time.time()
    sets.save()
    T["counts: sets save"] = time.time() - t
    t = time.time()
    paths = [w / "files" / f["id"] / WS.WORLD_BIN for f in files_of(w)]
    codes_c, sums = C.count_files(paths, P.WREC, S.minute(clock), sets.sets, len(names), extra=extra)
    T["counts: count files"] = time.time() - t
    t = time.time()
    cdir = w / "counts" / clock[:10]
    C.write(cdir, codes_c, sums, len(names), clock, names, sets.parts)
    T["counts: save"] = time.time() - t
    return cdir


def finish(day: Day) -> dict:
    """everything after the store holds D (both generations readable: run before `compact`)"""
    w, log, T = day.w, day.log, day.T
    meta = json.loads((w / WS.WORLD_META).read_text(encoding="utf-8"))
    names = meta["quests"]
    files = files_of(w)
    plan_path = w / "plan.json"
    sets = P.PlaceSets(w / "place-sets.json")
    g1 = gens(day.store)[-1]["gen"]
    assert g1 != day.gen_before, "the store has not moved to D: update it between prepare and finish"
    kept = {}   # what a run that stopped left done (day_cache): its steps are not run again
    # the cover and its rectangles: kept in t2/ with their numbers once after_cover has ended; without its marker
    # t2/ is emptied (tier 2's groups hang on these rectangles)
    t2w = day.work / "t2"
    plan_done = DC.done(t2w, day.today, needs=T2_NEEDS)
    if plan_done is not None:
        cstats, rinfo = plan_done["cstats"], plan_done["rinfo"]
        T.update(plan_done["seconds"])
        kept["cover and rectangles"] = True
        log(f"cover and rectangles kept from a run that stopped ({rinfo['rectangles']:,} rectangles)")
    else:
        DC.check_pause("the cover")
        DC.clear(t2w)
        t_plan = dict(T)
        # the changed relations' member ways at D (the cover takes the ones the area quests read)
        t = time.time()
        members = np.unique(np.array([ref for _, (_, _, ms) in day.last_rel.items() for typ, ref in ms if typ == "w"], np.int64))
        new_members = way_lookup(day.store, members, day.work / "ways-new",
                                 rels=np.fromiter(day.last_rel, np.int64, len(day.last_rel)), log=log)
        T["member ways"] = time.time() - t

        def old_refs(wid):
            return day.old_refs.get(wid)

        def member_refs(wid):
            v = day.last_way.get(wid)
            if v is not None:
                return v[4] if v[2] else None
            return new_members.get(wid)

        # the store's answers at D (after the update, before `compact`), and the cover's hooks from both days
        hooks = {"old_refs": old_refs, "member_refs": member_refs}
        if day.ctx is not None:
            t = time.time()
            day.ctx.after(EXE, day.store, g1, day.new_places, day.work / "context", log=log)
            h = day.ctx.hooks(T2.container_kind)
            h.pop("member_refs")  # the members looked up above (the diff's own refs first), as before
            h["old_refs"] = old_refs
            hooks.update(h)
            T["store context after"] = time.time() - t

        # the cover and its rectangles (the old rows are the state's before tier 1 replaced any)
        t = time.time()
        codes, cstats, secs = T2.cover(day.last_node, day.last_way, day.last_rel, day.old_places, day.new_places,
                                       day.old_rows, log=log, **hooks)
        T["cover"] = time.time() - t
        t2w = day.work / "t2"
        t2w.mkdir(parents=True, exist_ok=True)
        np.save(t2w / "codes.npy", codes)
        TT = {}
        # the places' bboxes are kept beside places.json, not in the day's work: 395 MB of JSON is not parsed every day
        rinfo = T2.after_cover(codes, plan_path, w, t2w, ROOT, w / "places.json", TT, log=log,
                               bbox_cache=w / "place-bboxes.npz")
        T["rectangles"] = TT.get("rectangles", 0)
        T["engine files"] = TT.get("engine files", 0)
        DC.mark(t2w, {"clock": day.today, "cstats": {k: int(v) for k, v in cstats.items()}, "rinfo": rinfo,
                      "seconds": {k: v for k, v in T.items() if t_plan.get(k) != v}, **T2_FILES})
    added: dict[str, set] = defaultdict(set)

    # tier 1: the touched elements' last versions through the engine, every cell a city with its parts
    t = time.time()
    locs = S.DenseLocations(day.nodes, readonly=True) if day.nodes.is_file() else S.Locations(day.nodes)
    for nid, (_, _, alive, _, loc) in day.last_node.items():
        locs.overlay[nid] = loc if alive else None
    t1w = day.work / "t1"
    pbf_done = DC.done(t1w, day.today, needs=("pbf",))
    if pbf_done is not None:   # kept from a run that stopped; the engines' outputs below are in t1/ too
        n_unplaced, pst = pbf_done["unplaced"], pbf_done["pst"]
        kept["tier 1: small pbf"] = True
    else:
        DC.check_pause("tier 1")
        DC.clear(t1w)   # its engines read this PBF: without its marker their outputs go too
        t1w.mkdir(parents=True, exist_ok=True)
        unplaced: list[int] = []
        pst = dict(S.write_small_pbf(t1w / "touched.osm.pbf", day.today, day.last_node, day.last_way, locs, unplaced))
        n_unplaced = len(unplaced)
        DC.mark(t1w, {"clock": day.today, "pbf": "touched.osm.pbf", "unplaced": n_unplaced, "pst": pst})
    T["tier 1: small pbf"] = time.time() - t
    t1 = time.time()
    # one engine run per plan file over the same small PBF (its cells and parts; elements outside them are skipped),
    # T2_WORKERS at a time; the dumps ingested in file order, so the place-set numbering does not depend on which
    # engine ends first
    from concurrent.futures import ThreadPoolExecutor
    engine_room.ROOM.phase()  # the room's count per phase starts here
    n_kept = sum(DC.done(t1w / f["id"], day.today, needs=("dump", "side")) is not None for f in files)
    if n_kept:
        kept["tier 1: engines"] = n_kept
        log(f"tier 1: {n_kept} of {len(files)} engines kept from a run that stopped")
    with ThreadPoolExecutor(max(1, T2_WORKERS)) as ex:
        futs = [ex.submit(engine_dump, day, t1w / "touched.osm.pbf", t1w / f["id"], day.today,
                          w / "files" / f["id"] / "cities.json", w / "files" / f["id"] / "parts", False) for f in files]
        dumps1 = [f_.result() for f_ in futs]
    T["tier 1: engines"] = time.time() - t1
    log(engine_room.ROOM.phase_line("tier 1"))
    t1 = time.time()
    new1 = (np.concatenate([dump_rows(d_, sets, names) for d_ in dumps1]) if files else np.zeros(0, P.WREC))
    new1 = np.unique(new1)
    tier1 = WS.tier1_mask(names)
    new1 = new1[tier1[new1["quest"]]]
    touched = np.unique(np.concatenate([np.fromiter(day.last_node, np.int64, len(day.last_node)) * 4,
                                        np.fromiter(day.last_way, np.int64, len(day.last_way)) * 4 + 1]))
    parts, unrouted1 = WS.route(new1, files)
    T["tier 1: ingest"] = time.time() - t1
    t1 = time.time()
    d1, a1 = tier1_rewrite(w, files, parts, touched, tier1, new1, added)
    T["tier 1: rewrite"] = time.time() - t1
    T["tier 1"] = time.time() - t
    log(f"tier 1: {d1:,} rows of touched elements dropped, {a1:,} added; {unrouted1:,} in no file; {dict(pst)}")

    # tier 2: the rectangles on D-1 at D-1's clock and on D at D's, the delta into the files
    DC.check_pause("tier 2")
    t = time.time()
    cities, rparts = t2w / "cities.json", t2w / "parts"
    opts = f"-Dopenquests.areaPaddingM={RING_M:.0f}"
    t2s = {}
    if rinfo["rectangles"]:
        # group by group (rect_groups), D-1 first: its rows are ingested before D's, as when the day was one run
        if T2_PAIRED:   # a group's D-1 and D in one engine launch; the rows, the markers and the names as below
            old, gst_old, new, gst_new = rect_rows_paired(day, cities, rparts, (day.gen_before, day.prev, day.prev),
                                                          (g1, day.today, day.today), t2w / "groups", sets, names, opts)
        else:
            old, gst_old = rect_rows(day, cities, rparts, day.gen_before, day.prev, day.prev, "old", t2w / "groups",
                                     sets, names, opts)
            new, gst_new = rect_rows(day, cities, rparts, g1, day.today, day.today, "new", t2w / "groups", sets, names,
                                     opts)
        T["tier 2 reads"] = gst_old["read s"] + gst_new["read s"]
        T["tier 2 engine"] = time.time() - t - T["tier 2 reads"]
        if gst_old["kept"] or gst_new["kept"]:
            kept["tier 2: groups"] = {"old": gst_old["kept"], "new": gst_new["kept"], "of": gst_old["groups"]}
        DC.check_pause("tier 2's delta")
        log(f"tier 2 groups: {gst_old['groups']}, map data {gst_old['pbf MB']:,.0f} MB at D-1 and "
            f"{gst_new['pbf MB']:,.0f} MB at D")
        t = time.time()
        t2s = delta_w(w, old, new, files, added, T)
        T["tier 2 delta"] = time.time() - t
        log(f"tier 2: {rinfo['rectangles']:,} rectangles, {rinfo['rectKm2']:,} km2; recount rows {len(old):,} at D-1, "
            f"{len(new):,} at D; {t2s}")
    t = time.time()
    sets.save()
    T["sets save"] = time.time() - t

    # notes at D: hidden flags (only rows at notes that opened or closed, and the day's new rows), note quests
    DC.check_pause("the notes")
    t = time.time()
    clip = world_notes(w)
    # notes_day.hidden_files: the clip as a cached table, only files a changed note position or new rows reach,
    # in parallel, flags written in place (the same rule and result as hidden_step file by file)
    fresh = [np.unique(np.fromiter(added[f["id"]], np.int64, len(added[f["id"]]))) if added[f["id"]] else None
             for f in files]
    prev_clip = w / NOTES_PREV  # the clip of the dump before a refresh, if this is the day after one
    nst = Counter(N.hidden_files([w / "files" / f["id"] / WS.WORLD_BIN for f in files], [f["rect"] for f in files],
                                 P.WREC, N.notes_table(clip), day.today, day.prev, fresh,
                                 prev_table=N.notes_table(prev_clip) if prev_clip.exists() else None))
    T["notes"] = time.time() - t
    n_kept = sum(DC.done(day.work / "notes" / f["id"], day.today) is not None for f in files)
    if n_kept:
        kept["note engines"] = n_kept
    t = time.time()
    counts_at(w, day.today, sets, names, day.work / "notes", day.engine, day.heap_gb, T)
    log(engine_room.ROOM.phase_line("notes"))
    T["counts and note quests"] = time.time() - t

    locs.save()  # a region's overlay moves to D (the planet's node file is read only: the store moves it)
    meta["clock"] = day.today
    meta["quests"] = names
    meta["applied"].append(day.diff.name)
    rec = {"diff": day.diff.name, "today": day.today, **day.stats, "tier1": {"dropped": d1, "added": a1, "unrouted": unrouted1,
           "waysNotPlaced": n_unplaced}, "cover": {k: int(v) for k, v in cstats.items()},
           "rectangles": {k: rinfo[k] for k in ("markedCells", "rectangles", "rectKm2", "rectKm2Quantiles")},
           "tier2": t2s, "notes": dict(nst), "seconds": {k: round(v, 1) for k, v in T.items()}}
    if kept:   # a resumed finish: these steps' seconds are the stopped run's (the cover's) or not in the day's
        rec["kept"] = kept
    rec = record_day(w, day.work, t2w, meta, rec, T,
                     lambda: T2.changed_keys(day.last_node, day.last_way, day.last_rel))
    log(f"day {day.today[:10]} done: {json.dumps(rec['seconds'])}")
    return rec


def record_day(w: Path, work: Path, t2w: Path, meta: dict, rec: dict, T: dict, changed_keys) -> dict:
    """the day's record: world.json with the day appended and its clock moved, and work/day.json, each written whole
    (H3); then what the check splits differences by (every key a day touched, every rectangle: touched.npy,
    rects.npy, timed), and day.json again with those seconds (H8; world.json's record is written before they are
    known). Every state a stop can leave is one the loop knew before: day.json is there from the start"""
    meta["days"].append(rec)
    write_replace(w / WS.WORLD_META, json.dumps(meta, indent=1))
    write_replace(work / "day.json", json.dumps(rec, indent=1))   # where it always was: a stop below finds it
    t = time.time()
    tf = w / "touched.npy"
    keys = changed_keys()
    np.save(tf, np.union1d(np.load(tf), keys) if tf.exists() else keys)
    rf = w / "rects.npy"
    rn = np.load(t2w / "rects.npy") if (t2w / "rects.npy").exists() else np.zeros((0, 5))
    np.save(rf, np.concatenate([np.load(rf), rn]) if rf.exists() else rn)
    T["touched and rects"] = time.time() - t
    rec = {**rec, "seconds": {**rec["seconds"], "touched and rects": round(T["touched and rects"], 1)}}
    write_replace(work / "day.json", json.dumps(rec, indent=1))
    return rec


def run(w: Path, store: Path, diff: Path, today: str, nodes: Path, work: Path, before_clip: Path | None = None,
        polygon: Path | None = None, before_loc: Path | None = None, heap_gb: int = 8, engine: Path | None = None,
        log=_log, compact: bool = True, keep=None, use_context: bool = True) -> dict:
    day = prepare(w, store, diff, today, nodes, work, heap_gb, engine, log, keep=keep, use_context=use_context)
    update_store(day, before_clip, polygon, before_loc)
    rec = finish(day)
    if compact:
        tilestore("compact", "--store", store, "--min-dead", "0.25", log=log)
    return rec


# --- the check against a whole count ---------------------------------------------------------------------------

def check(w: Path, oracle: Path, work: Path, log=_log, polygon: Path | None = None) -> dict:
    """the state at its clock against the oracle's whole count of the same plan at the same instant (its files'
    state.bin and .places, and their snapshots): every row, records and place sets, split by cause; and every
    count per place and per cell, open and agedOnly, note quests included"""
    t = time.time()
    outside = None
    if polygon is not None:  # a rehearsal on a clip: rows outside its polygon are the clip's edge, not the stream
        import shapely
        from shapely.geometry import shape
        gj = json.loads(Path(polygon).read_text(encoding="utf-8"))
        geom = shapely.union_all([shape(f["geometry"]) for f in gj["features"]]) if "features" in gj else shape(gj)
        shapely.prepare(geom)

        def outside(lat, lon):
            return not shapely.contains_xy(geom, lon, lat)
    meta = json.loads((w / WS.WORLD_META).read_text(encoding="utf-8"))
    names = meta["quests"]
    sets = P.PlaceSets(w / "place-sets.json")
    osets = P.PlaceSets(work / "oracle-sets.json")
    files = files_of(w)
    state = np.concatenate([np.fromfile(w / "files" / f["id"] / WS.WORLD_BIN, P.WREC) for f in files])
    orows = []
    clock = None
    for f in files:
        dump = oracle / "files" / f["id"] / "state.bin"
        side = json.loads(Path(str(dump) + ".json").read_text(encoding="utf-8"))
        clock = clock or side["asOf"]
        orows.append(WS.renumber(P.ingest(dump, osets), side["quests"], list(names)))
    orows = np.concatenate(orows)
    if clock != meta["clock"]:
        raise SystemExit(f"oracle at {clock}, state at {meta['clock']}")
    # the two sides with place sets as canonical ids (each side numbers its own sets), deduplicated; rows that appear
    # on one side only found by sorting both together as bytes; only their (element, quest) groups go to Python
    canon_ids: dict[tuple, int] = {}

    def lut(sets_):
        return np.array([canon_ids.setdefault(tuple(sorted(sets_.ids_of(i))), len(canon_ids)) for i in range(len(sets_.sets))],
                        np.int32)

    CR = np.dtype([("key", "<i8"), ("quest", "<i4"), ("lat", "<i4"), ("lon", "<i4"), ("flags", "<i4"), ("kind", "<i4"),
                   ("due", "<i4"), ("pl", "<i4")])

    def canon(r, lt):
        o = np.zeros(len(r), CR)
        for n in ("key", "quest", "lat", "lon", "flags", "kind", "due"):
            o[n] = r[n]
        o["pl"] = lt[r["place"]]
        return np.unique(o)

    A, B = canon(state, lut(sets)), canon(orows, lut(osets))
    del state
    allr = np.concatenate([A, B])
    v = allr.view(f"V{CR.itemsize}")
    order = np.argsort(v, kind="stable")
    vs = v[order]
    eq = vs[1:] == vs[:-1]
    paired = np.zeros(len(vs), bool)
    paired[:-1] |= eq
    paired[1:] |= eq
    single = order[~paired]
    gcode = lambda r: r["key"] * 1024 + r["quest"].astype(np.int64)  # noqa: E731
    diff_codes = np.unique(gcode(allr[single]))
    n_groups = len(np.union1d(gcode(A), gcode(B)))
    inv = {i: t for t, i in canon_ids.items()}

    clock_min = S.minute(meta["clock"])
    SETTINGS = (1, 4, 16)  # M_NOW, M_05, M_2; each one's aged bit is the next one up

    def at_clock(v_):
        """a group as it counts at the clock: a date that has come is an open, aged match at its setting (no
        setting bit is the default), merged into the group's match row; dates still to come kept as they are.
        The engine at D writes such a quest as a match, the stream keeps the date it was given: the same count."""
        match = {}
        later = []
        for la_, lo_, fl, kd, du, pl in v_:
            if kd == 1 and du <= clock_min:
                st_ = (fl & 21) or 1
                kd, fl = 0, (fl & 64) | st_ | (st_ << 1)
            if kd == 0:
                k_ = (la_, lo_, pl)
                match[k_] = match.get(k_, 0) | fl
            else:
                later.append((la_, lo_, fl, kd, du, pl))
        return tuple(sorted([(la_, lo_, fl, 0, 0, pl) for (la_, lo_, pl), fl in match.items()] + later))

    def small(R):
        sel = R[np.isin(gcode(R), diff_codes)]
        out = defaultdict(list)
        for key, q, la_, lo_, fl, kd, du, pl in sel.tolist():
            out[(key, q)].append((la_, lo_, fl, kd, du, pl))
        return {k: at_clock(v_) for k, v_ in out.items()}

    a, b = small(A), small(B)
    del allr, v, vs
    touched = set(np.load(w / "touched.npy").tolist()) if (w / "touched.npy").exists() else set()
    rects = np.load(w / "rects.npy") if (w / "rects.npy").exists() else np.zeros((0, 5))
    HID = 64

    def in_rect(lat, lon):
        if not len(rects):
            return False
        return bool(((rects[:, 1] <= lat) & (lat <= rects[:, 3]) & (rects[:, 2] <= lon) & (lon <= rects[:, 4])).any())

    def strip(v_):
        return tuple((la_, lo_, fl & ~HID, kd, du, pl) for la_, lo_, fl, kd, du, pl in v_) if v_ else v_

    def noplace(v_):
        return tuple(r[:5] for r in v_) if v_ else v_

    def show(v_):
        return [r[:5] + (inv[r[5]],) for r in v_] if v_ else v_

    causes = Counter()
    examples = defaultdict(list)
    for k in a.keys() | b.keys():
        x, y = a.get(k), b.get(k)
        if x == y:
            continue
        key, q = k
        r0 = (x or y)[0]
        lat, lon = r0[0] / 1e7, r0[1] / 1e7
        def default(v_):  # what the site counts: the default setting's open match (and its aged bit), not hidden
            return tuple(sorted((r[0], r[1], r[2] & 3, r[5]) for r in v_ if r[3] == 0 and r[2] & 1 and not r[2] & 64)) if v_ else ()

        if x == y:
            continue  # equal once both are at the clock: a date the stream kept, the same count
        if outside is not None and outside(lat, lon):
            c = "outside the clip's polygon (a clip-edge difference, not the stream's)"
        elif x and y and strip(x) == strip(y):
            c = "hidden flag only"
        elif x and y and noplace(x) == noplace(y):
            c = "place set only"
        else:
            c = ("only in state" if y is None else "only in whole count" if x is None else "different") + \
                (", touched key" if key in touched else "") + (", in a rectangle" if in_rect(lat, lon) else "")
            if default(x) == default(y):
                c += " (not at the default setting)"
        causes[c] += 1
        if len(examples[c]) < 8:
            examples[c].append({"key": key, "type": "nwr"[key & 3], "id": key >> 2, "quest": names[q] if q < len(names) else q,
                                "at": [round(lat, 6), round(lon, 6)], "state": show(x), "whole": show(y)})
    # counts: per (place, quest) open and agedOnly, against the oracle's snapshots summed over its cells
    cdir = w / "counts" / meta["clock"][:10]
    cz = np.load(cdir / "counts.npz")
    cj = json.loads((cdir / "counts.json").read_text(encoding="utf-8"))
    mi = {m: i for i, m in enumerate(cj["measures"])}
    got = {}
    for p_, q_, m_ in zip(cz["part"].tolist(), cz["quest"].tolist(), cz["m"].tolist()):
        got[(cj["parts"][p_], cj["quests"][q_])] = (m_[mi["open"]], m_[mi["agedOnly"]])
    want = Counter()
    want_aged = Counter()
    for f in files:
        snap = json.loads(next(iter(sorted((oracle / "files" / f["id"] / "out-state" / "snapshots").glob("*.json")))).read_text(encoding="utf-8"))
        for cid, c in snap["cities"].items():
            for qn, v in (c.get("quests") or {}).items():
                want[(f"city:{cid}", qn)] += v.get("open", 0)
                want_aged[(f"city:{cid}", qn)] += v.get("agedOnly", 0)
            for pid, qs in (c.get("parts") or {}).items():
                for qn, n in qs.items():
                    want[(pid, qn)] += n
            for pid, qs in (c.get("partsAged") or {}).items():
                for qn, n in qs.items():
                    want_aged[(pid, qn)] += n
    cdiff = []
    for k in set(want) | set(got) | set(want_aged):
        g = got.get(k, (0, 0))
        if g[0] != want.get(k, 0) or g[1] != want_aged.get(k, 0):
            cdiff.append((k[0], k[1], want.get(k, 0), g[0], want_aged.get(k, 0), g[1]))
    cdiff.sort(key=lambda r: -abs(r[2] - r[3]))
    cities_diff = [r for r in cdiff if r[0].startswith("osm-")]  # the counted cities' own outlines: inside the clip
    cells_open = {k: v for k, v in want.items() if k[0].startswith("city:")}
    tot_w = sum(cells_open.values())
    tot_g = sum(v[0] for k, v in got.items() if k[0].startswith("city:"))
    res = {"clock": meta["clock"], "stateRows": int(len(A)), "wholeRows": int(len(B)), "groups": n_groups,
           "groupsDifferent": int(sum(causes.values())), "causes": dict(causes.most_common()),
           "countsCompared": len(set(want) | set(got)), "countsDifferent": len(cdiff),
           "cityCountsCompared": len([k for k in set(want) | set(got) if k[0].startswith("osm-")]),
           "cityCountsDifferent": len(cities_diff), "worstCityCounts": cities_diff[:30],
           "openAllCells": {"whole": tot_w, "state": tot_g}, "worstCounts": cdiff[:30], "examples": examples,
           "seconds": round(time.time() - t, 1)}
    work.mkdir(parents=True, exist_ok=True)
    (work / "check.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    log(f"check {meta['clock'][:10]}: {res['groupsDifferent']:,} (element, quest) groups differ of "
        f"{n_groups:,}: {res['causes']}; counts {len(cdiff):,} of {res['countsCompared']:,} differ "
        f"(the 32 cities' own: {len(cities_diff):,} of {res['cityCountsCompared']:,}); "
        f"all cells open: whole {tot_w:,}, state {tot_g:,}")
    return res
