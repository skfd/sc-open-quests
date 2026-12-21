"""Speed stage 2b's proofs: another day's map data made from one day's, since the Europe rehearsal store holds one
generation only. t2paired_mutate.py <in.osm.pbf> <out.osm.pbf>

The same element ids with other content, as a real day's two sides have, by rules of the id alone (so the same
input gives the same output in any run):
  a tagged element with id % 3 == 0   loses the tags of DROP it has (what many quests ask for)
  a tagged element with id % 3 == 1   gets the tags of SET (answered, and checked the day before)
  a way or relation with id % 11 == 0 is gone
  a node with id % 13 == 0            is moved about 22 m north (ways and areas change shape with it)
The header (the stamp the engine reads) is kept. Needs pyosmium."""
import os
import sys
from pathlib import Path

import osmium

DROP = ("surface", "lit", "name", "opening_hours", "wheelchair", "maxspeed", "check_date", "tactile_paving", "bench",
        "shelter", "building:levels", "roof:shape", "collection_times", "capacity", "covered", "smoothness", "width",
        "lanes", "cycleway", "sidewalk", "addr:housenumber", "bicycle_parking", "crossing", "fee", "access")
SET = {"surface": "asphalt", "lit": "yes", "wheelchair": "yes", "check_date": "2026-11-08", "tactile_paving": "no"}


def mutate(src: Path, dst: Path) -> dict:
    """`dst` (may be `src`: written beside it, then put in its place) and what was changed"""
    src, dst = Path(src), Path(dst)
    tmp = dst.with_name(dst.name + ".mutating.osm.pbf")
    reader = osmium.io.Reader(str(src))
    header = reader.header()
    reader.close()
    n = {"elements": 0, "tags dropped": 0, "tags set": 0, "gone": 0, "moved": 0}
    with osmium.SimpleWriter(str(tmp), header=header, overwrite=True) as w:
        for o in osmium.FileProcessor(str(src)):
            n["elements"] += 1
            node = o.is_node()
            if not node and o.id % 11 == 0:
                n["gone"] += 1
                continue
            change = {}
            if len(o.tags):
                tags = {t.k: t.v for t in o.tags}
                if o.id % 3 == 0 and any(k in tags for k in DROP):
                    change["tags"] = {k: v for k, v in tags.items() if k not in DROP}
                    n["tags dropped"] += 1
                elif o.id % 3 == 1:
                    change["tags"] = {**tags, **SET}
                    n["tags set"] += 1
            if node and o.id % 13 == 0:
                change["location"] = (o.location.lon, o.location.lat + 0.0002)
                n["moved"] += 1
            way = o.is_way()
            if change:
                o = o.replace(**change)   # a mutable copy: it no longer says what it is
            if node:
                w.add_node(o)
            elif way:
                w.add_way(o)
            else:
                w.add_relation(o)
    os.replace(tmp, dst)
    return n


if __name__ == "__main__":
    print(mutate(Path(sys.argv[1]), Path(sys.argv[2])))
