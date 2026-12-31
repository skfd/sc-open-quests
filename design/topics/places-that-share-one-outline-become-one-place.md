## Places that share one outline become one place (2026-12-30; owner: "Merge in name layer")

**Status: decided, nothing built, nothing designed.** Such places merge in the name layer; a parent and child count
as one from an outline overlap of 0.99, whatever their names. **Which member keeps its id and name is a rule in four
steps** (the settlement, the plain name, no neighbourhood for a locality, otherwise the lowest counted member), with
a short hand-kept list for what the steps miss ("Decided" 5 and "The doubtful lower members", below). The
measurements and the questions as put:
[journal/2026-12-30-regions-and-borders.md](../../journal/2026-12-30-regions-and-borders.md), "Places that share one
outline".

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
4. **The lowest counted member is kept, by rule** (about 20:05, after the examples and the look at Saint Johns
   Parish: "i would choose lower for all except this one. let's find all other sus lower level candidate and dive in
   in another session on what they really are, please. but i choose automatic selection -- lower please."). Paris is
   the locality `b91d1af6b019`, Washington stands for the District of Columbia, Ишим for городской округ Ишим. Chosen
   against the recommendation, the highest counted.
   - **Among the counted members:** a member with no OSM source has no count. On 11-18.0 the rule keeps the lower
     place in 2,580 of the 2,591 pairs (in 379 of them, Japan's 377, the upper is not counted at all) and the upper
     in 11, where the lower is not counted.
   - **The exception so far: Saint Johns Parish** (`0e4e2c4831cd`, OSM r19872688) gives way to the City of Saint John
     (`67fba3d91425`), the pilot. Exceptions are a short hand-kept list beside the generated one.
   - **The pilot cities' twins all stay** with the rule and that exception: Paris, Budapest, Warszawa, Kraków, Oslo
     and Vilnius are the lower member, Saint John the upper.
   - **The kept place moves up a level** in every group, into its upper member's place among that one's siblings.
     63 groups (at 0.999) have a region or country on top, whose id is a file name and an `in=` value (Budapest,
     District of Columbia, Distrito Federal): they need their own answer when this is designed.
5. **Three steps come before "the lowest", and a hand list after** (the later session of 12-30, after the look at
   what the lower members are: "Three rules, then lowest" and "Hand list by name pattern"). Among the counted
   members of a pair, in this order:
   1. **The settlement is kept:** if Overture gives a `class` (city, town, village, hamlet) to one member only, that
      one.
   2. **The plain name is kept:** if one member's name contains the other's, the shorter.
   3. **A neighbourhood, macrohood or microhood does not stand for a locality or larger:** the upper.
   4. **Otherwise the lowest counted member** (4 above).
   - On 11-18.0, of the 2,201 pairs with two counted members: the upper is kept in 760 (520 by step 1, 115 by step
     2, 125 by step 3) and the lower in 1,441 (793, 235, and 413 by step 4).
   - **The hand list** is by name pattern and single pair, beside the generated list, looked at again at each
     release: about 75 pairs where a numbered or generic lower is not caught (Iran's "Central District" 27,
     Venezuela's UD codes 26, Tehran's ناحیه 9, Russia's quarters of a housing estate about 5, 5 Thai city
     municipalities, Saint Johns Parish) and 7 that step 3 turns the wrong way because the upper is the number
     (Liberia's Zone 5, Buenos Aires's Comuna 14, one in Iraq). Not taken: a rule "a name with a number loses", which
     also turns Canada's reserves (Yarmouth 33).
   - The pilot cities' twins stay as in 4 (checked on the list): Paris, Budapest, Warszawa, Kraków and Vilnius are
     kept by step 1, Oslo by step 4, and Saint John is on the hand list.

### The rules weighed

The owner, to "the outermost": "i thought we are looking for exact copies, not sort of the same. how can there be
outermost?" (the word meant the highest level of the chain, not a larger area), then "let's look at examples first".

| rule | Paris | others | costs |
|---|---|---|---|
| highest counted (recommended, not taken) | the county `99ecf79bc586` | District of Columbia, городской округ Ишим, Gramatneusiedl, City of Saint John | 6 pilot twins repoint (equal numbers but Vilnius); the page says "county" |
| **lowest counted (taken)** | the locality `b91d1af6b019` | Washington, Ишим, Katastralgemeinde Gramatneusiedl, Saint Johns Parish | the kept place moves up a level; the 63 groups under a region or country |
| the locality if any, else the highest | the locality | Washington, Ишим, Gramatneusiedl, Plano Piloto for Distrito Federal | the same 63 |
| highest id, the locality's name | the county's id, "Paris" | "Washington" among the states | a name that is not the id's own |

Every member's name stays searchable under any rule.

### The doubtful lower members (looked at 12-30; owner: "dive in in another session on what they really are")

With the lower kept, a lower member that is not what a reader means takes the upper one's place. Saint Johns Parish
is the pattern: an OSM boundary with five tags and no wikidata under a city that has both. Flags from Overture's own
attributes, on the 2,201 pairs where both members are counted (`.scratch/one-outline/sus.py`, list
`.scratch/one-outline/lower-kept.tsv`, most flags first): 826 carry none, 1,375 one or more.

| flag | pairs | what it says | mostly |
|---|---|---|---|
| `part-kind` | 630 | a neighbourhood, macrohood or microhood would stand for a locality or larger | Austria 275, Germany 52, Serbia 49, Nicaragua 39 |
| `longer-name` | 357 | the lower's name is the upper's with more words: Katastralgemeinde X, городское поселение Узловая, Circolo di Bellinzona | Austria 223, Thailand 29, Russia 21 |
| `other-name` | 696 | the two names share nothing (noisy: names in several scripts land here too) | Iran 101, Morocco 96, Japan 61, Venezuela 59 |
| `no-wikidata` | 263 | the upper has a wikidata id, the lower none | Serbia 47, Iran 30 |
| `bare` | 141 | no wikidata, one name, five OSM versions or fewer, and the upper has more | Iran 26, Canada 20, Croatia 15 |
| `has-siblings` | 129 | the upper has other children too, so the lower is one part that happens to fill it | Austria 25, Indonesia 21 |
| `near-copy` | 84 | overlap under 0.999 with two counts | Russia 11, Iran 8 |
| `pilot-above` | 1 | the upper is a pilot city | Saint John |

The largest class is one thing: 204 pairs are `longer-name` and `part-kind` together, nearly all Austria's
Katastralgemeinden (cadastral communities) under their municipality.

**What they are** (the later session of 12-30; by class, from Overture's `class` and `local_type` and the tags of 128
OSM objects; lists and scripts in `.scratch/one-outline/`: `lower-classes.tsv`, `names.py`, `cascade.py`,
`codes.py`, `osmtags.json`). The reader means the settlement, or failing that the plain name, at whichever level it
sits; "the lowest" is right for about two thirds of the pairs and wrong for cadastral and committee units.

- **`other-name` tightened: 696 to 347.** Every name Overture has for each member, accents and Arabic letter
  variants folded, then one name in the other, a shared word or stem, a spelling slip. Of the 2,201: same name 703,
  the upper is the lower with a title 560, the lower is the upper with a title 381, a shared word, stem or spelling
  210, nothing shared 347.

| class | pairs | the lower is | a reader means |
|---|---|---|---|
| Austria, Katastralgemeinde X under X | 277 | a land-register unit (`admin_level=10`, `designation=Katastralgemeinde`), the municipality's only one | the upper |
| Serbia МЗ X, Croatia Mjesni odbor X, Slovakia level 11, Germany Gemarkung or Ortsteil, under the village | about 100 | a local committee's or cadastral area of a village with one part; wikidata and population are on the upper | the upper |
| Nicaragua, Iran: a village way over its own level-10 boundary | 64 | the same village drawn twice | either |
| Japan, 郡 and its only town | 61 | in 29 the 郡 (a county that survives in addresses) is the lower, in 32 the town | the town |
| Russia городское поселение X, Ukraine громада, against the town | 61 | the municipal formation, lower in about 22 | the town |
| Thailand, tambon against its administrative organisation | 83 | either way round; 5 are a city municipality over a tambon named "in town" | the tambon, but for the 5 |
| Indonesia RW 04, Haiti 1re Rang, Venezuela UD-124, Tehran ناحیه ۶, Oman Block 386, Russia Квартал №100, China 第二社区 | about 110 | a numbered unit, the only one in a named place | the upper |
| Iran, شهرستان over its only بخش | 52 | the county's one district, 27 named "Central District" | the upper |
| Iran, بخش over its only دهستان | 44 | a rural district | not clear |
| Ticino, Circolo di X | 9 | a defunct electoral circle (OSM level 7, above the commune; Overture has them the other way) | the upper |
| Mexico "Terrenos del Lote", Bolivia Canton X, Brazil distrito, Galicia parroquia | about 25 | a land lot or a municipality's only sub-unit | the upper |
| Russia городской округ X, Morocco Pachalik, Algeria Daïra, Lithuania, US city-counties, Bolivia's provinces, Argentina's departamentos | about 600 | the town itself under its administrative wrapper | the lower |
| Netherlands, Poland, Croatia općina, Ecuador, Estonia, Bulgaria, Spain's one-province regions | about 300 | the same name at two levels | no difference |
| Jordan لواء over its sub-district | 32 | the same name with another title | no difference |
| Canada, a First Nation over its one reserve (Yarmouth 33) | about 10 | the reserve, a place name with a number | the lower |
| Saint Johns Parish | 1 | a bare boundary, as before | the upper |

- **The steps against the classes:** step 1 sorts all 61 Japanese pairs and 255 of Austria's; in 8 pairs it keeps a
  longer upper name (Dorfgemeinschaft Herbergen over Herbergen) and in 3 a longer lower one (Village of Linden).
  Left to step 4 with names that differ, about 300: Iran's بخش over دهستان 43, Jordan 28 (the same name), Venezuela's
  municipio over a parish of another name, Argentina's Departamento Capital over Córdoba; most are a town under its
  wrapper.
- **Not checked:** how Overture fills `class`. **To do with the build:** the hand list's patterns written out; the
  measure run again on 12-16.0 (OSM's names have moved since 11-18: МЗ Бегеч, Mjesni odbor Budenec, Općina Galovac).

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
- **`match_cities` matches a pilot by its OSM relation, "the finest wins",** and `docs/data/cities.json`'s `place`
  follows the `counted` column. With the lowest kept, the twins do not move.
- **A region's id is its file's name and every `in=` under it** (`places.py`), and `index.json` lists regions by id.
  A group with a region on top keeps a lower member, so the file's key and the place shown come apart there.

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

That branch (built 12-30, live after 01-01) lists the same-name places above or inside a place and leaves out one
with the same box: the box stands in for this merge until the layer carries it, so Paris lists neither its county
nor its local admin area. It reads nothing as one outline and changes no crumbs (its first build did; taken out
the same evening). It can go live as it is; once the layer merges, those rows are gone and its box test finds
nothing to hide.

### Not known

Siblings with one outline (150 groups by box and name, not checked against the outlines); places with one outline
that are not parent and child; the duplicates' share of `expand` and of the polygon tests (needs the world's files);
whether a place that comes back gets its whole series (the publisher builds from each day's counts: read, not
tested); how the 0.99 set moves between releases (Saint Johns Parish, OSM r19872688, a bare `admin_level=8`
boundary, was last edited in the same second as the city's relation).
