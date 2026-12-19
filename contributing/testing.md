# Testing

What tests there are, what each suite holds the code to, how to run them, and what to run before a change to each
part. For the parts and their names, see [architecture.md](architecture.md); for the words, [glossary.md](glossary.md).
As of 2026-12-01.

## The one rule first

**Never test beside a running day.** The world day runs from 14:45 until its publish line (usually done between 16:44
and 17:11). In that window: no test suite, no Gradle, no `cargo`, no engine run, and no `grep`, `du` or `find` across
`.scratch` or `~/Code`. Work in the gap after the publish, or under a `HOLD` you wrote yourself. Why (tests take the
commit charge the day's engines need; the loop re-imports code from main's disk): [OPERATING.md](../OPERATING.md) §5.

On a machine that does not run the world day (a contributor's laptop), the rule does not apply.

## There is no CI

Nothing runs the tests for you. The only file under `.github/` is `dependabot.yml`, which proposes version bumps for
pip (`requirements.txt`), Gradle (`engine/`), Cargo (`tilestore/`) and npm. It runs no tests. So:

- A pull request is not checked by anything. Run the suites of the parts you touched yourself, and say in the pull
  request which ones you ran and what they said.
- A Dependabot pull request is not tested either. A Gradle or Cargo bump lands with the next build; a pip bump
  only once someone runs `python -m pip install -r requirements.txt`, in a gap.
- The real end-to-end test is the next world day's gate. That is why a change to the loop, the engine or tilestore
  goes in alone, between days (see "Before a change, per part").

## The suites

| Suite | Where | Run | Needs |
|---|---|---|---|
| Python | `tests/` | `python -m pytest tests` (or one file: `python -m pytest tests/test_world_publish.py`) | Python, `numpy`, `pytest` (`requirements.txt`) |
| Engine (Kotlin) | `engine/src/test/` | `.\gradlew.bat test` in `engine/` | JDK 21; the test JVM's heap is 24 GB |
| tile store (Rust) | `tilestore/src/` | `cargo test` in `tilestore/` | Rust, on Windows (it calls Windows disk APIs and builds nowhere else) |
| Share previews (JS) | `cloudflare/test/` | `node --test cloudflare/test/preview.test.mjs` | Node |

### Python: `tests/`

47 test files (`tests/test_*.py`), with 540 test functions defined in them as of 2026-12-01; pytest's parametrised
cases make the run a little longer. The last counts written down, both from HANDOFF.md: **549 passed, 1 skipped** on
main (2026-11-30 17:10), and **593 Python, 1 skipped** on the branch `rust-world-day` (2026-11-30 17:30).

**Run them with `python -m pytest`** from the repo root (`python -m pytest tests` does the same): `pytest.ini` sets
`testpaths = tests`, so pytest doesn't walk `data/` or `.scratch/`, most of which is not in git. 16 files still say
`python -m unittest` in their docstring, but eight files are pytest-style functions with no `unittest.TestCase`, and
`unittest` silently finds nothing in them: `test_archive_backup.py`, `test_cloud_publish.py`, `test_day_metrics.py`,
`test_facts.py`, `test_qos.py`, `test_spend_breaker.py`, `test_state_checkpoint.py` and `test_world_cells.py`. pytest
runs both kinds. One file alone: `python -m pytest tests/test_loop_rules.py`.

No test needs the network, Docker, Java or the engine: they say so ("No network", "no docker", "no engine, no
Gradle") and stand in for those (see "Writing a new test"). Two need other programs and skip without them, and a few
need Windows.

What they cover, by the module under test:

| Area | Files |
|---|---|
| The world loop (`tools/stream/planet_store_day.py`) | `test_loop_rules.py` (38 tests: the loop's rules L1-L30 from [the design topic](../design/topics/the-world-loop-in-rust-what-it-must-keep.md); the Rust loop must pass them too), `test_loop_hazards.py`, `test_loop_safety.py`, `test_day_cache.py` (resuming a stopped day), `test_day_metrics.py`, `test_planet_world_day.py` |
| Engines and memory | `test_engine_room.py`, `test_engine_room_sized.py`, `test_heap.py` (`run.py`'s engine heap), `test_qos.py`, `test_file_pool.py` |
| The world's state and counts | `test_world_day.py`, `test_world_state.py`, `test_world_tier2.py`, `test_stream_delta.py`, `test_notes_day.py`, `test_place_counts.py`, `test_parts_cache.py`, `test_world_cells.py`, `test_world_cities.py` |
| The tile store, Python side | `test_tiles.py`, `test_tilestore_update.py` (also the Rust store against the Python one) |
| Publishing and hosting | `test_world_publish.py`, `test_site_run.py` (`run.py site`), `test_cloud_publish.py`, `test_spend_breaker.py`, `test_archive_backup.py`, `test_facts.py`, `test_state_checkpoint.py`, `test_preview_worker.py` |
| Places | `test_places.py`, `test_place_ids.py` (with `rename_places.py`), `test_overture_release.py`, `test_overture_switch.py`, `test_dropped_places.py` |
| Inputs and SC releases | `test_inputs.py` (`run.py inputs`, `site_quests.py`), `test_clip_notes.py`, `test_release_check.py` (`run.py check-release`), `test_first_release.py` |
| The checks against SC | `test_oracle_check.py` (the verdict logic of `tools/oracle_check.py`, no engine) |
| The retired city run and the history | `test_history.py`, `test_parts.py`, `test_planet.py`, `test_backfill_clip.py`, `test_regions.py`, `test_coverage.py`, `test_add_city.py` |

**Skips and opt-ins:**

- `test_preview_worker.py` (`PreviewWorkerTest`) runs Node: the Worker's own tests and `parity.mjs` on the fixture.
  Skipped when `node` is not on PATH.
- `test_tilestore_update.py`: two tests run the built Rust binary `tilestore/target/release/tilestore.exe`. Skipped
  until `cargo build --release` in `tilestore/` has made it.
- `test_world_tier2.py` (`EuropeDayTest`): real data from `.scratch/` (minutes). Off unless `WORLD_TIER2_EUROPE=1`;
  `OPENQUESTS_DATA_ROOT` points it at another checkout's data. Never beside a running day.
- Some tests in `test_engine_room_sized.py`, `test_loop_hazards.py`, `test_loop_rules.py` and `test_qos.py` read
  Windows (`tasklist`, a `.bat`, power throttling) and skip elsewhere.

### Engine: `engine/src/test/`

34 test classes in `engine/src/test/kotlin/openquests/` (plus `TestPbf.kt`, which writes small PBFs for them),
119 `@Test`s as of 2026-12-01. Run from `engine/`: `.\gradlew.bat test`. The tests run from the repo root, so
`config/` and `data/` resolve as they do for the command line. What they pin:

- **The ported files are SC's files at the pinned version.** `CustomQuestsTest`: every port is listed in
  `engine/PORTED-QUESTS.txt` and the other way round, and every fast twin carries the sha256 of the SC file it
  copies ("SC's X moved on: redo its fast twin"). `engine/pin_ports.py` rewrites those pins at a repin.
- **The country metadata is SC's.** `CountryMetadataTest`: the bundle is complete, `engine/SC-VERSION.txt` records
  the sha256 of every bundled file, and (with an SC checkout) every file is byte-equal to SC's.
- **Gating.** `GatingTest`: a cell across the Dutch-German border gates each quest by its position, as the app does;
  a typed city gates as a whole. `CountriesTest`, `CountryInfoQuestsTest`, `RegionIdsTest`.
- **Fast twins give SC's answers.** `NodeSetTwinsTest`, `PointGridTest`, `SummitTest`, `SparseLatLonRasterTest`,
  `PairsTest` and others hold each faster stand-in against SC's own code on random data: the same elements, in the same
  order.
- **Whole counts.** `SnapshotReproductionTest` recounts the newest stored extract that has a committed snapshot and
  wants the same numbers; `TorontoRegressionTest` runs the 2026-07-16 Ontario extract.

Skips (JUnit assumptions, reported as skipped):

- `SnapshotReproductionTest` reads the shared store `~/Code/.osm-data` (`-PosmData=<dir>` for another) and skips
  when no stored extract has a snapshot.
- `TorontoRegressionTest` needs `ontario-2026-07-16.osm.pbf` (`-Ppbf=<file>`). That extract was pruned, so it skips.
- `CountriesTest`'s boundaries test and `CountryMetadataTest`'s byte-for-byte test need SC's `boundaries.ser`
  (`-PscBoundaries=<file>`). The default path in `engine/build.gradle.kts` is under `%TEMP%`, and
  [tools/sc-harness/README.md](../tools/sc-harness/README.md) says that checkout was emptied and moved to
  `AppData/Local/sc-oracle/sc-v64.1`; so without `-PscBoundaries` these two skip.

[REPIN.md](../REPIN.md) §4 has the engine's further checks for a repin: `-Dopenquests.verifyFast=true` and
`-Dopenquests.matchCache=verify` on a whole-region run.

### Tile store: `tilestore/`

`cargo test` in `tilestore/`. As of 2026-12-01 main has 7 `#[test]`s, in `context.rs`, `history.rs`, `osc.rs` and
`punch.rs`. HANDOFF.md counts 13 Rust tests on the branch `rust-world-day` (2026-11-30). The tile store's behaviour on
real days is held by the Python side (`test_tilestore_update.py`) and by the daily store checks below.

### Share previews: `cloudflare/test/`

- `preview.test.mjs`: the Worker's preview logic (`cloudflare/src/preview.js`), `node --test`.
- `parity.mjs`: every city's preview number against the published data. `node cloudflare/test/parity.mjs
  tests/fixtures` on the fixture; `node cloudflare/test/parity.mjs docs https://sc-data.comentality.com/` against
  the world's own summaries. Exit 1 on a miss.
- `browser_parity.py`: the page's number against the card's, in a browser (Playwright), on a local
  `npx wrangler dev --port 8791`.

The first two also run inside the Python suite (`test_preview_worker.py`). How to check the live site after a
Worker change: [cloudflare/README.md](../cloudflare/README.md).

## Fixtures: `tests/fixtures/`

| Fixture | What it is | How it is made |
|---|---|---|
| `data/`, `data-single/` | A stand-in `docs/data` for the site: ten daily snapshots (an SC version change on the seventh), or one | `python tests/fixtures/make_site_fixture.py`: real quest metadata from the registry dump, made-up seeded counts, then `run.py history` on both |
| `history/` | Three Ontario snapshots and a `cities-config.json`, for `test_history.py` and `test_parts.py` | no script; committed as they are |
| `world/` | A small published world (schema 2, 2026-11-01..02): Thiergarten, Plauen with four children, Germany | no script; written with the place page (journal 2026-11-19), read by `check_world.py` |
| `planet-store-2026-11-29.log`, `steps-2026-11-29.json` | The loop's log of the 11-29 day (14:48 to 16:31) and the `steps.json` that day kept | copied from the live day. `DayStepsOnARealLog` in `test_loop_rules.py` reads the log and must get the steps back, so a loop whose log lines drift fails here |
| `screenshot.png` | The site rendered from `data/`, shown in README.md | `python tests/fixtures/screenshot.py` |

The site (`docs/`) has no JavaScript tests of its own: it is checked in a browser on these fixtures by three
Playwright scripts (each needs `pip install playwright` and `python -m http.server <port> --bind 127.0.0.1` from the
repo root in another shell):

- `python tests/fixtures/world/check_world.py [port] [screenshot.png]`: world place pages on `world/` (port 8771).
  Also checks that a page without world data reads exactly as with HEAD's `docs/app.js`.
- `python tests/fixtures/places/check_site.py [out-dir] [port]`: place pages on the repo's own `docs/data` and
  `docs/places`, with screenshots; exits 1 on a console error (port 8765).
- `python tests/fixtures/screenshot.py [data-dir] [out.png] [query]`.

Python tests find fixtures relative to their own file: `ROOT = Path(__file__).resolve().parents[1]`, then
`ROOT / "tests" / "fixtures" / ...`. A test that changes a fixture copies it into a temp folder first
(`shutil.copytree(FIXTURE, self.data)` in `test_history.py`).

**Previewing the site on the fixture:** from the repo root, `python -m http.server`, then open
`http://localhost:8000/docs/?data=../tests/fixtures/data`. `?world=../tests/fixtures/world/` points the world's
place files at the world fixture. The numbers mean nothing; the page's shape is what you check.

## The checks against StreetComplete itself

The unit tests hold the code to itself. Two tools hold the engine to StreetComplete. Both run by hand, never
scheduled, and only in a gap. The plan and the 11-28 results:
[design/topics/checking-counts-against-streetcomplete.md](../design/topics/checking-counts-against-streetcomplete.md).

**`tools/oracle_check.py`: same rules as SC?** For each city it runs the installed engine with element dumps, then
SC's own classes on the same map data (`CheckCustomQuests` from [tools/sc-harness](../tools/sc-harness/README.md),
in an unpatched SC checkout), and diffs the element sets per quest. Verdict per city: PASS, DIFF, CLOCK (the two
sides read the clock in different quarter-days) or FAIL; exit 0 only if all pass.

```
python tools/oracle_check.py guelph bremerhaven matsuyama --kind all --gate
```

`--kind all` covers the custom and the filter quests; `--gate` checks gating against SC's own boundaries. On 11-28
all 52 custom and 140 filter quests gave identical sets on Guelph, Bremerhaven, Matsuyama and Washington DC. Cost:
an SC checkout built once (the first build about 13 min) and `gradlew :app:writeCheckClasspath`; then an engine run
and an oracle run per city, minutes for a small city. Work goes to `.scratch/oracle/<city>`. Run it after any engine
or port change, and at every repin (REPIN.md §4).

**`tools/app_check.py`: same as a phone?** The real app (an SC debug build in an Android emulator) downloads a few
tiles; the tool reads the app's database, fetches the same box from the OSM API, runs the engine on it and compares
per quest type and element:

```
python tools/app_check.py pull    --dir <work>
python tools/app_check.py fetch   --dir <work>
python tools/app_check.py engine  --dir <work>
python tools/app_check.py compare --dir <work>
```

On 11-28 three downloads gave 3,317 of 3,317 quests equal at identical positions. Cost: the app's build (21 min on
11-28), an emulator with room for the APK, and the OSM API (the only check that needs the network). How to build and
drive the app: [journal/2026-11-28-the-app-on-the-emulator.md](../journal/2026-11-28-the-app-on-the-emulator.md).

## The daily checks that act as tests

Every world day checks itself. A contributor's change is only proven once these pass on the next day. What they
look like, and what to do when one fails: [OPERATING.md](../OPERATING.md) §2 and §4.

- **The gate** (`tools/stream/world_gate.py`): the world's counts for 32 European cities against the engine run from
  scratch on the Europe clip of the same instant; bar 0.1% in total and per city. A miss writes `STOPPED`.
- **The store's checks:** `subcmp` (the store's new generation against a cut of the clip; exit 1 is normal) and
  `why` (every difference explained). The log line to want is `why: N of N explained` with `only clip 0`.
- **The publish's checks** (`tools/world_publish.py daily`): `verify` reads a sample of the built place files back
  against the world before uploading, and `check` reads the bucket over HTTPS against the local files after. Both are
  in `logs/site.log` as `0 mismatches`.
- **By hand:** `python tools/facts.py verify --sample N` (the facts against what they were written from),
  `python tools/archive_backup.py --check`, `python tools/cloud_publish.py --check` (the live site byte-equal),
  `python tools/stream/day_metrics.py report` (step and engine times against earlier days).

## Before a change, per part

Run the whole Python suite for any Python change; it is the cheapest net. Then, per part:

- **The site (`docs/`):** preview it on the fixture; run `check_world.py` and `check_site.py`; `python -m pytest
  tests/test_preview_worker.py`. Needs no big machine. Mind that a `docs/` change on main deploys with the next
  `run.py site`.
- **The engine or a quest port:** `.\gradlew.bat test` in `engine/`, with `-PscBoundaries=<file>` so the gating tests run;
  then `tools/oracle_check.py` on a few cities. A quest change from a new SC release: [REPIN.md](../REPIN.md).
- **The world day (`tools/stream/`):** the loop's tests (`test_loop_rules.py`, `test_loop_hazards.py`,
  `test_loop_safety.py`, `test_day_cache.py`) and those of the module you touched. Then swap it in between days as
  OPERATING.md §5 says: `HOLD`, merge, tests, lift, one change per day, and check the next gate and
  `day_metrics.py report`.
- **The tile store (`tilestore/`):** `cargo test`, then `cargo build --release` and `python -m pytest
  tests/test_tilestore_update.py` (its Rust tests skip without the binary). Keep the old `tilestore.exe` aside before
  you build over it (OPERATING.md §5), and swap it in between days like the loop.
- **The publishers:** `test_world_publish.py`, `test_site_run.py`, `test_cloud_publish.py`, `test_spend_breaker.py`;
  `python tools/world_publish.py upload --print` shows a plan without uploading, `python tools/cloud_publish.py
  --dry-run` a deploy. Never run `python run.py site` as a test: it commits, pushes main and may deploy.
- **The Worker (`cloudflare/`):** `node --test cloudflare/test/preview.test.mjs` and `parity.mjs`, then the live
  checks in cloudflare/README.md.

## Writing a new test

What the existing tests do, so a new one fits:

- **One file per module:** `tests/test_<module>.py`, with a docstring that names the module and what is held, often
  ending `Run: python -m unittest` or `Run: python -m pytest`.
- **Style:** most files are `unittest.TestCase` classes; eight (listed under "Python" above) are plain pytest
  functions with `tmp_path`, `monkeypatch` and `pytest.raises(..., match=...)`. Either is fine; run them with pytest.
  Test names are sentences: `test_the_day_reads_as_it_did`, `test_partial_archive_refused`.
- **Imports:** the tools are scripts, not a package. Put their folder on the path, then import:
  `sys.path.insert(0, str(ROOT / "tools" / "stream"))`, then `import world_day as WD  # noqa: E402`.
- **Temp folders, never the real ones:** `tempfile.TemporaryDirectory()` with `self.addCleanup(...)`, or pytest's
  `tmp_path`. `test_loop_rules.py`'s `Loop` class points every path of the loop (store, `HOLD`, `STOPPED`,
  `RUNNING`, the log) into its own folder with `mock.patch.object`; copy that pattern for anything near the loop.
  Nothing in `tests/` may touch `.scratch/`, the shared store or a bucket.
- **Text files are LF.** When a test writes text that is compared or read by a tool, write it with
  `newline="\n"` (and `encoding="utf-8"`); compare text ignoring `\r` (CLAUDE.md). A `.bat` is the exception
  (`test_engine_room_sized.py` writes one with `\r\n`).
- **Standing in for the engine:** pass a fake to the function under test, or swap the module's function for the test.
  `test_engine_room_sized.py` gives `ER.in_room` a `run(heap_gb, on_start, more)` that writes an `engine.log`
  (an `OutOfMemoryError` one to test the retry); it swaps `WD.S.engine` for a function that returns a path. On
  Windows, a tiny `.bat` stands in for the engine's launcher.
- **Standing in for rclone, git and the spend breaker:** `test_world_publish.py` swaps `wp.subprocess.run` for a
  function that records each command and fails on demand, and `spend_breaker.gate` for one that records what it was
  asked, and puts them back in `tearDown`. `test_site_run.py` makes a throwaway git repo in a temp folder.
- **Real data only behind a switch:** a test that needs real files skips when they are missing (`self.skipTest(...)`)
  or is opt-in by an environment variable, like `EuropeDayTest`.
