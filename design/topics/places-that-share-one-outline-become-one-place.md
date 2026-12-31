## Places that share one outline become one place (2026-12-30; owner: "Merge in name layer")

**Status: decided in part, nothing built, nothing designed.** Decided: such places merge in the name layer, and a
parent and child count as one from an outline overlap of 0.99, whatever their names. **Open: which member keeps its
id and name** (asked three times, not answered; HANDOFF, "Waiting on the owner"). The measurements and the questions
as put: [journal/2026-12-30-regions-and-borders.md](../../journal/2026-12-30-regions-and-borders.md), "Places that
share one outline".

**The question** (owner, 12-30): Paris is three places with identical boxes, the county `99ecf79bc586`, the local
admin area `3209380731c6` and the locality `b91d1af6b019`, each with its own id and count. How common is that, what
does it cost, and how do the duplicates go?

### What they are (Overture 2026-11-18.0)

Of 1,017,830 parent-child pairs in `docs/places`, by the real outlines (`division_area_outlines.parquet`, overlap =
intersection over union):

| parent and child | pairs | same name | other name |
|---|---|---|---|
| same box, 4 decimals | 2,586 | 788 | 1,798 |
| exact copies (the same shape, no area differs) | 2,062 | | |
| overlap 0.999 or more | 2,118 | 617 | 1,501 |
| overlap 0.99 or more | 2,591 | 951 | 1,640 |
| overlap 0.95 or more | 3,091 | 1,245 | 1,846 |

- About 0.2% of the places, in 98 countries (0.999) or 110 (0.99). Mostly county › locality, locality ›
  neighbourhood, local admin area › locality.
- **Two administrative levels with one territory, not mapping errors.** In 2,017 of the 2,118 the parent has no
  other child; one pair cites one OSM relation twice (Buenos Aires); every other pair is two OSM objects. The 16 of
  `config/dropped-places.json` were the other kind, two objects for one neighbourhood.
- **Most have different names:** Katastralgemeinde Gramatneusiedl under Gramatneusiedl (Austria 276), Pachalik d'El
  Hajeb over El Hajeb (Morocco 230), городской округ Ишим over Ишим, District of Columbia over Washington.
- **Between 0.99 and 0.999 (473 pairs) most are one counted place and one that is not:** 389 have a member with no
  OSM source, which the world does not count. Japan's 377 are an uncounted county over a counted locality. 84 pairs
  have two counts that differ (Vilnius 299,899 and 296,494; Saint John 64,065 and 64,075).
- **The box is a fair test and the name is not:** equal boxes find 2,115 of the 2,118; 47 of the 788 same-name
  same-box pairs overlap under 0.95.
- Pilot cities in such a pair: Paris, Budapest, Warszawa, Kraków, Oslo (the pilot is the lower place, exact copies),
  Vilnius (the lower, 0.990), Saint John (the upper, 0.993).

### What one costs

Almost nothing, so cost is not the reason. A quest row is stored once with one place-set number, and identical
outlines add no sets (`tools/stream/placesets.py`). Each extra place costs a polygon test per element, an outline in
the parts cache, a member in the count's `expand`, its own `place/` file and a row in its parent's `children/` file.
Paris: three `place/` files of 36.6 KB, equal but for `id` and `subtype`. World-wide about 2,100 of 969,503 `place/`
files and up to 2,017 of 93,515 `children/` files; cents a month, a cent a backfill round. The reason is the reader:
three pages, three search hits, a children table of one row that leads to the same numbers.

### Decided (owner, 2026-12-30, between 17:20 and 19:55)

1. **They merge in the name layer** ("Merge in name layer"). `docs/places` keeps one row for a group; the other
   members' ids lead to it. The world keeps counting every member, so the loop does not change and a group whose
   outlines part at a later release gets its place back. Not taken: reading them as one and removing nothing (what
   `similar-places` does), also taking them out of the world's place set, a new state in the registry.
2. **A parent and child are one place from an overlap of 0.99, whatever the names** ("Overlap 0.99", asked twice;
   the second time against "exact copies only", 2,062 pairs). 2,591 pairs on 11-18.0. Where both are counted and the
   counts differ (84 pairs), the kept member's number is the one shown.
3. **Recorded as this topic and the journal** ("Design topic + journal").

### Open: which member is kept

The owner, to "the outermost": "i thought we are looking for exact copies, not sort of the same. how can there be
outermost?" (the word meant the highest level of the chain, not a larger area), then "let's look at examples first".
The examples were shown; the question was not answered. Whatever the rule, it is among the **counted** members:
Japan's counties have no count.

| rule | Paris | others | costs |
|---|---|---|---|
| highest counted (recommended) | the county `99ecf79bc586` | District of Columbia, городской округ Ишим, Gramatneusiedl, City of Saint John | 6 pilot twins repoint (equal numbers but Vilnius); the page says "county" |
| lowest counted | the locality `b91d1af6b019` | Washington, Ишим, Katastralgemeinde Gramatneusiedl, Saint Johns Parish | the survivor moves up a level; 63 groups (at 0.999) have a region or country on top, whose id is a file name and an `in=` |
| the locality if any, else the highest | the locality | Washington, Ишим, Gramatneusiedl, Plano Piloto for Distrito Federal | the same 63 |
| highest id, the locality's name | the county's id, "Paris" | "Washington" among the states | a name that is not the id's own |

For the highest: nothing above the group moves, the place stays among siblings of its kind, and it is the rule the
dropped twins used ("the other is the parent"). Every member's name stays searchable under any rule.

### What it runs into (read in the code, 12-30)

- **`config/dropped-places.json` cannot carry it:** a left-out place may not be anybody's parent (`places.py`
  `leave_out` stops the build), and 604 of the lower places have children, 6,775 in all; its test wants every kept
  place to be a pilot city's part. `config/small-squares.json` is the nearer precedent: generated from the outlines
  at each release, not reviewed by hand.
- **Left out is not uncounted:** the world's place set (`world_cells.py places`) reads neither list. A left-out
  place's `place/` file stops being built and stays frozen in the bucket (`keep_gone`); deleting about 2,100 is
  over `MAX_DELETE` 2,000.
- **The registry's `ended` means gone from Overture.** `overture_release.py apply` wants the live ids to be exactly
  the release's places, and `propose` would revive a merged place each month. So the registry is not touched: every
  member stays live.
- **No address is redirected today.** `?place=` is looked up in the one file `in=` names (`resolvePlace`), a missing
  id reads "cannot find"; the share-preview Worker would still show a frozen file's last number as current.
- **`match_cities` matches a pilot by its OSM relation, "the finest wins".** With the upper member kept it must
  take any member's relation; `docs/data/cities.json`'s `place` follows the `counted` column.

### What building it takes (a sketch, not a design)

A generated list of groups (a tool at each release: candidate pairs by box from the divisions, 7 s; their outlines
compared, 49 s on 4,992 pairs); `places.py` writing one row per group that names the other members (id, name, kind),
with their children under it and `counted` on it; the page and the Worker opening the kept place for any member's
id; search finding it by any member's name; the hidden members' bucket files deleted or left.

### When

Not before the 01-01 cutover. The name layer is rebuilt at the switch to Overture 2026-12-16.0, so the measure is run
again on it. The site must know the other members' ids before the layer carries them. The backfill may start with
the duplicates in: its plan is fixed at `init`, and they are about 2,100 of 970,000 writes a round.

### What it means for `similar-places`

That branch (built 12-30, live after 01-01) reads neighbours in the chain with the same name and the same box as one
outline and redirects nothing. It can go live as it is. Once the layer merges, a merged group no longer appears to
its rule, and "also filed as" comes from the row.

### Not known

Siblings with one outline (150 groups by box and name, not checked against the outlines); places with one outline
that are not parent and child; the duplicates' share of `expand` and of the polygon tests (needs the world's files);
whether a place that comes back gets its whole series (the publisher builds from each day's counts: read, not
tested); how the 0.99 set moves between releases (Saint Johns Parish, OSM r19872688, a bare `admin_level=8`
boundary, was last edited in the same second as the city's relation).
