# 2026-12-06: 12-06's day stopped for memory, in the count

The first day with zlib1 as the read's default (f0190afe7, installed 12-05 20:32); qos `high`.

- 14:45 start; diff 5198 on generation 34. Tier 2 old and new ran through (128 groups each); tier 2 new's engines
  waited 2,830 s summed in the engine room (12-05: 1,860), about 20 GB of commit left throughout.
- 16:21 tier 2: 253,841 rectangles; recount rows 46,442,168 at D-1, 46,725,818 at D.
- 16:23-16:25: note engines start (f21, f36, f68, f125), 3 alive, 19-20 GB commit left, 8 kept back.
- 16:27:42 `STOPPED: world finish 2026-12-06 failed: MemoryError: Unable to allocate 9.33 GiB for an array with shape
  (139200134, 9) and data type int64`. Traceback: `planet_store_day.world_finish` -> `world_day.finish` (961) ->
  `counts_at` (789) -> `place_counts.count_files` (114) -> `expand` (98) -> `add_up` (79), `np.concatenate`.
  The run ended with 0 days; the 16:29 publish (136 s) had no new day.
- Why: the commit charge, as on 12-05, but this time the loop's own Python, not an engine. The engine room keeps 8 GB
  back and admits engines against what is left; the count's 9.33 GiB array (plus its parts) is not reserved, so note
  engines started beside it took the room. Finding only, nothing changed.
- 18:50: 36.6 GB commit free of 111.6, 53.7 GB RAM free; private bytes 60.0 GB, `claude` 61 processes 27.3 GB; next
  WindowsTerminal 2.6, qbittorrent 2.6, vmmemWSL 2.1. Disk 95 GiB free (the stopped day's work).

## Step 2 (zlib1) seen on the day's tier 2 reads

From the reads' own .json files in the day's work folder (no engines.json: the day did not finish):

| | 12-05 new | 12-06 new | 12-05 old | 12-06 old |
|---|---|---|---|---|
| reads | 127 | 128 | 127 | 128 |
| blobs | zlib6 | zlib1 | zlib6 | zlib1 |
| seconds summed | 717 | 526 | 692 | 695 |
| secondsWrite | 148 | 52 | 143 | 63 |
| index / payloads / rel payloads / decode | 115 / 288 / 174 / 69 | 107 / 230 / 122 / 61 | 108 / 298 / 181 / 60 | 178 / 279 / 160 / 73 |
| peak GiB | 10.72 | 6.87 | 11.64 | 6.73 |
| tiles | 392,853 | 370,851 | 391,207 | 370,204 |

Longest, new: f89 22.1 s, f103 20.8, f107 19.6; old: f111 25.0, f71 16.0, f103 16.0. f127 is not among them.
secondsWrite fell by about 60%, as zlib1 was for. The old reads' index time (178 s) is the one figure up.

## Step 3 not installed

The preconditions need 12-06 gated and published. Nothing installed, nothing restarted; reminders at 20:30 and 22:00
in case the owner resumes the day, else step 3 moves to the next passing day (12-07 18:45).
- 20:30 recheck: still STOPPED, not resumed; disk 94 GiB. Nothing installed or restarted. Step 3 moved to 12-07
  18:45; while STOPPED stands, 12-07's 14:45 run refuses as well.
- 23:01: still STOPPED; 35.9 GB commit free, claude 62 processes 27.4 GB. 23:05, owner: "resume". STOPPED copied to
  `.scratch/anomalies/STOPPED-2026-12-06.txt` and deleted; `schtasks /Run` 23:06:57, qos high: `resuming (the store at
  generation 35, the world at 2026-12-05)`.

## The resume stopped too (23:22)

- 23:08 put back to 12-05 (126 files' rows); cover, rectangles, tier 1 (128 of 128), tier 2 old and new (128 of 128
  each) kept; no engine started. 23:13 tier 2 groups; 23:18 tier 2 recount rows as at 16:21.
- 23:22:17 `STOPPED: world finish 2026-12-06 failed: MemoryError: Unable to allocate 1.04 GiB for an array with
  shape (139200134,) and data type int64`. Same path as 16:27 but one step further: `place_counts.add_up` line 81,
  `np.unique(codes, return_inverse=True)` (16:27 failed at line 79, the 9.33 GiB `np.concatenate` of the sums).
  23:22:21 `qos: processes not read (OSError: [Errno 1455] CreateToolhelp32Snapshot)`: the paging file is too small,
  i.e. the commit charge was used up. No engine was alive, so the count alone took the ~36 GB that was free.
- 00:50 (12-07): 37.4 GB commit free of 111.6; `claude` 58 processes 26.5 GB; page file C:\pagefile.sys
  system-managed, 24,576 MB allocated, peak use 9,626 MB; disk 112 GiB free. Nothing restarted (overnight, the owner
  asleep; the check was told to restart nothing).
- Reading: the expansion of 46.7 M recount rows to 139.2 M place rows, with its 9-column sums, a copy at the
  concatenate and the sort in `np.unique`, needs more than 36 GB on top of the loop's own state. 12-05 got through
  the same step after its resume with 34.8 GB free at the restart; whether its expansion was smaller is not logged.
- Ways forward, for the owner: free much more commit before a resume (most of the 26.5 GB of Claude sessions; Docker
  Desktop if needed, back before 11:15), or count in pieces (by place-code range, so no 139 M x 9 array exists at
  once). Neither done.

## Third try (12-07 14:05), stopped 14:25

- 02:54 (12-07): 38.1 GB commit free, `claude` 59 processes 25.6 GB. Asked the owner how to get through: count in
  pieces (recommended), close idle sessions and retry, retry as is, or leave it. The answer, "Retry as is", came at
  about 14:05.
- 14:05:28 STOPPED copied to `.scratch/anomalies/STOPPED-2026-12-06-2.txt` and deleted; task run by hand;
  `resuming (the store at generation 35, the world at 2026-12-05)`. 14:06: 27.1 GB commit free with the run's state
  loaded, `claude` 60 processes 26.4 GB.
- 14:25:10 `STOPPED: world finish 2026-12-06 failed: MemoryError: Unable to allocate 1.04 GiB for an array with
  shape (139200134,) and data type int64`, again in `np.unique` (argsort) in `place_counts.add_up` under `expand`.
  The 14:45 run refuses while STOPPED stands.

## The count in pieces, built (12-07 afternoon, loop stopped; not installed)

- Branch `count-in-pieces` (d4caf9bee), worktree `../sc-open-quests-count-pieces`. `place_counts.expand`: member
  slots sorted by part, each slot weighted by its set's (set, quest) rows; cut into pieces of about 8 M expanded rows
  on part boundaries; per piece the indexes, `pcode` and the gathered sums, then `add_up`; the pieces' (sorted,
  disjoint) results concatenated. Input codes sorted first if they are not. `expand_whole` is the old function.
- Tests: `test_expand` at piece sizes 1, 2, 4 and 1e9; a new random test (30 trials of sets, some empty; piece sizes
  1, 3, 17, 1e9; shuffled input) against `expand_whole`, dtypes included. Suite on the branch: 549 passed, 3 skipped.
- Proof on the live world as it stands (clock 2026-12-05, 2,383,608 sets, 1,404,712 parts, 193 quests),
  `.scratch/speed/count-pieces/prove.py`, read-only: 32 files: 7,220,335 (set, quest) rows to 7,913,833, equal
  (whole 9.8 s, pieces 12.1 s); 104 files (25 to 128; meant to be the last 24, the slice was wrong): 20,050,200 to
  21,862,972, equal (whole 34.0 s, pieces 25.4 s), the process's peak 26.05 GiB with the whole expansion in it;
  all 128 files, pieces only: 25,557,851 (set, quest) rows, 139,197,456 expanded rows, 27,820,828 out, 33.3 s, peak
  8.64 GiB (7.90 before the expansion). The old way was not run on all 128: it would take the machine's commit.
- So 12-05's state expands to the same 139.2 M rows as 12-06's: 12-05 got through on room alone.
- 14:40, owner: "Install and resume". Merged as 0233cdb4f; 88 tests on main pass. STOPPED copied to
  `.scratch/anomalies/STOPPED-2026-12-06-3.txt` and deleted 14:41; not started by hand, the 14:45 run took it:
  `== day 2026-12-06: resuming (the store at generation 35, the world at 2026-12-05)`, qos default (12-07's line).

## 12-06 through; 12-07 stopped on an empty read (12-07 afternoon)

- 15:05 `world finish 2026-12-06: 1136 s`, `counts: count files` 218.0 s (12-03 204.5, 12-04 201.9, 12-05 209.6).
  15:10 gate PASS: 21 of 32 equal; clip 19,377,082, world 19,377,093 (+11); worst city 0.00177%. 15:18 day done,
  generation 35. 15:23 `== day 2026-12-07: diff 5199 on generation 35`.
- 16:33:35 `STOPPED: world finish 2026-12-07 failed: SystemExit: engine failed (1)`, t2/groups/f71/old. The group:
  one city `f71c6-0`, box 64.5010..64.5023 N, 142.6177..142.6133 W (America/Dawson). Its read at generation 35:
  tiles 0, nodes 0, ways 0, relations 0, blobs zlib1, a 113-byte PBF (header only). The engine: `read 0 blobs`, then
  `error: the area pass needs the main pass's nodes kept`. No earlier day had a group with an empty read (126-128
  reads each way every day since 11-28). The publish of 12-06 started 16:33 (`run.py site`, `world_publish.py`).
- Branch `empty-read` (65bbdea64): `rect_rows` checks the read's .json (`read_was_empty`: tiles, nodes, ways and
  relations all 0); such a group logs a line, drops its PBF, adds no rows and runs no engine. A test with three
  groups (empty, non-empty, no .json). Suite 550 passed, 3 skipped. Not installed.
- 16:37, owner: "Install and resume" (empty-read). Merged 42aaa9177; 88 tests on main pass. 16:50:56 publish of 12-06
  exit 0 in 1,040 s. 16:52 STOPPED copied to `.scratch/anomalies/STOPPED-2026-12-07.txt` and deleted, task run:
  `== day 2026-12-07: resuming (the store at generation 36, the world at 2026-12-06)`. 16:57:18 `tier 2 old: group f71
  read no tiles at generation 35; no engine, no rows`; 127 of 128 old groups kept from the stopped run.
- 17:47:31 gate 2026-12-07: PASS; 21 of 32 equal; clip 19,380,018, world 19,380,029 (+11); worst city 0.00177%.
  17:55:29 day done, generation 36. 18:11:21 publish exit 0 in 952 s. Caught up. Worktree `../sc-open-quests-empty-read`
  and branch `empty-read` removed.

## Step 2 (zlib1) checked on 12-07's day; step 3 deferred (12-07 18:45 turn)

From 12-07's engines.json `reads` (12-06's beside it, both zlib1, 128 reads each way):

| | 12-06 new | 12-07 new | 12-06 old | 12-07 old |
|---|---|---|---|---|
| seconds summed | 526 | 469 | 695 | 403 |
| secondsWrite | 52 | 62 | 63 | 50 |
| index / payloads / rel payloads / decode | 106 / 230 / 122 / 61 | 87 / 203 / 125 / 54 | 178 / 279 / 160 / 73 | 77 / 178 / 105 / 47 |
| peak GiB | 6.87 | 12.22 | 6.73 | 12.32 |
| tiles | 370,851 | 380,603 | 370,204 | 375,910 |

Longest, 12-07 new: f127 24.8 s (89,295 tiles; payloads 17.9), f121 12.4, f4 12.0; old: f127 16.7, f4 9.5, f11 9.2.
Gate PASS +11, published 18:11; disk 184 GiB at the end (punch skipped). The peak went back up to 12-05's level; the
12-06 reads ran in a different session with the memory short, so 6.9 may be the outlier.

Step 3 (`speed-read-order`) not installed: the preconditions ask for no other change that day, and 12-07 took two
(0233cdb4f, the count in pieces; 42aaa9177, empty reads). Scheduled for 12-08 18:45, with 12-08's day as the one
it must pass.
