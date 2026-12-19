# Data format

This is the contract between the engine (writes snapshots), the pipeline (keeps the series) and the site
(reads it). The published files under `docs/` are offered under the ODbL 1.0, as the OpenStreetMap and Overture
data they are made from (the site's `terms/` page). All JSON is UTF-8. Dates are ISO-8601. Times are UTC unless a field name says `Local`.

## Inputs

- `data/quests/v<SC>.json`: the quest registry dumped from the StreetComplete build (`tools/sc-harness`).
- `config/regions.json`: `{ "regions": [ { id, name, group, timeZone, poly, source, extract?, url?, cadence?, minHeapGb? } ] }`.
  `minHeapGb` is the least heap, in whole GB, the region's engine is started with (DESIGN.md, "Engine heap").
  A region is one engine run: one time zone, its own cities, its own archive `data/archive/<id>/`. `extract`
  (default: `id`) is the shared-store extract it is counted from: the folder `~/Code/.osm-data/<extract>/`
  and the `osm-extracts fetch <extract>`; `url` is passed as `fetch --url` when osm-extracts does not know
  the extract by name. Several regions may share an extract (a country across time zones, or more cities
  than one run takes); `download` fetches each extract once, and regions sharing one must give the same
  `url`. The Canadian and German regions are each their own Geofabrik extract (`id` = osm-extracts region:
  ontario, berlin, …); the four `europe-*` regions share the osm-extracts clip `europe` (a store folder with
  a `clip.json`: the planet inside `config/europe.geojson`, kept current by the daily diffs), whose history
  cut `europe/europe-history-<YYMMDD>.osh.pbf` gives their monthly points.
  `group` is a province or a country, for the city picker ("Ontario", "Germany"); a city's own `group` wins over it. `source` names
  the extract in the footer; `poly` is the region's `.poly` (Geofabrik's, or for a clip's regions their
  cities' padded boxes, from `tools/clip_polygon.py`), used to clip notes and the planet history.
  `cadence` is `"daily"` (default) or `"weekly"`. A daily region is counted from its extract by
  `run.py update`; a weekly one has no extract (`extract` and `url` are ignored) and nothing counts it:
  `run.py planet`, which did from the planet history file, was removed on 2026-12-03 with the planet job. A
  snapshot counted from a history slice (`tools/backfill_history.py months`) has `source.url` null and
  `source.file` `<id>-history-<YYMMDD>.osh.pbf@<time>`. Every region is daily.
- `config/cities.json`: `{ "cities": [ { id, name, relation, adminLevel, countryCodes: ["CA","CA-ON"],
  timeZone, population, landAreaKm2, boundary, region[, group][, aka][, populationSource] } ] }`. `group`
  (optional) names the city's country in the city picker when its region spans several. `name` is the English
  one. `aka` (optional) lists other names the picker finds the city by: `"Vienna"`, `["Wien"]`. `boundary` is a path to an Overpass `out geom`
  relation element; `region` is the region whose extract holds the city, and its `timeZone` must be the
  region's. The engine also takes `countryCodes: null` (gated at each quest's position, for a world run's
  cells, engine/README.md item 4) and cities in different zones (each evaluated in its own); the
  configured cities have neither. Adding a city means adding an entry and its boundary file (`tools/add_city.py <relation>`
  makes both; `tools/import_farmland_cities.py` made the ontario-farmland set). The engine gets the
  region's cities only (`data/cities/<region>.json`, cut by `run.py`).
- An `.osm.pbf` extract with timestamps. Its header `osmosis_replication_timestamp` is the snapshot's
  **as-of** time.
- A notes clip per region (`tools/clip_notes.py`, one pass over the dump for all regions, in `data/notes/`,
  not committed): the notes of the planet notes dump inside the region's poly (holes subtracted, edges
  included; until 2026-10-24 its bounding box) or inside one of its cities' bounding boxes padded by 1 km,
  open or closed, with every comment. JSON lines; the first is a header
  `{"schema":1,"source":"planet-notes-261011.osn.bz2","sha256":…,"until":"<newest comment in the
  dump>","bbox":[minLon,minLat,maxLon,maxLat],"poly":"ontario.poly","notes":<count>,"boxes":[[…],…]}`
  (`bbox`: the poly's, longitudes past ±180 for a poly across the antimeridian; `boxes`: the padded city
  boxes, absent when none were given), then one note per
  line by id: `{"id":…,"lat":"43.6532100","lon":"-79.3832000","created":…,"comments":[{"action":"opened",
  "timestamp":…,"uid":…,"text":…}]}` (lat/lon as the dump's strings, `uid` absent for anonymous comments).

## Engine output: one snapshot per extract

`data/archive/<region>/snapshots/<asOfDate>.json` (not committed), where `asOfDate` is the extract's
replication date in the cities' time zone (`YYYY-MM-DD`). The engine runs once per region, with
`--out data/archive/<region>`, so each region has its own snapshot of a date, holding only its cities. It
also writes `data/archive/<region>/quests.json`, the source `tools/site_quests.py take` reads
at a repin.
The archive keeps every snapshot and is what `run.py history` reads; `docs/data/<region>/snapshots/` holds
the region's newest one only, a byte-for-byte copy (since 2026-11-25 of the world's, below). Until 2026-10-24 every snapshot was in `docs/data`;
`run.py migrate-archive` (also run by `count` and `history`) moves any left there into the archive, and
the snapshots published until then stay in git history.

`data/archive-world/<region>/snapshots/<D>.json` (not committed; `tools/world_cities.py snapshots`): the same shape
out of the world's counts of day D, for each gated day from 2026-11-01. `asOf` is D 00:00Z, `source` is
`{"world": "<D>"}`, and there are no `taggedNodes`, `taggedWays` or `openAllNotes`. A city is its `osm-<city>` part; a
part is its place as the world counts it, not cut at the city line; every registered part is listed, `{}` when nothing
is open. A quest asked in a city that the world has no row for is 0. It can be deleted and made again.
`tools/world_cities.py build` (`run.history(world=...)`) takes a city's days before the world's first from
`data/archive` and the rest from here, and a part's series from here alone. The site is built this way since
2026-11-25 (`run.py history` writes the missing days first); the engine's snapshots of days from 2026-11-01 on
are kept in `data/archive` and not published.

```jsonc
{
  "schema": 1,
  "asOf": "2026-07-16T20:21:30Z",     // the "today" used by age filters: the extract replication timestamp
  "asOfDate": "2026-07-16",            // asOf in timeZone
  "timeZone": "America/Toronto",
  "extractTimestamp": "2026-07-16T20:21:30Z", // the PBF header's timestamp; differs from asOf only
                                       //   when the engine ran with --today (tests, what-ifs)
  "scVersion": "63.4",
  "scCommit": "244c6873…",
  "resurveyMultiplier": 1,
  "areaUnit": "city",                  // what the area quests ran on: "city" (one map data per city) or
                                       //   "tiles" (per z16 tile); absent before 2026-10-12, when
                                       //   the snapshots held no area quests
  "engineCommit": "<git sha of this repo>",   // null if git is unavailable
  "source": { "url": "...",            // null when the engine got no --source-meta, or for a slice of a
                                       //   planet history file brought up to date with diffs
              "lastModified": "2026-07-16T23:33:11Z",  // the download's Last-Modified, as ISO; or null
              "sha256": "...",         // always: computed by the engine from the PBF it read
              "file": "ontario-2026-07-16.osm.pbf" },  // the PBF's file name
  "notes": { "dump": "planet-notes-261011.osn.bz2", "sha256": "...", // the notes dump the clip came from;
             "until": "2026-10-11T00:02:41Z",   // its newest comment (it must be at or after asOf)
             "open": 21345,                     // notes open at asOf in the clip's region (the poly's bbox
                                                //   until 2026-10-24, then the poly and the city boxes)
             "showAllNotes": false },           // the app setting the note quest assumes (its default)
                                       // null: notes not modelled (no quest hidden, no note quest);
                                       //   absent on snapshots made before 2026-10-12
  "runSeconds": 12.3,
  "cities": {                          // keyed by city id, sorted
    "toronto": {
      "denominators": { "landAreaKm2": 665.93, "population": null,
                        "taggedNodes": 808328, "taggedWays": 782590, "highwayKm": 10808.696 },
      "quests": {                      // keyed by quest name, sorted; one quest per line
        "AddBenchBackrest": {
          "open": 3063,                 // what the app would show at asOf (centre inside the city polygon)
          "nodes": 2931, "ways": 132, "relations": 0,
          "agedOnly": 0                 // of `open`, how many match only because of time (0 when !usesAge)
        },
        "AddBusStopShelter": { "open": 3732, …, "agedOnly": 2058,   // Toronto 2026-10-10
          "open05": 6093, "aged05": 4419, // usesAge quests only: open and agedOnly with the app's resurvey
          "open2": 1674, "aged2": 0 }     //   setting "more often" (multiplier 0.5) and "less often" (2);
                                          //   absent before 2026-10-13
        // OsmNoteQuestType (with notes): "open" is the note quests in the city, nodes/ways/relations 0;
        //   "openAllNotes": with the app's setting "show all notes" (since 2026-10-13)
        // every quest with status "counted" for this city in quests.json appears here, zeros included
        // (127 per city for SC 63.4 in Ontario; ~620 KB per snapshot for 48 cities)
      }
    }
  }
}
```

With notes, a quest whose position truncated to 6 decimals equals an open note's is not counted, as the
app hides it (`OsmQuestController.getBlacklistedPositions`). The note quest counts the open notes in the
city that SC's own filter shows to a user who wrote none of them, with "show all notes" off (the app's
default): a question mark in the first comment, or `#surveyme` in any. See `engine/README.md`, "Notes".

The resurvey setting changes only `older today -N` style tests (`RelativeDate`): every variant runs the
quest's own test again with that multiplier, in the same pass. `open` and `agedOnly` stay the app
default (1); `resurveyMultiplier` in the header is that default.

`agedOnly`, per element: of the elements counted in `open`, those that no longer match when the clock is set
to 1900-01-01, where every `older today -N` test is false. That includes date tags compared with today
(`opening_date < today`, `smoothness:date < today -4 years`). Those elements need a resurvey or a re-check,
not new mapping.

Denominators: `landAreaKm2` and `population` come from the city config (area rounded to 2 decimals).
`taggedNodes` and `taggedWays` count tagged elements whose quest position is in the city. `highwayKm` is
the length of ways tagged `highway` = motorway, trunk, primary, secondary, tertiary, unclassified,
residential, service, living_street, or a `_link` of motorway, trunk, primary, secondary or tertiary,
without `area=yes`, whose position is in the city; great-circle length on a 6371 km sphere (SC's
`measuredLength()`), 3 decimals. See `engine/README.md` for how positions are computed.

## Quest metadata for the site

`docs/data/quests.json`, written by `tools/site_quests.py` (`run.py history` calls it) from
`config/site-quests.json` (the newest registry, taken from an engine's `quests.json` at a repin) and the
`countryCodes` in `config/cities.json`, which give `status`:

```jsonc
{ "scVersion": "63.4", "scCommit": "244c6873…", "quests": [ {   // registry order, one quest per line
    "name": "AddBenchBackrest", "order": 12, "ordinal": 10, "kind": "filter|custom|note",
    "support": "supported|approximated|unsupported",
    "defaultDisabled": false, "usesAge": false,
    "enabledInCountries": { "type": "AllCountries" },  // or {"type":"AllCountriesExcept"|"NoCountriesExcept",
                                                       //   "codes":[...]}; the note quest has none in SC
                                                       //   and gets {"type":"AllCountries"}
    "wikiLink": "Key:backrest",                        // may be null
    "elementTypes": ["nodes", "ways"],                 // what the filter selects, or what a per-element
                                                       //   custom port can return; [] for area quests
                                                       //   (engine/README.md), other custom and note
    "status": { "toronto": "counted|not-in-region|unsupported" }   // per city, keyed by id, sorted
} ] }
```

`support`: `supported` for every filter quest (SC's own filter and geometry code; the differences left
in `engine/README.md` are not quest-specific) and every ported custom quest (checked element for element
against SC's own class) and the note quest when the run had notes, `unsupported` otherwise. A quest that becomes
counted is absent (`null` in history) from older snapshots, never 0; the site marks the date where the set
of counted quests changes as a break in totals. `status`:
`unsupported` if the quest is not supported, else `not-in-region` if its `enabledInCountries` excludes the
city's `countryCodes`, else `counted`.

The site's totals count the quests the reader ticks; by default those are the ones without `defaultDisabled`.
The per-quest numbers are always there.

`order` is SC's display order. `ordinal` is the quest's fixed number in SC's `QuestTypesRegistry.kt`, with gaps (64.1:
193 quests, 0 to 202), which StreetComplete's preset links count in (below); it comes from `data/quests/v<scVersion>.json`
and is absent when there is no dump for exactly that version or the dump does not name the quest, never another
version's.

**StreetComplete preset links.** The app shares a quest preset as `https://streetcomplete.app/s?n=<name>&q=<base 36>&...`
(also `http://streetcomplete.app/s?` and `streetcomplete://s?`, matched ignoring case; parameters split on `&`, then
`=`, and a part without exactly one `=` makes the link invalid; `n` is URL-encoded with `+` for a space). `q` is a
non-negative integer in base 36 whose bit i (bit 0 the least significant) says the quest of ordinal i is in the preset;
`qo`, `os`, `o` and `od` (quest order, overlays) are ignored here. Source: SC's `data/urlconfig/UrlConfig.kt` and
`Ordinals.kt`. The site decodes and encodes them in `docs/preset.js`.

`docs/data/widget-quests.json` is the iPhone widget's share of `quests.json`, written beside it (about 14 KB instead of
740; a Scriptable widget run is ended by iOS while it reads the whole list). Readers check `schema` is 1 and ignore keys
they don't know, so a new key keeps `schema: 1`:

```jsonc
{ "schema": 1, "scVersion": "64.1",
  "names": ["OsmNoteQuestType", "AddBusStopShelter", …],  // quests.json's names, in its order; the rest index into these
  "ordinals": [0, 1, …],                                  // parallel to names: the quest's ordinal, null where unknown
  "on": [0, 1, …],                                        // the quests without defaultDisabled
  "notCounted": { "toronto": [5, 17, …] } }               // per city, the quests whose status there is not "counted"
```

## Tile grids for heatmaps

`data/grid/<region>/<asOfDate>.json.gz` (gzipped, not committed: about 0.5 MB each, 152k cells on 2026-10-10), written with the snapshot when
the engine gets `--grid`: `{"asOfDate":…,"zoom":14,"quests":{"AddBenchBackrest":[[x,y,n],…]}}`. Each cell is
a z14 slippy-map tile (SC's `enclosingTilePos`) and the number of that quest's counted quests whose
position is in it, summed over the cities (what `open` counts: default multiplier, notes applied). Quests
by name, cells by x then y; a quest with nothing counted is absent.

## Series for the site

Since 2026-11-25 the site's pages read a city's, a part's and the compare view's days from 2026-11-01 on from
sc-data (DESIGN.md, "The counted cities"), and from these files only the dates before it, the names and the static
facts; they fall back to these files when sc-data does not answer. The phone widgets read `cities.json`, `quests.json`, `parts/` and the icons
(until 2026-11-25 all of them).

**These files end on `config/city-files.json`'s `until`** (DESIGN.md, "docs/data's own city files end on a set day"):
"newest" below is that day, not today.

`docs/data/history/<cityId>.json` is rebuilt from all regions' snapshots in the archive up to then:

```jsonc
{ "city": "toronto", "name": "Toronto",
  "dates": ["2026-07-16", "..."],                       // asOfDate, ascending, one per extract
  "meta": [ { "scVersion": "63.4", "resurveyMultiplier": 1, "areaUnit": "city", "notes": true } ],
                                                        //   parallel to dates, so breaks show; areaUnit only
                                                        //   where the snapshot has it, notes only where true
  "quests": { "AddBenchBackrest": { "open": [3063], "agedOnly": [0] } },
  "denominators": { "landAreaKm2": 665.9 } }
```

A city's `dates` holds only the snapshots that contain it. A quest absent from one of them (not counted
under that SC version, or new in a later one) is `null` at that index, never 0. Both files are written by
`run.py history` with sorted keys, so a rerun on the same snapshots changes no bytes.

`docs/data/quest-releases.json` holds the release that first offered each quest, through its old names:
`{ "quests": { "AddPathSurface": { "date": "2018-07-01", "version": "v6.0" } } }`. Written at a repin by
`tools/sc_first_release.py`, not by the daily run. The site's "Only quests the app had then" reads it; without
the file the switch is hidden.

`docs/data/cities.json` lists cities with their latest totals, for the picker and comparisons:

```jsonc
{ "asOfDate": "2026-07-16", "scVersion": "63.4", "resurveyMultiplier": 1,   // newest snapshot
  "dates": ["2026-07-16"],                       // every snapshot date of any region, ascending, once each
  "regions": [ { "id": "ontario", "name": "Ontario", "group": "Ontario", "source": "Geofabrik Ontario" } ],
                                                  // config/regions.json, in its order
  "cities": [ {                                   // sorted by name
    "id": "toronto", "name": "Toronto", "region": "ontario", "asOfDate": "2026-07-16", "scVersion": "63.4",
    "countryCodes": ["CA", "CA-ON"],             // config/cities.json's, for saying where a quest isn't offered
    "aka": ["Wien"],                             // config/cities.json's, when it has any: other names to find it by
    "place": "9fc3a6b4bdda", "in": "ca/eb1eed766420",   // since 2026-11-17: the city's row in the name layer
                                                 //   ("Places and parts") and the file holding it, for its
                                                 //   page's chain and children; absent when no row is the city
    "landAreaKm2": 665.9, "population": null,
    "open": 0,          // headline: counted quests, default-disabled excluded
    "agedOnly": 0,      // of `open`
    "openAll": 0,       // default-disabled included
    "questsCounted": 0
} ] }
```

`docs/data/trends.json` holds each city's `open` over time for Compare's trend column. The page asks for
it when Compare first opens, so a first visit doesn't download it (it was `trend` in `cities.json` until
2026-11-10, 116 KB of that file's 124 KB gzipped):

```jsonc
{ "dates": ["2026-07-16"],             // the same as cities.json's
  "trend": { "toronto": [0] } }        // `open` on each of `dates`; null where the city wasn't counted
```

`docs/data/compare/<quest>.json` holds one quest's open count in every city, each from the city's newest
snapshot (the one `cities.json`'s `asOfDate` names), for the compare view's per-quest ranking:

```jsonc
{ "quest": "AddBenchBackrest", "open": { "toronto": 3186, "victoria": 732 } }   // keyed by city id, sorted
```

A city whose newest snapshot lacks the quest is absent; a quest in no city's newest snapshot has no file,
which the site reads as no count anywhere. About 2 KB per quest at 115 cities; the compare view fetches
the picked quest's file only. Written by `run.py history` like the history files, stale ones deleted.

`docs/data/coverage.json` is the site's map of what is counted, one GeoJSON FeatureCollection:

```jsonc
{ "type": "FeatureCollection", "features": [
  { "type": "Feature", "id": "toronto", "properties": {},         // city id, sorted; names and counts are cities.json's
    "geometry": { "type": "MultiPolygon", "coordinates": [...] } } ] }
```

Written by `run.py history` from `config/cities.json` and `data/boundaries/`: the relation's outer and inner
rings, simplified to about 30 m and rounded to 4 decimals, for drawing and never for counting. It holds no
date or number, so the file changes only when a city or a boundary does.

Rerunning on the same extract rewrites the same snapshot file byte for byte, apart from `runSeconds` and
`engineCommit`.

## Places and parts (contract, 2026-10-24; built, merged 2026-10-28)

The name layer and the neighbourhood counts (DESIGN.md, "Places: naming the world, counting on
request"). Agreed before the work was split, so the builders, the engine and the site meet here.

- **Place id**: ours, the first 12 hex digits of a random GUID kept in the place registry
  (`data/place-ids/registry.tsv.gz`, tools/place_ids.py), where the Overture GERS id and the OSM object are attributes
  that a release may change. The same id is the name shards' key, the `?place=` of the site, the issue form's field
  and a part's key in a snapshot. A GERS id the registry lacks stops a build: a release is ingested by an agent and
  an operator first. `index.json` says whose ids it holds: `"ids": "guid"`.
- **Overture release** is pinned like the SC version: `config/places.json`
  `{ "overture": "2026-10-21.0" }`; moving it is a deliberate commit, not an automatic one.
- **Name layer**, `docs/places/` (committed, published). Only divisions that have a `division_area`.
  - `docs/places/index.json`: `{ "schema": 1, "overture": "2026-10-21.0", "countries": [ { "id", "name",
    "cc", "bbox": [xmin, ymin, xmax, ymax], "regions": [ { "id", "name", "file": "<cc>/<id>.json",
    "n": <places in the file> } ] } ] }`, countries by name, regions by name. Places a country has
    outside every region (or a country without regions) are in a region entry with `"id": "_"` and
    `"name": null`, file `<cc>/_.json`.
  - `docs/places/<cc>/<regionId>.json`: `{ "schema": 1, "region": "<id>", "places": [ [id, name, st,
    parent, xmin, ymin, xmax, ymax, en, counted] ] }`. `st` the subtype code: 0 country, 1 dependency,
    2 region, 3 county, 4 localadmin, 5 locality, 6 borough, 7 macrohood, 8 neighborhood, 9 microhood.
    `parent` the index of the parent in this file's `places`, or -1 for the region itself (the nearest
    ancestor that has an area, from `hierarchies`, when `parent_division_id` has none). bbox rounded to
    4 decimals. `en` Overture's English name when it differs from `names.primary`, else null (no
    home-made romanisation since 2026-11-11). The site shows `en` first; index entries carry it too, when there is one. `counted` the
    city id in config/cities.json when the place is a counted city, `"<city>/<placeId>"` when it is a
    counted part, else null. Parents come before children.
- **Parts registry**, `config/parts/<city>.json` (committed): `{ "schema": 1, "city": "<id>", "overture":
  "2026-10-21.0", "parts": [ { "id": "<placeId>", "gers": "<full id>", "name", "en", "subtype",
  "osm": "r123" | "w456", "geometry": "data/boundaries/parts/<city>/<osm>.geojson" } ] }`.
  A part is an Overture division under the city in `hierarchies`, of subtype borough, locality,
  macrohood, neighborhood or microhood, **whose source is an OSM relation or way** (the owner chose OSM
  only: Esri Community Maps parts are left out). The geometry comes from OSM itself, cut from the
  region's own extract (osmium, Docker image `name-ru-repair-osmium`), not Overture's copy.
- **Dropped places**, `config/dropped-places.json` (committed, reviewed by the owner): `{ "schema": 1, "overture",
  "places": [ { "id", "gers", "osm", "name", "subtype", "city", "why": "duplicate", "keeps": { "id", "osm",
  "name" }, "overlap", "rule" } ] }`: places we leave out because another place is the same one (two live OSM objects that
  Overture makes two places of). `tools/places.py` (the name layer) and `tools/add_parts.py` (the registry) skip them;
  a dropped place may not be anybody's parent, and `keeps` stays a part. The rule was run once to make the list; a later
  Overture release adds nothing to it by itself. Counts and archived snapshots are not touched: taking a place off
  the list and rerunning the two tools brings it back, though its daily series stops while it is off.
- **Small squares**, `config/small-squares.json` (committed, made by `tools/small_squares.py build`, not reviewed by hand):
  `{ "schema": 1, "overture", "rule": { "maxM2": 10000, "cover": 0.95, "coveredBy": [subtypes] }, "squares", "small",
  "places": [ "<GERS id>", ... ] }`, one id a line. A square (a microhood with `local_type` "square", OSM place=square) whose
  outline is under 10,000 m² and that places of a city's size or smaller (`coveredBy`) cover, 95% of it or more, together.
  Squares covered only by a county or larger, or by nothing, stay, as does a square another place calls its parent (owner,
  2026-11-25). 2026-10-21.0: 81,372 squares, 67,106 small, 63,800 listed. `places.py` and `add_parts.py` leave them out
  (`run.left_out_places`, both lists by GERS id), `small_squares.py prune` takes them out of `config/parts`. Counts keep them.
  Rebuilt at each Overture release.
- **Part counts in a snapshot**: inside the city, `cities.<id>.parts`: `{ "<placeId>": { "<Quest>":
  <open> } }`, open quests at resurvey ×1 only (the `open` of the city's quest), quests with 0 left out,
  parts with nothing open kept as `{}`. A quest counts in a part when its position (the same centre
  the city test uses) is inside the part's polygon; parts overlap, so a quest can count in several.
  Area quests and the note quest the same way, from the city's own run: a part has no map data of its
  own. Adding parts changes no number outside `parts`.
- **Aged split per part** (since 2026-11-11): beside `parts`, `cities.<id>.partsAged` in the same shape,
  `{ "<placeId>": { "<Quest>": <agedOnly> } }`: of the part's `open`, those open only because of time
  (the city's `agedOnly`, split by the same position). Every part of `parts` is listed, zeros left out,
  `{}` when nothing is aged. Snapshots from before have no `partsAged`: not counted, which is not 0.
  The archive was backfilled to 2026-10-27 the night it was added; on Bremen's and Saint John's days
  before 2026-11-03, `parts` still holds the parts the registry dropped that day (b1b3e557), and those
  have no `partsAged` entry.
- **Published part names**: `docs/data/parts/<city>.json`: `{ "schema": 1, "city", "parts": [ { "id",
  "name", "en", "subtype", "bbox" } ] }`, written by `run.py history` from the registry.
- **A part's series** (since 2026-11-16): `docs/data/history/<city>/<placeId>.json`, written by `run.py
  history` from the archive for every part in the registry that has a count, in a city series' shape so
  the same code reads both: `{ "city", "part": "<placeId>", "name", "en", "subtype", "dates": [...],
  "quests": { "<Quest>": { "open": [...], "agedOnly": [...] } }, "in": "<cc>/<regionId>" }`, `in` the
  name-layer file that holds the part (the site's `?place=<placeId>&in=`), absent if none does. Dates are the city's snapshots with
  `parts`, from the first that has the part (2026-10-27 for every part there was then), and only the city's
  newest date and the 35 days before it (`PART_SERIES_DAYS`; the archive keeps every day). Snapshots leave
  zeros out, so here a quest the part lacks is `0` when the city counted that quest that day and `null`
  when it did not; `agedOnly` is `null` on a date without `partsAged`. Only quests with something open in
  the part on some date are listed. A part or city that leaves the registry loses its file.
- No monthly history for parts yet: the daily days start 2026-10-27, until a backfill recounts the monthly
  snapshots with parts.

- **Countries are StreetComplete's (since 2026-11-11, branch `countries`).** A country in `index.json` is
  one SC's boundaries name somewhere (DESIGN.md, "Countries in the place index: built"), never an Overture
  placeholder (`X?`). A place SC files only elsewhere while filing ground within 3 km under its own country is
  taken to sit on SC's simplified border and keeps its own country only. A place is in the file of every country it is filed under, so one place id can be
  in several files (Crimea's under `ua/` and `ru/`); within a country it is in one. A country no Overture
  division stands for (`PS`, `EH`, `IC`, `EA`, `AC`, `TA`) has `"id": null`, `"name"` its code and
  `"bbox": null`; the site names every country from the browser's CLDR data. Under a country that is not
  its own, a dependency's or placeholder's places sit in a file whose root is that dependency or
  placeholder (`us/<Puerto Rico's id>.json`, `ps/<Gaza Strip's id>.json`).

## World places (the page reads them; 2026-11-19)

Any place of the name layer the world counts, other than the counted cities, gets its numbers from
`https://sc-data.comentality.com/` (`?world=<url>` points the page elsewhere; `tests/fixtures/world/` is a
small example): `latest.json`, the place's own `place/<id[:2]>/<id>.json` (its whole series) and, for its children
table, `children/<id[:2]>/<id>.json`, each asked for with `?v=<latest.json v>`. The files, change points and the
clip rule are specified in DESIGN.md, "World places published: stable paths (schema 2)". A place with no `place/`
file is not counted, and its page stays as before.
