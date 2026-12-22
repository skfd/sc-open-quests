# Recipes

How to do the tasks that cross more than one part of the system. Each recipe gives five things: when you'd do it,
the steps, what to test, what it changes in published output, and what it needs (the big machine, a gap in the
world day, the owner). The words are in [glossary.md](glossary.md) and the parts in [architecture.md](architecture.md).
How to run each test suite is in [testing.md](testing.md); recipes for the site alone are in [site.md](site.md).
As of 2026-12-01.

Three rules hold for every recipe that touches what the world day runs:

- **Never beside a running day.** From 14:45 until the publish line, no builds, no tests, no engine runs, no
  `cargo build`. Work in the gap after the publish, or under HOLD ([OPERATING.md](../OPERATING.md) §5).
- **One change per day**, so a failed gate has one suspect. Swap code between days by OPERATING.md §5's five steps.
- **Nothing the loop runs (the gate included) changes on main without the owner**
  ([design/topics/checking-counts-against-streetcomplete.md](../design/topics/checking-counts-against-streetcomplete.md)).

"The world folder" means the folder `data/world.json` names; it changes at each Overture switch, so don't
hard-code it. D is the day being taken and DD its folder, `.scratch/planet-day/world-days/<D>/` ([glossary.md](glossary.md)).

A recipe marked **partial** or **blocked** has its parts in place, but nobody has run it whole since the city run
retired on 2026-11-26. Read it as a map of the hazards, and ask the owner first.

## 1. Add a counted city (partial)

**When.** Someone asks for a city to get a city page: a series of its own, and a place in the compare view and the
city picker.

**What a city is now.** Every place in the world is counted daily from Overture divisions. A "counted city" is
also counted inside its own OSM boundary as the part `osm-<cityId>`, published as `city/<cityId>.json` and
`city-parts/<cityId>.json` on sc-data
([design/topics/world-places-published-stable-paths.md](../design/topics/world-places-published-stable-paths.md),
"The counted cities"). Those `osm-<cityId>` parts are made only when a world is planned
(`tools/world_cells.py plan --cities`, which `tools/overture_switch.py` calls in `prepare`). So a new city is counted
from the next reseed, not from the next day.

**Steps, as far as they are known:**

1. `python tools/add_city.py <relation> --region <r> --country-codes <codes> --time-zone <tz> --population <n>`
   fetches the boundary from Overpass into `data/boundaries/<relation>.json` and writes the entry into
   `config/cities.json` (its docstring explains the id, `countryCodes` and land area). `--region` is required: a
   Geofabrik extract id, from the retired city run. `--out FILE` puts the entry in another cities file
   (`tools/oracle_check.py --cities FILE` reads one), but the boundary still goes to the tracked
   `data/boundaries/<relation>.json`, so even a trial changes a tracked file.
2. Keep the change on a branch until a reseed counts the city. On main, it breaks the daily publish:
   - `tools/world_publish.py` `build` stops with `cities the world does not count: [...]`;
   - `run.py history` (part of every deploy, and a change under `config/` makes `run.py site` deploy) stops with
     `no day up to <until> has <city>`;
   - a city whose region is `europe-west`, `europe-central`, `europe-east` or `europe-msk` joins the gate. The gate
     then fails on two counts: the world has no `osm-<city>`, and `tools/stream/world_gate.py` requires exactly 32
     cities (`len(want) == 32`).
3. The city must be in `config/cities.json` when the next Overture switch's `prepare` runs, so that the new world
   plans its part. How to land the config commit and the switch together has not been worked out.
4. After the world has counted the city for a day, move `until` in `config/city-files.json` on to that day
   (stable-paths topic: "To add a city, set `until` on"). Then `run.py history` builds its `docs/data` files.
5. Neighbourhoods: recipe 2.

**History back to 2017.** The 147 cities' monthly series came from the retired city run: a planet history file,
`tools/backfill_history.py months`, and for a European city also `tools/clip_polygon.py europe` and a recut of the
Europe clip ([design/legacy-city-run.md](../design/legacy-city-run.md)). The planet history file has to be fetched
first, about 155 GB (OPERATING.md §6, "The planet history file"). The world's own monthly backfill is release 2, parked in
[BACKLOG.md](../BACKLOG.md). A city added today gets no history before the world's first day of counting it.

**Test.** `tests/test_add_city.py`. The engine's `CountriesTest` checks every city's `countryCodes` against SC's
boundaries. `tools/oracle_check.py <city> --cities FILE` runs a whole check on one city.

**Published.** New `city/` and `city-parts/` files on sc-data, a new line in `cities.json` and the city files. The
site deploys because `config/` changed.

**Needs.** A reseed (the monthly switch, on the big machine) and the owner.

## 2. Add or refresh a city's neighbourhoods (partial: stale outside Europe)

**When.** A city is new, or its parts changed in Overture.

**Steps.** `.scratch/overture/.venv/Scripts/python tools/add_parts.py <city>...` (or `--all`; `--dry-run` selects and
reports without writing). It picks the parts from Overture, takes their outlines from OSM in the region's newest
extract (`run.latest_extract`) with osmium in Docker, and drops parts mostly outside the city or covering 90% of
it. It writes `config/parts/<city>.json` and `data/boundaries/parts/<city>/` (its docstring has the five rules).

**The source.** A region's extract is its `extract` key in `config/regions.json`, else its id
(`run.region_extract`). The `europe-*` regions read the Europe clip, which the inputs task fetches daily. The
provinces' and German states' extracts are no longer fetched by this project since the city run retired, so what
the shared store keeps of them grows stale (Ontario is also fetched by another project). BACKLOG.md, "`config/parts`
after the switch": parts were not rebuilt for Overture 11-18.0, and a rebuild needs another extract source once the
regional fetches stop.

**Test.** No test covers `add_parts.py` itself. `tests/test_parts.py` covers the published part names and the
engine's `--parts`; `tests/test_dropped_places.py` the lists it reads. Read its report.

**Published.** A city's `city-parts/<cityId>.json` and its `docs/data/parts/` file. A changed `config/parts`
deploys the site. A part's own series is its Overture place's `place/` file, which this does not touch.

**Needs.** DuckDB (the Overture venv), Docker, an extract that holds the city.

## 3. Port or update a custom quest

**When.** At a repin (recipe 4), `engine/sync-sc.ps1` reports that a pinned file changed. Or a new SC release adds
a custom quest (an `OsmElementQuestType` that is not a filter quest). A filter quest needs no port: the
registry dump carries its filter.

**Which kind of port.** See [engine/README.md](../engine/README.md), "Custom quests" and "Area quests":

- Its `getApplicableElements()` looks at **one element at a time**: a hand port, one object implementing
  `CustomQuest` in `engine/src/main/kotlin/openquests/custom/<Name>.kt`, with the filter strings and
  `isApplicableTo()` copied verbatim. List it in `CUSTOM_QUESTS` (`custom/CustomQuest.kt`).
- It reads the **map data around** the element: generate it with
  `python engine/port_area_quests.py --sc <checkout> <Name>...` into `engine/src/main/kotlin/ported/`. Check that
  it is in `AREA_QUESTS` (`ported/AreaQuests.kt`). Read the generated file once: an enum it splices into a filter
  needs vendoring.
- If the quest has a **fast twin** (`engine/src/main/kotlin/openquests/fast/`, listed in `FAST_TWINS`), redo it as
  "the new port plus its one speed change", with `sourceSha256` from the new pin.

Then pin the upstream file in `engine/PORTED-QUESTS.txt`: `port_area_quests.py` pins generated ports itself, and
`python engine/pin_ports.py --sc <checkout>` re-pins the rest. Every pin it reports as changed must be a file
somebody re-checked. Never change what a port counts to make a number look right: the port follows SC's code,
and nothing else.

**Test.**

- `engine\gradlew.bat installDist` and `engine\gradlew.bat test`. `CustomQuestsTest` fails until the twins'
  hashes agree; `NodeSetTwinsTest` holds the node-set twins against SC's code on random map data.
- `tools/oracle_check.py guelph bremerhaven matsuyama --kind all --gate`: SC's own classes against the engine,
  element for element. `--only Name,Name` narrows it to your quests. It needs an SC checkout built once and
  `:app:writeCheckClasspath` (tools/sc-harness/README.md, "CheckCustomQuests").
- `-Dopenquests.verifyFast=true` (each twin against its port) and `-Dopenquests.matchCache=verify` with a
  whole-region run. Run the second after any change to a port: it finds a `necessary()` that names a filter
  `isApplicable` does not require ([REPIN.md](../REPIN.md) §4).

**Published.** The counts of that quest. If a port changes a quest's support, rebuild `config/site-quests.json`
(`python tools/site_quests.py take <a quests.json>`, then `build`). The world keeps each element's quest rows from
its seed and recounts only what a day touches
([design/topics/the-stream-its-state.md](../design/topics/the-stream-its-state.md)). So a logic change reaches
the other elements only at a reseed. So a change that moves any count is installed only with the monthly reseed
(the Overture switch on the 1st); between reseeds an engine change must move no count
([design/topics/engine-fixes-ride-the-monthly-reseed.md](../design/topics/engine-fixes-ride-the-monthly-reseed.md)).
The loop holds to this: the seed records its engine in the world's `world.json`, and a day is not taken on another
engine unless the change is declared count-neutral (`tools/stream/engine_guard.py`). So an engine change ends in
one of two ways, both in OPERATING.md §5:

- **count-neutral:** prove it equal on real data, install it between days, and declare it in the same HOLD:
  `python tools/stream/engine_guard.py neutral --by <who> --why "<what>" --proof "<data, tool, result>"`, then
  commit `data/engine-neutral.json`. A proven build's identity (`engine_guard.py id --install <its install>`) is
  the same as main's rebuild of the same sources, so the declaration can be written on the branch with `--to`.
- **count-changing:** merge and `installDist` in the gap before `overture_switch.py cutover` on the 1st; the new
  world's seed records the new engine. Nothing is declared.

Every change under `engine/src/main` or to the engine's build files is a new identity, a comment too.

**Needs.** No big machine to build, test and run the oracle on a small city. Installing the engine that the loop
runs is a swap between days (OPERATING.md §5).

## 4. Repin to a new StreetComplete release (partial for the world)

**When.** `python run.py check-release` (run by the 11:15 inputs task) opens the GitHub issue "Repin to
StreetComplete vX.Y".

**Steps.** Follow [REPIN.md](../REPIN.md). In short:

1. Clone the new tag. Run the harness (`tools/sc-harness/README.md`, "Reproduce for a new SC tag") to dump
   `data/quests/v<tag>.json`. Compare names and library versions with the old dump.
2. `engine/sync-sc.ps1 -ScPath <checkout> -Tag v<tag>` updates the vendored source. Fix moved paths and patches,
   and stub UI dependencies under `engine/src/main/kotlin/stubs/`.
3. The ports: recipe 3, for every pin that changed.
4. Build, tests, the oracle.
5. Site assets: `tools/site_quests.py`, `tools/sc_assets.py <checkout>`, `run.py check-release`,
   `tools/sc_first_release.py`.
6. Write it down: `engine/README.md`, a `design/topics/repin-to-streetcomplete-vX-Y.md` with its line in
   DESIGN.md, HANDOFF.md, `tools/sc-harness/README.md`.

Work in a worktree and merge without a data commit on the branch.

**The world.** REPIN.md §6 still describes the city run's recount (`tools/backfill_history.py recount`), which
no longer feeds the site (OPERATING.md §4, "A new StreetComplete release"). For the world:

- `tools/stream/planet_store_day.py` holds `QUESTS = "v64.1.json"`, the seed's quests file. Once a newer
  `data/quests/v*.json` is on main (`run.newest_quests_file()`), the next day stops with
  `the newest quests file is ..., the world's is v64.1.json: a new StreetComplete release means a reseed`.
  So merging the repin stops the loop.
- The only reseed that has been built is `tools/overture_switch.py cutover` (recipe 10). Its count and the gate
  use `run.newest_quests_file()`. No procedure exists yet for a reseed for a new quests file alone, and nothing
  says when to change `QUESTS`. Plan it with the owner, probably together with a monthly switch.

**Test.** `engine\gradlew.bat test` (`CountriesTest` and `CustomQuestsTest` read the new dump; update the file
name in them), `python -m pytest tests` (`tests/test_first_release.py` fails for a quest missing from
`docs/data/quest-releases.json`), the oracle.

**Published.** New quests on the site and in `latest.json`'s `questsFrom` (a quest added after `first` has no
count before its day), new icons and titles in `docs/icons/`, `docs/data/sc-releases.json`.

**Needs.** Half a day. The harness needs JDK 25, the engine JDK 21. Agree the merge with the owner: it stops the
loop until the world is reseeded.

## 5. Investigate a count that looks wrong

**When.** A number on the site, a gate margin or a report looks off. The rule: SC's code decides what a quest is,
so "wrong" means "differs from what the app would show", never "differs from what I expected".

**Steps, from the cheapest:**

1. **Which side moved.** If the gate is involved, `DD/gate/gate.json` has every city's world and clip counts.
   OPERATING.md §4, "The gate fails", lists margins that are known and harmless.
2. **The elements.** Run the engine on an extract of the place with `--dump-matches <tsv> --dump-quests A,B`. You
   get every counted match with its id, version, timestamp, city, position and `agedOnly`
   ([engine/README.md](../engine/README.md), "Build, run, test").
3. **Against SC's own classes.** `tools/oracle_check.py <city> --only <Quest>`. A DIFF writes the elements to
   `<work>/diff.tsv`; a CLOCK verdict means the two sides read age cut-offs in different quarters of the day
   (its docstring explains).
4. **Against the real app.** `tools/app_check.py pull | fetch | engine | compare` diffs the app's stored quests in
   an emulator with the engine on the same box (driving the app:
   [journal/2026-11-28-the-app-on-the-emulator.md](../journal/2026-11-28-the-app-on-the-emulator.md)).
5. **Over time.** `tools/facts.py` writes every gated day as Parquet rows per place and quest under `data/facts/`,
   to query with DuckDB and find the day a count jumped. `tools/world_compare.py` holds the world against the city
   run's snapshots, so it only works for days up to 2026-11-25.

Known differences that are not bugs are in
[design/topics/checking-counts-against-streetcomplete.md](../design/topics/checking-counts-against-streetcomplete.md)
and BACKLOG.md ("The StreetComplete checks' follow-ups"). Write what you find in the journal.

**Test / published.** Nothing changes until you know the cause. A real engine bug then becomes recipe 3.

**Needs.** Steps 2 to 4 need an extract of the place (any small PBF will do), JDK 21, and for the oracle an SC
checkout. Never beside the world day.

## 6. Add a field to the published place files

**When.** The site needs something new on sc-data: a field in `latest.json`, a place file or a children file.

**Steps.**

1. Agree the field with the owner and write it into the schema:
   [design/topics/world-places-published-stable-paths.md](../design/topics/world-places-published-stable-paths.md)
   and [DATA-FORMAT.md](../DATA-FORMAT.md), "World places". Reusers read DATA-FORMAT.md as the contract.
2. Change `tools/world_publish.py`: `place_text`, `children_text` or the `latest` dictionary in `build`.
3. Teach every reader: `docs/app.js` (it rejects a `latest.json` whose `schema` is not 2),
   `cloudflare/src/preview.js` (share previews), `docs/apps/open-quests.js` (the widget), and the fixture
   `tests/fixtures/world/`.
4. Count the files the change rewrites. `upload` plans only changed files, and `DAY_CAP` (200,000) stops a plan
   bigger than a normal day (about 60,000). A field in every place file rewrites about 1.13 million files: `daily`
   refuses it, and it needs `python tools/world_publish.py upload --full`, about $5 in writes under the spend
   breaker (OPERATING.md §4, "The publish failed or published nothing"). A field in `latest.json` alone costs
   nothing.

**Test.** `tests/test_world_publish.py`; `python tools/world_publish.py verify --sample N` rebuilds values from the
files; the site against `tests/fixtures/world/` (`tests/fixtures/world/check_world.py`, needs Playwright); for
previews `node cloudflare/test/parity.mjs`. More in [testing.md](testing.md) and [site.md](site.md).

**Published / needs.** Every file you touch, at the next publish after the merge (`run.py site` runs at the end of
the loop and at 11:15). Merge in a gap; plan a full upload with the owner.

## 7. Change the gate

**When.** The gate's bar, its cities or its input must change. This changes the one check that stops a bad day,
so it is the owner's call.

**What the gate is.** `tools/stream/world_gate.py`: the world's `osm-<city>` counts for the cities of the four
regions in `REGIONS` (`tools/stream/storecheck_cities.py`: `europe-west`, `europe-central`, `europe-east`,
`europe-msk`) against the engine on the Europe clip of the same instant. `BAR = 0.001` (0.1%, over all cities and
in each), and exactly 32 cities. `planet_store_day.py` calls it in `world_gate`. Its verdict is
`DD/gate/gate.json`, copied to the world folder's `days/<D>/gate.json` at the end of the day. That copy is what
makes a day gated for the publish, the facts and the backups.

**Steps.**

- The bar: `BAR`. The city count: the `len(want) == 32` test in `compare`.
- The cities: they are `config/cities.json`'s cities in those regions, so recipe 1's hazards apply. The Europe
  clip's polygon (`config/europe.geojson`, made by `tools/clip_polygon.py europe`) must hold each one, and a changed
  polygon means a recut of the clip.
- Beyond Europe: branch `gate-beyond-europe` (not merged; it merges after the 12-01 switch) adds a second clip
  and 11 cities outside Europe. The plan after the merge: seed its clip, run it report-only for a week, then make
  it gate. Its design topic, on the branch, lists the open decisions. HANDOFF.md has its state.
- Accepting a failed gate for one day is not a code change: OPERATING.md §4, "The gate fails".

**Test.** `tests/test_loop_safety.py`, `tests/test_loop_rules.py`, `tests/test_world_day.py`. By hand, in a gap:
`python tools/stream/world_gate.py <world folder> <D>` (four engines, about 27 GB at its peak).

**Published.** Nothing directly. A gate that fails stops the run, and nothing is published past it.

**Needs.** The big machine for a real run, a gap, the owner.

## 8. Add or change a step of the world day

**When.** The day needs a new step, or a step's code changes.

**Where things are.** `tools/stream/planet_store_day.py` `one_day` takes a day: the checks, the snapshot,
`world_day.prepare`, the store's update, `world_day.finish`, the gate, `store_tail`. Every step runs through
`guarded` (any exception) or `run` (a child process's non-zero exit), and either writes STOPPED. `tools/stream/day_cache.py` keeps a step's output across a stop
(`done`, `mark`: a `done.json` written last), and `check_pause` is a PAUSE checkpoint.

**Steps.**

1. Read the rules L1 to L30 in
   [design/topics/the-world-loop-in-rust-what-it-must-keep.md](../design/topics/the-world-loop-in-rust-what-it-must-keep.md),
   and [design/topics/the-world-day-resumable.md](../design/topics/the-world-day-resumable.md). The ones a new
   step most often breaks:
   - Every failure is a stop (L7), and `STOPPED:` appears in the log only for a real stop (L8).
   - The store's update cannot be redone (L13). Anything `finish` needs from D-1 is asked before it.
   - `gate.json` in the world folder's `days/<D>` is written last (L14). Nothing after it may fail the day.
   - The world's writes are replayed in a fixed order, never kept (L15, L17).
   - Output kept across a stop needs a `done.json` written last, with a `clock` and `needs` (L18).
   - A PAUSE checkpoint goes before work, never in the middle of it (L10).
   - Running engines are never killed (L22).
   - The log lines `tools/stream/day_metrics.py` parses are an interface (L28).
2. Add a test that pins the rule your step touches, in `tests/test_loop_rules.py`, `test_loop_hazards.py`,
   `test_loop_safety.py` or `test_day_cache.py`.
3. Swap it in between days (OPERATING.md §5): HOLD, wait for the publish line, merge, the tests of the touched
   files, delete HOLD, start the task. Then check the next gate and `python tools/stream/day_metrics.py report`.

The loop's workers re-import `world_tier2.py` and `notes_day.py` from disk, so an edit on main reaches a running
day: edit in a worktree. Branch `rust-world-day` is porting the loop to Rust (merged only once the whole day is in
Rust, owner 11-28), so a Python change made now must be made there too (HANDOFF.md).

**Test.** The four loop test files above, `tests/test_planet_world_day.py`, `tests/test_world_day.py`, then the
whole suite (`python -m pytest tests`).

**Published.** Nothing directly, unless the step changes counts. The gate checks that.

**Needs.** A gap and the owner for the swap; the big machine for a real day.

## 9. Change tilestore

**When.** The tile store's code (`tilestore/`, Rust) changes: a fix, a speed-up, a new command.

**Steps.**

1. Change the code. `tilestore/src/main.rs` lists every command and what it does.
2. `cargo test` and `cargo build --release` in `tilestore/`, in a gap. The binary is
   `tilestore/target/release/tilestore.exe`.
3. At its start the loop copies that binary to its own copy (`EXE` in `planet_store_day.py`), so a rebuild never
   touches a running day. The next run picks up the new binary.
4. The swap: keep the old exe, put the new one in place, between days (OPERATING.md §5). To undo, copy the old one
   back.

Keep the disk floor: tilestore refuses to write under 40 GiB free (`FLOOR` in `tilestore/src/nodefile.rs`; the
loop sees exit 101 and "under the disk floor: nothing written"). `TILESTORE_TEST_FLOOR_GIB` sets another floor for
a test.

Branch `rust-world-day` holds sixteen more steps in tilestore. Each sits behind a `SCOQ_RUST_*=0` switch with a
Python fallback. Coordinate with it before you change the same files.

**Test.** `cargo test` in `tilestore/`. `tests/test_tilestore_update.py` holds the Rust store against the Python
one, tile for tile (it skips when the exe is not built). `tools/stream/tilecheck/storecmp.py` compares two stores.

**Published.** Nothing, if the store's content is unchanged. The gate would show any change.

**Needs.** Rust. Small stores for tests fit any machine; a real planet day needs the big one.

## 10. Take a new Overture release

**When.** Monthly. Overture publishes a release, and on the 1st the world switches to it.

This is the operator's job and runs mostly by itself. The 09:30 `tools/overture_release.py watch` prepares each
release into a staged registry. An AI judge decides the unclear rows, and the operator sees only the exceptions.
On the 1st, after the loop's publish, `tools/overture_switch.py prepare | cutover | adopt | status <R>` reseeds the
world. The procedure is in OPERATING.md §6, "Overture release, monthly", and in both tools' docstrings, abort rule
included.

For contributors: a change to either tool is a change to the reseed, the one step that replaces the live world.
Test it with `tests/test_overture_release.py` and `tests/test_overture_switch.py`. The first cutover on real data
is 12-01.

**Needs.** The big machine, about 4.5 h under HOLD, the owner.

## 11. Write down a decision, or update the docs

**When.** After each meaningful step, and whenever a decision is settled.

**Steps** (the project's [CLAUDE.md](../CLAUDE.md)):

- **HANDOFF.md** holds only what is live. Edit its Now and Next in place, each item dated "as of", and commit as
  `Handoff: ...`. Never append a dated section.
- **The story** (findings, measurements, the owner's words with the time) goes to the journal in the same
  commit: `journal/<today>-<slug>.md`, or the topic's existing file. The journal is append-only.
- **A settled decision** gets its own file in `design/topics/`, and a new one gets a line in DESIGN.md's index
  (`- <Heading> (<date>) → [design/topics/<file>.md](...)`). Code comments cite `DESIGN.md, "<heading>"` and
  `HANDOFF, "<phrase>"`; the second resolves with `grep -rn '<phrase>' journal/`.
- **A parked idea** goes to BACKLOG.md, one short entry.
- **Never under `docs/`**: that folder is the published site, and a change there makes `run.py site` deploy.
- Mark unfinished checks ("tests still running; rerun if restarted"). Text files are LF.
- At the end of a session, compact: whatever is finished leaves HANDOFF.md.

**Needs.** Nothing.

## 12. Run a part without the big machine

What works on an ordinary computer, and what doesn't. Assume a Windows one: tilestore builds only on Windows (it
calls `GetDiskFreeSpaceExW` in `nodefile.rs` and `DeviceIoControl` in `punch.rs`), the tools start the engine through
its `.bat` launcher, and `engine/build.gradle.kts` defaults to the owner's paths (`osmData` is
`C:/Users/kk/Code/.osm-data`; pass `-PosmData=`, `-Ppbf=` or `-PscBoundaries=` to point elsewhere).

| Part | Without the big machine | How |
|---|---|---|
| The site | yes | Serve the repo root (`python -m http.server`) and open `/docs/?data=../tests/fixtures/data`; world pages with `?world=../tests/fixtures/world/`. `python tests/fixtures/make_site_fixture.py` remakes the city fixture. [site.md](site.md) |
| Python tests | yes, mostly | `python -m pytest tests` with the packages in `requirements.txt`. Tests that need the built tilestore skip without it, and a few need Windows. |
| Engine tests | yes | `engine\gradlew.bat test` on JDK 21. The test JVM's heap is capped at 24 GB (`maxHeapSize`). The tests write their own tiny PBFs (`TestPbf.kt`); `SnapshotReproductionTest` and `TorontoRegressionTest` skip when the shared store's extract is missing. |
| The engine on real data | yes, on a small extract | `count --pbf <file> --quests data/quests/v64.1.json --cities <file> --out <dir>` ([engine/README.md](../engine/README.md)). The cities file has `config/cities.json`'s shape; `tools/add_city.py --out` writes one, but it also writes the boundary into the tracked `data/boundaries/`. A Geofabrik city or small-region extract is enough. |
| The oracle | yes | `tools/oracle_check.py <city> --pbf <file>`, with an SC checkout built once (JDK 25). |
| The app check | yes | An Android emulator with SC's debug build; `tools/app_check.py`. |
| tilestore | on Windows, on a clip | `cargo build --release`, `cargo test`; `tilestore cut` of a small PBF makes a store. It does not build elsewhere. |
| The registry dump | yes | An SC checkout and the harness (`tools/sc-harness/README.md`). |
| A world day, the gate, the publish | no | They need the planet tile store (`.scratch/planet-cut/store/`), the node file, the shared store `~/Code/.osm-data`, a commit charge of about 110 GB and 115 GiB of free disk ([OPERATING.md](../OPERATING.md) §4, "Memory and the commit charge" and "Disk"). The publish also needs the Cloudflare token. |

The project never downloads an extract itself. On the big machine, extracts come from `~/Code/.osm-data`, which
only osm-extracts writes. On your own machine, any PBF you pass with `--pbf` will do.
