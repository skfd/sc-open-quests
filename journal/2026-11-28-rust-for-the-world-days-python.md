## Rust for the world day's Python: surveyed, the owner chose "world day only, later" (2026-11-28, 00:00-00:35)

Asked in a conversation about osmium (owner, about 00:05: "we need to consider replacing all python code with rust
please"). Read-only: nothing built, run or installed. The decision is in
design/topics/rust-for-the-world-days-python.md; this is the survey behind it.

**How it came up.** osmium is used two ways: pyosmium in the stream (`stream.py`, the old Python tile store) and
osmium-tool in Docker (`world_cells.py` cut, `backfill_history.py`, `add_parts.py`, the history-cut rehearsal).
Retiring the Python tile store (BACKLOG) removes only the tile store's pyosmium: `stream.py` keeps `read_diff`, the
node lookups through `osmium.index` (`DenseLocations`, read-only on the planet's node file since `tilestore loc
advance` writes it) and `write_small_pbf`, and the live world code imports it. No pyosmium-against-native benchmark
exists; 11-16 measured native osmium-tool against Docker's only (journal/2026-11-16-parked-benchmark-a-native-windows-osmium.md).

**The Python, 32,141 lines tracked** (`git ls-files '*.py'`; imports traced statically from the daily entry points
`run.py`, `planet_store_day.py`, `overture_release.py`, `world_publish.py`, `cloud_publish.py`, `spend_breaker.py`):
- **The world day's data work, ~8.8k, reached daily:** `tools/stream/` `planet_store_day`, `world_day` (1,156),
  `world_tier2` (1,073), `stream` (634), `store_context`, `tier2`, `world_state`, `qos`, `engine_room`, `day_metrics`,
  `notes_day`, `world_gate`, `place_counts`, `placesets`, `file_pool`, `day_cache`, `store_lock`, `storecheck_cities`;
  and `tools/world_cells.py` (922).
- **Other daily jobs, ~5.2k:** `run.py` (1,674; its city-run parts go with HANDOFF Next 7), `world_publish` (945),
  `overture_release` (1,136), `place_ids`, `backfill_history` (imported), `cloud_publish`, `spend_breaker`, `site_quests`.
- **Not run daily, ~9.9k:** the Python tile store (`tilestore.py` 1,005, `tiles.py` 395; not reached from any entry
  point), `proto/` 1,474, `tilecheck/` 1,031, `overpass/` 276, the Overture/places tools run by hand, one-offs, share
  card and Cloudflare scripts.
- **Tests:** 8,254 (50 files), several holding Rust against Python.
- **Third-party:** numpy (34 files), osmium (14), shapely (9), duckdb (8), pyarrow (3), PIL (2), playwright (1),
  timezonefinder, pandas. The Claude judge, the R2 upload and the headless-Edge share card are subprocess or HTTP glue.
- For scale: Kotlin 22,361 lines (the engine, stays), Rust 7,576.

**Where 11-25's day went** (12,643 s, then publish 1,155 s; journal/2026-11-26-performance-review-of-the-traces-and-logs.md,
mostly the agents' reading of the code, so estimates):
- Python's own steps about 4,000 s, overlapping (estimate): tier 1's serial rewrite 520, engine files 624 (558,000
  small files), tier 2 delta 819, counts and note quests 737 (part note engines), notes decompressed twice 436, cover
  254, read diff 162, places and old rows 160, the day's end 327.
- Not Python: the engines' memory waits about 45-50 min, tier 2's phases 5,384 s of wall, the Rust update 708 s, the
  points 438 s (since about 25 s with the points fix).
- The review guessed pools would save 2,000-2,500 s with no change of language; those pools were merged 11-26
  (`perf-python`, 81df89fd). 11-26 and 11-27 were resumed days with no `steps.json`, so **11-28 (from 14:45) is the
  first clean measure of what Python still costs.**
- One link to the biggest cost, unmeasured: on 11-24 the loop's own python reached 17 GB and took commit the engines
  were waiting for. A Rust step might hold the same rows in less.

**Asked as a wizard, the owner chose (00:33): "World day only, later (Recommended)":** write it down now; after the
12-01 cutover and release 1, read 11-28's `steps.json`, then port the world day's slow Python steps into the tilestore
binary one at a time, each proven equal over real days; the glue stays Python. The other options were "measure first,
decide then", "everything, after release 1" and "not now". This folds in the earlier offer of a BACKLOG line for
`stream.py`'s pyosmium parts.

**Brought forward (00:40).** Owner: "I think I would like to start building now in work tree please". Asked which
step first (diff reader + small PBF, the row-file rewrites, or a scaffold until 19:00), the owner answered "work
autonomously thorugh the night pls". Chosen: the small PBF, then the diff reader; branch `rust-world-day`, worktree
`../sc-open-quests-rust-day`. Loop idle (no RUNNING, 11-27 done 17:27), 185 GB free.

**The first two steps, built and proven (00:45-01:20, branch `rust-world-day`, loop idle, nothing of ours beside).**
- `tilestore smallpbf --diff --loc --stamp --out` (`tilestore/src/smallpbf.rs`): `stream.write_small_pbf` rule for
  rule from the diff (`osc.rs`) and the planet's node file, read only. Kept on purpose: the synthetic nodes a way's
  earlier refs got stay when a later ref has no place (as the Python loop leaves them); a repeated tag key keeps its
  first place and last value; the counter's keys in the Python order, present only when non-zero.
- `tilestore diffcols --diff --out` (`diffcols.rs`, `osc::parse` split out of `osc::read`) and `stream.load_diffcols`:
  per kind the last version of each id at its first version's place, deleted ones too, as .npy columns and one tag
  file per kind; Python builds read_diff_osmium's dicts from them (UTC datetimes cached per second, places / 1e7).
  The first build shared one tag blob with per-kind offsets from 0, so ways read the nodes' tags; the unit test
  caught it before any real run counted.
- **Equal on real diffs** (`tools/stream/tilecheck/diffcmp.py`, `smallcmp.py`; node file `.scratch/planet-day/planet.loc`
  at 11-27, both sides reading the same file, so the check is valid whichever day the diff is):

| | Python | Rust | result |
|---|---:|---:|---|
| read diff 5189 (4,496,007 nodes, 691,583 ways, 35,604 relations) | 103.8 s | 22.7 s with the load | same keys in order, 0 values differ, 46,239 relation versions both |
| read diff 5185 (4,277,047 / 827,128 / 56,783) | 157.5 s | 23.9 s | equal |
| small PBF 5189 | 71.6 s | 12.1 s (8.7 of it reading the diff) | 5,059,037 objects, 0 differ, 0 ways unplaced |
| small PBF 5185 | 40.7 s | 18.2 s | 6,025,839 objects, 0 differ, 945 ways unplaced both |
| small PBF 5187 | 27.6 s | 17.0 s | 5,460,292 objects, 0 differ, 694 unplaced both |

- Wiring: `stream.read_diff` takes the Rust read for .osc/.osc.gz when the binary exists (`SCOQ_RUST_DIFF=0`: pyosmium);
  `world_day.finish` writes tier 1's PBF by `small_pbf_rust` on the planet's node file (`SCOQ_RUST_SMALLPBF=0`: Python),
  falling back to Python when the diff it read is not the day's (a rehearsal's `keep` narrowed it) and building the
  node overlay only when the Python writer needs it. `planet_store_day` pins `stream.TILESTORE` to the loop's daily
  copy, as it pins `WD.EXE`.
- Tests: `tests/test_rust_day.py` (3: the read, the PBF, the fallback). Affected tests 143 passed, full suite 476
  passed, 1 skipped (01:18). **Not yet run inside a real world day**; the saving is about 2-3 min of a 3.5 h day,
  as the survey expected for this step: the larger costs wait for 11-28's `steps.json`.

**Reviewed and closed out (01:20-01:50).** A review asked for four things before a merge; done:
- **The engine as the reader.** One tier 1 engine (main's install, world-1101's plan files f4 and f37, read only) on the
  Python and the Rust small PBF of 5189: the snapshots differ only in the source file's name, hash and run seconds; the
  dumps' bytes differ, but their rows with each place set spelled as part ids are equal (19,732 rows on f4, 7,675 on
  f37). The run-local set numbering is what differs; `placesets.ingest` remaps it by part id.
- **A merge without a rebuild** would leave the loop's daily binary without `diffcols` and `smallpbf`: both callers
  now log why and take the Python way (test with a stand-in binary that knows neither command).
- **Which reader ran** is on the day's read-diff line ("(tilestore diffcols)" or "(pyosmium, as ...)");
  day_metrics' patterns (`^tilestore read:` and the rest) match none of the new lines.
- **The small PBF's timings were order-biased:** with Rust first on diffs nothing had read (5188, 5186) Rust took
  55-64 s, Python after it 36-39 s on the warmed pages. The cost was the 115 GB node file's random page faults, one
  ref at a time. Now every ref the diff does not place is read once, sorted, on all threads: 5184 cold and Rust first
  17.9 s (node file 2.6 s for 2,309,544 refs), Python after it 32.3 s; equal, 1,258 ways unplaced both. Earlier
  "12-18 s" figures were Rust second (warm).
- Six diffs equal in all (5184-5189); full suite 477 passed, 1 skipped (01:40). The test PBFs deleted (the reports
  kept in the worktree's `.scratch/`).

**Merge only when complete (01:55).** Owner: "will merge after complete rust rewrite is done. whats next". Asked as a
wizard: scope "The world day (Recommended)" (not all live Python, not every file), approach "Step by step, loop last
(Recommended)" (not a new Rust day runner from the start). Next: the world state's row files, the largest measured
Python cost of 11-25 (tier 1's rewrite 520 s, tier 2's delta 819 s, places and old rows 160 s).

**The row files (02:00-14:27, branch `rust-world-day` 971ab00f1).** `tilestore rows JOB.json` (`rows.rs`): ops tier1,
held, delta, find over all files a pool at a time; each world.bin read through a map, membership by one walk over the
sorted rows, one streaming merge in world_state.merge's order, world.bin.writing renamed over world.bin, then
world-keys.npy as np.save writes it; an unchanged file not written. world_day calls it behind `SCOQ_RUST_ROWS` (0:
numpy); a failed pass is done again by numpy (both writing passes are idempotent). `rowscmp.py` on copies of f60, f4,
f61 (1.3 GB of rows) with 5189's 5,187,590 touched keys: tier 1 229,807 rows added and 28,164 dropped, equal (5.3 s
numpy, 5.0 s Rust, the binary 0.9 s of it); delta (18,918 changed, 74,695 added, 6,587 removed groups) equal, 6.4 s
to 1.5 s; old rows 300,327 equal. `tests/test_rust_rows.py` 4 passed. The clock read 14:27 when the check reported
(the session sat idle in between): builds stopped for the 14:45 day, the test copies deleted.

**11-28's day, the first clean measure (14:45-17:11).** Finish 5,386 s (11-25: 10,058 s); gate PASS (+12). Its seconds,
largest first: tier 2 reads 2,038 (already Rust: `tilestore read`), tier 2 engine 835 (Kotlin), tier 1 525 (engines 272,
rewrite 206, small PBF 36), counts and note quests 403 (count files 213, note engines 168), tier 2 delta 371 (changed
groups 110, first pass 80, second 178), store context after 238 and before 171, engine files 204, cover 194, touched
and rects 189, old ways 161, member ways 148, read diff 134, rectangles 115, notes 83, places and old rows 57.

**The counts, the engine files, touched and rects (14:51-19:30; written while the day ran, built after it).**
- `rows` op count (place_counts.count_files): over world-1101's 128 files at the 11-28 clock, read only, 27,731,336
  (part, quest) codes and every sum equal; 191.6 s numpy, 70.6 s Rust.
- `rows` op accum (touched.npy union, rects.npy appended in place, np.save's bytes): copies of the real files with
  5190's 5,274,230 keys and 130,000 rectangles, both files byte for byte; 282.5 s numpy, 3.3 s Rust.
- `tilestore engfiles` (world_tier2.write_engine_files; json.dumps's text through `pyjson.rs`: repr floats, ensure_ascii):
  the last 130,000 rectangles of W/rects.npy, 259,974 files equal byte for byte, stats equal. First Rust took 230-274 s
  against Python's 120-160 s: the text is 2-9 s, the rest writes. A minimal writer showed Rust and Python alike on the
  same files (0.6 ms a file, 130,000 in one folder: 85.6 and 78.3 s), so the difference was the order: rayon split the
  list into far-apart ranges at once. Batches of 500 handed out in order, as file_pool does: 158 s. That is the file
  system's floor; the step only gets faster with fewer files (the engine reading one file per group: Kotlin, owner's
  call; the 11-26 review also counted its start-up reads at 309 s).
- A test run left Python's 40,000 test files in `C:\c\...` (a bash path read as a Windows one); the files are deleted,
  five empty folders remain there (my tools refuse to delete under a drive root).
- Full suite 485 passed, 1 skipped (19:25), after making a missing binary a failure the steps fall back on (seven
  world_day tests had found the gap: importing planet_store_day points WD.EXE at a daily copy the worktree lacks).
  Branch rebased on main (main had no code changes in between).

**Changed groups and hidden flags (19:30-19:26 by the clock, after the above).** `rows` op groups: both recounts sorted
by (key * 1024 + quest, row bytes), each group compared row for row (Python compares a 128-bit fingerprint: the same
answer but for a collision); rowscmp with 5190 and seed 2 on f60, f4, f61: tier 1, the whole delta (11.8 s to 2.1 s)
and the old rows equal. `rows` op hidden (notes_day._hidden_file): the world's own clip, 11-28 back to 11-21 so flags
flip (552), on copies of the same three files: files and counts equal, 13.8 s to 7.1 s; forward (11-21 to 11-28) no
flag changes, also equal. Full suite 486 passed, 1 skipped.

**Rectangles and the cover's marks (20:47-21:10; owner, about 20:45: "Yes, keep going").**
- **Rectangles** (`tilestore rects`, `rects.rs`). merge_rects_overlap keeps the first best neighbour among equal gains
  while walking Python sets of rectangle ids, and ties are common on the grid, so equality needs CPython's set
  iteration order. Emulated: an int's hash is itself; the table, the 9-slot linear probes, perturb >>= 5, the resize
  at fill * 5 >= mask * 3 to used * 4, insert_clean on resize, discard leaving a dummy. A first emulation took the first
  dummy seen and failed once sets grew; CPython 3.14 reuses the last one (a fetched read of setobject.c), and keeps a
  small table untouched when it has no dummies; with both, 0 mismatches against real sets over 1,200 random add and
  discard runs. Floats follow Python's floor division (floatobject.c's), builtin min/max (first on ties) and
  np.maximum/minimum (x1 on ties); the cell widths come from numpy. rectcmp with 5190's live changed nodes: 5% (166,695
  cells, 37,177 rectangles) and all (1,472,692 cells, 775,557 runs, 67,984 rectangles in 1,038 cells) equal bit for bit
  in the same order; 20.5 s to 1.4 s.
- **The cover's marks** (`tilestore marks`, `world_tier2.DeferredMarks`). 11-28's cover: ways 81 s, relations 46 s, the
  unique 24 s. The cover keeps its rules and per-line loops; what it marks is handed over (segment steps worked out by
  numpy as before, cell widths from numpy) and Rust makes the codes. markscmp on 5190 with the planet's node file, no
  store hooks: 5,718,585 codes, the stats and the marks by kind equal; 180 s to 80 s, numpy first on a cold node file
  (its 'nodes' 21.5 s against 2.8 s), so the true gain is smaller. Left in 'ways' (57 s): _lines and _quest_points, a
  Python loop per line; _quest_points sums with numpy's pairwise sum, so it moves with the rules and the store context.
- Full suite 488 passed, 1 skipped (21:06).

**The whole cover in Rust (21:15-21:50; owner, 21:13: "Yes, keep going").**
- Split first: of 11-28's store context (409 s) the binary took 137 s before the update and 175 s after it, Python
  about 97 s; the cover 194 s. So `tilestore cover` reads the store's answers itself (the seven context folders, the
  ways folders) and does DayContext's hooks and the cover; Python still asks the store (it needs the answers to form
  the next asks), which moves with the loop later.
- Float gates before writing it: numpy's float sum is 0.0 + its pairwise sum (n < 8 a loop, eight accumulators to 128,
  halves cut at a multiple of 8): 0 of 3,252 cases off, contiguous and strided; first + pairwise(rest) is off in 1,272.
  Rust's cos, radians and hypot equal math.cos, np.radians and np.hypot bit for bit on 10^6 values (math.hypot is
  not np.hypot: 166,986 differ, and the cover uses np.hypot). numpy's cos equals math.cos on 4M values here.
- Fixture: the Europe rehearsal kept 2026-11-10 whole (seven context folders, ways-old, ways-new, t2/codes.npy,
  day.json). Python rebuilt from them (the diff narrowed by clip_keep, held as the live after() makes it) matches the
  day's own codes and stats but for the old rows of D-1 (gone) and "km2 by outline" (rounded since 11-16). clip_keep
  builds its dicts from sets, so the Rust cover takes Python's dict orders as id lists; node places go in as tables
  (any node place format).
- Rust against Python: rehearsal day equal at the first run (117,705 codes, stats in order, marks by kind, skipped
  types); planet scale on 5190 with generation 27 asked as both days, the world's 889,455 old rows: 19,418,782 codes
  and the rest equal; Python's hooks 44.6 s and cover 159.5 s against 41.6 s. Moved nodes were 0 there (the diff is
  already in the store), which the rehearsal day covers. A true D-1 planet pair waits for 5191 (generation 27 is its
  D-1 until the 14:45 update prunes the pairs).
- world_day: the cover by tilestore cover (`SCOQ_RUST_COVER`), the hooks built only when Python does it. Full suite 488
  passed, 1 skipped.

**All switches together (21:55-22:30; owner, 21:52: "Integration check first").** No day can be replayed whole: the
rehearsal store's generation 0 was compacted away and the 11-09/11-10 Europe clips have aged out; the live store
cannot be rewound. So `replayday.py` replays the rehearsal's kept 11-10 through world_day.run twice, every Rust switch
off and then on, each in its own process: the world re-seeded to D-1 from the seed dumps (big inputs hard-linked),
the node index with an empty overlay, the store's answers of that day from what it kept (contexts, ways-old,
ways-new) through patched lookups, the store neither updated nor compacted, tier 2's recount empty on both sides.
The first try stopped on both sides at the note engines (part outlines under `.scratch/world-places`, relative to the
checkout): a second junction. Then: off 364 s, on 292 s (read diff 85 s to 13.5 s); 6,947 outputs equal, all sixteen
world.bin and world-keys.npy, place-sets.json, touched.npy, rects.npy, the counts, world.json and day.json with
seconds aside, tier 2's engine files and the day cache's marker (seconds aside). The replay worlds deleted, the
report kept in the worktree's `.scratch/replay/`.

**The store context's asks (22:35-22:55; owner, 22:33: "Yes, start the loop").** A review first: the 5190 planet run
cannot prove the ask-forming (no moved nodes), but the rehearsal's seven kept folders still hold their asks
(in-*.npy). So: Python's forming, the store call faked to hand back the kept answers, reproduces all seven folders'
asks byte for byte, file sets too (8,627 moved nodes, 1,228 contained, 446 held); then `tilestore dayctx form` from the
same answers: equal too. `dayctx before|after` runs the queries in-process (context.rs) and keeps derived-before/
(moved, contained, held). At planet scale on 5190, generation 27: Python's DayContext 351 s, Rust's 217 s, the 130
answer files equal byte for byte; one process peaked at 8.75 GiB private (the largest single query had 8.0). world_day
holds a ThinContext; if Rust's after fails, Python's after runs on a DayContext made from the folders WITH the moved
nodes (DayContext.load alone has none: its after-x would quietly ask no nodes); a failed before wipes the folder
first. Tests: tests/test_rust_dayctx.py; full suite 490 passed, 1 skipped. `d1window.sh` written for the one true D-1
planet check (5191 at generation 27, 11:15-13:30 tomorrow); it refused tonight (no diff yet), as it should.

**The D-1 check scheduled (22:58-23:05; owner: "Yes, schedule it").** Task `kk-SCOpenQuests-d1window` (the project's
naming, Interactive like its siblings, conhost --headless bash): one-off triggers 11-29 12:00 and 12:40 (the second
exits at once if the first finished), DeleteExpiredTaskAfter a day, 2 h limit. Started once by hand at 23:04: it
refused ("no diff ... 5191 ... yet") into .scratch/d1window.log in the worktree, so the launch path works.

## 2026-11-29: the true D-1 planet check

12:00 and 12:40: both runs of kk-SCOpenQuests-d1window refused with "the store is at generation , not 27".
d1window.sh put an MSYS path (/c/Users/...) inside a `python -c` string, which MSYS does not convert, so Windows
Python could not open store.json. Fixed (cygpath -m) and run by hand at 12:59 (diff 5191 present since the 11:15
inputs, store still at generation 27, no world day running).

- Cover: 16,356,266 codes equal, stats equal in order, marks by kind equal, skipped types equal; 597,463 moved nodes;
  Python hooks 18.3 s plus cover 174.3 s, Rust cover 48.4 s; inputs (diff read, store reads) 637 s.
- dayctx: 170 files; 160 equal, the v_* files of before-x and after-x (the moved nodes' vertex ways) differed. Cause:
  context.rs's node ask read its tiles in the order of a HashMap's keys, randomly seeded per process, and wrote the
  vertex ways in tile order. Both paths run that code, so Python's own runs would differ from each other too. Sorted
  the keys (the crossing and points asks already did), rebuilt the worktree's binary, reran: all 170 files equal byte
  for byte. Python 219.2 s, Rust 245.8 s: no speed win on this diff (5190 had 351 s to 217 s); peak 8.86 GiB.

## 2026-11-29: the loop's rules, before its code

Owner, about 13:40, asked whether to start the loop's safety rules now: "yes". Three read-only agents surveyed the
loop at cb08721dc (the markers, lock and resume; the engine room and QoS; the day's steps and who reads its log);
the claims the hazards rest on were checked by hand (STOPPED checked before the waits and RUNNING after, PSD 664-701;
RUNNING written, not created exclusively; world.json written in place, WD 1136; gate.json copied after compact,
PSD 392-402; rows_rust's log defaulting to WD's own). Written: design/topics/the-world-loop-in-rust-what-it-must-keep.md.
Findings worth keeping: most of the loop's safety (the resume state machine, HOLD, RUNNING, the publish in
`finally`, the order of `store_tail`) is pinned by no test; `day_steps` is tested only on hand-written log lines;
running engines are never killed, and a kill reaches only the cmd.exe launcher; `day.pkl` being a pickle means the
switch from the Python loop to a Rust one can only happen between days.

## 2026-11-29: step 1 of the loop, its rules pinned

Owner, about 14:20, asked whether to start the missing tests against the Python loop: "yes". Written after the 11-29
day had ended (16:31, publish 16:44) and run at about 18:30, no loop running: tests/test_loop_rules.py on the
branch (ca72bd023), 39 tests, every path a temporary folder. Fixtures: 11-29's block of logs/planet-store.log (lines
16847-17460, 50 KB) and the steps.json that day kept; `day_steps` over the block equals it, `watch` aside.
Checked the tests bite: three breaks of planet_store_day made by hand and undone (the publish before RUNNING's
removal, gate.json copied before compact, HOLD ignored) failed six tests. Full suite 529 passed, 1 skipped.
Still pinned by none: L22 (running engines never killed: needs a world_day pool test), L29, L30's switches; the
disk check's skip on a resumed day.

## 2026-11-29: step 2 begins, the engine dumps into rows (tilestore ingest)

Owner, about 18:40: "go ahead" (step 2, the data work left in Python). Measured first: on 11-29's live day (main's
Python) most of finish's time is in steps the branch already has in Rust; what is left in Python is glue around Rust
calls, and one piece of real logic every tier uses: world_day.dump_rows (placesets.ingest, world_state.renumber,
rect_to_cell, the note quest dropped) and the callers' np.unique. Ported as `tilestore ingest`
(tilestore/src/ingest.rs; branch 0af096970), behind SCOQ_RUST_INGEST, falling back to dump_rows.
- tilecheck/ingestcmp.py on the rehearsal's kept 2026-11-10: tier 1's 16 dumps and tier 2's 32, each from the
  world's place-set table and from an empty one (every set interned): rows and table byte for byte, all four on the
  first run. Tier 2: 4,472,093 rows, Python 21.7 s, Rust 0.45 s.
- tests/test_rust_ingest.py: 5 tests (synthetic dumps with repeats, a note row, a dump's own quest order, new parts,
  rectangle pseudo parts and a `city:x-y` left alone; an empty table; no binary; quests not the world's).
- The replay of 2026-11-10, every switch off against every switch on (DAYCTX and INGEST added to its switches):
  6,947 outputs equal; the on side logged `tilestore ingest: 0.1 s`.
Seen on the way: note_quests' empty PBF is still written by pyosmium (notes_day.empty_pbf), so pyosmium is still on
the daily path.

## 2026-11-29 evening: step 2, the round trip, route and the empty PBF

- ingest on the planet's table (369 MB: 1,814,639 parts, 7,779,129 sets): the first wiring wrote the whole table
  out and back each call (5.4 s; Python's tier 1 ingest is 9 s a planet day). Now the binary reads place-sets.json
  itself with a reader of its own (not a serde Value) and only what was interned since goes either way: 2.5 s a call.
  Equal again everywhere, now through WD.ingest_rust (the real path), in two calls (the second given what the first
  interned). The full suite caught test_day_cache's kept-group test faking dump_rows with no table: it now pins
  SCOQ_RUST_INGEST off.
- world_state.route as `tilestore rows` route (branch 811ae2f62): 231,063,474 planet rows against the planet's 128
  rects (numpy 83 s, Rust 15 s) and 222,111,690 against the rehearsal's 16 (38,951,770 in none) equal.
- notes_day.empty_pbf as `tilestore emptypbf` (a9f027da9): the note engines of the rehearsal's f0, f5, f9 on the
  pyosmium file and on Rust's give the same counts and snapshots, the run's seconds and the input file's sha256 aside.
- Replays of 2026-11-10, every switch off against on: 6,947 outputs equal after ingest, again after route.
- Moved to the skeleton's whole-day comparison: rect_groups and the rest of after_cover (glue whose outputs the
  day's files show). Left with own proofs: the gate's compare, notes_table/open_keys (cached per clip; a Rust float
  parse would have to round as Python's at its 6-decimal truncation).
- The replay again with EMPTYPBF among the switches (19:51): 6,947 outputs equal; the on side's 16 note engines read
  Rust's empty PBF (113 bytes), the off side's pyosmium's (102).

## 2026-11-29 late evening: step 2, the gate's compare

- Owner, 22:24: "continue" (after the ask "port the gate's compare, or decide the Rust loop's open questions?"),
  taken as the gate's compare; the loop's decisions still wait on the owner. The loop idle: 11-29 done 16:31,
  published 16:44, next day 11-30 at 14:45.
- The day's gate engines are deleted with its work folder, so they were run again on europe-2026-11-29 into
  .scratch/rust-gate/out-1129 (22:25-22:30; 49, 91, 36, 40 s). compare_py over them is the kept
  W/days/2026-11-29/gate.json, its timings aside: 19 of 32 equal, open 19,351,658 against 19,351,680.
- `tilestore gate` (branch 1f554ffa8), world_gate.compare_rust, compare_py the fallback (SCOQ_RUST_GATE=0, no
  binary, or a refusal: compare_py then raises what it raised). The advisor's catch: numpy writes counts.npz with
  zip64 local headers (sizes 0xFFFFFFFF, seen on the planet's file), and CPython's zipfile moves an entry's sizes in
  the central directory to the zip64 extra past 2^31-1 bytes; m.npy is 1,999,785,944 bytes at 11-29, about 29.8M
  rows from the cliff. So no size is read from the zip: an entry is found by name and read for its npy shape.
- Equal as json.dumps(indent=1) text (tools/stream/tilecheck/gatecmp.py, compare_rust called itself, never the
  fallback): 11-29 (7,678 chars; numpy 2.0 s, Rust 1.3 s); 11-28's counts against 11-29's snapshots, clock relabelled
  (0 of 32 equal, 36,730 chars, a PASS); 11-27's the same way (a FAIL: open 19,346,980 against 19,351,658); synthetic
  counts of 30M rows with m.npy 2,160,000,128 bytes (its central directory entry checked: sizes 0xFFFFFFFF, 20-byte
  zip64 extra). tests/test_rust_gate.py, 15: a missing city, a clip with no open quests, a quest on one side, 7
  differing, 31 cities, rows and parts listed twice, a city in two snapshots, no clock, nothing open, and the
  refusals (another clock, a float measure, a missing snapshot) falling back to numpy's raise or result. Suite 555
  passed, 1 skipped.
- Correction: m.npy at 11-29 is 27.77M rows; the zip64 cliff (2^31-1 bytes, 72 bytes a row) is at about 29.83M,
  so about 2.05M rows (7%) away, not "29.8M rows from the cliff".
- The advisor's other catches, done (d6effdbd5): the binary now reads every entry to its end and checks its CRC-32
  (zipfile raises on a bad one; a test flips m.npy's), draining m.npy past the last gate city's row costs nothing
  measurable (1.2 s, 11-29 still equal); planet_store_day sets WG.EXE to the run's copy of the binary, as it does
  for the world day's other modules. Suite 556 passed, 1 skipped; cargo test 13; the synthetic 2.16 GB case equal
  again. .scratch/rust-gate/out-1129 (137 MB, the rerun's snapshots) kept as the proof's input, rerunnable while
  W/counts/2026-11-29 exists.

## 2026-11-30 13:51: the loop's decisions

The owner answered the four asks ("Loop decisions"):
- Hazards: all three groups into the live loop on main: start/stop (H1 H2 H4 H9), safe writes (H3), records (H5 H7
  H8). Tests first, one commit each, between days.
- day.pkl: "JSON, Rust loop only".
- Shadow days: "Measure, then decide" (a hard-linked planet copy's disk, before anything is copied).
- notes_table / open_keys: "Port it too".
Recorded 13:55, 50 minutes before the 11-30 day; no fix made beside it.
