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
