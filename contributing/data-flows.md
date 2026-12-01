# Data flows

How data moves between the parts named in [architecture.md](architecture.md): one section per flow, each with a
diagram and a step list (what runs, what it reads, what it writes, when). For the words, see [glossary.md](glossary.md);
for running and repairing the daily day, [OPERATING.md](../OPERATING.md). As of 2026-12-01.

Shorthand, as in OPERATING.md:

- **W** is the live world folder, the folder `data/world.json` names. As of 2026-12-01 that is
  `.scratch/planet/world-1101` (seeded 2026-11-01); the Overture switch's `adopt` points it at a new folder.
- **D** is the day being taken; the world, the tile store and the node file all start it at D-1.
- **CUT** is `.scratch/planet-cut/`, the tile store's folder. **DD** is `.scratch/planet-day/world-days/<D>/`, the open
  day's work folder.
- **The store** is the tile store, `CUT/store/`. **The node file** is `.scratch/planet-day/planet.loc`.
- **The shared store** is `~/Code/.osm-data/`, written only by the sibling repo osm-extracts.
- **The loop** is [tools/stream/planet_store_day.py](../tools/stream/planet_store_day.py). It runs tilestore from its
  own copy, `.scratch/planet-day/tilestore-daily.exe`.

## 1. The daily world day

Every day the world moves from D-1 to D by one planet diff, is checked against a fresh count, and its numbers are
published. The loop's own rules (L1 to L30, with L12 the order of the steps) are in
[the-world-loop-in-rust-what-it-must-keep.md](../design/topics/the-world-loop-in-rust-what-it-must-keep.md) §1-7; the
design is [release-1-the-world-day-designed.md](../design/topics/release-1-the-world-day-designed.md).

```mermaid
flowchart TD
  IN["11:15 run.py inputs<br/>(osm-extracts fetch europe, notes)"] --> OSD["shared store ~/Code/.osm-data<br/>Europe clip of D, planet diff, notes dump"]
  OSD --> PRE["14:45 the loop: checks before a day<br/>keep the diff, pin clips, disk, notes, quests file"]
  PRE --> SNAP["snapshot: W's rows hard-linked<br/>into DD/before"]
  SNAP --> PREP["world_day.prepare<br/>saved as DD/day.pkl"]
  PREP --> UPD["tilestore update<br/>store moves to generation D"]
  UPD --> FIN["world_day.finish"]
  FIN --> CR["cover and rectangles<br/>DD/work/t2"]
  CR --> T1["tier 1: changed elements<br/>through the engine"]
  T1 --> T2["tier 2: rectangles recounted<br/>at D-1 and at D"]
  T2 --> NT["notes: hidden flags,<br/>note quests"]
  NT --> CNT["counts per place<br/>W/counts/D"]
  CNT --> GATE{"gate: 32 cities<br/>vs the engine on europe-D"}
  GATE -- FAIL --> STOP["CUT/STOPPED"]
  GATE -- PASS --> TAIL["loc advance, loc check,<br/>cut, subcmp, why"]
  TAIL --> REC["record_work, then compact<br/>beside deleting DD's bulk"]
  REC --> GJ["gate.json to W/days/D<br/>(the day is now gated)"]
  GJ --> FACTS["steps.json, facts"]
  FACTS --> PUB["run.py site: world_publish daily<br/>to sc-data; site only if docs/ or config/ changed"]
```

### Inputs (11:15, task `kk-SCOpenQuests-inputs`)

| Step | What runs | Reads | Writes |
|---|---|---|---|
| Europe clip and planet diff | `run.py inputs` → `fetch_input("europe")` → `osm_extracts.py fetch europe` | OpenStreetMap's daily diffs | `~/Code/.osm-data/europe/europe-<D>.osm.pbf` and `.meta.json`, `~/Code/.osm-data/planet/diffs/<seq>.osc.gz` and `.state.txt` |
| Notes dump | `fetch_input("notes")` | the planet notes dump | `~/Code/.osm-data/notes/`, its `latest.json` naming the newest (`run.notes_dump`) |

While it fetches, `run.py inputs` holds `data/inputs.lock`; the loop waits up to an hour for it. The rest of the inputs
run (backups, `check-release`, `site`) is in flows 2, 5 and 7.

### Before a day (the loop's `one_day`)

In this order; only the last three write anything:

1. No `CUT/PAUSE` or `CUT/HOLD`.
2. The three clocks: `CUT/store/store.json`, `planet.loc.state`, `W/world.json`'s `clock`. All three at D-1 start a
   new day; a few mixes resume one (OPERATING.md §3); any other is a stop.
3. `pin_ahead`: every Europe clip after the world's clock goes into `~/Code/.osm-data/europe/pins.json`, so it outlives
   the 14-day prune.
4. `diff_ends`, `europe_of`: the diff to D (in `~/Code/.osm-data/planet/diffs` or `.scratch/planet/diffs-keep`) and the
   clip of the same sequence. No diff means "done for now".
5. `day_disk_short`: under 115 GiB free, the day is not taken.
6. `WD.refresh_notes`, only when the world's notes end before D (flow 4).
7. `run.newest_quests_file` must be the seed's `v64.1.json`, else a stop (flow 2).
8. `keep_diff`: the diff and its state file hard-linked into `.scratch/planet/diffs-keep/`.

### The day, in order (L12)

| Step | What runs | Reads | Writes |
|---|---|---|---|
| Snapshot | `snapshot` | `W/plan.json`, `W/files/*/world.bin`, the small files | `DD/before/files/*/world.bin` (hard links), copies of `world.json`, `place-sets.json`, `touched.npy`, `rects.npy`; `DD/before/done` last |
| Prepare | `world_day.prepare` | the diff (`stream.read_diff`), the store at generation D-1 (`tilestore ways`, `store_context.DayContext.before`), the node file, W's rows of every changed key | `DD/work/ways-old`, `DD/work/context`; returns a `Day` |
| Save the day | `world_day.save_day`, `load_day` | the `Day` | `DD/day.pkl` (via `.writing`), read back and compared |
| Store update | `tilestore update --world --group-mib 512 --prune-pairs` | the diff, the node file at D-1 | the store's generation D. It drops D-1's way pairs, so it is the one step that cannot be redone (L13) |
| Finish | `world_finish` → `world_day.finish` | `DD/day.pkl`, both generations | see the next table; `DD/finishing` first, `DD/finished` after |
| Gate | `world_gate` → `world_gate.gate` | `W/counts/D`, the Europe clip of D, `W/gate-notes/` | `DD/gate/<region>/`, `DD/gate/gate.json` |
| Node file | `tilestore loc advance`, then `loc check` against the clip | the diff, the clip | `planet.loc`, `planet.loc.state` at D |
| Store check | `tilestore cut` of the clip, then [subcmp.py](../tools/stream/tilecheck/subcmp.py) (2 km inset, `~/Code/.osm-data/europe/polygon.geojson`) and [why.py](../tools/stream/tilecheck/why.py) | the clip, the store's new generation | `.scratch/planet-day/clip-<seq>/` (deleted after), `.scratch/planet-day/subcmp-<seq>.json`; a tile only in the clip, or one `why` cannot explain, is a stop |
| Record | `record_work` → `day_metrics.write` | the engines' logs in `DD/work`, `DD/work/day.json` | `W/days/D/engines.json`, `W/days/D/day.json`, `DD/recorded` |
| Compact | `delete_bulk` (thread) beside `tilestore compact --min-dead 0.25` | the store | `DD/before` and `DD/work` deleted; the store's dead space reclaimed |
| Gated | `store_tail` | `DD/gate/gate.json` | `W/days/D/gate.json`. Only now is the day gated (L14): the publish, the facts and the backup go by this file |
| Tidy | `pins_edit`, `store_tail` | | the clip unpinned, `W/notes-prev.jsonl` and DD removed; `tilestore punch` only under 60 GiB free |
| Done | `store_tail`, `qos.day_done` | | the log line `== day D done`; `W/days/D/qos.json`, `cores.csv` |
| Steps and facts | `day_metrics.write_steps`, `write_facts` → `tools/facts.py world` | `logs/planet-store.log`, `W/counts/D` | `W/days/D/steps.json`, `data/facts/` (flow 7). Never a stop |
| Publish | `publish` → `run.py site`, in the run's `finally` | the gated days | flow 5; output in `logs/site.log` |

On a healthy day (11-29) the day ran 14:48 to 16:31 and the publish ended 16:44. A day that stops after the update
resumes from `DD/before`, `DD/day.pkl` and the steps' `done.json` markers ([day_cache.py](../tools/stream/day_cache.py));
see OPERATING.md §3.

### Inside `finish`

`world_day.finish` writes the world in a fixed order, because place-set numbering depends on it (L15). Engine output is
taken in input order (plan file order, group order), never in the order engines end. Engines run four at a time
(`WORLD_T2_WORKERS`) through [engine_room.py](../tools/stream/engine_room.py).

| Step | What runs | Reads | Writes |
|---|---|---|---|
| Member ways at D | `way_lookup` (`tilestore ways`) | the changed relations | `DD/work/ways-new` |
| Store context at D | `DayContext.after` | the store at D | `DD/work/context` |
| Cover | `world_tier2.cover` | the diff, node places at D-1 and D, old rows | `DD/work/t2/codes.npy`: the grid cells the day touched |
| Rectangles | `world_tier2.after_cover` | `W/plan.json`, `W/places.json`, `W/place-bboxes.npz` | `DD/work/t2/rects.npy`, `cities.json`, `parts/`; a `done.json` |
| Tier 1 | `stream.write_small_pbf`, then `engine_dump` per plan file, `dump_rows`, `world_state.route`, `tier1_rewrite` | the diff's elements, `W/files/*/cities.json` and `parts/` | `DD/work/t1/`; rows of touched elements replaced in `W/files/*/world.bin` |
| Tier 2 | `rect_rows` twice (generation D-1 at D-1's clock, generation D at D's), each group read by `tilestore read`; `delta_w` | `DD/work/t2/` | `DD/work/t2/groups/`; only the recount's changes applied to `W/files/*/world.bin` |
| Place sets | `PlaceSets.save` | | `W/place-sets.json` |
| Hidden flags | `notes_day.hidden_files` | `W/notes-all.jsonl` (and `W/notes-prev.jsonl` the day after a refresh) | the HIDDEN flag on rows in `W/files/*/world.bin` |
| Counts | `counts_at`: `notes_day.note_quests` per plan file, then `place_counts.count_files` and `place_counts.write` | the rows, `W/place-sets.json` | `DD/work/notes/`, `W/counts/D/counts.json`, `W/counts/D/counts.npz` |
| Record | `record_day` | | `W/world.json` (clock D, the diff in `applied`, the day in `days`), `DD/work/day.json`, `W/touched.npy`, `W/rects.npy` |

### The gate

[world_gate.py](../tools/stream/world_gate.py) holds the world's counts for 32 European cities against the engine run
from scratch on the Europe clip of the same instant.

1. `gate_notes`: each region's clip of the world's notes dump, `W/gate-notes/<region>.jsonl` (usually cut already by
   the notes refresh).
2. `clip_side`: per region of `storecheck_cities.REGIONS` (europe-west, europe-central, europe-east, europe-msk;
   `config/regions.json`), `storecheck_cities.engine` on `europe-<D>.osm.pbf` with the region's cities (`run.region_cities`,
   under `data/cities/`) → `DD/gate/<region>/out/snapshots/<D>.json`, then `DD/gate/<region>/done`.
3. `compare`: each city's `osm-<city>` part in `W/counts/D` against its snapshot, measures `open`, `nodes`, `ways`,
   `relations`, `agedOnly`. PASS when no city is missing, all 32 are there, and the total and every city are within
   0.1% (`BAR`).
4. `DD/gate/gate.json`, and a `gate D: PASS|FAIL` line in the log. A FAIL is a stop.

## 2. Quest definitions

What a quest is comes from StreetComplete's own build, pinned to one release. Moving to a new release is a repin:
[REPIN.md](../REPIN.md). Details: [engine/README.md](../engine/README.md), [tools/sc-harness/README.md](../tools/sc-harness/README.md).

```mermaid
flowchart TD
  REL["StreetComplete release tag"] --> CHK["run.py check-release (daily, 11:15)<br/>opens the repin issue"]
  REL --> DUMP["tools/sc-harness DumpQuestFilters<br/>Gradle task dumpQuestFilters"]
  DUMP --> QF["data/quests/vSC.json<br/>every quest, resolved filter"]
  REL --> SYNC["engine/sync-sc.ps1<br/>vendored SC source, SC-VERSION.txt"]
  REL --> PORTS["custom quests: openquests/custom/ by hand,<br/>ported/ by port_area_quests.py"]
  PORTS --> PIN["pin_ports.py<br/>engine/PORTED-QUESTS.txt"]
  QF --> ENG["the engine<br/>(gradlew installDist)"]
  SYNC --> ENG
  PIN --> ENG
  ENG --> EQ["an engine run's quests.json"]
  EQ --> TAKE["site_quests.py take"]
  TAKE --> SQ["config/site-quests.json"]
  SQ --> BUILD["site_quests.py build<br/>(also inside run.py history)"]
  BUILD --> DQ["docs/data/quests.json,<br/>docs/data/widget-quests.json"]
  QF --> WORLD["the world day's engines<br/>(newest file must equal the seed's)"]
```

| Step | What runs | Reads | Writes | When |
|---|---|---|---|---|
| Release watch | `run.py check-release` | GitHub releases, `engine/SC-VERSION.txt` | `docs/data/sc-releases.json`; the GitHub issue "Repin to StreetComplete vX.Y", once | daily, in `run.py inputs` |
| Registry dump | `DumpQuestFilters.kt` in an SC checkout (`:app:dumpQuestFilters`) | SC's own `questTypeRegistry` | `data/quests/v<SC>.json`: name, order, kind, `elementFilter`, `usesAge`, countries, default-disabled | at a repin |
| Vendored source | `engine/sync-sc.ps1 -ScPath ... -Tag v<SC>` | the SC checkout | `engine/src/main/kotlin/sc/`, `engine/SC-VERSION.txt`; refuses if a pinned port file changed | at a repin |
| Custom quests | hand ports in `engine/src/main/kotlin/openquests/custom/`; `engine/port_area_quests.py` → `engine/src/main/kotlin/ported/`; fast twins in `openquests/fast/` | SC's quest source | the ports; `engine/pin_ports.py` updates `engine/PORTED-QUESTS.txt` (sha256 of each upstream file) | at a repin |
| Engine | `engine/gradlew installDist` | the above | `engine/build/install/sc-open-quests-engine/` | after a repin, between days |
| Counting | the engine, `count --quests <file>` | filter quests parsed by SC's `toElementFilterExpression()`; custom quests from the ports; the note quest from `openquests/NoteQuest.kt` | per-run `quests.json` beside the snapshots | every engine run |
| Site list | `tools/site_quests.py take FILE`, then `build` | an engine's `quests.json`; `config/cities.json` for each city's `status` | `config/site-quests.json`; `docs/data/quests.json`, `docs/data/widget-quests.json` | `take` at a repin; `build` in every `run.py history` |
| Icons and first releases | `tools/sc_assets.py`, `tools/sc_first_release.py` | the SC checkout, `docs/data/quests.json` | `docs/icons/`, `docs/data/quest-releases.json` | at a repin |

Which file an engine reads: the world's engines and the gate take the newest `data/quests/v*.json`
(`run.newest_quests_file`, or the newest by name in `stream.engine` and `notes_day.note_quests`). The loop refuses a
new day when that is not the seed's `v64.1.json` (as of 2026-12-01): a world counts one quest set from its seed, so
a new release means a reseed. REPIN.md §6 still describes only the retired city run's recount.

## 3. Places

The world counts every Overture division that has an area. Our own stable place ids sit on top of Overture's ids, so a
place keeps its id and its series across releases. Contracts: [DATA-FORMAT.md](../DATA-FORMAT.md), "Places and parts";
design: [world-places-published-stable-paths.md](../design/topics/world-places-published-stable-paths.md).

```mermaid
flowchart TD
  OV["Overture release R<br/>(public S3)"] --> PULL["overture_pull.py --world, --outlines<br/>data/overture/R"]
  OV --> WATCH["09:30 overture_release.py watch<br/>narrow, propose, auto, judge, apply"]
  REG["data/place-ids/registry.tsv.gz<br/>(the only copy of our ids)"] --> WATCH
  WATCH --> STG["data/place-ids/releases/R/<br/>staged registry.tsv.gz"]
  PULL --> SQ["small_squares.py build<br/>small-squares.json"]
  PULL --> NAMES["places.py build<br/>name layer"]
  STG --> NAMES
  SQ --> NAMES
  DROP["config/dropped-places.json"] --> NAMES
  PULL --> WP["world_cells.py places<br/>.scratch/world-places/R"]
  STG --> WP
  WP --> PLAN["world_cells.py plan, partcache<br/>new world's plan.json, files/*/parts"]
  PLAN --> CUT["overture_switch.py cutover<br/>storecut, count, seed, gate, compare"]
  CUT --> ADOPT["overture_switch.py adopt<br/>registry, pin, pull, squares, docs/places,<br/>data/world.json"]
  CITIES["config/cities.json,<br/>data/boundaries"] --> PARTS["add_parts.py<br/>config/parts, data/boundaries/parts"]
```

| Step | What runs | Reads | Writes | When |
|---|---|---|---|---|
| Pull | `tools/overture_pull.py R --world` and `--outlines` (Overture venv, DuckDB) | Overture's S3 bucket | `data/overture/R/division.parquet`, `division_area.parquet`, `division_area_outlines.parquet`; the pinned release's pull is `data/overture/world` | `prepare`, or by hand |
| First ids | `tools/place_ids.py mint` | the world pull | `data/place-ids/registry.tsv.gz` | once, for an empty registry |
| A new release | `tools/overture_release.py watch` (`narrow`, `propose`, `auto`, `agent`, `apply`) | the release, the live registry | `data/place-ids/releases/R/` (`proposals.tsv`, `exceptions.md`, the staged `registry.tsv.gz`, `former-names.tsv`); the live registry untouched | daily 09:30 (`kk-SCOpenQuests-overture`); exceptions wait for the operator |
| Small squares | `tools/small_squares.py build` | the pull | `config/small-squares.json` (or the release's copy under `data/place-ids/releases/R/`) | each release |
| Name layer | `tools/places.py build` | the pull, the registry, `config/cities.json`, `config/parts/`, the two left-out lists (`run.left_out_places`) | `docs/places/index.json`, `docs/places/<cc>/<region>.json` | each release (`prepare` writes `.scratch/switch/R/places`) |
| Cities' parts | `tools/add_parts.py <city>... \| --all` (Overture venv, Docker osmium) | `division.parquet`, the region's newest extract, the left-out lists | `config/parts/<city>.json`, `data/boundaries/parts/<city>/<osm>.geojson` | when a city is added; the switch does not rebuild them |
| World's places | `tools/world_cells.py places --release R` | the pull, the registry | `.scratch/world-places/R/places.json`, `geo/` | `prepare` |
| World's plan | `overture_switch.setup_world` → `world_cells.py plan`, then `world_cells.py partcache` | the old world's `nodegrid.json`, the places, `config/cities.json` | the new world's `plan.json`, `files/*/cities.json` (each cell a rectangle "city"), `files/*/parts/`, `parts.cache`; the plan must have the old world's files and cells | `prepare` |
| Switch | `tools/overture_switch.py cutover R` | the store at D, the notes, the engine | the new world `.scratch/planet/world-R`: storecut, `count --state`, `world_state.py seed`, counts and gate at D, the old world's days joined, old against new | on the 1st, after the loop's publish, under HOLD |
| Adopt | `overture_switch.py adopt R` | the switch's markers in `world-R/switch/` | `data/place-ids/registry.tsv.gz` (old one kept in `before-adopt/`), `config/small-squares.json`, `data/overture/world`, `docs/places`, `config/places.json`, `data/world.json` | after `cutover`; the owner lifts the HOLD |

Each switch step leaves a marker and is skipped when rerun. The world counts small squares and dropped places; they are
only left out of the name layer and the parts registries, so the publish (flow 5), which keeps only places in
`docs/places`, does not list them.

## 4. Notes

OSM notes matter twice: an open note hides every quest at its position, and some notes are quests themselves
(`OsmNoteQuestType`). See [notes_day.py](../tools/stream/notes_day.py) and [engine/README.md](../engine/README.md),
"Notes".

```mermaid
flowchart TD
  DUMP["planet notes dump<br/>~/Code/.osm-data/notes"] --> Q{"world's notes end<br/>before D?"}
  Q -- yes --> REF["world_day.refresh_notes<br/>one pass of clip_notes.py"]
  Q -- no --> USE["clips as they are"]
  REF --> FN["W/files/*/notes.jsonl<br/>one per plan file"]
  REF --> GN["W/gate-notes/*.jsonl<br/>one per gate region"]
  FN --> ALL["W/notes-all.jsonl<br/>old one kept as notes-prev.jsonl"]
  USE --> ALL
  ALL --> HID["notes_day.hidden_files<br/>HIDDEN flag on rows"]
  FN --> NQ["notes_day.note_quests<br/>engine on an empty PBF"]
  HID --> CNT["place_counts<br/>W/counts/D"]
  NQ --> CNT
  GN --> GATE["gate engines<br/>--notes"]
```

| Step | What runs | Reads | Writes | When |
|---|---|---|---|---|
| Fetch | `run.py inputs` → osm-extracts | the planet notes dump | `~/Code/.osm-data/notes/` | daily 11:15 |
| Seed clips | `tools/world_cells.py notes` | the newest dump | `W/files/*/notes.jsonl` | at a seed or switch |
| Refresh | `world_day.refresh_notes` → [clip_notes.py](../tools/clip_notes.py) `--config` | the dump, each plan file's `bbox.poly`, the gate's clips (`world_gate.gate_clips`) | `W/files/*/notes.jsonl`, `W/gate-notes/*.jsonl`; `W/notes-all.jsonl` rebuilt (`world_notes`); the old one moved to `W/notes-prev.jsonl` | before a day, when `notes_until(W)` is before D; with no newer dump the day waits |
| Hidden flags | `notes_day.hidden_files` (rule: `hidden_step`) | `W/notes-all.jsonl` as a cached table (`notes_table`), the previous clip | flags in `W/files/*/world.bin`, only on rows at notes that opened or closed since D-1 and the day's new rows | in `finish` |
| Note quests | `notes_day.note_quests` per plan file, through the engine room | the plan file's `cities.json`, `parts/`, `notes.jsonl`, the clock | `DD/work/notes/<f>/`; per-cell and per-part counts | in `counts_at` |
| Counts | `place_counts.count_files` with the note quests as `extra` | the rows (HIDDEN rows count nowhere) | `W/counts/D` | in `counts_at` |
| Gate | `world_gate.gate_notes`, then the engine with `--notes` | the world's own dump (`world_dump`) | `W/gate-notes/<region>.jsonl` if missing | in the gate |

A note's history is kept whole in every clip, so "open at the clock" is rebuilt for any day up to the dump's `until`.
`W/notes-prev.jsonl` lets a note a moderator hid in the newer dump still count as open at D-1; it is removed when the
day ends.

## 5. A place's numbers to a reader

```mermaid
flowchart TD
  C["W/counts/D of every gated day<br/>(W/days/D/gate.json ok)"] --> BUILD["world_publish.py build"]
  NL["docs/places, config/cities.json,<br/>config/parts"] --> BUILD
  BUILD --> EV[".scratch/world-publish/work<br/>events/D.npz, local.json"]
  BUILD --> OUT[".scratch/world-publish/site2<br/>latest.json, place/, children/, city/ ..."]
  OUT --> VER["verify: a sample<br/>against the counts"]
  VER --> UP["upload: changed files only,<br/>latest.json last; work/bucket.json"]
  UP --> R2["sc-data bucket<br/>sc-data.comentality.com"]
  R2 --> CHK["check: a sample<br/>read back over HTTPS"]
  DOCS["docs/ via cloud_publish.py<br/>(only when docs/ or config/ changed)"] --> SITE["street-complete-statistics.comentality.com"]
  SITE --> APP["docs/app.js"]
  R2 --> APP
  R2 --> WID["the widget<br/>docs/apps/open-quests.js"]
  SITE --> WID
  R2 --> WK["share previews<br/>cloudflare/src/site.js"]
  SITE --> WK
```

| Step | What runs | Reads | Writes | When |
|---|---|---|---|---|
| Start | `run.py site` → `publish_world` → `tools/world_publish.py daily` | `data/world.json` | `.scratch/world-publish/work/daily.lock` while it runs | after each loop run (about 16:44), and in `run.py inputs` at 11:15 to make up for a failure |
| Gated days | `world_publish.gated_days` | `W/days/<D>/gate.json` (`ok`), `W/counts/<D>/counts.npz`; the first day by `W/counts/2026-11-01/gate1101.json` | nothing; the days stop at the first gap | |
| Build | `world_publish.build` | each day's `counts.json`, `counts.npz`; `docs/places`; `config/cities.json`; `config/parts` | `.scratch/world-publish/work/events/<D>.npz` (what changed that day), `work/local.json` (hashes), and under `.scratch/world-publish/site2/`: `latest.json`, `place/<id[:2]>/<id>.json`, `children/<p[:2]>/<parent>.json`, `city/<cityId>.json`, `city-parts/<cityId>.json`, `cities.json`, `city-quests.json`, `city-trends.json` | |
| Verify | `world_publish.verify` | a sample of built files, the counts | nothing; mismatches stop the upload | only when something is new |
| Upload | `world_publish.upload` (rclone, batches of 50,000) | `work/local.json` against `work/bucket.json` | the bucket `sc-open-quests-data`, files with `Cache-Control`; `work/bucket.json` after each batch; `latest.json` last | |
| Check | `world_publish.check_live` | `latest.json` and 40 files over HTTPS | nothing | after each upload |
| Site | `deploy_site` → `publish_site` (`run.py history`, a commit, `tools/cloud_publish.py`) | `docs/`, `config/`, `data/site-deployed.json` | the site's R2 bucket `sc-open-quests` and Workers static assets; `data/site-deployed.json` | only when the tree of `docs/` or `config/` changed; `site` pushes main every time |
| The page | `docs/app.js` `worldJSON` | `latest.json` (always fresh), then `place/`, `children/`, `city/`, `city-parts/`, `cities.json`, `city-quests.json`, `city-trends.json`, each as `<path>?v=<latest.v>`; `docs/data/` and `docs/places/` from the site | nothing | in the reader's browser |
| The widget | `docs/apps/open-quests.js` (Scriptable) | from the site `data/widget-quests.json`, `data/cities.json`, `data/parts/`, icons; from sc-data `latest.json`, `city/`, `place/`, `city-parts/` | its cache on the phone | on the phone |
| Share previews | `cloudflare/src/site.js` with `cloudflare/src/preview.js` | the site's `data/history/<city>.json` and sc-data's `latest.json` and `city/` | the `og:title` and `og:description` of `/` and `/index.html` | per request |

`v` is a hash of the publish, so each publish is a new address and the browser and Cloudflare cache every other file
for a day. A place file is a series of change points and only grows; the page ignores points past `latest.json`'s
`date`, so files of two publishes never mix. Since 2026-11-26 the daily publish keeps the files of places that ended
(`keep_gone`) instead of deleting them. Layout: DATA-FORMAT.md, "World places".

## 6. The 147 cities' history

The counted cities (`config/cities.json`) have series monthly back to 2017, from the retired city run, joined to the
world's days.

```mermaid
flowchart TD
  CR["retired city run<br/>run.py update, to 2026-11-26"] --> ARC["data/archive/REGION/snapshots"]
  WC["world_cities.py snapshots"] --> AW["data/archive-world/REGION/snapshots"]
  CNT["W/counts/D, gated days"] --> WC
  ARC -- "days before the world's first, 2026-11-01" --> HIST["run.py history"]
  AW -- "2026-11-01 to config/city-files.json until" --> HIST
  CFG["config/cities.json, config/parts,<br/>config/regions.json, docs/places"] --> HIST
  HIST --> DD2["docs/data: history/, cities.json, trends.json,<br/>compare/, parts/, coverage.json, quests.json"]
  DD2 --> APP2["docs/app.js: dates before latest.first"]
  WP2["world_publish.py: city/, city-trends.json,<br/>city-quests.json on sc-data"] --> APP2b["docs/app.js: days from latest.first on"]
```

| Step | What runs | Reads | Writes | When |
|---|---|---|---|---|
| City run archive | `run.py update` (retired 2026-11-26) | regional extracts | `data/archive/<region>/snapshots/<D>.json` (not in git; backed up) | no longer runs |
| World snapshots | `run.world_snapshots` → `tools/world_cities.py snapshots` | `W/counts/<D>` of gated days (a city is its `osm-<city>` part), `tools/site_quests.py` `status` | `data/archive-world/<region>/snapshots/<D>.json`, in the archive's shape (can be rebuilt) | inside `run.py history` |
| History | `run.py history` (`history()`) | `data/archive` before the world's first day, then `data/archive-world` (`with_world`), up to `config/city-files.json`'s `until` (2026-11-25 as of 2026-12-01) | `docs/data/history/<city>.json`, `docs/data/history/<city>/<placeId>.json`, `cities.json`, `trends.json`, `compare/<quest>.json`, `parts/<city>.json`, `coverage.json`, `quests.json`, `widget-quests.json`, `docs/data/<region>/snapshots/` (newest only) | in a site deploy (flow 5), or by hand |
| Commit | `run.publish` | `docs/data` | a commit "Site data: the lists and the city files" | in the deploy |

Because `docs/data`'s city files end on a fixed day, a new world day changes none of them and needs no deploy. To add
a city, `until` is moved on to a day the world counted it; it never moves back (`history` refuses to lose a published
date). The page reads a city's days from `latest.json`'s `first` (2026-11-01) on from sc-data's `city/` files, and only
the dates before it from `docs/data/history/`.

## 7. Backups

Nothing the world day needs is in git except config and code. These copies make a lost disk recoverable.

```mermaid
flowchart LR
  LOOP["the loop, end of each day"] --> FACTS["tools/facts.py world<br/>data/facts"]
  INP["run.py inputs, 11:15"] --> AB["archive_backup.py<br/>--only facts, --only world"]
  FACTS --> AB
  W1["W: plan.json, world.json,<br/>counts/D, days/D of gated days"] --> AB
  PID["data/place-ids<br/>(by hand, --only place-ids)"] --> AB
  OLD["data/archive, data/grid<br/>(a run with no --only)"] --> AB
  AB --> R2A["r2:sc-open-quests-archive<br/>facts/, world/, place-ids/, archive/, grid/"]
  HOLD["monthly, under HOLD"] --> SC["state_checkpoint.py upload --from-world"]
  SC --> R2S["r2:sc-open-quests-archive/state/CLOCK<br/>the row files"]
```

| Step | What runs | Reads | Writes | When |
|---|---|---|---|---|
| Facts | `tools/facts.py world` (from the loop's `write_facts`) | `W/counts/<D>` and `W/days/<D>/gate.json` of gated days without facts | `data/facts/counts/source=world/date=<D>/data.parquet`, `data/facts/places/source=world/date=<D>/data.parquet` | after each day; `facts.py world` by hand makes up for a failure |
| Daily backup | `run.py inputs` → `backup_archive("facts")`, `backup_archive("world")` → [archive_backup.py](../tools/archive_backup.py) | `data/facts/`; W's `plan.json`, `world.json`, and `counts/<D>/`, `days/<D>/` of each gated day | `r2:sc-open-quests-archive/facts/`, `world/`; a file that changed has its old copy moved to `replaced/<today>/`; never deletes | daily 11:15 |
| Place ids | `archive_backup.py --only place-ids` | `data/place-ids/` (the registry, the releases) | `place-ids/` in the bucket | by hand after a registry change, and after `adopt` |
| City archive | `archive_backup.py` with no `--only` | `data/archive/`, `data/grid/` | `archive/`, `grid/` | by hand (the city run that wrote them is retired) |
| Checkpoint | `tools/state_checkpoint.py upload --from-world` | W's 128 row files and small files | `r2:sc-open-quests-archive/state/<clock>/` | monthly, under HOLD with no run going |

Not backed up, on purpose: the store and the node file (a planet file and the diffs rebuild them), `data/archive-world`
(rebuilt from the counts), `.scratch/world-publish` (rebuilt by `build`; but losing `work/bucket.json` means a full
re-upload). Restores: OPERATING.md §6.

## Where each flow is checked

| Check | Holds | Runs | When | On a failure |
|---|---|---|---|---|
| The gate ([world_gate.py](../tools/stream/world_gate.py)) | the world's counts for 32 cities against the engine on the Europe clip, 0.1% bar | the loop | every day | STOPPED |
| `day.pkl` read back | the saved day equals the prepared one | the loop | every day | STOPPED |
| `loc check` | the node file against the clip | the loop | every day | STOPPED |
| subcmp and why ([tilecheck/](../tools/stream/tilecheck/subcmp.py)) | the store's new generation against a cut of the clip; every difference explained by ways the clip drops | the loop | every day | STOPPED |
| `world_publish.py verify` | built place files against the counts, a sample | `daily` | each publish with something new | no upload |
| `world_publish.py check` | the bucket over HTTPS against the local files | `daily` | after each upload | exit 1; the next `site` retries |
| `tools/facts.py verify` | each day rebuilt from its facts | by hand | | exit 1 |
| `archive_backup.py --check` | every local file against the bucket | by hand | | a list of differences |
| `tools/cloud_publish.py --check`, `cloudflare/test/parity.mjs` | the deployed site, and every preview, against the files | by hand | after a site or Worker change | |
| `tools/site_quests.py check` | `quests.json` and `widget-quests.json` as `build` would write them | by hand | after a repin | exit 1 |
| [tools/oracle_check.py](../tools/oracle_check.py) | the engine against SC's own quest classes, element for element | by hand | at a repin, after a port changes | a verdict per city |
| [tools/app_check.py](../tools/app_check.py) | the engine against the real app's stored quests in an emulator | by hand | rarely | a report |
| `tests/` (Python unittest), `engine/gradlew test`, `node --test cloudflare/test/preview.test.mjs` | the loop's rules (`test_loop_rules.py`, `test_loop_hazards.py`, `test_loop_safety.py`), the publisher (`test_world_publish.py`), the counts, the notes, the switch; the engine's ports | by hand | before a merge, never beside a running day | |
