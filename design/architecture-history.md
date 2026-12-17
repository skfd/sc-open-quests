# Architecture history: how sc-open-quests got its shape

Written 2026-12-05, from the commits (1,315 on main), the design topics and the journal. Eight weeks, eight
stages: from one Ontario extract counted on a laptop to every place on the planet counted daily from a tile
store of our own. Each stage below has a small diagram of the system as it stood at the end of it, the
approaches tried, and what decided between them. The end has the dos and don'ts, walked item by item, with
proposals for new ones. The owner answered on 12-05; `do.md` and `dont.md` were rewritten as today's rules the same day (see the end).

Citations are short: a topic is its file name in [design/topics/](topics/), a journal file is `journal/<date>-...`,
and a hash is a commit on main. The headline numbers were grep-checked against their source; the rest are as five
readers of the record cited them. The Mermaid diagrams were parsed and rendered with Mermaid 11 (see the end).

## At a glance

```mermaid
gantt
  title Stages, 2026-10-11 to 12-05
  dateFormat YYYY-MM-DD
  axisFormat %m-%d
  section Cities
  1 Toronto pilot             :s1, 2026-10-11, 2d
  2 Regions, monthly history  :s2, 2026-10-13, 11d
  section Toward the planet
  3 Planet in reach (clips, places) :s3, 2026-10-24, 13d
  4 Speed and cells           :s4, 2026-11-06, 3d
  5 The stream (incremental)  :s5, 2026-11-09, 5d
  section The world
  6 Planet tile store in Rust :s6, 2026-11-14, 4d
  7 Toward release 1         :s7, 2026-11-16, 10d
  8 Hardening                 :s8, 2026-11-26, 10d
```

| # | Stage | Dates | The question it answered | What it left behind |
|---|---|---|---|---|
| 1 | Toronto pilot | 10-11 to 10-12 | Can SC's own code count quests outside the app? | The Kotlin engine on vendored SC code, the oracle, a static site |
| 2 | Regions and monthly history | 10-13 to 10-23 | Can it run for many cities, back to 2017? | Regions, the history clip, notes, three resurvey settings |
| 3 | The planet in reach | 10-24 to 11-05 | How would the whole world be named and fed? | Overture places, osm-extracts clips, planet history kept current |
| 4 | Speed and cells | 11-06 to 11-08 | Is a world count affordable on this machine? | A 2.2× faster engine, fast twins, cells as "cities" |
| 5 | The stream | 11-09 to 11-13 | Can a day be counted from its diff instead of from scratch? | Tier 1, tier 2, ageing by due date, exact replays; Cloudflare hosting |
| 6 | The planet tile store | 11-14 to 11-17 | Where do the world's map data live between days? | `tilestore` in Rust: z14 packs, generations, the node file |
| 7 | Toward release 1: the world day | 11-16 to 11-26 | Can the world be published daily, safely? | The gated world day, sc-data on R2, schema 2, the city run retired |
| 8 | Hardening | 11-26 to 12-05 | Can it run unattended, and is it right? | Resumable days, Overture switches, checks against the app, the Rust port and the speed plan on branches |

### How the code grew

Lines from git objects at each date. The vendored SC source and generated data are left out (`docs/data`,
`docs/places`, `data/`, test fixtures).

| Date | Kotlin (ours) | SC ported | Python | Python tests | Rust | Site + Worker | Markdown |
|---|---:|---:|---:|---:|---:|---:|---:|
| 10-12 | 4,548 | 2,378 | 1,274 | 211 | 0 | 777 | 1,155 |
| 10-25 | 5,488 | 2,462 | 2,834 | 777 | 0 | 1,118 | 1,993 |
| 11-06 | 6,078 | 2,462 | 4,472 | 1,493 | 0 | 2,140 | 3,214 |
| 11-12 | 7,792 | 2,525 | 5,785 | 1,797 | 0 | 2,962 | 5,562 |
| 11-15 | 10,754 | 2,549 | 10,959 | 2,122 | 3,694 | 3,829 | 8,198 |
| 11-17 | 11,173 | 2,549 | 15,767 | 3,324 | 7,229 | 4,199 | 10,160 |
| 11-28 | 11,825 | 2,549 | 25,213 | 7,917 | 7,576 | 5,480 | 14,626 |
| 12-05 | 11,825 | 2,549 | 25,978 | 8,900 | 7,747 | 5,901 | 20,468 |

The engine stopped growing on 11-28. Python grew twentyfold, and half of it is now the world day
(`tools/stream/`, 13,234 lines). Rust arrived on 11-15. Branch `rust-world-day` carries 12,229 lines of it.
Prose grew fastest of all: more Markdown than Python per day after 11-28.

### The four threads that run through every stage

```mermaid
flowchart TD
  subgraph U["Unit of counting"]
    U1["a city, one map data"] --> U2["a region per time zone"] --> U3["a clip of many cities"] --> U4["cells: 2,244 'cities'"] --> U5["rectangles a day's diff touched"]
  end
  subgraph D["Source of map data"]
    D1["Geofabrik extract"] --> D2["osm-extracts clip + daily diffs"] --> D3["planet history file"] --> D4["our planet tile store"]
  end
  subgraph H["Hosting"]
    H1["GitHub Pages"] --> H2["Cloudflare: Worker on R2"] --> H3["static assets + sc-data bucket + preview Worker"]
  end
  subgraph L["Languages"]
    L1["Kotlin engine + stdlib Python glue"] --> L2["adds a Python pipeline (numpy, pyosmium)"] --> L3["adds a Rust tile store"] --> L4["Rust world day (branch)"]
  end
```

One thing never moved: **SC's own code decides what a quest is.** Everything else was replaced at least once.

---

## Stage 1: the Toronto pilot (10-11 to 10-12)

The brief asked for open SC quests per city over time, from SC's own definitions, Toronto first. Within three
minutes on 10-11 the open questions became decisions (f873f1604 to a3f67ffd9): a Kotlin engine on SC's own filter
code, with no port of the grammar; app defaults for the headline numbers; Task Scheduler plus GitHub Pages; no
outreach yet. A spike showed SC's `ElementFilterExpression` running on a plain JVM over the Ontario PBF in
about 9 s (spike-result). About two hours after the first commit the site showed 48 Ontario cities (da757d9dc, 21:53), and the
first data commit landed at 00:56 (ffb34b417).

```mermaid
flowchart TD
  SC["StreetComplete v63.4"] --> H["sc-harness: dump resolved filters"]
  SC --> V["sync-sc: vendor SC files, sha256-pinned"]
  H --> Q["data/quests/v63.4.json"]
  GF["Geofabrik Ontario"] --> OE["osm-extracts store"]
  OE --> E["Kotlin engine"]
  Q --> E
  V --> E
  CFG["cities.json: 48 cities by relation id"] --> E
  E --> S["docs/data snapshots"]
  S --> R["run.py history"] --> SITE["docs/ static site"] --> P["GitHub Pages"]
  T["Task Scheduler 13:15"] --> R
  OR["oracle: SC's own classes"] -. "exact equality" .-> E
```

The next day all 51 custom quests were counted. Some were ported by hand, others generated by
`port_area_quests.py`, and each was checked for **exact set equality** against SC's own classes run on the same
map data: the oracle (custom-quests-first-batch, area-quests).

| Approach | Outcome | What decided it |
|---|---|---|
| Port SC's filter grammar to Python | dropped before building | Owner chose SC's own code (decisions) |
| Regex the filters out of SC's source | dropped | 21 filter strings splice in Kotlin constants (do) |
| Wall-clock "today" for age filters | replaced within an hour | Counts changed on rerun; the clock set to the extract's timestamp instead (63d1788b8) |
| Area quests per z16 download tile | replaced within 12 h | Undercounted: AddIsAmenityIndoor −59% against a whole-city map data (area-unit-the-whole-city) |
| Whole city as one map data, SC's code unchanged | kept, with fast twins | AddMaxHeight took 231 s on Mississauga; quadratic quests got twins, proven equal and pinned to the sha of the SC file they copy (1ff105d4d) |

## Stage 2: regions and monthly history (10-13 to 10-23)

Ontario's totals barely moved, because few people solve quests there. The owner wanted cities where quests
are being closed (regions-germanys-city-states). So came **regions**: one extract and one time zone each, one
engine run per region. Berlin, Hamburg and Bremen joined, then every Canadian municipality over 50,000
(regions-the-rest-of-canada). History came from the **planet history file**: an Ontario history clip, sliced at the first of every
month since 2017, counted once with all three resurvey settings, "show all notes" and position grids stored
"so that the history is counted once" (resurvey-settings-…). Notes came from the planet notes dump, because the
API knows only today (notes).

```mermaid
flowchart TD
  GF["Geofabrik: 12 regions"] --> OE["osm-extracts store"]
  PH["planet history file, 163 GB"] --> HC["history clip per region (Docker osmium)"] --> BF["backfill: a slice per month since 2017"]
  ND["planet notes dump"] --> CN["clip_notes"]
  OE --> E["engine, one JVM per region, its time zone"]
  BF --> E
  CN --> E
  E --> A["data/archive"] --> R["run.py history: merge regions"] --> P["docs/ on GitHub Pages"]
  REL["GitHub releases of SC"] --> CR["check-release opens a repin issue"]
```

The repin to SC v64.0 (10-21) became a recipe (REPIN.md), and a third patch to SC's code (`nolazy`) kept its
clock and multiplier controllable. By 10-23 the site had 115 cities. `docs/data` held every dated snapshot,
329 MB of it, which forced the next stage's first change.

## Stage 3: the planet in reach (10-24 to 11-05)

On 10-24 the owner asked for planet coverage. Their direction was players first: every place gets a name,
counting happens where asked, and Wandrer.earth is the model (planet-coverage-the-owners-direction). That night built the
groundwork: publish only the newest snapshot (`docs/` 332.7 to 19.3 MB, publish-format-newest-snapshot-only),
regions that *name* a shared extract, one notes pass, an engine ready for any country, and the world's
**names** from Overture divisions (1.08M places with a polygon). Counting stayed on OSM geometry.

The planet history file was kept current with daily diffs, first weekly and then monthly, because every run
rewrites about 160 GB (planet-job-monthly-while-nothing-counts-from-it). The big test was whether a **clip
plus daily diffs** stays equal to fresh extracts. 72 region-days replayed from history, every count equal
(world-a-seeded-bar-plus-requests). That made osm-extracts' **clips** the source for 32 European cities in
four time-zone regions over one MultiPolygon clip, ranked by SC changesets
(the-first-european-cities-ranked-by-streetcomplete).

```mermaid
flowchart TD
  PH["planet history file, kept current by diffs"] --> RC["monthly recut"] --> CL["clip 'europe': 32 city boxes"]
  DD["daily planet diffs"] --> CL
  GF["Geofabrik: Canada, Germany"] --> OE["osm-extracts store"]
  CL --> OE
  OE --> E["engine: 16 regions, parts per city"]
  OV["Overture divisions (DuckDB)"] --> PL["docs/places: names of 1.08M places"]
  OV --> PARTS["city parts: neighbourhoods"] --> E
  E --> A["archive"] --> H["history"] --> P["Pages: newest snapshot only"]
```

| Approach | Outcome | What decided it |
|---|---|---|
| Wikidata as the world city list | dropped | Missing for most of India, Pakistan, Egypt; wrong areas (planet-coverage-what-was-measured) |
| Weekly planet history rewrite | monthly, then archived 12-03 | about 8 TB written a year; nothing counted from it (planet-job-monthly-…; journal/2026-12-03-the-planet-job-archived) |
| One clip per city | dropped | about 4 GB per clip per planet pass; one MultiPolygon instead (current-clips-in-osm-extracts) |
| Recount history with each era's SC version | dropped | A release mask instead: only quests the app had then (only-quests-the-app-had-then) |

## Stage 4: speed and cells (11-06 to 11-08)

"What does it take to count all of it?" At 5.4 s per million nodes a planet count was 15 to 17 hours, and
a daily world "does not fit" (the-whole-world-measured-and-proposed). A country as one area ran out of heap:
Czechia died at 41 GB. Two answers came out of one evening:

- **Cells.** Cut a region into cells and count each cell as a "city". Every city then came out within 0.1%,
  because membership is by the element's centre, so nothing is counted twice (the-cell-test-passed).
- **Fix the algorithm, not the language.** A rewrite in a systems language was discussed and not built. Most
  CPU went to quests testing elements that hold none of their keys: "a Rust port would need the same fix"
  (a-rewrite-in-a-systems-language-discussed-nothing-built).

Then came the speed-up rounds: a fast reject on compact tag maps, array map data, fast twins (AddAddressStreet in
Paris 473 to 22 s), candidates by key, a ready-queue. The clean test measured them **2.2× like for like**
(691 s to about 311 s, the-clean-engine-test). Every change shipped with byte-equal snapshots and `verifyFast` for
twins.

```mermaid
flowchart TD
  R["a region or clip"] --> PLAN["plan cells: k-d split by node count"]
  PLAN --> C1["cell 1"]
  PLAN --> C2["cell 2"]
  PLAN --> CN["cell n"]
  C1 --> E["engine: fast reject, key index, twins"]
  C2 --> E
  CN --> E
  E --> SUM["counts per city = sum over cells, by centre point"]
```

| Approach | Outcome | What decided it |
|---|---|---|
| Rust/Kotlin Native/GraalVM rewrite | not built | 3–5× CPU at best, but every repin a manual port and the oracle's trust lost |
| GPU | dropped | A perfect port caps at about 2.2× (HARDWARE.md) |
| Cells sized by zoom (z12) | dropped | 3× slower; thousands of empty cells (the-cell-test-passed) |
| Memoize by tag set | dropped | 1.1M distinct tag sets among 1.8M tagged elements |
| Kerbs once per map data | kept, but no wall-clock gain | 9% less CPU only (kerbs-once-per-map-data-built) |
| "CPU is the limit, more engines buy nothing" | refuted next day | A second engine took a run from 691 to 452 s (the-clean-engine-test) |

## Stage 5: the stream (11-09 to 11-13)

Germany as cells (1,007 s) and country rules by position (Europe within 0.004%) made the planet a cell
problem. Then the owner asked whether the daily diffs could drive the count: "an efficient way to reach the
daily world processing. this is one of strategic ideas" (147209a05). One day in europe-west showed why. Only
1,299 of about 4.6 million matches flip in a day (counting-from-the-days-diff-one-day-measured). The stream was
built in steps, each proven **exact** before the next:

- **Tier 1:** replay the day's changed elements through the unchanged engine. 606 net flips, the same 606 two
  full counts show (the-stream-step-1-…).
- **Tier 2:** recount only the ground the diff touched (50 m cells plus a ring) on yesterday's and today's
  data, and apply the **delta**, not a splice. Splicing was off by one; the delta was exact at every ring
  (the-stream-tier-2-…).
- **Ageing:** yesterday's data with today's clock, then a due date per quest and element (the-stream-step-3-…).
- **A planet node store** (107 GiB) and one planet day through tier 1 in about 400 s (the-stream-step-5-…).

At the same time the whole planet was counted once as a reference (128 files, 2,244 cells, 1.07M places). The
same days moved the site off GitHub Pages to Cloudflare. A Worker serving R2 would have used up the free plan's
100,000 daily requests after about 1,400 first visits, so the site moved to static assets with no script
(hosting-on-cloudflare).

```mermaid
flowchart TD
  SEED["full world count: the seed state"] --> ST["state rows: element, quest, due date"]
  DIFF["day's planet diff"] --> T1["tier 1: changed elements through the engine"]
  DIFF --> COVER["touched ground: 50 m cells + ring"] --> T2["tier 2: recount D-1 and D, apply the delta"]
  CLOCK["today's clock"] --> AGE["ageing: due dates come due"]
  T1 --> ST
  T2 --> ST
  AGE --> ST
  ST --> CHK{"equal to a full count of the same day?"}
```

| Approach | Outcome | What decided it |
|---|---|---|
| Recount only changed z14 tiles | not pursued | Superseded by the element-level diff |
| Before and after from Overpass augmented diffs or OSMCha | dropped | 502 "at capacity", 404 (the-stream-probed-and-the-plan) |
| Tier 2 by splicing the local recount | replaced by the delta | Off by 1; the delta never imports a local disagreement |
| Shrink a cell's box to its data | dropped | Changed AddHousenumber: SC's box is part of the semantics (the-whole-planet-made-ready) |
| Workers static assets with auto trailing slash | reverted | `/` looped on the live domain; every file was equal while the URL failed (hosting-on-cloudflare) |

## Stage 6: the planet tile store, in Rust (11-14 to 11-17)

Tier 1 worked on the planet, but tier 2 needs the map data around each change, for two dates, every day. Where
would that come from? The seed state (2 billion rows, 48.3 GB) went into 128 sorted files that take a day by
merge, in 1 s where a sort took 31 s (the-world-state-store). For the map data the stack was compared against the
alternatives, on the owner's "i need to see reasons why this specific stack and not other"
(tier-2s-store-this-stack-against-the-others):

| Candidate | Outcome | Why |
|---|---|---|
| OSMExpress | rejected | about 600 GB, current data only |
| GeoDesk | rejected | no untagged way-node ids, no daily update |
| PostGIS + osm2pgsql | rejected | about 1 TB; geometries, not elements |
| Overpass with attic, own instance | chosen, benchmarked exact, then overtaken | clone about 708 GB, about 40 s a date (overpass-with-attic-benchmarked-on-this-machine) |
| Python z14 tile store | built, exact, superseded | cut about 32 min, update about 10 min |
| Kotlin tile store beside the engine | recommended twice, never built | lost once the owner waived the third toolchain |
| **Rust z14 tile store** | **kept** | clip cut 35.7 s against 32 min; the planet cut in bounded memory |

The turn came on 11-15: "I want to consider a rust version. Third tool chain is not a problem for us, since
agent handles technical side" (the-tile-store-in-rust-the-cut-a-spike). From there, overnight: a streaming cut of
the planet history file in **1 h 42 min** (268 GiB on disk), a daily update in Rust (42.5 s against Python's
623 s on the clip, equal), compaction, and eleven days caught up, each exact against the clip
(the-planet-cut-designed).

```mermaid
flowchart TD
  PH["planet history file"] --> CUT["tilestore scut: nodes, ways, relations, buckets"]
  CUT --> STORE["z14 tile store: pack per generation + index"]
  CUT --> LOC["node file planet.loc, by id"]
  DIFF["day's diff"] --> UPD["tilestore update: a new generation"] --> STORE
  UPD --> LOC
  STORE --> READ["tilestore read: any box at gen D or D-1"] --> PBF["small PBF"] --> E["Kotlin engine"]
  STORE --> COMP["compact + punch"]
  CLIP["Europe clip of the same day"] -. "equal?" .-> STORE
```

In parallel ran six rounds of batch-engine speed-up: Germany's f0 went 245 to 117 s in round one, then to
91.5 s (batch-engine-speed-up, second round). Rounds 3 to 6 brought 15%, a few percent, 1–5%, 6%: diminishing returns,
measured honestly as paired ratios.

## Stage 7: toward release 1, the world day (11-16 to 11-26)

Release 1 is daily world updates with 30 published days (HANDOFF); as of 12-05 no source declares it shipped.
Two rules on 11-16 defined it. **Publish only counts of every quest**, never an easier subset (dont.md,
c16fa127a). And **backfill from November 1** (journal/2026-11-16-release-goals). The world day was designed,
built by fanned-out agents, rehearsed on the Europe clip at 20–23 min a day, and run on the planet: the first
day (11-02) took about 3 hours. Every day is held against a **gate**: the engine run from scratch on a Europe
extract of the same instant, 32 cities, a 0.1% bar. The seed's own gate was +9 of 19,239,746
(journal/2026-11-16-release-goals; release-1-the-world-day-designed).

Publishing went to its own R2 bucket, `sc-data.comentality.com`, behind a **spend breaker** ($50 a month, trips
at $40). The first publish format wrote each place at a dated path, 3.3M writes and about $15 a month, and was
stopped 39 minutes into its first upload. Schema 2's **stable paths** write about 47,000 files a day, about $2 a month
(world-places-published-stable-paths). The 11-21 storage redesign split **facts** (Parquet, backed up) from
**serving** (the bucket) from **working state** (storage-facts-serving-working-state). Then the city run, whose
downloads the world still leaned on, was taken apart piece by piece until its task was deleted on 11-26
(67bbbd62b).

```mermaid
flowchart TD
  IN["11:15 inputs: Europe clip, diff, notes"] --> UPD["14:45 diff into the tile store"]
  UPD --> T1["tier 1"]
  UPD --> T2["tier 2: D-1 and D reads"]
  UPD --> NT["notes"]
  T1 --> CNT["counts per place"]
  T2 --> CNT
  NT --> CNT
  CNT --> G{"gate: 32 EU cities, 0.1%"}
  G -- PASS --> F["facts (Parquet) + backups"]
  G -- PASS --> PUB["world_publish: stable paths"]
  G -- FAIL --> STOP["STOPPED: a person looks"]
  PUB --> SB{"spend breaker"} --> R2["sc-data bucket"] --> SITE["site + widgets"]
```

## Stage 8: hardening (11-26 to 12-05)

With the world publishing daily, the work turned to staying up and staying right:

- **Resumable days.** A stopped day resumes at its markers, PAUSE stops a running day at its next step, and HOLD
  takes no day. Resuming after a late stop takes 18–35 min against 2.8 h for a whole finish (the-world-day-resumable;
  OPERATING.md §3).
- **The loop's rules, written before the code** (the-world-loop-in-rust-what-it-must-keep), and eight hazard fixes
  that 14 tests showed failing first (journal/2026-11-30-loop-hazards).
- **Overture releases as a tool.** It watches, narrows, proposes, and a model judges, so the operator sees only
  exceptions. The 12-01 switch to 11-18.0 was a reseed: cut 3,447 s, count 9,080 s, seed 4,531 s, and a summed
  absolute difference of 557 in 1.76 billion (journal/2026-11-26-the-12-01-switch-…).
- **Checks against StreetComplete.** SC's own classes against the engine agreed for all 52 custom and 140 filter
  quests in four cities. The real app in an emulator showed 3,317 of 3,317 quests equal (checking-counts-against-streetcomplete).
- **The engine guard.** An engine fix now rides the monthly reseed instead of blending two engines in one series
  (engine-fixes-ride-the-monthly-reseed; built on a branch).
- **Rust for the world day's Python:** "World day only, later". Sixteen steps are ported on `rust-world-day`, each
  behind a switch with the Python fallback and each proven equal. It merges only when the whole day is in Rust.
- **The speed plan.** An incremental day takes 8,675 s, half of a full rebuild's 17,058 s, for under a thousandth
  of the rows (speed-after-release-1-the-build-plan). Measured candidates go in **one a day, each with a way back**.
  The class-data archive and `TieredStopAtLevel=1` were dropped after measuring.

```mermaid
flowchart TD
  OSM["OSM: diffs, notes"] --> OE["osm-extracts"]
  OVW["09:30 Overture watcher"] --> OVS["switch on the 1st: reseed a new world"]
  OE --> LOOP["14:45 the loop: planet_store_day"]
  LOOP --> TS["tilestore (Rust)"]
  LOOP --> ENG["engine (Kotlin, SC v64.1)"]
  LOOP --> W["world folder: rows, counts, days"]
  OVS --> W
  W --> GATE{"gate"}
  GATE --> PUB["run.py site"]
  PUB --> SCD["R2 sc-data"]
  PUB --> SITE["R2 site + preview Worker"]
  W --> ARC["R2 archive: facts, ids, checkpoints"]
  SPEND["hourly spend breaker"] -.-> SCD
  CTRL["HOLD / PAUSE / STOPPED"] -.-> LOOP
```

---

## What was learned: the approaches, in one place

| Approach | Stage | Outcome | The measurement that decided it |
|---|---|---|---|
| SC's code on the JVM, not a port | 1 | **kept** | Oracle equality; 3,317/3,317 in the real app |
| Clock set to the data's instant | 1 | **kept** | A wall clock changed counts on rerun |
| Whole-city map data + proven twins | 1 | **kept** | z16 tiles undercounted up to 59% |
| Every dated snapshot under docs/ | 2 | superseded | 329 MB in 12 days |
| Clip + daily diffs | 3 | **kept** (now the gate's input) | 72/72 region-days equal |
| Weekly/monthly planet history | 3 | archived 12-03 | 160 GB a run, nothing counted from it |
| Systems-language rewrite of the engine | 4 | not built | The cost was algorithmic; 2.2× from the JVM |
| Cells as cities | 4 | **kept**: the world's plan files and every reseed | Within 0.1%, by centre point |
| Count from the day's diff (the stream) | 5 | **kept** | 0.03% of matches flip a day; exact replays |
| Tier 2 by splice | 5 | replaced by delta | Off by one |
| GitHub Pages | 5 | superseded by Cloudflare | Size caps; the world needs a bucket |
| Overpass with attic | 6 | overtaken | Exact, but about 708 GB and 40 s a date |
| Python tile store | 6 | superseded, kept as oracle | 50× slower than Rust on the cut |
| Rust tile store | 6 | **kept** | Planet cut 1 h 42 min, daily update in minutes |
| Dated publish paths (schema 1) | 7 | superseded | 3.3M writes, $15 a month |
| Stable paths (schema 2) | 7 | **kept** | about 47k writes a day, about $2 a month |
| The per-city run beside the world | 7 | retired 11-26 | Competed for machine and memory; the world agrees with it (median 0.000%) |
| Four speed-ups in one day | 8 | worked, but its check is still open | "Everything now", 11-26 |
| One install a day, each with a way back | 8 | **the rule now** | OPERATING.md §5 |
| JVM class-data archive, C1-only JIT | 8 | dropped | JVM boot is 0.1–0.2 s; the engines' own start-up is the cost |

## Dos and don'ts, walked

### The original "Do" (10-11)

| Item | Verdict today | Note |
|---|---|---|
| Take filters from the app's build | **held** | The thread that never broke |
| Stamp each snapshot with the three knobs | **held, narrowed** | The world publishes the default resurvey only (11-17); cities keep all three. The engine's identity was the missing fourth knob: the guard adds it, on a branch |
| Classify every quest from the code | **held, then done** | Every quest supported since 2026-11 |
| Split ageing from mapping | **held, grew** | From an "aged only" count to a due date per quest and element |
| Country gating for Canada and Ontario | **generalized** | Gating by position for the world. One gap left: DC AddCycleway +53 in the gate's direct runs (checking-counts-against-streetcomplete) |
| Count by centre point in the real polygon | **held** | It is also what makes cells exact |
| Take boundaries from `ontario-farmland` | **superseded** | OSM relations for the 147 cities, Overture divisions for the world |
| Store denominators beside counts | **narrowed** | Per-road-km normalization dropped 11-24 ("we dont want that feature"); land area and population stay in the city config |
| Read the extract from the shared store | **held, extended** | Planet history, diffs, clips and notes all go through osm-extracts. The 12-02 clip-fill bug was fixed there, not here |
| Reuse the sibling plumbing (Pages, `run.py update`) | **superseded** | Cloudflare, and `run.py site` called from the loop |
| Rely on extract timestamps | **held** | Generalized to stamped replication instants |
| Adding a city is a line of config | **broken** | A new city before a reseed breaks the publish; city files are frozen at `until` 11-25 |

### The original "Don't" and the decisions

| Item | Verdict today | Note |
|---|---|---|
| Don't hand-write Overpass queries | **held** | Overpass was only ever used for boundaries and a benchmark |
| Don't use ohsome | **held** | The planet history file did its job |
| Don't silently approximate | **held, hardened** | Into "publish every quest" (11-16) |
| Don't compare raw counts across cities | **weakened** | With road km gone, does the compare view still normalize by area or population? Worth a look |
| Don't mix SC versions without marking | **held, extended** | To the engine itself: fixes ride the reseed |
| Don't treat notes as noise | **held** | Matched in the emulator (Worpswede) |
| Don't schedule at 12:00/12:30 | **held** | Tasks at 09:30, 11:15, 14:45 |
| Don't stall on the custom quests | **done in a day** | All counted by 10-12 02:43 |
| Don't publish a subset (11-16) | **held** | The rule that shaped release 1 |
| Decision: Kotlin engine on SC's code | **held** | Even the Rust port keeps the engine |
| Decision: Python for glue only, if it earns its place | **outgrown** | Python is 26k lines and the whole world day, and is now being ported to Rust |
| Decision: Task Scheduler + Pages | **half held** | Task Scheduler yes; Pages gone since 11-10 |
| Decision: outreach, nobody yet | **held** | Still "no public posts before release 1" (12-05) |
| "A rewrite in a systems language: nothing built" (11-06) | **held for the engine** | Rust came nine days later, but for storage, where a JVM heap could not hold the planet cut |

### What the record says should be added (proposals)

These are drawn from the record. Each happened more than once or cost a day.

**Do**
1. **Prove a new path exact against the old one before trusting its speed.** Every big step survived because of
   this: oracle equality (stage 1), 72/72 replayed region-days (3), 606 = 606 (5), the store against the clip (6),
   the gate (7), 3,317/3,317 (8).
2. **Give every check a negative control.** The store checks were each first shown able to fail
   (the-planet-cut-designed).
3. **Measure on this machine before deciding.** Estimates ran low again and again: a planet pass 3.2 h against
   1 h, backfills 2×, "CPU is the limit" refuted, the Overpass cost sitting in a Docker bind mount.
4. **Seed and check from the same instant.** The gate, the planet slice at 11-08T00Z and the clip of the day are
   all compared like with like.
5. **Install one change a day, with its way back written first** (OPERATING.md §5).
6. **Make long jobs resumable and detached.** The 2-hour background limit, a session crash and a disk-full stop
   each lost hours until markers and `detach.py` existed.
7. **Keep the disk floor in code.** 115 GiB before a day, 40 GiB under every writer, truncate before delete.
   Four disk incidents (11-15, 11-16, 11-22, 12-03 tests) taught this.
8. **Merge or name every agent branch the same night.** Three branches sat unmerged and unmentioned until 10-28.

**Don't**
1. **Don't work beside the running loop.** That covers builds, tests, engines and walking `.scratch`. The
   10-13 notes recount crashed when the engine was rebuilt under it, and this is the same rule eight weeks on.
2. **Don't publish from a path that hasn't passed the gate**, and don't blend engines in one series.
3. **Don't delete under a live world without checking its paths.** On 11-27 a clean-up removed the live world's
   cells.
4. **Don't trust a URL because its files are equal.** Check the production URL itself (the `/` loop, 11-11).
5. **Don't leave dead code on the loop's path.** A read of the retired city run's log can still crash the loop
   at start (HANDOFF, Next 6).

### My own read (opinion, not record)

- **The project replaced its data source four times and its unit of counting five times, but never its source
  of truth.** That is the design's best decision. Every swap was cheap to judge, because "equal to SC's code on
  the same data" was always checkable.
- **The incremental day is only twice as fast as a full rebuild** (8,675 against 17,058 s), for a thousandth of
  the work. Tier 2's reads and the engines' start-up eat the gain. The speed plan aims at exactly that. Still,
  it is worth asking whether a weekly full count plus dailies would be simpler than ever-finer incremental parts.
- **The doc system works but is heavy.** About 20k lines of Markdown against 26k of Python. HANDOFF stays
  readable because of the split. The design topics read as a diary more than as decisions (the planet cut has
  thirteen subsections). A one-page "current design" beside the topic index might help a cold reader more
  than `contributing/` does.
- **Rust is half in.** The store is Rust, the day is Python, and the port waits for "all or nothing". Until it
  lands, every fix to the Python loop also has to be carried into the port's steps (its loop skeleton is not built
  yet). The longer the branch lives, the more of that there is.

### The owner's answers (2026-12-05, about 15:00)

- Dos and don'ts: **rewrite as today's rules.** Done: [do.md](topics/do.md), [dont.md](topics/dont.md); the old text is
  verbatim in [journal/2026-12-05-the-dos-and-donts-of-10-11.md](../journal/2026-12-05-the-dos-and-donts-of-10-11.md).
- A city as a line of config: **retired.**
- Normalizing: "never by road length, but maybe by km2 or population, will explore this later" (BACKLOG).
- The checkpoint: **checked after the 12-05 publish**, and made under HOLD if missing.
- The Rust merge: **decide later** (BACKLOG).

### The questions as they were put

1. Should `do.md`/`dont.md` be rewritten as today's rules, with the 10-11 version kept as history? Or should the
   proposals above be added under a dated heading?
2. "Adding a city is a line of config" is broken. Restore it, or retire it now that every place is counted?
3. Without road km, is "normalize before comparing" still a rule, and what does the compare view divide by?
4. The world is checkpointed monthly (OPERATING.md). The last checkpoint the commits mention is 11-26's, of a
   world deleted on 12-04. No journal from 12-01 on mentions one of world-2026-11-18.0. Has it had one?
   (`state_checkpoint.py list` would say; I did not run it beside the day.)
5. Is the Rust world day's "merge only when complete" still right, given loop fixes must be carried into it until then?

---

*About the diagrams:* every Mermaid block above was parsed and rendered with Mermaid 11.4 in headless Edge before commit.
GitHub renders with its own Mermaid version, so a block might still look different there.
