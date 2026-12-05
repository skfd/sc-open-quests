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
