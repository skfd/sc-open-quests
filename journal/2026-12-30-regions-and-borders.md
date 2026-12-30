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
