# Handoff: sc-open-quests

Read first. This file holds only what is live, **rewritten in place** (never appended to); every item says "as of"
when it was last true. The story behind each item is in [journal/](journal/README.md). What the project is for:
[README.md](README.md), "Goals" (the original brief, verbatim). Release 1 = daily world updates with 30 published days,
12-01 the earliest date (owner, 11-24); release 2 = the world's monthly backfill
([journal/2026-11-16-release-goals.md](journal/2026-11-16-release-goals.md)). Standing rule: anything published counts
every quest, never an easier subset (DESIGN.md, "Don't").

## Now

- **STOPPED a third time: 12-06's day, resumed 23:06 (stopped 23:22) and 12-07 14:05 (owner: "retry as is"; stopped 14:25, 27.1 GB commit free at the start), each time in the same count; 12-07's 14:45 run refuses (as of 12-07 14:30).** `counts_at` -> `place_counts.count_files` -> `add_up`: at 16:27 the 9.33 GiB `np.concatenate` (139,200,134 x 9 int64) failed beside three note engines; at 23:22, with no engine running, it got past that and `np.unique` could not get 1.04 GiB (qos logger: error 1455, commit exhausted). So **the count's own peak is above the ~36 GB that was free**; another plain resume will likely fail the same way. 00:50: 37.4 GB commit free of 111.6, 58 `claude` processes 26.5 GB, page file system-managed (24 GB allocated), disk 112 GiB. **For the owner (morning):** a resume needs much more commit free first: close most Claude sessions (26.5 GB) and, if needed, stop Docker Desktop (start it again before 11:15); then delete `.scratch/planet-cut/STOPPED` and `schtasks /Run /TN kk-SCOpenQuests-planetstore`. The lasting fix is the count in pieces (`place_counts.count_files` builds the whole 139 M-row expansion at once), not built; say if wanted. Whether 12-05's count was as large is not logged. [journal/2026-12-06-the-day-stopped-for-memory-in-the-count.md](journal/2026-12-06-the-day-stopped-for-memory-in-the-count.md)
- **The fix, built, not installed (as of 12-07 15:10): branch `count-in-pieces` (d4caf9bee), worktree `../sc-open-quests-count-pieces`.** `place_counts.expand` works in pieces of whole parts (about 8 M expanded rows each), so the 139 M-row array never exists; the old function stays as `expand_whole`. Proven on the live world (loop stopped): arrays equal to `expand_whole` over 32 and 104 files; all 128: 139,197,456 rows in 33 s, peak 8.6 GiB (7.9 of it before the expansion). Suite 549 passed, 3 skipped. **To install:** `git merge --no-ff count-in-pieces` on main (Python only, nothing to build), delete STOPPED, `schtasks /Run /TN kk-SCOpenQuests-planetstore`. Way back: `git revert -m 1` of the merge. Proof script and numbers: `.scratch/speed/count-pieces/`.
- **World dailies on the new world (as of 12-05 20:35): 12-02 to 12-05 done, gates PASS (+11, +11, +11, +14), 12-05
  published 19:28; the old world's `world.bin` files are deleted (no way back to world-1101).** Live world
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
- **Worktrees (as of 11-30):** `.claude/worktrees/agent-a9b152efd4c2e1246` (P3's; its rehearsal data deleted 12-03), `.claude/worktrees/agent-ac85a897205a71a0d` (`gate-beyond-europe`, merges after 12-01),
  `../sc-open-quests-place-ids` (branch `place-ids`, merged), `../sc-open-quests-rust-day` (`rust-world-day`). Leave
  all four.

## Waiting on the owner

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
    **Step 2 seen on 12-06's tier 2, before the stop (as of 12-06 18:55): it works.** All 256 reads zlib1; secondsWrite
    52 s new / 63 s old summed (12-05: 148 / 143); the reads' peak memory 6.9 GiB (12-05: 10.7); f127 no longer among
    the three longest. Gate and publish not reached, so **step 3 is not installed**; it waits for a passing day moved
    to 12-07 18:45 at the 20:30 recheck: that turn installs nothing while STOPPED stands, and moves itself a day).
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
