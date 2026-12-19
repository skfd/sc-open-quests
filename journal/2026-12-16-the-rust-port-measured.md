# 2026-12-16: the Rust port of the world day, measured before it is decided

A trial advisor (night-advisors, "conscience") asked whether the port is still wanted, now that the day runs
unattended in under two and a half hours. Checked against the logs, 00:45-01:20:

- **The day is not newly fast.** Diff taken to done: 11-28 7,476 s, 11-29 6,201, 11-30 7,411, 12-01 8,675; 12-11 to
  12-15 8,049, 7,405, 8,405, 7,514, 8,166. From 14:45 to the end of the publish 2 h 20 to 2 h 42. What is new is six
  unattended days in a row (12-10 to 12-15).
- **The four days before them:** 12-06 the count out of memory three times (fixed in Python since), 12-07 an engine on
  an empty read (fixed), 12-08 the gate's engine short of commit three times, also in freshly started runs, 12-09 in
  the run started by hand at 00:55 (14,053 s).
- **The branch:** head 056f28b6f since 11-30, 144 commits behind main, no conflicts in the text.
- **What it would gain was an estimate:** 10 to 17 minutes a day, nearly all in the sixteen steps already built;
  memory unmeasured. 12-15's largest costs are not Python (tier 2 reads 2,070 s, already Rust; its engines 1,386 s).

**Owner, about 01:20:** "i want to finish it to a point where we have concrete numbers to compare. we are optimising
daily run because our next step is the weekly backfill where any resource win will be significant i think". The merge
rule of 11-28 stands.

**To settle in the backfill talk (12-16 18:30): which design.** The written one is monthly (118 dates, 12-17 days of
this machine), each date sliced from the history file and counted whole by the engine; it runs almost none of the
ported steps. Weekly from 2017-01 is about 517 dates: at the same 2.5-3.5 h a date, 54 to 75 days. The port would
count only if the backfill rolled forward by weekly diffs through the world day's steps, which nobody has designed.

## The rehearsal day, both ways (01:34-01:58)

Main merged into the branch (558fe0b4f), built; suite 598 passed, 2 failed (main's newer tier 2 tests faked
`dump_rows`, which the branch runs in Rust), both pinned (a29589415) and their file passes; the whole suite not rerun
since. `replayday.py`, Rust first, under the new `tilecheck/memwatch.py` (private bytes, CPU and I/O by kind, read
from outside):

| 2026-11-10, Europe rehearsal | Rust | Python |
|---|---:|---:|
| results | 6,947 equal | |
| CPU outside the engines | 97 s | 242 s |
| peak memory outside the engines | 7.6 GiB | 11.3 GiB |
| the engines' CPU | 979 s | 900 s |
| wall | 760 s | 674 s |

The wall says nothing: Rust ran first on a cold disk, and tier 1's engines, the same on both sides, took 410 s against
218. `dayctx` fell back to Python there because that store's generation 0 is compacted away.

## The shadow day (owner, about 02:45: "Yes, today at 11:30")

`tilecheck/shadowday.py` (b3b8c83f9): between the diff's arrival and 14:45 the branch runs 12-16's day on a hard-linked
copy of the store and the world (`.scratch/rust-shadow`, about 105 GiB, deleted at the end or at 14:15); then it
watches the live Python day on the same diff and compares seconds, memory, CPU, disk and a hash of every result. Files
written in place are copied, not linked; the live files' sizes and times are compared before and after, and a change
writes HOLD. One-off task `kk-SCOpenQuests-rustshadow`, 12-16 11:26. A dry run on 12-15's diff started 02:53.

## The dry run of the shadow (02:53-04:35) and what followed

On 12-15's diff, already applied, so its counts mean nothing; its seconds and bytes do. It stopped at the note engines,
97 minutes in: the script's fault, not the port's (`note_quests` took its base from the worktree, where the cells'
boundaries are not). Fixed in a83ee62a6; a failed engine's log is now kept. No live file moved, the copy deleted itself.

What it had not reached was then run on copies of the world at 12-15, each deleted after, no live file moved:
the notes refresh (225 s, all 128 clips as the live ones), the note engines and counts (205 s; the counts as the live
day's), the hashes and the comparison, and the day's record (`touched.npy`, `rects.npy` as numpy makes them). So every
step has run at planet size, but **not yet all in one run**.

Measured to the point it stopped: prepare 333 s, update 702 s; 5,917 s in all; peak private memory outside the engines
19.0 GiB (the update's tilestore), all together 32.5 GiB; tilestore's CPU 8,394 s, the engines' 58,071 s; the disk's low
62 GiB free from 182 (the script ends itself under 48).

**Two disk steps looked slow there against the live 12-15:** the tier 1 rewrite 406 s against 187, the engine files 446 s
(432 of them writes) against 223. The rewrite run alone, both ways on one copy (57 GB read and written, about 3.9 million
rows dropped a run, 60 s of rest before each, 04:46-04:54):

| run | 1 Rust | 2 Python | 3 Python | 4 Rust |
|---|---:|---:|---:|---:|
| seconds | 48 | 100 | 89 | 43 |

So the rewrite's code is twice as fast by Rust, and the 406 s were the disk's state inside that run; why is not known.
The engine files were not tested alone. Wall seconds of the disk steps in one run against another are weak evidence:
read them beside the bytes a second in `shadow-mem.csv` and `live-mem.csv`.

The branch's whole suite after these changes (a83ee62a6, pytest, 04:57): 600 passed, 1 skipped.

## The shadow day: ended by its own disk floor, no results to compare (11:26-13:42)

On 12-16's diff (5208). At 13:42:00 the script ended it at 47 GiB free, under its floor of 48, inside tier 2's delta, the
last rewrite of the world's files. Left undone: the rest of the delta, notes, counts, record, hashes. **So there is no
planet-size proof that the results are equal.** Cause: the space was set too tight. The dry run had used 120 GiB; this run
started from 176 free and used 129, the notes refresh among it (the owner was told about 105). The copy was deleted by
13:45, no live file moved (7,815 compared), no HOLD; 185 GiB free at 14:19, the live day asks for 115.

Measured until then: 8,144 s with the notes refresh (325 s); prepare 409 s, update 690 s; tier 2 from 12:41 to 13:39;
peak private memory 33.1 GiB in all, 20.6 outside the engines; tilestore's CPU 8,406 s, the engines' 61,955 s.

**The engine files took 2,221 s** (446 in the dry run, 223 by Python in the live 12-15 day): 613,446 small files,
0.4 GiB written, 378 s of tilestore's CPU; so it waited on making files, not on bytes. Cause not known; a scanner that
looks at each new file, differently by folder or by program, is one to test. The tier 1 rewrite took about 100 s here
(406 in the dry run).
The watcher goes on and measures the live day.

## The comparison on the planet, 12-16's diff (written 12-16 17:50)

**The live day:** gate PASS (+18, worst city 0.00177%), generation 45, 10,400 s from 14:50 to 17:43, because it compacted
pack 38 (1,544 s against a median of 23; no link to the shadow: packs 38, 42 and 44 were past a quarter dead).

**Same stretch on both sides:** from the start of prepare to the end of tier 2's recount (`tier 2 groups`), the last point
the shadow reached; notes refresh before it and gate, checks, compaction, publish after it left out. Rust 11:31:39 to
13:39:46, Python 14:50:34 to 16:50:33.

| | Rust | Python |
|---|---:|---:|
| seconds, the stretch | 7,687 | 7,199 |
| of it the engine files | 2,222 | 232 |
| the rest | 5,465 | 6,967 |
| CPU outside the engines | 8,472 s | 12,570 s |
| the engines' CPU | 61,955 s | 62,014 s |
| peak memory outside the engines | 20.6 GiB | 29.0 GiB |
| mean memory outside the engines | 8.4 GiB | 13.3 GiB |
| peak memory, all | 33.1 GiB | 38.5 GiB |
| mean memory, all | 13.3 GiB | 18.0 GiB |
| read / written | 454 / 130 GiB | 564 / 126 GiB |

| step, wall by the logs' lines | Rust | Python |
|---|---:|---:|
| prepare, with day.pkl | 409 | 504 |
| update (the same Rust on both sides) | 693 | 900 |
| day.pkl back, context after, member ways | 286 | 452 |
| cover and rectangles | 106 | 420 |
| engine files | 2,222 | 232 |
| tier 1's small pbf | 17 | 51 |
| tier 1's engines (the same) | 336 | 421 |
| tier 1's ingest and rewrite | 106 | 180 |
| tier 2's reads, engines, ingest | 3,512 | 4,038 |

- **Results:** not compared, the shadow had none. What both logs state on the way is equal: all 33 cover statistics,
  307,734 rectangles from 6,071,861 runs, tier 1's rows (621,649 out, 1,002,741 in), the MB of each of the 254 groups.
  Strong for the steps up to the engines, nothing about the last rewrite, notes and counts on this day.
- **What the port cannot touch:** the engines are 83% of the live stretch's CPU. By the clock, tier 2's reads (2,726, Rust
  already), the engines (1,733) and the update (896) are 5,355 of 7,199 s, 74%.
- **Tier 2 was 526 s shorter by Rust with the same engines and reads' code.** The engine room waited for free memory
  2,268 s (summed over engines) beside Python, 399 beside Rust: the smaller parent lets engines start. The free memory
  also depends on what else is open, so this is likely, not proven.
- **As measured Rust was 488 s slower.** Without the engine files on both sides it was 1,502 s (25 min) shorter. That is
  what leaving that one step to Python (`SCOQ_RUST_ENGINE_FILES=0`) could give, not measured in one run; Rust's best
  there so far is 446 s, twice Python's. Of the 25 min, steps with the same code on both sides make up 818 s (update
  207, tier 1's engines 85, tier 2 526, part of that likely the memory waits): so 11 to 25 min. After the stretch, 997 s
  of Python's steps not compared; alone on copies: the files' count 56 s against 225, the day's record 1 against 96.
- **Caveats:** one day; the two ran at different hours, and the same code ran faster in the shadow's (update 693 s against
  900, tier 1's engines 336 against 421), so the hour favoured Rust; what else was open on the machine differed.

**For the weekly backfill** (517 dates from 2017-01):
- *Each date cut from history and counted whole* (the written design): none of the ported steps run. The port saves
  nothing. 54-75 days at 2.5-3.5 h a date.
- *Rolled forward by weekly diffs:* as measured, about 3 days lost over 517 dates; with the engine files left to Python,
  11-25 min x 517 = 4-9 days saved, of at least 45-62 (517 x a daily day's 7,500-10,400 s; a week's diff reaches more
  than a day's, unmeasured). Nobody has designed this way yet.
- In both designs the engines are most of the CPU, so a saving there weighs more than the port's main loop.

**Published** 18:02, `publish: exit 0`, 0 mismatches. The task `kk-SCOpenQuests-rustshadow` is deleted.

**The engine files alone (18:02-18:06):** 51,121 files (a twelfth of 12-16's rectangles) by each writer, 8 threads for
Rust, in a folder like the shadow's and in one beside the live day's, order R P P R R P P R, the live world only read:

| | shadow's folder | live day's side |
|---|---:|---:|
| Rust, files a second | 1,337 and 1,372 | 1,377 and 1,379 |
| Python, files a second | 2,805 and 2,812 | 2,836 and 2,819 |

So the folder does not matter and the program does: **`tilestore engfiles` is half as fast as Python**, as in the dry run
(1,600 a second). Why is not known. The shadow day's 276 a second was five times slower still and was not reproduced.

## Decided: finish the port (owner, 12-16 about 18:10)

Asked after the comparison, with parking recommended: the owner chose "Finish the port" (fix the file-writing step, port the
main loop, then whole shadow days before merging). The 11-28 merge ruling stands.

## Why the engine files are slow: not `engfiles` itself (12-16 18:13-18:45)

- **Threads do not matter:** `tilestore engfiles` on the same 51,121 files with 1 to 8 threads: 1,219 to 1,397 a second; of
  37 s the text is 2. The standalone writer says why: files made in one folder go one at a time below the program
  (20,000 files of dummy text: Rust 2,390-2,490 a second with 4 or 8 threads or with 4 processes in one folder, 4,420-4,470 with
  4 processes in 4 folders).
- **On dummy text Rust equals Python** (2,555-2,604 with 4 threads). **On the real contents a bare Rust writer is as slow as
  tilestore** (1,203-1,442 a second against Python's 2,760). So it is not `engfiles`' code; a scanner that reads contents
  and trusts python.exe more would fit, not shown. Reading the 51,121 fresh files back took the bare writer about five
  minutes.
- **The engines pay for the same files.** Their own startup timings, tier 2, summed over 254 engines (four at a time):
  opening and parsing the boundary and parts files 1,126 s on 12-14, 1,646 on 12-15, 1,644 on 12-16; by the clock
  roughly 5-7 min a day, beside the 232 s of writing them and their deletion. It is so in the live Python day too.
- **They need not exist:** each rectangle's box is in `cities.json` already (`tilestore read` takes it from there, for
  this reason); its parts are a subset of its cell's registry in the world's folder, so a list of places in that
  registry would do. An engine change (Cities.kt), so the live day and the gate share it: proposed to the owner as an
  item of its own on main, not behind the port's merge rule. Not built.

**The shadow's disk (129 GiB):** the world's files rewritten (world.bin 52.8, keys 8.0), the update's new files, the copies,
the engines' dumps (17.7, kept to the end for a resume the shadow never makes). Deleting each side's dumps once they are
rows brings it to about 111.

**Confirmed (owner, 12-16 21:19):** told that the backfill, settled as monthly and counted whole, uses almost none of the
ported steps, so that the port speeds only the daily run: "and afyer finish the port we will measure some more". So the port
is finished first, then measured again.

**`notes_table` and `open_keys` ported (12-16 21:35, branch `rust-world-day`):** `tilestore notekeys` reads the clip
itself, on all threads, and keeps no table. 12-16's clip (5,497,702 notes) at four clocks: the same arrays as Python's,
4.7 s (Python's `open_keys` alone 16.3 s with its cached table). It runs in the 12-17 shadow. The branch's suite: 603 passed,
2 failed beside the running group proof (`test_qos`, which wants 80% of a core; passes when the machine is free). Left of
the port: the main loop (`tilestore day`) and the glue listed with it in the topic's §8.

## The small engine files gone: proven equal on the planet's 127 groups (12-16 21:16-22:16)

Branch `engine-inline-boxes` (owner, 12-16: "Build it, ask before install"): `cities.json` holds each rectangle's box and the
places of its parts in its cell's registry; the engine (Cities.kt) takes a city without "boundary" so, and reads one with it as
before. `SCOQ_INLINE_BOXES=0` writes the files again. `tilecheck/inlineproof.py`, 12-16's 307,734 rectangles on generation 45,
every group counted by the live engine over files and by the new one without, on the same map data:

- **58,038,814 rows with their place sets equal in all 127 groups**, and the snapshots. (One, f9, named another commit: main was
  committed to between its two runs; run eight times more, all equal.) An engine numbers its place sets as its threads
  meet them, the live one against itself too, so the rows are compared as the day reads them, not byte for byte.
- Writing: 13 s against 360 here (183 and 344 in the trials before; 232 in the live day).
- Engines: 4,337 s summed against 4,765, four at a time; their start 235 against 587. One date; a day does two. The live
  12-16 day spent 1,644 s summed on opening and parsing these files over both, more than here.
- So about 7 minutes a day: 3.7 of writing, 1.8 a date of engines by the clock; not measured in a whole day.
- Tests: Python 554 passed, 3 skipped; engine 121, none failed, 4 skipped.

Install (the owner's word first): merge to main and `installDist`, between days. The port's `engfiles.rs` then follows the
same form.

**12-16, 22:15-23:00, the port goes on.** The rehearsal day both ways with the notes step: 6,947 files equal, none differ (its
`dayctx before` falls back to Python as it always has there: the rehearsal's store is at D already). An engine lists its place
sets as its threads meet them, so two right planet days number a day's new sets differently: `shadowday.py` now also compares
every file's rows, the sets, the parts and the counts by part id, in any order (a renumbered, shuffled world is equal; a changed
flag, place, repeat or count is seen; 248 s on the planet). Full rehearsal of the 12-17 shadow started 22:51 on 5208
(`shadow-out/2026-12-17-dry`). The main loop is begun in its own worktree, `sc-open-quests-rust-loop` (branch `rust-world-loop`), so that the
12-17 shadow's code stays as rehearsed: engine room, markers, launcher; 39 Rust tests pass.

**12-17 14:20: no second shadow day.** The PC crashed on 12-16 at 23:03 (bugcheck 0x119, Windows' video scheduler; the earlier
unclean stops 10-25 and 11-27 not looked into), twelve minutes into the rehearsal, in the store's update on the copy, which held
about 4 GiB then. The copy stayed behind, so the 11:26 run refused to start ("a shadow before this one was not cleaned up"),
deleted it and went on to watch the live day. Nothing of the live store or world has changed since the rehearsal began;
store, world and the node file are at 12-16. Still not reached by any full-size run: the tail after tier 2's recount and the
comparison of results. To mend before the next: `shadowday.py all` clears a copy left by a dead run, then starts.

**12-17 evening: the live day, the small engine files installed, a shadow day set for 12-18.** The live 12-17 day ended
17:14 (8,628 s; world finish 6,409, tier 2 reads 2,486, tier 2 engine 1,268), published 17:31, 0 mismatches. The watcher
measured it whole (`shadow-out/2026-12-17/live-mem.json`, 9,650 samples over 10,005 s): peak of everything 47.0 GiB
(16:30), of everything but the engines 38.4, the engines alone 44.0 (17:04), the tilestore 22.0, Python 16.5; mean 22.2.
CPU seconds: engines 68,951, tilestore 8,060, the loop 4,636, Python children 2,996. Read 793 GiB, written 204. The task
`kk-SCOpenQuests-rustshadow` is deleted.

Before the install (`inlineproof.py --old-form`, new): this checkout's engine on the old files against the live one, 13
groups (the ten largest of 12-16 and three small): rows and snapshots equal in all; peak heap within 10% either way (f87
7,188 against 6,924 MB, f4 5,292 against 5,681). Then the live engine on files against the new on the inline form, the six
largest: equal, heap within 8% (f87 7,411 against 6,873). No engine failed for memory. Writing the files took 2,919 s in
that run against 232 at 17:58, for no reason found (the disk was otherwise idle by the loop; nothing else of mine ran);
the inline form 12.8 s. The note engine, live against new on the same files, plan files f12 and f52 (the most notes):
equal.

Merged to main (b1cf9c81a). Python suite 556 passed, 1 skipped; engine 121, none failed, 4 skipped for data. Given the
data that is here: CountriesTest 10 of 10; CountryMetadataTest fails only because the oracle's SC 64.1 checkout has
`core.autocrlf=true` (515 files, all equal ignoring CR); SnapshotReproduction finds no extract with a snapshot;
TorontoRegression wants the 07-16 Ontario extract, gone. `installDist` in main 19:10; the engine before it kept in
`.scratch/engine-back/before-inline-1217`. Owner, asked this evening (18:10 to 19:00) when the Rust shadow day should run: "Tomorrow 11:26
(Recommended)". `shadowday.py` now deletes a copy left by a run that is gone (97625b9e3 on `rust-world-day`); the task is
registered again for 12-18 11:26.

Smoke of the installed engine, 12-17 (`inlineproof.py --only f10,f60`): rows and snapshots equal in both. f10's files side
took 938 s against 41 inline and ended 22:53, three and a half hours after f60; not looked into (the engine room's wait is
the likely part).

**Correction, 12-19:** f10's 938 s on 12-17 were not the engine room's wait. The laptop was on battery and asleep from 19:20
to 22:53 ([2026-12-19-why-the-pc-stopped.md](2026-12-19-why-the-pc-stopped.md)).

**12-18: the first whole shadow day, equal results.** 11:26 to 13:26, exit 0; compared 17:17 with the live day: 404 results, none
differ but three (`counts.json`, `files/f39/world.bin`, `place-sets.json`) that differ only in how the places are numbered.
Seconds, Rust against Python: prepare 431 / 529, update 760 / 723, finish 5,632 / 5,528; in all 6,823 / 6,780. So no
faster yet. Rust gains in the rectangles (10 / 142), the cover (105 / 187) and reading the diff (17 / 100), and loses in the
engine files (207 / 19: its branch still writes the small files), member ways (338 / 131) and tier 1's rewrite (310 / 147);
the last two not looked into. Peak memory outside the engines 20.5 GiB / 29.0, in all 32.5 / 43.7. Disk low 111 GiB, 218 at
the start. Report: `shadow-out/2026-12-18/report.json` in the Rust worktree. The one-off task is deleted (12-19).
