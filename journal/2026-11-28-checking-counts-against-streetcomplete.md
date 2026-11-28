# Checking our counts against StreetComplete (2026-11-28)

**17:45, the owner (from the phone):** "i was thinking that we walked far now and has complex system. how do we make sure
our quest counts match what streetcomplete app would see?"

What was found, before answering:
- The oracle (`tools/sc-harness` CheckCustomQuests, SC's own classes on the same map data) last ran at the v64.1 repin,
  11-03: identical sets for all 52 custom quests. Speed-up rounds 4, 5 and 6 (11-15) rewrote ports and each says the
  oracle was not rerun.
- `SnapshotReproductionTest` reproduces a committed Ontario snapshot with whatever extract is still stored: the
  engine against its own output, not against SC.
- Nothing holds the 138 filter quests against unpatched SC code; `SC-VERSION.txt` has seven patches
  (clock, multiplier, nolazy, fastreject, zone, onepoint, pairs).
- The daily gate is 32 European cities only.
- No emulator or real-app comparison exists anywhere in the docs.
- `check-release`: "pinned v64.1 is the newest stable StreetComplete release" in `logs/inputs.log`, 11-28 11:20.

Three questions put to the owner (same rules as SC; same numbers through the pipeline; same as a phone), with three
checks, cheapest first. **About 17:55, the owner: "c"**: all three. Settled in
`design/topics/checking-counts-against-streetcomplete.md`. The 11-28 world day was done 16:55 and published 17:11,
so the machine was free until 09:30 on 11-29.
