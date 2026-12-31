# Backlog

Parked ideas and later work, one short entry each; the detail is in the linked journal entry. When one is picked up,
it moves to HANDOFF.md's Next and leaves here.

- **Borders: the display fixes** (owner, 12-30: "Keep outlines, fix display"; the first one designed and being built
  on branch `similar-places`, HANDOFF Now; the rest not designed, not scheduled): first,
  similar places on a place's page (owner, 12-30: "this will help find specific moscow and paris they are looking
  for"): it says what its outline is (Moscow: the federal city with New Moscow) and links the smaller and larger place; one
  search over every place with no country chosen first, and a picker that does not put the 147 first; Compare takes
  countries and regions, and any place once the monthly backfill has given each one months. Goes with the Map tab's
  rebuild. No outline is swapped and no agglomeration layer added. With it the wording: the 147 are "Pilot cities",
  not "Cities with history" (owner, 12-30).
  [design/topics/city-outlines-stay-administrative-the-display-changes.md](design/topics/city-outlines-stay-administrative-the-display-changes.md)
- **Places that share one outline become one place** (owner, 12-30: "Merge in name layer", "Overlap 0.99", "automatic
  selection -- lower please"; not designed, not before the 01-01 cutover): a parent and child whose outlines overlap
  0.99 or more are one row of the name layer, the lowest counted member kept, the other ids lead to it, the world
  keeps counting all of them. 2,591 pairs on Overture 11-18.0; measure again on 12-16.0. The doubtful lower members
  are being looked at (HANDOFF, Now).
  [design/topics/places-that-share-one-outline-become-one-place.md](design/topics/places-that-share-one-outline-become-one-place.md)
- **Retiring the pilot cities, after the monthly backfill** (owner, 12-30: "we want cosistance, let's get rid of them.
  the names can point at normal overture places"; not designed): a city's name and `?city=` lead to its Overture place,
  its months are the backfill's. Open: London (GB) has no Overture place, Compare loses population and land area, the
  parts of 81 cities, the widgets. 140 of 146 twins count within 0.1%; Bratislava moves 13%.
  [design/topics/the-pilot-cities-go-their-names-point-at-overture-places.md](design/topics/the-pilot-cities-go-their-names-point-at-overture-places.md)
- **Preset links in the phone widgets** (12-11): `widget-quests.json`'s `ordinals` (branch `sc-preset-link`) decode a
  StreetComplete preset link; the widgets could take one as their quest selection. A row in the widget repo's
  `features.json` for every product. [journal/2026-12-11-streetcomplete-preset-links.md](journal/2026-12-11-streetcomplete-preset-links.md)
- **Normalizing the compare view per km² or per resident** (owner, 12-05: "never by road length, but maybe by km2 or
  population, will explore this later"). Road km was dropped on 11-24; land area and population are in the city config.
  [journal/2026-12-05-architecture-history.md](journal/2026-12-05-architecture-history.md)
- **When the Rust world day merges** (owner, 12-05: "Decide later"). It stays all-or-nothing (11-28) until then; until
  it lands, fixes to the Python loop must be carried into the port.
  [journal/2026-12-05-architecture-history.md](journal/2026-12-05-architecture-history.md)

- **The world's monthly backfill (release 2):** monthly points for the world from 2017-01, as the cities have
  (owner, 11-16). [journal/2026-11-16-release-goals.md](journal/2026-11-16-release-goals.md)
  **History cut rehearsed on Berlin (11-27):** cut-then-slice equals slice-then-cut, every number, at 2017-01, 2020-01,
  2026-09; `complete_ways` drops a few border-crossing multipolygon members that carried no quest there (check on a
  planet canary: lakes and forests across file borders). Planet: cut about 8-10 h, out about 175 GB, **disk peak about
  345 GB** (does not fit beside the world; the history file elsewhere or freed after 12-01), a month about 2.5-3.5 h,
  118 months 12-17 days of this machine. Also found: the cities' monthly points before 11-02 were counted before the
  64.1 repin, a seam of about +0.27% on Berlin. `tools/history_cut_rehearsal.py`;
  [journal/2026-11-27-rehearsing-the-history-cut-on-berlin.md](journal/2026-11-27-rehearsing-the-history-cut-on-berlin.md)
  **Ideas for its speed (12-03, nothing built):** months coarse to fine (ten Januaries first, then halving the gaps),
  one sweep of a file's history for all its slices, jobs by file so one engine loads a file's polygons once.
  [design/topics/speed-after-release-1-the-build-plan.md](design/topics/speed-after-release-1-the-build-plan.md), stage 6
  **Decided (owner, 12-16):** monthly first, weekly perhaps later; the latest StreetComplete version when it starts; one cut
  of a trimmed history file (2017 on, no user metadata; 71% on Berlin) in January after the 01-01 switch, in place of
  the 4 passes of 12-10; on C:, the project's leftovers deleted 12-16.
  [journal/2026-12-16-the-backfill-talk.md](journal/2026-12-16-the-backfill-talk.md)
  [journal/2026-12-10-when-the-monthly-backfill-can-start.md](journal/2026-12-10-when-the-monthly-backfill-can-start.md)
- **That backfill on several machines** (owner, 11-24: "parking this idea for now, will return when less busy"): months and
  plan files share no state, about 15,100 independent jobs.
  [journal/2026-11-24-parked-the-worlds-monthly-backfill-on-several-machines.md](journal/2026-11-24-parked-the-worlds-monthly-backfill-on-several-machines.md)
- **64 or 128 days for the horizon** (owner, 11-27): decide after two or three monthly switches; 128 if a switch has
  slipped or been skipped. Costs one halving more, a rebuilt engine and the europe-west date check again.
  [journal/2026-11-27-the-64-day-horizon.md](journal/2026-11-27-the-64-day-horizon.md)
- **Modernise `docs/data/quests.json`** (owner, 12-01: "its a legacy leftover that needs modernisation"): 742 KB, 93% of
  it the `status` map, quest x city (193 x 147), 26,364 of 28,371 entries "counted"; a leftover of the per-region
  engines, and derived anyway from each quest's country rule and each city's country codes (`tools/site_quests.py`).
  To about 50-60 KB: publish only the exceptions (as `widget-quests.json` does) or let readers derive it. Readers to
  move: the site's pages (the greyed rows), `tools/world_publish.py` (reads the file), the Android widget (fetches it
  each refresh), the iPhone script's app-only fallback, `tools/sc_assets.py` (names only). After the 12-01 switch.
  [journal/2026-11-28-iphone-widgets-blank-or-timing-out.md](journal/2026-11-28-iphone-widgets-blank-or-timing-out.md)
- **Retire the Python tile store** (owner, 11-16: "write down to return to this cleanup at some point"):
  `tools/stream/tilestore.py` and `tiles.py`, replaced by the Rust `tilestore/`; early December at the earliest.
  [journal/2026-11-16-parked-retire-the-python-tile-store.md](journal/2026-11-16-parked-retire-the-python-tile-store.md)
- **Benchmark a native Windows osmium** (owner, 11-16: "lets put benchmarking it into todo"): conda-forge's `osmium-tool`
  for win-64 against the Docker one.
  [journal/2026-11-16-parked-benchmark-a-native-windows-osmium.md](journal/2026-11-16-parked-benchmark-a-native-windows-osmium.md)
- **Other validators' backlogs per city over time** (owner, 11-17: "an expansion sort of feature for distant future"):
  Osmose, KeepRight, `fixme=*`. Not before open quests over time have shipped.
  [journal/2026-11-17-parked-distant-future-other-validators-backlogs.md](journal/2026-11-17-parked-distant-future-other-validators-backlogs.md)
- **The blog:** a draft, `blog/how-streetcomplete-quests-age.md` (owner, 11-17); the site has no blog yet.
  [journal/2026-11-17-blog-draft-how-streetcomplete-quests-age.md](journal/2026-11-17-blog-draft-how-streetcomplete-quests-age.md)
- **Ended places after an Overture switch:** "ended" marking on their pages, successor links, `?in=`, publishing former
  names; for now their files stay frozen (owner, 11-26).
  [journal/2026-11-26-the-overture-release-tool.md](journal/2026-11-26-the-overture-release-tool.md),
  [journal/2026-11-26-the-12-01-switch-to-overture-11-18-0-mapped-not-built.md](journal/2026-11-26-the-12-01-switch-to-overture-11-18-0-mapped-not-built.md)
- **`config/parts` after the switch:** not rebuilt for 11-18.0 (ids are stable; ended parts show as `noFile`); rebuilding
  needs another extract source once the regional fetches stop.
  [journal/2026-11-26-the-12-01-switch-to-overture-11-18-0-mapped-not-built.md](journal/2026-11-26-the-12-01-switch-to-overture-11-18-0-mapped-not-built.md)
- **Statistics on a map** (owner, 11-27: "idea of visualizing stats should be explored later write it down"; "shaded
  design will take a step back"): places shaded by open quests (per km² needs land area published), following the quest
  ticks; the children map of "Place statistics for the whole world". The Map tab is a navigation tool first.
  [journal/2026-11-27-the-map-tab-redesign.md](journal/2026-11-27-the-map-tab-redesign.md)
- **The performance review's leftovers:** not looked at: the Rust `update` (708 s; 834 s on 12-01, still no profile),
  the gate's four engines (279 s); the publish's tail; the children uploads may double from 11-30 (a forecast). The
  tier 2 reads were looked at on 12-03 and are stage 1 of the speed plan (HANDOFF, Next).
  [journal/2026-11-26-performance-review-of-the-traces-and-logs.md](journal/2026-11-26-performance-review-of-the-traces-and-logs.md)
- **A class-data archive for the engine's JVM** (12-03: built on branch `speed-engine-cds`, measured, not installed):
  0.15-0.18 s a start, 75-90 engine-seconds a day, for a step added to every engine install.
  [journal/2026-12-03-computer-science-and-statistics-for-speed.md](journal/2026-12-03-computer-science-and-statistics-for-speed.md)
- **The StreetComplete checks' follow-ups (11-28):** `Gating.gateOf` per position for typed country codes (DC
  AddCycleway +53), Toronto's -13 AddHousenumber, a border-crossing world cell through the oracle. (The upstream
  report of the address-grid quirk was filed on 2026-12-01: https://github.com/streetcomplete/StreetComplete/issues/7428.)
  [journal/2026-11-28-checking-counts-against-streetcomplete.md](journal/2026-11-28-checking-counts-against-streetcomplete.md)
- **Docs for data reusers and site visitors** (owner, 12-01: "i dont think we need docs for those right now"): a
  current-only DATA-FORMAT.md with a fetch guide; a method and FAQ page for the site (the aging blog draft is the start).
  [journal/2026-12-01-documentation-as-a-project.md](journal/2026-12-01-documentation-as-a-project.md)
- **Publish the counts as a dataset for researchers and other developers** (owner, 12-01 about 15:50: "at some
  point publish our stuff as a dataset"): a documented, versioned download rather than the site's JSON. Starting
  points: the Parquet facts (`data/facts/`, every count per day, cities and the world; `tools/facts.py`), the place
  registry and name layer, the published place files on sc-data; ODbL like the counts. Brings the parked data
  reusers' docs with it (the entry above).
  [journal/2026-12-01-documentation-as-a-project.md](journal/2026-12-01-documentation-as-a-project.md)
