# Code map

A map of the repository for someone opening it cold: what each folder is, where to start reading, which files
are built or copied rather than written, and where to make a common change. The parts and their names are those
of [architecture.md](architecture.md); the words are in [glossary.md](glossary.md). As of 2026-12-01.

Paths under `.scratch/`, `data/archive/` and the like are on the machine only, not in git (marked "not in git").

## The tree

Tracked files only, two levels deep.

```text
sc-open-quests/
|-- run.py              the orchestrator: inputs, site, history, check-release; the retired city run
|-- requirements.txt    third-party packages the Python tools and tests import
|-- schedule-*.ps1      Task Scheduler jobs; only schedule-inputs-add.ps1 is live
|-- *.md                root docs (see "Docs map")
|-- .github/            dependabot.yml only: dependency bumps, no CI
|-- .vscode/            editor settings (LF line endings)
|-- blog/               a draft post, how quests age
|-- cloudflare/         the Worker: serves the site, writes share previews
|   |-- src/            site.js (live), preview.js (the preview text), worker.js (the way back)
|   |-- test/           node tests and parity checks
|   `-- bench/          a share-card render benchmark (not run yet)
|-- config/             what to count: cities, their parts, regions, the site's quest list
|   `-- parts/          (81 files) each counted city's neighbourhoods
|-- contributing/       these docs
|-- data/               committed inputs; most of data/ is not in git
|   |-- boundaries/     (4,363 files) city relations and part outlines
|   |-- quests/         the quest registry, v<SC>.json, one per pinned release
|   |-- rank/           a one-off ranking of European cities by StreetComplete use
|   `-- world.json      which world folder is live
|-- design/             settled design: topics/ (97 files), drafts, the share card's scripts
|-- docs/               the published site: a change here deploys
|   |-- data/           (4,242 files) built: the cities' series, lists, compare files
|   |-- places/         (4,290 files) built: the name layer
|   |-- apps/           the Open Quests widget
|   |-- icons/          quest icons and titles, from StreetComplete
|   `-- img/ vendor/ privacy/ terms/
|-- engine/             the engine (Kotlin, JVM 21, Gradle)
|   |-- src/            main/kotlin/{openquests,sc,ported,stubs}, main/resources/sc/, test/
|   `-- gradle/         the Gradle wrapper
|-- journal/            history, append-only, never required reading
|-- tests/              Python unit tests; fixtures/ for them and for the site
|-- tilestore/          the tile store (Rust); src/
`-- tools/              Python tools; stream/ (the world day), sc-harness/ (the registry dump)
```

## The parts

### The engine (`engine/`)

- **Start at** `engine/src/main/kotlin/openquests/Main.kt`, `main` (commands `count`, `nodegrid`, `regionids`,
  `partcache`), then `count` in the same file, then the `Engine` class in `Engine.kt`.
- **Key files** (in `openquests/`): `Engine.kt` (the main pass), `AreaPass.kt` (quests that read the map around an
  element), `Registry.kt` (the quests file; `Countries`), `Notes.kt` and `NoteQuest.kt`, `StateDump.kt`
  (`--dump-state`, the rows the world day keeps), `Output.kt` (the snapshot), `custom/` (hand ports), `fast/` (faster
  twins, tested equal). Beside `src/`: `SC-VERSION.txt` and `PORTED-QUESTS.txt`, the pins.
- **Build:** `cd engine; ./gradlew.bat installDist` with JDK 21 (Android Studio's jbr); tests `./gradlew.bat test`.
  The binary lands in `engine/build/install/` (not in git). Details: [../engine/README.md](../engine/README.md).
- **Never:** edit `sc/` or `ported/` by hand; write a quest filter by hand ([architecture.md](architecture.md) rule
  1); run `installDist` beside a running day: it replaces the engine the loop starts
  ([../OPERATING.md](../OPERATING.md), section 5).

### The registry dump (`tools/sc-harness/`)

- **Start at** `tools/sc-harness/README.md`, then `DumpQuestFilters.kt`.
- **Run:** in a StreetComplete checkout, `./gradlew :app:dumpQuestFilters`; writes `data/quests/v<SC>.json`. Only at
  a repin ([../REPIN.md](../REPIN.md)).
- **Never:** change anything in SC beyond adding these files and tasks.

### The tile store (`tilestore/`)

- **Start at** `tilestore/src/main.rs`: its header lists every command; `main` dispatches them.
- **Key files:** `update.rs` (a diff into a new generation), `read.rs` (boxes out as one PBF), `ways.rs` (old
  geometry of changed ways), `context.rs` (what tier 2 asks), `compact.rs` and `punch.rs` (space back), `locfile.rs`
  (the node file), `stream.rs` (the planet cut), `nodefile.rs` (its `FLOOR`: the 40 GiB disk floor).
- **Build:** on Windows only (Windows disk APIs in `nodefile.rs`, `punch.rs`): `cargo build --release` in `tilestore/`;
  `cargo test` runs the few unit tests in the sources. The loop runs a copy of `tilestore/target/release/tilestore.exe`
  (not in git).
- **Never:** change the store layout alone: it is the Python prototype's (`tools/stream/tilestore.py`), checked tile
  for tile by `tools/stream/tilecheck/storecmp.py`. No rebuild beside a running day.

### The world day (`tools/stream/`)

- **Start at** `tools/stream/planet_store_day.py`: `main`, then `one_day` (one day D-1 to D), then
  `world_day.py`'s `prepare` and `finish`.
- **Key files:** `world_day.py`, `world_tier2.py`, `world_state.py`, `place_counts.py`, `notes_day.py`,
  `world_gate.py`, `engine_room.py` (one line each under "Every tool").
- **Run:** `python tools/stream/planet_store_day.py [--max-days N] [--no-wait]`; daily by Task Scheduler at 14:45.
  Watching, stopping and repairing it: [../OPERATING.md](../OPERATING.md).
- **Never:** edit these files on main while a day runs: worker processes re-import `world_tier2.py` and
  `notes_day.py` from disk. Never walk `.scratch/` beside the loop. These files use numpy and shapely
  (`requirements.txt`), not the standard library alone.

### The place layer

- **Start at** `tools/places.py`, `main` and `build` (the name layer `docs/places/` from Overture divisions).
- **Key files:** `tools/place_ids.py` (the registry `data/place-ids/registry.tsv.gz`, not in git),
  `tools/overture_release.py`, `tools/overture_switch.py`, `tools/world_cells.py`, `tools/add_parts.py`.
- **Run:** monthly, in the Overture venv `.scratch/overture/.venv` (DuckDB, not in git); OPERATING.md section 6.
- **Never:** regenerate the place-id registry (it is the only copy of the ids); hand-edit `docs/places/`.

### The publishers

- **Start at** `run.py`, `site`, then `publish_world` and `deploy_site`.
- **Key files:** `tools/world_publish.py` (`daily`, `build`, `upload`, `verify`), `tools/cloud_publish.py`
  (`sync`, `deploy`, `check`), `tools/world_cities.py` (read by `run.py history`), `tools/site_quests.py`.
- **Run:** `python run.py site [--force] [--no-push]`; the loop and `run.py inputs` call it. It commits and pushes.
- **Never:** publish a day that is not gated (`gated_days` reads each day's `gate.json`); deploy from a branch other
  than main (`deploy_site` refuses).

### The orchestrator (`run.py`)

- **Start at** `main` (the argument parser), then `inputs`, `site`, `history`, `check_release`.
- **Run:** `python run.py inputs | site | history | check-release`. `download`, `count`, `backfill`, `update` and
  `planet` are the retired city run's ([../design/legacy-city-run.md](../design/legacy-city-run.md));
  `migrate-archive` is an old one-time move of snapshots.
- **Never:** import a third-party package at module level: `run.py` is standard library only.

### The site (`docs/`)

- **Start at** `docs/index.html`, then `docs/app.js`, `main` and `render`; each view has its own function:
  `renderCity`, `renderCompare`, `renderPlaces`, `renderWorld`, `renderMap`.
- **Key files:** `docs/app.js` (the whole page), `docs/style.css`, `docs/_headers` (cache rules), `docs/vendor/`
  (uPlot, Leaflet), `docs/privacy/index.html`, `docs/terms/index.html`.
- **Run:** `python -m http.server` at the repo root, open `/docs/` (fixture: `/docs/?data=../tests/fixtures/data`).
  Guide: [site.md](site.md).
- **Never:** add a build step or a CDN; put anything under `docs/` that is not the site (it deploys); hand-edit
  `docs/data/` or `docs/places/`.

### The Worker (`cloudflare/`)

- **Start at** `cloudflare/wrangler.jsonc` (live; its `main` is `src/site.js`), then `src/site.js`'s default export
  `fetch`, then `previewFor` and `texts` in `src/preview.js`.
- **Other files:** `src/worker.js` with `wrangler.r2.jsonc` (the earlier shape, the way back), `wrangler.static.jsonc`
  (no script), `test/preview.test.mjs`, `test/parity.mjs`.
- **Run:** `cd cloudflare && npm install` once; `python tools/cloud_publish.py` deploys; tests
  `node --test cloudflare/test/`. Guide: [../cloudflare/README.md](../cloudflare/README.md).
- **Never:** let the preview change the page: on any failure the page goes out byte for byte. `preview.js` follows
  `app.js` function by function; change both.

### The widgets (`docs/apps/`)

- **Where it lives:** the separate repository `sc-open-quests-widget`. `docs/apps/` here (the page and
  `open-quests.js`) is its published output, copied in: change the widget there, never here.
- **Start at** `open-quests.js` (Scriptable): `summarize`, `movers`, `worldHistory`. Read it here; change it there.
- **Files here:** `docs/apps/index.html` (the page listing the versions), `docs/apps/open-quests.js`. The script
  reads sc-data and `docs/data/widget-quests.json`, which this repository builds (`tools/site_quests.py`).
- **Never:** edit `docs/apps/` here (the next copy from the widget repository overwrites it); edit the Scriptable
  header lines at the top of `open-quests.js` (they say so).

### The checks and tests (`tests/`, `tools/oracle_check.py`, `tools/app_check.py`)

- **Start at** the test named after the file you change (47 `tests/test_*.py`).
- **Run:** `python -m pytest tests` at the root; the site fixture is rebuilt by `tests/fixtures/make_site_fixture.py`.
  Guide: [testing.md](testing.md).
- **Never:** run tests beside a running day (they take memory the engines need).

### Design and journal (`design/`, `journal/`)

- **Start at** [../DESIGN.md](../DESIGN.md), an index of `design/topics/`, one settled decision a file. Also
  `design/legacy-city-run.md`, `design/share-previews.md`, the share card's two scripts, `journal/README.md`.
- **Never:** rewrite a journal entry (append-only); put any of this under `docs/`.

### Config (`config/`)

`config/cities.json` (the 147 counted cities), `config/parts/` (their neighbourhoods), `config/site-quests.json`,
`config/city-files.json` (the city files' last day), `config/dropped-places.json` and `config/small-squares.json`
(places left out), `config/places.json` (the pinned Overture release). `config/regions.json` and the region `.poly`
files look legacy, but `run.py history` and the gate read them. `config/europe.geojson` is the Europe clip's polygon;
`config/canada-germany.geojson` a clip polygon of the city run.

### Data (`data/`)

- In git: `data/quests/v*.json` (the registry), `data/boundaries/<relation>.json` (each city's relation) and
  `data/boundaries/parts/` (part outlines), `data/world.json` (the live world folder), `data/rank/`.
- Not in git: `data/archive/`, `data/archive-world/`, `data/place-ids/`, `data/overture/`, `data/facts/`,
  `data/notes/`, locks and state files ([../OPERATING.md](../OPERATING.md), sections 8 and 9).

## Every tool

One line each, from the file's own docstring or header.

**The world day** (`tools/stream/`, live):

- `planet_store_day.py`: the store and the world moved forward together by every daily diff, each day gated.
- `world_day.py`: one world day, the world state from D-1 to D, every quest.
- `world_tier2.py`: tier 2's cover for the whole world.
- `world_state.py`: the world state's files, sorted, with a manifest.
- `placesets.py`: the state's rows with their places; the world's table of place sets.
- `place_counts.py`: counts per place from the world state at a clock.
- `notes_day.py`: notes at the clock: open notes, quests hidden by them.
- `world_gate.py`: the gate, 32 cities against the engine on the Europe clip.
- `storecheck_cities.py`: the engine on a store read against the Europe clip; runs the gate's engines.
- `engine_room.py`: room in the commit charge for one more engine; heaps sized from past peaks.
- `file_pool.py`: the day's passes over its files, a few at a time.
- `day_cache.py`: what a stopped day may keep; the PAUSE.
- `day_metrics.py`: what a day's engines did, kept after its work is deleted.
- `qos.py`: the day's processes kept off Windows' power throttling.
- `store_context.py`: what tier 2's cover asks the store around a day's changes.
- `store_lock.py`: a reader's hold on the tile store.
- `stream.py`: the stream prototype; `world_day.py` still imports it.
- `tier2.py`: the prototype's tier 2 per city; `world_tier2.py` imports its constants.
- `tools/clip_notes.py`: the notes dump clipped to regions in one pass (`world_day.refresh_notes` runs it).

**The Python tile store** (the reference the Rust one is held to): `tools/stream/tiles.py` (the tile rule),
`tools/stream/tilestore.py` (the store layout and update).

**Places:**

- `tools/places.py`: the name layer, `docs/places/`, from Overture divisions.
- `tools/place_ids.py`: our own place ids; the registry and its checks.
- `tools/overture_pull.py`: Overture divisions pulled into parquet.
- `tools/overture_release.py`: an Overture release into the place registry; a judge decides the unclear cases.
- `tools/overture_switch.py`: the world switched to a new release, with a reseed.
- `tools/world_cells.py`: the world as cells; its places, plan and parts cache.
- `tools/small_squares.py`: the small squares left out of the name layer and parts.
- `tools/add_parts.py`: a counted city's neighbourhoods, from Overture and OSM geometry.
- `tools/add_city.py`: a city added by its OSM boundary relation.
- `tools/detach.py`: a command started fully detached (the switch's long steps).

**Publishing and keeping:**

- `tools/world_publish.py`: the world's daily counts per place, as files for sc-data.
- `tools/cloud_publish.py`: `docs/` published to the site.
- `tools/world_cities.py`: the city pages' data out of the world's counts.
- `tools/site_quests.py`: `docs/data/quests.json` and `widget-quests.json`.
- `tools/sc_assets.py`: each quest's icon and title from a StreetComplete checkout into `docs/icons/`.
- `tools/icons_png.py`: the icons as PNGs, for the widget.
- `tools/sc_releases.py`: StreetComplete's stable releases, for the timeline.
- `tools/sc_first_release.py`: the release that first offered each quest.
- `tools/facts.py`: every count as Parquet rows, a folder per source and day.
- `tools/archive_backup.py`: the archive, facts and gated days copied to the private bucket.
- `tools/state_checkpoint.py`: a checkpoint of the world's row files in the private bucket.
- `tools/spend_breaker.py`: keeps the Cloudflare hosting under $50 a month.

**Checks:**

- `tools/oracle_check.py`: the engine against SC's own quest classes, element for element, for one city.
- `tools/oracle_cities.json`: the cities the oracle check takes.
- `tools/app_check.py`: the real app's stored quests against the engine on the same box.
- `tools/world_compare.py`: the world's counts against the daily run's city counts.
- `tools/task_trace.py`: an engine task trace read: is the area pass held by one run or the CPU?
- `tools/stream/notes_check.py`: `notes_day` against the engine.
- `tools/stream/tilecheck/`, the Rust store against references:
  - `adaptive.py`: smaller tiles, estimated from whole stores.
  - `atcheck.sh`: the history reader against `osmium time-filter`.
  - `chain-z.sh`: the store at another zoom, updated and compared with a fresh cut.
  - `ctx5172.py`: how many of the big-polygon rule's open cases the store's context resolves.
  - `ctxcmp.py`: `tilestore context` against the clip it was cut from.
  - `day12.sh`: two days through the store, each against a fresh cut.
  - `edge.py`: which differing tiles touch the clip polygon's edge.
  - `idxcheck.py`: a pair index against a fresh cut's.
  - `oshdates.py`: dates worth testing a history reader at.
  - `pbfcmp.py`: two PBFs object for object.
  - `peak.ps1`: a program's exit code, wall time and peak memory.
  - `reledge.py`: do differing relations touch the clip's edge?
  - `storecmp.py`: two tile stores held against each other in stages.
  - `subcmp.py`: a clip's store against the planet's, inside the clip.
  - `waycmp.py`: `tilestore ways` against the clip.
  - `why.py`: why a tile differs between clip and planet stores.

**City run, LEGACY** (retired 2026-11-26; kept until its clean-up):

- `tools/backfill_history.py`: monthly history from the planet history file. Still imported by `run.py`
  (`planet`) and by `tools/world_cells.py` (its quiet window), so it cannot simply go.
- `tools/clip_polygon.py`: a clip's polygon and its regions' `.poly` files.
- `schedule-add.ps1`, `schedule-remove.ps1`: the city run's scheduled task.
- `schedule-planet-add.ps1`, `schedule-planet-remove.ps1`: the monthly planet job's task (disabled).
- `schedule-inputs-add.ps1` is **live**: it registers the inputs task.

**One-offs and early measurements** (kept as they ran):

- `tools/import_farmland_cities.py`: the first import of Ontario's cities.
- `tools/rank_sc_cities.py`: cities ranked by StreetComplete changesets.
- `tools/rename_places.py`: every stored place id moved to ours, run once.
- `tools/history_cut_rehearsal.py`: release 2's history cut rehearsed on one region.
- `tools/stream/world_europe_r1.py`: the world day rehearsed on the Europe clip.
- `tools/stream/europe-test.sh`: the stream on europe-west, held against whole counts.
- `tools/stream/europe-t2.sh`: the same with tier 2.
- `tools/stream/europe-t2d.sh`: tier 2 in the delta form.
- `tools/stream/europe-t2n.sh`: tier 2 without the way index.
- `tools/stream/europe-area.sh`: area quests' dates on europe-west.
- `tools/stream/world-days.sh`: the world's stream, tier 1, from the 11-08 seed.
- `tools/stream/world-europe.sh`: the world's tier 1 on five days, checked on europe-west.
- `tools/stream/overpass/opbench.py`: Overpass with attic as tier 2's store, a benchmark.
- `tools/stream/overpass/split.py`: where an Overpass query's time goes.
- `tools/stream/overpass/bench.sh`: runs the Overpass benchmark (rehearse or full).
- `tools/stream/proto/` (the stream's first scripts; its `README.md` says which step each was):
  - `fetch.py`: the minute diffs and changeset files of one UTC day.
  - `replay.py`: one day's minute diffs replayed through tier 1.
  - `flips.py`: which quest flips between two daily counts the day's diff explains.
  - `count.sh`: europe-west counted on two clips with every match dumped.
  - `store.py`: a planet node location store, and the versions before a day.
  - `day.py`: one planet day of minute diffs through tier 1.
  - `planet.sh`: the planet location store and six day diffs.
  - `state_size.py`: how large the state is, packed three ways.
  - `count_nodes.py`: how many node ids hold a place in the store.

**The registry dump** (`tools/sc-harness/`, run inside a StreetComplete checkout):

- `DumpQuestFilters.kt`: every quest type of the registry, with its resolved filter, as JSON.
- `CheckCustomQuests.kt`: SC's own classes as the oracle for the ported custom quests.
- `build.gradle.kts.snippet`: the Gradle tasks to append to SC's `app/build.gradle.kts`.
- `README.md`: how to run them.

**Outside `tools/`:** `engine/port_area_quests.py`, `engine/pin_ports.py`, `engine/sync-sc.ps1` (see the generated
table below), `engine/measure.ps1` (times an engine run).

## Generated or vendored: don't edit by hand

| Path | Made by | To change it |
|---|---|---|
| `engine/src/main/kotlin/sc/`, `engine/src/main/resources/sc/`, `engine/SC-VERSION.txt` | `engine/sync-sc.ps1`, from a StreetComplete checkout, with its named patches | rerun it at a repin ([../REPIN.md](../REPIN.md)) |
| `engine/src/main/kotlin/ported/` | `engine/port_area_quests.py`: 40 quest files and `AreaQuests.kt` generated, 4 helpers copied whole | rerun it for the quests that changed |
| `engine/PORTED-QUESTS.txt` hashes | `engine/port_area_quests.py`, `engine/pin_ports.py` | rerun after checking the ports |
| `data/quests/v*.json` | `tools/sc-harness/` | a new dump at a repin |
| `docs/data/` | `run.py history`; the quest lists by `tools/site_quests.py`; the release files by `tools/sc_releases.py`, `tools/sc_first_release.py` | change the builder or its input |
| `docs/places/` | `tools/places.py build` (at an Overture switch) | the same |
| `docs/icons/` (SVGs, `index.json`, `authors.txt`), `docs/icons/png/` | `tools/sc_assets.py`, `tools/icons_png.py` | rerun at a repin |
| `docs/vendor/` | npm packages' `dist` files, unchanged | [../docs/vendor/README.md](../docs/vendor/README.md) |
| `docs/img/share-card.png`, the card's lines in `docs/index.html`, `design/project-card.*` | `design/project_card.py`, `design/render_share_card.py` | `run.py` redraws it monthly |
| `config/site-quests.json` | `tools/site_quests.py take` | at a repin or a port |
| `config/parts/`, `data/boundaries/parts/` | `tools/add_parts.py` | rerun for the city |
| `config/small-squares.json` | `tools/small_squares.py build` | rerun |
| `data/boundaries/<relation>.json` | `tools/add_city.py` | don't hand-edit |
| a clip's polygon (`config/europe.geojson`) and its regions' `.poly` files | `tools/clip_polygon.py` (legacy); the other `.poly` files are Geofabrik's | leave them |
| `cloudflare/package-lock.json`, `tilestore/Cargo.lock`, `engine/gradle/` | npm, cargo, Gradle | the tool |

Hand-written although they sit beside generated code: `engine/src/main/kotlin/openquests/custom/` (hand ports, pinned
in `PORTED-QUESTS.txt`) and `engine/src/main/kotlin/stubs/` (stand-ins for the Compose and resource classes the
vendored files reach for; engine/README.md, "SC patches and stubs").

## Where do I change X?

| I want to change | File and function |
|---|---|
| A quest's count looks wrong | Check first: `tools/oracle_check.py`, `tools/app_check.py`. Filters come from `data/quests/v*.json` (a repin); custom quests: `openquests/custom/` or a regenerated `ported/`; where enabled: `Registry.kt` `Countries` |
| Move to a new StreetComplete release | [../REPIN.md](../REPIN.md); `run.py` `check_release` opens the issue; the world day's quests file is `planet_store_day.py` `QUESTS` (a reseed) |
| Add a counted city | `tools/add_city.py` `main` (writes `config/cities.json`, `data/boundaries/`); a new world reads the list (`tools/overture_switch.py` `city_ids`). No full recipe yet |
| A city's neighbourhoods | `tools/add_parts.py` → `config/parts/<city>.json` |
| The site's quest list (names, order, support) | `config/site-quests.json` (via `tools/site_quests.py take`), built by `site_quests.py` `build`; titles and icons: `docs/icons/index.json` (`tools/sc_assets.py`) |
| How the quest table looks | `docs/app.js` `renderQuestTable`, `questRow`, `questRows` |
| A page's text | `docs/index.html`; per view in `docs/app.js` (`placeHeadText`, `renderTiles`, `renderFooter`); the legal pages |
| The chart | `docs/app.js` `lineChart`, `releaseLayer`, `breaks`; its default span `RECENT_DAYS` |
| The map | `docs/app.js` `buildMap`, `renderMap`, `LEAFLET` |
| The share preview's text | `cloudflare/src/preview.js` `texts`, `previewFor`, in step with `app.js` |
| The share card image | `design/project_card.py`, `design/render_share_card.py`; when: `run.py` `card_stale`, `redraw_card` |
| The gate's bar | `tools/stream/world_gate.py` `BAR` (0.001) and `compare`; the gate's regions: `gate_regions` |
| The publish | `run.py` `site`, `site_due`, `deploy_site`; place files: `tools/world_publish.py` `daily`, `build`, `upload`; the site: `tools/cloud_publish.py` `sync`, `deploy` |
| The place files' shape | `tools/world_publish.py` `place_text`, `children_text`, `SCHEMA`; readers `docs/app.js` `worldPlace`, `worldSeries`; contract [../DATA-FORMAT.md](../DATA-FORMAT.md) |
| A place's name | Not by hand: `docs/places/` comes from Overture through `tools/places.py` `build`; leaving a place out: `config/dropped-places.json`, `config/small-squares.json` |
| The disk thresholds | `tools/stream/planet_store_day.py` `DAY_NEEDS_GB`, `DISK_FLOOR_GB`, `PUNCH_BELOW_GB`, `day_disk_short`; tilestore's own floor `tilestore/src/nodefile.rs` `FLOOR` |
| The engine heap (world day) | `tools/stream/engine_room.py` `heap_for`, `HEAP_TIMES`, `HEAP_MIN_GB`, `RESERVE_GB` |
| The engine heap (the gate) | `run.py` `engine_heap_gb`, `HEAP_RESERVE_GB`; a region's least heap: `minHeapGb` in `config/regions.json` (`region_min_heap_gb`) |
| Tier 2 engines at once | `planet_store_day.py` sets `WORLD_T2_WORKERS`; `world_day.py` `T2_WORKERS` |
| The hosting spend cap | `tools/spend_breaker.py` `TRIP_USD` |
| Browser cache times | `docs/_headers`; place files: `tools/world_publish.py` `CACHE_FILE` |
| An Overture release | `tools/overture_release.py` `watch`, `propose`, `apply`; the switch: `tools/overture_switch.py` `prepare`, `cutover`, `adopt` |
| The widget | In the repository `sc-open-quests-widget` (`open-quests.js` `summarize`, `movers`); `docs/apps/` here is its published copy. Its quest list: `tools/site_quests.py` `widget_document` |

## Docs map

| Doc | For whom, and what |
|---|---|
| [../README.md](../README.md) | everyone: what it does, setup, main commands, the brief |
| [../CONTRIBUTING.md](../CONTRIBUTING.md) | an outside contributor: what needs no big machine, setup, house rules |
| [../OPERATING.md](../OPERATING.md) | the operator: running and repairing the world day |
| [../HANDOFF.md](../HANDOFF.md) | whoever picks up the work: what is live, what is next |
| [../DESIGN.md](../DESIGN.md) | maintainers: the index of settled decisions |
| [../DATA-FORMAT.md](../DATA-FORMAT.md) | data reusers and site authors: the published JSON |
| [../REPIN.md](../REPIN.md) | a maintainer at a new StreetComplete release |
| [../HARDWARE.md](../HARDWARE.md) | whoever sizes a machine: the hardware plan of 2026-11-06 (the machine as it runs: OPERATING.md §11) |
| [../PRIOR-ART.md](../PRIOR-ART.md), [../BACKLOG.md](../BACKLOG.md) | the curious; maintainers (parked ideas) |
| [../CLAUDE.md](../CLAUDE.md) | automated coding sessions: how to keep the docs |
| [architecture.md](architecture.md) | contributors: the parts, the rules, where state lives |
| [glossary.md](glossary.md) | everyone: the words |
| [data-flows.md](data-flows.md) | maintainers: a day's flow, the release flows |
| [data-structures.md](data-structures.md) | maintainers: the internal file formats |
| [code-map.md](code-map.md) | someone new to the code: this file |
| [testing.md](testing.md) | contributors: the tests and checks |
| [site.md](site.md) | site contributors |
| [recipes.md](recipes.md) | contributors: how-tos |
| [../engine/README.md](../engine/README.md) | engine contributors: build, how a count is made, patches, ports |
| [../tilestore/README.md](../tilestore/README.md) | tile store contributors |
| [../tools/stream/README.md](../tools/stream/README.md) | world day contributors |
| [../tools/sc-harness/README.md](../tools/sc-harness/README.md) | whoever repins: the registry dump, the custom-quest oracle |
| [../tools/stream/proto/README.md](../tools/stream/proto/README.md) | the curious: the first stream scripts |
| [../cloudflare/README.md](../cloudflare/README.md) | whoever deploys: hosting, rollbacks, previews (its "`run.py update` publishes" is out of date: `run.py site` does) |
| [../design/legacy-city-run.md](../design/legacy-city-run.md) | maintainers: the retired city run |
| [../journal/README.md](../journal/README.md) | the curious: history, never required reading |
