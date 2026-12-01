# Architecture

What the system is made of, what each part owns, and the rules every part keeps. For the words, see
[glossary.md](glossary.md); for how data moves between the parts, [data-flows.md](data-flows.md); for what the files
look like, [data-structures.md](data-structures.md). Why each part is the way it is: the design topics indexed in
[DESIGN.md](../DESIGN.md). As of 2026-12-01.

## What it does

Every day, for every place in the world, it counts the StreetComplete (SC) quests a user standing there would see with
the app's default settings, per quest type, and publishes the counts as static JSON for a static site. 147 cities
also have a longer history, monthly back to 2017.

## The rules every part keeps

1. **SC's own code decides what a quest is.** Element filters come from the app's build, and quest logic is SC's
   vendored Kotlin, pinned to one app version (`engine/SC-VERSION.txt`). Nothing is a hand-written query.
2. **Every quest is counted.** Nothing published counts an easier subset (DESIGN.md, "Don't").
3. **Read-only to OpenStreetMap.** The project never edits OSM.
4. **Every published day is gated.** A day is held against the engine run from scratch on a Europe extract of the same
   instant, 32 cities, a 0.1% bar; a day that misses stops the run.
5. **Aging is kept apart from mapping.** Quests that reopen only because a check date aged ("resurvey") are counted
   apart from ones that still need mapping.
6. **Static output.** The site has no build step and no server of its own; the numbers are files.
7. **Few Python dependencies, all listed.** `run.py` and a few tools use the standard library only; the world day
   (`tools/stream/`), `world_publish.py`, `facts.py` and the gate import numpy, shapely, pyosmium or pyarrow, all pinned
   in `requirements.txt` for the global Python 3.14 (the store checks use its `compression.zstd`). The Overture tools
   need DuckDB 2 and run in their own venv (`.scratch/overture/.venv`).

## Context

```mermaid
flowchart LR
  OSM["OpenStreetMap<br/>planet, daily diffs, notes"] --> OE["osm-extracts<br/>(sibling repo, shared store ~/Code/.osm-data)"]
  OE --> SYS["sc-open-quests<br/>(one Windows machine)"]
  SC["StreetComplete<br/>source, pinned release"] --> SYS
  OV["Overture Maps<br/>divisions, monthly"] --> SYS
  SYS --> R2D["sc-data bucket<br/>sc-data.comentality.com"]
  SYS --> R2S["site bucket + Worker<br/>street-complete-statistics.comentality.com"]
  SYS --> ARC["archive bucket<br/>(private backups)"]
  R2D --> READERS["the site, the Open Quests widgets,<br/>anyone fetching the JSON"]
  R2S --> READERS
```

All of it runs on one Windows machine, driven by Windows scheduled tasks ([OPERATING.md](../OPERATING.md); what the
machine needs is its §11, and [HARDWARE.md](../HARDWARE.md) is the hardware plan of 2026-11-06). The parts talk through **files on disk**, not services: each step writes a folder
or a file that the next one reads.

## The parts

| Part | Folder | Language | Owns |
|---|---|---|---|
| **The engine** | `engine/` | Kotlin, JVM 21 | Running SC's quest code over map data: which elements have which open quests, where they sit, in which places, aged or not. One run takes a PBF (or a store read) and a list of "cities" (any polygons) and writes counts or state rows. |
| **The registry dump** | `tools/sc-harness/` | Kotlin, Gradle | Building StreetComplete's own code and dumping every quest's resolved element filter and metadata into `data/quests/v<SC>.json`. Run at a repin. |
| **The tile store** | `tilestore/` | Rust | The planet as z14 tiles in packs, one generation per day, kept current by the daily diffs; the node file (positions); reads of any box at a generation; compaction. |
| **The world day** | `tools/stream/` | Python | Moving the world state from day D-1 to D: the diff into the store, tier 1, tier 2 and the notes recounted with the engine, counts per place, the gate. Entry point `planet_store_day.py`. |
| **The place layer** | `tools/places.py`, `place_ids.py`, `overture_*.py`, `small_squares.py`, `add_parts.py` | Python (+ DuckDB) | The world's places from Overture divisions, our stable 12-hex place ids, the name layer `docs/places/`, and moving to a new Overture release. |
| **The publishers** | `tools/world_publish.py`, `tools/cloud_publish.py`, `run.py site` | Python, rclone, wrangler | The place files on sc-data (from the gated days), and the site (`docs/`) on Cloudflare. |
| **The site** | `docs/` | HTML, JS (no build) | The page readers see: a place's counts and series, the quest list, compare, the map. Reads sc-data and `docs/data/`. |
| **The Worker** | `cloudflare/` | JS | Serving the site, and share previews (a text and card per place). |
| **The widgets** | `docs/apps/` (published copy; the source is the repository `sc-open-quests-widget`) | JS (Scriptable) | Open Quests, a home-screen widget of a place's counts. The page lists three versions: Android and the iPhone Scriptable script (both in progress), and a native iPhone app (planned). |
| **The orchestrator** | `run.py` | Python | The operator's commands: `inputs`, `site`, `history`, `check-release`; and the retired city run. |
| **The checks** | `tools/oracle_check.py`, `tools/app_check.py`, `tests/` | Python | The engine against SC's own classes and against the real app in an emulator; the unit tests. |

## Where state lives

| What | Where | Kept |
|---|---|---|
| The planet tile store and the node file | `.scratch/planet-cut/store/`, `.scratch/planet-day/planet.loc` | always one current copy |
| The world (state rows, places, counts per day) | the folder `data/world.json` names (`.scratch/planet/world-*`) | daily records forever |
| Inputs: daily diffs, the Europe clip, the notes dump | `~/Code/.osm-data/` (osm-extracts) | 14 days unless pinned |
| The quest registry | `data/quests/v<SC>.json` | committed |
| Places: the name layer | `docs/places/` | committed |
| Places: the id registry, the Overture pull | `data/place-ids/`, `data/overture/` | not committed; the registry is backed up and is the only copy of the ids |
| Cities' config and boundaries | `config/cities.json`, `data/boundaries/` | committed |
| The cities' history | `data/archive/`, `data/archive-world/` → `docs/data/` | archive local + backed up; `docs/data` committed |
| Published place files | sc-data bucket (built in `.scratch/world-publish/`) | bucket |

`.scratch/` is never committed and is not safe to walk while a day runs.

## One day, at a glance

```mermaid
flowchart TD
  IN["11:15 run.py inputs<br/>Europe clip, planet diff, notes dump"] --> UPD
  UPD["14:45 the world day<br/>diff into the tile store"] --> T1["tier 1<br/>elements the diff changed"]
  UPD --> T2["tier 2<br/>area quests around the changes, D-1 and D"]
  UPD --> NT["notes<br/>opened and closed since D-1"]
  T1 --> CNT["counts per place"]
  T2 --> CNT
  NT --> CNT
  CNT --> GATE{"gate<br/>32 cities vs the Europe clip"}
  GATE -- PASS --> TAIL["store checks, compaction"] --> PUB["run.py site<br/>place files to sc-data; site if docs/ changed"]
  GATE -- FAIL --> STOP["STOPPED: a person looks"]
```

The full flow, with each step's inputs and outputs, is in [data-flows.md](data-flows.md).

## The retired city run

Until 2026-11-26 each region's extract was counted per city by `run.py update`. Its code stays until its clean-up,
and `run.py history` still builds the 147 cities' series from its archive plus the world's days. Its commands:
[design/legacy-city-run.md](../design/legacy-city-run.md).
