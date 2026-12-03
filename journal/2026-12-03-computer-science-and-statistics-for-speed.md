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
