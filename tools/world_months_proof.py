"""The monthly driver (tools/world_months.py) held against the old order on one region's untrimmed history clip
(journal/2026-12-17-the-month-driver.md). The driver trims, cuts with history and then slices; the old order slices
the clip at the month, cuts the slice with -s smart and counts it, with the same pinned engine, quests, notes, cells,
parts and flags, so that only the order and the trim differ.

  python tools/world_months_proof.py slices  --root R --clip CLIP.osh.pbf --months 2017-01,...   trimmed against whole
  python tools/world_months_proof.py old     --root R --clip CLIP.osh.pbf --months 2017-01,...   the old order, counted
  python tools/world_months_proof.py compare --root R --months 2017-01,...                       every number

`run --keep-work` first, since `compare` reads the month's own snapshots. R is a root made for this
(`init --only ... --check-cities ...`), never the real one. Results go to R/proof/."""
from __future__ import annotations

import argparse
import collections
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_cells as wc  # noqa: E402
import world_months as wm  # noqa: E402


def clip_slice(root: wm.Root, clip: Path, month: str, dst: Path) -> float:
    """the untrimmed clip at the month's clock, with all its metadata"""
    dst.parent.mkdir(parents=True, exist_ok=True)
    t, at = time.time(), wm.clock(month)
    log = dst.with_suffix(".log")
    if wm.osmium(root, ["time-filter", f"/in/{clip.name}", at, "-o", f"/w/{root.rel(dst)}", "-f", "pbf", "--overwrite",
                        f"--output-header=osmosis_replication_timestamp={at}"], "proof", log, {clip.parent: "/in"}).wait():
        raise SystemExit(f"slice of {clip.name} failed, see {log}")
    return time.time() - t


def opl(root: wm.Root, pbf: Path) -> tuple[str, int]:
    """(sha256, objects) of a slice written as OPL with version and timestamp, the metadata the trim keeps"""
    cmd = (f"osmium cat /w/{root.rel(pbf)} -f opl,add_metadata=version+timestamp --no-progress -o /tmp/o.opl && "
           "sha256sum < /tmp/o.opl && wc -l < /tmp/o.opl")
    r = subprocess.run(["docker", "run", "--rm", "-v", f"{root.path}:/w:ro", "--entrypoint", "sh", wm.IMAGE, "-c", cmd],
                       capture_output=True, text=True, check=True, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
    digest, n = r.stdout.split("\n")[:2]
    return digest.split()[0], int(n)


def slices(root: wm.Root, clip: Path, months: list[str]) -> bool:
    ok = True
    for m in months:
        d = root.path / "proof" / m
        a, b = d / "whole.osm.pbf", d / "trimmed.osm.pbf"
        root.gate()
        sa = clip_slice(root, clip, m, a)
        root.gate()
        sb = wm.slice_(root, root.history, m, b, "proof")
        (ha, na), (hb, nb) = opl(root, a), opl(root, b)
        ok = ok and ha == hb and na == nb > 0
        root.log(f"proof {m}: the whole clip's slice {na:,} objects {ha[:16]} ({a.stat().st_size:,} bytes, {sa:.1f} s), "
                 f"the trimmed file's {nb:,} {hb[:16]} ({b.stat().st_size:,} bytes, {sb:.1f} s): "
                 f"{'EQUAL' if ha == hb else 'DIFFER'}")
        b.unlink()
    return ok


def old(root: wm.Root, clip: Path, months: list[str], heap_gb: int) -> None:
    p = root.plan
    for m in months:
        d = root.path / "proof" / m
        a = d / "whole.osm.pbf"
        if not a.exists():
            root.gate()
            root.note("old slice", clip_slice(root, clip, m, a), month=m, bytes=a.stat().st_size)
        t = time.time()
        wc.extract(a, d / "cut", [(f"{f['id']}.osm.pbf", f["bbox"]) for f in p["files"]], "old", gate=root.gate_for)
        root.note("old cut", time.time() - t, month=m)
        for f in p["files"]:
            src, out = root.path / "files" / f["id"], d / "files" / f["id"]
            if (out / "out").exists():
                continue
            out.mkdir(parents=True, exist_ok=True)
            root.gate()
            bad, secs = wm.engine_run(root, d / "cut" / f"{f['id']}.osm.pbf", src / "cities.json", src / "notes.jsonl",
                                      out / "out", out / "log.txt", p["timeZone"], heap_gb, src / "parts", m)
            if bad:
                raise SystemExit(f"{m} {f['id']}: {bad}")
            root.note("old count", secs, month=m, file=f["id"])


def leaves(o, pre=()):
    """every number under o with its path"""
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves(v, (*pre, k))
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        yield pre, o


def compare(root: wm.Root, months: list[str]) -> bool:
    import numpy as np
    good = True
    for m in months:
        a, b = {}, {}
        opens, aged = collections.Counter(), collections.Counter()      # the old order's cells added up here, plainly
        for f in root.plan["files"]:
            x = wm.snapshot(root.path / "proof" / m / "files" / f["id"] / "out")["cities"]
            y = wm.snapshot(root.work(m) / "files" / f["id"] / "out")["cities"]
            a.update(leaves(x))
            b.update(leaves(y))
            for c, v in x.items():
                for q, n in v["quests"].items():
                    opens[f"city:{c}", q] += n["open"]
                    aged[f"city:{c}", q] += n["agedOnly"]
                for key, to in (("parts", opens), ("partsAged", aged)):
                    for part, qs in v[key].items():
                        for q, n in qs.items():
                            to[part, q] += n
        diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
        meta = wm.read_json(root.month(m) / "counts.json")
        z = np.load(root.month(m) / "counts.npz")
        mine = {(meta["parts"][p], meta["quests"][q]): tuple(v)
                for p, q, v in zip(z["part"].tolist(), z["quest"].tolist(), z["m"].tolist())}
        theirs = {k: (opens[k], aged[k]) for k in opens.keys() | aged.keys() if opens[k] or aged[k]}
        sums = sorted(k for k in mine.keys() | theirs.keys() if mine.get(k) != theirs.get(k))
        good = good and bool(a) and not diff and not sums
        note = sum(n for (part, q), n in opens.items() if q == "OsmNoteQuestType" and part.startswith("city:"))
        root.log(f"proof {m}: {len(a.keys() | b.keys()):,} numbers of the cells, {len(diff):,} differ; "
                 f"{len(theirs):,} rows of the month's counts, {len(sums):,} differ; note quests {note:,}")
        for k in diff[:20]:
            root.log(f"   {'/'.join(map(str, k))}: old {a.get(k)} new {b.get(k)}")
        for k in sums[:20]:
            root.log(f"   sum {k}: old {theirs.get(k)} new {mine.get(k)}")
    return good


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["slices", "old", "compare"])
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--clip", type=Path)
    ap.add_argument("--months", required=True)
    ap.add_argument("--heap-gb", type=int, default=12)
    o = ap.parse_args(argv)
    root, months = wm.Root(o.root), wm.month_list(o.months)
    wm.verify(root)
    with root.held():
        if o.cmd == "old":
            old(root, o.clip.resolve(), months, o.heap_gb)
        elif not (slices(root, o.clip.resolve(), months) if o.cmd == "slices" else compare(root, months)):
            raise SystemExit("not equal")


if __name__ == "__main__":
    main()
