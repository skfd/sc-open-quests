# sc-open-quests

[![Open StreetComplete quests around the world: the month's total and the six largest quest types](docs/img/share-card.png)](https://street-complete-statistics.comentality.com)

**Start here.** [StreetComplete statistics](https://street-complete-statistics.comentality.com) counts the open
[StreetComplete](https://streetcomplete.app/) (SC) quests in every place in the world, by quest type, every day
since 2026-11-01, and in 147 cities with a longer history (monthly back to 2017). Each number is what an SC user
standing in that place would see with the app's default settings.

- **How it counts:** with SC's own element filters and quest code, vendored and pinned to one app version
  ([engine/SC-VERSION.txt](engine/SC-VERSION.txt), with the few patches it lists), never hand-written queries.
  Checked against the real app in an Android emulator on the same map area: 3,317 of 3,317 quests equal
  (`tools/app_check.py`).
- **Where to look:** [engine/](engine/) (the counter, Kotlin on the JVM, running SC's code),
  [tools/stream/](tools/stream/) (the daily world day), [tilestore/](tilestore/) (the planet tile store, Rust),
  [docs/](docs/) (the site, no build step) and [DATA-FORMAT.md](DATA-FORMAT.md) (the published JSON).
- **Contributing:** the full pipeline needs a large machine and a local OSM planet store, so most contributions are
  to the site and the quest logic: [CONTRIBUTING.md](CONTRIBUTING.md), then the guides in
  [contributing/](contributing/architecture.md).

This project is **read-only**: it never edits OpenStreetMap.

## How it works

1. **Quest definitions come from the app's own build.** `tools/sc-harness` dumps every quest's resolved
   element filter from StreetComplete into `data/quests/v<SC>.json`. Nothing is hand-written.
2. **The world day** (`tools/stream/planet_store_day.py`, daily) moves a local planet tile store forward by each
   day's OSM diff (`tilestore update`, Rust), then counts every place at that day with the engine (`engine/`,
   SC's own filter and quest code) and the day's notes (`tools/stream/world_day.py`). The places are Overture
   Maps divisions whose outline comes from an OSM relation or way, plus the 147 cities in `config/cities.json`.
3. **The gate** (`tools/stream/world_gate.py`) holds each day against the engine run on a Europe extract of the
   same day for 32 European cities (0.1% bar); a day that misses it stops the run.
4. **`run.py site`**, the run's last step, publishes the gated days: the place files to the data host
   (`sc-data.comentality.com`, `tools/world_publish.py`), then the site from `docs/`, deployed to Cloudflare only
   when `docs/` or `config/` changed.
5. **The site** (`docs/index.html`, no build step) reads that JSON.

Every quest the app offers is counted. Quests the app doesn't offer in a place's country are listed on the
page, greyed, under the reason.
Quests that reopen only because a check date aged ("needs resurvey") are counted apart from ones that
still need mapping. See [DESIGN.md](DESIGN.md) for the method and [DATA-FORMAT.md](DATA-FORMAT.md) for
the JSON.

The per-city run that counted the cities until 2026-11-26 is retired; its commands and notes are in
[design/legacy-city-run.md](design/legacy-city-run.md). The city files in `docs/data` end on 2026-11-25
(`config/city-files.json`).

## Setup

- Python 3.14 with `requirements.txt` (`python -m pip install -r requirements.txt`; no venv). `run.py` itself needs
  only the standard library; the world day, the publish and the facts need the listed packages. The Overture tools run
  in `.scratch/overture/.venv` (DuckDB).
- JDK 21 for the engine. `run.py` uses Android Studio's bundled JBR
  (`C:\Program Files\Android\Android Studio\jbr`) when it exists, otherwise your `JAVA_HOME`.
  `count` builds the engine (`engine\gradlew.bat installDist`) when it is missing or older than its
  sources.
- The world day: Rust (`cargo build --release` in `tilestore/`), Docker for osmium (osm-extracts, some tools), the
  planet tile store under `.scratch/`, and a machine like the ones in [HARDWARE.md](HARDWARE.md).
- Extracts come from the shared store `~/Code/.osm-data`, managed by `~/Code/osm-extracts`
  (override with `OSM_DATA_DIR` / `OSM_EXTRACTS_TOOL`). This project never downloads a PBF itself.

## Usage

Running, watching, stopping and repairing the daily world count: [OPERATING.md](OPERATING.md). The main commands;
`site` (and the two that end with it) commits, pushes and deploys:

```bash
python tools/stream/planet_store_day.py   # the world day: every day the store lacks, gated, then run.py site
python run.py inputs     # the world's daily inputs (Europe clip, planet diff, notes dump), then site
python run.py site       # publish the gated days the readers lack: place files, then the site if docs/ changed
python run.py history    # docs/data/history/<city>.json, cities.json, compare/<quest>.json (site runs it),
                         # the city files up to config/city-files.json's day
python run.py check-release   # open the repin issue if StreetComplete has a newer stable release
```

Tests: `python -m pytest` (eight test files are plain pytest functions that `python -m unittest` does not find;
[contributing/testing.md](contributing/testing.md)).

To preview the site, serve the repo root (`python -m http.server`) and open `/docs/`. Before the
engine has published `docs/data/`, point it at the fixture:
`/docs/?data=../tests/fixtures/data` (regenerate with `python tests/fixtures/make_site_fixture.py`).

![The site rendered from the fixture](tests/fixtures/screenshot.png)

## Scheduling (Windows)

A daily Task Scheduler job counts the world and publishes (`tools/stream/planet_store_day.py`, then `run.py site`;
`logs\planet-store.log`, `logs\site.log`); smaller daily jobs fetch the inputs and watch for Overture releases. The
task names, times and logs are in [OPERATING.md](OPERATING.md), "The daily picture"; what each is doing today is in
[HANDOFF.md](HANDOFF.md). `schedule-inputs-add.ps1` registers the
inputs job (run it as Administrator); `schedule-add.ps1`/`schedule-remove.ps1` belong to the retired city run
([design/legacy-city-run.md](design/legacy-city-run.md)).

## Goals: the original brief

The original brief (2026-10-11), verbatim. Corrected the same day: StreetComplete statistics do exist elsewhere
(starsep/StreetCompleteStats, see PRIOR-ART.md), and Toronto is admin_level 6. The project has since grown from
Toronto to Canada, three German city-states and the world (journal/2026-10-11-the-brief.md and later entries).

### Goal
Build a public website that graphs **open StreetComplete quests per city over time, broken down by quest type**. As far as we know, nothing like it exists. jmizv's sc-quest-stats on Codeberg is a static, single-city Markdown snapshot. Pilot city: **Toronto**.

### What the site should answer
- How many quests of each type are open in city X right now?
- How has that changed over time? Which types are being solved, which are piling up?
- How do cities compare, normalized so size doesn't dominate?
- Where in the city is a given quest type concentrated? (stretch goal: map/heatmap)

### High-level goals
1. **Reuse StreetComplete's own quest definitions.** Don't hand-write Overpass queries. Most quest types declare an element filter string in their Kotlin source (`streetcomplete/StreetComplete`, `quests/**`). Extract and parse those so the tool stays in sync with app releases. Pin the app version used for each data run.
2. **Be honest about coverage.** Some quests aren't pure tag filters: resurvey intervals based on `check_date` age, country-specific enablement, geometry or nearby-feature checks. Classify each quest type as *supported*, *approximated* or *unsupported*, and show that classification on the site.
3. **Daily snapshot pipeline.** Pull a regional extract (Geofabrik Ontario to start), evaluate the filters, count per city boundary (`admin_level=8` or equivalent) per quest type, and append to a time-series store. The pipeline must be idempotent and cheap enough to run on a schedule.
4. **Normalize.** Store raw counts plus denominators (km of road, element counts) so cities can be compared fairly.
5. **Separate the "aging" signal from the "mapping" signal.** Resurvey quests reopen without any edit. Track them separately so the graphs don't mislead.
6. **Simple static frontend.** Charts per city and per quest type, with a city selector and a quest-type filter. Static hosting is preferred: generate JSON and serve from GitHub Pages or similar.
7. **Designed to scale out.** Adding a city or region should be configuration, not code.

### Non-goals (for now)
- Counting *solved* quests from changesets (possible later via the `StreetComplete:quest_type` changeset tag)
- Per-user stats or leaderboards
- Real-time updates

## Licence and attribution

- Code: [GPL-3.0](LICENSE), built on the quest code of
  [StreetComplete](https://github.com/streetcomplete/StreetComplete) (© Tobias Zwick and contributors, GPL-3.0).
  The engine links StreetComplete's source, so the whole project is GPL-3.0.
- Published counts (`docs/data`, the place files): ODbL 1.0, as the data they are made from. The site's
  privacy and terms pages are `docs/privacy/` and `docs/terms/`.
- Data: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL; place names from
  [Overture Maps](https://docs.overturemaps.org/attribution/) divisions, © Overture Maps Foundation, ODbL.
  Extracts before November 2026 by [Geofabrik](https://download.geofabrik.de/).
- Boundaries: a world place's outline is its Overture division area, used only where that area comes from an
  OpenStreetMap relation or way; a counted city's is the OpenStreetMap relation listed in `config/cities.json`.
- Icons: quest icons are StreetComplete's, © Tobias Zwick and contributors, mostly under CC-BY-SA 4.0; the app
  icon is from elegantthemes under GPL 2.0; [authors.txt](docs/icons/authors.txt) (on the site `icons/authors.txt`)
  gives each file's author and licence. The PNG versions are drawn from SC's SVGs, otherwise unchanged.
- Titles: quest titles are the app's own English strings, © Tobias Zwick and contributors, GPL-3.0.
- Feature presets (`engine/src/main/resources/sc/osmfeatures/`): from
  [id-tagging-schema](https://github.com/openstreetmap/id-tagging-schema), ISC
  ([its licence](engine/src/main/resources/sc/osmfeatures/LICENSE)), by way of StreetComplete.
- Country rules (`engine/src/main/resources/sc/country_metadata/`) and country boundaries
  (`engine/src/main/resources/sc/boundaries.ser`): StreetComplete's, GPL-3.0; the boundaries are built from
  OpenStreetMap, ODbL.
