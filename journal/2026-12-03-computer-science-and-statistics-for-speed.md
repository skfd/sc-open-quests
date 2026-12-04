## Computer science and statistics for speed (2026-12-03, 00:53-02:00; owner: "think what computer science, statistics etc can be applied to this project to speed it up")

Read-only: nothing built, run or installed. Read: HANDOFF, the 11-26 performance review, BACKLOG, the kept days'
`steps.json`, `engines.json` and `day.json` (11-24 to 12-01, world-1101), the tail of `logs/planet-store.log`,
`tilestore/src/read.rs`, `world_day.rect_rows`. Five read-only agents read the engine, the world day and the tile
store, the row files and the counts, the engine's launch and its state, the proof conventions and the read path.
**Every saving below is a guess unless it says measured.** The plan drawn from this:
[design/topics/speed-after-release-1-the-build-plan.md](../design/topics/speed-after-release-1-the-build-plan.md).

- **Owner (01:20): "record and plan the build".** Read as: write this down and plan it; nothing is built yet.

### Found on the way: 12-02's day was not taken

- `[2026-12-02T14:45:02] day 2026-12-02 not taken: 87 GiB free on the store's disk, and a day needs 115`. 12-02 was to
  be the first day on world-2026-11-18.0. 12-01 17:15 had 182 GiB free; the switch's new world took the rest. 89 GiB
  free on 12-03 01:35, so 12-03's 14:45 run is refused the same way unless about 28 GiB is freed.
- **The band between 60 and 115 GiB frees nothing by itself:** a day is taken at 115 free (`DAY_NEEDS_GB` 75 plus
  `DISK_FLOOR_GB` 40, `planet_store_day.py:66-71`), the punch runs under 60 (`PUNCH_BELOW_GB`) and only inside a taken
  day. 12-01's `steps.json` shows pack 0 at 232.59 GiB with 166.74 live (65.9 dead) and pack 28 at 63.65 with 52.98
  live (10.7 dead); every punch since 11-27 was skipped (181 to 216 GiB free). What a punch would give back is not
  known: on 11-18 it freed 13 GiB in 3,396 s, and it failed twice (11-18, 11-19).
- What the docs say can go: the old world's `world.bin` files (about 54 GB) with `world-places/files/` and `geo/`,
  but only after 12-02's day passes its gate on the new world (they are the rollback): a circle, the owner's to cut.
  Also kept on the owner's word: P3's rehearsal data (28.6 GB, "the three traces"), `.scratch/gbe` (6 GB),
  `.scratch/r1/eu`. Nothing was deleted.

### What the records say (measured)

- **The incremental day costs about what a full count costs.** 12-01's day: 8,675 s (11-28 to 12-01: 7,476, 6,201,
  7,411, 8,675). The switch's full count of the world on the same evening: 9,080 s, after a 3,447 s cut. A day's diff
  changes 4.6 to 6.3 million keys and 1.3 to 1.9 million of about 2 billion rows.
- **The machine is half idle over the day:** cores busy 37.8% (fast) and 47.5% (slow) on 12-01 (565 samples).
- **12-01 by step:** world finish 6,419 (tier 2 reads 1,841, tier 2 engine 1,695, tier 1 605, tier 2 delta 390,
  counts and note quests 377, cover 305, store context after 285, engine files 231, touched and rects 213, member
  ways 167, rectangles 155), update 834 (find 367, rule 238, write 159), prepare 583, loc check 181, gate 244; then
  the publish 1,122 s. `rmtree` of the day's work 193 s beside compact.
- **Tier 2's reads, their own split** (`engines.json["reads"]`, 256 reads, 1,692 s of their own time on 12-01):
  `secondsTiles` 1,176 (69%: the index load, the payload reads and the tile decode, not split further), `secondsMerge`
  214, `secondsWrite` 303 (the zlib level 6 blobs and the file). 19.2 GB of PBF written, 1.05 million tiles read.
  Each `tilestore read` loads the whole `idx-G.npy` (`npy::load_idx`, `fs::read`; 24 B a row, about 0.77 GB) and the
  relation index, reads payloads one seek after another (`read.rs:162`), and Python runs the reads one at a time
  (`world_day.py:440`).
- **The reads doubled when the engines went four at a time:** 11-24 and 11-25 (about 1.5 engines at a time): 1,009 s
  and 978 s for 11.0 and 9.2 GB a side; 11-28 to 12-01 (four at a time, the 11-26 memory rule): 1,873, 1,786, 2,769,
  1,692 s for 8.0 to 9.6 GB a side. `.scratch/anomalies/t2-reads/NOTES.txt` (11-23) had it: 46-48 s per GB with 0-1
  engines beside a read, 84 with four. Tier 2 is CPU-bound; the reader and the engines share the threads.
- **f127 is the longest read every day:** 43 to 56 s for a 25 to 37 MB PBF (57,991 rectangles on 12-01); its engine
  spends 37 s of 81.5 s starting up. Not explained.
- **The engines' start-up, inside `main` (JVM boot not included), 12-01:** notes 291 s of 439 s summed (66%), tier 1
  389 of 911 (43%), tier 2 old 982 of 4,438 (22%), tier 2 new 826 of 4,004 (21%): 2,488 s of 9,792 engine-seconds.
  It is the group's own files (boundaries, parts), which are the same for a group's old and new side, and the same
  for a plan file's tier 1 and note runs. 512 JVMs a day; no class-data archive, nothing long-lived.
- **Tier 2's CPU:** 25,353 and 25,369 CPU-seconds for 4,438 and 4,004 engine-seconds (about 6 threads an engine);
  quests 737 + 644 s, areas 824 + 726, main pass 1,015 + 955 (nodes and ways decode with it).
- **The engine room still makes engines wait:** tier 2 old 993 s summed, new 1,431 s (12-01, four at once at most).
- **Tier 2 runs every old side, then every new side** (`rect_rows` called twice): two phases of 128 engines.
- **The publish builds everything daily:** 168 s of build on 12-02 with no new day to publish.

### The ideas, by what they apply

- **Amortising fixed cost (the engine's life).** A class-data archive for the JVM; one launch for both sides of a
  tier 2 group with the boundaries and parts loaded once; tier 1 and the note run of a plan file in one launch;
  later, workers that take a queue. `count()` is already callable in-process and resets its clock each call
  (`Main.kt:137-293`, `:206`); the system properties read at class init differ between tier 1/notes (`areaPass=false`)
  and tier 2 (`areaPaddingM`), so those two kinds cannot share a JVM; old and new of a group can.
- **No encoding at a boundary that lives a minute.** The read writes zlib 6 blobs that the engine inflates and decodes
  with protobuf a minute later; the engine accepts raw blobs (`Pbf.kt:41`). Further off: the store's columns handed to
  the engine's columnar node store without PBF at all (decode was 736 s of 3,349 engine-seconds on 11-25).
- **An index loaded once.** A batch or serving read; payloads sorted by pack and offset and read at queue depth.
  Never a memory-mapped pack (the punch's lesson); the index is not a pack.
- **Cost that follows the change (incremental view maintenance, log-structured merge).** Each day scans every row to
  count (214 s), rewrites the row files (tier 1 243 s, the delta's passes and rewrite 390 s), holds 56 GB of hard
  links in `before/`, and rebuilds and hashes 1.13 million places to upload about 60,000. Counts as yesterday's plus
  the rows that entered and left plus the DUE rows whose `due` falls in the day (a bucket per day: a calendar queue);
  row files as an unchanging base plus small daily runs, merged at the monthly reseed, which already rewrites
  everything. The Rust branch has ported `count`, the tier 1 rewrite and the delta (`SCOQ_RUST_ROWS`) with the same
  whole-file design.
- **Critical path and a resource-constrained schedule.** Serial steps beside idle cores: the 11-26 items not built
  (tier 1's engines beside the cover, the note engines beside the delta, `tilestore ways` dropped after an assert),
  `loc check` and `subcmp` beside the finish. The gate cannot run beside it: 27 to 48 GB heaps, and the commit charge
  is what binds. Largest group first with the ingest still in group order (rule L15).
- **Dependency tracking for the publish.** A place file changes only when its own (place, quest) pairs changed, which
  `events/<D>.npz` already holds; the children files also move with the 28-day window. Packs by id prefix (11-26).
- **For the backfill (release 2, parked):** months counted coarse to fine (ten Januaries, then halving the gaps, a
  bit-reversal order), each point exact, so a usable decade exists after about a day of 12 to 17; one sweep of a
  file's history writing all 118 slices instead of 118 `time-filter` passes (share unknown: read the Berlin
  rehearsal's `timings.json`); jobs ordered by file inside a pass so one engine loads a file's polygons once.
- **Statistics, around the counts and never in them** (the rule: published counts cover every quest, exactly):
  - a cost model: each step's seconds regressed on the day's size (changed keys, rectangles, km², GB read); the
    intercept is the cost that does not follow the change, and a change is judged against the model, not against
    another day (days ran 6,201 to 8,675 s in one week);
  - the power-throttling trial (Next 3) has two days an arm: compare paired per engine key (CPU seconds per MB of map
    data), not day totals;
  - the heap from a quantile of an engine key's history given its input size, in place of 1.5 times the three-day
    peak;
  - control limits on step times (median and spread of the kept days), so a compact at 55 times its median is said by
    the report;
  - `verify` samples the same 2,000 places every day (`world_publish.py:595`, seed 1): a seed from the day covers
    about 60,000 in a month for the same cost.
- **Looked at and left:** sketches and sampled counts (the exact rule); dropping tier 2's old side (it is the splice,
  rejected 11-13: the delta form is a paired difference, the recount's own disagreements cancel); GPUs (measured cap
  2.2x); an R-tree in place of the grids (not where the time is); a bitmask of quests by key and the JVM flags
  (measured, no gain); cells wholly inside a polygon answering without the ray test (exact, but `Polygon.contains`
  was 8.5% of one pass); the update's 834 s (nobody has profiled it: no proposal).

### Moved out of HANDOFF.md on 12-03 (verbatim; the days are done)

- From "World dailies (as of 11-30 17:10)": 11-28 (generation 27) done 16:55, gate PASS +12 (worst city 0.00177%),
  published 17:11; 11-29 (28) done 16:31, PASS +22 (0.00384%), published 16:44, its compact 774 s (55x its median);
  11-30 (29) done 16:52, PASS +22 (0.00177%), published 17:07, tier 2's reads 2,950 s (2.3x). 106 GB free on 12-01
  23:35.
- **12-01 (generation 30), the first run under them [the loop's hazard fixes], checked 12-01 18:20:** done 17:15
  (8,675 s), gate PASS +18 (0.00177%), published 17:34; world_day's own lines are in `planet-store.log`, the ended
  line says `1 days`, no `RUNNING.gone-*`.
- From "Switched to Overture 11-18.0 (as of 12-01 23:37)": Cutover 18:29-23:32 (storecut 3,447 s, count 9,080 s, seed
  4,531 s), its gate PASS +11 (worst city 0.00177%, missing []); compare at 12-01 against world-1101: 216 of 1,676
  cities differ, worst one quest (0.009%); 762 places only in the old world (815,171 more old-only "parts" are empty
  `city:fNcN-N` names with no rows); 1,093 places move over 1%. adopt 23:34 (two ended region files kept), committed
  770c69ce2, place-ids backed up.

### Corrections and three more measures (12-03, about 01:40; after a review of the entry above)

- **"The incremental day costs about what a full count costs" compares a day with one step.** The switch's rebuild
  was the cut 3,447 s, the count 9,080 s and the seed 4,531 s: 17,058 s. A day (8,675 s) is about half a rebuild,
  and about the rebuild's count step alone. The aim stands: the day's change is under a thousandth of the rows.
- **"Tier 2 is CPU-bound" was a reading; the cores, measured** (`world-1101/days/2026-12-01/cores.csv`, a sample
  every 15 s): during tier 2 (15:44-16:40, 209 samples) fast cores 74% busy, slow 84%; before it (14:50-15:44) 18% and
  28%; after it (16:40-17:15) 15% and 27%. So tier 2 has little room left and the reader does compete with the
  engines, and the other 5,300 s of the day run on about a fifth of the machine: the room for running steps side by
  side is outside tier 2.
- **12-01's tier 2 on the clock:** old side: reads 15:44:15-16:00:10 (955 s), engines done 16:10:35; new side: reads
  16:14:07-16:28:45 (878 s), engines done 16:40:09. The reads end about 60% of the way through a side, so about 40%
  of a side's 9.6 GB of PBF waits for its engine at the worst: about 4 GB as zlib 6 (reckoned, not measured).
  Raw blobs would make that 8-12 GiB of disk for a while, not "a few GiB"; zlib level 1 costs no disk and needs no
  engine change.
- **The candidates for the disk, measured:** P3's rehearsal data 28.1 GiB (30,221 files): with 88-89 GiB free that
  is 117, two over a day's bar, and 12-01 ended 13 GiB lower than it began (195 to 182), so the second missed day
  would be refused again. The old world's 128 `world.bin` files: 52.7 GiB, no other hard link (to about 141 free).
  `gbe` is 6 GB in its worktree's `.scratch`, not main's, and is needed for its merge.
- **What must stay if the old world's rows go:** `world-1101/days/` (12-01's `steps.json`, `engines.json`, `day.json`
  and `cores.csv` exist only there; the new world's `days/` has `engines.json` for 11-14 to 11-30, joined, so the
  heaps of its first days are sized from history, and only `gate.json` for 12-01).

### The disk: asked, answered, 32.2 GiB freed (12-03, 01:45-01:55)

- **Asked as a wizard (about 01:45):** what may be deleted so 14:45's run takes a day (P3's rehearsal data, the old
  world's row files, both, nothing), and whether this session deletes the old world's `world.bin` files itself this
  evening once the first day on the new world has passed its gate. **Owner: "P3 rehearsal data (Recommended)" and
  "Yes, tonight (Recommended)".**
- **Before deleting, the P3 figure was found wrong:** the folder's names sum to 28.1 GiB, but 291 files (3.1 GiB)
  have a name outside it and 80 names are second names inside it, so deleting it frees 23.1 GiB: 111 free, under the
  115. Nothing was deleted on that answer.
- **The old experiment folders in `.scratch` were sized** (the live ones skipped: `planet`, `planet-cut`,
  `planet-day`, `world-places`, `world-publish`, `overture`, `r1`, `store`): `tiles` 32.2 GiB (newest file 11-16),
  `stream` 17.1 (11-14), `switch` 15.2 (live: the name layer; 3.1 would be freed), `rectgroups` 6.3 (11-17),
  `storecheck` 6.1 (11-17), `world-de` 1.5, `t2-probe` 1.0, the rest under 1 each. Only experiment scripts point at
  `tiles`, `stream` and `storecheck` (`tilecheck/chain-z.sh`, `overpass/bench.sh`, `europe-*.sh`, a usage line).
- **Asked again (about 01:50), several answers allowed:** `.scratch/tiles` (32.2 GiB), P3's data (23.1), `.scratch/stream`
  (17.1), `rectgroups` with `storecheck` (12.4). **Owner: ".scratch/tiles, 32.2 GiB (Recommended)"**, that one only.
  So P3's data stays.
- **Deleted (01:52):** the 17 data folders of `.scratch/tiles` (`ref`, `s12`, `s13`, `s13-z14`, `s13-z15`, `s13-z16`,
  `store`, `store-rs`, `store-rs-germany`, `store-rsc`, `store-rsu`, `store-rsw`, `store13`, `store14`, `x12`, `x13`,
  `x13n`): the 11-12 to 11-16 stores of the smaller-tiles measurement, which is settled (the store stays at z14).
  No junction or link inside. Its scripts, logs and `storecmp-*.json` (41 small files) were kept. **Free 87.7 ->
  119.9 GiB.** `tools/stream/tilecheck/chain-z.sh` and `overpass/bench.sh` now point at stores that are gone.
- **What that buys:** 14:45 on 12-03 should take 12-02's day with about 3-5 GiB to spare (the 11:15 inputs add a
  1.6 GiB Europe clip first). A day ends about 13 GiB lower, so 12-03's day is refused in the same run.
- **This evening, scheduled for 18:30 in this session** (a one-time reminder, "Old world's rows go after 12-02's
  gate"): if 12-02's day was taken, its gate passed, its publish line is there and nothing is running or stopped,
  delete `world-1101/files/*/world.bin` (128 files, 52.7 GiB, no other hard link) and nothing else; `world-1101/days/`
  stays. Otherwise delete nothing and say why. Then 12-04's run has room for the days that are behind.

### The build starts (12-03, 02:00; owner: "ok go ahead with build")

- **Owner (about 02:00), after the plan and its three open points with a proposal each: "ok go ahead with build".**
  Read as: build, and the three proposals stand until the owner says otherwise (the paired tier 2 launch in the
  Python loop, the step reordering as rules for the Rust loop; rows and counts after the Rust loop is merged; stage 0
  now, the engine guard before the paired launch).
- **Decided before the fan-out (02:10):**
  - Nothing is installed before 12-03's 14:45 run: that day is the first on the new world and its own change. The
    build happens on branches in worktrees; main's `tilestore.exe`, the engine's install and the loop's code stay as
    they are today.
  - The disk is the limit on the build too: 118.1 GiB free at 02:09 (the page file grew to 24 GB), 115 needed at
    14:45. Each worktree's build folder and proof files are deleted when its proof is done.
  - Stage 0's tool is a new file the loop does not import (`tools/stream/day_model.py`), so it can go to main at
    once; `day_metrics.py` is not touched by it.
  - The read's blob option is off unless `SCOQ_READ_BLOBS` is set, and with the default the new binary's PBF must
    be the old binary's byte for byte; the class-data archive is used only when its file exists.
- **Fanned out, three agents, each in its own worktree (02:15):** stage 0's tool (0a, 0d, 0e, 0f) on the kept days'
  records; the read's finer timers and `--blobs zlib6|zlib1|raw` (0b, 1a) with the proof on the rehearsal store and
  timings on the planet store; the class-data archive (2a) with the JVM's boot measured on main's install, read-only.
  Not started: the engine's job list (2b), which needs a Gradle build; it waits for the disk.

### The disk again: another project's Overpass import (12-03, 02:17-02:30)

- **The read's agent held its build at 02:17: free disk had gone 117.4 -> 116.0 GiB with nothing of its own
  written.** 118.1 at 02:09, 112.9 at 02:19, 110.4 at 02:24. No process showed the writes; the three new worktrees
  were 0.2 GiB each (cut at 4623edc71, the commit the session began at, not at main's head).
- **Found (02:22): Docker's disk file, `AppData/Local/Docker/wsl/disk/docker_data.vhdx`, 46.6 GiB and growing.** A
  container `brave_noyce` (`wiktorn/overpass-api:v0.7.62.11`, created 02:13:49) rebuilds an Overpass database from
  `.osm-data/ontario/ontario-2026-12-01.osm.pbf` into the volume `osm-extracts-overpass-ontario`: another project's
  work (no session of this project started it; the peer session with a shell running was layer-kit's). Not touched.
  Its `/db` was 5.4 GB at 02:25 and the import was still running.
- **Asked as a wizard (about 02:25), several answers allowed:** `.scratch/stream` (17.1 GiB), `rectgroups` with
  `storecheck` (12.4), P3's data (23.1), nothing. **Owner: ".scratch/stream, 17.1 GiB (Recommended)"**, that one only.
- **Deleted (02:27):** `.scratch/stream/europe-west/` and `probe-delta/` (the 11-09 to 11-14 stream prototype's days
  and checks; no junction or link inside); its six small files kept (`areacheck.py`, `housetrace.py`,
  `housetrace.txt`, `ring.py`, `ring.txt`, `seedsame.py`). **Free 109.1 -> 126.2 GiB.** `tools/stream/europe-*.sh` now
  point at days that are gone.
- The read's agent was told its floor is relaxed (about 1 GiB for an hour, deleted after). A check of the disk is
  set for 13:45, an hour before the run.
- **For the plan:** the world day's 115 GiB bar is on a disk other projects fill without notice (Docker's file only
  grows; the page file went from 21.5 to 24 GB since 11-25). Stage 4b's saving of the 56 GB in `before/` is worth
  more than its seconds.

### Stage 0's tool, merged; what the kept days say (12-03, 02:15-02:40)

`tools/stream/day_model.py` (`model`, `limits`, `cores`, `qos`, `publish`; each takes `--json`) and
`tests/test_day_model.py` (9 pass), merged into main at 5b7393116: a new file the loop does not import, it only
reads. Built by an agent in a worktree (removed after the merge). Its findings on the real records:

- **model (0a): the kept days cannot yet split the wall into a fixed part and a part that follows the change.**
  11 days fitted (left out: 11-14, 11-22, 11-24, 11-26, 11-27 with no `steps.json`; 11-16, 11-21 resumed). Summed
  over the steps the fixed cost reads 6,554 s of a median wall of 10,030 s (65%), bracket 6,326 to 8,426, but 6,326
  of it is steps where no line holds, counted whole, and the wall's own line says 0 s (0 to 554): the two disagree
  and the tool says so. The days mix regimes (six are catch-up runs, only four ran four engines at once). Lines that
  held: update 668 s median, 97 fixed, follows km²; cover 211, 50 fixed, follows tiles read; notes 83, 51 fixed;
  counts and note quests 558, 29 fixed, follows changed keys. Tier 2's reads, engines and delta, both store contexts
  and the gate follow no size measure in these days. Days from 12-02 on, all in one regime, will say more.
- **limits: 18 flags.** 11-29's compact 774 s (limit 73) and 11-30's tier 2 reads 2,950 s (limit 2,630) come out,
  as they should. Two level shifts, not outliers: `loc check` about 23 s before 11-25 and about 180 s since;
  `prepare: old ways` 83 s to about 160 s on four of the last five days. Neither has been looked at.
- **cores (0f), fast % / slow % busy:**

  | Day (mode) | Before tier 2 | Tier 2 | After tier 2 |
  |---|---|---|---|
  | 11-28 (default) | 19.7 / 28.2 | 84.1 / 89.0 | 15.8 / 26.9 |
  | 11-29 (high) | 42.4 / 35.6 | 92.0 / 86.5 | 27.5 / 18.4 |
  | 11-30 (high) | 40.1 / 32.9 | 91.6 / 87.2 | 37.1 / 23.2 |
  | 12-01 (default) | 18.3 / 28.0 | 74.7 / 83.9 | 15.5 / 26.6 |

  Inside a tier 2 side on 12-01: 85/92 while the reads go, 68/80 with engines only. The other parts are reckoned by
  laying their seconds end to end: cover 3/10, member ways 8/13, touched and rects 4/12, tier 1 48/59, gate 56/73.
- **qos (0e), the power-throttling trial: it cannot tell, and there are two leads that point opposite ways.**
  - The engines' own clocks lean slower under `high`: CPU seconds 4-10% more in every phase (tier 2 per MB 1.07 and
    1.10), total seconds 1.15-1.18; only the note engines' total seconds (1.18x, every pair of days across the arms
    agreeing, inside-arm pairs 1.00 and 1.01) stand clear of the days.
  - The serial steps lean faster under `high`: the fast cores are about twice as busy outside tier 2, and the high
    days' steps ran at 0.45-0.64 of the default days' (old ways 0.45, cover 0.51, world prepare and update 0.57,
    tier 1's rewrite and engine files 0.64). The days: 6,201 and 7,411 s (high) against 7,476 and 8,675 (default).
    The days differ in size, so this is the days compared as much as the modes.
  - Two days an arm: one arm landing wholly on one side of the other happens 1 time in 3 by chance. And `high` is
    the throttling opt-out and a lower priority together, so the trial cannot say which acts.
  - **What would settle it:** alternate the mode by day for about ten more days (`data/qos.txt` takes a dated
    line), then `day_model.py qos` again, with the model's size line for the serial steps. The owner's trial, the
    owner's file: proposed, not changed.
- **publish (0d), 12-01, 1,122 s:** build 250 (pairs 43, `place/` 103, `children/` 53), verify 311, upload 502
  (46,050 files), check 11, history 23, git 3, cloud 16. Medians of the five uploading runs: build 237, verify 280,
  upload 368, total 909. A run with no new day still builds for 146-168 s. So `verify` is as large as the build, and
  the upload is the largest part: packs (stage 5) aim at the right place.
- **Not done:** the group count and PBF MB into `day.json` and the model wired into `day_metrics.py report` both
  touch files the loop imports; they go in with an install. `finish: tier 2 engine` in `steps.json` is tier 2's wall
  less the reads, not engine time.

### The read's timers and blobs, built and proven; the class-data archive, built and found small (12-03, 02:15-02:55)

Two more agents, each in its own worktree; both worktrees are removed, the branches kept and renamed, the small
proof files copied to main's `.scratch/speed/read-blobs/` and `.scratch/speed/engine-cds/`. Neither branch is merged.

**Branch `speed-read-blobs` (8b26a4280; stages 0b and 1a).**

- `tilestore read --blobs zlib6|zlib1|raw`, default zlib6, for `read` only (`pbf::blob_as`; `at` keeps zlib 6). The
  stats gain `blobs`, `secondsIndex`, `secondsKeys`, `secondsPayloads` (tiles and the relation store),
  `secondsRelPayloads`, `secondsDecode`; the four parts sum to `secondsTiles`, which keeps its meaning.
  `world_day.read_blobs()` passes `--blobs` only for `SCOQ_READ_BLOBS=zlib1|raw`, checked at import so a wrong value
  stops the loop before a day is taken; `day_metrics.store_reads` sums the new parts and keeps tiles and parts on
  the `longest` rows; `tilecheck/blobcmp.py` is new. Tests: Rust 10 pass (3 new), `test_day_metrics` 7,
  `test_day_cache` 15, `test_world_day` 6.
- **Proof, all equal:** the old binary against the new one with no flag, by sha256: 16 of 16 rehearsal groups, 9
  planet groups (11-17's kept boxes on generation 30) and one made up. zlib1 and raw against zlib6, blob by blob,
  types and inflated bytes in order: equal on all 16 + 9; `pbfcmp` equal on three. Not done: an engine run on a
  zlib1 or raw file.
- **Measured on the planet store, alone, five warm rounds, medians:**

  | group (zlib6 MB) | `secondsWrite` z6 / z1 / raw | `seconds` z6 / z1 / raw |
  |---|---|---|
  | f11 (287) | 2.01 / 1.04 / 0.81 | 4.22 / 3.26 / 3.04 |
  | f8 (262) | 1.75 / 0.88 / 0.65 | 3.57 / 2.73 / 2.49 |
  | f6 (233) | 1.59 / 0.82 / 0.62 | 3.63 / 2.86 / 2.66 |

  zlib1 takes 49% off the write, raw 61%; the files are 1 : 1.064 : 2.22. Against 12-01's 303 s of write that is
  about 150 s for zlib1 if it holds under load. **zlib1 is the one: raw buys 35 s more for files twice the size.**
- **The index load is about 0.4 s a read** (0.35-0.45; 0.63 the first time), whatever the group: about 100 s of
  12-01's 1,176 s of `secondsTiles`, reckoned. The process's own start and exit are another 0.3-0.5 s a read. So a
  batch read (1b) is worth about 200 s a day, not more.
- **Cold, the payload reads lead, and most of that is the relation store:** over ten first reads (50.5 s) payloads
  20.6 s (the relation store 14.0), write 11.9, index 6.5, merge 6.2, decode 5.0; on repeats payloads fell to 2.3 s
  of 33.8. That points at 1c (payloads sorted by offset and read at depth) as much as at 1b.
- **12-01's reads cost 1.08 ms of `secondsTiles` a tile, 4 to 15 times what a read costs alone:** the rest is what
  runs beside them. f127 is not explained (12-01's boxes are gone; stand-ins with 10,000 to 16,000 rectangles read
  in 2-4 s); it held 17% of the day's rectangles, so it is probably long by tile count. The next day on this binary
  says, from the `longest` rows.

**Branch `speed-engine-cds` (e0e7d4c47; stage 2a and the JVM's boot, 0c in part).** Measured on main's install,
read-only, the machine idle, `-Xmx4g`, 10 runs each, interleaved:

| Run | Wall without / with the archive | CPU without / with |
|---|---|---|
| `java -version` | 0.08 s | 0.09 s |
| engine `help` | 0.18 / 0.13 | 0.19 / 0.12 |
| a note run (empty PBF, Bremen's notes and parts) | 1.04 / 0.86 | 3.82 / 3.52 |
| Bremen 21 MB, no area pass | 6.23 / 5.84 | 79.9 / 80.6 |
| Bremen with the area pass | 10.79 / 10.35 | 150.6 / 151.9 |

- **The JVM's boot is small: 0.1-0.2 s.** The plan's "512 starts" was never the cost; the engines' own start-up
  (the group's boundaries and parts, 2,488 engine-seconds on 12-01) is. A note run takes 1.0 s alone and 2.8 s
  (median) inside a day: the rest is the other engines beside it.
- **The archive saves 0.15-0.18 s a start** (resolved only on the note run: less in 10 of 10): 75-90 engine-seconds
  a day, less in wall. Below the plan's guess (0.3-1 s). The JBR has no base archive, so it is a static one
  (`-XX:DumpLoadedClassList`, `-Xshare:dump`); 2,225 of 2,483 classes came from it; not used at heaps of 32 g or
  more; a stale archive is not silent (`[warning][cds] ...`), though the run and its output stand.
  `tools/engine_cds.py` (`make`, `check`, `drop`), wired into `stream.engine`, the note engines and
  `run.engine_env`, inert until `make` is run; 13 tests. **Not installed and not planned: too little for a step
  added to every engine install. The branch is kept.**
- **Better, measured but not wired in: `-XX:TieredStopAtLevel=1` (the first compiler only).** The note run: 0.22 s
  less wall (10 of 10) and CPU 3.31 -> 1.17 s; the 6 s run: wall the same, CPU 78.9 -> 54.7 s. With four engines at
  once the CPU is what the others wait for: tier 1 used 5,602 CPU-seconds on 12-01 and the notes 1,216. A flag in
  `JAVA_OPTS` for tier 1 and the note engines only (tier 2's long runs need the second compiler); it cannot move a
  count. To measure on a real plan file's tier 1 input before it is proposed for an install.
- Output equality here is not byte equality: two plain runs already differ in the snapshot's `runSeconds` and the
  dump's record order. With those set aside, every run with the archive equals one without.

**The disk, unexplained (02:30-02:55):** free went 126.0 (02:30) -> 109.5 (about 02:50) -> 108.0 (02:53) -> 140.6
(02:54) and stayed (141.1 at 02:56). Docker's file is not sparse and stood at 49.4 GiB; the import had ended (its
server container up since 02:31); the agents' worktrees held 0.2 GiB each; no process showed the writes. About 30
GiB was held by something for an hour and given back. So `.scratch/stream` need not have gone; the margin is 26 GiB.

### Moved out of HANDOFF.md at 03:05 (verbatim): the power-throttling trial's Now item

- **Power-throttling trial on the world day: its four days run 12-01 (as of 11-30 17:30).** `tools/stream/qos.py`
  sets the day's processes off power throttling when `data/qos.txt` (gitignored) says `high`, and records each
  process (`logs/qos/<run>-procs.csv`), the cores (`W/days/<D>/cores.csv`, `qos.json`) and each engine's CPU seconds.
  11-28 default (1,899 processes, 0 set), 11-29 high (2,055 set, 0 failed), 11-30 high (2,048 set, 0 failed), 12-01
  default, then the bare `default`. python.exe reads `below normal` on both modes (Task Scheduler's default), so `high`
  changes throttling only, not priority. Way back: edit that file, or `SCOQ_QOS=off`. Judged on 12-02 (Next 5).
  [design/topics/the-world-day-off-power-throttling.md](design/topics/the-world-day-off-power-throttling.md)

### The handoff after the build (03:05)

HANDOFF's Now says the disk (141 GiB free, a day needs 115), its Next 10 what is built and the two installs in
order, its Next 3 the trial's verdict, and "Waiting on the owner" the proposal to alternate the mode by day.
Nothing was installed and nothing built on main but `day_model.py`; no build or install starts before the 14:45
run and its publish.

Also cut from HANDOFF.md at 03:10, verbatim, to keep it short:

> About 30 GiB came and went between 02:10 and 02:54, unexplained (another project's Overpass import ran
> in Docker then). 12-03's

> 12-01's run under them was checked. A day stopped before 11-30 and resumed after reruns its
> cover (H7; slower, same result).

> past it the home page fails with error 1103). Telegram showed a neighbourhood link right
> (owner, 20:35): its number, "As of Nov 27", and the site card.

### After the review (03:02 by the clock; the two headings above saying 03:05 and 03:10 were written about 02:58-03:00)

- **The run takes every day due** (`planet_store_day.py`, `--max-days` 40, `days()` loops on `one_day`): 12-02's
  and 12-03's days in one run, about 2 h 25 min and a publish each, so the loop is idle about 20:15, not at 18:30,
  and the disk is then at about 115 GiB, the bar itself. The old world's rows therefore have to go before 12-04
  14:45. Reminders added at 22:30 and 12-04 09:00 beside 18:30 (which re-checks at 20:30).
- The check list's "11:15 `site` run deployed the new `docs/places`" cannot be true on the evening of the first day:
  it is checked on 12-04 after 11:15, and is pending until then, not failed.
- **Installs wait for the owner's word.** "ok go ahead with build" was taken to cover building and proving; a swap
  in the live loop is asked first (my reading, not the owner's words). Not on 12-03's evening in any case: that gap
  has the point of no return and the old rows' deletion.
- Asked in the session's closing message, not by a wizard: a pending wizard would hold the session's reminders
  until it is answered.
- Stale lines fixed: the plan's heading and DESIGN.md's index line ("nothing built"), HANDOFF's "(Next 8)" for the
  city run's clean-up (it is Next 6), the Parked list.

### The owner's three answers (12-03 03:05: "do all of them yeah")

Put to the owner at 03:03, in the session's message: (1) "May a session install `speed-read-blobs` on its own?";
(2) "If a run refuses a day for disk again, may P3's rehearsal data (frees 23.1 GiB) or `rectgroups` + `storecheck`
(12.4 GiB) go?"; (3) "Power-throttling trial: alternate the mode by day for ten more days?" The answer, whole:
"do all of them yeah". Read as three yeses to the questions as worded, no wider.

- **(3) `data/qos.txt`** (gitignored, so the lines are here), appended under the four trial days, the bare
  `default` kept:

      2026-12-04 high
      2026-12-05 default
      2026-12-06 high
      2026-12-07 default
      2026-12-08 high
      2026-12-09 default
      2026-12-10 high
      2026-12-11 default
      2026-12-12 high
      2026-12-13 default

  Checked with `qos.mode()`: 12-03 `default` (the bare line), 12-04 `high`, 12-13 `default`, 12-14 the bare line.
  **It starts 12-04, not today (my choice):** today's run is the first on the new world and takes two days under
  one mode. Each arm gets one Saturday and one Sunday. The trial's measure is engine CPU, so the compiler flag is
  not installed before 12-14; the read's installs (12-04, 12-05) do not touch the engines, and fall on one day of
  each arm before and four after.
- **(2) the disk: a standing yes, conditional.** Applied when a day would be refused: under the bar at a check
  before a run (the refusal is then certain) or after a refusal. **That first case is my reading; the owner's words
  cover "if a run refuses".** Order: this session's leftovers, `rectgroups` + `storecheck`, then P3's data; the
  smallest set that clears the bar. Written into the 13:45 and 12-04 09:00 reminders.
- **(1) the install: 12-04 18:45, its own reminder,** with the preconditions (12-02, 12-03 and 12-04 at gate PASS and
  published, the loop idle), the steps and the way back. Not in tonight's gap though the loop is idle now: today's
  run is the first on the new world, and a new binary under it would give two suspects if its gate failed.
- The 22:30 reminder lost its wizard (the questions are answered).
- **The gap until 13:30 is used for building** (the next one for engine runs is 12-04's morning): four agents, see
  HANDOFF Next 10. Limits given to each: 3 GiB of disk, stop by 13:00 with no child process left, no install, no
  write under main's `.scratch` but `.scratch/speed/`, nothing under `docs/`.

### The four builds cut by the usage limit, resumed (12-03 08:10)

All four agents stopped before 05:50 on the account's 5-hour usage limit ("resets 5:50am"), mid-work: the read's
order had one commit (28d9cde88 on `speed-read-order`), the engine guard and the paired tier 2 only uncommitted
edits in their worktrees, the proofs nothing on disk but two empty folders. No build process was left running
(checked 08:06; 138.9 GiB free). Owner, 08:05: "continue". All four resumed at 08:10 with the same limits, told to
commit and to write results as each piece works, the proofs that gate the zlib1 install first. If the limit cuts
them again before 13:00, the 13:45 check ends their leftover processes; the reminders fall in a later usage
window.

### The read's payloads in order and its index mapped: built and proven (branch `speed-read-order`, 98146916d; 12-03 08:20)

Cut from `speed-read-blobs` (8b26a4280); Rust only, the launcher untouched; not merged, not installed.

- **1c, `read --payloads ordered|serial [--depth 8]`:** rows sorted by pack and offset, payloads within 64 KiB of
  each other read in one call (at most 8 MiB), over `depth` threads with their own handles; tiles and the relation
  store.
- **1b, `read --index map|load`:** the tile index and the relation index mapped only while their rows are looked
  up, let go before any payload is read. No pack is mapped.
- **The new behaviour is the binary's default.** Way back without touching the launcher:
  `TILESTORE_READ_INDEX=load`, `TILESTORE_READ_PAYLOADS=serial` (a flag wins over the environment), or the saved
  binary.
- **Proof:** sha256 against the `speed-read-blobs` binary, 255 checks on 49 groups (16 rehearsal, the nine planet
  groups of the earlier proof, 24 more planet groups), every flag combination on the first 25: none differ.
  `cargo test` 16 (6 new).
- **Warm, per read on the nine planet groups:** index 0.38 -> 0.00 s, payloads 0.12 -> 0.05, wall 2.07 -> 1.58:
  0.45-0.49 s a read, 113-126 s over a day's 256 reads, almost all of it the index.
- **Cold** (24 planet groups last read by the 12-01 day, nothing flushed, 12 read first by each binary, so per
  GiB): payloads 9.55 -> 1.89 s per GiB, the relation store 6.95 -> 1.06; wall 2.38 -> 1.55 s a read. About 250 s a
  day if every read were that cold. **Not claimed:** the 12-01 day's reads averaged 4.6 s of `secondsTiles`, far
  above anything measured here (four reads at once, beside the engines); what a day saves needs a day on it.
- **Index files and a mapped view:** only Rust replaces them (`compact` renames a new index over the newest and
  removes older ones, `update` creates the new generation's), and the loop runs those one after another with the
  reads, never beside them. On this machine a rename over and a remove of a mapped index both succeed and the view
  keeps its rows; create-in-place fails (error 1224). The view lives for the lookups only, less than the old load.
- **Not done:** the batch read (the 0.3-0.5 s process start a read stays), `day_metrics.store_reads` reporting the
  new fields, four reads at once, `--depth` beyond 1, 8, 24. `ways` and `context` still load the index: they hold
  it across payload reads.
- Proof files: `.scratch/speed/read-order/` (`tilestore-order.exe`, `prove.py`, `table.py`, results). The worktree
  is removed; the branch stays.

### The engine guard: built (branch `engine-guard`, 7f44c07cb; 12-03 08:20)

Four commits on main's 10b0d2755; not merged, not installed, the live world untouched. Its own account is on the
branch (the reseed topic, OPERATING.md, `contributing/recipes.md`, rule L31 in the Rust-loop topic).

- **The identity:** a sha256 over (a) a hash of the engine's sources that the build now packs into the engine's
  jar (`openquests/engine-source-id.txt`: every file of `engine/src/main` and the build files), (b) every
  dependency jar's entries, (c) the start scripts with LF ends (they hold the JVM's time zone and locale). Class
  files could not be used: two builds of the same sources differ in one class (`ArrayMapData`, two bridge methods
  in the other order). Proven: a clean build twice, a rebuild after a line added and taken away, and a build
  unpacked elsewhere agree (`5de73a1e73bc`); one comment line added differs. An engine built before this (main's
  11-26 install, `20803c52f7cb`) is known by its jars' entries: stable under a copy, new after any rebuild. The
  JDK is not part of it.
- **The refusal:** at the top of `one_day`, after PAUSE and HOLD, before the store is read, so a resume is held
  too: "no day taken or resumed: the installed engine ... is not the one <world> was seeded with ... and no line
  in data/engine-neutral.json declares it count-neutral with it. No STOPPED, done for now ...". Nothing written;
  the run ends with 0 days and publishes. **No STOPPED was my brief's choice; the topic had said "STOPPED, like a
  new quests file"** (the builder wrote the reason into the topic on the branch).
- **Commands:** `python tools/stream/engine_guard.py neutral --by --why --proof [--from] [--to]` (appends to
  `data/engine-neutral.json`, committed; symmetric and transitive), `adopt --by --why` (records the installed
  engine for a world with no record; refuses a world that has one, and while RUNNING exists), `status` (exit 1 when
  a day would be refused), `id`. Way back: a file `ENGINE-GUARD-OFF` beside the store, or `SCOQ_ENGINE_GUARD=0`.
- **Install, one change of a day under a HOLD:** merge; the six touched test files (133 passed on the branch: 32
  new); do not rebuild the engine; `status` shows `20803c52f7cb`, kind `built`; `adopt`; `status` says `same`;
  HOLD deleted. The merge alone cannot stop the loop: a world with no record is "not checked".
- **What follows from it:** main's engine sources are already ahead of its install (a licence resource of 12-01,
  and now the build task), so the first `installDist` on main gives a new identity and must be declared in the
  same HOLD, or the next run takes no day. The paired tier 2 branch brings its own declaration.
- **Open:** the engine's identity is not in `day.json`; whether branch `rust-world-day` reads `world.json`
  strictly (a new `engine` key) is unchecked; `tools/state_checkpoint.py` restoring a checkpoint from before
  `adopt` drops the record (the guard then says "not checked"); no two builds' counts were compared.
- Proof scripts and build logs: `.scratch/speed/engine-guard/`. The worktree is removed; the branch stays.

### zlib1 gives the zlib6 file's rows; the compiler flag is dropped (12-03 08:35)

No code, no commits; files in `.scratch/speed/zlib1-engine/` and `.scratch/speed/tiered1/`.

- **zlib1 against zlib6, three groups of the rehearsal day** (f13 66,884 rows, f12 284,853, f15 729,125), each
  read twice by the `speed-read-blobs` binary, the engine run three times a file as `rect_rows` launches it: **the
  dump's records with their place sets, its side file and `quests.json` identical in all six runs of each group.**
  What differs is the snapshot's `source/file` and `source/sha256` (the PBF's own name and hash) and `runSeconds`.
  Files 7.3-8.5% larger here; the read's write 0.10 -> 0.06, 0.26 -> 0.12, 0.77 -> 0.21 s. **The engine gains
  nothing from the cheaper inflate** (its "read N blobs" line is 0.1-0.3 s either way; wall and CPU inside the
  runs' spread): zlib1's whole gain is the read's write. This is the proof the zlib1 install waited for.
- **`-XX:TieredStopAtLevel=1` (2e): dropped.** Five interleaved pairs an input, then four engines at once.
  Tier 1: CPU falls 35-58% (four at once: 108.2 -> 46.0 s summed) but the wall does not improve (alone +0.3 to
  +5.1 s, 0 of 5 faster on the two larger plan files; four at once 11.99 -> 12.16 s). Note engines on a real
  clip (466k notes): wall 10.82 -> 17.36 s, CPU not saved. The earlier "two thirds less CPU on a note run" was a
  small clip. Outputs equal in both arms. Tier 1 runs when the cores are 15-28% busy, so CPU saved there buys no
  wall. Not measured: a planet-size tier 1 input, where slower steady-state code would likely cost more.
- **Found on the way:** the rehearsal world has no parts cache (its recorded engines spent 48-71 s parsing
  outlines; one was built in scratch for these runs, 2.6 GB, and deleted); a snapshot's `engineCommit` is main's
  git HEAD, so byte-comparing snapshots across a commit on main differs for that alone; generation 0 of the
  rehearsal store is not readable, so only the new side was read.

### Both sides of a tier 2 group in one launch: built and proven on the rehearsal day (branch `speed-t2-paired`, 9e495b869; 12-03 10:37)

Cut from `speed-read-blobs` (8b26a4280); three commits; not merged, not installed.

- **Engine:** `jobs --file <tsv>` runs one `count` per line in one JVM, keeping the registry, cities, parts and
  the engine's indexes between jobs; the first job's map data is dropped before the second is read. A lone `count`
  is unchanged.
- **Launcher:** `rect_rows_paired` reads a group's D-1 and D map data and starts one launch, D-1 first. Kept per
  side: the dump, `engine.log`, `given.json`, `cpu.json`, the `done.json` marker, the keys `t2/groups/<f>/old` and
  `/new` with each job's own seconds, CPU and peak heap. One room slot at the larger of the two heaps; PAUSE
  checked before each group's reads and each launch; a group with one side kept runs the other as a lone engine;
  ingest order unchanged.
- **The switch `SCOQ_T2_PAIRED`: off unless asked.** On with an engine that has no `jobs` would stop a day.
- **Tests:** Python's touched suites 160 passed (16 new); the engine's 122, 0 failures, 4 skipped (3 new).
- **Proof.** Engine, the clock differing (16 groups, 13.4 M records): lone counts and pairs in both orders equal
  the old engine's, 144 of 144. Engine, the map data differing (a second side made by changing D's data under the
  same ids, since the rehearsal store holds one generation): 64 of 64. Launcher, the real tier 2 step (3,453
  rectangles; 4,448,389 rows at D-1, 4,448,106 at D): 218 of 218, rows and `place-sets.json` byte for byte, in four
  paired runs, three two-phase controls, and a paired run stopped by PAUSE, robbed of one group's D side and
  another's D-1 side, and resumed. Launcher on the changed data: 218 of 218 by content.
- **Timings on the rehearsal day** (three rounds, order alternating): tier 2's wall 256-267 -> 185-196 s; the
  engines' seconds 764-783 -> 522-555; their CPU 4,660-4,727 -> 3,110-3,336 s; start-up 86-121 -> 51-62 s. The peak
  heap of the second job against its own lone launch: 0.73-1.18, median 1.00.
- **On the planet the wall saving does not carry over as it stands:** the reads set tier 2's pace (11-30: 2,950 s
  of 3,300). What carries over is the engines' seconds and CPU (9,228 s and 47,201 CPU-s that day), and with it
  room for other steps beside tier 2.
- **Disk:** at most six groups' files at once, two each (537 MB in 12 files on Europe against 567-608 in 14-15
  today; the planet about 0.8 GB, 2 GB if the six largest fall together). The two phases have no such bound.
- **The rule for the Rust loop's list:** tier 2's two phases become one: per group in group order, D-1 then D read
  serially at most 2 groups ahead of the engines; one launch `jobs --file <g>/pair.jobs.tsv`; each side marked from
  the engine's own `job.json`; both PBFs dropped after the launch; ingest unchanged.
- **Found, not caused by it:** a place set new to the world gets its number in the order the engine's threads met
  it, so `place-sets.json`'s numbering varies between runs today.
- **Not done:** a whole-day replay with the switch off and on (`replayday.py` is only on `rust-world-day` and
  stubs tier 2); any run at planet size; the rerun at the day's heap after a memory failure and a launch failing in
  its second job are unit-tested only.
- Files: `.scratch/speed/t2-paired/` (README, `results.json`, logs). The worktree is removed; the branch stays.

### The install queue (12-03 10:45)

Written into HANDOFF's Next 10: (1) 12-04 `speed-read-blobs`; (2) zlib1; (3) `speed-read-order`; (4) the engine
guard with `adopt`; (5) the paired branch's engine, declared count-neutral through the guard, the switch off;
(6) the switch on, not before 12-14. **The last is my choice:** the paired launch cuts the engines' CPU by about a
third, and engine CPU is what the power-throttling trial of 12-04 to 12-13 compares; (1) to (5) do not move it.
All four worktrees of this round are removed; 141.9 GiB free at 10:37; no build process left.

### The queue's merges rehearsed; the combined tree's Python suite passes (12-03 10:45)

In a throwaway worktree (`.claude/worktrees/merge-check`, detached at main's 7e9bb2f62): `speed-read-blobs`,
`speed-read-order`, `engine-guard`, `speed-t2-paired` merged in that order, each clean (OPERATING.md merges by
itself). On the result (63a76defb): `python -m pytest -q` collected 611 (main: 560), **608 passed, 3 skipped**,
57 s. Not run there: `cargo test`, the engine's suite (each builder ran its own).

Found by the review: the paired launch's engine proof (144 of 144) compared the new engine with a build of
8b26a4280's sources, not with main's installed engine of 11-26, the one the live world was seeded with, and it ran
tier 2 inputs only. So the queue's step 5 gets a precondition: the engine built from the merged tree compared with
the installed one on tier 1, a note run and tier 2 groups (started 10:45, the proofs' agent resumed for it).
The 12-04 18:45 reminder was rewritten: the zlib1 proof exists, the compiler flag is gone from it, and each
evening's turn schedules the queue's next step.

### The merged tree's engine gives the installed engine's rows (12-03 10:55)

Built from the combined tree (63a76defb) with the JBR 21 in 43 s: identity
`c14b378412000cc34d1b5b51587ad338917423b54c9d7a4fde69ee0d3d376de3`, kind source. Main's installed engine:
`20803c52f7cb7c3ee84da69431ecf77664f5247f818199f53870e362e46b15ed`, kind built, as expected. Old through main's
launchers, new through the merged tree's, the same PBFs, cities, parts, quests file and parts cache.

- **Equal, 11 of 11:** lone tier 2 counts f13 (66,884 rows), f12 (284,853), f15 (729,125); tier 1 f13 (98), f0
  (1,662), f6 (4,125), and f13 without the parts cache; the note runs f0 and f13 with what the day reads from the
  snapshot; a `jobs --file` launch of two jobs on f12 (11-10 with zlib6 blobs: 284,853; 11-09 with zlib1 blobs:
  284,868) against the old engine's two lone counts. Equal covers the dump's records with their place sets by
  content, the side file, `quests.json` and the snapshot but for `runSeconds`.
- The dumps' bytes are not always equal (record order, place-set numbering): the old engine against itself differs
  the same way.
- **Not covered:** a true D-1 read (generation 0 of the rehearsal store is unreadable; the second job is the same
  generation at another `--today`), planet-size inputs, a failing job, the launch through `engine_pair` with its
  room and markers (the builder's launcher proof covers that against its own base), repeats.
- This is what the queue's step 5 declares count-neutral through the guard: that id, if `engine/` has not changed
  by then. Files: `.scratch/speed/merged-engine/`. The throwaway worktree is removed; 142.1 GiB free at 10:48; no
  build process left.

### The 13:45 disk check (12-03)

138.7 GiB free (142.1 at 10:48; what took 3.4 GiB in three hours was not looked for), over the 118 the check
asks for, so nothing was deleted and the standing yes was not used. No build agent is running; no cargo, rustc,
java, gradle or du process is left; this session's build worktrees are all removed (the two older ones and the two
sibling checkouts stay). No RUNNING, STOPPED, HOLD or PAUSE; the log's last lines are 12-02's refusal and its
publish. The 14:45 run should take 12-02's and 12-03's days.

### The 18:30 check: the first day on the new world is STOPPED at `loc check`; nothing deleted (12-03 18:30-19:00)

- **The run:** started 14:45:02, qos `default`; day 2026-12-02 on generation 30 with diff 5194. `world finish`
  5,577 s (tier 2 reads 1,870, tier 2 engines 1,298, tier 1 538); tier 2: 126 groups, 9,848 MB of map data at D-1
  and 9,882 at D, 261,044 rectangles. Gate at 16:53:31: **PASS, 21 of 32 cities equal, clip 19,362,479, world
  19,362,490 (+11), worst city 0.00177%.** `loc advance 5194` exit 0 in 37 s. Then
  `loc check ... against europe-2026-12-02.osm.pbf: 128329391 nodes, 30 differ (0 of them absent from the file)`,
  exit 1 in 179 s, and `STOPPED: loc check against europe-2026-12-02.osm.pbf failed (exit 1)` at 16:57:07; the run
  ended with 0 days; the publish ran (exit 0, 171 s) without the day.
- **Why they differ.** The ten nodes the log lists (n1645093924, n1645093938, n1645093947, n1645093948,
  n1645093970, n3073993301, n3074006647, n3074006679, n3074006681, n3074006684; all near 52.557 N, 9.88 W) were
  looked up on openstreetmap.org: each was moved in changeset 192742120 at **2026-12-02T09:03:53Z** (796 nodes,
  129 of them modified), and for 10 of 10 the clip holds that changeset's position while the node file holds the
  version before it (e.g. n1645093924: file = v2 of 2026-09-15, clip = v3). The clip's meta says how they got
  there: `replication_timestamp 2026-12-02T00:00:00Z`, made 16:18:54Z, `fill_nodes: 321` (`nodes_in_ways_missing`
  324 before the fill, 6 after): osm-extracts fetches the way nodes its cut lacks from the API, which gives their
  current version, not the one at the clip's instant. 12-01's clip had 858 such nodes and none differed. **So the
  node file is right at 00:00Z and the oracle is nine hours late in 30 nodes.** The other 20 were not listed by
  the tool (it prints ten); they are taken to be the same changeset's, not checked one by one.
- **What a resume would do:** `store_tail` runs `loc check` again on the same clip and stops again; after it come
  the clip's `cut`, `subcmp` and `why`, which may meet the same nodes. There is no switch for it (the gate has
  `"ok": true`; this check has none).
- **12-03's clip** is made from 12-02's by diff 5195, which holds that changeset, so these 30 are right in it; its
  own fill (at 16:18Z on 12-03) can have the same fault in other nodes.
- **The condition for deleting the old world's rows did not hold** (STOPPED; the day not done, not published), so
  nothing was deleted, as the owner's approval was worded.
- **Disk:** 31.7 GiB free at 18:30 against 138.7 at 13:45. The open day holds D-1's rows (`before`, about 52 GB)
  and its work until the store's checks pass; Docker's `docker_data.vhdx` is 57.9 GiB (49.4 at 02:56), written at
  18:31 (another project's import, not touched). Not measured further.
- Another session removed the planet job from main today (3c0c04d76) and saw the STOPPED at about 18:25 ("left as
  found"); HANDOFF was 16,209 bytes when this turn began.
- Files: `.scratch/speed/loc-1202-examples.json`, `.scratch/speed/cs-192742120.osc`.

Moved out of HANDOFF.md at 19:00 (verbatim), its first Now item as it stood:

> - **No day has run since 12-01; the disk has room (as of 12-03 13:45): 138.7 GiB free, a day needs 115**
>   (nothing freed at the 13:45 check, no build process left; 30 GiB came and went overnight, unexplained). 12-03's 14:45 run takes every day due (12-02's, 12-03's), so it ends about 20:15
>   with about 115 free. **So `world-1101/files/*/world.bin` (52.7 GiB; owner: "Yes, tonight") must go before 12-04
>   14:45,** once the first day on the new world has passed its gate and is published (the list in the next item)
>   and the loop is idle; `world-1101/days/` stays (12-01's records are only there). Reminders in this session:
>   13:45 the disk; 18:30, 20:30, 22:30 and 12-04 09:00 that check and deletion. Not run: by hand. **If a day
>   would be refused for disk** (under 115 at a check before a run), `rectgroups` + `storecheck` (12.4 GiB), then
>   P3's rehearsal data (23.1), may go, the smallest set that clears it (owner, 12-03 03:05: "do all of them yeah").
>   [journal/2026-12-03-computer-science-and-statistics-for-speed.md](journal/2026-12-03-computer-science-and-statistics-for-speed.md)

### The clip repaired, the day resumed (12-03 18:35-18:50; the entry above says 19:00 where the clock said 18:35)

- **Asked by wizard, answered about 18:38.** "How should I get the day past it?": **"Repair the clip
  (Recommended)"** (of: repair the clip; pass this day's check; leave it stopped). "What should I do about [the
  fill in osm-extracts]?": **"Fix it there now"** (of: write it up for that project; fix it there now; nothing).
- **Every node of the 12-02 clip newer than its instant:** `osmium cat -t node -f opl` through a grep for
  timestamps from 2026-12-02 on, in the `name-ru-repair-osmium` image: **30 nodes, the same number the check
  counts.** The same scan of 12-03's clip (timestamps from 12-03 on): 0.
- **Their versions at 2026-12-02T00:00:00Z** from the API's node history (`.scratch/speed/clip-repair/
  at_instant.py`): all 30 had a visible one (e.g. n1645093924 v2 of 2026-09-15 for the clip's v3).
- **The repair:** `osmium removeid` of the 30, then `osmium merge` with the 30 older versions, the three
  replication headers and `sorting=Type_then_ID` as osm-extracts' own fill writes them. `check-refs -r`: 128,329,391
  nodes, 21,457,704 ways, 527,647 relations, missing 6 / 114,491 / 1,341,679 / 52,562, each equal to the meta's.
  **`tilestore loc check` against it: 128,329,391 nodes, 0 differ.** Put in place as
  `~/Code/.osm-data/europe/europe-2026-12-02.osm.pbf` (1,762,981,243 bytes, sha256 c77cb870...05f11e); its meta
  has the new bytes and sha256 and a `repaired` block (when, on whose word, why, the old bytes and sha256). The
  file as it was and its meta: `.scratch/anomalies/europe-2026-12-02.before-repair.*`; delete once the day is done.
- **Disk, before the resume could run:** 20.9 GiB free at 18:47 (31.7 at 18:30; another project's osmium container
  and Docker were writing; Docker's file 59.5 GiB). The resume's next step, the clip's `cut`, stops under
  tilestore's 40 GiB floor, so the day would have stopped again. **The standing yes was used** (owner, 03:05, to "If
  a run refuses a day for disk again, may P3's rehearsal data or rectgroups + storecheck go?"; a resume that would
  stop for disk is my reading of the same case): the data folders of `.scratch/rectgroups` and
  `.scratch/storecheck` (their 13 small files kept): 21.75 -> 34.04 GiB; then `p3` and `r1` under
  `.claude/worktrees/agent-a9b152efd4c2e1246/.scratch` (no junctions in any of the three; the worktree and its
  branch stay; main's `.scratch/r1/eu` is whole): 56.59 GiB. Both were needed: either alone left under 45.
- **Resumed 18:49:12:** STOPPED copied to `.scratch/anomalies/STOPPED-2026-12-03.txt` and deleted, the task
  started. "== day 2026-12-02: the store's checks and compaction, resumed"; `loc check`: 0 differ, exit 0 in 12 s.
  A watcher in the session waits for the run's publish line or a STOPPED.

### The cause fixed in osm-extracts (12-03 about 19:00; owner: "Fix it there now")

`~/Code/osm-extracts`, commit ffc5a61, `osm_extracts.py` only: `_fill_missing` now passes the API's nodes through
`_as_of(nodes, the clip's instant)`: a node whose current version is newer than the instant is replaced by the
last version of its history up to then (one request for each such node), or dropped when it did not exist yet;
the clip's meta gains `fill_nodes_from_history`. Checked against the live API: the 30 nodes of 12-02 come back as
the very versions the repair used; with the instant a day later all 30 are kept without a lookup; with an instant
before they existed, none is kept. That repo has no test suite; nothing else was run there. Live from the next
clip (12-04's, made about 11:18). 12-03's clip, made before the fix, has no node newer than its instant (scanned).
Not pushed.

### Both days done and published; the old world's rows deleted (12-04 00:40)

- **The resumed run (started 18:49:12):** 12-02's store checks: `cut` 47 s, `subcmp` interior 14,005, same 13,968,
  differ 32, only planet 5, only clip 0; `why` 37 of 37 explained; `compact` 56 s; "== day 2026-12-02 done:
  generation 31" at 18:56:21. Then 12-03's day straight on (diff 5195): gate at 21:22:39 **PASS, 21 of 32 equal,
  clip 19,365,739, world 19,365,750 (+11), worst city 0.00177%**; its clip's `cut`/`subcmp`/`why` as clean;
  `compact` 845 s; "== day 2026-12-03 done: generation 32" at 21:42:11; "planet store run ended: 1 days" (the
  resumed day is not counted in that line). Publish exit 0 in 1,412 s at 22:06:23: verify 0 mismatches over 2,000
  places, 147 cities, 2,000 children views and 33 days; **74,119 files uploaded** for the two days (under DAY_CAP
  200k); bucket moved from 2026-12-01 to 2026-12-03; the check of `latest.json` and 40 files: 0 mismatches;
  "site: docs/ and config/ are as deployed; nothing to do"; pushed.
- `world-2026-11-18.0/days/2026-12-02/` and `2026-12-03/` hold `gate.json` (`ok: true`, 21 equal each), `day.json`,
  `engines.json`, `cores.csv`, `qos.json` (12-02 has no `steps.json`: it was resumed).
- **The watcher was cut by the 2 h limit** at about 20:50, before the run ended, so the old rows waited for this
  turn (the 22:30 reminder, delivered after midnight).
- **Deleted, by the owner's "Yes, tonight":** exactly `.scratch/planet/world-1101/files/*/world.bin`, 128 files,
  52.7 GiB, each with one link. Free 160.82 -> 213.47 GiB. Kept: everything else in world-1101 (`days/` with 12-01's
  `steps.json`, `engines.json`, `day.json`, `cores.csv`), `world-places/files`, `geo/`. Also deleted: this
  session's own copy of the unrepaired 12-02 clip in `.scratch/anomalies/` (1.6 GiB; its meta stays).
- **The 11:15 `site` run deployed the new `docs/places`:** pending until 12-04 after 11:15, not failed.
- No RUNNING, STOPPED, HOLD or PAUSE at 00:40.

Moved out of HANDOFF.md at 00:45 (verbatim), the two items this replaces:

> - **12-02's day (the first on the new world) is running again since 12-03 18:49, resumed at the store's
>   checks (as of 12-03 18:55).** It passed its gate (+11) at 16:53 and STOPPED at 16:57 on `loc check`, 30 nodes:
>   the Europe clip of 12-02 held 30 API-filled nodes nine hours newer than its instant. **Repaired on the owner's
>   word** (the 30 set to their versions at 12-02T00:00Z; the check then 0 differ; the old file and meta in
>   `.scratch/anomalies/`, delete once the day is done), STOPPED deleted (copy in `.scratch/anomalies/`).
>   **To do when this run has published:** check gate PASS, the publish line, no STOPPED; then delete
>   `world-1101/files/*/world.bin` (52.7 GiB; owner: "Yes, tonight"; `world-1101/days/` stays) and start the task
>   again for 12-03's day (it needs 115 GiB free and will have been refused). The building session watches the
>   run and does this; else by hand. **Disk:** 56.6 GiB free at 18:49 after `rectgroups`, `storecheck` and P3's
>   rehearsal data went (35.5 GiB, the standing yes: the resume's `cut` stops under 40); another project's osmium
>   runs and Docker are taking disk tonight. No install while a day is stopped or running (Next 10).
>   [journal/2026-12-03-computer-science-and-statistics-for-speed.md](journal/2026-12-03-computer-science-and-statistics-for-speed.md)
> - **Switched to Overture 11-18.0 (as of 12-01 23:37): the live world is `.scratch/planet/world-2026-11-18.0`,
>   seeded at 12-01; the HOLD lifted (owner, 22:50: "Adopt and lift it").** Cutover 18:29-23:32, its gate PASS +11,
>   adopt 23:34, committed 770c69ce2 (numbers in the journal). **The first day taken on it (12-02's, not yet run) is
>   the point of no return. Way back until then:** write a HOLD, then the rollback in adopt's last line of
>   `logs/switch.log`. **Check after that day:** gate PASS, publish line, the day's file count under DAY_CAP 200k
>   (about 76k expected), the 11:15 `site` run deployed the new `docs/places`. **Then** (owner, 11-26) the old world's
>   `world.bin` files go, with `.scratch/planet/world-places/files/` and `geo/`. Note: `detach.py` needs the
>   interpreter's absolute Windows path.
>   [journal/2026-11-26-the-12-01-switch-to-overture-11-18-0-mapped-not-built.md](journal/2026-11-26-the-12-01-switch-to-overture-11-18-0-mapped-not-built.md)
> - **World dailies (as of 12-03): every day from 11-27 to 12-01 published (12-01 is generation 30, the last on
>   world-1101); none since, see above.** Task `kk-SCOpenQuests-planetstore` (schedule, logs, healthy lines:
>   [OPERATING.md](OPERATING.md)). **Keep `.scratch/planet/world-places/files/` and `geo/` until a day has run on the
>   new world** (world-1101, the rollback, points into them; 11-27 stopped on a deleted cell folder). A stopped day
>   resumes at its markers; PAUSE stops a running day at its next step, a HOLD takes no day
>   ([design/topics/the-world-day-resumable.md](design/topics/the-world-day-resumable.md)).
>   **The loop's hazard fixes are live from 12-01 14:45** (merged 11-30 17:10; rules in
>   [design/topics/the-world-loop-in-rust-what-it-must-keep.md](design/topics/the-world-loop-in-rust-what-it-must-keep.md)
>   L1-L7); 12-01's run under them was checked. [journal/2026-11-30-loop-hazards.md](journal/2026-11-30-loop-hazards.md)

### The switch's last two items (12-04 01:20-01:30; owner, 01:15: "do the two still todo items")

- **The new `docs/places` is live.** `data/site-deployed.json` records the last deploy at 2026-12-02T16:54:30Z with
  docs tree f3db69ac8a26 and config tree 2853b73a88dc, the very trees of HEAD, so it holds the switch's commit
  770c69ce2 (12-01 23:34, 903 files under `docs/places`); every site run since says "as deployed". Two of the files
  that commit changed (`places/za/d70e7bc4179d.json`, `places/zw/7c430753014e.json`), fetched from
  street-complete-statistics.comentality.com: sha256 equal to the repo's. (`logs/site.log` has no line at the deploy's
  time: it was not checked which task wrote it.)
- **`.scratch/planet/world-places/files/` and `.scratch/planet/world-places/geo/` deleted** (owner's word of 11-26,
  asked again tonight). Their size was small: `files/` had been deleted 11-26 but for the 2,244 `cells` restored for
  world-1101; together 2,391 small files. Checked first: none of 517 JSON files of the live world (`world.json`,
  `plan.json`, `places.json`, `notes-clips.json`, `parts.cache.json`, `files/*/*.json`) names `planet/world-places`;
  the live world has its own `files/F/cells` and `geo/` (147); no junction in the folder; no day running. The rest
  of `world-places` (its `report.json`, `places.json`, `parts.cache`, ...) stays: `tools/world_publish.py` names its
  `report.json` in a docstring, and the old scripts `tools/stream/world-days.sh` and `world-europe.sh` set it as W.

### The 09:00 check before 12-04's run (12-04 09:00)

The old world's rows were already gone (0 `world.bin` under `world-1101/files/`, deleted 00:42). 215.6 GiB free,
over the 118 the check asks for: nothing deleted, the standing yes not used. No RUNNING, STOPPED, HOLD or PAUSE;
the log's last line is 12-03 22:06's publish. The new `docs/places` was found live at 01:25 already (the entry
above), so the evening's site check has nothing left to do. The 14:45 run should take 12-04's day under qos
`high`, the first day of the power-throttling trial's second round.

### The first install: `speed-read-blobs` (12-04 18:45-18:50; owner, 12-03 03:05: a session may install)

- **Preconditions:** the loop idle (12-04's run: gate at 16:44:06 **PASS, 21 of 32 equal, clip 19,368,176, world
  19,368,187 (+11)**; "== day 2026-12-04 done: generation 33" 16:51:31; publish exit 0 in 1,050 s at 17:09:13; no
  RUNNING, STOPPED or HOLD); `gate.json` `ok: true` for 12-02, 12-03, 12-04, each published; nothing else installed
  on 12-04. 190.6 GiB free.
- **Steps:** HANDOFF line for the HOLD committed (7be987123); HOLD written 18:46:12 (copy in
  `.scratch/anomalies/HOLD-2026-12-04.txt`); `tilestore/target/release/tilestore.exe` (sha256 a3c49f7ee70f...)
  saved as `.scratch/speed/tilestore-before-read-blobs.exe`; `git merge --no-ff speed-read-blobs` -> 7ccba69a7 (only
  OPERATING.md auto-merged); `cargo build --release` 25.8 s, new exe sha256 def6ed85cb18...; `cargo test --release`
  10 passed; pytest on the touched files and the loop's (`test_day_cache`, `test_day_metrics`, `test_world_day`,
  `test_loop_rules`, `test_loop_hazards`): 94 passed. **Proof:** groups f13 and f12 of `.scratch/r1/eu` (day 11-10)
  read by both exes with the same arguments: the PBFs equal by sha256 (5911173783... and 1ddaf9943e...). The new
  stats appear (f12: blobs zlib6, relBlobs 9,565, secondsIndex 0.0, secondsPayloads 0.03, secondsRelPayloads 0.02,
  secondsDecode 0.15, secondsWrite 0.25). HOLD deleted 18:47. The task was not started by hand: no diff was due;
  12-05's 14:45 run takes the new binary (the loop copies it at its start).
- **The site:** today's publish said "docs/ and config/ are as deployed"; the last deploy's docs tree equals HEAD's
  (f3db69ac8a26), so the new `docs/places` stays live.
- **Next:** step 2 (zlib1 as the default) at 12-05 18:45, if 12-05's day on this binary passes its gate.
