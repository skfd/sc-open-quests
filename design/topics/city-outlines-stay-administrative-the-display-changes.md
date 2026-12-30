## City outlines stay administrative; the display changes (2026-12-30; owner: "Keep outlines, fix display")

**Status: decided; the first display fix, similar places, is designed and being built (12-30), nothing live.** The display work is one line in [BACKLOG.md](../../BACKLOG.md), "Borders: the display
fixes". The story and the questions as put:
[journal/2026-12-30-regions-and-borders.md](../../journal/2026-12-30-regions-and-borders.md).

**The question** (owner, 12-30: "Moscow is too large"): are administrative outlines the right measure of a city? A
reader sees a Moscow that runs deep into the countryside, a Paris a tenth of its agglomeration, and American cities
with holes in them.

### Three cases, as published

Counts are every quest type on 2026-12-29 (`sc-data`, Overture 2026-11-18.0), so larger than the site's default view.

- **Moscow.** The city with history is r102269, admin level 4, 2,563 km², with New Moscow, chosen on purpose
  ("The first European cities", Relations). In the name layer (`docs/places/ru/67c87a4fe08e.json`) it is the region,
  with 12 okrugs as counties. Directly under it is a second place, the locality "Москва" (`56283bb4c5d4`), which holds
  115 districts; its box (37.29-37.97 E, 55.52-55.96 N) reaches neither Zelenograd nor the two New Moscow okrugs, so
  it reads as the city before 2012 (the box was read, not the outline). Federal city 1,665,875 open; the locality
  1,286,386 (77%); Novomoskovsky and Troitsky okrugs together 336,962 (20%); Zelenograd 33,095. The locality is a
  world place: daily counts since 11-01, no months yet, not in Compare, not on the Map. No place stands for the ring
  road, and administrative data cannot give one.
- **Paris.** The city is r7444, admin level 8, 105 km²: the commune. In `docs/places/fr/79bd11473275.json` the chain
  is Île-de-France › Paris (county) › Paris (local admin area) › Paris (locality, the counted city), three places with
  one outline. Between the eight départements and the region there is nothing: no "Métropole du Grand Paris" under any
  spelling. Paris 615,143; Paris with Hauts-de-Seine, Seine-Saint-Denis and Val-de-Marne 2,503,978; Île-de-France
  6,870,966. Paris is 9% of its region.
- **Los Angeles** (the case for holes). In `docs/places/us/3db7d077ca44.json` it is a locality under Los Angeles County;
  Beverly Hills, West Hollywood, Santa Monica, Culver City and San Fernando are its siblings, and East Los Angeles is
  a macrohood under the county. Los Angeles 3,881,176; the five enclaves 280,632; the county 10,585,777. The holes are
  real borders. No US city is among the 147.

### What the site does with them (12-30)

- The picker lists "Cities with history, by country" first and its search matches only the 147; every other place is
  behind a last row. The Places search covers country and region names only until a country is chosen. A village is
  four steps away, so the million places that are counted read as not being there.
- Compare lists only the 147 and ranks by open per km² of land or per 1,000 people, so the outline decides the rank:
  New Moscow's fields thin Moscow's density.
- The Map tab draws only the 147 (its rebuild as a navigation tool is decided: "The Map tab: a navigation tool").

### Three complaints in one

1. The city shown is not the city meant: one outline per city was picked by hand and carries the bare name.
2. Comparing by these outlines is unfair: a rate per km² or per person follows the outline, and no outline cures that.
3. Places outside big cities look uncounted: they are counted and hard to find.

No one border rule answers all three. 1 and 3 are display; 2 belongs to Compare's measure, not to borders.

### Decided (owner, 2026-12-30, about 16:00)

1. **The outlines stay.** Countries are StreetComplete's, everything below is an Overture division with an OSM source,
   and the 147 cities keep their OSM relations. No outline is swapped and none is drawn by hand: a choice per city is
   147 judgements, the thing the borders rule was made to avoid. (Later the same day: after the backfill the 147 go
   and their names point at Overture places, "The pilot cities go".)
2. **Moscow stays the federal city with New Moscow.** Its page is to say what the outline is and link the smaller
   Moscow, which gets its months from the world's backfill as every world place does.
3. **No agglomeration layer.** Counties, départements and regions stand in; a reader who wants Paris with its inner
   ring adds rows.
4. **The January backfill runs as planned.** Nothing is added to the place set for it.

### The display fixes (a direction, not a design)

- **Similar places on a place's page, first** (owner, 12-30 about 16:10: "i like your idea for showing similar
  locations ... this will help find specific moscow and paris they are looking for"). A city's page says what its
  outline is (kind, area, what it takes in) and links the smaller and the larger place the name layer already has:
  from Moscow the federal city to the locality inside it; from Paris to its neighbouring départements and
  Île-de-France. Places that share one outline (Paris the county, the local admin area and the locality) read as one.
  Its first version is designed, below.
- One search over every place, with no country to choose first; the picker stops putting the 147 first.
- Compare takes countries and regions (states of a large country, country against country: both are counted today),
  and any place once the backfill has given each one months back to 2017. The 147 stay as a ready list.

### Similar places, the first version (designed 2026-12-30 about 16:45; branch `similar-places`, not live)

The owner's four answers: the block sits **under the heading**; **no nearby list yet**; the outline's sentence is
**generated now, km² and the local type later**; **build now, live after 01-01**.

What the name layer answers by itself (`docs/places`, 12-30, no new data):

| page | same name, smaller | same outline | larger | siblings whose box meets |
|---|---|---|---|---|
| Moscow, the federal city | Moscow the locality, a direct child | none | Russia | none (it is the region) |
| Paris, the pilot city | none | the local admin area and the county, equal boxes | Île-de-France | 5 of 7: the 3 that touch, and Seine-et-Marne and Yvelines |
| Los Angeles | none | none | Los Angeles County | 67 of 114 |

- **One block, keyed by the name layer's place,** on the pilot city's page and on a world place's page alike, in the
  head above the tiles. It outlives the pilot cities. London (GB) has no Overture place and gets none.
- **One outline.** Places next to each other in the chain with the same name (local or English, folded) and the same
  box count as one: the crumbs name it once, and the block says what else it is filed as. No address is redirected;
  every id keeps its page.
- **Smaller:** places inside with the same name and another box, locality or larger, 5 at most.
- **Larger:** the first place above the group, and this place's share of it.
- **Numbers:** open quests of the ticked quests on the newest day, from the `children/` files the page reads
  already. Names first, numbers when they arrive; none when the world's host does not answer.
- **The outline's sentence** is generated from the kind and what the place holds ("A region holding 12 counties and 1
  locality"). No hand-written note per city.
- **With it** the wording "Pilot cities" for "Cities with history".
- **Not in it, each a data change:** km² and Overture's `local_type` ("federal city", "département") as two columns
  from `tools/places.py` at a name layer rebuild; true neighbours, which need the outlines (the layer has boxes, and
  `places.py` reads no geometry). A nearby list from boxes was weighed and not taken for now: it names five
  départements for Paris where three touch, and 67 places for Los Angeles.
- **Going live:** site files only, and a change under `docs/` deploys by itself, so the branch merges after the
  01-01 cutover's first clean day. `world-months-site` changes `docs/app.js` too: the second to merge rebases.

### Weighed and not taken

- **Swapping a city's outline.** 118 months recounted per city on the paused city pipeline; the series behind
  `?city=` and the widgets changes; Paris has no outline to swap to.
- **Circles around a centre, one radius everywhere.** Equal areas compare without a divisor, but the radius is a
  judgement and the centres a new list.
- **An urban-area dataset** (for example the EU's GHSL urban centres): one global rule for built-up land; not OSM,
  blocky outlines, another source to keep.
- **OSM community regions** (osm-community-index): uneven, many local groups in Germany and only the country
  elsewhere.
- **A percentage done.** Not computable today: the engine counts open quests, not answered ones. Change over four
  weeks is in the children files already; solved quests from changesets are a README non-goal for now.

Any layer added later is a second place source beside Overture in the world loop, and starts with daily counts only:
a month of the backfill is summed by the places of its day and its work deleted ("The world's monthly backfill", steps
4-5; read in the topic, not checked in the code).

### Not known

The smaller Moscow's real outline; whether months for a late layer need the engines again; the licence of each outside
source; why the Métropole du Grand Paris is absent (taken to be: an inter-communal body, not an administrative
boundary in OSM).
