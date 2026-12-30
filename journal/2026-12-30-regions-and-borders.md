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
