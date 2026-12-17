# tilestore

The planet tile store, in Rust. As of 2026-12-01.

It holds the whole planet as z14 tiles, one new generation a day, kept current by the daily diffs. It also keeps the
node file (every node's place by id), answers reads of any box at any readable generation, and compacts itself. The
world day (`tools/stream/planet_store_day.py`) drives it; nothing else writes the live store.

Where it sits among the other parts: [architecture.md](../contributing/architecture.md), "The parts". What its files
look like on disk: [data-structures.md](../contributing/data-structures.md). The words used here:
[glossary.md](../contributing/glossary.md).

## What it is and why it exists

Tier 2 of the world day recounts area quests around each day's changes, at D-1 and at D. That needs the map data of
any box, at two instants, for the whole planet. Two planets on disk, or a way index of about 280 GB, were too much.
The answer was a tile store: z14 tiles as small packed payloads, each with every element in it and every way that
crosses it, whole. A day rewrites only the tiles its diff reaches, into a new generation, so D-1 stays readable
beside D ([tier-2-for-the-world-the-store-designed.md](../design/topics/tier-2-for-the-world-the-store-designed.md)).

- **First in Python** (`tools/stream/tilestore.py`, `tiles.py`): the prototype, still the reference for the layout.
  Smaller tiles were measured and not taken; the store stays at a fixed z14
  ([smaller-tiles-for-the-tile-store.md](../design/topics/smaller-tiles-for-the-tile-store.md)).
- **Then in Rust** (11-15): the cut of the Europe clip went from about 32 minutes to 36 seconds, with the same store
  byte for byte. The tile maths follows `tiles.py` operation for operation
  ([the-tile-store-in-rust-the-cut-a-spike.md](../design/topics/the-tile-store-in-rust-the-cut-a-spike.md)).
- **Then the planet** (11-15 to 11-17): a streaming cut that never holds the file in memory, the node file on disk,
  the daily update, compaction. The planet cut ran in 1 h 42 min, and the store has moved forward by one diff a day
  since ([the-planet-cut-designed.md](../design/topics/the-planet-cut-designed.md)). The earlier groundwork for a
  whole-planet count is in [the-whole-planet-made-ready.md](../design/topics/the-whole-planet-made-ready.md).

The rule that shaped the code: **every change is held against an oracle.** The Rust store writes the Python
prototype's layout, so the Python checks in `tools/stream/tilecheck/` work on it unchanged.

## Build and run

```
cd tilestore
cargo build --release        # -> tilestore/target/release/tilestore.exe
cargo test
```

- The crate builds on Windows only: it calls `GetDiskFreeSpaceExW` and the zeroing control directly, and runs
  `fsutil` for sparse files. It was set up with Rust stable-msvc (rustup) and Visual Studio 2022's linker.
- Dependencies (`Cargo.toml`): `osmpbf` (reads PBF), `rayon` (threads), `zstd` (payloads), `flate2` (zlib blobs and
  `.osc.gz`), `serde_json` (`store.json`), `mimalloc` (the global allocator: the system heap made history reads three
  times slower on 24 threads), `memmap2` (the node file), `quick-xml` (diffs).
- **The loop runs a copy.** At each start, `planet_store_day.py` copies `target/release/tilestore.exe` to
  `.scratch/planet-day/tilestore-daily.exe` and runs only that, so a rebuild does not touch the binary in use.
  Other callers (`tools/world_cells.py`, `tools/stream/storecheck_cities.py`, `tools/stream/tilecheck/`, the tests)
  run `target/release/tilestore.exe` directly.
- **Never build beside a running day** (14:45 until the publish line): a build's memory counts against the commit
  charge the day's engines need. Build in the gap after the publish, or under HOLD.
- **Swapping the binary between days**: keep the old exe, put the new one at `target/release/tilestore.exe`, one change
  per day ([OPERATING.md](../OPERATING.md), §5).

## Subcommands

All of them are in `src/main.rs`'s header comment, with every flag. The usage text the binary prints lists only four.
`S` is a store folder, `G` a generation (`--gen -1`, the default, is the newest), `T` a stamp like
`2026-11-12T00:00:00Z`. Times are from the 11-29 day's log (`tests/fixtures/planet-store-2026-11-29.log`) unless said
otherwise.

### Writing a store

| Command | What it does | Who calls it | Time |
|---|---|---|---|
| `cut --pbf X.osm.pbf --out S --day D [--z 14]` | Cuts a whole file held in memory into generation 0. Right for a clip; the oracle for `scut`. | `planet_store_day.py`: the Europe clip of D, for `subcmp` | 22 s (Europe clip) |
| `scut --pbf X --out S --day D [--at T] [--nodes F.loc [--sparse]] [--bucket-z 8] [--file-z B] [--cut-gib 2] [--keep-spill]` | The streaming cut (`stream.rs`): three passes and buckets. With `--at`, a history file as it was at T. With `--nodes`, node places in a file by id, deleted after pass 2. | By hand, at a planet re-cut | 1 h 42 min, planet (11-16) |
| `update --store S --diff N.osc.gz (--before D-1.osm.pbf \| --before-loc planet.loc) --day D [--polygon P \| --world] [--prune-pairs] [--group-z G \| --group-mib M]` | A day's diff into a new generation. `--world`: every tile is in the region. `--group-mib M`: the reached tiles rebuilt in groups of about M MiB. `--prune-pairs`: the generation before's pair indexes deleted. | `planet_store_day.py` with `--before-loc --world --group-mib 512 --prune-pairs`; rehearsals in `world_day.update_store` and `store_context.py` | 303 s |
| `compact --store S [--min-dead 0.0] [--dry-run]` | Copies the live tiles and relation blobs of older daily packs into the newest generation's files, then removes the old packs and older indexes. Pack 0 is never copied. | `planet_store_day.py` and `world_day.run`, with `--min-dead 0.25` | 774 s on 11-29, an outlier |
| `punch --store S [--dry-run]` | Zeroes the whole 64 KiB units of pack 0 that no live tile touches, in a sparse file. Hashes every live tile before and after. Removes generation 0's pair indexes. | `planet_store_day.py`, only under 60 GiB free | Can take hours (about 0.5 s a range) |

### The node file

| Command | What it does | Who calls it | Time |
|---|---|---|---|
| `loc build --pbf X.os[mh].pbf [--at T] --out F.loc` | Every node's place at T, by id, in osmium's dense_file_array layout. Writes `F.loc.state` last. | By hand; the tests | — |
| `loc advance --loc F.loc --diff N.osc.gz --at T` | A day's last version of each node written in place. Refuses a T not after `F.loc.state`'s. | `planet_store_day.py` | 34 s |
| `loc check --loc F.loc --pbf Y.osm.pbf` | Every node of a snapshot against the file. Exit 1 if any differ. | `planet_store_day.py`, against the Europe clip of D | 179 s |

### Reading a store

| Command | What it does | Who calls it | Time |
|---|---|---|---|
| `read --store S [--gen -1] --cities C.json [--base DIR] [--ring 300] --out Y.osm.pbf [--stamp T] [--blobs zlib6\|zlib1\|raw] [--index map\|load] [--payloads ordered\|serial] [--depth 8]` | The tiles under each city's box plus the ring, joined into one PBF for the engine. Writes `Y.osm.pbf.json` beside it (counts, the seconds by step, the modes). `--index map` (the default): the tile index and the relation index are mapped while their rows are looked up and let go before a payload is read, in place of 1 GB read whole (`load`, the way before 12-03; 0.4 s a read). `--payloads ordered` (the default): payloads read by pack and offset, those within 64 KiB of each other in one call, over `--depth` threads each with its own handles; `serial` is one after another in key order. With no flag, `TILESTORE_READ_INDEX=load` and `TILESTORE_READ_PAYLOADS=serial` give the old ways back; the PBF is the same bytes in every combination. `--blobs`: the PBF's blobs at zlib level 6 (the default, the same bytes as before the flag), level 1, or not deflated; `world_day.py` passes `--blobs zlib1` unless `SCOQ_READ_BLOBS` says `zlib6` (nothing passed) or `raw` (since 2026-12-05), and `tilecheck/blobcmp.py` holds a mode against the default. | `world_day.py` (tier 2's reads), `world_cells.py`, `storecheck_cities.py` | 2–26 s a group |
| `ways --store S [--gen -1] --ids W.npy [--rels R.npy] --out DIR` | Each way's refs and their places at G. | `world_day.py` (prepare, at D-1) | 9–82 s |
| `context --store S [--gen -1] [--ways ...] [--rels ...] [--nodes N.npy --node-places NP.npy] [--points P.npy] [--crossing X.npy] ... --out DIR` | What tier 2's cover needs around the day's changes: ways, relations, nodes, the areas holding each point, crossing ways. Output files are listed in `context.rs`. | `tools/stream/store_context.py`, from `world_day.py` at D-1 and at D | 7–27 s a call |

### Tools for history files and timing

| Command | What it does | Who calls it |
|---|---|---|
| `at --pbf X.osh.pbf --at T [--out Y.osm.pbf] [--stamp T]` | A history file at a date, as a snapshot PBF, by osmium's rule. | `tools/stream/tilecheck/atcheck.sh` |
| `ptime --pbf X --nodes F.loc [--at T] [--z 14] [--sparse] [--keep]` | Passes 1 and 2 of the planet cut, timed, with no store written. | By hand (53 min on the planet, 11-15) |

## Module map

| File | What it holds (from its header) |
|---|---|
| `main.rs` | The subcommands and their flags; the in-memory cut; `store.json` for a cut. |
| `clip.rs` | A clip in memory, by row: nodes, ways and relations in id order. |
| `cols.rs` | A payload's columns as `tilestore.py` packs them: byte-shuffled, zstd level 3. |
| `compact.rs` | Compaction by copying forward. |
| `context.rs` | The context query: what tier 2's cover needs around a day's changes. |
| `history.rs` | A history file read at a date, by osmium's rule. |
| `locfile.rs` | The node places by id in osmium's dense_file_array layout (`planet.loc`). |
| `nodefile.rs` | The cut's node file by id (eight zero bytes mean "no node"); the disk floor. |
| `npy.rs` | The two `.npy` files the Python store reads: the index and the (id, key) pairs. |
| `osc.rs` | A day's diff, read as osmium reads it: the last version of every object. |
| `pairs.rs` | The tile rule: which nodes, ways and relations each tile holds. |
| `pbf.rs` | A small PBF writer (the `osmpbf` crate only reads). |
| `ptime.rs` | The planet cut's passes 1 and 2, timed. |
| `punch.rs` | The cut's pack given back in place. |
| `read.rs` | The read: the tiles under a set of boxes joined into one PBF. |
| `stream.rs` | The streaming cut: three passes, then the buckets one by one. |
| `tiles.rs` | The tile maths of `tiles.py`, operation for operation. |
| `update.rs` | The day's update, step for step as `tilestore.py update`. |
| `ways.rs` | The way lookup: refs and their places at a generation. |

## Safety rules in the code

**The 40 GiB disk floor.** `nodefile::floor()` is 40 GiB. These refuse or stop under it:
- `update`, before it reads the diff: "under the floor ... nothing written".
- `compact`, after planning and before any copy: "under the disk floor: nothing written".
- `loc build`, and the cut's large writers (the node file, the spill, the pack), which also delete what they wrote.

`TILESTORE_TEST_FLOOR_GIB` sets another floor, to show by hand that a run stops. No tracked test sets it. Note that
`loc advance` does not check the floor, though `OPERATING.md` and a comment in `planet_store_day.py` say it does. The
loop asks for 115 GiB free before it takes a day: 75 for the day, plus this floor.

**The update cannot be redone.** With `--prune-pairs`, `update` deletes generation D-1's `wtiles` and `rtiles` once
D's are written (the planet's way pairs are about 22 GB). After that, nothing can ask D-1 about its ways or relations.
So the loop asks everything it needs from D-1 before the update and saves it in `day.pkl` and `work/context` (rule
L13 in [the-world-loop-in-rust-what-it-must-keep.md](../design/topics/the-world-loop-in-rust-what-it-must-keep.md)).
`update` writes `store.json` last, through a temporary file and a rename: until then, the new generation's files are
only leftovers.

**What stays readable, and until when.** A generation's data has two lifetimes:
- Its pair indexes (`wtiles-G`, `rtiles-G`), needed by `ways` and by `context` for ways and relations, go at the next
  `update --prune-pairs`.
- Its tile index (`idx-G`), needed by `read` and by `context` for nodes, points and crossings, stays until `compact`
  removes it. `compact` and `punch` both mark the older generations `"readable": false` in `store.json` before
  changing any file; after either, only the newest generation can be read. The readers do not check that flag
  themselves.

**Copies are checked.** `compact` reads back every copy and holds it against its source before the indexes change.
`punch` hashes every live tile before and after; a change marks the store `damaged` and stops.

**Exit codes.** 0 is done. 1 is `loc check` finding a difference. 2 is an unknown subcommand. Every refusal (the
floor, a missing flag, a failed assert, a damaged store) is a Rust panic, which exits **101**. The loop then writes
STOPPED. A floor refusal has written nothing, so the store is whole: free space, delete STOPPED, start again
([OPERATING.md](../OPERATING.md), §4, "Disk").

`TILESTORE_TEST_PUNCH_LIVE`, `TILESTORE_TEST_NO_NEEDS` and `TILESTORE_TEST_WAY_CODING` are by-hand negative controls
for throwaway copies, never for the live store.

## Tests

`cargo test` in `tilestore/` runs sixteen unit tests, in `src/` (there is no `tests/` folder):
- `read.rs`: near payloads of a pack are joined into one call, up to a span; the ordered payloads are the serial
  ones (three packs, empty and overlapping payloads, depths 0 to 64); a payload past a pack's end is refused; a
  mapped index finds what a loaded one finds; a mapped index keeps its rows whatever is done to its file, and frees
  the file when let go (`--nocapture` prints what Windows allowed: on 12-03, rename over it and remove yes, create
  in place no, error 1224).
- `history.rs`: one object over three blocks; a deletion at a block's start; random files cut at random.
- `osc.rs`: coordinates parsed as osmium parses them.
- `punch.rs`: dead ranges are whole untouched units.
- `context.rs`: points find what the old loop found; a tile places its closed ways once.
- `pbf.rs`: a blob holds the same payload in every `--blobs` mode; the default is zlib level 6, byte for byte; an
  unknown mode is refused.

`tests/test_tilestore_update.py` (Python, run from the repo root) builds a small clip and a diff, then:
- `test_rust_update_equals_fresh_cut`: the Rust cut, then its update, against its own cut of the clip after the diff,
  and against the Python update.
- `test_rust_node_file_built_and_moved_forward`: `loc build` and `loc advance` against pyosmium's file byte for byte;
  `loc check` passes the right day and fails the wrong one; an old diff is refused.

Both skip when `target/release/tilestore.exe` is not built. They need `numpy` and `osmium` (pyosmium).

**Proving a change: equal outputs on real data.** Unit tests are not the bar. A change to the store is run old binary
against new on a real day's inputs, and the outputs compared:
- `tools/stream/tilecheck/storecmp.py`: two stores, a generation each, tile for tile, blob for blob, pair for pair.
- `subcmp.py` and `why.py`: the planet's generation against a cut of the Europe clip, inside the clip. The loop runs
  these every day.
- `waycmp.py`, `ctxcmp.py`, `pbfcmp.py`, `atcheck.sh`: `ways`, `context`, `read` and `at` against their oracles.

Example: the points fix of 11-26 cut one `context` call from 455 s to 60 s. Run on generation 24's inputs, 40 of the
47 output files were the same bytes, and every counter was equal. The other seven, the `v_*` files, held the same
220,164 ways in another order. That order comes from a hash map, so it differs between two runs of the same binary
too. It was shown by running the new binary twice
([journal/2026-11-26-performance-review-of-the-traces-and-logs.md](../journal/2026-11-26-performance-review-of-the-traces-and-logs.md)).
So compare `v_*` files as sets, never byte for byte ([OPERATING.md](../OPERATING.md), §4, "Two runs of the same day are
not byte-equal").

## The Rust port of the world day (not merged)

Branch `rust-world-day` moves the world day's Python data work into this binary, one step at a time. Each step is
proven equal to the Python step on real days. **It is not on main.** The owner's rule is that it merges only once the
whole world day is in Rust. Until then, everything above describes main, and the live loop runs main's binary. The
plan and its rules: [rust-for-the-world-days-python.md](../design/topics/rust-for-the-world-days-python.md).
