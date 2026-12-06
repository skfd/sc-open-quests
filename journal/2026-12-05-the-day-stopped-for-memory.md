# 2026-12-05: 12-05's day stopped for memory

The first day on the speed-read-blobs binary (installed 12-04 18:47), qos `default`.

- 14:45 start; world prepare 611 s (12-04: 582), update 5197 exit 0 in 692 s (12-04: 571; secondsFind 295.5).
  Fine at the 15:15 check: no STOPPED, no traceback, 190 GiB free.
- From about 15:30 tier 1's engines (t1/f19, t1/f21) waited in the engine room: 14 GB commit left, 8 kept back, 0 of
  our engines alive, each needing 7.5 GB. At 16:30, after 60 min: `STOPPED: world finish 2026-12-05 failed:
  SystemExit: no room in the commit charge for t1/f19 ...; not started (it would die as on 2026-11-23)`. The run
  ended with 0 days; the 16:33 publish (exit 0 in 176 s) had no new day to send.
- 17:25, the day ended: commit 84.7 of 111.6 GB, pools 6.2 paged + 3.5 nonpaged, 27.7 GB free. Private bytes over
  626 processes 65.7 GB, of which 76 `claude` processes 33.5 GB (by start date: 11-27 7 / 4.3 GB, 12-02 5 / 2.9,
  12-03 4 / 2.5, 12-04 8 / 2.4, 12-05 49 / 19.3). Next: firefox 2.8, qbittorrent 2.6, svchost 2.6, vmmemWSL 2.5
  (docker-desktop running). 12-04's day had already waited 2,897 s for memory (12-01: 993 s).
- Not the read change: the stop came in tier 1, before any tier 2 read on the new binary ran.
- Nothing restarted (the check was read-only). The 18:45 zlib1 install is off until 12-05 is gated and published.
- Side effect of this check: `wsl -e` started the stopped Ubuntu distro for a moment; it was terminated again
  (`wsl -t Ubuntu`) within a minute.
- 17:47, owner: "proceed if coast is clear and try running it again". Free commit 34.8 GB (claude: 59 processes,
  25.9 GB, after the owner closed sessions); 189 GiB disk; two stray `grep --line-buffered -E END|DONE` from old
  monitor pipes (12-04 23:23, 12-05 00:01; no file walk, no memory) left alone. STOPPED deleted, `schtasks /Run` at
  17:48: `resuming (the store at generation 34, the world at 2026-12-04)`, cover and 253,064 rectangles kept, tier 1
  126 of 128 engines kept, the last 2 started with 0 s waited.
- 18:45, the zlib1 install turn: still running (tier 2 new done 18:41, f127 engine 70 s); rechecked at 20:30.
- 19:02 gate PASS: 21 of 32 cities equal; clip 19,372,749, world 19,372,763 (+14; the three days before were +11);
  worst city 0.00177%; europe-msk heap peak 28,528 of 29,696 MB. 19:11 day done (generation 34); 19:28 publish exit 0
  in 1,041 s.

## Step 1 checked on 12-05's day (speed-read-blobs, exe def6ed85...)

Gate PASS and published, above. From the day's engines.json `reads` (127 reads each way):

| | 12-04 new | 12-05 new | 12-04 old | 12-05 old |
|---|---|---|---|---|
| seconds summed | 655 | 717 | 751 | 692 |
| tiles | 450,751 | 392,853 | 449,399 | 391,207 |
| secondsWrite | 119 | 148 | 135 | 143 |
| index / keys / payloads / rel payloads / decode | - | 115 / 8 / 288 / 174 / 69 | - | 108 / 8 / 298 / 181 / 60 |
| peak GiB | 11.35 | 10.72 | 11.94 | 11.64 |

Longest reads, 12-05 new: f127 36.6 s (86,499 tiles, 6,517 relation blobs; payloads 25.0, decode 4.4, merge 4.9),
f103 32.6 s (35,798 tiles, 196,836 relation blobs; payloads 22.4, relation payloads 9.2), f94 18.8 s. Old: f127
34.4 s (payloads 26.0), f69 22.4, f37 14.8. On 12-04 f127 took 23.0 / 23.2 s. Nothing off against 12-04 in the sums;
f127 is longer, and its time is the payload reads, which `speed-read-order` (step 3) addresses. The resumed run's
tier 2 ran beside the memory waits (1,860 s summed for tier 2 new), so its seconds are not a clean measure.

## Step 2: zlib1 as the read's default, installed 20:32

- Preconditions: loop idle, 12-05 gated and published on exe def6ed85..., the timers present, no code change since
  the 12-04 install (8 commits, none under tools/, tilestore/, engine/, config/, data/).
- HANDOFF line for the HOLD committed; HOLD written 20:31:18 (copy in `.scratch/anomalies/HOLD-2026-12-05.txt`).
- `world_day.read_blobs`: unset or empty means zlib1 (`--blobs zlib1`); zlib6 passes nothing; zlib1 and raw as before;
  anything else stops the run. Docstring, `test_world_day`, `test_day_cache`, OPERATING.md section 8's row and
  tilestore/README.md's line updated. pytest on those and `test_loop_rules`, `test_loop_hazards`, `test_day_metrics`:
  94 passed.
- Proof (`.scratch/speed/zlib1-install/prove.py`, results.json beside it): rehearsal group f13 of `.scratch/r1/eu`
  through world_day's own `tilestore()` with rect_rows' argument list; env unset: blobs zlib1, 11,530,601 bytes;
  zlib6: 10,748,321 bytes; blobcmp equal, 172 blobs, 26,119,115 payload bytes, 0 different. The engine's rows on zlib1
  were proven equal on f13, f12, f15 on 12-03 (`.scratch/speed/zlib1-engine/results-a1.json`).
- Committed f0190afe7; HOLD deleted 20:32:51; 192 GiB free.
- The task's environment: its action is `conhost.exe --headless cmd.exe /c cd /d ... && python
  tools/stream/planet_store_day.py`, no variables set; `SCOQ_READ_BLOBS` is set neither for the user nor the machine.
  The way back is `git revert f0190afe7`; a `setx SCOQ_READ_BLOBS zlib6` reaching the task is untested.
- To check on 12-06's day: gate PASS, tier 2 reads' secondsWrite against 12-05's (148 / 143 s summed), the disk low
  point.
