## The pilot cities go: their names point at Overture places (2026-12-30; owner: "we want cosistance, let's get rid of them")

**Status: decided, nothing built, nothing designed.** It follows the world's monthly backfill (release 2): until every
place has its months, the 147 are the only places with history. The story and the measurements:
[journal/2026-12-30-regions-and-borders.md](../../journal/2026-12-30-regions-and-borders.md), second part.

**The question** (owner, 12-30): the pilot cities have complete history; what else do they carry that other places do
not, how does it go away once the backfill is complete, and what can be made normal early?

### What a pilot city carries that a world place does not

| what | where | a world place has |
|---|---|---|
| its own outline: one OSM relation picked by hand (admin level 4 to 10), fetched once, kept as a file | `config/cities.json`, `data/boundaries/` | Overture's division, new each month |
| a hand-written English name, other names (`aka`, 14 cities), an id (`lisboa`, `london-gb`) | `config/cities.json` | OSM's name, Overture's `en` |
| population and land area (102 with a named source) | `config/cities.json` | nothing (owner, 11-10) |
| months 2017-01 to 2026-10 of its own run: 12:00Z, the SC versions of the time with their breaks | `docs/data/history/`, ended 11-25 | the backfill's months: 00:00Z, one SC version |
| typed country codes, one time zone per region (Istanbul on Europe/Moscow) | `config/cities.json`, `config/regions.json` | both from a quest's position |
| a quest table per city (`status` by city id) | `docs/data/quests.json` | `enabledInCountries` and the place's country |
| addresses `?city=<id>` and `&part=`; a `?place=` link to its Overture place is rewritten to them | `docs/app.js` `countedAs` | `?place=<id>&in=` |
| files of its own: `city/`, `city-parts/`, `cities.json`, `city-trends.json`, `city-quests.json`; `history/`, `trends.json`, `compare/`, `coverage.json`, `parts/` | sc-data, `docs/data/` | `place/`, `children/` |
| a parts registry, outlines cut from OSM (81 cities: Canada and Germany, none of the 32 European) | `config/parts/` | the name layer's children |
| the first place on the site: picker, search, the "history" chip, Compare, Map, the home city, the widgets | `docs/app.js` | the picker's last row |
| a job as the check: the daily gate's 32 European cities, the backfill check's eight | `world_gate.py`, `world_months.py` | none |

The backfill takes none of this away. It ends the one reason for it, and adds a second month series for each city.

### The twin, measured (every quest type, 2026-12-29)

A pilot city is also an ordinary Overture place (`docs/data/cities.json` `place`), counted and published, whose own
page is never shown. `city/<id>.json` against `place/<its place>.json`, last change point of every quest summed:

- 146 of 147 have a twin; **132 give the same number, 140 are within 0.1%, 143 within 1%**.
- Beyond 1%: Bratislava −13.25% (283,272 against 245,734), Halifax −2.42%, Cape Breton −2.18%. Istanbul −0.98%.
- London (GB) has none: Greater London (r175342) is no Overture division.
- The twins are 86 localities, 50 counties, 9 regions, 1 local admin area.

### Decided (owner, 2026-12-30, about 16:20)

1. **The pilot cities go; consistency wins.** "the names can point at normal overture places": a city's name and its
   `?city=` address lead to its Overture place, and the place's page is the only page. No own outline, no own files,
   no kind of its own. This is stronger than what was proposed (a place with extras).
2. **Their months are the backfill's,** as every place's: one SC version, 00:00Z. The old city months leave the page.
3. **Until then the site calls them "Pilot cities",** not "Cities with history"; the wording changes with the display
   fixes (BACKLOG.md, "Borders: the display fixes"), not on its own.
4. **One mark until then: the "pilot" chip, and the place's own kind** (owner, 12-30 about 21:00: "Chip everywhere,
   real kind"; built on branch `similar-places`, not live). Wherever a place is named beside its kind, a pilot city
   carries the same chip after its name: the head of its own page, the place search, the "Inside" grid, the table of
   a place's children by open quests, the similar places. Its head says what its place is in the name layer (Toronto
   a county, Moscow a region, Paris a locality), not "city"; "city" stays for London (GB), which has no place. The
   picker, the Map tab's card and the footer name them in a heading and have no chip. A pilot city here is a place
   `cities.json` gives as a city's `place`.

This replaces, for the time after the backfill, "the 147 cities keep their OSM relations" in "City outlines stay
administrative": the outlines stay administrative, and they are Overture's.

### What follows, and what is open

- **Numbers move where the outlines differ:** Bratislava by about 13%, Halifax and Cape Breton by about 2%, Istanbul by
  about 1%; 140 cities by 0.1% or less.
- **Open: London (GB).** Its name has no Overture place to point at.
- **Open: Compare.** Population and land area go with the cities, so "per km²" and "per 1,000 people" have nothing to
  divide by (BACKLOG.md, "Normalizing the compare view").
- **Open: the parts** of 81 cities (`?city=X&part=`), which are Overture places too and become plain places; and the
  widgets, which read `cities.json`, `quests.json` and `parts/` (their own repository).
- **Taken to stay, not asked:** the cities' own outlines as the gate's and the backfill's check. That is a private
  check, not a published kind.
- **Not before the backfill:** `config/cities.json`, `quests.json`, the outlines and the addresses are read by the
  01-01 cutover and the backfill's `init`.
- **Not read:** branch `world-months-site`, so which months it shows for a city today is not known.
