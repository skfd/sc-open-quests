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
