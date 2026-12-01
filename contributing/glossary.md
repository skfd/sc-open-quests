# Glossary

The project's vocabulary: every term a newcomer meets in the code, HANDOFF.md, OPERATING.md and the design topics,
with a plain definition and where it is defined or best explained. As of 2026-12-01, before the 12-01 Overture switch.
The sibling docs [architecture.md](architecture.md), [data-flows.md](data-flows.md) and
[data-structures.md](data-structures.md) use these words.

Jump to: [Words with several meanings](#words-with-several-meanings) · [Counting and quests](#counting-and-quests) ·
[Places](#places) · [The world day and the store](#the-world-day-and-the-store) ·
[Publishing and the site](#publishing-and-the-site) · [Operations](#operations) ·
[Legacy](#legacy-the-city-run-retired-2026-11-26)

W, DD and CUT are OPERATING.md's shorthands (see Operations).

## Words with several meanings

- **cell**: (1) a plan cell of the world (see *Cell*); (2) a 50 m cover cell in tier 2 (see *Cover*); (3) a z14 cell of
  a tile grid (see *Tile grid*).
- **city**: (1) one of the 147 counted cities in `config/cities.json`; (2) any polygon handed to the engine in a cities
  file: plan cells and tier-2 rectangles are "cities" in this sense.
- **cut**: (1) *the planet cut* (`tilestore scut`), the store's generation 0; (2) `tilestore cut` of the day's Europe
  clip, made for `subcmp`; (3) `world_cells.py cut` (osmium, per plan file); (4) `storecut` (plan files read from the
  store).
- **gate**: the daily world gate. Not *country gating*, which decides whether a quest is offered at a position.
- **oracle**: (1) StreetComplete's own quest classes, run by `tools/sc-harness` and `tools/oracle_check.py`; (2) in the
  gate, `loc check` and `subcmp`, the Europe clip of the same instant; (3) in `tilestore`, the in-memory `cut` the
  streaming cut is held against.
- **part**: (1) a counted city's registered neighbourhood (`config/parts/`); (2) any polygon a quest is counted in
  besides its engine city: in the world every place, `osm-<city>` and `city:<cell>` is a part.
- **pin**: (1) the SC version pin; (2) the Overture release pin; (3) `pins.json`, Europe clips kept from expiry; (4) the
  site's per-quest chart.
- **prepare**: (1) `world_day.prepare`, inside a day; (2) `overture_switch.py prepare`, before a switch.
- **registry**: (1) the quest registry `data/quests/v<SC>.json`; (2) the place registry
  `data/place-ids/registry.tsv.gz`; (3) the parts registry `config/parts/<city>.json`; (4) the staged registry of an
  Overture release.
- **snapshot**: (1) the engine's per-region, per-day JSON; (2) the world day's first step, W hard-linked into
  `DD/before/`.
- **store**: (1) the planet tile store; (2) "the world state store", the world's 128 row files; (3) osm-extracts'
  shared store `~/Code/.osm-data`.
- **tile**: (1) a z14 store tile; (2) a z14 tile-grid cell; (3) a z16 tile, the app's smallest download
  (`--area-unit tiles`).
- **world.json**: (1) `data/world.json`, the pointer to the live world; (2) `W/world.json`, that world's clock.

## Counting and quests

- **agedOnly** (aged, LONG_AGO). Of the quests counted open, those that close when the clock is set to 1900-01-01,
  where every `older today -N` and `< today` test is false: they reopened by time alone and need a resurvey, not new
  mapping. Published by the world as `aged`. → [engine/README.md, "How a count is made" item 3](../engine/README.md);
  [DATA-FORMAT.md, "Engine output"](../DATA-FORMAT.md)
- **Area pass / area quest**. The 40 custom quests whose answer depends on surrounding map data (crossings, kerbs,
  entrances, bridges over roads, addresses on outlines), generated from SC source into `engine/src/main/kotlin/ported/`
  by `port_area_quests.py` and run by `AreaPass` after the main pass on each city's map data. Tier 2 in the world day.
  → [engine/README.md, "Area quests"](../engine/README.md)
- **Area unit** (`areaUnit`, `--area-unit city|tiles`). What an area quest's map data covers: the city's bbox padded
  1 km (`AREA_PADDING_M`), the whole city downloaded, the default since 10-12; or one z16 tile.
  → [area-unit-the-whole-city.md](../design/topics/area-unit-the-whole-city.md);
  [engine/README.md, "Area quests"](../engine/README.md)
- **Candidates by key / fastreject / match cache**. Engine speed-ups that only skip work and never change a count: a
  per-expression key reject (`TagMap.kt`), a key-to-elements index (`KeyIndex.kt`), a per-element match cache
  (`MatchCache.kt`). → [engine/README.md, "SC patches and stubs"](../engine/README.md)
- **Country gating**. Whether a quest is offered at a position: SC's `enabledInCountries` against SC's `boundaries.ser`.
  A counted city uses its typed `countryCodes`; a world cell has none and is gated per quest position, as the app does
  (`Gating.kt`). → [engine/README.md, "How a count is made" item 4](../engine/README.md)
- **Country metadata**. SC's per-country `country_metadata/*.yml`, merged smallest region first, read by AddHousenumber,
  AddCycleway and AddRoofShape through `ScCountryInfos`. → [engine/README.md, "Country metadata"](../engine/README.md)
- **Custom quest**. An SC quest type that is not a filter quest (52 at v64.1): 12 per-element ones hand-transcribed into
  `openquests/custom/`, 40 area quests generated into `ported/`. Registry kind `custom`.
  → [engine/README.md, "Custom quests"](../engine/README.md)
- **defaultDisabled** (app defaults). A quest the app turns off by default. The engine counts it anyway; site totals and
  a city's headline `open` leave it out unless the reader ticks it.
  → [DATA-FORMAT.md, "Quest metadata for the site"](../DATA-FORMAT.md)
- **Denominators**. Per-city normalisers: `landAreaKm2`, `population` (config), `taggedNodes`, `taggedWays`,
  `highwayKm` (engine). City snapshots only; the world publishes none. → [DATA-FORMAT.md, "Engine output"](../DATA-FORMAT.md)
- **Element filter**. SC's filter expression string, parsed by SC's own `toElementFilterExpression()`; the resolved
  strings are dumped into the quest registry. → [engine/README.md, "How a count is made" item 1](../engine/README.md)
- **enabledInCountries** (not offered, not-in-region). SC's per-quest country rule (`AllCountries`,
  `AllCountriesExcept`, `NoCountriesExcept`). A quest excluded in a place's country is listed greyed on the site; in
  `quests.json` a city's status is `not-in-region`. → [DATA-FORMAT.md, "Quest metadata for the site"](../DATA-FORMAT.md)
- **Engine**. The Kotlin/JVM counter in `engine/`: SC's vendored code over a PBF and a list of "cities"; writes
  snapshots (`count`), state rows (`--dump-state`) and match dumps. → [engine/README.md](../engine/README.md)
- **Fast twin**. A copy of an SC area quest in `openquests/fast/` with one change that only skips work SC throws away,
  used by AreaPass in place of the port; tied by tests to the sha256 of the SC file it copies, held equal by
  `-Dopenquests.verifyFast=true`. → [engine/README.md, "Area quests"](../engine/README.md)
- **Filter quest**. An SC quest defined by its element filter alone (`OsmFilterQuestType`), 140 at v64.1. Registry kind
  `filter`. → [DATA-FORMAT.md, "Inputs"](../DATA-FORMAT.md)
- **Hidden (by a note)**. SC hides any quest whose position, truncated to 6 decimals, equals an open note's. The world
  keeps such rows with a HIDDEN flag. → [engine/README.md, "Notes"](../engine/README.md);
  [tools/stream/notes_day.py, module docstring](../tools/stream/notes_day.py)
- **Note quest** (`OsmNoteQuestType`). An open OSM note SC would show as a quest to a user who wrote none of it: a
  question mark in the first comment, or `#surveyme` (since v64.1 also `#surveyneeded`) in any. SC's filter is ported
  verbatim in `NoteQuest.kt`; counted from the planet notes dump at the clock.
  → [engine/README.md, "Notes"](../engine/README.md)
- **Port / ported / PORTED-QUESTS.txt**. An SC custom quest's logic copied into the engine, hand-transcribed or
  generated; each upstream file is pinned by sha256 in `engine/PORTED-QUESTS.txt`, and `sync-sc.ps1` fails when one
  changes. → [engine/README.md, "Custom quests"](../engine/README.md)
- **Quest**. One quest type applying to one element (or note), at its quest position, enabled there: the unit every
  count adds up. → [DATA-FORMAT.md, "Engine output"](../DATA-FORMAT.md)
- **Quest position**. Where SC puts a quest: a node's position; an area way's centroid; any other way's half-length
  point; a multipolygon's first outer ring centroid. It decides which places count the quest.
  → [engine/README.md, "How a count is made" item 5](../engine/README.md)
- **Quest type**. One SC quest class, known everywhere (files, links, selections) by its class name
  (`AddBenchBackrest`). v64.1 has 193: 140 filter, 52 custom, 1 note. → [data/quests/v64.1.json](../data/quests/v64.1.json)
- **Registry (quests)** (`data/quests/v<SC>.json`). Every quest type's metadata and resolved filter, dumped from SC's own
  build by `tools/sc-harness` (DumpQuestFilters). → [DATA-FORMAT.md, "Inputs"](../DATA-FORMAT.md);
  [tools/sc-harness/README.md](../tools/sc-harness/README.md)
- **Repin**. Moving everything pinned to an SC tag (vendored source, ports, registry, icons, `sc-releases.json`) to a new
  release; `run.py check-release` opens the GitHub issue. For the world it also means a reseed.
  → [REPIN.md](../REPIN.md); [OPERATING.md §4, "A new StreetComplete release"](../OPERATING.md)
- **Resurvey multiplier** (open05, aged05, open2, aged2). The app's resurvey setting scales `older today -N` tests: 0.5
  "more often", 1 the default, 2 "less often". City snapshots carry all three; the world counts and publishes only the
  default (owner, 11-17). → [DATA-FORMAT.md, "Engine output"](../DATA-FORMAT.md);
  [release-1-the-world-day-designed.md](../design/topics/release-1-the-world-day-designed.md)
- **sc-harness**. Two Kotlin files and a Gradle snippet dropped into an SC checkout's unit tests: `DumpQuestFilters`
  writes the quest registry, `CheckCustomQuests` is the oracle (sense 1). → [tools/sc-harness/README.md](../tools/sc-harness/README.md)
- **SC patches / stubs**. The few line edits to vendored SC code (`clock`, `zone`, `multiplier`, `fastreject`, `pairs`,
  `onepoint`, `nolazy`) and the stubs for the Compose and UI pieces the engine never calls.
  → [engine/README.md, "SC patches and stubs"](../engine/README.md)
- **SC version pin** (`engine/SC-VERSION.txt`). The SC tag (v64.1 as of 12-01), the sha256 of every vendored file, and
  each patch. → [engine/README.md, "Licence"](../engine/README.md)
- **Show all notes** (openAllNotes). The app's other notes setting; city snapshots also count the note quest under it.
  → [engine/README.md, "Resurvey settings and tile grids"](../engine/README.md)
- **Snapshot (engine)** (sense 1). One region's counts for one extract date, `data/archive/<region>/snapshots/<asOfDate>.json`;
  `data/archive-world/` holds the same shape made from the world's days. → [DATA-FORMAT.md, "Engine output"](../DATA-FORMAT.md)
- **status** (counted, not-in-region, unsupported). Per quest and city in `docs/data/quests.json`.
  → [DATA-FORMAT.md, "Quest metadata for the site"](../DATA-FORMAT.md)
- **support** (supported, approximated, unsupported). The original brief's honesty classification. In
  `config/site-quests.json` all 193 quests are `supported`; `approximated` is in the schema but no quest uses it, and
  `unsupported` applies only to the note quest in a run without notes. → [README.md, "Goals"](../README.md);
  [DATA-FORMAT.md, "Quest metadata for the site"](../DATA-FORMAT.md)
- **usesAge**. Registry flag: the quest has age tests, so the aged and resurvey variants are computed for it.
  → [DATA-FORMAT.md, "Quest metadata for the site"](../DATA-FORMAT.md)
- **Vendored SC** (`engine/src/main/kotlin/sc/`). SC source copied byte for byte (GPL-3.0) by `sync-sc.ps1`, apart from
  the patches. → [engine/README.md, "Licence"](../engine/README.md)

## Places

- **City** (counted city, "the 147 cities with history"). An entry in `config/cities.json` with its OSM relation
  boundary (`data/boundaries/`): its series runs monthly back to 2017 from the city run, and its daily days since 11-01
  come from the world's part `osm-<city>`. → [DATA-FORMAT.md, "Inputs"](../DATA-FORMAT.md);
  [HANDOFF.md, Next 10](../HANDOFF.md)
- **city:<cell>**. The world's name for a plan cell as a place-set member; private, never published.
  → [tools/stream/place_counts.py, module docstring](../tools/stream/place_counts.py)
- **Country (SC's)**. A place is filed under every country SC's `boundaries.ser` names at it, never under an Overture
  placeholder (`X?`); one place can sit in several countries' files.
  → [DATA-FORMAT.md, "Countries are StreetComplete's"](../DATA-FORMAT.md);
  [countries-in-the-place-index-streetcompletes-not-ours.md](../design/topics/countries-in-the-place-index-streetcompletes-not-ours.md)
- **Division / division_area**. Overture Maps' places, country down to microhood, with `parent_division_id` and
  `hierarchies`. Only divisions with a `division_area` become places, and only where that area comes from an OSM
  relation or way. → [tools/places.py, module docstring](../tools/places.py);
  [README.md, "Licence and attribution"](../README.md)
- **Dropped places** (`config/dropped-places.json`). Places left out because another place is the same one (two OSM
  objects Overture made two places of); reviewed by the owner; counts untouched.
  → [DATA-FORMAT.md, "Places and parts"](../DATA-FORMAT.md)
- **Ended place** (successors, revive). A registry place whose GERS id a release dropped and no row took: state
  `ended`; it keeps its id and page, its files stay frozen in the bucket, and it may name successors. It can come back
  (`revive`). → [tools/place_ids.py, module docstring](../tools/place_ids.py);
  [tools/overture_release.py, module docstring](../tools/overture_release.py)
- **GERS id**. Overture's global entity id; in our registry only an attribute, which a release may change.
  → [tools/place_ids.py, module docstring](../tools/place_ids.py)
- **group**. A config field naming the province or country a city is listed under in the city picker.
  → [DATA-FORMAT.md, "Inputs"](../DATA-FORMAT.md)
- **Name layer** (`docs/places/`). Every place as committed shards: `index.json` and `<cc>/<regionId>.json` rows
  `[id, name, st, parent, bbox, en, counted]`, built by `tools/places.py build`. The site reaches every place through
  it. → [DATA-FORMAT.md, "Places and parts"](../DATA-FORMAT.md)
- **osm-<city>**. The world's part for a counted city's own OSM outline: what the gate compares, and where a city's
  world days come from. → [tools/stream/world_gate.py, module docstring](../tools/stream/world_gate.py);
  [world-places-published-stable-paths.md, "The counted cities"](../design/topics/world-places-published-stable-paths.md)
- **Overture judge** (watch, staged registry). `overture_release.py watch` runs daily at 09:30: for a new release it
  does `narrow`, `propose`, `auto` (the clear classes), `agent` (a Claude judge, run twice, which must agree) and
  `apply` into a staged registry, leaving the live one untouched. The operator sees only the exceptions.
  → [tools/overture_release.py, module docstring](../tools/overture_release.py); [OPERATING.md §6](../OPERATING.md)
- **Overture release**. A monthly Overture Maps release (e.g. 2026-10-21.0), pinned in `config/places.json` and
  `data/world.json`; moving it is a deliberate switch. → [DATA-FORMAT.md, "Places and parts"](../DATA-FORMAT.md)
- **Overture switch** (prepare, cutover, adopt, status). `overture_switch.py` makes a staged release live with a
  reseed, on the 1st: `cutover` under HOLD (storecut, notes, count, seed, counts, gate, join, compare), then `adopt`
  flips the registry, pin, name layer and `data/world.json`; the owner lifts the HOLD. Markers in `<new world>/switch/`.
  → [tools/overture_switch.py, module docstring](../tools/overture_switch.py); [OPERATING.md §6](../OPERATING.md)
- **Part** (sense 1; parts registry, `config/parts/<city>.json`). A counted city's neighbourhood: an Overture division
  under the city, subtype borough to microhood, sourced from an OSM relation or way, its geometry cut from OSM. Made by
  `tools/add_parts.py`. → [DATA-FORMAT.md, "Places and parts"](../DATA-FORMAT.md);
  [engine/README.md, "Parts"](../engine/README.md)
- **Parts cache** (`parts.cache.json`). A world's part outlines in one binary file, so engines skip parsing GeoJSON.
  → [engine/src/main/kotlin/openquests/PartsCache.kt, header](../engine/src/main/kotlin/openquests/PartsCache.kt)
- **Place**. Any division in the name layer, known by its place id; "counted" when the world has a count for it (a
  `place/` file on sc-data). → [DATA-FORMAT.md, "World places"](../DATA-FORMAT.md)
- **Place id**. Ours: the first 12 hex digits of a random GUID kept in the place registry. It never changes and is never
  reused; the key in files, links (`?place=`) and the bucket. → [tools/place_ids.py, module docstring](../tools/place_ids.py);
  [DATA-FORMAT.md, "Places and parts"](../DATA-FORMAT.md)
- **Place registry** (`data/place-ids/registry.tsv.gz`, gitignored). Rows `guid, id, gers, osm, name, subtype, country,
  state, successors, since`. The only copy of the ids: back it up (`archive_backup.py --only place-ids`), never
  regenerate it. → [tools/place_ids.py, module docstring](../tools/place_ids.py); [OPERATING.md §9](../OPERATING.md)
- **Place set** (`W/place-sets.json`). A sorted set of the parts a position lies in. One append-only table per world;
  every state row carries its set number. The numbering follows ingest order, so two runs agree only up to numbering.
  → [tools/stream/placesets.py, module docstring](../tools/stream/placesets.py);
  [the-world-day-resumable.md](../design/topics/the-world-day-resumable.md)
- **Small squares** (`config/small-squares.json`). Microhoods with `local_type` "square", under 10,000 m², at least 95%
  covered by city-sized or smaller places: left out of the name layer and the parts, still counted; rebuilt at each
  release. → [tools/small_squares.py, module docstring](../tools/small_squares.py);
  [DATA-FORMAT.md, "Places and parts"](../DATA-FORMAT.md)
- **Subtype** (st). Overture's level, coded 0 country, 1 dependency, 2 region, 3 county, 4 localadmin, 5 locality,
  6 borough, 7 macrohood, 8 neighborhood, 9 microhood. → [DATA-FORMAT.md, "Places and parts"](../DATA-FORMAT.md)
- **world-places**. The folder of a world's place outlines and per-file lists that W points into
  (`.scratch/world-places/<R>/`; for world-1101 `.scratch/planet/world-places/`). Never delete it while that world is
  live. → [OPERATING.md §4, "A file the engines need is missing", and §9](../OPERATING.md)

## The world day and the store

- **before/** (`DD/before/`). Hard links to every world file at D-1 (about 56 GB of rows pinned): the only copy of
  D-1's world while a day is open; `restore` puts it back. → [OPERATING.md §9](../OPERATING.md);
  [L17 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md)
- **Cell** (plan cell). A rectangle of the world's plan; the cells tile the globe (2,244 for world-1101). Each is an
  engine "city" with the time zone holding most of its nodes and no country codes.
  → [tools/world_cells.py, module docstring, "plan"](../tools/world_cells.py);
  [the-world-state-store.md](../design/topics/the-world-state-store.md)
- **Clip** (the Europe clip). An osm-extracts store product: the planet inside a polygon, kept current by the daily
  diffs. The `europe` clip (`config/europe.geojson`) gives a daily `europe-YYYY-MM-DD.osm.pbf`, the reference of the
  gate, `loc check` and `subcmp`; pinned until gated, otherwise it expires after 14 days.
  → [current-clips-in-osm-extracts.md](../design/topics/current-clips-in-osm-extracts.md);
  [OPERATING.md §4, "The inputs are missing"](../OPERATING.md)
- **Compact**. `tilestore compact --min-dead 0.25`: the live tiles of older daily packs copied forward into the newest
  pack; afterwards only the newest generation is readable. → [tilestore/src/compact.rs, header](../tilestore/src/compact.rs)
- **Container**. For tier 2, an area whose inside an area quest reads (a building, a mall or station, an addressed
  area); a changed container is marked whole.
  → [release-1-the-world-day-designed.md, "What tier 2 must recount"](../design/topics/release-1-the-world-day-designed.md)
- **Cover** (CELL, R_CONTAINED, SMALL_BOX_KM2). The ground a day's diff touched, as marked 50 m cells: changed nodes and
  segments, quest points, containers, 100 m around a changed node a container reads, boxes up to 0.25 km², the old
  positions of affected rows. The cells are padded and merged into rectangles.
  → [tools/stream/world_tier2.py, module docstring](../tools/stream/world_tier2.py)
- **counts** (`W/counts/<D>/counts.json`, `counts.npz`). Per place and quest at D: `clock`, measures, quests, parts;
  `part u32`, `quest u16`, `m int64`. Read by the publish, the facts and the backup.
  → [L25 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md);
  [tools/stream/place_counts.py, module docstring](../tools/stream/place_counts.py)
- **Day D**. Moving the store, the node file and the world from D-1 to D by the diff that ends at D 00:00Z (the
  midnight-UTC clock). → [world-places-published-the-files.md, "The clock is midnight UTC"](../design/topics/world-places-published-the-files.md)
- **day.pkl**. The prepared day, saved before the store's update so `finish` can be rerun after it; a pickle (the Rust
  loop is to use JSON). → [L12 and L13 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md)
- **Delta form / splice**. How tier 2 applies a recount. The delta form (used) recounts the rectangles at D-1 and at D
  and applies only the recount's own changes; the splice (dropped 11-13) replaced rows with D's recount.
  → [the-stream-its-state.md, "Tier 2 in the delta form"](../design/topics/the-stream-its-state.md)
- **Diff** (daily planet diff, sequence). OSM's daily replication `.osc.gz`, numbered by sequence (5191 took the store
  from 11-28 to 11-29); fetched by the inputs and hard-linked into `.scratch/planet/diffs-keep/`.
  → [OPERATING.md §2 and §9](../OPERATING.md)
- **done.json / finishing / finished / recorded**. A day's markers: `done.json` on each kept step output (valid only for
  the day's clock); `finishing` while the finish runs, `finished` once it is done; `recorded` once the day's record is
  kept. → [L12 and L18 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md);
  [tools/stream/day_cache.py, module docstring](../tools/stream/day_cache.py)
- **Engine room**. `engine_room.py`: admits world-day engines by Windows commit charge (8 GB kept back), sizes each heap
  at 1.5 times its recent peak from `engines.json`, retries once at the day's heap after an out-of-memory failure. Log
  keys: `tier 1`, `tier 2 old`, `tier 2 new`, `notes`.
  → [tools/stream/engine_room.py, module docstring](../tools/stream/engine_room.py);
  [L20 and L21 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md)
- **File** (plan file, f0..f127, fid). One of the world's 128 parts, cut by node count. It holds its cells, its rows
  (`files/<f>/world.bin`) and its parts, and is the unit of the tier-1 and notes engine runs and of tier-2 groups.
  → [tools/world_cells.py, module docstring, "plan"](../tools/world_cells.py);
  [the-world-state-store.md](../design/topics/the-world-state-store.md)
- **Finish**. `world_day.finish`, after the store's update: the changed relations' members, the cover and rectangles,
  tier 1, tier 2, notes, the counts at D, and `W/world.json`'s clock moved to D. About 4,300 to 5,700 s.
  → [tools/stream/world_day.py, module docstring](../tools/stream/world_day.py); [OPERATING.md §2](../OPERATING.md)
- **Gate** (gated day, BAR, the 32 cities). `world_gate.py`: the world's `osm-<city>` counts for the 32 European cities
  (the four `europe-*` regions) against the engine on the Europe clip of D, with the same quests and notes dump; the bar
  is 0.1% in total and per city. A failure stops the run, and accepting one is the owner's call. A day is gated when
  `W/days/<D>/gate.json` says ok (the seed day: `counts/<first>/gate1101.json`).
  → [tools/stream/world_gate.py, module docstring](../tools/stream/world_gate.py);
  [OPERATING.md §4, "The gate fails"](../OPERATING.md);
  [L14 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md)
- **Generation**. One version of the tile store: generation 0 is the cut, and each daily update writes one more
  (`idx-GGGG.npy`, `pack-GGGG.bin`, pair indexes), listed in `store.json`. The number is not a date: generation 28 is
  11-29. → [tools/stream/tilestore.py, module docstring](../tools/stream/tilestore.py)
- **Node file** (`planet.loc`, `planet.loc.state`). Every node's position at byte 8 × id, osmium's dense_file_array
  layout, about 115 GB; at D-1 throughout a day, moved by `loc advance` and checked by `loc check`. Never delete it.
  Not the cut's `nodefile.rs` layout. → [tilestore/src/locfile.rs, header](../tilestore/src/locfile.rs)
- **Notes step** (notes clip, gate-notes, notes-prev). The day's third recount: hidden flags set and cleared for notes
  opened or closed since D-1, and the note quests counted by the engine per plan file, from the planet notes dump.
  → [tools/stream/notes_day.py, module docstring](../tools/stream/notes_day.py);
  [release-1-the-world-day-designed.md, "Notes"](../design/topics/release-1-the-world-day-designed.md)
- **Pack / relation file** (rel pack, relation store). `pack-GGGG.bin` holds the tile payloads written by generation G;
  `rel-GGGG.bin` with `relidx-GGGG.npy` holds each kept relation's member ways whole. Pack 0 and relation file 0 are
  the cut's. → [tools/stream/tilestore.py, module docstring](../tools/stream/tilestore.py);
  [tilestore/src/compact.rs, header](../tilestore/src/compact.rs)
- **Pair indexes** (`wtiles-G`, `rtiles-G`). Way id to tiles and relation id to tiles, per generation; removed by the
  next update's `--prune-pairs`, which is why the update is the one step that cannot be redone.
  → [tilestore/src/ways.rs, header](../tilestore/src/ways.rs);
  [L13 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md)
- **Plan** (`plan.json`). A world's layout: its files and cells with their rects and time zones.
  → [tools/world_cells.py, module docstring](../tools/world_cells.py)
- **Planet cut** (the cut, scut). The store built from a planet file (or a history file at `--at T`) by
  `tilestore scut`, three passes and buckets; it becomes generation 0. → [tilestore/src/main.rs and stream.rs,
  headers](../tilestore/src/main.rs); [the-planet-cut-designed.md](../design/topics/the-planet-cut-designed.md)
- **Planet history file** (`.osh.pbf`). Every version of every object: the source of the cut and of past months. Its
  monthly task is disabled. → [OPERATING.md §6](../OPERATING.md)
- **Prepare** (`world_day.prepare`). Before the store's update: the diff read once, the changed ways' old geometry from
  generation D-1, the node places, the rows of changed keys, the store context at D-1.
  → [tools/stream/world_day.py, module docstring](../tools/stream/world_day.py)
- **Punch**. `tilestore punch`: zeroes the 64 KiB units of pack 0 that no live tile touches, giving space back in a
  sparse file. The loop runs it only under 60 GiB free (`PUNCH_BELOW_GB`). → [tilestore/src/punch.rs, header](../tilestore/src/punch.rs)
- **Rectangle** (rectangle city, ring). Tier 2's unit: merged cover cells inside one plan cell, handed to the engine as
  a city `<cell>-<k>` with a 300 m ring of map data (`RING_M`) read from the store; cities and cells use a 1 km padding
  instead. Not the plan's `rect`, a file's or cell's box. → [tools/stream/world_tier2.py, module docstring](../tools/stream/world_tier2.py);
  [release-1-the-world-day-designed.md, step 3](../design/topics/release-1-the-world-day-designed.md)
- **Reseed**. A new world counted whole from the store at its day (storecut, `count --state`, seed), needed for a new
  SC release, an Overture switch, or before the horizon; the old world's gated days are hard-linked in.
  → [tools/overture_switch.py, module docstring](../tools/overture_switch.py);
  [area-quests-dates.md](../design/topics/area-quests-dates.md)
- **Seed**. A world's starting state: every plan file counted whole with `--dump-state` at one day, sorted into row
  files (world-1101's at 2026-11-01). → [the-world-state-store.md](../design/topics/the-world-state-store.md);
  [release-1-the-world-day-designed.md, step 1](../design/topics/release-1-the-world-day-designed.md)
- **Snapshot (world)** (sense 2). The day's first step: W hard-linked into `DD/before/` (log line `world snapshot`).
  → [tools/stream/planet_store_day.py, `snapshot`](../tools/stream/planet_store_day.py)
- **State row** (REC, WREC, MATCH, DUE, HIDDEN). A 24-byte record per (element, quest): key, lat/lon at 1e-7, quest,
  flags, kind, due; WREC (28 bytes, what `world.bin` holds) adds the place set as a u4. MATCH and DUE are values of
  `kind`: a MATCH row is open now (`flags` has bits per setting and aged, and HIDDEN); a DUE row opens on its date. → [the-stream-its-state.md, "Engine --dump-state"](../design/topics/the-stream-its-state.md);
  [tools/stream/place_counts.py, module docstring](../tools/stream/place_counts.py)
- **Store** (the tile store, CUT`store/`). The planet as z14 tiles, one generation a day; answers "the map data of these
  boxes at D or D-1". Never delete it. → [tools/stream/tiles.py, module docstring](../tools/stream/tiles.py);
  [tools/stream/tilestore.py, module docstring](../tools/stream/tilestore.py)
- **Store context** (`tilestore context`, DayContext). Asked at D-1 and at D for what the cover cannot see in the diff:
  relations holding a changed way, ways a moved node is a vertex of, roads crossing a changed bridge.
  → [tools/stream/store_context.py, module docstring](../tools/stream/store_context.py)
- **storecut**. `world_cells.py storecut`: each plan file's padded box read from the store into `cut/<f>.osm.pbf`, for a
  seed. → [tools/world_cells.py, `storecut`](../tools/world_cells.py)
- **subcmp / why**. The store's daily check: the new generation against a `cut` of the Europe clip, tile by tile, at
  least 2 km inside its polygon. Exit 1 is normal; `onlyClip` stops the run; `why.py` must explain every difference by
  ways the clip lacks. → [tools/stream/tilecheck/subcmp.py, module docstring](../tools/stream/tilecheck/subcmp.py);
  [tools/stream/tilecheck/why.py, module docstring](../tools/stream/tilecheck/why.py)
- **The 64-day horizon** (`AREA_DUE_DAYS`). Area quests on untouched ground are dated only up to seed + 64 days; past
  it they are missed, so a world must reseed before. world-1101's horizon is 2027-01-04 (as of 12-01). The guard that
  refuses to publish past it is branch `horizon-guard` (branch only, not on main).
  → [area-quests-dates.md](../design/topics/area-quests-dates.md);
  [OPERATING.md §4, "The world's 64-day horizon"](../OPERATING.md)
- **Tier 1**. The elements the diff changed, recounted by the engine with the area pass off, for the quests decided by
  the element alone (filter quests and the 12 per-element custom quests); every row of a touched key is replaced.
  → [the-stream-probed-and-the-plan.md, "Tiers"](../design/topics/the-stream-probed-and-the-plan.md)
- **Tier 2** (old, new). The area quests around the changes: rectangles recounted at D-1 on generation D-1 ("old") and
  at D on the newest ("new"), the delta applied; grouped per plan file, `WORLD_T2_WORKERS` engines at a time.
  → [tools/stream/world_day.py, module docstring](../tools/stream/world_day.py);
  [release-1-the-world-day-designed.md, "Tier 2 per plan file"](../design/topics/release-1-the-world-day-designed.md)
- **Tile (store)**. A z14 tile's payload: every node in it, every way crossing it (complete), the kept relations
  touching it. → [tools/stream/tiles.py, module docstring](../tools/stream/tiles.py)
- **The world** (W). The folder `data/world.json` names (as of 12-01, `.scratch/planet/world-1101`): `plan.json`,
  `files/*/world.bin`, `place-sets.json`, `places.json`, `counts/`, `days/`, and `W/world.json` (`clock`, `quests`,
  `applied`, `days`, `placeSets`). Never hard-code its path. → [OPERATING.md, shorthand and §9](../OPERATING.md);
  [L27 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md)
- **World day** (the loop). One day's run of `planet_store_day.py`: snapshot, prepare, `day.pkl`, update, finish, gate,
  loc advance and check, cut, subcmp, why, record, compact, `gate.json`, punch, then the publish.
  → [L12 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md);
  [tools/stream/planet_store_day.py, module docstring](../tools/stream/planet_store_day.py)
- **world-1101**. The first world, seeded 2026-11-01 on Overture 2026-10-21.0. → [data/world.json](../data/world.json)

## Publishing and the site

- **Archive bucket** (`sc-open-quests-archive`). Private R2 backups: city snapshots, grids, facts, gated world days,
  place ids, state checkpoints. Copy-only; replaced versions move to `replaced/`.
  → [tools/archive_backup.py, module docstring](../tools/archive_backup.py)
- **archive-world** (`data/archive-world/`). City-shaped snapshots made from the world's gated days by
  `world_cities.py snapshots`; can be rebuilt; read by `run.py history`. → [DATA-FORMAT.md, "Engine output"](../DATA-FORMAT.md)
- **Change points**. A series stored as `[day, open, aged]`: the values hold from `day` until the next point.
  → [world-places-published-stable-paths.md](../design/topics/world-places-published-stable-paths.md)
- **children/<p[:2]>/<parent>.json**. A parent's children with open and aged on `date` and on `back`: a snapshot, not a
  series. → [world-places-published-stable-paths.md](../design/topics/world-places-published-stable-paths.md)
- **city/, city-parts/, cities.json, city-trends.json, city-quests.json** (on sc-data). The counted cities and their
  parts from the world's counts, since 11-25.
  → [world-places-published-stable-paths.md, "The counted cities"](../design/topics/world-places-published-stable-paths.md)
- **City files** (`config/city-files.json` `until`). `docs/data`'s own city series, frozen at 2026-11-25; later days are
  read from sc-data. `until` can move on, never back.
  → [world-places-published-stable-paths.md, "`docs/data`'s own city files end on a set day"](../design/topics/world-places-published-stable-paths.md)
- **cloud_publish** (site bucket, Workers static assets). `docs/` synced to the R2 bucket `sc-open-quests` (the guard
  and the way back), then `wrangler deploy`. Configs: `wrangler.jsonc` (with the share-preview Worker),
  `wrangler.static.jsonc`, `wrangler.r2.jsonc`. → [tools/cloud_publish.py, module docstring](../tools/cloud_publish.py);
  [cloudflare/README.md](../cloudflare/README.md)
- **Compare view / city picker / coverage map / place page / Map tab**. The site's views; the Map tab (Overture
  outlines as PMTiles) is planned, not built. → [the-city-picker.md](../design/topics/the-city-picker.md);
  [the-coverage-map.md](../design/topics/the-coverage-map.md);
  [the-place-page-one-page-for-a-city-and-each-of-its-parts.md](../design/topics/the-place-page-one-page-for-a-city-and-each-of-its-parts.md);
  [the-map-tab-a-navigation-tool.md](../design/topics/the-map-tab-a-navigation-tool.md)
- **DAY_CAP / MAX_UPLOAD / MAX_DELETE / --full**. Upload guards: 200,000 files a plan without `--full` (a normal day is
  about 60k), 1.5M ever, 2,000 deletes. → [tools/world_publish.py, constants](../tools/world_publish.py);
  [OPERATING.md §4, "The publish failed or published nothing"](../OPERATING.md)
- **docs/data**. Committed site data: `quests.json`, `widget-quests.json`, `cities.json`, `parts/`, `coverage.json`,
  `sc-releases.json`, `quest-releases.json`, and the frozen city files. → [DATA-FORMAT.md, "Series for the site"](../DATA-FORMAT.md)
- **Facts** (`data/facts/`). Every count as Parquet, a whole day a file, for cities and the world; written by
  `tools/facts.py`, backed up. → [tools/facts.py, module docstring](../tools/facts.py);
  [storage-facts-serving-working-state.md](../design/topics/storage-facts-serving-working-state.md)
- **first / back / from / questsFrom** (day numbers). Days are numbers counted from `first`; `back` is `date` minus 28
  days; `from` is the day a place was first counted; `questsFrom` is the day a quest added by a later release starts
  (null before, not 0). → [world-places-published-stable-paths.md](../design/topics/world-places-published-stable-paths.md)
- **Keep-gone / kept** (`--keep-gone`, `--delete-kept`, `keep_ended`). Files no longer built, such as an ended place's,
  stay frozen in the bucket under `bucket.json` `"kept"`; `daily` always keeps them.
  → [tools/world_publish.py](../tools/world_publish.py); [OPERATING.md §4](../OPERATING.md)
- **latest.json**. `schema` 2, `v`, `date`, `first`, `back`, the quests, `scVersion`, `overture`; uploaded last, cached
  5 minutes. → [world-places-published-stable-paths.md](../design/topics/world-places-published-stable-paths.md)
- **local.json / bucket.json / events/<D>.npz** (`.scratch/world-publish/work/`). The hash of every built file, of
  every uploaded file, and the day's changed (place, quest) pairs. Losing `bucket.json` means a full re-upload.
  → [tools/world_publish.py, module docstring](../tools/world_publish.py); [OPERATING.md §9](../OPERATING.md)
- **Only quests the app had then** (`quest-releases.json`). A site switch that hides quests the app did not offer on a
  date. → [only-quests-the-app-had-then.md](../design/topics/only-quests-the-app-had-then.md);
  [DATA-FORMAT.md, "Series for the site"](../DATA-FORMAT.md)
- **place/<id[:2]>/<id>.json**. A place's whole series as change points; append-only, so the page ignores points past
  `latest.json`'s `date`. → [world-places-published-stable-paths.md](../design/topics/world-places-published-stable-paths.md)
- **quests.json / widget-quests.json / config/site-quests.json**. The site's quest list, built by
  `site_quests.py build` from `site-quests.json` (taken at a repin) and the cities' country codes;
  `widget-quests.json` is its 14 KB share for the iPhone widget. → [tools/site_quests.py, module docstring](../tools/site_quests.py)
- **run.py site**. The publish: `world_publish.py daily`, then `docs/` deployed only if `docs/` or `config/` changed
  since `data/site-deployed.json`. Always pushes main; refuses on another branch. → [OPERATING.md §7](../OPERATING.md)
- **sc-data**. The R2 bucket `sc-open-quests-data` at `sc-data.comentality.com`: the world's place files.
  → [tools/world_publish.py, module docstring](../tools/world_publish.py)
- **Schema 1 / schema 2**. The world files' layout: dated folders with `base` and `start` (stopped before any page read
  it) against stable paths (live). → [world-places-published-the-files.md](../design/topics/world-places-published-the-files.md);
  [world-places-published-stable-paths.md](../design/topics/world-places-published-stable-paths.md)
- **Selection / pins / the link**. The reader ticks the quests that count (the app's defaults first), pins up to six
  per-quest charts, and the query string reproduces the view (`base`, `on`, `off`, `pin`).
  → [selection-pins-and-the-link.md](../design/topics/selection-pins-and-the-link.md)
- **Share card**. One site-wide picture, `docs/img/share-card.png`, drawn by `design/project_card.py` and
  `design/render_share_card.py`; `site` redraws it when the world has a day in a later month.
  → [share-previews-a-workers-text-for-every-place.md](../design/topics/share-previews-a-workers-text-for-every-place.md);
  [HANDOFF.md, Next 6](../HANDOFF.md)
- **Share previews**. The Worker (`cloudflare/src/site.js`, `preview.js`) writes the `og:` tags per place link and can
  only add to the page; live since 11-27.
  → [share-previews-a-workers-text-for-every-place.md](../design/topics/share-previews-a-workers-text-for-every-place.md);
  [cloudflare/README.md, "Share previews"](../cloudflare/README.md)
- **v** (token, `?v=`). A hash of the publish; every file but `latest.json` is asked for as `<path>?v=<v>`, so each
  publish is a new cache address. → [world-places-published-stable-paths.md](../design/topics/world-places-published-stable-paths.md)
- **verify / check / crosscheck**. `world_publish` checks: the built files against the counts; the bucket over HTTPS
  against the local files; the world against the city run. → [tools/world_publish.py, module docstring](../tools/world_publish.py)
- **Widgets** (Open Quests, `docs/apps/`). A home-screen widget of a place's counts: a Scriptable script for iPhone,
  Android in progress, a native iPhone app planned. → [docs/apps/open-quests.js, header](../docs/apps/open-quests.js);
  [docs/apps/index.html](../docs/apps/index.html)

## Operations

- **CUT / DD / W**. CUT = `.scratch/planet-cut/` (the store and its markers); DD = `.scratch/planet-day/world-days/<D>/`
  (the open day); W = the live world. → [OPERATING.md, shorthand](../OPERATING.md)
- **Commit charge / MemoryBusy** ("not now"). Windows' commit limit, not free RAM, is what runs out. Short of memory
  for the gate, the run ends with exit 0 and resumes at the gate. → [OPERATING.md §4, "Memory and the commit charge"](../OPERATING.md)
- **Disk rules** (`DAY_NEEDS_GB`, `DISK_FLOOR_GB`). No new day under 115 GiB free (75 + 40); tilestore refuses under
  40 GiB free (exit 101, nothing written). → [OPERATING.md §4, "Disk"](../OPERATING.md)
- **detach.py**. Starts a command fully detached: anything past a session's 2-hour background limit.
  → [OPERATING.md §7](../OPERATING.md)
- **day_metrics** (`watch:` lines). `engines.json` and `steps.json` read off the log; a step at twice its median and over
  300 s gets a `watch:` line. → [tools/stream/day_metrics.py, module docstring](../tools/stream/day_metrics.py)
- **end_orphans** (taking over, `RUNNING.gone-*`). A run that finds a dead RUNNING ends that run's leftovers and takes
  over. → [L3 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md);
  [OPERATING.md §3](../OPERATING.md)
- **gate-beyond-europe / gate-world** (branch only, not on main). Eleven cities outside Europe against a `gate-world`
  clip; merges after the 12-01 switch. → [HANDOFF.md, Now](../HANDOFF.md);
  [checking-counts-against-streetcomplete.md](../design/topics/checking-counts-against-streetcomplete.md)
- **HOLD**. CUT`/HOLD`: no day is taken or resumed; a running day finishes. Written by a reader (`store_lock`), by
  `cutover`, or by a person; each removes only its own. → [OPERATING.md §3](../OPERATING.md)
- **In a gap / beside the loop**. Never build, test, run an engine, or grep or du `.scratch` while a day runs (14:45
  until the publish line). → [OPERATING.md §5](../OPERATING.md)
- **inputs** (`run.py inputs`, 11:15). The Europe clip and the planet diff, the notes dump, the backups,
  `check-release`, then `site`. → [OPERATING.md §1](../OPERATING.md)
- **inputs.lock / pipeline.lock / site-deployed.json**. The pid locks of `inputs` and of `history`/deploy, and the last
  deploy's trees. → [OPERATING.md §8](../OPERATING.md)
- **L1–L30 / H1–H9**. The loop's rules and its hazards; H1–H5 and H7–H9 are fixed in Python and live from 12-01, H6 is
  left for the Rust loop. → [the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md)
- **Oracle check / app check**. `tools/oracle_check.py`: the engine against SC's own classes, per city (PASS, DIFF,
  CLOCK, FAIL). `tools/app_check.py`: the real app in an emulator against the engine on the same box. By hand, not
  scheduled. → [checking-counts-against-streetcomplete.md](../design/topics/checking-counts-against-streetcomplete.md)
- **PAUSE**. CUT`/PAUSE`, set by a person: a running day stops at its next checkpoint, exit 0, no STOPPED, its work
  kept. → [OPERATING.md §3](../OPERATING.md); [tools/stream/day_cache.py, module docstring](../tools/stream/day_cache.py)
- **pins.json** (`~/Code/.osm-data/europe/pins.json`). Europe clips the loop pins ahead of the world's clock and unpins
  once gated. → [OPERATING.md §4, "The inputs are missing"](../OPERATING.md)
- **QoS** (`data/qos.txt`, `SCOQ_QOS` high, default, off). Takes the day's processes off Windows' power throttling; on
  trial, judged on 12-02. → [tools/stream/qos.py, module docstring](../tools/stream/qos.py);
  [HANDOFF.md, Now](../HANDOFF.md)
- **Release 1 / release 2**. Release 1: daily world updates with 30 published days. Release 2: the world's monthly
  backfill. → [HANDOFF.md, preamble](../HANDOFF.md)
- **Resume** (the three clocks). `store.json`, `planet.loc.state` and `W/world.json` decide whether a day resumes its
  finish, resumes its store tail, or stops. → [OPERATING.md §3, "How a day resumes"](../OPERATING.md);
  [L16 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md)
- **RUNNING**. CUT`/RUNNING` (`<iso> <pid>`), created exclusively by the loop as its first act; six other tools read
  it. → [L3 and L6 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md)
- **Rust port** (`rust-world-day`, `SCOQ_RUST_*`; branch only, not on main). The world day's Python steps ported into
  `tilestore` (`ingest`, `rows`, `emptypbf`, `gate`, later `day`), each behind `SCOQ_RUST_*=0`; merged once the whole
  day is in Rust. → [HANDOFF.md, Now](../HANDOFF.md);
  [rust-for-the-world-days-python.md](../design/topics/rust-for-the-world-days-python.md)
- **SCOQ_DAY_CACHE / SCOQ_ROOM_SIZED / SCOQ_HEAP_WAIT_MINUTES / WORLD_T2_WORKERS / WORLD_FILE_POOL**. The loop's
  switches. → [OPERATING.md §8](../OPERATING.md)
- **Spend breaker**. `tools/spend_breaker.py`, hourly: prices R2 from Cloudflare's analytics, warns at $20 and trips at
  $40 (`TRIP_USD`), under the owner's $50 cap; a trip turns off sc-data and publishers refuse to write.
  → [tools/spend_breaker.py, module docstring](../tools/spend_breaker.py)
- **State checkpoint**. The world's 128 row files uploaded to the archive bucket monthly, under HOLD
  (`upload --from-world`); the node and tile stores are never copied.
  → [tools/state_checkpoint.py, module docstring](../tools/state_checkpoint.py); [OPERATING.md §6](../OPERATING.md)
- **STOPPED**. CUT`/STOPPED`, written only by the loop's `stop()`: every run refuses until a person deletes it, once the
  reason is understood. → [OPERATING.md §3](../OPERATING.md);
  [L7 in the world-loop topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md)
- **store_lock** (reader's hold). A reader of the store sets HOLD while it reads.
  → [tools/stream/store_lock.py, module docstring](../tools/stream/store_lock.py)
- **Tasks**. `kk-SCOpenQuests-planetstore` (14:45), `-inputs` (11:15), `-overture` (09:30), `-spend` (hourly);
  `-planet` disabled. Task Scheduler's "last result" is always 0: read the logs. → [OPERATING.md §1](../OPERATING.md)

## Legacy (the city run, retired 2026-11-26)

- **City run** (per-city run). Each region's extract counted per city into `data/archive/` by `run.py update`; retired
  11-26, its code kept until its clean-up. → [design/legacy-city-run.md](../design/legacy-city-run.md)
- **City-run commands** (`run.py update`, `count`, `download`, `backfill`, `planet`, `migrate-archive`;
  `tools/backfill_history.py`). → [design/legacy-city-run.md, "Commands"](../design/legacy-city-run.md)
- **data/archive snapshots**. From the city run, still read by `run.py history` and the facts.
  → [OPERATING.md §9](../OPERATING.md)
- **Extract**. A Geofabrik extract or osm-extracts clip a region was counted from (`.osm.pbf`, dated by its replication
  timestamp). → [DATA-FORMAT.md, "Inputs"](../DATA-FORMAT.md)
- **Monthly / weekly planet job** (`kk-SCOpenQuests-planet`, disabled; `"cadence": "weekly"`). Refreshed the history file
  and re-cut the clips; the loop still waits up to 8 h while it reads "Running". → [OPERATING.md §1](../OPERATING.md);
  [weekly-planet-job.md](../design/topics/weekly-planet-job.md)
- **PART_SERIES_DAYS** (35). The window of a part's series in `docs/data/history/<city>/`. → [run.py, line 784](../run.py)
- **Region** (`config/regions.json`). One engine run: one time zone, its cities, its archive. From the city run, still
  read: the gate's four `europe-*` regions and `run.py history` use it. → [DATA-FORMAT.md, "Inputs"](../DATA-FORMAT.md);
  [OPERATING.md §9](../OPERATING.md)
- **schedule-add.ps1 / schedule-remove.ps1 / schedule-planet-*.ps1**. The retired tasks' registration scripts.
  → [OPERATING.md §1](../OPERATING.md)
- **scheduler.log / WD.quiet / data/cities.paused**. The dead run's log, still read by the loop (deleting it makes every
  run die unless `--no-wait`); a wait that has waited for nothing since 11-27; a pause file kept on the owner's word.
  Keep all three until the clean-up. → [OPERATING.md §4, "Exit 1 with no STOPPED", and §9](../OPERATING.md)
- **Tile grid** (`--grid`, `data/grid/<region>/<date>.json.gz`). Counted quests per z14 tile per quest, for heatmaps,
  written beside city snapshots. → [DATA-FORMAT.md, "Tile grids for heatmaps"](../DATA-FORMAT.md)
