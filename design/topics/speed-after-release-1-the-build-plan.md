## Speed after release 1: the build plan (2026-12-03; owner: "record and plan the build", then "ok go ahead with build"; what is built: "As of" below)

A plan, not a decision about any one stage: each stage is measured first and installed only when proven equal. The
findings and the measured numbers behind it:
[journal/2026-12-03-computer-science-and-statistics-for-speed.md](../../journal/2026-12-03-computer-science-and-statistics-for-speed.md).
Baseline, 12-01: the day 8,675 s, then the publish 1,122 s. **Savings are guesses until a stage's own measure.**

**The two aims.** (1) A day's cost should follow the day's change, not the size of the world: today a day
(8,675 s) is half of a full rebuild (17,058 s: cut 3,447, count 9,080, seed 4,531) for under a thousandth of the rows. (2) Nothing is paid twice at a boundary: 512 engine
starts, an index loaded 256 times, blobs compressed to be inflated a minute later.

**What every stage keeps** (OPERATING.md §5, "Engine fixes ride the monthly reseed", the loop rules L1-L19):

- Counts do not move. An engine or loop change is proven equal on real data before it is installed; a change that
  would move a count waits for the reseed on the 1st.
- Installed between days under a HOLD, **one change a day**, each with its own switch or saved binary as the way
  back, checked on the next gate and `day_metrics.py report`.
- Never beside a running day (14:45 until the publish line). Builds and proofs run in the gap or under HOLD.
- The ingest and the world's writes keep their order (L15); a stopped day still resumes at its markers (L17, L18);
  PAUSE keeps its checkpoints (L10).
- Proof tools as they are: `tilecheck/pbfcmp.py` (two PBFs object by object), `replayday.py` on `.scratch/r1/eu`
  (the whole day twice, a switch off and on: 6,947 outputs equal), the engine's `--dump-state` rows compared.
- Disk and the commit charge bind before the CPU does. Each stage says what it takes of either.

### As of 12-03 03:00: what is built and what the measures changed

- **Stage 0's tool is on main** (`tools/stream/day_model.py`: `model`, `limits`, `cores`, `qos`, `publish`). The kept
  days mix too many regimes for the model to split the wall yet; days from 12-02 on will.
- **Branch `speed-read-blobs`** holds 0b and 1a, proven (the new binary's default output is the old one's byte for
  byte on 26 groups; zlib1 and raw inflate to the same bytes). **zlib1, not raw:** 49% off the write (about 150 s a
  day) for files 6% larger; raw is 61% for files 2.2 times the size. Installs: the binary with the switch unset,
  then, a day later, the switch.
- **1b is worth about 200 s a day** (the index load is 0.4 s a read, the process's start 0.3-0.5 s), and **1c is at
  least its equal:** cold, the payload reads lead and the relation store is two thirds of them.
- **2a is measured and dropped:** the archive saves 0.15-0.18 s a start (75-90 engine-seconds a day). The JVM's boot
  is 0.1-0.2 s, so 2d (workers on a queue) has nothing to recover there either. Branch `speed-engine-cds` is kept.
- **New, 2e:** `-XX:TieredStopAtLevel=1` for tier 1 and the note engines: a third less CPU on a 6 s run with the
  same wall alone, two thirds less on a note run. To measure on a real tier 1 input.
- **2b and 2c stand as the engine's lever:** the start-up they share is the engines' own (2,488 engine-seconds).
- **The power-throttling trial cannot tell on two days an arm**, but the serial steps ran at about half the time
  under `high`: alternate the mode by day for ten days (proposed to the owner).
- The numbers: the journal entry of 12-03.

**As of 12-03 08:40:**

- **2e is measured on real input and dropped:** tier 1's CPU falls 35-58% but its wall does not improve, and the
  note engines get slower (10.8 -> 17.4 s on a real clip).
- **zlib1 gives the zlib6 file's rows** (three rehearsal groups, the engine's dump, side file and `quests.json`
  identical). The engine gains nothing from the cheaper inflate, so raw blobs have nothing to offer either.
- **1c and 1b are built and proven on branch `speed-read-order`** (byte-identical on 49 groups; 0.45-0.49 s a read
  warm, about 0.8 s cold; 1b as a mapped index, no batch read).
- **The engine guard is built on branch `engine-guard`**; it goes in before any engine change.
- **2b is built and proven on the rehearsal day (branch `speed-t2-paired`, 10:37):** rows byte-equal over the
  tier 2 step, a PAUSE and a resume included; the engines' seconds and CPU a third lower. On the planet the reads
  set tier 2's pace, so its wall waits for stage 1; the freed CPU is room for stage 3. The switch goes on not
  before 12-14 (the power-throttling trial). 2c can now ride the job list.
- The install queue: HANDOFF, Next 10.

### Stage 0: measure (read-only but for timers; first, in gaps)

| | What | Where |
|---|---|---|
| 0a | A cost model: each step's seconds against the day's size (changed keys, rectangles, km², GB read) over the kept days; the intercept is the cost that does not follow the change. `day_metrics.py model`; `report` then shows each step against its model with limits (median and spread), so "55x its median" is said by the tool. Save the group count and the PBF MB into `day.json` (today only in the log). | `tools/stream/day_metrics.py` |
| 0b | Split `secondsTiles` (1,176 s of the reads' 1,692 s) into index load, payload reads and tile decode; explain f127 (43-56 s for a 25-37 MB PBF). | `tilestore/src/read.rs` (timers only; a binary swap) |
| 0c | The engine's cost outside `main`: JVM boot and the first seconds before the JIT has compiled. One group of the rehearsal day counted twice in one JVM against two JVMs: wall and CPU. | by hand on `.scratch/r1/eu` |
| 0d | The publish's own split (build, hash, upload, verify) from `logs/site.log`. | read-only |
| 0e | The power-throttling trial (Next 3), judged paired per engine key (CPU seconds per MB of map data), 11-29/11-30 against 11-28/12-01. Its compare script is this one. | `day_metrics.py` or beside it |

| 0f | The cores by step (`cores.csv` cut at the steps' times). 12-01: tier 2 74% (fast) and 84% (slow) busy, the rest of the day 15-28%. | `day_metrics.py` |

0a, 0d, 0e and 0f need no day to run; 0b needs days on the new binary; 0c needs a gap. They read
`world-1101/days/`: that folder stays when the old world's `world.bin` files go.

### Stage 1: the tier 2 read (Rust, `tilestore`; main)

Baseline 12-01: 1,841 s of wall, the day's largest step.

- **1a. Cheaper blobs for the read's PBF.** A flag on `read` (`--blobs zlib1|raw`; zlib 6 stays the default for
  `at`). Bound: `secondsWrite` 303 s, plus the engines' inflate (not measured). zlib level 1 first: no disk, no engine
  change. Raw (the engine accepts it, `Pbf.kt:41`) only if the inflate shows in 0c: the reads finish about 60% of the
  way through a side, so about 4 GB of zlib 6 PBF waits for its engine at the worst (reckoned), 8-12 GiB as raw, on
  a disk that is short. Proof: pbfcmp on every group of the rehearsal day, and the engines' rows equal. Way back:
  the flag off (`SCOQ_READ_BLOBS=zlib6`).
- **1b. The index loaded once.** After 0b says what the load costs: either a batch read (one process, a list of
  groups, each group's PBF written as it is asked, so PAUSE and the kept-group markers stay per group) or the index
  memory-mapped. Never a mapped pack. `context`, `ways` and `update` load it whole too (up to 10 more loads a day).
- **1c. Payloads read in order and at depth:** sorted by pack and offset, positional reads over a few threads, if 0b
  shows the seeks matter.
- Guess for the stage: 300-700 s of wall.

### Stage 2: the engine's life (Kotlin engine; the launcher)

Baseline 12-01: start-up inside `main` 2,488 s of 9,792 engine-seconds (notes 66%, tier 1 43%, tier 2 21-22%), JVM
boot on top (0c).

- **2a. A class-data archive (AppCDS).** Made once after `installDist` (`-XX:ArchiveClassesAtExit`), used read-only
  through `JAVA_OPTS` (`-XX:SharedArchiveFile`). No engine code changes, so no count can move. Way back: drop the
  flag. Guess: 0.3-1 s a start, 512 starts.
- **2b. Both sides of a tier 2 group in one launch.** The group's boundaries and parts are the same for old and new;
  only the PBF and `--today` differ. The engine gets a job list (a `count` per line) and keeps what it loaded between
  jobs; `rect_rows` reads a group's two PBFs and starts one engine for both, in place of every old side and then
  every new side. Bound: half of tier 2's 1,808 s of start-up, 128 fewer boots, a warm JIT for the second side.
  Guess: 200-400 s of wall.
  - Kept: a dump and a marker per side (L18), the keys `t2/groups/<f>/old|new` in `engines.json` (heaps are sized
    from them), the heap as the larger of the two sides' (the first side's map data is dropped before the second).
  - Changes a rule: the two tier 2 phases become one. It goes into the Rust loop's rule list when it goes in.
  - Proof: replayday with the switch off and on; then one planet day's groups both ways in a gap. Switch:
    `SCOQ_T2_PAIRED=0`.
- **2c. Tier 1 and the note run of a plan file in one launch** (both `areaPass=false`, same boundaries and parts;
  start-up 389 + 291 s). First check that the note run needs nothing written after tier 2.
- **2d. Workers that take a queue**, only if 0c shows the cold JIT costs more than 2b and 2c recover. A long-lived
  heap holds commit, so the engine room's rule changes with it: decided after 2b's numbers.

### Stage 3: the order of the day (the loop)

The cores are 38-48% busy over a day, and 15-28% outside tier 2 (5,300 s of 12-01): that is where steps can run
side by side; tier 2 itself has little room (74-84%). Items, each a rule for the loop: tier 1's engines beside the cover, the
rectangles and the engine files (11-26: about 600 s); the note engines beside the delta; `tilestore ways` dropped
once an assert has passed for a day (about 300 s); `loc check` and `subcmp` (250 s) beside the finish; the largest
group first, ingest still in group order. Not the gate (27-48 GB heaps). Guess: 300-600 s.

### Stage 4: rows and counts that follow the change (its own design topic first)

Baseline 12-01: count files 214 s, tier 1's rewrite 243 s, the delta 390 s; 1.3-1.9 million of about 2 billion rows
change a day; `before/` pins about 56 GB while a day is open.

- **4a. Counts from the change.** counts(D) = counts(D-1) + the rows that entered - the rows that left + the DUE rows
  whose `due` falls in (D-1, D], from a bucket per day + the hidden flags that flipped + the note quests. The full
  `count_files` runs beside it and must agree for two weeks, then weekly and at every reseed.
- **4b. Row files as a base plus daily runs,** merged at the monthly reseed (which rewrites every file anyway).
  A day's writes become new run files, so `restore` is deleting them: `before/` and its 56 GB go, and with them
  about that much of the 115 GiB a day needs free. Every reader of `world.bin` needs the merged view (the delta's
  first pass, `prepare`'s old rows, the hidden flags, the state checkpoint).
- Guess: 500-800 s, and the disk. The largest change in the plan; touches L15, L17 and L18.

### Stage 5: the publish (Python, `tools/world_publish.py`; not part of the Rust port)

After 0d. Place files rebuilt only where `events/<D>.npz` says a pair changed (the children files move with the
28-day window and are handled apart); packs by id prefix (11-26: about 8,000 objects a day in place of 60,000);
`verify`'s seed from the day, so its 2,000 places differ daily. No day needs to stop for it: the publish runs after
the gate.

### Stage 6: the backfill (release 2, parked; nothing here starts it)

Months coarse to fine, each exact; one sweep of a file's history for all its slices; jobs by file inside a pass, on
2b's job list. Its disk peak (345 GB) comes before its speed. In BACKLOG with release 2.

### Order

As of 12-03 03:00 (0a, 0d, 0e, 0f done; 2a dropped): the `speed-read-blobs` binary with its switch unset → the
switch to zlib1 → 1c and 1b (one binary; 1b as the index mapped, which leaves the launcher alone) → the engine
guard → 2b → 2c (2e dropped 12-03; 2b and 2c change the engines' CPU, so the power-throttling trial of 12-04 to
12-13 is compared within the days before and after each) → 5 in any gap → 3 and 4 with the Rust loop. One install a day, in the evening gap, by OPERATING.md section 5;
each install's date goes into the journal so a comparison across days can split on it.

### Open, for the owner

Taken as accepted on 12-03 02:00 ("ok go ahead with build" after these were put), unless the owner says
otherwise. Installs into the live loop: a session may do them on its own (owner, 12-03 03:05), one a day, by
OPERATING.md section 5 (HANDOFF, Next 10).

1. **Where the loop's changes are built** (2b's launcher side, stage 3): in the Python loop now, behind switches, and
   ported with the rest; or held as rules for the Rust skeleton (`tilestore day`, not started). Proposed: 2b in
   Python now (the skeleton copies the Python loop's behaviour anyway), stage 3 as rules for the skeleton.
2. **When stage 4 is built:** after the Rust loop is merged (proposed: the row passes are already ported there with
   the whole-file design, and one design should not be proven twice), or inside the port.
3. **Its place among the Next items** (the city run's clean-up, the Map tab, the engine guard). Proposed: stage 0
   now; stages 1 and 2 as days allow, one a day; the engine guard before 2b, so 2b is the first change declared
   count-neutral through it.

### Not in the plan

Dropping tier 2's old side (the rejected splice); sampled or sketched counts; GPUs; an R-tree; the store's columns
handed to the engine without PBF (after 1a's numbers, if the decode still leads); the update's 834 s (profile first).
