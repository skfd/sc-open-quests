# The world day's code (`tools/stream/`)

A guide for a developer changing the world day's Python. As of 2026-12-01. How to run and watch it is in
[OPERATING.md](../../OPERATING.md); where it sits among the parts, [architecture.md](../../contributing/architecture.md);
the day's flow step by step, [data-flows.md](../../contributing/data-flows.md); the files it reads and writes,
[data-structures.md](../../contributing/data-structures.md); the words, [glossary.md](../../contributing/glossary.md).

## What it is

Once a day, `planet_store_day.py` moves three things from day D-1 to day D together, by the planet's daily diff:
the **tile store** (its last generation and day, `store.json`), the **node file** (`planet.loc`, its day in
`planet.loc.state`) and the **world** (the state rows and counts per place, clock in `world.json`). W, the world
folder, is whatever `data/world.json` names (today `.scratch/planet/world-1101`). The three clocks are the whole
state: a run reads them to decide whether to start a new day, resume a stopped one, or stop. The world day itself
(`world_day.py`) recounts with the engine only what the diff touched: tier 1 (the changed elements), tier 2 (area
quests in rectangles around the changes, at D-1 and at D) and the notes. Then it writes the counts per place, and
the gate holds 32 European cities against the engine on the Europe clip of the same instant.

Every change keeps the rules in
[the world loop: what it must keep](../../design/topics/the-world-loop-in-rust-what-it-must-keep.md) (its line
numbers are a branch commit's: go by the function names). In short:

- **L1-L6, starting and ending a run:** STOPPED refuses a run. RUNNING is created exclusively as `"<iso> <pid>"`,
  a format other tools read (L6). Once RUNNING is claimed, the publish always runs, in `main`'s `finally`.
- **The markers table:** STOPPED (only `stop()` writes it, only a person removes it), HOLD (no new day), PAUSE (the
  day stops at its next checkpoint, exit 0) and RUNNING.
- **L7-L10:** any failure inside a day is a STOPPED (`guarded`). `STOPPED:` appears in the log only on a real stop.
  HOLD is checked before the resume. The PAUSE checkpoints come before work, never in the middle of it.
- **L11-L15, the order of a day:** the store's update is the one step that cannot be redone, so `prepare` asks
  everything of D-1 before it. `gate.json` in `W/days/D` is what says a day is gated, so it is copied last.
  `finish` writes the world in a fixed order, and engine results are taken in input order.
- **L16-L19, resume:** the world's writes are never kept, always replayed from `before/`. Only steps behind a
  `done.json` marker are reused.
- **L20-L24, engines:** admission by the commit charge. Heaps come from past peaks, with one retry. A running engine
  is never killed. QoS never stops a day.
- **L25-L30:** the files and the log lines other tools read, and the switches.
- **H1-H9:** hazards found in the Python loop. H1-H5 and H7-H9 are fixed on main (`tests/test_loop_hazards.py`).
  **H6 is still open:** an engine's kill reaches only its `cmd.exe` launcher, and `engine_room.memory_failure` looks
  for `hs_err_pid*.log` in the repo root, where a sibling engine's file can be taken for this one's.

## Module map

**Live** means imported by `planet_store_day.py` or `world_day.py` (directly or through a live module), or run by
the loop as a child process.

**The loop**

| File | Live | What it does |
|---|---|---|
| `planet_store_day.py` | entry | The loop: starts a run, takes each day in turn, resumes a stopped one, runs the gate and the store's checks, publishes. |

**One day**

| File | Live | What it does |
|---|---|---|
| `world_day.py` | yes | One world day: `prepare` (before the store's update), `finish` (after it), `run` and `check` for a rehearsal. Builds the engine runs for tiers 1 and 2 and the notes. |

**Tiers**

| File | Live | What it does |
|---|---|---|
| `world_state.py` | yes | The world's state files (`world.bin`, sorted by key, quest and kind) and their names; `tier1_mask`, `route`, `in_keys`. Its CLI (`sort`, `seed`, `apply`, `check`, ...) is used for seeding. |
| `world_tier2.py` | yes | Tier 2's cover for the whole world: the cells a day touched, merged into rectangles (`cover`, `after_cover`), and the node places (`NodeFile`, `SparsePlaces`). |
| `tier2.py` | yes (constants, `merge_rects`) | Tier 2 of the regional stream prototype. `world_tier2` takes its grid constants and rectangle merge. |
| `notes_day.py` | yes | Notes at a clock: the hidden flags (`hidden_files`, `notes_table`) and the note quests counted by the engine (`note_quests`). |
| `store_context.py` | yes (`DayContext`) | What the cover needs from the store around the changes (`tilestore context`), asked at D-1 in `prepare` and at D in `finish`. |

**Places and counts**

| File | Live | What it does |
|---|---|---|
| `placesets.py` | yes | The world's append-only table of place sets (`PlaceSets`), and engine dumps read into rows with world set numbers (`ingest`). |
| `place_counts.py` | yes | Counts per place at a clock from the rows (`count_files`, `write`): `W/counts/D/`. |

**The gate**

| File | Live | What it does |
|---|---|---|
| `world_gate.py` | yes | The gate: the 32 cities counted by the engine on the Europe clip (`clip_side`), compared with the world's counts (`compare`), 0.1% bar. Also a CLI for a gate by hand. |
| `storecheck_cities.py` | yes (`engine`) | The engine run the gate uses per region. Its CLI is the first store-against-clip check. |
| `tilecheck/subcmp.py` | child | The store's new generation against a cut of the Europe clip, tile for tile, 2 km inside its edge. |
| `tilecheck/why.py` | child | Explains every tile `subcmp` found differing (the ways the clip's extract drops). |
| `tilecheck/adaptive.py`, `atcheck.sh`, `chain-z.sh`, `ctx5172.py`, `ctxcmp.py`, `day12.sh`, `edge.py`, `idxcheck.py`, `oshdates.py`, `pbfcmp.py`, `peak.ps1`, `reledge.py`, `storecmp.py`, `waycmp.py` | no, historical | Checks from building the tile store (tile sizes, the history reader, `tilestore context` and `ways` against a clip, Rust against Python), kept to re-run. |

**Machinery**

| File | Live | What it does |
|---|---|---|
| `engine_room.py` | yes | Room in the commit charge for one more engine (`Room`, `in_room`), and each engine's heap from past peaks (`heap_for`). |
| `day_cache.py` | yes | The `done.json` markers (`done`, `mark`, `clear`) and PAUSE (`check_pause`, `Paused`). |
| `file_pool.py` | yes | The day's passes over its files, a few at a time, with results in file order (`ordered`, `SmallFiles`). |
| `day_metrics.py` | yes | `W/days/D/engines.json` (each engine's numbers, read off its log) and `steps.json` (the day's steps, read off the loop's log); `report` CLI. |
| `qos.py` | yes | Keeps the day's processes off Windows power throttling (`SCOQ_QOS`), and records CPU per engine and per day. |
| `store_lock.py` | yes, imported through `storecheck_cities`; the loop never calls `reading` | A reader's hold on the store (`reading`, writing HOLD), for `tools/world_cells.py` and `storecheck_cities`. |

**Prototypes, benchmarks, rehearsals**

| File | Live | What it does |
|---|---|---|
| `stream.py` | yes (`engine`, `read_diff`, `write_small_pbf`, `DenseLocations`, `minute`) | The regional stream prototype. Its functions are the live engine launcher, diff reader and small-PBF writer. |
| `tilestore.py`, `tiles.py` | yes, through `tilecheck/subcmp.py` and `why.py` | The Python tile store and its tile rule, before the Rust one. The two daily checks read stores with them. |
| `world_europe_r1.py` | no | The world day rehearsed on a Europe-clip world (`setup`, `days`, `oracle`). See "Developing safely". |
| `notes_check.py` | no | `notes_day` held against the engine on a region's extract at two clocks. |
| `world-europe.sh` | no, historical | The world's tier 1 on five November days, through the old `world_state.py apply`. |
| `world-days.sh`, `europe-test.sh`, `europe-t2.sh`, `europe-t2d.sh`, `europe-t2n.sh`, `europe-area.sh` | no, historical | November's stream experiments on europe-west and the world's first tier 1 catch-up. |
| `overpass/bench.sh`, `opbench.py`, `split.py` | no, historical | Overpass with attic benchmarked as tier 2's store (not adopted). |
| `proto/`: `README.md`, `fetch.py`, `replay.py`, `flips.py`, `count.sh`, `store.py`, `day.py`, `planet.sh`, `state_size.py`, `count_nodes.py` | no, historical | The stream's first scripts, 11-09 to 11-10 ([proto/README.md](proto/README.md)). |

Outside this folder, `tools/overture_switch.py` imports `planet_store_day` (for `pins_edit`), `placesets` and
`world_day`, and runs `world_state.py seed` and `world_gate.py`. `tools/world_cells.py` imports `store_lock` and
`placesets`. A change here can break those too.

## The call graph of one day

```mermaid
flowchart TD
  main["planet_store_day.main<br/>refuse_if_stopped, waits, claim_running,<br/>copy tilestore.exe, qos.start"] --> days["days"]
  days --> one["one_day<br/>PAUSE? HOLD? read the three clocks"]
  one -- "store D, node file D-1" --> resume["resume: world_finish if needed,<br/>world_gate, store_tail"]
  resume --> days
  one -- "all three at D-1" --> chk["diff and Europe clip found, day_disk_short,<br/>WD.refresh_notes if notes end before D,<br/>quests file check, keep_diff"]
  chk --> snap["snapshot: W hard-linked into before/"]
  snap --> prep["WD.prepare, then WD.save_day,<br/>WD.load_day read back (day.pkl)"]
  prep --> upd["DC.check_pause, then<br/>tilestore update --world --group-mib 512 --prune-pairs"]
  upd --> fin["world_finish: WD.load_day,<br/>restore if a finish began, WD.finish"]
  fin --> gate["world_gate: WG.gate<br/>clip_side, compare, gate.json"]
  gate --> tail["store_tail: loc advance, loc check, cut,<br/>subcmp.py, why.py, record_work,<br/>delete_bulk beside compact, gate.json to W/days/D,<br/>pins_edit, punch if short, qos.day_done"]
  tail --> after["DM.write_steps, write_facts"]
  after --> days
  days --> fin2["main's finally: RUNNING removed,<br/>publish (run.py site)"]
```

There is no `update` function: the store's update is a `run([EXE, "update", ...])` call in `one_day`, and `run`
stops the day on any non-zero exit code.

**`world_day.prepare`** (needs D-1, so it runs before the update): `stream.read_diff`; `way_lookup` (`tilestore
ways`, the changed ways' old refs); the node places as `world_tier2.NodeFile` with the diff's overlay;
`world_tier2.changed_keys`; `store_context.DayContext.before` (`tilestore context` at D-1); `old_rows_of`, the
state's rows of every changed key. It returns a `Day`, which is pickled to `day.pkl`.

**`world_day.finish`**, in this order (L15):

1. **The cover** (marker in `work/t2`): `way_lookup` for the changed relations' member ways at D,
   `DayContext.after` and `hooks`, `world_tier2.cover`, `world_tier2.after_cover` (the rectangles, `cities.json`,
   `parts`, `rects.npy`).
2. **Tier 1** (marker in `work/t1`): `stream.write_small_pbf` (`touched.osm.pbf`). Then one `engine_dump` per plan
   file, then `dump_rows`, `world_state.tier1_mask`, `world_state.route`, `tier1_rewrite`.
3. **Tier 2:** `rect_rows` for `old` (generation D-1 at D-1's clock), then `new` (generation D at D's clock). Each
   reads every group with `tilestore read` and runs one `engine_dump` per group. Then `delta_w`, then `sets.save`.
4. **The notes:** `world_notes`, then `notes_day.hidden_files` with `notes_day.notes_table`.
5. **The counts:** `counts_at`, which runs `notes_day.note_quests` per file, then `place_counts.count_files` and
   `place_counts.write`.
6. **The record:** `record_day` writes `world.json` (clock D), `work/day.json`, `touched.npy` and `rects.npy`.

## How engines are run from here

Every engine is the Kotlin install's `sc-open-quests-engine.bat count`, started with `cwd` at the repo root. The tier
and note engines use the newest `data/quests/v*.json`, and their `JAVA_OPTS` carry `-Duser.timezone=UTC`,
`-Duser.language=en`, `-Duser.country=CA` and `-Xmx<heap>g`. The gate's take the region's zone and a heap from
`run.engine_env`.

| Engine | Built in | Input | Extra options | Output (in the day's `work/`) |
|---|---|---|---|---|
| Tier 1, one per plan file | `world_day.engine_dump` → `_engine_dump` → `stream.engine` | `t1/touched.osm.pbf`, the file's `cities.json` and `parts` | `-Dopenquests.areaPass=false` | `t1/<f>/`: `engine.log`, `state.bin` and its side files |
| Tier 2, one per group and side | `rect_rows` → `_engine_then_drop` → `engine_dump` → `stream.engine` | `t2/groups/<g>/<old\|new>.osm.pbf` from `tilestore read --ring 300` | `-Dopenquests.areaPaddingM=300` | `t2/groups/<g>/<old\|new>/`; the PBF deleted after the run unless `WORLD_T2_KEEP_PBF=1` |
| Notes, one per plan file | `counts_at` → `notes_day.note_quests` | `empty_pbf`, the file's `notes.jsonl` | `-Dopenquests.areaPass=false`, no `--dump-state` | `notes/<f>/`; the counts are read from its snapshot |
| Gate, one per region | `world_gate.clip_side` → `storecheck_cities.engine` | the Europe clip of D, the region's cities | heap from `run.engine_env` | `gate/<region>/`, with a `done` file each |

**Heaps.** The tier and note engines go through `engine_room.in_room`. `heap_for` gives 1.5 times the engine's
highest peak in the newest three kept days' `engines.json` (keys `t1/<f>`, `t2/groups/<g>/old|new`, `notes/<f>`).
That figure is at least 3 GB and at most the day's heap, which is 8, the value `planet_store_day` passes to
`prepare`. Below the day's heap, `-XX:+ExitOnOutOfMemoryError` is added, and an engine that fails for memory there
runs once more at the day's heap (once only; its log is kept as `engine-failed.log`). The room admits an engine only when the commit charge
holds it beside the engines already alive. Beside each log go `given.json` (the heap) and, under QoS, `cpu.json`.
The gate's engines do not use the room: `run.engine_env` sizes their heap and waits for memory, and raises
`run.MemoryBusy`, which ends the run with no STOPPED.

**Reuse.** `engine_dump` first asks `day_cache.done(out, clock, needs=("dump", "side"))`. If a marker is there, the
engine is not run again. Otherwise it calls `check_pause`, empties the folder (`clear`), runs, then writes
`done.json` with `mark`. A note engine's marker holds its counts (`result`). Dumps are always ingested again, in
file order and group order, because ingesting numbers the place sets.

`JAVA_HOME` is honoured by `stream.engine` and `notes_day.note_quests` when it is set (else Android Studio's jbr);
`run.engine_env` always uses the jbr for the gate.

## Developing safely

**Every file here is live while a day runs** (14:45 until the publish line). Some steps run in process pools
(`world_tier2.rectangles`, `notes_day.notes_table`, `notes_day.hidden_files`). On Windows each worker starts a fresh
Python that imports the modules again from disk. Lazy imports and child scripts (`tilecheck/subcmp.py`, `why.py`,
`tools/clip_notes.py`, `tools/facts.py`, `run.py site`) load from disk too. So an edit on main can reach a running
day halfway through. Change code only between days, under HOLD, as
[OPERATING.md section 5](../../OPERATING.md#5-changing-code-or-binaries) says. Tests and rehearsals fall under the
same rule: they take commit charge the day's engines need.

**`day.pkl` is a pickle of `world_day.Day`,** including its `ctx`, a `store_context.DayContext`. A day stopped under
old code resumes under new code, so a change to `Day`'s fields or a rename in `store_context` must still load an
older `day.pkl`, or must land with no day open.

**A new step must:**

- **Call `day_cache.check_pause("<what>")` before it starts work, never in the middle.** A wait for room checks
  PAUSE through `engine_room.ROOM.stop_check`, which `world_day` sets at import.
- **Be kept behind its own marker if it is costly and writes nothing into the world.** Give it its own folder under
  `day.work`. Ask `day_cache.done(out, day.today, needs=(...))` first; if there is no marker, call `clear(out)`, do
  the work, and call `mark(out, {"clock": day.today, ...})` last. `needs` names the files that must still exist.
  `SCOQ_DAY_CACHE=0` ignores every marker, which gives the uninterrupted run to compare against.
- **Never be kept if it writes into W.** It is replayed after `restore`, in the order of L15, with results taken in
  input order.
- **Ask in `prepare` anything it needs from D-1,** and carry it in `Day`: after the update, D-1's way pairs are gone.
- **Fail by raising,** so that `guarded` writes STOPPED. Never log the text `STOPPED:` otherwise (L8).
- **Keep the log lines that `day_metrics.day_steps` parses** (L28). Put its seconds in the day's `T`, so they reach
  `day.json`.

**Switches.** Most are read at import, so set them before the run starts.

| Switch | Read in | Effect |
|---|---|---|
| `WORLD_T2_WORKERS` | `world_day.T2_WORKERS` | Engines at once for tier 1, tier 2 and the notes. `planet_store_day` sets 4 unless it is already set; the default elsewhere is 1. |
| `WORLD_FILE_POOL` | `file_pool.FILE_POOL` | Files worked on at once, 4; 1 is the serial loop. |
| `WORLD_T2_GROUP_KM2` | `world_day.T2_GROUP_KM2` | Cuts a plan file's tier-2 group by padded area; unbounded by default. |
| `WORLD_T2_KEEP_PBF` | `world_day.T2_KEEP_PBF` | `1` keeps tier 2's map data for a diagnosis. |
| `SCOQ_DAY_CACHE` | `day_cache.ignored`, at each check | `0` ignores every marker. |
| `SCOQ_ROOM_SIZED` | `engine_room.SIZED` | `0` gives fixed heaps, the rule before 11-26. |
| `SCOQ_HEAP_WAIT_MINUTES` | `engine_room.WAIT_MINUTES`, `run.HEAP_WAIT_MINUTES` | How long the room and the gate wait for memory with no engine alive, 60. |
| `SCOQ_QOS` | `qos.mode` | `high`, `default` or `off`. It overrides `data/qos.txt`. |

**Trying a change on a clip-sized world.** `world_europe_r1.py` is the rehearsal: a Europe-clip world with its own
clip store and node index under `.scratch/r1/eu/`, days run by `world_day.run` (`prepare`, `update_store` with
`--before` and `--polygon`, `finish`, `compact`), each checked by `world_day.check` against a whole count. By
reading the code, its calls still match today's `run`, `clip_keep`, `counts_at` and `check`, and tilestore still
takes `--before` and `--polygon`. But its inputs are fixed (`SEED_DAY` 11-09, `FIRST_DIFF` 5172), and Europe clips
age out after 14 days unless pinned: adapt it, don't expect it to run as is. Keep `.scratch/r1/eu` (HANDOFF). `world-europe.sh` is historical: it drives the old
tier-1-only `world_state.py apply` and is no rehearsal of today's day.

## Tests

From the repo root: `python -m unittest tests.test_<x>` (several at once: `python -m unittest tests.test_loop_rules
tests.test_loop_hazards`). Only between days.

| Module | Tests that import it |
|---|---|
| `planet_store_day` | `test_loop_rules`, `test_loop_hazards`, `test_loop_safety`, `test_day_cache`, `test_planet_world_day` |
| `world_day` | `test_world_day`, `test_planet_world_day`, `test_file_pool`, `test_day_cache`, `test_engine_room_sized`, `test_loop_hazards` |
| `day_cache` | `test_day_cache`, `test_loop_rules`, `test_loop_hazards` |
| `engine_room` | `test_engine_room`, `test_engine_room_sized`, `test_qos`, `test_day_cache` |
| `day_metrics` | `test_day_metrics`, `test_loop_rules`, `test_loop_safety`, `test_qos`, `test_engine_room_sized` |
| `qos` | `test_qos` |
| `file_pool` | `test_file_pool` |
| `store_lock` | `test_loop_rules` |
| `world_gate` | `test_loop_safety`, `test_world_day` |
| `world_state` | `test_world_state`, `test_place_counts`, `test_world_day`, `test_planet_world_day`, `test_file_pool` |
| `world_tier2`, `store_context` | `test_world_tier2`, `test_planet_world_day` (`world_tier2` also `test_file_pool`) |
| `tier2`, `stream` | `test_stream_delta`, `test_world_tier2` (`stream` also `test_world_state`, `test_engine_room_sized`) |
| `notes_day` | `test_notes_day`, `test_planet_world_day`, `test_engine_room_sized` |
| `placesets`, `place_counts` | `test_place_counts`, `test_file_pool`; `placesets` also `test_parts_cache`, `test_notes_day`, `test_world_day`, `test_planet_world_day` |
| `tiles`, `tilestore` | `test_tiles`, `test_tilestore_update` |

Some tests in `test_loop_rules`, `test_loop_hazards` and `test_engine_room_sized` run only on Windows. One test in
`test_world_tier2` runs only with `WORLD_TIER2_EUROPE=1`. `storecheck_cities`, `notes_check`,
`world_europe_r1` and everything under `tilecheck/`, `overpass/` and `proto/` have no tests. L22, L29 and L30 are
pinned by no test yet.
