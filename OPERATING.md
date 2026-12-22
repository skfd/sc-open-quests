# Operating the world day

How to run, watch, stop, resume and repair the daily world count. This file holds what stays true from day to day;
what is true *today* (a trial, a hold, a check due, the switch tonight) is in [HANDOFF.md](HANDOFF.md), and why
things are the way they are is in [design/topics/](DESIGN.md) and [journal/](journal/README.md). As of 2026-12-01.

The loop's own rules (L1–L30) and its markers table are in
[design/topics/the-world-loop-in-rust-what-it-must-keep.md](design/topics/the-world-loop-in-rust-what-it-must-keep.md)
§1–7; this file is the operator's view of them.

Shorthand used below:

- **CUT** = `.scratch/planet-cut/`, where the store and its marker files live.
- **DD** = `.scratch/planet-day/world-days/<D>/`, the open day's work folder.
- **W** = the live world folder, named by `data/world.json`. Since the 12-01 switch's `adopt` (12-01 23:34) it is
  `.scratch/planet/world-2026-11-18.0` (before: `world-1101`); never hard-code it.
- **The loop** = `tools/stream/planet_store_day.py`.
- **The log** = `logs/planet-store.log`. Each run also writes `logs/planet-store-<YYYYmmdd-HHMMSS>-<pid>.out` with its
  prints, child output and tracebacks: look there when the log ends without saying why.

## 1. The daily picture

Times are local; the triggers are fixed at -05:00, so they move an hour against summer time. Checked against Task
Scheduler on 12-01.

| Task | When | What it runs | Log | Limit |
|---|---|---|---|---|
| `kk-SCOpenQuests-overture` | 09:30 | `python tools\overture_release.py watch` | `logs/overture.log` | 6 h |
| `kk-SCOpenQuests-inputs` | 11:15 | `run.py inputs`: the Europe clip and the planet diff, the notes dump, the backups of facts and gated days, `check-release`, then `site` | `logs/inputs.log` (its `site` output too) | 3 h |
| `kk-SCOpenQuests-planetstore` | 14:45 | the loop, no arguments: every day the store lacks, gated, then `run.py site` | the log, then `logs/site.log` | 12 h |
| `kk-SCOpenQuests-spend` | hourly | `tools/spend_breaker.py` | `logs/spend.log` | 10 min |

Gone: `kk-SCOpenQuests-planet` (the monthly planet job) was unregistered on 12-03 with its code and the loop's wait
for it (owner: not needed; [design/topics/the-planet-job-monthly-with-clips.md](design/topics/the-planet-job-monthly-with-clips.md)).
`kk-SCOpenQuests` (the city run) was deleted 11-26, and the one-off `kk-SCOpenQuests-d1window` is gone.

- Every task runs under `conhost.exe --headless`, so **Task Scheduler's "last result" is always 0**: read the logs, not
  the result. A command rewritten for the planetstore task must keep the `conhost.exe --headless` front.
- Only the inputs task can be rebuilt from the repo (`schedule-inputs-add.ps1`, as Administrator). The planetstore,
  overture and spend tasks exist only in Task Scheduler: see each with `schtasks /query /tn <name> /v /fo list`;
  exported definitions are in `~/Code/.task-backups`.
- `schedule-add.ps1`/`schedule-remove.ps1` belong to the retired city run
  ([design/legacy-city-run.md](design/legacy-city-run.md)).

## 2. A healthy day

The 11-29 day, from the log, shortened (the day's part, 14:48 to 16:31, is kept whole as
`tests/fixtures/planet-store-2026-11-29.log`):

```
14:45  planet store run started; binary ...tilestore.exe copied
14:48  == day 2026-11-29: diff 5191 on generation 27; the world at 2026-11-28T00:00:00Z; check against europe-2026-11-29.osm.pbf
14:52  world prepare 2026-11-29: 219 s; {...}
14:57  update 5191: exit 0 in 303 s
15:11  engine room: tier 1: most 4 at once, waited 16 s summed (128 engines)
15:32  engine room: tier 2 old: most 4 at once, waited 18 s summed (127 engines)
15:53  engine room: tier 2 new: most 4 at once, waited 19 s summed (127 engines)
16:06  engine room: notes: most 4 at once, waited 9 s summed (128 engines)
16:09  world finish 2026-11-29: 4324 s; {...}
16:13  gate 2026-11-29: PASS; 19 of 32 cities equal in every quest and measure; open quests clip 19,351,658, world 19,351,680 (+22); worst city 0.00384%; missing []
16:18  subcmp generation 28: exit 1 in 49 s            <- exit 1 is normal for subcmp
16:18  subcmp: interior 14005, same 13968, differ 32, only planet 5, only clip 0
16:18  why: 37 of 37 explained; extra ways [...]
16:31  compact: exit 0 in 774 s                        <- an outlier; usually far shorter
16:31  punch skipped: 216 GiB free (it runs under 60)
16:31  == day 2026-11-29 done: generation 28; the world at 2026-11-29T00:00:00Z
16:31  facts: exit 0 in 13 s; [facts] world 2026-11-29: 27,774,803 rows, 1,813,275 places, ...
16:31  planet store run ended: 1 days
16:44  publish: exit 0 in 728 s (logs/site.log)
```

What to look for:

- **`== day D done`** is the line that says a day was taken. world_day's own `day D done: {...}` is only finish's timing.
- **The gate line says PASS**, `missing []`. Since 11-27 the margin has been +12 to +22 with the worst city under
  0.004%; the bar is 0.1% in total and per city.
- `only clip 0` and `why: N of N explained`.
- No `STOPPED:`, `waits:` or `failed for memory` line; the engine room says "most 4 at once" with seconds of waiting.
- Typical times: the day done 16:30–16:55, published 16:44–17:11, the publish 12–16 min. finish takes 4,300–5,700 s.
- Free disk after a day: about 180–216 GiB.
- From 12-01 (the 11-30 hazard fixes): world_day's own lines (such as `tilestore rows`) are in the log, not only in
  the `.out`; the ended line counts the days done, even after a stop; no `RUNNING.gone-*` is left in CUT.

**`logs/site.log`, healthy:** the world publish first (`[world] ... N gated days A..D`, `verify: 0 mismatches over ...`,
`plan: N files to upload ...` (about 60,000 a day), `[spend] ok: ...`, `uploaded D (v ...)`,
`check: 0 mismatches over latest.json and 40 files at https://sc-data.comentality.com/`), then either
`site: docs/ and config/ are as deployed; nothing to do` and `pushed`, or a deploy ending `[cloud] site deployed: ...`
and `site done`. A new day alone does not redeploy the site: its numbers go to sc-data. `publish: exit 0` in the loop's
log can be a no-op; the proof of a publish is `uploaded D` in site.log.

**Exit 0 does not mean a day was taken.** Each of these ends the run with exit 0 and no STOPPED:

- `held: ...HOLD says ...; no day taken`
- `paused: ...PAUSE says ...; no day taken or resumed`
- `store and world at D, generation G: no diff to D+1 on disk yet; done for now`
- `day D not taken: N GiB free on the store's disk, and a day needs 115 ...; no STOPPED, done for now: free X GiB and the next run takes it`
- `day D: the world's notes end at ... and no newer notes dump is in the store yet; done for now`
- `another run holds ...RUNNING (...): not starting`
- `not now: ... No STOPPED written, ...; the next run resumes the day at its gate` (not enough memory for the gate)

## 3. Stopping, holding, resuming

All four markers live in CUT.

| File | Means | Written by | Removed by |
|---|---|---|---|
| `HOLD` | No day is taken or resumed. A running day finishes. Not a failure. | a reader (`tools/stream/store_lock.py`, text `<iso> pid <pid>: <reason>`), `overture_switch.py cutover`, the owner | its writer; a reader removes only its own |
| `PAUSE` | A running day stops at its next checkpoint (an engine start, a room wait, a step, just before the update), exit 0, no STOPPED, its work kept. No day taken while it exists. | a person | a person |
| `STOPPED` | The last run failed. Every run refuses (`refusing: ... says ...`, exit 1) until a person deletes it. Text `<iso> <reason>`. | the loop's `stop()` only | **a person, once the reason is understood** |
| `RUNNING` | A run is moving the store; readers wait. Text `<iso> <pid>`. | the loop, created exclusively as its first act | the loop's `finally`, always |

**To stop before the next day:** write `HOLD` with a line saying who and why. The running day finishes.

**To stop a running day:** write `PAUSE` with the reason. The day stops at its next checkpoint (about a minute in the
11-26 proof); running engines finish and keep their output, nothing is killed. There is no checkpoint inside the
snapshot, `prepare`, the store's update, the gate or the store's checks, so a PAUSE there waits for the step to end.
PAUSE has been tested through mocks only, not through the real task.

**To start a run by hand:** `schtasks /Run /TN kk-SCOpenQuests-planetstore` (same command, same 12 h limit). Or from the
repo root, detached: `python tools/stream/planet_store_day.py [--max-days N] [--no-wait] [--console]`; `--no-wait`
skips the start-up waits (inputs lock 1 h, the dead city run 3 h). A start beside a live run
refuses by itself.

**To resume after a stop:**

1. Read `STOPPED` and the log's `STOPPED: <reason> (remove ...STOPPED once it is understood)` line; the `.out` has the
   traceback.
2. Fix the cause (section 4).
3. Delete `STOPPED` (and your own `HOLD` or `PAUSE`). If you remove someone's stale HOLD, copy its text to
   `.scratch/anomalies/HOLD-<date>.txt` first.
4. Check free disk (115 GiB for a new day) and commit charge (section 4, "Memory").
5. `schtasks /Run /TN kk-SCOpenQuests-planetstore`.

**How a day resumes.** The state is three clocks: the store (`store.json`), the node file (`planet.loc.state`) and the
world (`W/world.json`).

- Store at D, node file at D-1: `== day D: resuming (the store at generation G, the world at ...)`. The world is put
  back from `DD/before/`, then finish runs again from `day.pkl`, skipping every step whose output has a `done.json`; if
  `DD/finished` exists it goes straight on to the gate. A late stop costs 18–35 min, not the whole 2.8 h finish.
- All three at D, DD there with `finished`: `== day D: the store's checks and compaction, resumed`.
- Any other mix stops: `not a state a day starts or resumes from`. That needs a person and the design topic.
- A run that finds a `RUNNING` whose pid is dead logs `... left by a run that is gone (pid N): taking over`, ends that
  run's python, java, tilestore and osmium leftovers (`orphans: ...`), and goes on.
- `SCOQ_DAY_CACHE=0` ignores every `done.json` and redoes the day's steps.
- A resumed day writes no `steps.json`, and **skips the 115 GiB disk check**.

Even after a stop inside a day, the run's `finally` removes RUNNING, logs the ended line and runs the publish for
what is already gated.

## 4. When it goes wrong

Each entry: what you see, why, what to do. "Then resume" means the five steps in section 3.

### The gate fails

- **You see:** `STOPPED: the world's gate for D failed: X of 32 cities equal, open W against C (r%), worst city ...,
  missing [...] (see DD/gate/gate.json)`. No real gate FAIL has happened yet.
- **Why:** the 32 European cities' counts in the world differ from the engine run on `europe-D` by more than 0.1%, or
  a city is missing.
- **Do:** read `DD/gate/gate.json` per city. Margins that move inside the bar are known and harmless: ways near the
  Austrian border aging into a 4-year resurvey (Bratislava), a city whose world cell runs in another time zone (Sofia),
  and 11 known cell-against-city differences from the seed. If the failure follows a change, undo that change first
  (section 5, "The 11-26 speed-ups"). **Accepting a failed gate is the owner's call**, not a session's: once the
  owner agrees, set `"ok": true` in `DD/gate/gate.json`, delete STOPPED and start; a passing `gate.json` there makes
  the run skip the gate and go on (`planet_store_day.py`, `one_day`). Write down why in the journal.

### A file the engines need is missing

- **You see:** `STOPPED: world finish D failed: SystemExit: engine failed (1), see ...\engine.log`, and in that
  engine.log a `FileNotFoundException`. On 11-27: `.scratch/planet/world-places/files/f0/cells/f0c0.json`.
- **Why:** something the live world points to was deleted to free disk. world-1101's `files/*/cities.json` named all
  2,244 cell boundaries under `.scratch/planet/world-places/files/*/cells`, and `plan.json` pointed into `geo/` there.
  world-2026-11-18.0 points only into itself and `.scratch/world-places/2026-11-18.0/geo/` (checked 11-27).
- **Do:** put the files back (on 11-27 from W's own `files/*/cells`, 3.2 MB), then resume. **Before deleting anything
  under `.scratch/planet` or `.scratch/world-places`, grep W's small files (`files/*/cities.json`, `plan.json`, the head
  of `places.json`) for the path.**

### Disk

- **No day taken:** `day D not taken: N GiB free ... done for now`. A new day needs 115 GiB free (75 for its low
  point, plus tilestore's 40 GiB floor). Nothing frees space by itself; free some (section 6, "Freeing disk") and the
  next run takes the day.
- **`STOPPED` at `compact` or `update` with exit 101, "under the disk floor: nothing written":** tilestore's
  `update`, `compact` and `loc build` refuse under 40 GiB free. Nothing was written, so the store is whole. Free space,
  delete STOPPED, start: it resumes "the store's checks and compaction". Exit 101 is Rust's code for any panic, so
  read the message in the `.out`: every tilestore refusal exits 101. `loc advance` has no floor check (the comment
  beside `DISK_FLOOR_GB` in the loop says it has).
- **`IOException: There is not enough space on the disk` in an engine:** usually hard links that pin old rows. On 11-21
  `.scratch/planet/checkpoint/<date>/` held links to every `world.bin` (about 54 GB), which the loop then replaced. The
  checkpoint tool now removes its links after upload and refuses `link` without room; any other hard link into W pins
  rows the same way.
- **`punch` runs for hours:** it runs only when free disk is under 60 GiB after the day's work is deleted
  (`punch (N GiB free, under 60)`). Why it is slow (about 0.5 s a range) is not understood. It can be paused like any
  step; dead ranges wait for the next punch.

### Memory and the commit charge

- **You see:** `engine room: <key> waits: N GB commit left, 8 kept back, ...` lines and no engine starting; after an hour
  with none of ours alive, `STOPPED` with `no room in the commit charge for <what> after N min ...`. Or
  `not now: ...` at the gate (exit 0, it resumes at the gate next run). Older: `hs_err_pid*.log` in the repo root
  saying "G1 virtual space".
- **Why:** Windows' commit limit (RAM plus page file, about 110 GB) is what runs out, not free RAM. Old Claude sessions
  (about 0.3 GB each; 54 of them held 16 GB on 11-24), Docker Desktop and WSL, browsers, and anything run beside the day
  take it. The gate's europe-central engine peaks about 27 GB.
- **Check:** committed against the limit (`Get-CimInstance Win32_OperatingSystem`, or Task Manager's "Committed"), and
  the biggest processes.
- **Do:** close finished sessions and other big processes; end stray `grep`, `du` or `find` by PID (TaskStop leaves
  their children running). Stop Docker Desktop if you must (`docker desktop stop`), but **start it again before 11:15**
  or the inputs fail. Then resume; on a tight day start the run with `WORLD_T2_WORKERS=2` in its environment.
- An engine that fails for memory is run once more at 8 g by itself (`engine room: <key> failed for memory at N g ...;
  once more at 8 g`, the failed log kept as `engine-failed.log`). Running engines are never killed, by design.

### The inputs are missing

- **You see:** `no diff to D+1 on disk yet; done for now` long after 11:15, or `STOPPED: no Europe clip of sequence S
  to check day D against (they age out after 14 days)`.
- **Why:** the 11:15 `run.py inputs` failed. Most often Docker Desktop was not running (osmium runs in Docker): the
  fetch fails at the osmium step. Read `logs/inputs.log` (`ERROR: inputs: fetch europe, ... failed`).
- **Do:** start Docker Desktop (`docker version` answers within seconds), then `python run.py inputs`. For days with no
  clip, `python ../osm-extracts/osm_extracts.py fill europe` builds each missing dated clip from the day before's file
  plus one diff (about 7 min a day; filled clips have passed as gate oracles). Then start the loop.
- The loop pins every Europe clip ahead of the world's clock in `~/Code/.osm-data/europe/pins.json` and unpins it once
  its day is gated; unpinned clips expire after 14 days. Never delete files in `~/Code/.osm-data` by hand.
- `day D: the world's notes end at ... and no newer notes dump is in the store yet; done for now` is not a failure: the
  next dump (fetched by the inputs) lets the day go. Expect a small step in the gate's margin the day a new dump is cut in.

### The publish failed or published nothing

- **You see:** `publish: exit N ...` or `publish: not done (...); python run.py site makes up for it` in the log; in
  site.log one of `FAILED: ...`, `MISMATCH ...`, `world publish FAILED (exit N); sc-data keeps the day it had`,
  `site: N GB of commit left; the next run`, `site: ..., but another run holds pipeline.lock; the next run`,
  `site: the checkout is on <branch>, not main`.
- **Why it doesn't hurt the day:** the publish never stops a day. The 11:15 inputs run and the next loop run both run
  `site` again.
- **Do:** fix the cause and run `python run.py site`. Keep the main checkout on `main`: `site` refuses elsewhere, and it
  **pushes main** every time, even when nothing deploys. Never deploy a dirty `docs/`.
- `FAILED: N files is past DAY_CAP 200,000`: a normal day changes about 60,000 files (the day after an Overture switch
  about 16,000 more). Look at the plan (`python tools/world_publish.py upload --print`) and use `upload --full` only if
  it is meant. Losing `.scratch/world-publish/work/bucket.json` causes this: the next plan is a full re-upload (about
  1.1 M files, about $5).
- `.scratch/world-publish/work/daily.lock` left by a killed upload: delete it only when no `daily` is running (it goes
  stale after 12 h anyway).
- Deletes are capped at 2,000 (`--max-delete`). Ended places' files stay in the bucket, frozen (`keep_gone`);
  `--delete-kept` removes them.
- Every upload to `sc-data` must carry `Cache-Control`, or Cloudflare's cache rule doesn't cache it and every read is
  an R2 read.

### The spend breaker tripped

- **You see:** `sc-data.comentality.com` answers nothing, publishers refuse R2 writes, `logs/spend.log` says tripped,
  `~/.config/sc-open-quests/spend-breaker.json` exists. Cloudflare's budget emails come at $10, $25 and $40.
- **Why:** R2 spend this month, priced from Cloudflare's analytics, reached $40 (it warns at $20). Usually a runaway or
  full re-upload.
- **Do:** find what spent; when it is safe, `python tools/spend_breaker.py --reset` (the owner's call; it refuses while
  the estimate is still past the line, unless `--force`). [design/topics/spend-breaker-50-a-month-at-most.md](design/topics/spend-breaker-50-a-month-at-most.md)

### Silent for hours

- **The log says nothing for an hour or more:** a long step is not necessarily hung. Tier 2 logs per group, and
  `python tools/stream/day_metrics.py report` shows step times against earlier days. A step at 2x its median and over
  300 s gets a `watch: <step>: N s, X times its median ...` line at the end of the day. That rule misses a day that is
  slow at ordinary volume.
- **Steps take many times longer with no error, then carry on:** the laptop went into Modern Standby (Windows System
  log: Kernel-Power, "entering Modern Standby"). Nothing to do; keep it plugged in and awake. The loop holds no
  keep-awake (owner, 11-27: "No").

### Exit 1 with no STOPPED

A read that fails before a day is taken (`store.json`, the diff list) exits 1 on purpose and writes no marker; the next
run tries again. Read the `.out` traceback. One known trap: the loop reads `logs/scheduler.log` (the dead city run's
log) with no existence check, so **deleting that file makes every run die before RUNNING**, unless `--no-wait`. Keep
it until the city run's clean-up.

### The engine is not the world's (the engine guard)

- **You see:** `no day taken or resumed: the installed engine <id> ... is not the one world-... was seeded with (<id>,
  ...) and no line in data/engine-neutral.json declares it count-neutral with it. No STOPPED, done for now`. No
  marker is written and nothing is half done; the run ends with 0 days and publishes as usual. Every later run says
  the same until the cause is gone.
- **Why:** each day recounts only what the diff touched, so an engine that counts differently would turn the world
  into a blend of two logics ([design/topics/engine-fixes-ride-the-monthly-reseed.md](design/topics/engine-fixes-ride-the-monthly-reseed.md)).
  The seed wrote its engine into `<world>/world.json` (`engine`); the loop compares the installed one with it before
  every day, also before resuming one.
- **Look:** `python tools/stream/engine_guard.py status` (the world's record, the installed engine, the verdict; exit
  1 when a day would be refused).
- **Do:** one of three. The install was a mistake: copy the saved install back (section 5). The change was proven to
  move no count: declare it (`engine_guard.py neutral --by ... --why ... --proof ...`, section 5), commit
  `data/engine-neutral.json`, and the next run takes the day. The change moves a count: put the old install back and
  keep the change for the reseed on the 1st.
- **The guard itself is wrong** (it refuses an engine nobody changed): write `ENGINE-GUARD-OFF` beside the store
  (`.scratch/planet-cut/`), its text who and why. The loop then says `engine guard: off (...)` at each run's start
  and checks nothing. Delete the file when the cause is found. `SCOQ_ENGINE_GUARD=0` does the same for a run
  started by hand.
- `engine guard: <world> has no engine record (seeded before the guard): not checked` at a run's start: the world
  was seeded before 2026-12; `engine_guard.py adopt` (section 5) arms it.
- `no day taken or resumed: engine guard: no engine installed in ...`: `engine\gradlew.bat installDist` was
  interrupted or the install folder is gone; install it and the next run goes on.

### A new StreetComplete release

`STOPPED: the newest quests file is ..., the world's is v64.1.json: a new StreetComplete release means a reseed`. A repin
([REPIN.md](REPIN.md)) puts a new `data/quests/v*.json` in place; the world then needs a reseed, not a day. REPIN.md's §6
still describes only the city run's recount.

### The world's 64-day horizon

A world counts area quests correctly only up to 64 days after its seed (`AREA_DUE_DAYS`). world-2026-11-18.0 (seeded 12-01) ends 2027-02-03; world-1101 ended 2027-01-04.
Branch `horizon-guard` makes the publish warn 7 days ahead and refuse past it; until it is merged nothing on main
checks. A successful Overture switch reseeds and moves the horizon.

### Two runs of the same day are not byte-equal

Expected: a day's new place sets are numbered differently from run to run, and tilestore's `v_*` context files come out
in HashMap order. Compare up to numbering, never byte for byte.

### The Overture judge failed

`logs/overture.log` shows rows whose judge runs failed (on 11-26, a usage limit). Unjudged rows wait for the next
`watch`, which retries daily; `watch` exits 3 while rows wait for the judge and 2 when rows wait for a human. It opens
one operator session only when the judge leaves exceptions.

## 5. Changing code or binaries

**Never beside a running day** (14:45 until the publish line): no builds, no tests, no engine runs, no `cargo build`,
no DuckDB, and no `grep`, `du` or `find` across `.scratch` or `~/Code`. Work in the gap after the publish, or under
HOLD. Reasons:

- The day's worker processes (in `world_tier2.rectangles`, `notes_day.notes_table`, `notes_day.hidden_files`), its
  lazy imports and its child scripts load Python from disk mid-day, so an edit on main under `tools/` or to `run.py`
  can reach the running day.
- `gradlew installDist` replaces the engine the loop starts. (The loop does not rebuild the engine itself; only the
  legacy `count` and `places.py` do.)
- Builds and tests take commit charge the day's engines need.
- The loop copies `tilestore.exe` to `.scratch/planet-day/tilestore-daily.exe` at its start, so a rebuild doesn't
  touch the running binary, but its memory still counts.

**Swapping loop code, the engine or tilestore between days:**

1. Write HOLD; wait for `== day D done`, the publish line and `RUNNING` gone, with no STOPPED.
2. Merge; run the tests of the touched files.
3. Engine: copy `engine/build/install/sc-open-quests-engine/` aside, then `engine\gradlew.bat installDist` (JDK 21,
   Android Studio's jbr). tilestore: keep the old `tilestore/target/release/tilestore.exe`, put the new one there.
4. Delete HOLD, start the task.
5. Check the next gate and `day_metrics.py report`. **One change per day**, so a failed gate has one suspect.

Undo: copy the saved install or exe back and revert the merge.

**An engine change has two paths, and the engine guard holds the loop to them**
([design/topics/engine-fixes-ride-the-monthly-reseed.md](design/topics/engine-fixes-ride-the-monthly-reseed.md)):

- **It moves no count** (a speed-up, a refactoring, a licence file): prove it equal on real data first (the engine's
  `--dump-state` rows, `replayday.py` on `.scratch/r1/eu`), then install it between days as above, and in the same
  HOLD declare it, or the next run takes no day:
  `python tools/stream/engine_guard.py neutral --by <who> --why "<what changed>" --proof "<data, tool, result>"`
  (from the world's seed engine to the installed one), then commit `data/engine-neutral.json`. The identity comes
  from the sources, so the proven build in a worktree and main's rebuild of the same sources have the same one:
  `engine_guard.py id --install <worktree>/engine/build/install/sc-open-quests-engine` prints it, and
  `neutral --to <that id>` can be committed on the branch before the merge. If main's rebuild then comes out as
  another engine (the merge brought more than was proven), the guard refuses it. `engine_guard.py status` before
  deleting the HOLD must say `same` or `neutral`.
- **It moves a count** (a corrected port, a fixed geometry rule): it waits for the reseed on the 1st. Merge it and
  run `installDist` in the gap before `overture_switch.py cutover`; the cutover keeps the engine's identity before
  its first count and writes it into the new world's `world.json` after the seed (and fails if the engine was
  replaced in between). Nothing is declared.
- Any change under `engine/src/main` or to the engine's build files gives a new identity, a comment too: the guard
  cannot know what a change does, so every installed change is declared or rides the reseed. A rebuild of unchanged
  sources, a copy of the install, and the scripts' line ends do not change it. The JDK is not part of it.
- **A world seeded before the guard** has no record and is not checked. Arm it once, between days, while the
  installed engine is still the one it was seeded with (check: `git log <the adopt's commit>..HEAD -- engine/src
  engine/build.gradle.kts` and the install's file times against the seed's date):
  `python tools/stream/engine_guard.py adopt --by <who> --why "<why this is the seed's engine>"`.
  It refuses a world that has a record: there is no command that blesses a changed engine.

**The 11-26 speed-ups, each undone by itself:** the `points` fix by copying
`.scratch/perf-review/tilestore-before-points-fix.exe` over the exe; the memory rule with `SCOQ_ROOM_SIZED=0`; the
pools with `WORLD_FILE_POOL=1`; the engine's area index with `-Dopenquests.areaIndex=false` in the engines' options
(or the saved install in `.scratch/perf-review/engine-install-before-perf-1126/`); the relation cache with
`-Dopenquests.relationCache=false` in tier 2's options (`world_day.py`).

**Worktrees:** some worktrees' `.scratch` hold junctions into main's (`r1`, `world-places`, ...). Unlink them before
`git worktree remove`, and never delete through them.

## 6. Routine procedures

- **Overture release, monthly.** The 09:30 watcher prepares each new release (`narrow`, `propose`, `auto`, the judge,
  `apply` into a staged registry; the live one is untouched) and opens an operator session only for exceptions. The
  switch to it is on the 1st, after the loop's publish: `tools/overture_switch.py prepare | cutover | adopt | status
  <R>`. Start `cutover` detached: `python tools/detach.py logs/switch.log . .scratch/overture/.venv/Scripts/python.exe
  -u tools/overture_switch.py cutover <R>`. It writes HOLD and takes about 4.5 h; then `adopt <R>`, commit what it
  names, and the owner lifts the HOLD. **Abort rule:** a step fails, or `compare` is not reached by about 23:00: leave
  the HOLD and don't run `adopt`; the old world stays live, and a rerun resumes at its markers. After the new world's
  gate passes, the old world's `world.bin` files (and, for world-1101, `.scratch/planet/world-places/files/*/cells` and
  `geo/`) can go. Never pull over `data/overture/world`; releases expire from S3 after 60 days. Procedures in the tools'
  docstrings; story in [journal/2026-11-26-the-overture-release-tool.md](journal/2026-11-26-the-overture-release-tool.md).
- **Backups.** `run.py inputs` backs up the facts and the gated days daily (`tools/archive_backup.py --only facts`,
  `--only world`; `--check` compares; `--only place-ids` after a registry change) to the private bucket
  `sc-open-quests-archive`, never deleting. Restore gated days with `rclone copy r2:sc-open-quests-archive/world <W>`.
  `data/place-ids/registry.tsv.gz` is the only copy of the random place ids: back it up, never regenerate it.
- **The world state checkpoint (monthly).** Under HOLD with no run: `python tools/state_checkpoint.py upload
  --from-world` (the loop stands still about 1.5 h); confirm with `state_checkpoint.py list` ("whole"). Don't use
  `link` on this disk. Its "uploaded N files" count is wrong for multipart copies: trust the size check.
- **Freeing disk.** Ask the owner before deleting anything your session didn't make. Check what W points into first
  (section 4). Used before: old logs, early check clips (`.scratch/planet-day/clip-*`), `.scratch/world-publish/site`
  (schema 1), finished agents' worktrees (junctions unlinked first), old regional extracts with `osm_extracts.py prune
  <region> --keep 1 --keep-days 0` (never ontario, europe, planet or notes). A day's own `before/` holds about 56 GB
  until the day ends.
- **A StreetComplete repin:** [REPIN.md](REPIN.md). `python run.py check-release` (run by the inputs) opens the GitHub
  issue "Repin to StreetComplete vX.Y" once.
- **The site on Cloudflare** (Workers, R2, share previews, rollbacks): [cloudflare/README.md](cloudflare/README.md).
  Its line saying `run.py update` publishes is out of date: `run.py site` does.
- **Checks against StreetComplete:** `tools/oracle_check.py` and `tools/app_check.py`, by hand, not scheduled
  ([design/topics/checking-counts-against-streetcomplete.md](design/topics/checking-counts-against-streetcomplete.md)).
- **The planet history file** (rare, on demand; nothing refreshes it since the planet job went on 12-03):
  `osm-extracts fetch planet-history --download` (about 155 GB,
  resumable: run the same command again). A recut of the store from it takes about 1 h 45 min and peaks about 287 GiB of
  disk; there is no store between the delete and "scut done".

## 7. Commands

From the repo root.

| Command | Does | Commits / pushes / deploys |
|---|---|---|
| `python tools/stream/planet_store_day.py [--max-days N] [--no-wait] [--console]` | the world day (section 3) | through its final `site`: yes |
| `python run.py inputs` | Europe clip and diff, notes dump, backups, `check-release`, `site` (redraws the share card when the world has a day in a new month) | yes |
| `python run.py site [--force] [--no-push]` | `world_publish.py daily` (place files to sc-data), then deploys `docs/` only if `docs/` or `config/` changed since `data/site-deployed.json`; `--force` deploys anyway; `--no-push` commits only | pushes main always |
| `python run.py history` | rebuilds `docs/data` from `data/archive` and `data/archive-world`, up to `config/city-files.json`'s day | no |
| `python run.py check-release` | refreshes `docs/data/sc-releases.json`; opens the repin issue once | no |
| `python tools/world_publish.py daily \| upload [--print] [--full] [--delete-kept] [--max-delete N] \| verify \| check \| cors` | the place files on sc-data | R2 only |
| `python tools/cloud_publish.py [--dry-run] [--check]` | `rclone sync docs/` to R2, then `wrangler deploy` | deploys |
| `python tools/stream/engine_guard.py status` | the world's seed engine, the installed one, the verdict; exit 1 when a day would be refused. Also `id`, `neutral`, `adopt` (section 5) | no, but `neutral` and `adopt` only between days |
| `python tools/stream/world_gate.py <W> <D> [--clip ...] [--out DIR]` | a gate by hand (four engines; only in a gap); exit 0 PASS, 1 FAIL | no |
| `python tools/stream/day_metrics.py report` | step and engine times against earlier days | no |
| `python tools/facts.py world [--force]`, `facts.py verify --sample N` | the facts for gated days | no |
| `python tools/spend_breaker.py --status \| --reset` | the hosting spend breaker (exit 2 while tripped) | no |
| `python tools/detach.py <log> <cwd> <cmd...>` | starts a command fully detached: anything past a session's 2 h background limit | — |
| `tools/overture_release.py ...`, `tools/overture_switch.py ...` | the Overture release and switch (section 6) | `adopt` prints what to commit |

Legacy commands (`download`, `count`, `backfill`, `update`; `planet` was removed 12-03) are in
[design/legacy-city-run.md](design/legacy-city-run.md).

## 8. Switches

| Switch | Effect |
|---|---|
| `HOLD`, `PAUSE`, `STOPPED` in CUT | section 3 |
| `ENGINE-GUARD-OFF` in CUT (its text the reason), `SCOQ_ENGINE_GUARD=0` | the engine guard checks nothing (section 4, "The engine is not the world's") |
| `data/engine-neutral.json` (committed) | engine changes declared count-neutral; written by `engine_guard.py neutral` (section 5) |
| `data/qos.txt` (gitignored) | power throttling for the day's processes: `<YYYY-MM-DD> <mode>` for a run started that day, else a bare `<mode>`; `high`, `default` (also no file) or `off`. `SCOQ_QOS` overrides it |
| `WORLD_T2_WORKERS` | tier 2 engines at once; the loop sets 4 unless the environment already has it; 2 on a starved day |
| `WORLD_FILE_POOL` | file-step workers, 4; 1 is the old loop |
| `SCOQ_DAY_CACHE=0` | ignore every reuse marker; redo the day's steps |
| `SCOQ_ROOM_SIZED=0` | fixed engine heaps (the pre-11-26 rule) |
| `SCOQ_HEAP_WAIT_MINUTES` | how long the engine room and the gate wait for memory, 60 |
| `TILESTORE_READ_INDEX=load`, `TILESTORE_READ_PAYLOADS=serial` | read by the `tilestore` binary itself, not the loop: every `read` loads its indexes whole and reads its payloads one after another in key order, as before 12-03 (`--index`, `--payloads`); unset is mapped and ordered; the PBFs are the same bytes |
| `SCOQ_T2_PAIRED=0` | tier 2 in two phases, every D-1 engine and then every D engine, as before 2026-12-21; unset (or anything else) counts a group's D-1 and D in one engine launch, the default since speed step 6 |
| `SCOQ_READ_BLOBS=zlib6\|raw` | tier 2's reads write their PBF's blobs at zlib level 1 when unset (the default since 2026-12-05, `tilestore read --blobs zlib1`; larger files until each group's engine has run, the same rows); `zlib6` passes nothing (the old default, the same bytes as before the flag); `raw` writes blobs not deflated; any other value stops the run at its start |
| `data/world.json` | which world is live; `adopt` flips it |
| `data/inputs.lock`, `data/pipeline.lock` | pid locks of `inputs` and of `history`/deploy; a stale one is cleared by the next run |
| `data/site-deployed.json` | the last deploy's trees; deleting it forces a deploy |
| `~/.config/sc-open-quests/cloudflare.env` | the Cloudflare token and account id the publishers need |

`OSM_DATA_DIR` does **not** steer the world day: the loop and the gate hard-code `~/Code/.osm-data`. `JAVA_HOME` only
partly does: the day's tier 1, tier 2 and notes engines take it from the environment when it is set (Android Studio's
jbr otherwise), while the gate's engines (`run.engine_env`) and `overture_switch.py` always use the jbr.

## 9. Paths, and what never to delete

| Path | What | Delete? |
|---|---|---|
| CUT`store/` | the planet tile store | **never** |
| `.scratch/planet-day/planet.loc`, `planet.loc.state` | the node file and its clock | **never** |
| DD (`before/`, `day.pkl`, `finished`, `gate/`, `work/`) | the open day: what a resume reads; `before/` is the only copy of D-1's world | **never while a day is open**; the loop removes it when the day ends |
| W`files/`, `plan.json`, `places.json`, `world.json` | the live world | **never** |
| W`days/<D>/gate.json` | what makes a day "gated" for publish, facts and backup | **never**; daily data is kept |
| W`days/<D>/{day,engines,steps,qos}.json`, `cores.csv` | the day's record; heaps are sized from `engines.json` | never |
| `.scratch/planet/world-1101/counts/`, `days/` | the old world's counted days; the rest of it was deleted 12-16 | no |
| `.scratch/planet/diffs-keep/` | every daily diff, hard-linked so osm-extracts' prune can't take them | no |
| `.scratch/world-publish/work/bucket.json` | what sc-data holds | no: losing it means a full re-upload |
| `data/place-ids/registry.tsv.gz` | the only copy of the place ids | **never** |
| `data/archive/`, `data/archive-world/`, `config/regions.json`, `data/cities/` | look legacy, but `site` → `history` and the gate's four regions read them | no |
| `logs/scheduler.log` | the dead city run's log, still read by the loop | not until the city run's clean-up |
| `data/cities.paused` | kept on the owner's word (11-27) until the clean-up | not until then |
| `~/Code/.osm-data/` | the shared store; only osm-extracts writes it | never by hand |
| `.scratch/oracle/<city>`, `.scratch/planet-day/clip-*`, old `logs/*.log` | check work and old logs | yes, in a gap |

## 10. Known gaps

Things this file had to correct elsewhere, still to fix at the source (as of 12-01):

- The loop's docstring still says `WD.quiet` waits out the city run's window; `quiet()` has waited for nothing since
  11-27.
- `run.py site`'s help says a new gated day deploys the site; `site_due` deploys only when `docs/` or `config/` changed.
- `schedule-inputs-add.ps1` mentions the city run's 17:15 UTC slot.
- [HARDWARE.md](HARDWARE.md)'s Disk section is the 11-06 plan, not the machine today.
- Four tools' docstrings hard-code `world-1101` (`facts.py`, `archive_backup.py`, `rename_places.py`,
  `world_publish.py`); `archive_backup.py`'s omits `--only place-ids`.
- The 11-30 hazard fixes are H1–H5 and H7–H9 in the design topic; H6 (an engine kill reaches only `cmd.exe`, and a
  sibling's `hs_err` file can be taken for this engine's) is still open, left for the Rust loop.

## 11. Prerequisites of the machine

What the world day and its tasks need on a machine, as of 12-01. Each item names the code that needs it.

| Need | Used by |
|---|---|
| Windows (Task Scheduler, `conhost.exe --headless`, Windows disk APIs in tilestore) | everything scheduled |
| Python 3.14 with `requirements.txt` installed globally (no venv) | the loop, the publish, the facts, the tests |
| `timezonefinder` (not in `requirements.txt`) | `tools/world_cells.py` (a plan, at a reseed) |
| JDK 21: Android Studio's bundled JBR at `C:\Program Files\Android\Android Studio\jbr` | the engine; the gate and the switch use this path whatever `JAVA_HOME` says |
| The engine installed: `engine\gradlew.bat installDist` | every engine run |
| Rust (MSVC) and `cargo build --release` in `tilestore/` | the store; the loop copies the exe at start |
| Docker Desktop, running before 11:15 | osmium, through osm-extracts (the Europe clip) |
| osm-extracts at `~/Code/osm-extracts` (the owner's, not public) and its store `~/Code/.osm-data` | the inputs, the Europe clips, the diffs, the notes dump |
| `.scratch/overture/.venv` with DuckDB 2 | `overture_release.py`, `overture_switch.py` |
| rclone and node on PATH; `npm install` in `cloudflare/` (wrangler) | `cloud_publish.py`, `world_publish.py`, `archive_backup.py` |
| `~/.config/sc-open-quests/cloudflare.env` (`CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`); rclone's R2 keys are derived from it, no rclone config | every R2 write and the deploy |
| `gh`, logged in | `run.py check-release` (the repin issue) |
| The `claude` CLI, logged in, and Sky Session Claude's `SessionCli.exe` | the Overture judge and its operator session |
| The four scheduled tasks (section 1); three exist only in Task Scheduler, exports in `~/Code/.task-backups` | the daily runs |
| An Android emulator with the app (optional) | `tools/app_check.py` |

**Not written down yet:** standing the store and the world up from nothing on a new disk (a planet history file, `tilestore
scut`, `loc build`, a seed, the gated days restored from the archive bucket). The pieces are in section 6 and in
[design/topics/the-planet-cut-designed.md](design/topics/the-planet-cut-designed.md) and
[design/topics/the-world-state-store.md](design/topics/the-world-state-store.md); the whole sequence has never been
run as one procedure.
