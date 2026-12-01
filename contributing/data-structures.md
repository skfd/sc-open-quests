# Data structures

The internal files the parts write for each other, deep enough to read or write them. The published files (snapshots, the name layer, the parts registries, the site's lists) are a contract of their own in
[DATA-FORMAT.md](../DATA-FORMAT.md); this page links it and adds only what it lacks. The parts and their names are
[architecture.md](architecture.md)'s; words are in [glossary.md](glossary.md); paths and what never to delete are in
[OPERATING.md §9](../OPERATING.md#9-paths-and-what-never-to-delete). As of 2026-12-01.

Short names ([glossary.md](glossary.md)): **W** the world folder, **D** the day, **CUT** `.scratch/planet-cut/`, **DD** `.scratch/planet-day/world-days/<D>/`.

## Conventions

- **Binary is little-endian.** Positions are integers in 1e-7 degrees (`lat7`, `lon7`).
- **Two box orders.** A `rect` is `[south, west, north, east]`; a `bbox` is `[west, south, east, north]`. plan.json
  has both. A cities file's `box` is `[s, w, n, e]`.
- **An element key** is `id * 4 + type`, type 0 node, 1 way, 2 relation (`StateDump.kt`; `key & 3` in
  `place_counts.masks`).
- **Whole or not at all.** Shared files are written under a temporary name (`.tmp`, `.writing`, `.partial`,
  `.part`) and renamed over the old one; a file with such a suffix is a stopped write's leftover.
- **`.npy` files** are numpy version 1, one-dimensional (`npy::header` in `tilestore/src/npy.rs`).

## 1. The tile store

The planet as z14 slippy-map tiles, one generation per day. It lives in CUT`store/` (`STORE` in
`tools/stream/planet_store_day.py`). Rust (`tilestore/`) writes it; the Python prototype
(`tools/stream/tilestore.py`, `tiles.py`) uses the same layout (`tools/stream/tilecheck/storecmp.py` compares two
stores). The zoom is fixed at 14
([the-planet-cut-designed.md](../design/topics/the-planet-cut-designed.md); the measured alternatives are in
[smaller-tiles-for-the-tile-store.md](../design/topics/smaller-tiles-for-the-tile-store.md)).

| File | Holds | Written by | Read by |
|---|---|---|---|
| `store.json` | the zoom and one record per generation | `write_meta` (the cut), `update::update`, `compact`, `punch` | every command; `one_day` takes the last generation's `gen` and `day` |
| `idx-GGGG.npy` | generation G's whole tile index | the cut, each update | `read`, `ways`, `context`, `update` |
| `pack-GGGG.bin` | the tile payloads generation G wrote | the cut (G 0), each update; compaction appends | through an index |
| `rel-GGGG.bin`, `relidx-GGGG.npy` | the relation store and its index | the same | `read`, `ways --rels`, `update` |
| `wtiles-GGGG.npy`, `rtiles-GGGG.npy` | way and relation pair indexes: which tiles hold each way and relation | the cut, each update | `update` (the generation before), `ways`, `context` |

`GGGG` is the generation, four digits. Generation 0 is the planet cut; each daily `tilestore update` adds the next.

**A tile key** is `x << z | y` at the store's zoom (`tiles::key_of`, copied operation for operation from
`tiles.py`, so an edge node lands in the same tile in both languages).

**The tile rule** (`tiles.py` docstring, `pairs::build`): a tile holds every node in it; every way with a segment
crossing it, complete; and every kept relation (tagged, not one the app ignores: `IgnoreRelation.kt`) with a member
node in it or a member way crossing it. A relation's member ways are kept whole once, in the relation store.

### Index and pair rows

```text
idx-GGGG.npy, relidx-GGGG.npy: 24 bytes a row, sorted by key, keys unique
  off size field type
  0   8    key   <i8   tile key; in relidx the relation id
  8   4    pack  <i4   the number of the pack (or rel) file that holds the bytes
  12  8    off   <i8   byte offset in that file
  20  4    len   <i4   byte length

wtiles-GGGG.npy, rtiles-GGGG.npy: 16 bytes a row, sorted by (id, key)
  0   8    id    <i8   way or relation id
  8   8    key   <i8   a tile that holds it
```

An index is complete: `idx-G` lists every live tile, wherever its bytes are. A day writes only the tiles it changed
into its pack; its index is the one before with those entries replaced, and emptied tiles dropped.

### A payload

Both a tile and a relation blob are one packed set of columns (`cols::pack_cols`, `tilestore.py pack_cols`):

```text
zstd, level 3, over:
  i64 k                          the number of columns
  k x (i64 type, i64 n)          type 0 int64, 1 int32, 2 int8, 3 uint8; n values
  the k columns, in order        each byte-shuffled (all first bytes, then all second bytes, ...);
                                 int8 and uint8 columns as they are
```

A tile has 25 columns (`tilestore.py decode_tile`). "Δ" means stored as steps from the value before, the first from
0 (`cols::delta64`, `delta32`; read back with a cumulative sum). Rows are sorted by id within each group.

| # | Nodes | | # | Ways | | # | Relations |
|---|---|---|---|---|---|---|---|
| 0 | id Δ i64 | | 8 | id Δ i64 | | 15 | id Δ i64 |
| 1 | lat7 Δ i32 | | 9 | version i32 | | 16 | version i32 |
| 2 | lon7 Δ i32 | | 10 | timestamp i64 | | 17 | timestamp i64 |
| 3 | tagged: row numbers i32 | | 11 | refs per way i32 | | 18 | members per relation i32 |
| 4 | tagged: version i32 | | 12 | refs Δ i64, all ways in one run | | 19 | member type i8 (0 node, 1 way, 2 relation) |
| 5 | tagged: timestamp i64 | | 13 | tag bytes per way i32 | | 20 | member ref Δ i64 |
| 6 | tagged: tag bytes per node i32 | | 14 | tag bytes u8 | | 21 | role bytes per member i32 |
| 7 | tagged: tag bytes u8 | | | | | 22 | role bytes u8 |
| | | | | | | 23 | tag bytes per relation i32 |
| | | | | | | 24 | tag bytes u8 |

Tags are `k\0v\0` per object, concatenated (`tilestore.py parse_tags`). Timestamps are seconds since the epoch.
Untagged nodes carry a place only; a read gives them version 1 and no timestamp. A relation blob in `rel-GGGG.bin`
has ten columns: the seven way columns for the relation's member ways, then the nodes of those ways as id Δ i64,
lat7 Δ i32, lon7 Δ i32 (`tilestore.py cut`, the relation store).

### store.json

```jsonc
{ "z": 14,
  "generations": [
    { "gen": 0, "day": "YYYY-MM-DD", "from": "<pbf>", "by": "...", "tiles": 0, "bytes": 0, "relBytes": 0 },
    { "gen": 1, "day": "...", "diff": "<osc.gz>", "before": "<planet.loc>", "world": true, "prunePairs": true,
      "tilesWritten": 0, "bytes": 0, "relBytes": 0, "readable": false } ],   // readable: set by compact, punch
  "compactions": [ { "gen": 0, "minDead": 0.25, "copied": {}, "before": {} } ],
  "punches": [ { "gen": 0, "ranges": 0, "bytes": 0, "liveTiles": 0, "liveChanged": 0 } ],
  "damaged": true }                   // only if a punch changed a live tile
```

Each record has more counters and timings (`write_meta` in `main.rs`; `stats` in `update.rs`). Compaction adds
`packBytes` and `relFileBytes` to the newest generation: the recorded length of its pack and rel file.

**Invariants.**
- An update writes `store.json` last, through `store.json.tmp`: files of a generation it does not name are leftovers.
- The store's day is the last generation's `day`; it moves only with the world (one of the three clocks,
  [OPERATING.md §3](../OPERATING.md#3-stopping-holding-resuming)).
- Only compact and punch change a named generation's files, as below. A compaction that stopped leaves bytes past the
  newest pack's recorded length; the next one cuts them off first.

### What compact and punch do

- **`tilestore compact --min-dead 0.25`** (`compact.rs`), after each day's checks. For packs 1 to newest-1 whose
  dead share is at least 0.25, the live tiles are appended to the newest pack (relation blobs likewise to the newest
  rel file) and checked byte for byte; `store.json` marks older generations `"readable": false`; the newest `idx` and
  `relidx` are rewritten to point at the copies; then the copied packs and **every older index** are deleted. Pack 0
  and rel file 0 are never copied. Afterwards only the newest generation can be read.
- **`tilestore punch`** (`punch.rs`), only under 60 GiB free (`PUNCH_BELOW_GB`): zeroes the 64 KiB units of
  `pack-0000.bin` no live tile touches (sparse, so NTFS gives them back), hashing live tiles before and after, and
  removes generation 0's pair files if still there.
- **`update --prune-pairs`** deletes the generation before's `wtiles` and `rtiles` once its own are written. So the
  pairs of D-1 exist only until the day's update: everything a day needs from them is asked first, in `prepare`
  (rule L13 in [the-world-loop-in-rust-what-it-must-keep.md](../design/topics/the-world-loop-in-rust-what-it-must-keep.md)).

The reads' outputs: `tilestore read` writes a PBF and `<pbf>.json` (its timings, `day_metrics.store_reads`);
`ways` and `context` write `.npy` folders described in `main.rs`'s usage and `context.rs`.

## 2. The node file

Every node's place by id: `.scratch/planet-day/planet.loc` (`LOC`) and its clock `planet.loc.state`. Written by
`tilestore loc build` and `loc advance` (`tilestore/src/locfile.rs`); read by `update --before-loc`, by the world
day (`stream.DenseLocations`, read only, and `world_tier2.NodeFile`) and by `loc check`.

```text
planet.loc: osmium's dense_file_array layout, about 115 GB, never sparse
  byte 8 * id:  i32 lon7, i32 lat7
  no such node: ff ff ff 7f ff ff ff 7f    (both 2^31 - 1: osmium's undefined Location; locfile::EMPTY)
```

`planet.loc.state` is one line of text: what the file holds. After `loc advance` it is the instant the diff ends at,
`YYYY-MM-DDT00:00:00Z`; after `loc build`, the `--at` text or `snapshot <file>`. `loc advance` refuses an instant not
after the one there, and writes the state last (through `.tmp`). The loop reads its first ten characters as the node
file's day, and runs `loc advance` only when the state is not yet D's instant (`store_tail`).

Not to be confused with `nodefile.rs`, the streaming cut's temporary file (`scut --nodes`): latitude plus 2^31 first,
so zero bytes mean "no node" and the file can be sparse. Both use the 40 GiB disk floor (`nodefile::under_floor`),
under which update, compact, the streaming cut and `loc build` refuse. `loc advance` has no floor check: it writes
into the existing file in place.

## 3. The world folder W

W holds the world's state rows, its places and its counts for every day. `data/world.json` names it:
`{"world": "<folder>", "seeded": "YYYY-MM-DD", "overture": "<release>"}`; `tools/overture_switch.py adopt` flips it.

```mermaid
erDiagram
  PLAN ||--|{ FILE : "files[]"
  FILE ||--|{ CELL : "cells[]"
  FILE ||--|| WORLD_BIN : "files/f/world.bin"
  FILE ||--o{ PARTS_FILE : "files/f/parts/cell.json"
  CELL ||--|| PARTS_FILE : "one per cell"
  PARTS_FILE }o--o{ PLACE : "part ids"
  WORLD_BIN }o--|| PLACE_SETS : "row.place = set number"
  PLACE_SETS }o--o{ PLACE : "parts[]"
  WORLD_JSON ||--o{ COUNTS_DAY : "one per clock"
  COUNTS_DAY }o--|| PLACE_SETS : "parts list"
  COUNTS_DAY ||--o| DAY_RECORD : "days/D"
```

| Path in W | What | Written by | Read by |
|---|---|---|---|
| `plan.json` | files, cells, rects, time zones | `world_cells.py plan` (once, at a seed) | everything that walks the files (`files_of`) |
| `files/<f>/world.bin` | the file's state rows, WREC | `world_state.seed_w`, then each day (`replace_in_file`, `notes_day.hidden_files`) | the day, `place_counts.count_files` |
| `files/<f>/world-keys.npy` | the distinct keys of `world.bin`, `<i8`, sorted | beside every `world.bin` write | `world_day.rows_of_keys` |
| `files/<f>/cities.json` | the file's cells as engine cities | `world_cells.py plan` | tier 1 and note engines |
| `files/<f>/parts/<cell>.json` | the places whose bbox meets the cell | `world_cells.py plan` | engines (`--parts`), `partcache`, tier 2 |
| `files/<f>/notes.jsonl`, `bbox.poly` | the file's notes clip; its box | `world_cells.py notes`, `refresh_notes` | `world_notes`, note engines |
| `place-sets.json` | the world's table of place sets | `placesets.PlaceSets.save` | ingest, counts |
| `places.json`, `place-bboxes.npz` | every countable place, with outline path and bbox; the bboxes cached | `world_cells.py places`; tier 2 (`bbox_cache`) | `plan`, tier 2 |
| `parts.cache`, `parts.cache.json` | every part outline in one file, and its stamp | `world_cells.py partcache` | engines, when `placesets.parts_cache` finds it current |
| `world.json` | the world's clock and quest list | `seed_w`, then `world_day.record_day` | the loop, the publish |
| `notes-all.jsonl` (+ `.table.npz`), `notes-prev.jsonl`, `gate-notes/` | the union of the files' clips; the one before a refresh; the gate's clips | `world_notes`, `refresh_notes`, `world_gate` | the hidden flags, the gate |
| `touched.npy`, `rects.npy` | every key any day touched; every tier 2 rectangle | `record_day` | `world_day.check` |
| `counts/<D>/` | the counts per place at D | `world_day.counts_at` | gate, publish, facts, backup |
| `days/<D>/` | the day's record | the loop (`record_work`, `store_tail`, `qos.day_done`, `day_metrics`) | publish, facts, backup, heaps |

`places.json` is `{"country", "overture", "places": [...]}`, a place `{"id", "gers", "name", "subtype", "country",
"parent", "osm", "bbox", "geometry"}` with `bbox` `[xmin, ymin, xmax, ymax]`, sorted by id. `nodegrid.json` is
`{"step", "nodes", "cells": [[row, col, n]]}`, the node grid `world_cells.py plan` cut the world from
(`sc-open-quests-engine nodegrid`, `NodeGrid.kt`). A `notes.jsonl` is a notes clip as DATA-FORMAT.md's
"Inputs" describes. Outline paths (in `places.json`, `parts/`, and the cells' `boundary` in `cities.json`) are relative to the repo and
may point outside W: see [OPERATING.md §4](../OPERATING.md#a-file-the-engines-need-is-missing) before deleting
anything under `.scratch/planet` or `.scratch/world-places`.

### plan.json

```jsonc
{ "country": null,                    // null for the world; a country code for a country's plan
  "timeZone": "UTC",                  // the JVM's zone: the cells' one zone, else UTC
  "cellZones": ["..."], "step": 0.05, "nodes": 0, "bbox": [w, s, e, n],
  "cityParts": [ { "id": "osm-<city>", "city": "<city>", "geometry": "<path>" } ],
  "regions": [ { "id": "r0", "bbox": [w, s, e, n], "files": ["f0"], "nodes": 0 } ],
  "files": [ { "id": "f0", "rect": [s, w, n, e], "bbox": [w, s, e, n], "nodes": 0,
               "cells": [ { "id": "f0c0", "rect": [s, w, n, e], "nodes": 0, "parts": 0, "timeZone": "Europe/Berlin" } ] } ] }
```

A file's `bbox` is its rect padded by 2 km (`PAD_M`), what its cut and notes clip cover. The cells tile the globe
with shared float edges, so every quest position is in exactly one cell; the east edge stops short of 180
(`EAST_MAX`). Each cell has the time zone holding most of its nodes and no country codes.

### The state row

The engine's `--dump-state` record is REC; the world keeps it with a place set as WREC
(`tools/stream/placesets.py`). `world.bin` is a bare array of WREC, 28 bytes a row.

```text
off size field  type  (REC is bytes 0-23, StateDump.kt; WREC adds place)
0   8    key    <i8   id * 4 + type
8   4    lat    <i4   the quest position, 1e-7 degrees, kept inside SC's 6-decimal truncation (StateDump.e7)
12  4    lon    <i4
16  2    quest  <u2   index into world.json "quests" (in an engine dump: its sidecar's "quests")
18  1    flags  u1    M_NOW 1, M_AGED 2, M_05 4, M_AGED_05 8, M_2 16, M_AGED_2 32, HIDDEN 64
19  1    kind   u1    0 MATCH: open now at the settings whose bits are set
                      1 DUE: not open now; open from `due` on at the one setting its bit names (no bit: the default)
20  4    due    <i4   kind DUE: minutes since the epoch, a whole day after the clock; else 0
24  4    place  <u4   WREC only: the world place-set number; 0 is no place
```

`HIDDEN` means an open note sits at the row's truncated position; the row counts nowhere. How a row counts at a clock
is `place_counts.masks` (the `M_*` values are `Engine.kt`'s).

**Invariants.** Rows are sorted by (key, quest, kind) (`world_state.ORDER`, `is_sorted`); keys stay under 2^39
(`world_state.merge` checks). A new row goes to the first file whose `rect` holds its position (`world_state.route`);
a removal searches every file. A file is replaced whole (`.bin.writing`), with its `world-keys.npy`; only the hidden
flags are set in place, and a hard-linked file is copied first so `DD/before/` keeps D-1's bytes.

### Place sets

```jsonc
// place-sets.json: append-only, so a set number means the same in every file and on every day
{ "parts": ["9fc3a6b4bdda", "osm-toronto", "city:f0c0", "..."], "sets": [[], [0, 2], [1, 2], "..."] }
```

Set 0 is empty; a set is sorted, distinct indices into `parts`. A part is a 12-hex place id, a counted city's
outline `osm-<city>`, or an engine city `city:<id>`. `placesets.ingest` turns a dump into WREC, interning new sets,
so numbering follows ingest order: a day ingests in file order and replays its writes in order after a stop.

### world.json

```jsonc
{ "clock": "YYYY-MM-DDT00:00:00Z",   // the world's day: one of the three clocks
  "quests": ["..."],                  // quest index -> name; grows, never reorders
  "applied": ["<diff>.osc.gz"],       // every diff taken
  "days": [ { "diff": "...", "today": "...", "changedKeys": 0, "oldRows": 0, "tier1": {}, "cover": {},
              "rectangles": {}, "tier2": {}, "notes": {}, "seconds": {}, "kept": {} } ],
  "record": "placesets.WREC", "placeSets": "place-sets.json" }
```

A day's record (`finish`) is appended, and the file is written whole (`world_day.write_replace`). `kept` is there only
on a resumed day. The publish reads an optional `scVersion` and falls back to `docs/data/quests.json`'s.

### The counts of a day

`place_counts.write`: `counts.json` is `{"clock", "measures", "quests", "parts"}` and `counts.npz` holds three
arrays of one length: `part` (u32, index into `parts`), `quest` (u16, index into `quests`) and `m` (int64, one column
per measure). The measures are `open nodes ways relations agedOnly open05 aged05 open2 aged2` (`MEASURES`), `open`
first. Only pairs with a count are present; the note quest comes from the note engines. Readers rely on the keys'
order (rule L25). The seed's day has no `days/` folder: `counts/<first>/gate1101.json` is its gate
(`world_publish.gated_days`).

### The record of a day

| File | What | Written by |
|---|---|---|
| `day.json` | the day's record, as appended to `world.json` | `finish` into `DD/work/`, copied by `record_work` |
| `engines.json` | each engine's numbers off its log: `schema`, `phases`, `watch`, `unfinished`, `engines`, `reads`, `day` | `day_metrics.write` |
| `steps.json` | every timed step of the day, off `logs/planet-store.log` | `day_metrics.write_steps` |
| `gate.json` | the gate's result; **with `"ok": true` (and `counts.npz` there) the day is gated** (`world_publish._gate_ok`) | copied from `DD/gate/` by `store_tail`, after compaction |
| `qos.json`, `cores.csv` | the power-throttling mode and the cores' load | `qos.day_done` |

The engine heaps of the next days are sized from `engines.json` (`engine_room.peaks`, its keys `t1/<f>`,
`t2/groups/<g>/old|new`, `notes/<f>`). `gate.json`'s keys are set in `world_gate.compare` and `gate`.

## 4. A day's work folder DD

`WDAYS / <D>` in `planet_store_day.py`. Any folder there means a day is open. Removed by `store_tail` when the day
ends; never delete it by hand while a day is open.

| Path in DD | What | Written | Means on a resume |
|---|---|---|---|
| `before/` | D-1's `files/<f>/world.bin` as hard links, its small files copied (`SMALL`), and `done` (the clock, written last) | `snapshot` | the only copy of D-1's world; `restore` needs `done` |
| `day.pkl` | a pickle of `world_day.Day`, less the node places | `world_day.save_day` (via `day.writing`), then read back | `finish` reruns from it |
| `finishing` | a timestamp | before `WD.finish` | a finish began: `restore` first |
| `finished` | empty | after `WD.finish` | skip the finish |
| `gate/<region>/` | `done`, `log.txt`, `out/snapshots/<D>.json` per gate region | `world_gate.clip_side` | a region with `done` is not counted again |
| `gate/gate.json` | the result | `world_gate.gate` | `ok` true: the gate is skipped |
| `recorded` | empty | `record_work` | engines.json and day.json are in W already |
| `work/ways-old/`, `work/context/`, `work/ways-new/` | the store's answers at D-1 and D | `prepare`, `finish` | |
| `work/t2/` | the cover (`codes.npy`, `rects.npy`, `cities.json`, `cells/`, `parts/`); `groups/<g>/`: `cities.json`, the reads `old.osm.pbf`, `new.osm.pbf`, engines `old/`, `new/` | the cover, `rect_rows` | kept behind `done.json` |
| `work/t1/` | `touched.osm.pbf`, an engine folder per plan file | tier 1 | kept behind `done.json` |
| `work/notes/<f>/` | a note engine's output | `counts_at` | kept behind `done.json` |
| `work/day.json` | the day's record | `record_day` | |

`work/t2/rects.npy` is float rows `(cell index, s, w, n, e)`. **`done.json`** (`day_cache.py`), the reuse marker in
a step's folder, is written last (via `done.json.writing`) and counts only when its `clock` is the day's and the
files it names under `needs` exist (engines: `dump`, `side`; the cover: `codes`, `rects`, `cities`). A folder
without one is emptied before its step reruns; `SCOQ_DAY_CACHE=0` ignores them all. The world's own writes are
never kept, always replayed from `before/` (rule L17).

## 5. The engine's inputs and outputs

**The cities file** (`--cities`). The shape is DATA-FORMAT.md's `config/cities.json` entry; the engine reads `id`,
`name`, `relation`, `countryCodes`, `timeZone`, `population`, `landAreaKm2` and `boundary` (`loadCities` in
`Cities.kt`), the boundary an Overpass `out geom` relation. A world cell or tier 2 rectangle is a city like this:

```jsonc
{ "id": "f0c0", "name": "f0c0", "relation": 980000000, "adminLevel": 2, "countryCodes": null,
  "timeZone": "Europe/Berlin", "population": 1, "landAreaKm2": 1.0,
  "boundary": "<path>/cells/f0c0.json", "region": "f0" }
```

`countryCodes: null` gates each quest at its own position (engine/README.md item 4). A tier 2 rectangle
(`f<N>c<M>-<k>`, region `tier2`, `world_tier2.write_engine_files`) is the same plus `"box": [s, w, n, e]`, which only
`tilestore read` uses (`read::tiles_of`), sparing it the boundary file; the engine ignores it.

**Parts** (`--parts <dir>`): `<dir>/<cityId>.json`, `{"schema": 1, "city", "parts": [{"id", "geometry"}]}`. The
counted cities' registries carry more (DATA-FORMAT.md, "Places and parts"); the world's carry only these two.

**The parts cache** (`--parts-cache`, `engine/src/main/kotlin/openquests/PartsCache.kt`):

```text
header:  i32 magic "OQPC" (0x4350514F), i32 version 1, i32 entries, i64 index offset
data:    per entry: i32 rings; per ring: i32 points, then (f64 lat, f64 lon) pairs
index:   at the end, sorted by path's UTF-8 bytes; per entry: i32 path length, path bytes,
         i64 source size, i64 source mtime, i64 data offset, i32 data length
```

Paths are the registries' `geometry` strings; an outline the cache lacks is parsed from its GeoJSON.

**`--dump-state <file>`** (`StateDump.kt`) writes `<file>`, REC records in no order; `<file>.json`, the sidecar
`{"asOf", "record", "matches", "dues", "areaDueDays", "quests"}`; and (every run, `Main.kt`) `<file>.places` (a
u32 run-local set number per record, aligned) and `<file>.places.json` (`{"record", "sets", "parts"}`, the sets as
indices into the run's `parts`). The world day always names it `state.bin` (`stream.engine`).

**An engine folder** of the world day holds `state.bin` and its side files, `out/` (`snapshots/<asOfDate>.json`
and `quests.json`, shapes in DATA-FORMAT.md), `engine.log`, `given.json` (`{"given MB"}`, plus `"first given MB"`
after a retry: `engine_room.note_given`), `engine-failed.log` after a failure for memory, and `done.json`. A gate
region's engine logs to `log.txt`.

## 6. The quest registry and the pins

| File | What | Written by |
|---|---|---|
| `data/quests/v<SC>.json` | every quest of the pinned SC build, resolved | `tools/sc-harness/DumpQuestFilters.kt`, at a repin |
| `config/site-quests.json` | the site's quest list | `tools/site_quests.py take`, from an engine's `quests.json` |
| `engine/SC-VERSION.txt` | the vendored SC tag, commit, patches and file hashes | `engine/sync-sc.ps1` |
| `engine/PORTED-QUESTS.txt` | SC files transcribed rather than vendored, with their upstream hashes | `engine/port_area_quests.py` (adds and updates the lines of the files it ports) and `engine/pin_ports.py` (re-pins every hash at a repin); `engine/sync-sc.ps1` checks it |

The registry: `{"scVersion", "scCommit", "generatedAt", "generator", "questCount", "quests": [...]}`. Each quest
has `name`, `order`, `kind` (`filter`, `custom` or `note`), `class`, `defaultDisabled`, `wikiLink` and more; a
filter quest adds `elementFilter`, `usesAge`, `elementTypes` and `overpassQL`. The world is pinned to one file
(`QUESTS` in `planet_store_day.py`); a newer one (`run.newest_quests_file`) stops the loop, as a new SC release means
a reseed. `config/site-quests.json` is DATA-FORMAT.md's "Quest metadata for the site" without `status`.

## 7. Places

```mermaid
erDiagram
  REGISTRY ||--o{ NAME_LAYER_ROW : "id"
  REGISTRY ||--o{ PARTS_ENTRY : "id, gers"
  REGISTRY ||--o{ WORLD_PLACE : "id"
  CITY ||--o| PARTS_FILE : "config/parts/city.json"
  PARTS_FILE ||--|{ PARTS_ENTRY : "parts[]"
  PARTS_ENTRY ||--|| BOUNDARY : "geometry"
  CITY ||--|| BOUNDARY : "boundary"
  DROPPED ||--o{ REGISTRY : "left out"
  SMALL_SQUARES ||--o{ REGISTRY : "left out, by GERS id"
```

**The place registry**, `data/place-ids/registry.tsv.gz` (`tools/place_ids.py`): gzipped, tab-separated, a header
line, then one row a place sorted by `id`. **The only copy of the ids: never regenerate it.**

Columns (`COLUMNS`): `guid` (a random UUID, never changed or reused); `id` (its first 12 hex digits, the place id
everywhere); `gers` (the GERS id now; an ended place keeps its last); `osm` (`r123` or `w456`); `name`, `subtype`,
`country` (the release's); `state` (`live` or `ended`; an ended place keeps its row and can be revived);
`successors` (an ended place's suggested ids, comma-separated; none when live); `since` (the release it was first
registered with). `Registry.save` refuses to lose a place or change a GUID; `Registry.check` holds the rest.

**A release's folder**, `data/place-ids/releases/<R>/` (`tools/overture_release.py`): `places.parquet`
(`narrow`), `proposals.tsv` (a row per place needing a verdict; columns in `COLUMNS` there), `report.md`,
`exceptions.md`, and from `apply` the staged `registry.tsv.gz`, `former-names.tsv` (`id`, `name`, `until`) and
`apply.json`. The staged registry goes live only at the reseed that takes the release.

**Already in DATA-FORMAT.md** ("Places and parts", "Inputs"): `config/places.json`, `config/parts/<city>.json`,
`config/dropped-places.json`, `config/small-squares.json`, `config/cities.json`, `config/regions.json` and
`docs/places/`. Added here: `data/boundaries/<relation>.json` is a city's Overpass relation and
`data/boundaries/parts/<city>/<osm>.geojson` a part's outline; and `config/regions.json` is still live, as the gate
counts its four `europe-*` regions from `data/cities/<region>.json` (`run.region_cities`).

## 8. Publishing working state

`work/` is `.scratch/world-publish/work/` (`WORK` in `tools/world_publish.py`).

| Path | What | Written by |
|---|---|---|
| `work/local.json` | what was built: `{"schema": 2, "p", "c", "s", "v", "date"}`, each kind (place, children, cities' files) a map of id to hash | `world_publish.build` (`save_manifest`) |
| `work/bucket.json` | the same for what sc-data holds, plus `kept`: files no longer built, left in the bucket | `world_publish.upload` |
| `work/events/<D>.npz`, `work/events.key` | the (place, quest) pairs changed from D-1: `keys`, `open`, `aged`, `counted`; the stamp they were built for | `load_events` |
| `work/daily.lock` | the pid of a running `daily`; stale after 12 h | `world_publish.daily` |
| `data/site-deployed.json` | the last deploy: `{"docs", "config", "day", "at"}`, git trees and time | `run.publish_site` |
| `data/facts/` | every count as Parquet | `tools/facts.py` |

An events key is `(place id as a 48-bit integer) << 8 | quest index` (`QBITS`, `CITY` for a counted city). Losing
`bucket.json` means a full re-upload; deleting `site-deployed.json` forces a deploy.

**The facts** (`tools/facts.py`), in hive layout so DuckDB reads `source` and `date` off the path:

```text
data/facts/counts/source=<S>/date=<D>/data.parquet   place, within, quest, then the measures (nullable int32):
                                                     open nodes ways relations aged_only open05 aged05 open2 aged2 open_all_notes
data/facts/places/source=<S>/date=<D>/data.parquet   place, within, kind (city | part | world), the denominators,
                                                     json_int, has_parts, has_aged
```

`<S>` is a region id or `world`; null is "not measured", not 0; the run's header is in the Parquet metadata under
`sc-open-quests`.

## 9. Markers and locks

Who writes each, and what to do about it, is in [OPERATING.md §3](../OPERATING.md#3-stopping-holding-resuming) and
[§8](../OPERATING.md#8-switches). The formats:

| File | Format | Meaning |
|---|---|---|
| CUT`HOLD` | `<iso> pid <pid>: <reason>` from `store_lock.reading`; free text from a person | no day taken or resumed |
| CUT`PAUSE` | free text, the reason (`day_cache.PAUSE`) | the running day stops at its next checkpoint |
| CUT`STOPPED` | `<iso> <reason>` (`planet_store_day.stop`) | every run refuses until a person deletes it |
| CUT`RUNNING` | `<iso> <pid>`, two tokens, created exclusively | a run is moving the store (six readers split it: rule L6) |
| CUT`RUNNING.gone-<pid>-by-<pid>` | a dead run's RUNNING, moved aside | a takeover |
| `store.json`, `planet.loc.state`, W`world.json` | sections 1-3 | the three clocks |
| DD's `before/done`, `finishing`, `finished`, `recorded`, `done.json` | section 4 | how far the day got |
| `data/inputs.lock`, `data/pipeline.lock` | a pid (`run.INPUTS_LOCK`, `run.LOCK_PATH`) | `inputs`, or `history` and the deploy, running |
| `work/daily.lock` (section 8) | a pid | a publish running |
| `~/Code/.osm-data/europe/pins.json` | `{clip name: reason}` (`pins_edit`) | a Europe clip kept as a gate oracle |
