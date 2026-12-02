# Documentation as a project (2026-12-01)

The owner asked (12:19): "we probably have some docs in the project but i want to have a look at it as technical
writers. we want to design the documentation as project and build it. lets discuss".

## The survey (12:20)

Who reads what today:

- Site visitors: `docs/index.html`, `apps/`, `privacy/`, `terms/`. The footer's "How it's counted" and "Data format"
  go to GitHub. The best method text for them is the unpublished draft `blog/how-streetcomplete-quests-age.md`.
- Data reusers: `DATA-FORMAT.md` (28 KB). It describes the files the frozen city run and `run.py history` still
  write next to the world's place files, so its "legacy" sections are not dead text: they describe files that are
  still published.
- Contributors: one line in README; `engine/README.md` (39 KB) is the real reference.
- The operator: README "Usage" and "Scheduling", HANDOFF's task lines, `REPIN.md`, `HARDWARE.md`,
  `cloudflare/README.md`, `design/topics/the-world-day-resumable.md` (PAUSE, HOLD), the `tools/overture_*.py`
  docstrings.
- Cold agent sessions: CLAUDE.md, HANDOFF, DESIGN.md's 96 topics, journal. Settled, left alone.

Gaps named: README serves five readers at once; no method page for visitors; design topics are decision records,
not the current state (22 say something was superseded); hand-typed figures ("3,317 of 3,317", "147 cities",
"67 of 192") drift.

## The owner's choices (12:25, 12:30)

- First reader: **the operator** (over site visitors, data reusers, contributors).
- Where reader docs live: **repo Markdown only**, nothing new on the site. (The build question, hand-written HTML vs
  a generator, was skipped: moot without site pages.)
- Legacy city-run text: **moved byte for byte into one file**, one link from README.
- The scheduled-task table **moves from HANDOFF into OPERATING.md**; HANDOFF names a task only when something about
  it is live.
- The "when it goes wrong" entries are **mined from the journal** by read-only agents.
- **Do it now, commit as it goes** (Markdown only, safe beside the 14:45 world day).

## Step 1: the legacy move (12:40)

README's legacy paragraph, the 40 GB setup line, the legacy command block with its paragraph and the retired
`schedule-*.ps1` sentence went byte for byte to `design/legacy-city-run.md`. DATA-FORMAT.md was left as it is, for
the reason above; it belongs to the data reusers' pass.

## Step 2: OPERATING.md (13:30)

Three read-only agents mined the sources in parallel: the journal's storage and Overture entries (11-16 to 11-26), the
world loop's entries (11-23 to 11-30, plus HANDOFF), and the code (`run.py`, the loop, the gate, the publishers,
the `.ps1` scripts) for tasks, commands, markers, paths, log lines and exit codes. About 60 incidents and procedures
came back; OPERATING.md keeps the ones that still apply, symptom first, and names the world by `data/world.json`
because tonight's switch replaces world-1101.

Checked against the code before writing, because they contradict HANDOFF or the README:

- `world_day.quiet()` returns at once since 11-27, so `data/cities.paused` guards only the legacy `backfill_history`.
- The loop reads `logs/scheduler.log` (`daily_run_going`) with no existence check: deleting it kills every run before
  RUNNING unless `--no-wait`.
- `site_due` deploys only when `docs/` or `config/` changed; a new day goes to sc-data alone.
- `-Dopenquests.areaIndex` and `-Dopenquests.relationCache` are both read in `engine/.../AreaPass.kt`.
- One agent's claim that HANDOFF's "L1-L7" was wrong did not hold: L1-L7 are the rules the H fixes uphold.

Found along the way: only the inputs task can be rebuilt from the repo; planetstore, overture and spend live only in
Task Scheduler (exports in `~/Code/.task-backups`). `OSM_DATA_DIR` and `JAVA_HOME` do not steer the world day.
`config/regions.json`, `data/cities/` and `data/archive/` look legacy but are read by the gate and by `site`.
OPERATING.md §10 lists the stale text elsewhere, left for the owner to see before it is fixed.

HANDOFF's task lines now point to OPERATING.md, keeping only what is live.

## Step 3: the fact check (13:45)

- Task Scheduler, read with `Get-ScheduledTask`: planetstore 14:45 (no arguments, PT12H), inputs 11:15 (PT3H), overture
  09:30 with plain `python`, not the venv's (PT6H), spend hourly (PT10M), planet disabled, d1window already gone. The
  table and HANDOFF corrected to match.
- `relationCache` and `areaIndex` both read in `AreaPass.kt`; both undo binaries exist; the right one for the 11-26
  `points` fix is `.scratch/perf-review/tilestore-before-points-fix.exe`.
- A passing `DD/gate/gate.json` still makes the loop skip the gate (`planet_store_day.py`, `one_day`); OPERATING.md
  now says accepting a failed gate is the owner's call.
- The healthy-day block now uses 11-29's real facts, ended and publish lines (publish 728 s) from the live log.
- Every flag in OPERATING.md §7 exists in its tool's argparse.
- Dropped from OPERATING.md: the `scut` exit-101 clean-up (recut advice, not a daily step).
- HANDOFF Next 3 now says to update OPERATING.md's world-1101 lines after `adopt`.

Not checked: the failure entries' steps were not rehearsed (none can be without a failure); PAUSE through the real task
is still untested, as the design topic says.

## Contributors next (about 13:55)

The owner (13:50): "contributors. and i want it comprehansive. i heard there data flows, data structure, architecture
docs... it not a complete list i qant yoy guidenense on the scope please".

Proposed: CONTRIBUTING, architecture, data flows, data structures, glossary, code map, component guides, recipes, a
testing guide, and optionally a "keeping it true" set. Owner's choices: write for **both, layered** (outside contributor
at the door, a maintainer underneath); in scope **glossary + code map, component guides, recipes + testing guide**
(the "keeping it true" set left out); diagrams in **Mermaid**. Settled in
design/topics/documentation-for-contributors.md.

## The contributor build (from about 14:10)

The owner chose "start now". The architecture skeleton (`contributing/architecture.md`) first, then a glossary agent
(`contributing/glossary.md`, about 170 terms, sources linked), then eight agents in parallel, one file each:
`contributing/{data-flows,data-structures,code-map,testing,site,recipes}.md`, `tilestore/README.md`,
`tools/stream/README.md`. Spot-checked from the data: 193 quest types at v64.1 (140 filter, 52 custom, 1 note), the
gate's `BAR = 0.001`, `AREA_DUE_DAYS` 64 in `AreaPass.kt`.

Stale or contradicting text the glossary agent found, for the fix-up pass (newer source first):

1. Counted cities on world data: the 11-19 topic says never published from the world; stable-paths "The counted
   cities" (11-25) supersedes it (`osm-<city>`, `city/` files).
2. Place id: `add_parts.py`'s docstring says "first 12 hex digits of the GERS id"; `place_ids.py` and DATA-FORMAT.md:
   12 hex of a random GUID (`rename_places.py` converted the old ones).
3. `cloudflare/README.md` says `run.py update` publishes; it is `run.py site`.
4. `run.py site`'s help says a new gated day deploys the site; `site_due` deploys only on a `docs/`/`config/` change.
5. The loop's docstring says `WD.quiet` waits; it has not since 11-27.
6. engine/README's status line says 48 Ontario and 4 German cities; `config/cities.json` has 147.
7. Facts path: the 11-21 topic's `facts/source=world/date=...parquet` vs `tools/facts.py`'s
   `data/facts/{counts,places}/source=<S>/date=<D>/data.parquet`.
8. World place files: schema 1 (11-19) vs schema 2 (11-21, live).
9. Place boundaries: the 10-24 decision (OSM geometry) vs the owner's 11-06 choice (Overture's, where from OSM).
10. Spend cap: "$50 a month at most" by name; the breaker trips at $40 on purpose.
11. Node file size: 107 GiB (11-14 topic) vs about 115 GB (`locfile.rs`).
12. Note quest filter: DATA-FORMAT.md has only `#surveyme`; engine/README adds `#surveyneeded` since v64.1.
13. Four tools' docstrings hard-code `world-1101`; REPIN.md §6 describes only the city run's recount.

## The contributor docs written (13:40)

Committed: `CONTRIBUTING.md`; `contributing/{architecture,glossary,data-flows,data-structures,code-map,testing,site,recipes}.md`;
`tilestore/README.md`; `tools/stream/README.md`; the engine README's status line. Every relative link and anchor in
them resolves (a stdlib check). Not checked: whether the Mermaid diagrams render. A headless parse with mermaid from a
CDN was refused by the session's permission check; look at them on GitHub after the push.

Corrected on the way, each checked against the code:

- OPERATING.md: `loc advance` has no disk floor (only `update`, `compact`, `loc build`); exit 101 is Rust's code for
  any panic. `JAVA_HOME` does steer the day's tier 1, tier 2 and notes engines; only the gate and the switch force the
  jbr. Mid-day re-imports are wider than two modules.
- README: tests run with `python -m pytest` (eight test files are plain pytest functions `unittest` does not find);
  Python 3.14 with `requirements.txt`, not "3.11+, standard library only".
- architecture.md rule 7: few dependencies, all in `requirements.txt`, not "standard library only".
- glossary: WREC is 28 bytes; MATCH and DUE are values of `kind`.

Found in the code, not changed (for the owner; none is urgent today):

1. `notes_day.note_quests`, `stream.engine` and `notes_check.py` pick the quests file with a text sort of `v*.json`; the
   loop and the gate use `run.newest_quests_file` (by version). A `v64.10` beside `v64.9` would split them.
2. Adding a city to `config/cities.json` before a reseed counts it breaks `world_publish build` ("cities the world
   does not count"), `run.py history` ("no day up to ... has <city>"), and for a `europe-*` city the gate
   (`len(want) == 32`). `osm-<city>` parts are made only at `world_cells.py plan`, inside `overture_switch prepare`.
3. Two engine tests skip by default: `-PscBoundaries` in `engine/build.gradle.kts` points at `%TEMP%/sc-v64.1`, which
   moved to `AppData/Local/sc-oracle/sc-v64.1`.
4. The comment beside `DISK_FLOOR_GB` in `planet_store_day.py` says `loc advance` refuses under the floor; it does not.
5. `overture_switch.py adopt` prints "Commit data/place-ids", a folder that is not tracked.
6. DATA-FORMAT.md says the widgets read `cities.json`, `quests.json`, `parts/`; `open-quests.js` reads
   `widget-quests.json` and sc-data. The stable-paths topic says unbuilt files are deleted; `daily` keeps them.
7. `W/world.json`'s `scVersion` (rule L27) is written by nothing; the publish falls back to `docs/data/quests.json`.
8. `tools/clip_notes.py` is live (the world day runs it), though it looks like the city run's.

## The newcomer review and its fixes (about 15:10)

A read-only agent read the docs as two newcomers (an outside contributor on a laptop; a maintainer taking over).
Main findings: too much reading before the useful part; nothing said what runs off Windows; the engine example wrote
into `docs/data`; unittest in six places against pytest in three; 39 vs 40 area quests; `loc advance`'s floor stated
two ways; the widget's source stated two ways; HARDWARE.md cited as "the machine" and for numbers it lacks; no setup
or recovery path for a maintainer; no answer to how a count-changing engine fix reaches the published numbers.

Fixed (lead: CONTRIBUTING, engine README, OPERATING; one agent: the guides; one agent: the glossary): a reading path
per reader; "what runs where"; the engine example writes to `.scratch/engine-try`; `python -m pytest tests`
everywhere; 40 area quests; the widget's source is `sc-open-quests-widget`; OPERATING §11 "Prerequisites of the
machine"; the glossary gained 30 entries (owner/operator, the publish line, the three clocks, store tail, osm-extracts
the tool, and six more words with several meanings) and its long entries were trimmed to links (59 KB).

Left for the owner: how a count-changing engine fix ships (the world keeps rows from its seed's engine while the gate
runs the new one); the whole rebuild-from-nothing sequence (never run as one procedure); whether to add a
`pytest.ini` with `testpaths = tests`; the remaining duplication between the docs.

## The owner's answers (about 15:25)

The owner: "1. tell me more 2. leave it 3. sure". The rebuild-from-nothing sequence stays unwritten (OPERATING §11 says
so). `pytest.ini` added with `testpaths = tests`; collection not run beside the loop (12-01's day was running).

## How an engine fix ships: decided (about 15:35)

Explained to the owner: the world carries each untouched row from its seed's engine; a count-changing fix installed
mid-world makes a blend that drifts as mappers edit; the gate (today's engine from scratch on the Europe clip) stops a
big fix and lets a small one pass unnoticed; nothing records the seed's engine. Options: ride the monthly reseed, a
reseed on demand, recount the affected quests, accept the blend. The owner chose **"Ride the monthly reseed"**.
Written to design/topics/engine-fixes-ride-the-monthly-reseed.md; CONTRIBUTING and recipes §3 say so. The guard (the
seed's engine in `W/world.json`, the loop refusing a changed engine unless declared count-neutral) is to build after
the switch, not today: it touches the running loop and tonight's cutover path.

## Done for now (about 15:45)

The owner: "i dont think we need docs for those right now" (data reusers, site visitors). Parked in BACKLOG. The
docs project stops at the operator and contributor sets; HANDOFF keeps only what is live (read the docs, the Mermaid
look, the pytest collection check) and Next 11, the engine guard.

The owner, about 15:50: "record that we would like to at some point publish our stuff as a dataset for researches and
other developers". Parked in BACKLOG beside the data reusers' docs, which it would bring with it.
