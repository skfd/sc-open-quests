# Handoff: sc-open-quests

Read first. This file holds only what is live, **rewritten in place** (never appended to); every item says "as of"
when it was last true. The story behind each item is in [journal/](journal/README.md). What the project is for:
[README.md](README.md), "Goals" (the original brief, verbatim). Release 1 = daily world updates with 30 published days,
12-01 the earliest date (owner, 11-24); release 2 = the world's monthly backfill
([journal/2026-11-16-release-goals.md](journal/2026-11-16-release-goals.md)). Standing rule: anything published counts
every quest, never an easier subset (DESIGN.md, "Don't").

## Now

- **STOPPED since 12-03 16:57: the first day on the new world (12-02's) passed its gate (+11) and then failed
  `loc check`: 30 of 128,329,391 nodes differ (as of 12-03 19:00).** Understood: the node file is right, **the
  Europe clip of 12-02 is wrong in those nodes.** osm-extracts filled 321 missing way nodes from the live API at
  16:18Z on 12-02, and 30 of them had been moved at 09:03:53Z that day (changeset 192742120), nine hours after
  the clip's instant; the ten the log lists all carry that changeset's positions. **A resume fails the same
  check again** until the clip is repaired or the check told of them: the owner's choice (Waiting on the owner).
  Nothing was deleted: `world-1101/files/*/world.bin` (52.7 GiB) stays until that day is done and published;
  `world-1101/days/` stays always. **Disk: 31.7 GiB free at 18:30** (the open day holds D-1's rows, about 52 GB,
  until its checks pass; Docker's file grew 8.5 GiB today, another project's import). A new day needs 115: if
  short when one is due, `rectgroups` + `storecheck` (12.4), then P3's rehearsal data (23.1), may go (owner,
  12-03 03:05). No install while a day is stopped (Next 10).
  [journal/2026-12-03-computer-science-and-statistics-for-speed.md](journal/2026-12-03-computer-science-and-statistics-for-speed.md)
- **Switched to Overture 11-18.0 (as of 12-01 23:37): the live world is `.scratch/planet/world-2026-11-18.0`,
  seeded at 12-01; the HOLD lifted (owner, 22:50: "Adopt and lift it").** Cutover 18:29-23:32, its gate PASS +11,
  adopt 23:34, committed 770c69ce2 (numbers in the journal). **The first day taken on it (12-02's, not yet run) is
  the point of no return. Way back until then:** write a HOLD, then the rollback in adopt's last line of
  `logs/switch.log`. **Check after that day:** gate PASS, publish line, the day's file count under DAY_CAP 200k
  (about 76k expected), the 11:15 `site` run deployed the new `docs/places`. **Then** (owner, 11-26) the old world's
  `world.bin` files go, with `.scratch/planet/world-places/files/` and `geo/`. Note: `detach.py` needs the
  interpreter's absolute Windows path.
  [journal/2026-11-26-the-12-01-switch-to-overture-11-18-0-mapped-not-built.md](journal/2026-11-26-the-12-01-switch-to-overture-11-18-0-mapped-not-built.md)
- **World dailies (as of 12-03): every day from 11-27 to 12-01 published (12-01 is generation 30, the last on
  world-1101); none since, see above.** Task `kk-SCOpenQuests-planetstore` (schedule, logs, healthy lines:
  [OPERATING.md](OPERATING.md)). **Keep `.scratch/planet/world-places/files/` and `geo/` until a day has run on the
  new world** (world-1101, the rollback, points into them; 11-27 stopped on a deleted cell folder). A stopped day
  resumes at its markers; PAUSE stops a running day at its next step, a HOLD takes no day
  ([design/topics/the-world-day-resumable.md](design/topics/the-world-day-resumable.md)).
  **The loop's hazard fixes are live from 12-01 14:45** (merged 11-30 17:10; rules in
  [design/topics/the-world-loop-in-rust-what-it-must-keep.md](design/topics/the-world-loop-in-rust-what-it-must-keep.md)
  L1-L7); 12-01's run under them was checked. [journal/2026-11-30-loop-hazards.md](journal/2026-11-30-loop-hazards.md)
- **Checks against StreetComplete (as of 11-28 20:10; owner chose "a").** Merged into main: `tools/oracle_check.py`
  (SC's own classes against the engine; four cities equal for all 52 custom and 140 filter quests) and
  `tools/app_check.py` (the real app in the emulator against the engine; 3,317 of 3,317). Neither runs on its own yet;
  their follow-ups are in BACKLOG. **`gate-beyond-europe` merges after the 12-01 switch** (owner): branch head
  558674fcd, worktree `.claude/worktrees/agent-ac85a897205a71a0d` (keep), `.scratch/gbe` 6 GB (keep); then seed the
  `gate-world` clip, a week report-only, then `"mode": "gate"`; its design topic lists the open decisions. Oracle
  checkout and runs in `~/AppData/Local/sc-oracle` (1.7 GB).
  [design/topics/checking-counts-against-streetcomplete.md](design/topics/checking-counts-against-streetcomplete.md)
- **The other tasks (as of 12-01):** their schedule and logs are in [OPERATING.md](OPERATING.md), "The daily picture".
  Live: the Overture watcher has said since 11-27 that 11-18.0 is staged; nothing new expected before 12-16.0.
  `kk-SCOpenQuests-d1window` is gone (checked 12-01). `kk-SCOpenQuests-planet` and the planet job are gone (as of
  12-03 18:30; owner: not needed), with the loop's no-op 8 h wait for it, live from the next run. **Whole suite
  not green on the final tree: 2 tests fail for disk (34 GiB free); rerun at 40 or more.**
  [journal/2026-12-03-the-planet-job-archived.md](journal/2026-12-03-the-planet-job-archived.md)
  **Keep `data/cities.paused`** (owner 11-27) until that clean-up; note
  that `WD.quiet` has waited for nothing since 11-27, so the file now guards only the legacy `backfill_history`, and
  the loop still reads `logs/scheduler.log` (keep it too).
  [journal/2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md](journal/2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md)
- **Rust port of the world day (as of 11-30 17:30):** branch `rust-world-day` (head 056f28b6f, main merged in),
  worktree `../sc-open-quests-rust-day`; suites pass (593 Python, 1 skipped; Rust 13). Sixteen steps in `tilestore`,
  each behind `SCOQ_RUST_*=0` with a Python fallback, each proven equal on real data (the D-1 planet check passed 11-29).
  **Merged only once the whole world day is in Rust (owner, 11-28)**, with `cargo build --release` in main's
  `tilestore/` first. **Keep `.scratch/r1/eu`** (the proofs' rehearsal day). **The worktree's `.scratch` holds
  junctions into main's (`r1`, `world-places`): unlink them, never delete through them, before removing it.** Decided
  (owner, 11-30): `day.pkl` becomes JSON in the Rust loop only; shadow days after measuring a hard-linked planet copy's
  disk; `notes_table`/`open_keys` ported too. **Next:** that port, the disk measure, the skeleton (`tilestore day`), the
  tests on both loops, shadow days, the merge between days. Never beside a running day (14:45 until publish). Plan:
  [design/topics/the-world-loop-in-rust-what-it-must-keep.md](design/topics/the-world-loop-in-rust-what-it-must-keep.md)
  §8; story: [journal/2026-11-28-rust-for-the-world-days-python.md](journal/2026-11-28-rust-for-the-world-days-python.md)
- **Worktrees (as of 11-30):** `.claude/worktrees/agent-a9b152efd4c2e1246` (P3's 28.6 GB rehearsal data, kept for three
  traces), `.claude/worktrees/agent-ac85a897205a71a0d` (`gate-beyond-europe`, merges after 12-01),
  `../sc-open-quests-place-ids` (branch `place-ids`, merged), `../sc-open-quests-rust-day` (`rust-world-day`). Leave
  all four.

## Waiting on the owner

- **How to get past 12-02's `loc check` (as of 12-03 19:00; asked in the building session).** (a) Repair the
  clip `~/Code/.osm-data/europe/europe-2026-12-02.osm.pbf` (osm-extracts' file, pinned): the 30 nodes set to
  their positions at 12-02T00:00Z, then delete STOPPED and start the task; (b) let the loop pass this day's
  check for nodes proven to be such fills; and in osm-extracts, fill from a node's history at the clip's
  instant, not its current version, or this returns whenever a filled node was edited that morning.
- **The engine guard refuses with a log line and no STOPPED (as of 12-03).** The topic had said "STOPPED, like a
  new quests file"; the builder's brief said otherwise. Say if STOPPED is wanted, before the queue's step 4.
- **Read the new docs (as of 12-01 15:45).** [OPERATING.md](OPERATING.md), [CONTRIBUTING.md](CONTRIBUTING.md) and
  `contributing/`; look at the Mermaid diagrams on GitHub (not render-checked). Eight code findings, not changed, are
  at the end of [journal/2026-12-01-documentation-as-a-project.md](journal/2026-12-01-documentation-as-a-project.md)
  (e.g. the text sort of `v*.json` in `notes_day`/`stream`; a new city before a reseed breaks the publish). Docs for
  data reusers and site visitors: not now (owner, BACKLOG). In a gap: `python -m pytest --collect-only -q` finds the
  same tests under the new `pytest.ini`.
- **Glance at the share-preview Worker's requests and CPU** in the Cloudflare dashboard over the first days (as of
  11-27 20:40; $5 limit, past it the home page fails with error 1103).

## Next, in order

1. **The checks on a clean world day, not done yet (as of 11-30):** take 11-28 (not resumed, qos `default`; 11-26
   and 11-27 resumed and write no steps.json). The list "To check on the first world day after the HOLD is lifted"
   (the four speed-ups installed 11-26: engine room waits, `points` seconds, timers, the day's wall against 11-25's
   12,643 s), then `rename_places.py check`.
   [journal/2026-11-26-performance-review-of-the-traces-and-logs.md](journal/2026-11-26-performance-review-of-the-traces-and-logs.md)
2. **Merge branch `horizon-guard`, now unblocked; no longer urgent (as of 12-01 23:40).** The switch went through, so
   the live world-2026-11-18.0 ends 2027-02-03 (warns from 01-27), not world-1101's 2027-01-04.
   29 tests; merged cleanly onto main at 11-27. Open: days joined from the old world after a late
   switch are judged by the new seed. [journal/2026-11-27-the-horizon-guard.md](journal/2026-11-27-the-horizon-guard.md) (on the branch)
3. **The power-throttling trial: ten more days, 12-04 to 12-13, `high` and `default` in turn (as of 12-03
   03:10; owner: "do all of them yeah").** The four days could not tell (serial steps at 0.45-0.64 under `high`,
   the engines' own clocks 5-18% longer). The lines are in `data/qos.txt` (gitignored; 12-04 `high`; the bare
   line `default`; `SCOQ_QOS=off` turns `tools/stream/qos.py` off). **Judge on 12-14:** `python
   tools/stream/day_model.py qos`. Its measure is engine CPU (Next 10, step 6). Then osmium-windows-fast's README "Cause 3".
   [design/topics/the-world-day-off-power-throttling.md](design/topics/the-world-day-off-power-throttling.md)
4. **Release day (12-01 at the earliest):** redraw the share card (`python design/project_card.py && python
   design/render_share_card.py`, in a loop gap), look at `docs/img/share-card.png`, commit. From then on the 11:15
   `site` run redraws it when the world has a day in a later month (first automatic redraw 12-02, headless Edge
   under Task Scheduler unchecked) (as of 11-27).
   [journal/2026-11-10-idea-share-previews-for-links.md](journal/2026-11-10-idea-share-previews-for-links.md)
5. **Share previews, after the 12-01 switch (as of 11-27 20:20):** rerun `node cloudflare/test/parity.mjs docs
   https://sc-data.comentality.com/` (4,091 of 4,091 on 11-27). Live since 11-27; the daily `site` run deploys the
   Worker (`wrangler.jsonc`), the way back is `wrangler.static.jsonc` (`cloudflare/README.md`, "Share previews").
6. **The city run's clean-up, after the 12-01 switch** (its condition is met: 11-27 to 11-30 published cleanly; as of
   11-30). "docs/ and config/ are as deployed; nothing to do", no data commit: `run.py`'s `update`/`download`/`count`/`backfill`, their tests,
   `schedule-add.ps1`, README's Scheduling part, `WD.quiet`'s wait and `data/cities.paused` (owner, 11-26: "handoff
   the further cleanup"). **Also (owner, 12-01 19:43):**
   `planet_store_day.daily_run_going()` and its 3 h wait (it reads the dead task's `logs/scheduler.log`, unguarded: the
   file deleted first crashes the loop at start), then `logs/scheduler.log`; the rest of rule L2 in the Rust-loop
   topic, and the tests that patch it (`test_loop_hazards`, `test_loop_rules`).
   **The planet part is done (as of 12-03; owner: not needed):** task, `run.py planet`, `monthly_going()` removed.
   Left for this clean-up: `"cadence": "weekly"` (`region_cadence`, `regions_by_cadence`), which nothing counts now.
   [journal/2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md](journal/2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md)
7. **Overture 12-16.0, the first unattended monthly release:** the watcher prepares it (`narrow`, `propose`, `auto`, the
   judge: `claude-opus-5-5` at high effort), the operator gets only exceptions; switch on 2027-01-01 (as of 11-26; owner,
   about 12:05: "on first of the month we switch it").
   [journal/2026-11-26-the-overture-release-tool.md](journal/2026-11-26-the-overture-release-tool.md)
8. **The Map tab as a navigation tool, after the 12-01 switch** (as of 11-27; owner chose it 10:45): Overture outlines
   down to cities as one PMTiles file on sc-data, MapLibre, a tap gives the chain of places. Its sentence was reworded
   on 12-01 (owner): "the 147 cities with … history back to 2017; other places are counted daily". Design:
   [design/topics/the-map-tab-a-navigation-tool.md](design/topics/the-map-tab-a-navigation-tool.md)
9. **The engine guard: built on branch `engine-guard`, 7f44c07cb (as of 12-03 08:20; owner, 12-01: "Ride the
   monthly reseed").** The loop takes no day on an engine other than the seed's unless it is declared
   count-neutral. Install: Next 10, step 4; commands and the way back: the branch's OPERATING.md.
   [design/topics/engine-fixes-ride-the-monthly-reseed.md](design/topics/engine-fixes-ride-the-monthly-reseed.md)
10. **The speed plan: built on branches, installed one a day (as of 12-03 10:45; owner, 02:00: "ok go ahead with
    build"; 03:05: a session may install on its own).** On main: `tools/stream/day_model.py` only. The four
    builds of 12-03 are done, worktrees removed, proofs in `.scratch/speed/`, numbers in the journal.
    **The queue, each the one change of its day by OPERATING.md section 5 (HOLD, the old binary or engine saved,
    HOLD deleted whatever happens), never after a failed gate; whoever installs one schedules the next:**
    (1) 12-04 18:45 (reminder set): `speed-read-blobs` (8b26a4280), `SCOQ_READ_BLOBS` unset.
    (2) zlib1 as the read's default (one line in `world_day.read_blobs`; the env is the way back).
    (3) `speed-read-order` (98146916d: payloads in pack order, the index mapped; way back
    `TILESTORE_READ_INDEX=load`, `TILESTORE_READ_PAYLOADS=serial`).
    (4) `engine-guard`: merge, no engine rebuild, `adopt`, `status` says `same`.
    (5) the engine of `speed-t2-paired` (9e495b869, `jobs --file`): `installDist`, declared count-neutral
    through the guard in the same HOLD, the switch off. Proven 12-03: the merged tree's engine (id
    `c14b37841200`) gives the installed engine's rows, 11 of 11 (`.scratch/speed/merged-engine/`); if `engine/`
    changes first, the id changes and the comparison is run again.
    (6) not before 12-14: `SCOQ_T2_PAIRED` on; it cuts the engines' CPU by a third, the trial's measure (Next 3).
    **Dropped after measuring:** the class-data archive, `-XX:TieredStopAtLevel=1`. **Next to build:** tier 1 and
    the note run in one launch (2c), the batch read, the publish (stage 5).
    [design/topics/speed-after-release-1-the-build-plan.md](design/topics/speed-after-release-1-the-build-plan.md)

## Parked

One line each in [BACKLOG.md](BACKLOG.md): the world's monthly backfill (release 2) and doing it on several machines,
retiring the Python tile store, a native Windows osmium, the StreetComplete checks' follow-ups, other validators' backlogs, the blog, ended-place pages and
successor links, the performance review's leftovers, the engine's class-data archive, and statistics on a map.

## Where things are

- [journal/](journal/README.md): history, append-only; a code comment citing `HANDOFF, "<phrase>"` resolves with
  `grep -rn '<phrase>' journal/`.
- [DESIGN.md](DESIGN.md): settled design, an index of [design/topics/](design/topics/); `DESIGN.md, "<heading>"`
  resolves there. Not under `docs/`: that folder is the published site.
- [OPERATING.md](OPERATING.md): running, watching, stopping and repairing the world day; the task schedule.
- [BACKLOG.md](BACKLOG.md): parked ideas and later work.
- [REPIN.md](REPIN.md): moving to a new StreetComplete version.
- [DATA-FORMAT.md](DATA-FORMAT.md): the published JSON.
- [HARDWARE.md](HARDWARE.md): hardware for a daily world count (written 11-06).
- [PRIOR-ART.md](PRIOR-ART.md): related work.
- `tools/overture_release.py` and `tools/overture_switch.py`: their docstrings are the procedures.
