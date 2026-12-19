## Do

Today's rules, rewritten 2026-12-05 (owner: "Rewrite as today's rules"). The 10-11 text, as amended until then, is
verbatim in [journal/2026-12-05-the-dos-and-donts-of-10-11.md](../../journal/2026-12-05-the-dos-and-donts-of-10-11.md);
how each item fared is in [design/architecture-history.md](../architecture-history.md), "Dos and don'ts, walked".

### What a number is

- **Take every quest from the app's build, not from reading its source.** `tools/sc-harness` dumps each resolved
  element filter into `data/quests/v<SC>.json`. Quest logic is SC's vendored Kotlin, pinned to one release
  (`engine/SC-VERSION.txt`, with its few patches listed). Fast twins copy SC's code, are proven equal (`verifyFast`)
  and are pinned to the sha256 of the file they copy.
- **Count what the app would show at default settings.** That means resurvey multiplier 1, with default-disabled
  quests left out of totals. The 147 cities also keep the ×0.5 and ×2 counts; the world publishes the default only.
- **Stamp every published day with what made it:** the SC version, and the engine (the engine guard, on branch
  `engine-guard` until installed). Mark every break in a series.
- **Split ageing from mapping by the filter itself.** A quest that reopens only because a date aged ("needs
  resurvey") is counted apart, by its due date per quest and element.
- **Evaluate age at the data's instant, not the wall clock.**
- **Gate country quests by the element's position, as the app does.** The 147 cities keep their typed
  `countryCodes`.
- **Count by the quest's centre point inside the place's polygon, on SC's own map-data box.** The box is part of
  the semantics: shrinking it changed AddHousenumber.
- **Take outlines from OpenStreetMap.** A counted city is its relation in `config/cities.json`; a world place is
  its Overture division area, used only where that area comes from an OSM relation or way.
- **Show what is not counted, and why.** Quests not counted in a place sit greyed at the bottom under their reason
  (for example "not offered in Canada").
- **Read every input from the shared store** (`~/Code/.osm-data`). osm-extracts owns every download, and an input
  bug is fixed there.

### How a change goes in

- **Prove a new path exact against the old one before trusting its speed.** SC's own classes as the oracle, the
  real app in the emulator, replayed days, the store against the clip of the same day, the gate.
- **Give every check a negative control:** show it can fail before trusting its pass.
- **Measure on this machine before deciding, and compare equal work.** Estimates here have run low again and
  again.
- **Seed and check from the same instant.**
- **Install one change a day, under HOLD, with its way back written first** ([OPERATING.md](../../OPERATING.md)
  §5). Never after a failed gate.
- **Make long jobs resumable and detached** (markers, `tools/detach.py`). Sessions, background jobs and the
  machine all stop.
- **Keep the disk floor in code:** 115 GiB free before a day, 40 GiB under every writer. Truncate a big file
  before deleting it.
- **Merge or name every agent branch the same night**, in HANDOFF.md.

### Retired

- "Adding a city is a line of config" (10-11). Retired 2026-12-05 (owner): every place in the world is counted
  daily, and the 147 cities matter for their history. City files end on `config/city-files.json`'s day.
