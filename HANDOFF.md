# Handoff: sc-open-quests

Read first. This file holds only what is live, **rewritten in place** (never appended to); every item says "as of"
when it was last true. The story behind each item is in [journal/](journal/README.md). What the project is for:
[README.md](README.md), "Goals" (the original brief, verbatim). Release 1 = daily world updates with 30 published days,
12-01 the earliest date (owner, 11-24); release 2 = the world's monthly backfill
([journal/2026-11-16-release-goals.md](journal/2026-11-16-release-goals.md)). Standing rule: anything published counts
every quest, never an easier subset (DESIGN.md, "Don't").

## Now

- **The world dailies run on their own: 12-10 to 12-16 each in one unattended run, gates all PASS (12-16 +18) (as of
  12-16 17:55).** 12-16 took 10,400 s instead of the usual 7,400-8,400, because it compacted pack 38 (1,544 s); its
  publish ended 18:02, 0 mismatches. 198 GiB free at 17:47. 12-08 to 12-10, held for memory and caught up by hand:
  [journal/2026-12-08-the-gate-not-now-for-memory.md](journal/2026-12-08-the-gate-not-now-for-memory.md). Not checked:
  whether step 3 of the speed queue went in (due 12-10 18:45) and what the QoS trial judged (due 12-14): neither is in git.
- **Caught up: 12-06 and 12-07 published (16:50, 18:11) with two fixes installed 12-07 (as of 12-07 18:15).** The count in pieces (merge 0233cdb4f): 12-06 had stopped three times for memory in `place_counts.expand`; now about 8 M rows at a time, peak 8.6 GiB, `counts: count files` 218 s (202-210 before). Empty reads (merge 42aaa9177): a tier 2 group whose read finds no tile adds no rows and runs no engine (12-07, f71, a Yukon box). Gates PASS: 12-06 +11, 12-07 +11. Way back for either: `git revert -m 1` of its merge. 12-05 and 12-06 also stopped for commit charge beside many Claude sessions (60, about 26 GB); the engine room still reserves no room for the loop's own peaks. [journal/2026-12-06-the-day-stopped-for-memory-in-the-count.md](journal/2026-12-06-the-day-stopped-for-memory-in-the-count.md)
- **World dailies on the new world (as of 12-07 18:15): 12-02 to 12-07 done, gates PASS (+11, +11, +11, +14, +11,
  +11), 12-07 published 18:11; the old world's `world.bin` files are deleted (no way back to world-1101).** Live world
  `.scratch/planet/world-2026-11-18.0`, generation 32; task `kk-SCOpenQuests-planetstore` (schedule, logs, healthy
  lines: [OPERATING.md](OPERATING.md)). 12-02's day stopped once at `loc check` on 30 nodes the Europe clip had
  filled from the live API; the clip was repaired and osm-extracts fixed (ffc5a61), both on the owner's word.
  **Disk: 215.6 GiB free at 12-04 09:00** (a day needs 115; 52.7 freed 12-04 00:42; also gone 12-03: `rectgroups`, `storecheck`, P3's rehearsal data).
  The switch's checks are all done: the new `docs/places` is live (deployed 12-02 16:54Z), and the old
  `world-places/files/` and `geo/` are deleted (12-04 01:25). A stopped day resumes at
  its markers; PAUSE stops a running day at its next step, a HOLD takes no day
  ([design/topics/the-world-day-resumable.md](design/topics/the-world-day-resumable.md)). Loop rules:
  [design/topics/the-world-loop-in-rust-what-it-must-keep.md](design/topics/the-world-loop-in-rust-what-it-must-keep.md).
  [journal/2026-12-03-computer-science-and-statistics-for-speed.md](journal/2026-12-03-computer-science-and-statistics-for-speed.md)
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
- **Rust port of the world day: measured on 12-16's diff (as of 12-16 17:55); the decision is under "Waiting on the owner".**
  Branch `rust-world-day`, worktree `../sc-open-quests-rust-day`, main merged in 12-16; sixteen steps behind
  `SCOQ_RUST_*=0`, the main loop not started. The shadow ended itself for disk before its results, so equal results are
  not proven on the planet. Prepare to the end of tier 2's recount: **Rust 7,687 s, Python 7,199**; the engine files
  alone 2,222 against 232 (tested alone, Rust writes them half as fast as Python; the rest not explained); the rest 5,465 against 6,967. Peak memory outside the engines 20.6 GiB
  against 29.0.
  **Merged only once the whole
  world day is in Rust (owner, 11-28)**. Keep `.scratch/r1/eu`; the worktree's `.scratch` holds junctions into main's
  (`r1`, `world-places`): unlink them, never delete through them. What is left of the port:
  [design/topics/the-world-loop-in-rust-what-it-must-keep.md](design/topics/the-world-loop-in-rust-what-it-must-keep.md) §8.
  [journal/2026-12-16-the-rust-port-measured.md](journal/2026-12-16-the-rust-port-measured.md)
- **Worktrees (as of 11-30):** `.claude/worktrees/agent-a9b152efd4c2e1246` (P3's; its rehearsal data deleted 12-03), `.claude/worktrees/agent-ac85a897205a71a0d` (`gate-beyond-europe`, merges after 12-01),
  `../sc-open-quests-place-ids` (branch `place-ids`, merged), `../sc-open-quests-rust-day` (`rust-world-day`). Leave
  all four.

## Waiting on the owner

- **Rust port: finish, take the proven pieces, or park (as of 12-16 17:55).** Numbers above and in
  [journal/2026-12-16-the-rust-port-measured.md](journal/2026-12-16-the-rust-port-measured.md). Asked in the session "Is the
  Rust world day still wanted". Taking pieces needs the 11-28 merge ruling changed.
- **Weekly or monthly backfill? (as of 12-16 17:55)** The owner on 12-16 spoke of a *weekly* backfill; the written plan is
  monthly. From 2017-01: 118 months (12-17 days of this machine) or about 517 weeks (54-75), each date counted whole.
  Rolling forward by weekly diffs instead is not designed; only there does the Rust port matter (4-9 days saved if its
  engine files are fixed or left to Python, about 3 lost as it is). Settle this first in the 18:30 talk.
- **The monthly backfill (release 2) is talked over again on 12-16 18:30 (as of 12-10):** the one-shot task
  `kk-SCOpenQuests-backfilltalk` opens a new session for it (`.scratch/backfill-talk/`); delete the task after it fires.
  Open there: which AVDs (`mapsme-fork-watch`, `SC_Video`) and how much of Docker may go. Decided so far: BACKLOG.md,
  release 2. [journal/2026-12-10-when-the-monthly-backfill-can-start.md](journal/2026-12-10-when-the-monthly-backfill-can-start.md)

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

0. **The world's state checkpoint: done (as of 12-05 21:35).** `2026-12-05: whole` in
   `r2:sc-open-quests-archive/state/` (world-2026-11-18.0, 52.7 GiB of rows, 46 min); local links removed; HOLD lifted
   21:35. Next one due early January (OPERATING.md, "The world state checkpoint (monthly)").
   [journal/2026-12-05-architecture-history.md](journal/2026-12-05-architecture-history.md)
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
    (1) **Installed 12-04 18:47, checked on 12-05's day: passed.** Merge 7ccba69a7, exe sha256 def6ed85...; gate PASS,
    published; the new timers in every read (new map: index 115 s, payloads 288, relation payloads 174, decode 69 of
    717 s summed; 12-04 655 s without them); f127 still the longest read, 36.6 s (12-04: 23.0), 25 s of it payloads
    over 86,499 tiles, the part (3) targets. Way back: `.scratch/speed/tilestore-before-read-blobs.exe` (a3c49f7e...)
    over `tilestore/target/release/tilestore.exe` and `git revert -m 1 7ccba69a7`.
    (2) **Installed 12-05 20:32: zlib1 as the read's default** (f0190afe7; `SCOQ_READ_BLOBS` unset now passes `--blobs
    zlib1`; rehearsal f13 through rect_rows' own arguments: blobcmp equal on 172 blobs; HOLD 20:31-20:32). Way back:
    `git revert f0190afe7`. `SCOQ_READ_BLOBS=zlib6` also gives the old blobs, but the task (`cmd /c ... python
    tools\stream\planet_store_day.py`) sets no variables and none is set for the user, so a `setx` reaching it is
    untested: prefer the revert. **Check on 12-06's day:** gate PASS, tier 2 reads' `secondsWrite` against 12-05's
    (148 s new, 143 old, summed), the day's disk low point (zlib1 files are about 7% larger until each engine runs).
    Step (3) is scheduled for 12-06 18:45 in that session.
    **Step 2 checked on 12-07's day: passed** (all reads zlib1; secondsWrite 62 / 50 s against zlib6's 148 / 143).
    **Step 3 not installed yet (as of 12-10 17:55):** its condition is met (12-08 to 12-10 gated and published,
    nothing else installed today); its turn is 12-10 18:45, after today's publish and before 12-11's 14:45 run.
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
