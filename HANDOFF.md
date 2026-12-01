# Handoff: sc-open-quests

Read first. This file holds only what is live, **rewritten in place** (never appended to); every item says "as of"
when it was last true. The story behind each item is in [journal/](journal/README.md). What the project is for:
[README.md](README.md), "Goals" (the original brief, verbatim). Release 1 = daily world updates with 30 published days,
12-01 the earliest date (owner, 11-24); release 2 = the world's monthly backfill
([journal/2026-11-16-release-goals.md](journal/2026-11-16-release-goals.md)). Standing rule: anything published counts
every quest, never an easier subset (DESIGN.md, "Don't").

## Now

- **World dailies (as of 11-30 17:10): every day since the HOLD was lifted (11-27) published.** Task
  `kk-SCOpenQuests-planetstore`, daily 14:45 (12 h limit), log `logs/planet-store.log`; then the publish (`logs/site.log`).
  11-28 (generation 27) done 16:55, gate PASS +12 (worst city 0.00177%), published 17:11; 11-29 (28) done 16:31,
  PASS +22 (0.00384%), published 16:44, its compact 774 s (55x its median); 11-30 (29) done 16:52, PASS +22
  (0.00177%), published 17:07, tier 2's reads 2,950 s (2.3x).
  197 GiB free on 11-30 17:30. **Keep `.scratch/planet/world-places/files/` and `geo/` while world-1101 is live** (11-27
  stopped on a deleted cell folder). A stopped day resumes at its markers; PAUSE stops a running day at its next step,
  a HOLD takes no day ([design/topics/the-world-day-resumable.md](design/topics/the-world-day-resumable.md)).
  **The loop's hazard fixes are live from 12-01 14:45** (merged 11-30 17:10; rules in
  [design/topics/the-world-loop-in-rust-what-it-must-keep.md](design/topics/the-world-loop-in-rust-what-it-must-keep.md)
  L1-L7). **Check after 12-01's run:** `planet-store.log` has world_day's own lines (e.g. `tilestore rows`), the ended
  line says `1 days`, no `RUNNING.gone-*` beside the store. A day stopped before 11-30 and resumed after reruns its
  cover (H7; slower, same result). [journal/2026-11-30-loop-hazards.md](journal/2026-11-30-loop-hazards.md)
- **Power-throttling trial on the world day: its four days run 12-01 (as of 11-30 17:30).** `tools/stream/qos.py`
  sets the day's processes off power throttling when `data/qos.txt` (gitignored) says `high`, and records each
  process (`logs/qos/<run>-procs.csv`), the cores (`W/days/<D>/cores.csv`, `qos.json`) and each engine's CPU seconds.
  11-28 default (1,899 processes, 0 set), 11-29 high (2,055 set, 0 failed), 11-30 high (2,048 set, 0 failed), 12-01
  default, then the bare `default`. python.exe reads `below normal` on both modes (Task Scheduler's default), so `high`
  changes throttling only, not priority. Way back: edit that file, or `SCOQ_QOS=off`. Judged on 12-02 (Next 5).
  [design/topics/the-world-day-off-power-throttling.md](design/topics/the-world-day-off-power-throttling.md)
- **Checks against StreetComplete (as of 11-28 20:10; owner chose "a").** Merged into main: `tools/oracle_check.py`
  (SC's own classes against the engine; four cities equal for all 52 custom and 140 filter quests) and
  `tools/app_check.py` (the real app in the emulator against the engine; 3,317 of 3,317). Neither runs on its own yet;
  their follow-ups are in BACKLOG. **`gate-beyond-europe` merges after the 12-01 switch** (owner): branch head
  558674fcd, worktree `.claude/worktrees/agent-ac85a897205a71a0d` (keep), `.scratch/gbe` 6 GB (keep); then seed the
  `gate-world` clip, a week report-only, then `"mode": "gate"`; its design topic lists the open decisions. Oracle
  checkout and runs in `~/AppData/Local/sc-oracle` (1.7 GB).
  [design/topics/checking-counts-against-streetcomplete.md](design/topics/checking-counts-against-streetcomplete.md)
- **Task `kk-SCOpenQuests-overture`, daily 09:30 (as of 11-30):** `overture_release.py watch >> logs/overture.log`.
  Every run since 11-27 says 11-18.0 is staged and goes live at the next reseed; nothing new expected before 12-16.0.
  It opens an operator session (SessionCli) only when the judge leaves exceptions.
  [journal/2026-11-26-the-overture-release-tool.md](journal/2026-11-26-the-overture-release-tool.md)
- **Task `kk-SCOpenQuests-inputs`, daily 11:15 (as of 11-30, last exit 0):** `run.py inputs` (Europe clip, diff,
  notes) then `run.py site` for what the loop could not publish; `site` **pushes main** even when nothing deploys.
  Log `logs/inputs.log`, `logs/site.log`. `kk-SCOpenQuests-spend` (hourly) is the hosting spend breaker
  ([design/topics/spend-breaker-50-a-month-at-most.md](design/topics/spend-breaker-50-a-month-at-most.md)).
- **Gone or off (as of 11-30):** the city run's task `kk-SCOpenQuests` deleted 11:15 on 11-26 (the world's day counts the
  cities; `docs/data`'s city files end 11-25, `config/city-files.json`); `kk-SCOpenQuests-planet` (monthly) disabled;
  `kk-SCOpenQuests-d1window` was a one-off (ran 11-29 12:40, the D-1 check, no next run): delete it when convenient.
  **Keep `data/cities.paused`** (gitignored; owner 11-27: "fix the wait"): it skips the deleted city run's window that
  the loop's `WD.quiet(20)` still waited out; the wait's code goes with the city run's clean-up (Next 8).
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
- **Docs as a project, operator first (as of 12-01 12:45).** Owner's choices: operator docs first, repo Markdown only,
  legacy text in one file. Done: the README's legacy city-run text moved to
  [design/legacy-city-run.md](design/legacy-city-run.md). Doing: `OPERATING.md` (task table, checking a day,
  PAUSE/HOLD, failure entries mined from the journal, commands, paths); the task table then leaves this file. If
  restarted: rerun the journal mining (read-only) and write it.
  [journal/2026-12-01-documentation-as-a-project.md](journal/2026-12-01-documentation-as-a-project.md)
- **Worktrees (as of 11-30):** `.claude/worktrees/agent-a9b152efd4c2e1246` (P3's 28.6 GB rehearsal data, kept for three
  traces), `.claude/worktrees/agent-ac85a897205a71a0d` (`gate-beyond-europe`, merges after 12-01),
  `../sc-open-quests-place-ids` (branch `place-ids`, merged), `../sc-open-quests-rust-day` (`rust-world-day`). Leave
  all four.

## Waiting on the owner

- **The iPhone widgets (Kyiv, Guelph) are empty (white) on the home screen, but a bad city name's error tile draws
  at once (as of 12-01 12:45).** The first diagnostic (widget 0a80f93) showed Guelph's run dying while fetching the
  742 KB `quests.json` (12:27). The second (ca01ed3) says how long that request had waited and fetches the 5 KB
  `latest.json` first. Widget 7b88bef (owner: production fails loudly) adds honest error tiles and "Tap to report",
  a filled-in issue on skfd/sc-open-quests; it is `~/Dropbox/my-apps/open-quests-debug-0.1.0-7b88bef.js` (beside the
  restored 11-25 `open-quests.js`) and the apps page (deploys with the next `site` run, with the privacy page's new
  paragraph). On the phone: swap the widget's script to 7b88bef in Edit Widget, wait two refreshes, read the tile. Stopped on
  `latest` too: no request gets through in a widget run. Past `latest`, dying on `quests` quickly: memory, so the
  widget must not fetch the big file (refresh it in the app run, or a small file from the site).
  [journal/2026-11-28-iphone-widgets-blank-or-timing-out.md](journal/2026-11-28-iphone-widgets-blank-or-timing-out.md)
- **Glance at the share-preview Worker's requests and CPU** in the Cloudflare dashboard over the first days (as of
  11-27 20:40; $5 limit, past it the home page fails with error 1103). Telegram showed a neighbourhood link right
  (owner, 20:35): its number, "As of Nov 27", and the site card.
- **Be at the machine on 12-01 from about 18:30 (as of 11-27 10:45)** to watch the cutover (Next 3) and lift the HOLD
  after `adopt`.

## Next, in order

1. **The 12-01 switch: `prepare` done, a one-file canary run; the cutover chain and `adopt` never run on real data
   (as of 11-30).** No dress rehearsal (owner: "we will do it live"). `prepare 2026-11-18.0` done 11-27 (`status`
   shows every step): 1,073,190 places, plan check equal. Canary on f47: 1.6% of parts differ, open quests +0.015%;
   the first day after the switch about 16k files above a normal day's ~60k, under DAY_CAP 200k; 630 published places
   end (kept frozen). Full suite 549 passed, 1 skipped (11-30 17:10; RUNNING's format, which the switch reads, unchanged).
   [journal/2026-11-26-the-12-01-switch-to-overture-11-18-0-mapped-not-built.md](journal/2026-11-26-the-12-01-switch-to-overture-11-18-0-mapped-not-built.md)
2. **The checks on a clean world day, not done yet (as of 11-30):** take 11-28 (not resumed, qos `default`; 11-26
   and 11-27 resumed and write no steps.json). The list "To check on the first world day after the HOLD is lifted"
   (the four speed-ups installed 11-26: engine room waits, `points` seconds, timers, the day's wall against 11-25's
   12,643 s), then `rename_places.py check`.
   [journal/2026-11-26-performance-review-of-the-traces-and-logs.md](journal/2026-11-26-performance-review-of-the-traces-and-logs.md)
3. **The 12-01 cutover to Overture 11-18.0: on 12-01, after the loop's 12-01 publish line (planned about 18:35; the
   last three landed 16:44-17:11), at D = 12-01, watched by the owner (owner, 11-27 10:45).** From the main checkout, detached (background jobs die at 2 h; start it
   with `python tools/detach.py logs/switch.log . .scratch/overture/.venv/Scripts/python.exe -u tools/overture_switch.py
   cutover 2026-11-18.0`, as 11-27's `prepare` was) (writes the HOLD, refuses while the loop runs or
   publishes, or the store's day is not the world's gated day; about 4.5 h: storecut, notes, canary, count, seed, counts, gate, join,
   compare), then `adopt 2026-11-18.0`, commit what it names, and the owner lifts the HOLD (before midnight). After the new
   world's gate at D passes, the old world's `world.bin` files go (owner, 11-26). Disk: 197 GiB free on 11-30; the
   cut peaks +80 GB, the new world keeps about 65 GB. **Paths (checked 11-27 16:10):** world-2026-11-18.0 points
   only into itself and `.scratch/world-places/2026-11-18.0/geo/`, all present; world-1101 into
   `.scratch/planet/world-places/files/*/cells` and `geo/`: those go with the old world.bin, not before. Ended places' files stay frozen (`daily` keep-gone; adopt-names `keep_ended`). `config/parts` not rebuilt (follow-up).
   **First time on real data:** every cutover step (storecut..compare) and all of `adopt`; prepare failed three times on
   first contact (11-27). The count is one engine at a time (about 2.4 h). **Abort rule:** a step fails, or compare is not reached by about 23:00:
   leave the HOLD, `adopt` not run, so the old world stays live; a rerun resumes at the markers (`status`). If the store
   moved meanwhile, the seed-day check stops it: clear the switch markers from `seed-day` on and `cut/storecut.json`, then rerun.
   [journal/2026-11-26-the-12-01-switch-to-overture-11-18-0-mapped-not-built.md](journal/2026-11-26-the-12-01-switch-to-overture-11-18-0-mapped-not-built.md)
4. **Merge branch `horizon-guard` after the 12-01 switch, and before 12-28 whatever happens (as of 11-27 21:30).**
   `world_publish.daily` publishes no day past seed + 64 and exits 1 (`--past-horizon` overrides); the loop's publish
   warns 7 days before. world-1101 ends 2027-01-04 (warns from 12-28), so if the cutover aborts it is needed by then.
   29 tests; merged cleanly onto main at 11-27. Open: days joined from the old world after a late switch are judged by
   the new seed. [journal/2026-11-27-the-horizon-guard.md](journal/2026-11-27-the-horizon-guard.md) (on the branch)
5. **Judge the power-throttling trial on 12-02 (as of 11-30):** per engine key (`engines.json` "cpu s", "total s")
   and per step (`steps.json`) for 11-29/11-30 (`high`) against 11-28/12-01 (`default`), plus the slow cores'
   share in each day's `cores.csv`; the compare script is not written yet. Then leave the result in
   osmium-windows-fast's README "Cause 3", "who is affected" (a scheduled headless pipeline), and decide the bare
   line of `data/qos.txt`.
6. **Release day (12-01 at the earliest):** redraw the share card (`python design/project_card.py && python
   design/render_share_card.py`, in a loop gap), look at `docs/img/share-card.png`, commit. From then on the 11:15
   `site` run redraws it when the world has a day in a later month (first automatic redraw 12-02, headless Edge
   under Task Scheduler unchecked) (as of 11-27).
   [journal/2026-11-10-idea-share-previews-for-links.md](journal/2026-11-10-idea-share-previews-for-links.md)
7. **Share previews, after the 12-01 switch (as of 11-27 20:20):** rerun `node cloudflare/test/parity.mjs docs
   https://sc-data.comentality.com/` (4,091 of 4,091 on 11-27). Live since 11-27; the daily `site` run deploys the
   Worker (`wrangler.jsonc`), the way back is `wrangler.static.jsonc` (`cloudflare/README.md`, "Share previews").
8. **The city run's clean-up, after the 12-01 switch** (its condition is met: 11-27 to 11-30 published cleanly; as of
   11-30). "docs/ and config/ are as deployed; nothing to do", no data commit: `run.py`'s `update`/`download`/`count`/`backfill`, their tests,
   `schedule-add.ps1`, README's Scheduling part, `WD.quiet`'s wait and `data/cities.paused`; decide
   `kk-SCOpenQuests-planet` on the way (owner, 11-26: "handoff the further cleanup").
   [journal/2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md](journal/2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md)
9. **Overture 12-16.0, the first unattended monthly release:** the watcher prepares it (`narrow`, `propose`, `auto`, the
   judge: `claude-opus-5-5` at high effort), the operator gets only exceptions; switch on 2027-01-01 (as of 11-26; owner,
   about 12:05: "on first of the month we switch it").
   [journal/2026-11-26-the-overture-release-tool.md](journal/2026-11-26-the-overture-release-tool.md)
10. **The Map tab as a navigation tool, after the 12-01 switch** (as of 11-27; owner chose it 10:45): Overture outlines
   down to cities as one PMTiles file on sc-data, MapLibre, a tap gives the chain of places. Its sentence was reworded
   on 12-01 (owner): "the 147 cities with … history back to 2017; other places are counted daily". Design:
   [design/topics/the-map-tab-a-navigation-tool.md](design/topics/the-map-tab-a-navigation-tool.md)

## Parked

One line each in [BACKLOG.md](BACKLOG.md): the world's monthly backfill (release 2) and doing it on several machines,
retiring the Python tile store, a native Windows osmium, the StreetComplete checks' follow-ups, other validators' backlogs, the blog, ended-place pages and
successor links, the performance review's leftovers, and statistics on a map.

## Where things are

- [journal/](journal/README.md): history, append-only; a code comment citing `HANDOFF, "<phrase>"` resolves with
  `grep -rn '<phrase>' journal/`.
- [DESIGN.md](DESIGN.md): settled design, an index of [design/topics/](design/topics/); `DESIGN.md, "<heading>"`
  resolves there. Not under `docs/`: that folder is the published site.
- [BACKLOG.md](BACKLOG.md): parked ideas and later work.
- [REPIN.md](REPIN.md): moving to a new StreetComplete version.
- [DATA-FORMAT.md](DATA-FORMAT.md): the published JSON.
- [HARDWARE.md](HARDWARE.md): hardware for a daily world count (written 11-06).
- [PRIOR-ART.md](PRIOR-ART.md): related work.
- `tools/overture_release.py` and `tools/overture_switch.py`: their docstrings are the procedures.
