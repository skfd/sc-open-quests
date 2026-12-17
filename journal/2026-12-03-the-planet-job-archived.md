# The planet job archived (2026-12-03)

- **Owner's decision (2026-12-03, given in the osmium-windows-fast session, relayed here; no time given):** the planet
  job is not needed. Archive the idea and clean up after it. Reason: the world dailies replaced the city run, and a
  planet history file can still be fetched on demand. This was the open question of the city run's clean-up
  ([2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md](2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md),
  "To decide on the way") and the planet part of HANDOFF Next 6.
- **The task:** `kk-SCOpenQuests-planet` unregistered (it was disabled since 11-16 and had never run: last run time
  empty, result 267011). The four left: `-inputs`, `-overture`, `-planetstore`, `-spend`. `logs/planet.log` never existed.
- **Code removed (3c0c04d76):**
  - `run.py`: `planet()`, `fetch_planet_history`, `recut_clips`, `clip_regions`, the `planet` subcommand.
  - `tools/backfill_history.py`: `weekly()`, `count_at`, `counts_slice`, `prune_clips`, reached only through
    `run.py planet`.
  - `tools/stream/planet_store_day.py`: `monthly_going()` and the wait of up to 8 h while the task read "Running".
    The waits before a run are now 3 h (the dead city run) and 1 h (the inputs): 4 h, not 12.
  - `schedule-planet-add.ps1`, `schedule-planet-remove.ps1`.
  - Tests: `test_planet.py`'s `WeeklyRunTest` (8) and `CountAtTest` (3) and the `prune_clips` end of one naming test;
    `test_loop_rules.py`'s `test_the_monthly_job_past_8_hours_is_no_run`; the `monthly_going` patches in
    `test_loop_rules.py` and `test_loop_hazards.py`.
- **Tests:** 560 collected before, 548 after (the 12 above); the whole suite 547 passed, 1 skipped, 72 s. Run with the
  loop idle (no RUNNING; see the last point).
- **Kept, because something else uses it:**
  - `backfill_history.py`'s `clip`, `check`, `months`, `recount`, `merge` (by hand, from a history file fetched on
    demand), `wait_for_quiet`/`in_quiet` (`bh.count`, `tools/world_cells.py`), and the history file naming.
  - `test_planet.py` itself: its naming, last-month, quiet-window, cadence and publish tests cover code that stays.
  - `"cadence": "weekly"` (`run.region_cadence`, `regions_by_cadence`, `CADENCES`, one line of `bh.merge`): `download`,
    `count` and `backfill` read it. Nothing counts a weekly region any more and no region is weekly. It is the city
    run's code, so it is left for that clean-up, not widened into here.
  - osm-extracts: untouched. `fetch planet-history` and `recut` stay as on-demand tools (name-ru-repair and new regions
    use a planet history file).
- **Rule L2** of the Rust-loop topic is not only about this job (the city run's and the inputs' waits are in it), so the
  monthly clause went and the rule stays; its exit-code line (L30) and H1's "up to 12 h" are corrected.
- **Docs:** the three planet-job topics carry an "Archived 2026-12-03" note under their headings (headings untouched:
  code comments cite them), DESIGN.md's index says so on their lines; "Monthly history from the planet history file" is
  marked on demand only, not archived. OPERATING.md, README.md, DATA-FORMAT.md, `contributing/` (code-map, glossary,
  testing), `design/legacy-city-run.md`, `cloudflare/README.md`. Left as history: the "12-07 planet job needs 170 GB"
  lines in the measurement topics.
- **The queued branches still merge clean** onto this (`git merge-tree`): `speed-read-blobs`, `speed-read-order`,
  `engine-guard`, `speed-t2-paired`, `horizon-guard`, `rust-world-day`, `gate-beyond-europe`.
- **The loop's code changed on main, between days.** The removed wait was a no-op (the task was disabled; a missing task
  reads the same), so no count can move; it is live from the next run. Not this session's, seen on the way: the 14:45
  run of 12-03 wrote STOPPED at 16:57 ("loc check against europe-2026-12-02.osm.pbf failed (exit 1)", 30 of
  128,329,391 nodes differ); left as found.
- **Correction to the tests' count above:** `WeeklyRunTest` had 7 tests, not 8. The twelve removed, by node id (collected
  at 1070c193a against HEAD): `WeeklyRunTest` 7, `CountAtTest` 3, and `test_the_monthly_job_past_8_hours_is_no_run`
  twice, as `test_loop_rules.py::RunStartAndEnd` and as `test_loop_hazards.py::Start`, which inherits it.
- **The queued branches, beyond the text:** none of the seven merged trees names anything removed (`monthly_going`,
  `run.planet`, `bh.weekly`, `count_at`, `counts_slice`, `prune_clips`, `recut_clips`, `fetch_planet_history`,
  `clip_regions(`) under `tests`, `tools`, `tilestore` or in `run.py`.
- **The suite again at HEAD (838e1efc6), about 18:25: 545 passed, 2 failed, 1 skipped.** Both failures are the disk, not
  this change: C: had 34.2 GiB free. `test_state_checkpoint.py::test_link_keeps_what_the_world_was` ("35 GiB free, 40
  needed") and `test_tilestore_update.py::UpdateTest::test_rust_update_equals_fresh_cut` (tilestore exits 101 under its
  40 GiB floor). Both passed in the first run, before the 18:20 commit. The touched files' tests and their neighbours
  (`test_planet`, `test_loop_rules`, `test_loop_hazards`, `test_loop_safety`, `test_backfill_clip`, `test_regions`):
  115 passed. **Unfinished: the whole suite green on the final tree; rerun once the disk has 40 GiB free.**
- **The disk, seen on the way and left alone:** 34.2 GiB free at about 18:27 against 138.7 at 13:45; the log says day
  2026-12-02 was done at 16:48 before the 16:57 STOPPED. A day needs 115.
