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

**Evening: the three checks' results** (each branch has its own journal file with the full story):
- 19:45 `app-emulator-check`: SC v64.1 debug build in the emulator, Elora ON twice and Worpswede DE: 3,317 of 3,317
  quests equal on the app's own box; one AddHousenumber differs on our 1 km box (SC's address grid anchored at the
  box corner plus its point-in-polygon edge case, way 1446014097).
- 19:45 `gate-beyond-europe`: 11 cities outside Europe against a `gate-world` clip at exactly D; 11-28 +2 of 3.75M,
  worst 0.0011%; Toronto -13 AddHousenumber on two days; Canada's last city-run day against the world 80 of 111
  equal, worst 0.0045%.
- 19:45 `oracle-rerun`: SC's own classes against the engine, all 52 custom and 140 filter quests equal in Guelph,
  Bremerhaven, Matsuyama, Washington DC; with SC's gating DC AddCycleway +53 in the engine (simplified boundaries put
  the positions in MD/VA; the engine gates the city by its typed codes as a whole).

**About 20:05, the owner: "a"**: merge `oracle-rerun` and `app-emulator-check` now, `gate-beyond-europe` after the
12-01 switch as its agent proposed. Merged as 892d1aa00 and deede02ae; `tests/test_oracle_check.py` 8 passed on main.
Both worktrees removed (no junctions in either); the emulator one leaves an empty folder something still holds.
