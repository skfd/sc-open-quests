# 2026-12-08: the gate said not now, for memory

The first clean day with the count in pieces (0233cdb4f) and empty reads (42aaa9177), zlib1's third; qos `high`.

- 14:45 start; 14:48 `== day 2026-12-08: diff 5200 on generation 36`.
- 16:39:52 `world finish 2026-12-08: 5614 s`; `counts: count files` 154.0 s (12-06, the count in pieces' first day:
  218.0; 12-03..05 on the old count: 204.5, 201.9, 209.6). No `read no tiles` line.
- Tier 2 reads (from the reads' .json files; no engines.json, the day is not done), 127 each way, all zlib1:

| | 12-07 new | 12-08 new | 12-07 old | 12-08 old |
|---|---|---|---|---|
| seconds summed | 469 | 522 | 403 | 517 |
| secondsWrite | 62 | 57 | 50 | 56 |
| index / payloads / rel payloads / decode | 87 / 203 / 125 / 54 | 99 / 235 / 128 / 63 | 77 / 178 / 105 / 47 | 100 / 234 / 126 / 62 |
| peak GiB | 12.22 | 16.77 | 12.32 | 17.44 |
| tiles | 380,603 | 494,938 | 375,910 | 488,825 |

  Longest: f127 45.5 s new (149,119 tiles; payloads 32.8), 33.2 s old (149,092; payloads 25.3); f127 had 89,295
  tiles on 12-07. The next longest are 10-13 s. The peak follows f127's size.
- 16:40:55 `gate heap: europe-west given 22,528 MB, peak 23,741 MB (105% of it)`. Then europe-central waited:
  17:40:55 `not now: not enough memory for the engine for gate europe-central after waiting 60 min: the machine can
  spare 20 GB of heap (45 GB free, 29 GB commit left, 8 GB kept back) and the engine for gate europe-central needs
  27 GB`. Run ended with 0 days, exit 0, no STOPPED; 17:43 publish (135 s) had no new day.
- 18:45 (the step 3 turn): 30.5 GB commit free of 111.6, 44.7 GB RAM free; `claude` 60 processes 26.3 GB; svchost 4.7,
  WindowsTerminal 2.9, qbittorrent 2.6, vmmemWSL 2.1. Disk 81 GiB.
- Step 3 (`speed-read-order`) not installed: 12-08 is neither gated nor published. No run started by hand: with 30.5
  GB free the gate would wait an hour and say not now again. Moved to 12-09 18:45.
- Three of the last four days stopped or held for memory (12-05 tier 1, 12-06 the count, 12-08 the gate); each time about
  60 Claude processes held about 26 GB.
- 12-09 13:02, owner: "can we continue?". 31.8 GB commit free, `claude` 58 processes 25.0 GB, disk 71 GiB (81 at
  12-08 18:50, the loop idle). 13:03 `schtasks /Run`: `== day 2026-12-08: resuming (the store at generation 37, the world
  at 2026-12-08)`; `memory busy: the machine can spare 23 GB of heap (46 GB free, 31 GB commit left, 8 GB kept back)
  and the engine for gate europe-central needs 27 GB; waited 0 of up to 60 min`.
- 13:03-14:03 `memory busy` every 5 min, 23 to 25 GB to spare (31-33 GB commit left); 14:03:06 `not now` again, run
  ended with 0 days. Disk 69 GiB at 14:03. The 14:45 scheduled run is the next try.
- 14:45 the scheduled run: `== day 2026-12-08: resuming (the store at generation 37, the world at 2026-12-08)`;
  15:45:03 `not now` again (24 GB to spare, 48 GB free, 33 GB commit left). 15:47 publish (174 s), no new day.
- 18:45 (the step 3 turn): 33.2 GB commit free, `claude` 57 processes 24.5 GB; disk 69 GiB. Under the 36 GB the turn
  asks before a retry: nothing started, nothing installed; the turn moved to 12-10 18:45.
- Three `not now` at the same gate, each 2-7 GB short. Ways out, for the owner: free commit (Claude sessions), raise
  the commit limit (a larger page file), or a smaller heap for the gate's europe-central engine (not built).

## 12-10, 00:55: the gate runs

- The owner asked how things were going (00:55). 42.2 GB commit free, `claude` 38 processes 12.7 GB; disk 65.3 GiB.
  Over the 36 GB, so `schtasks /Run /TN kk-SCOpenQuests-planetstore` at 00:55 (no-quiet-hours applies here).
  00:55:56 `engine heap, gate europe-central: -Xmx33g`: the engine started. qos `high` (12-10's line).
- 01:03:05 `gate 2026-12-08: PASS`, +11 (19,382,835 clip, 19,382,846 world; worst city 0.00177%). europe-central
  given 33,792 MB, peak 37,008 MB (110%); east 85%, msk 83%. 01:19:57 day 12-08 done (generation 37). The run went on to
  12-09 at 01:28 (diff 5201); the publish comes at the run's end. 02:26: disk 157.4 GiB free (the 65 of 00:55 was the
  held day's own files), so 12-09 is not short of disk. The first watcher hit its 90 min limit at 02:25, before the
  publish; a second one is armed.
- 04:27: 12-09 still in tier 2 (its clock 12,682 s), engines one at a time: `20 GB commit left, 1 alive`, waits of 69
  and 242 s. Commit 16.7 GB free; the loop's own python holds 20.1 GB, `claude` 36 processes 11.9 GB. Disk 83.8 GiB.
  The second watcher hit its 2 h limit (the longest allowed) before the gate; not re-armed. The 14:45 task run or
  the 18:45 step-3 turn reads how it ended.

## 12-10 17:55: caught up

12-09 finished in the hand-started run at 05:22 (14,053 s; gate PASS +11, 21 of 32 cities equal; compact 625 s,
40.3 times its 26-day median; tier 1 engines 2.1 times theirs) and both 12-08 and 12-09 published at 05:39 (983 s).
12-10 ran on the schedule at 14:45: 7,599 s, gate PASS +11, published 17:09. Disk 184 GiB free at 17:53.
