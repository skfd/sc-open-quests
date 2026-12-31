## Regions and borders: the outlines stay, the display changes (2026-12-30, 15:00-16:10; owner: "Moscow is too large")

A discussion session, read-only until the owner chose how to record it. Nothing built, no code or config changed.
The settled part is in
[design/topics/city-outlines-stay-administrative-the-display-changes.md](../design/topics/city-outlines-stay-administrative-the-display-changes.md).

- **Asked:** to discuss the project's regions and borders, starting from "Moscow is too large": city outlines look
  arbitrary (Moscow far into the countryside, Paris a tenth of its agglomeration, American cities with holes), and
  places outside big cities look unrepresented.
- **Read:** the places topics in design/topics/, DATA-FORMAT.md ("Places and parts", "World places"),
  `config/cities.json`, the name layer under `docs/places/`, `docs/index.html` and `docs/app.js`. Counts from
  `sc-data.comentality.com` (`latest.json` v `c67a45d22773`, date 2026-12-29, Overture 2026-11-18.0): each place's
  children file and place file, every quest type summed (a child's `[open, ...]` first value; a place's last change
  point).
- **Measured, open quests of every type on 12-29:**

  | place | id | open |
  |---|---|---|
  | Moscow, federal city (region) | `67c87a4fe08e` | 1,665,875 |
  | Moscow, locality under it | `56283bb4c5d4` | 1,286,386 |
  | Central okrug | `15adab44244d` | 232,528 |
  | Novomoskovsky okrug | `3cd326610715` | 213,555 |
  | Troitsky okrug | `f8026c01d876` | 123,407 |
  | Zelenogradsky okrug | `7d610c47b8ac` | 33,095 |
  | Western okrug | `009b194344fb` | 156,840 |
  | Eastern okrug | `25566930bb57` | 139,647 |
  | Île-de-France | `79bd11473275` | 6,870,966 |
  | Paris (county) | `99ecf79bc586` | 615,143 |
  | Hauts-de-Seine | `da1a63ba8abc` | 557,234 |
  | Seine-Saint-Denis | `2bda9df71bed` | 681,477 |
  | Val-de-Marne | `bcdedff6b329` | 650,124 |
  | Essonne | `c5d9beecca71` | 1,026,646 |
  | Seine-et-Marne | `c9a32156dff7` | 1,421,734 |
  | Val-d'Oise | `d1c42e29c6c4` | 852,789 |
  | Yvelines | `66e309f9f6d3` | 1,065,819 |
  | Los Angeles County | `0b900e46fb67` | 10,585,777 |
  | Los Angeles | `27ae975f8e1a` | 3,881,176 |
  | Beverly Hills | `6077cef3e595` | 51,881 |
  | West Hollywood | `e43a11c7498d` | 31,683 |
  | Santa Monica | `1d0236a0144c` | 105,860 |
  | Culver City | `551a41784bc0` | 59,511 |
  | San Fernando | `545811691e10` | 31,697 |
  | East Los Angeles (macrohood) | `7040c0c761a8` | 107,697 |

- **Found in the name layer:** Moscow's file has 1,019 places: 1 region, 12 counties (okrugs), 443 localities, 4
  macrohoods, 469 neighbourhoods, 90 microhoods. The locality "Москва" has 115 districts as children; 17 more
  districts hang under Zelenograd and four okrugs, one under район Щербинка. Île-de-France's file has 2,116 places: 8
  counties, 25 local admin areas, 1,303 localities. California's has 1,740: 58 counties, 724 localities; Los Angeles
  has 69 children. The Moscow locality's `counted` is empty, the federal city's is `moscow`.
- **Found on the site:** the picker's first list and its search are the 147 cities (`sheetStart`, `sheetHits` in
  `docs/app.js`); "Every place, by country" and "Search <country>'s towns" are last rows; `runSearch` without a
  country matches country and region names only; `compareRows` walks `cities.cities` and divides by `landAreaKm2`
  and `population`.
- **The options put:** A, keep the outlines and fix the display; B, swap a city's outline; C, add an overlapping
  layer (circles of one radius, an urban-area dataset, OSM community regions); D, compare by a measure the outline
  does not move. Recommended: A, no outline changed, no source added in January, circles as the one layer worth a
  trial after the backfill.
- **The owner's answers (about 16:00, each a choice among the options put):**
  - Direction: "Keep outlines, fix display".
  - Moscow: "Leave it, label and link".
  - Agglomerations, an extra layer to try after the backfill: "None" (against the recommendation, circles).
  - The backfill: "Run as planned".
  - Recording: "Design topic + journal".
- **Owner, about 16:10, while the record was written:** "i like your idea for showing similar locations l. this will
  help find specific moscow and paris they are looking for". So the links to the smaller and larger place lead the
  display fixes.
- **Not checked:** the Moscow locality's outline (only its box); the backfill's code on whether a late layer's months
  need the engines again (read in the topic only); any outside source's licence.
- **Seen in passing, not touched:** HANDOFF.md is 32.6 KB, over the read-first limit (other sessions are editing it);
  the journal's README index ends at 12-11.

## The pilot cities: what they carry, and that they go (2026-12-30, 16:15-16:35)

The same session. Settled part:
[design/topics/the-pilot-cities-go-their-names-point-at-overture-places.md](../design/topics/the-pilot-cities-go-their-names-point-at-overture-places.md).

- **Asked (owner, about 16:15):** "we have those pilot cities with complete history, and you said moscow has special
  overwritten name. any other ad hoc things they carry? how will they go away after backfill is complete? anything we
  can do to normalise them early? i would just mark them as pilot cities for example".
- **Corrected:** Moscow's name is no special case. 14 cities have a hand-written English `name` with the local one in
  `aka`: antwerpen, athens, goteborg, kobenhavn, kyiv (Київ, Kiev), lisboa, milano, minsk, moscow, munchen, praha,
  sofia, warszawa, wien.
- **`config/cities.json`, counted:** 147 cities; `populationSource` on 102, `group` on 32, `aka` on 14. Admin level
  4: 8 cities, 5: 4, 6: 44, 7: 8, 8: 82, 10: 1. Regions: ontario 53, british-columbia 20, europe-central 20, quebec 19,
  alberta 10, europe-east 6, europe-msk 3, europe-west 3, new-brunswick 3, bremen 2, nova-scotia 2, saskatchewan 2,
  berlin, hamburg, manitoba, newfoundland-and-labrador 1 each. `config/parts/` has 81 files.
- **The twin measured** (sc-data, v `c67a45d22773`, 12-29; `city/<id>.json` against `place/<docs/data/cities.json's
  place>.json`, every quest's last change point summed): 146 twins, london-gb none; 132 equal, 140 within 0.1%, 143
  within 1%. Bratislava 283,272 against 245,734 (−13.25%), Halifax 454,091 against 443,116 (−2.42%), Cape Breton
  163,354 against 159,787 (−2.18%), Istanbul 2,102,287 against 2,081,742 (−0.98%), Moscow 1,665,908 against 1,665,875,
  Toronto 1,529,912 against 1,529,928, Berlin and Paris equal. London (GB)'s own count 3,868,884. Twin subtypes: 86
  locality, 50 county, 9 region, 1 localadmin. The three between 0.1% and 1% besides Istanbul were not listed.
- **Proposed:** the backfill removes nothing by itself; after it, months from the backfill, the 140 close twins become
  their Overture place, the rest a choice each, population and area as optional facts on a place, `?city=` an alias.
- **The owner's answers (about 16:20):**
  - The label "Pilot cities": "Yes, with the display fixes".
  - What a pilot city should be after the backfill (the options: a place with extras; its own kind; decide later), in
    his own words: "we want cosistance, let's get rid of them. the names can point at normal overture places."
  - Which months a pilot's page shows: "The backfill's months".
- **Left open by that answer, not asked:** London (GB); Compare's divisors; the parts and the widgets.

## Similar places: the first version settled (2026-12-30, 16:27-16:50)

Another session, opened from the phone (owner: "lets discuss how we will implement similar cities display discussed
today"). Settled part: "Similar places, the first version" in
[design/topics/city-outlines-stay-administrative-the-display-changes.md](../design/topics/city-outlines-stay-administrative-the-display-changes.md).

- **Read:** the two topics of today, `docs/app.js` (the place pages: `renderCity`, `placeAround`, `renderWorld`, the
  name layer's `loadShard`, `chain`, `childrenCard`, `worldKidsCard`), DATA-FORMAT.md "Places and parts",
  `tests/fixtures/places/check_site.py`.
- **Measured on the name layer** (`docs/places`, three files, a script in the session's scratchpad): the Moscow region
  `67c87a4fe08e` has one same-name place inside, the locality `56283bb4c5d4`, a direct child with another box. Paris
  the county `99ecf79bc586` has the local admin area `3209380731c6` and the locality `b91d1af6b019` (counted
  `paris`) below it, all three with the box 2.2241-2.4698 E, 48.8156-48.9022 N. Of the county's 7 siblings, 5 have a
  box that meets it: Hauts-de-Seine, Seine-Saint-Denis, Val-de-Marne, Seine-et-Marne, Yvelines. Los Angeles
  `27ae975f8e1a` has 114 siblings under its county; 67 boxes meet its own, 49 lie inside it. No same name elsewhere
  in any of the three files.
- **Found:** `tools/places.py` reads boxes only, no geometry; `local_type` is read by `tools/small_squares.py` alone.
  `world-months-site` changes 111 lines of `docs/app.js` (89 added, 22 removed).
- **Proposed:** one block keyed by the name layer's place for both page kinds; one outline for a same-name, same-box
  run of the chain; smaller, larger with a share, numbers from `children/`; a generated sentence; a nearby list from
  boxes, nearest six (expected to put the touching ones first; that order was not run).
- **The owner's answers (about 16:45, each a choice among the options put):**
  - Placement: "Under the heading".
  - Nearby: "No nearby list yet" (against the recommendation, nearby by box).
  - Outline text: "Generated now, km² and local type later".
  - Timing: "Build now, live after 01-01".
- **Decided by the session, said in the proposal, not asked:** numbers shown; no redirect among the places of one
  outline; "Pilot cities" goes in the same change.
- **Not done:** HANDOFF.md is still over the read-first limit (32.6 KB); other sessions write it today, so it was
  not split.

## Similar places: built on its branch, browser checks waiting for a gap (2026-12-30, 16:50-17:15)

The same session, after the owner's "Build now, live after 01-01". Branch `similar-places` (d8090e9c6), worktree
`../sc-open-quests-similar`; `docs/app.js`, `docs/index.html`, `docs/style.css` and the two browser checks.

- **Built:** `similarPlaces(ref)` reads the place's own region file: the outline (the place, the same-name same-box
  places above it in the chain, and such children of those), what the outline holds by kind, same-name places inside
  with another box (locality or larger, the widest five), the first place above the outline and any further up with
  its name. `renderSimilar` draws it in `#place-similar` under the heading, on the pilot city's page (`placeAround`)
  and the world place's (`renderWorld`); `crumbRefs` leaves the outline's own places out of the crumbs, on the
  no-count page too. A country has no block (its places are in many files).
- **The numbers come from place files, not children files as the proposal said.** The larger place's own number is
  in no children file the page reads; its parent's children file grows with the number of children (Moscow's 13.4 KB
  for 13, Île-de-France's 10.9 KB for 8, on the wire), a place file does not (Moscow 16.4 KB, its locality 15.2,
  Île-de-France 24.8; sc-data, v `c67a45d22773`). So `worldOpen(id)` reads `place/<id>` of each linked place: the
  file that place's page reads, so the link then opens from the cache. **Cost: one more request per page view, plus
  one per same-name place inside;** a linked place the world does not count gives a 404 line in the console and no
  number.
- **Run from Node, no browser** (the script's own functions over `docs/places`; the world day was running): Moscow the
  region "A region holding 12 counties and 1 locality.", smaller Moscow the locality, larger Russia; the locality:
  larger Moscow the region; Paris the locality: same outline the county and the local admin area, crumbs France ›
  Ile-de-France, larger Ile-de-France; Paris the county the same from its side; Los Angeles "A locality holding 1
  locality, 15 macrohoods, 48 neighbourhoods and 5 microhoods.", larger Los Angeles County; Toronto a county under
  Ontario, with no same-outline place; Germany no block. Shares: 77%, 9.0%, "under 0.1%".
- **Wording:** "Pilot cities" in the picker, the search's heads, the roll-up card, the Map tab's card and sentence, the
  footer; the chip reads "pilot".
- **The checks changed with it:** `check_world.py` had "its place file asked ... no other" for Thiergarten and Plauen;
  now the larger place's file is asked too (Plauen's for Thiergarten; Vogtlandkreis's for Plauen, which the fixture
  lacks: one 404). `check_site.py` gets Moscow, Paris and a country.
- **Not run:** both browser checks; nothing was looked at in a browser. `world-months-site` not merged in, so the two
  together are untested.
- **Known and left:** on a pilot city's page the sentence describes the Overture place, not the city's own outline
  (they differ by more than 1% for Bratislava, Halifax and Cape Breton); the share uses the world's number of that
  place, not the city's own.

## Similar places: the browser checks pass, and the block seen with the live numbers (2026-12-30, 17:11-17:35)

The same session, woken when the world day's task ended (published 17:10, 0 mismatches). Branch `similar-places` at
5ed9012b0.

- **Run from the worktree, one `python -m http.server` on 8793:** `tests/fixtures/places/check_site.py` 22 ok, exit 0;
  `tests/fixtures/world/check_world.py` 64 ok, exit 0, among them the eleven pages that read as with HEAD's `app.js`
  without world data. Both run again after the last change, same counts.
- **Seen in a browser with sc-data's numbers** (v of 12-30, the quests the app turns on by default; head only, at 1100
  and 390 px wide): Moscow the pilot city: smaller "Moscow locality 534,995 open, 81% of this place", larger "Russia
  country 21,590,631 open, this place is 3.1% of it"; the locality: larger "Moscow region 660,697 open, this place is
  81% of it"; Paris: same outline the county and the local admin area, larger "Ile-de-France region 1,825,503 open,
  this place is 9.1% of it", crumbs France › Ile-de-France; Los Angeles: larger "Los Angeles County 3,990,836 open,
  this place is 38% of it". No console error on any of the five. (The 77% and 9% of the afternoon were every quest
  type; these are the default ticks.)
- **Changed after looking:** a linked place whose name says its kind does not repeat it ("Los Angeles County county").
- **Found:** sc-data sends no `Access-Control-Allow-Origin` to `http://127.0.0.1`, so a local copy of the site reads
  no world numbers; for the screenshots the test browser fetched those files outside the page. The screenshots are in
  the session's scratchpad, not kept.
- **Still not done:** `world-months-site` and this branch together; the page below the head was not looked at beyond
  the checks; a narrow phone wraps the numbers onto a second line (read, not changed).

## Places that share one outline: measured, the merge decided, the kept member open (2026-12-30, 16:49-20:05)

Another session, opened from the phone ("Places that share one outline: how common, and how to eliminate the
duplicates ... Discussion only: propose and stop. No work beside the running loop."). Settled part:
[design/topics/places-that-share-one-outline-become-one-place.md](../design/topics/places-that-share-one-outline-become-one-place.md).
Nothing built; no code, config or `docs/` file changed.

- **Beside the loop:** RUNNING was there at 16:49 (since 14:45). The name layer was read then (two Python passes over
  `docs/places`, 7 s each). The outlines were read only after RUNNING was gone: `division_area_outlines.parquet`
  through DuckDB, 2 threads, 4 GB, 49 s, and once more for the exact-copy check. Two read-only agents surveyed the
  code (what a place costs the loop and the publish; what holds a place id); one of them said it had grepped one
  `docs/places` file and run greps from the repo root against its brief.
- **The name layer** (Overture 2026-11-18.0): 4,293 files, 88.0 MB, 1,021,719 places (217 countries, 53
  dependencies, 3,932 regions, 38,928 counties, 21,505 local admin areas, 558,123 localities, 47,459 macrohoods,
  325,911 neighbourhoods, 25,591 microhoods), 1,017,830 parent-child pairs.
- **Same box (4 decimals), parent and child:** 2,586 pairs; with a shared name (local or English, folded) 788, in 786
  groups of two and one of three (Paris). Same box, by subtype pair (all / shared name): county › locality 801 / 428,
  locality › neighbourhood 617 / 200, local admin › locality 346 / 14, locality › locality 333 / 23, county › local
  admin 153 / 3, macrohood › neighbourhood 81 / 21, locality › macrohood 71 / 42, neighbourhood › microhood 57 / 5,
  region › county 48 / 20, local admin › neighbourhood 27 / 12, region › locality 18 / 11. Shared name and box by
  country: jp 81, nl 78, ru 76, pl 74, hr 66, de 48, rs 47, ec 37, ni 35, ir 25, br 23, ca 17, ar 15, sk 15, es 12,
  fr 11. Boxes that nearly match (box overlap, shared name / other name): 0.999 or more 102 / 33, 0.99 280 / 133,
  0.95 183 / 234, 0.9 110 / 261, 0.8 245 / 825.
- **The real outlines** of the 4,992 pairs with a box overlap of 0.8 or more (one area a division, land first;
  overlap = intersection over union, planar): 1.0000 to four decimals 2,085 pairs (610 shared name), 0.999 or more
  2,118 (617), 0.99 or more 2,591 (951), 0.95 or more 3,091 (1,245). Of the 2,118: 850 equal byte for byte, 1,212
  more equal as shapes (`ST_Equals`, no area differs), so 2,062 exact copies; 56 differ by under 0.1% of the
  parent's area. Of the 473 between 0.99 and 0.999, the child reaches outside the parent in 430.
  - By subtype pair at 0.999 (all / shared name): county › locality 653 / 338, locality › neighbourhood 528 / 159,
    local admin › locality 295 / 12, locality › locality 251 / 11, county › local admin 134 / 3, macrohood ›
    neighbourhood 59 / 17, locality › macrohood 51 / 28, neighbourhood › microhood 49 / 4, region › county 43 / 20,
    local admin › neighbourhood 23 / 10, region › locality 15 / 10.
  - By country at 0.999 (all / shared name): at 276 / 0, ma 230 / 1, ru 200 / 71, ir 129 / 25, ca 89 / 16, ve 88 / 1,
    th 81 / 0, pl 78 / 73, jp 77 / 4, nl 77 / 75, dz 59 / 3, hr 59 / 57, de 53 / 25, rs 49 / 45, ar 46 / 14, ec 40 /
    34, ni 39 / 35, id 36 / 6, jo 33 / 0, br 27 / 18, cn 27 / 2, iq 26 / 1, es 22 / 12, us 21 / 7. 98 countries. At
    0.99 Japan is 454 / 304, 110 countries.
  - At 0.999: the parent has this child only in 2,017; the child has no children in 1,514, and the other 604 have
    6,775; a region or country is the parent in 63; one pair cites one OSM relation (Buenos Aires, r3082668); one
    child has no OSM source (Dire Dawa). Groups: 2,100 of two, 9 of three; chains of three are Paris, Córdoba
    (Departamento Capital › Córdoba › Córdoba), Buenos Aires and Damascus.
  - The box against the outline: of the 2,586 same-box pairs 2,115 overlap 0.999 or more; of the 788 with a shared
    name 617 do, 702 reach 0.99, 741 reach 0.95, 47 do not (Lengenbostel 0.54, Oerel 0.62, Laman Rimbunan 0.50).
  - Between 0.99 and 0.999: 84 pairs where both have an OSM source; 389 where a member has none (jp 377, cv 5, nz 3,
    bw 2, cf 1, et 1): the parent in 379, the child in 9, both in 1.
  - Pilot cities (the `counted` column): Paris, Budapest, Warszawa, Kraków (the locality, the lower) and Oslo (the
    county, the lower) at 1.0000; Vilnius 0.9903 (the locality, the lower); Saint John 0.9929 (the county, the upper).
- **From sc-data** (`latest.json` v `c67a45d22773`, date 12-29; a place's quests' last change points summed): Paris's
  three `place/` files are 36,614, 36,618 and 36,616 bytes and differ in `id` and `subtype` only, 615,139 open; the
  county's and the local admin area's `children/` files are 6,846 bytes each. Warszawa 818,688 both, Budapest
  622,679, Oslo 379,976, Comunidad de Madrid 2,291,653, District of Columbia and Washington 594,650, Distrito
  Federal and Plano Piloto 2,049,685, Buenos Aires 377,429 (all three), Nairobi 752,097, Leiden 119,208, Ишим
  26,652, El Hajeb 4,006, Gramatneusiedl 3,215, Arístides Bastidas and San Pablo 1,320. Vilnius: the municipality
  299,899, the locality 296,494. Saint John: the city 64,065, the parish 64,075. Japan's counties (Tomi, Kitakami,
  Takayama) and Botswana's Chobe county have no `place/` file.
- **The cost, from the code and the journals** (the agent's reading, its citations not rechecked here): a row
  carries one place-set number (`placesets.py`); `expand` on 12-05 turned 25.6 M (set, quest) rows into 139.2 M;
  969,503 `place/` and 93,515 `children/` files after the squares went; 47,000-60,000 files a day. The duplicates'
  own share of `expand` and of the polygon tests was not measured (the world's files are in `.scratch`).
- **Siblings, by box and name only:** 150 groups, 152 places over (co 17, br 16, us 10, de 9). Not checked against
  the outlines.
- **The options put:** A, read as one and remove nothing; B, merge in the name layer with the other ids leading to
  the kept place (recommended); C, B and out of the world's place set; D, a merge in the registry. Kept member:
  the outermost (recommended) or the finest. Pairs: identical with any name (recommended, 2,118), identical with a
  shared name (617), 0.99 with any name (2,591).
- **The owner's answers:**
  - How far: "Merge in name layer".
  - Which member, typed: "i thought we are looking for exact copies, not sort of the same. how can there be
    outermost?"
  - Which pairs: "Overlap 0.99, any name".
  - Recording: "Design topic + journal".
- **Then:** "outermost" was explained (the highest level of the chain, the outlines being exact copies), the
  exact-copy check was run (2,062), and the two questions were put again, the pairs with "exact copies only"
  recommended. Answers: which id, typed: "let's look at examples first"; which pairs: "Overlap 0.99".
- **The examples were shown** (the list above, each with what the highest and the lowest level give) and the
  question put a third time with four rules: highest counted (recommended), lowest counted, the locality if any
  else the highest, the highest's id under the locality's name. The owner did not answer it and asked instead:
  "Saint Johns Parish -- is it a catholic parish sneeking in as a place or something else?"
- **Saint Johns Parish, looked up:** OSM relation 19872688, version 5, 74 members, tags `boundary=administrative`,
  `admin_level=8`, `land_area=administrative`, `name`, `type=boundary` and nothing else; Overture makes it a
  locality (class and wikidata empty) under the City of Saint John (r9349818, `admin_level=6`, wikidata Q203403,
  Overture's county, the pilot). Both relations were last changed at 2025-12-30T21:55:51Z. So a civil boundary by
  its tags, not a church one; whether New Brunswick has a civil parish of that name was not checked.
- **Decided by the session, not asked:** the registry is not touched; nothing before the 01-01 cutover; the measure
  is run again on Overture 12-16.0.
- **Kept:** the six scripts and the two pair lists in `.scratch/one-outline/` (1.5 MB; `outline-pairs.tsv` has every
  pair with its overlap, OSM ids, children and `counted`).
- **Not done:** HANDOFF.md is 31.6 KB, over the read-first limit; other sessions write it today, so it was not
  split.

## Places that share one outline: the lowest counted member is kept; the doubtful ones listed (2026-12-30, 20:05-20:30)

The same session. Settled part: "Decided" 4 and "The doubtful lower members" in
[design/topics/places-that-share-one-outline-become-one-place.md](../design/topics/places-that-share-one-outline-become-one-place.md).

- **Told the owner** what Saint Johns Parish is by its tags (a bare civil boundary, the entry above) and that it is
  the clearest case against keeping the lowest member.
- **The owner, about 20:05, typed:** "i would choose lower for all except this one. let's find all other sus lower
  level candidate and dive in in another session on what they really are, please. but i choose automatic selection
  -- lower please."
- **Read as:** the rule is the lowest counted member, applied by the tool and not by hand; Saint Johns Parish is an
  exception (the City of Saint John is kept); the other doubtful lower members are to be found here and looked into
  in another session. That exceptions are a hand-kept list beside the generated one is the session's reading, not
  the owner's words.
- **Found** (`.scratch/one-outline/sus.py`, RUNNING not there; `division.parquet` for the 5,114 members' names,
  wikidata, name counts and OSM versions): of the 2,591 pairs at 0.99, the lower is kept in 2,201 where both are
  counted and in 379 where the upper is not counted; the upper in 11 where the lower is not counted. Of the 2,201:
  826 with no flag, 1,375 with one or more. Flags (pairs; the leading countries): `other-name` 696 (ir 101, ma 96, jp
  61, ve 59, at 53, jo 32, id 29, ru 26), `part-kind` 630 (at 275, de 52, rs 49, ni 39, id 28, ir 28, hr 16, ht 13),
  `longer-name` 357 (at 223, th 29, ru 21, iq 15, ir 11, ch 7), `no-wikidata` 263 (rs 47, ir 30, ec 17, hr 17, jo 13,
  de 11, iq 11, sk 11), `bare` 141 (ir 26, ca 20, hr 15, sk 11, de 10, ec 8), `has-siblings` 129 (at 25, id 21, ir 9,
  cn 7), `near-copy` 84 (ru 11, ir 8, br 5), `pilot-above` 1 (Saint John). The commonest sets: `other-name` alone
  429, `longer-name` + `part-kind` 204, `part-kind` alone 124, `other-name` + `part-kind` 87, `longer-name` alone 85,
  `other-name` + `no-wikidata` 56, `no-wikidata` + `part-kind` 51, `no-wikidata` + `part-kind` + `bare` 40.
- **What the flags mean** is in the topic's table. `other-name` is noisy: "Pachalik D'Aknoul باشوية أكنول" over
  "Aknoul ⴰⴽⵏⵓⵍ أكنول" lands there, because the test is one name inside the other.
- **Seen in the samples:** Austria's Katastralgemeinde X under X (wikidata on both, the lower at OSM version 2-4);
  Germany's Gemarkung Argestorf under Argestorf; городское поселение Узловая under Узловая; Circolo di Bellinzona
  under Bellinzona; Indonesia's RT 03 and RW 007 under a Dusun; Haiti's 1re Rang under Commune Cerca Carvajal;
  Edmundston the neighbourhood under Paroisse de Madawaska (0.9997); Yarmouth 33 under Acadia First Nation; Toledo
  under Provincia Saucarí.
- **The list:** `.scratch/one-outline/lower-kept.tsv`, 2,591 rows, most flags first, each with both members' ids,
  kinds, names, wikidata, OSM ids and versions, children, overlap, which is kept and the flags.
- **Another session** was started for the look into what they are (its brief: the topic's section and the list).

## Places that share one outline: what the doubtful lower members are; three steps before "the lowest" (2026-12-30, ended 20:25 by the machine's clock)

Another session ("The doubtful lower places: what they really are. Research and discussion only"). Settled part:
"Decided" 5 and "The doubtful lower members" in
[design/topics/places-that-share-one-outline-become-one-place.md](../design/topics/places-that-share-one-outline-become-one-place.md).
Nothing built; no code, config or `docs/` file changed.

- **Beside the loop:** RUNNING was not there. `division.parquet` was read once (DuckDB, 2 threads, 3 GB, 5 s) for
  the 4,753 members' class, `local_type` and names, matched by OSM id. Everything else read
  `.scratch/one-outline/lower-kept.tsv`. The OSM API was asked 7 times (six of 25 relations or fewer, one of two
  ways; a generic user agent), 128 objects.
- **By country and kind pair** (the 2,201 with two counted members): county › locality 669 (143 flagged), locality ›
  neighbourhood 537 (537), local admin › locality 306 (156), locality › locality 272 (194), county › local admin 137
  (121), macrohood › neighbourhood 68, locality › macrohood 58, neighbourhood › microhood 52, region › county 42.
  The largest classes: at locality › neighbourhood 273, ma local admin › locality 228, ru county › locality 144, th
  locality › locality 83, ca county › locality 77, nl 75, pl 63, jp locality › locality 61, ve 58, dz 56, ru
  locality › locality 53, ir county › local admin 52, rs 48, hr 47, ir local admin › locality 44, ec 40, ni 39, jo
  32, id 28, de 26 and 26, ve macrohood › neighbourhood 26, ir locality › neighbourhood 25. 166 classes of under five
  pairs hold 258.
- **The names again:** same 703, upper-longer 560, lower-longer 381, shared word 136, shared stem 30, spelling 24,
  shared run (scripts without spaces) 17, each holds the other 3, other 347. Of the old 696 `other-name`: 347 stay,
  136 share a word, 86 are upper-longer, 30 share a stem, 29 are the same, 25 lower-longer, 24 a spelling, 17 a run.
- **From OSM's tags:** Katastralgemeinde Breitenbrunn r21213660 `admin_level=10`, `designation=Katastralgemeinde`,
  `official_name=Breitenbrunn am Neusiedler See`, its own wikidata, version 2; Pachalik de Chichaoua r5176506 level 6
  with 8 tags over Chichaoua r2821119 level 8 with population and wikidata; городской округ Фрязино r974560 level 6
  over Фрязино r1165478, a `place=town` multipolygon; городское поселение Ачи-Су r8152202 level 8 under the
  `place=village` polygon r8152195; Thailand's tambon level 8 and its องค์การบริหารส่วนตำบล level 7, either above;
  多可郡 r900336 level 6 under 多可町 r900250 level 7 in Overture's order; Serbia r13798673 now "МЗ Бегеч"
  (`ref:RS:mesna_zajednica`) under the naselje r9273356; Croatia r14603159 now "Mjesni odbor Budenec"; Slovakia
  r4651056 level 11 under the obec r1791680; Gemarkung Argestorf r10647015 level 11; Venezuela r17575994 now
  "Parroquia Antonio José de Sucre", UD-124 r12538759 level 11 (source CVG, Alcaldía del Municipio Caroní);
  Indonesia RW.04 level 9; Haiti 1re Rang level 10 `ref:IHSI=0614-01`; Mexico "Terrenos del Lote" level 7 from an
  agrarian map; Circolo di Bellinzona r1689223 level 7 against the commune's 8; Харківська міська громада level 7;
  Tehran ناحیه ۶ `place=quarter`; Iran's village r19307766 a level-10 boundary of one version over the
  `place=village` way; Acadia First Nation r17543391 level 6 over Yarmouth 33 r17642508 with wikidata. Saint Johns
  Parish r19872688: unchanged, five tags.
- **The cascade tried** (`cascade.py`): only the upper has a class 520 (at 255, rs 48, ni 39, jp 29, ir 28, ru 27,
  de 18, hr 16), only the lower 793 (ru 170, ma 123, nl 75, pl 63, ca 61, hr 47, ve 43, jp 32, ec 31), both 14,
  neither 874. Then lower-longer 115 (th 29, iq 16, at 15, ir 10, ch 7), upper-longer 235 (ma 85, dz 39, th 38, de
  15); then a part under a locality 125 (id 27, de 18, ht 13, sk 12, pl 9); the rest 413 (ir 98, ve 37, jo 31, br
  24, ma 22), of which the same name 109. The rules alone: a neighbourhood kind under a locality or larger 630, in 39
  of them the lower has the plain name; lower-longer 381.
- **Numbers and codes** (`codes.py`, after steps 1 and 2, names that differ, 367): the lower is one in 112 (ir county
  › local admin 27, ve UD 24, id RW 21, ht 13, Tehran 9, ca reserves 8, ru 5), the upper in 26 (ir بخش مرکزی over a
  دهستان 11, Liberia's zones 4, Iraq's محلة 3, Buenos Aires's comunas 2), both in 14.
- **Put to the owner** in chat (the table of classes, the four steps, the hand list) and asked:
  - Which member: "Three rules, then lowest (Recommended)", against the plain name only (381), no neighbourhood for
    a locality (630) and the lowest everywhere.
  - The leftovers: "Hand list by name pattern (Recommended)", against Saint John only and a digit rule.
- **Checked after:** the seven pilot pairs under the steps: Paris, Budapest, Warszawa, Kraków, Vilnius kept by step
  1, Oslo by step 4, Saint John left to the hand list.
- **Kept** in `.scratch/one-outline/`: `classes.py`, `attrs.py`, `names.py`, `cascade.py`, `codes.py`, `osmtags.py`,
  `osmtags.json`, `lower-classes.tsv` (the 2,201 pairs with the name relation and both members' class and type).
- **Not done:** the hand list's patterns are not written out; how Overture fills `class` was not looked up;
  HANDOFF.md is over the read-first limit and other sessions write it today, so it was not split.

## Similar places: simplified to the same-name places above or inside (2026-12-30, 20:30-20:45)

The session "Similar cities display", after the owner had seen the afternoon's screenshots.

- **Owner, about 20:30:** "this is overcomplicated, i just want *similar* places -- quest count is just noise. larger
  place that has wildly different size is noise. also please not in other session we dicede to hide 99% similar
  things". The other session's decision: "Places that share one outline become one place" (merge in the name layer
  from an overlap of 0.99; its topic says the first build's reading-as-one was not taken).
- **Taken out of branch `similar-places`:** the numbers and shares with `worldOpen` and its extra place files, the
  next larger place, the outline's sentence, the "Same outline" row, `crumbRefs`. `check_world.py` is main's file
  again.
- **Left (0f8c4b656):** `similarPlaces(ref)`, one pass over the place's region file: the same name, above or inside
  in the hierarchy, not the same box; `renderSimilar` writes one line, "Similar places" and each as a link with its
  kind and "larger" or "smaller"; hidden when the list is empty.
- **Measured over `docs/places`, 1,027,041 rows** (a script in the scratchpad), same-name pairs that are not
  same-box, by three rules: boxes meet 35,564 places get a list (neighbourhood and neighbourhood 8,706, locality
  and locality 8,690, county and locality 5,477); one box holds the other 23,859; one is above the other in the
  hierarchy 19,687 (county and locality 4,677, locality and neighbourhood 1,917, local admin area and locality
  1,528, locality and locality 1,052). By the hierarchy the list has one place for 18,469, two for 1,137, three to
  five for 88, six or more for 11. Same-name same-box pairs, not listed: 1,102. The hierarchy was taken: the extra
  places of the box rules are namesakes next door.
- **Run in the gap (no project task running, 20:34):** `check_site.py` exit 0, 20 ok (Moscow "Similar places / Moscow
  locality, smaller"; Paris and Toronto no list); `check_world.py` exit 0, 61 ok. Seen with sc-data's files: Moscow
  the pilot city lists the locality, the locality lists "Moscow region, larger", Paris, Paris the county and Los
  Angeles list nothing, no console error.
- **Decided by the session, not asked:** the sentence about the outline went with the rest, though the afternoon's
  answer had chosen it; the hierarchy over boxes; "larger" and "smaller" stay as the one word beside the kind.
- **Seen, left as it is:** Paris's crumbs read "France › Ile-de-France › Paris › Paris" again, as on the live site,
  until the name layer merges the three.

## The pilot cities' mark: one chip, the place's own kind (2026-12-30, 20:50-21:20)

The session "Similar cities display". Settled part: "Decided" 4 in
[design/topics/the-pilot-cities-go-their-names-point-at-overture-places.md](../design/topics/the-pilot-cities-go-their-names-point-at-overture-places.md).

- **Owner, about 20:50:** "ok this looks good. how do pilot plaves loook? maybe we can have consistant thing to show
  it/" (the first part on the simplified similar places).
- **Looked at on the branch, phone width, sc-data's numbers:** a pilot city's own head read "Toronto city", no mark;
  the place search "Toronto [pilot] county"; the "Inside Ontario" grid "Barrie [pilot]"; the table "Places inside
  Ontario by open quests" "Toronto county", no mark; the similar places "Moscow region, larger", no mark; the picker
  a list headed "Pilot cities"; the Map tab's card and the footer a heading and a sentence.
- **Put:** the chip everywhere with the place's kind in the head (recommended); the chip everywhere and "city" kept;
  no chip anywhere; leave it. **Answer: "Chip everywhere, real kind".**
- **Built (f7b1467d2):** `pilotChip(ref)`, a place that `cities.json` gives as a city's `place` (146 of the 147;
  london-gb has none), used by the search, the grid, the children table, the similar places and the head of a page
  without numbers; `#place-pilot` in the head of a city's page, hidden on a part's and a world place's; the head's
  kind from the name layer once `placeAround` has the place, kept per city so a tick does not blank it.
- **Run in the gap:** `check_site.py` exit 0, 24 ok (heads: Toronto chip and "county", Moscow "region", Paris
  "locality", Annex no chip and "neighbourhood"); `check_world.py` exit 0, 61 ok. Seen: Moscow "[pilot] region" with
  its similar line; the Moscow locality's line "Moscow [pilot] region, larger"; Ontario's table with the chip on
  Toronto, Ottawa, London and Hamilton; London (GB) "[pilot] city".
- **Not looked at:** the head of a place without numbers that is a pilot city (the two files out of step); a wide
  screen after the chip.
