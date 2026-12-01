# The site

A guide to the site's code: what the files are, how `app.js` is laid out, what it reads, and how to change it. For
the words, see [glossary.md](glossary.md); for where the site sits among the other parts,
[architecture.md](architecture.md). As of 2026-12-01.

The site is the easiest part to work on. It needs no big machine, no build and no data run: a browser and Python's
built-in web server are enough.

## What it is

Everything the reader gets is the folder [`docs/`](../docs/), served as static files.

| File | What it is |
|---|---|
| [`docs/index.html`](../docs/index.html) | The one page: header, tabs, the place page, Compare, Map, Find a place, the city picker, the footer with credits. |
| [`docs/app.js`](../docs/app.js) | All the page's behaviour, about 2,300 lines of plain JavaScript in one file. |
| [`docs/style.css`](../docs/style.css) | The page's styles, light and dark. |
| [`docs/legal.css`](../docs/legal.css) | Styles for [`docs/privacy/`](../docs/privacy/index.html) and [`docs/terms/`](../docs/terms/index.html). |
| [`docs/vendor/`](../docs/vendor/README.md) | The two libraries, uPlot 1.6.31 (charts) and Leaflet 1.9.4 (the map), as their npm `dist` files, unchanged. |
| `docs/icons/` | Quest icons (SVG, and `png/` for the iPhone widget), `index.json` (quest name to icon and title), [`authors.txt`](../docs/icons/authors.txt). |
| `docs/img/` | The app icon `streetcomplete.svg`, `pin.svg`, and the share card `share-card.png`. |
| `docs/apps/` | The Open Quests widgets page (`index.html`) and the iPhone script `open-quests.js`. |
| `docs/data/` | The site's own data: lists, quest metadata, the cities' history (see below). |
| `docs/places/` | The name layer: every named place in the world, a file per region. |
| [`docs/_headers`](../docs/_headers) | Cache rules for Cloudflare (read by Cloudflare, not served). |
| [`docs/_redirects`](../docs/_redirects) | One line: `/` serves `/index.html`. |
| `docs/.nojekyll` | Empty; left from the GitHub Pages days, when it stopped Jekyll from touching the folder. |

**No build step, no framework.** You edit `app.js` and reload. Where this comes from:

- README's goals ask for a "simple static frontend" on static hosting ([README.md](../README.md), goal 6).
- The architecture's rule 6: "Static output. The site has no build step and no server of its own"
  ([architecture.md](architecture.md)).
- The first decisions put static JSON in `docs/` on GitHub Pages
  ([design/topics/decisions.md](../design/topics/decisions.md)). The site moved to Cloudflare static assets later,
  and stayed files only ([design/topics/hosting-on-cloudflare.md](../design/topics/hosting-on-cloudflare.md)).
- The libraries are vendored "so it depends on no CDN" ([docs/vendor/README.md](../docs/vendor/README.md)).

No design topic argues against a framework as such; the reasons above are what holds it: the deploy is a copy of a
folder, and anyone can preview it with `python -m http.server`.

**Generated, not hand-written.** Do not edit these by hand; change the tool that writes them.

- `docs/icons/` (SVGs, `index.json`, `authors.txt`): `tools/sc_assets.py` from a StreetComplete checkout; the PNGs:
  `tools/icons_png.py`.
- `docs/data/`: `run.py history` (the cities' series, `cities.json`, `trends.json`, `compare/`, `parts/`,
  `coverage.json`), `tools/site_quests.py` (`quests.json`, `widget-quests.json`), `tools/sc_releases.py`
  (`sc-releases.json`), `tools/sc_first_release.py` (`quest-releases.json`).
- `docs/places/`: `tools/places.py` from Overture divisions.
- `docs/img/share-card.png` and its `?v=` date in `index.html`: redrawn monthly by `run.py`, which finds the
  `share-card.png?v=<day>` line in `index.html` with a regular expression. Keep that line's shape.
- `docs/apps/`: the widgets page and `open-quests.js` come from the separate widget repository
  (`sc-open-quests-widget`). Change them there.

## How app.js is organised

One file, in sections marked by `// ---------- name ----------` banners (`// ---- name ----` inside the places
part). Most functions have a comment saying what they do. Line numbers are approximate, as of 2026-12-01; the names
are the stable anchors.

| Lines | Section | Main names |
|---|---|---|
| 1-46 | Constants and state | `DATA`, `WORLD_HOST`, `WORLD`, `MAX_PINNED`, `HOME_CITY`, `RECENT_KEY`, `RECENT_DAYS`, `WEEKS4`, the `state` object, the loaded `cities`, `quests`, `hist` |
| 48-119 | Small helpers | `$`, `el` (makes DOM elements), `getJSON`, `css` (reads a CSS variable), `humanize`, `questTitle`, `questLabel`, `questIcon`, `signed`, `rate` |
| 121-215 | URL state | `readURL`, `baseSet`, `resolveSelection`, `selectionParams`, `queryString`, `writeURL`, `selectionText` |
| 217-463 | Series | `totalSeries`, `questSeries`, `offeredOn`, `arrivals`, `likeForLike`, `shownSeries`; loading: `cityHistory`, `worldCity`, `joinWorld`, `worldPart`, `partHistory`, `seriesFor`; notes: `steps` (`KNOWN_STEPS`), `breaks` |
| 465-701 | Chart | `releaseLayer`, `lineChart` (uPlot), `edgeHover`, `sparkline` (hand-made SVG) |
| 703-973 | City view: tiles and quest table | `renderTiles`, `renderCityCharts`, `GROUPS`, `offeredWhere`, `questRows`, `renderQuestTable`, `doneRows`, `questRow`, `togglePin`, `toggleSelect`, `selectionChanged` |
| 975-1044 | The place page | `renderCity`, `placeHeadText`, `placeAround` |
| 1046-1173 | Compare view | `compareFile`, `compareRows`, `cityTrends`, `newestTotals`, `renderCompare` |
| 1175-1387 | Places view: the name layer | `optionalJSON`, `placesIndex`, `loadShard`, `fold`, the place refs (`refName`, `refId`, `chain`, `chainText`), `resolvePlace`, `countedAs`, `goPlace`, `placeLink`, `cityLink` |
| 1389-1555 | The city picker | `recentCities`, `setCity`, `chooseCity`, `sheetStart`, `sheetHits`, `renderSheet`, `initCitySheet` |
| 1557-1624 | Search | `matchRank`, `runSearch` |
| 1626-1861 | Place pages without numbers, and parts | `renderPlaces`, `countriesCard`, `placeSections`, `rollupCard`, `childrenCard`, `noCountCard`, `partsCard` |
| 1863-2040 | World places | `worldJSON`, `worldLatest`, `pointAt`, `worldSeries`, `worldStatus`, `worldPlace`, `worldMissing`, `renderWorld`, `worldKidsCard` |
| 2042-2152 | Map view | `LEAFLET`, `loadLeaflet`, `buildMap`, `renderMap` |
| 2154-2280 | Wiring | `setStatus`, `setView`, `render`, `renderFooter`, `sortHandler`, `main` |

### State and the URL

`state` holds what is on screen. `readURL` fills it at start; every change calls `writeURL`, which replaces the
address with `queryString()`, so a copied link reproduces the view
([design/topics/selection-pins-and-the-link.md](../design/topics/selection-pins-and-the-link.md)). The parameters:

| Parameter | Meaning |
|---|---|
| `view` | `compare`, `map` or `places`; absent is the place page (`state.view` `"city"`, the "Places" tab) |
| `city`, `part` | A city with history, by id; a part of it, by place id |
| `place`, `in` | Any other place: its 12-hex id and its region file (`de/9d1b2b04083f`). Rewritten to `city=` when the place turns out to be a city with history |
| `range` | `all` for the whole series; absent is the last 90 days |
| `base`, `on`, `off` | The ticked quests: a base (`app`, the default and left out; `none`; `all`) plus quests ticked on and off it, by class name |
| `pin` | Quests charted on their own, up to six |
| `cq` | The quest Compare ranks by |
| `rel`, `then` | `rel=0` hides app releases on the chart; `then=1` is "Only quests the app had then" |
| `at` | The map's `zoom/lat/lon` |
| `data`, `world` | Data overrides, kept in every link (below) |

Links from before 2026-10-21 kept the state in the hash, with `q=` for pins; `readURL` still reads them once.

### Data loading

- **`docs/data`** through `getJSON(path)`, which prefixes `DATA` (`data`, or `?data=`). Optional files go through
  `optionalJSON`, where a 404 is `null`, not an error.
- **`docs/places`** through `placesIndex` and `loadShard`. These and `icons/` are always relative to the page;
  `?data=` does not move them.
- **sc-data** through `worldJSON(path, v)`. `worldLatest` reads `latest.json` and accepts it only with `schema` 2.
  Every other file is asked for with `?v=<latest.v>`, so it stays in the browser's cache until the next publish.
  `WORLD` is `WORLD_HOST` (`https://sc-data.comentality.com/`), or `?world=`. With `WORLD_HOST` set to `""` and no
  `?world=`, the page asks nothing of the world.

A place page's series comes from `seriesFor`. A city's is `cityHistory`: its `history/<city>.json` for the dates
before the world's first day, joined (`joinWorld`) with the world's `city/<id>.json` after it. A part's is
`worldPart` (its world `place/` file), else `partHistory` (`docs/data/history/<city>/<part>.json`). Any other place
is `worldPlace`. All of them come out in one shape, so one renderer draws them all.

### The views

- **The place page** (`renderCity`, and `renderWorld` for a world place): crumbs, the tiles (`renderTiles`), the
  chart (`renderCityCharts`), pinned quests as small charts, the quest table, then the parts and the places inside
  (`placeAround`, loaded when the reader scrolls near them).
- **The quest table** (`renderQuestTable`, `questRow`): counted quests first; those with nothing open fold into one
  "done here" line (`doneRows`); uncounted ones sink to the bottom, greyed, under a heading per reason (`GROUPS`):
  "Not offered in X", "No count here", "Not counted here". `offeredWhere` writes the chip that says where the app
  does offer the quest.
- **The chart** (`lineChart`): uPlot, two series ("Needs mapping", "Aged, needs resurvey"). On top of it,
  `releaseLayer` draws StreetComplete major releases as faint lines, `breaks` marks changes in how the site counts,
  and `steps` marks one quest type jumping by a tenth of the total. All charts on the page follow one pointer
  (`cursor.sync`). `edgeHover` lets the white beside the plot read out the first and last counts. Trend columns are
  `sparkline`, inline SVG, not uPlot.
- **Compare** (`renderCompare`): the cities with history, ranked by open quests per km² or per 1,000 people, for all
  default quests or one (`cq`).
- **The city picker** (`initCitySheet`, `renderSheet`) lists the 147 cities with history (their own outline,
  series back to 2017) and hands a query for other towns to the search.
- **Find a place** (`runSearch`, `renderPlaces`): search the name layer, browse countries, regions and on down. A
  place without numbers says why (`noCountCard`).
- **The map** (`renderMap`, `buildMap`): Leaflet, loaded with the tab, drawing each city with history from
  `coverage.json`. The Map's redesign as a navigation tool is decided but not built
  ([design/topics/the-map-tab-a-navigation-tool.md](../design/topics/the-map-tab-a-navigation-tool.md)); ask
  before polishing the current one.

### Text and helpers

There is no translation layer. The site is English only: texts are plain strings in `index.html` and `app.js`,
numbers use `Intl.NumberFormat("en-CA")`, and country names come from the browser's `Intl.DisplayNames` (CLDR, as
StreetComplete names them; `countryName`, `cldrCountry`). A quest is named by the question the app asks
(`questTitle`, from `icons/index.json`), its class name shown below; `questLabel` adds words where several quests share
one title.

Render functions build DOM with `el(tag, attrs, ...children)`, never with HTML strings from data. Async renders
carry a sequence number (`pageSeq`, `placeSeq`, `searchSeq`) and stop if a newer one started.

## Data it reads

What each file holds is in [DATA-FORMAT.md](../DATA-FORMAT.md):

- [Quest metadata for the site](../DATA-FORMAT.md#quest-metadata-for-the-site): `docs/data/quests.json`.
- [Series for the site](../DATA-FORMAT.md#series-for-the-site): `history/`, `cities.json`, `trends.json`, `compare/`,
  `coverage.json`, `quest-releases.json`.
- [Places and parts](../DATA-FORMAT.md#places-and-parts-contract-2026-10-24-built-merged-2026-10-28):
  `docs/places/`, `docs/data/parts/`.
- [World places](../DATA-FORMAT.md#world-places-the-page-reads-them-2026-11-19): the files on sc-data.

The sc-data paths and the `?v=` token are specified in
[design/topics/world-places-published-stable-paths.md](../design/topics/world-places-published-stable-paths.md):
`latest.json`, `place/<id[:2]>/<id>.json`, `children/<id[:2]>/<id>.json`, and for the cities with history
`city/<id>.json`, `city-parts/<id>.json`, `cities.json`, `city-trends.json`, `city-quests.json`.

`docs/data`'s own city files end on `config/city-files.json`'s `until` (2026-11-25). Newer days are on sc-data only.

**When sc-data does not answer.** `worldJSON` gives up after 8 seconds and returns `null`. It asks for `latest.json`
again after 5 minutes, other files on the next use; a 404 is remembered. The page then falls back:

- a city's chart and tiles show its `history/` file alone, under that file's last date;
- Compare uses `cities.json`'s own counts, `compare/<quest>.json` and `trends.json`;
- a city's parts table reads the region snapshot (`snapshotParts`);
- a world place says "Could not load X's numbers; try reloading." A place the host answered 404 for says "The daily
  world count has no numbers for X."

Without `cities.json` or `quests.json` the page shows only "Could not load the data". Icons, `sc-releases.json` and
`quest-releases.json` only decorate: without them the page shows class names and hides the two chart toggles.

## Running it locally

From the repo root:

```bash
python -m http.server
```

Then open `http://localhost:8000/docs/`. It reads the real `docs/data` and `docs/places`. sc-data refuses requests
from localhost (CORS), so the console shows those errors and the cities' pages stop at 2026-11-25. That is expected.

**The fixture.** Small made-up data, so the numbers mean nothing:

- `/docs/?data=../tests/fixtures/data` has eight Ontario cities and ten daily counts, with a StreetComplete version
  change on the seventh. `tests/fixtures/data-single` has one count.
- Regenerate both with `python tests/fixtures/make_site_fixture.py` (it runs `run.py history` on them).
- The fixture has no `coverage.json`, `sc-releases.json`, `quest-releases.json` or `parts/`, so the Map tab fails,
  the release lines and "Only quests the app had then" are hidden, and there are no parts.

**World places.** `?world=` points the page at another sc-data. `tests/fixtures/world/` publishes two days for a
corner of Germany. Thiergarten, a neighbourhood of Plauen:

```
http://localhost:8000/docs/?world=../tests/fixtures/world/&place=2fa687dd0adf&in=de/9d1b2b04083f
```

A `?world=` folder with no `latest.json` behaves like a host with nothing; the tests use
`../tests/fixtures/world/none/`, which does not exist on purpose.

**Checks in a browser** (each needs `pip install playwright`, and the server running on the port it names):

- `tests/fixtures/screenshot.py` writes [`tests/fixtures/screenshot.png`](../tests/fixtures/screenshot.png), the
  fixture's Toronto page shown in the README.
- `tests/fixtures/places/check_site.py` drives the place pages on the real `docs/` and fails on console errors.
- `tests/fixtures/world/check_world.py` drives world place pages, and checks that pages without world data read the
  same as with `HEAD`'s `app.js`. Run it before you commit.

## Deploying

You don't. `run.py site` deploys, as the last step of the daily world run and of `run.py inputs`:

1. `deploy_site` compares the committed trees `HEAD:docs` and `HEAD:config` with the last deploy, recorded in
   `data/site-deployed.json` (local, not committed). If neither changed, nothing is deployed.
2. It refuses to deploy from any branch but `main`.
3. `publish_site` rebuilds `docs/data`'s lists, commits and pushes them, then `tools/cloud_publish.py` syncs `docs/`
   to the R2 bucket and runs `wrangler deploy`.

So a change under `docs/` goes live on the next publish after it is committed on `main`. Outside contributors open
a pull request; the owner merges it. Hosting, the cache rules and the way back are in
[cloudflare/README.md](../cloudflare/README.md).

**Share previews.** One Worker script, `cloudflare/src/site.js`, runs for `/` and `/index.html` only. It writes a
place's number into `og:title` and `og:description`, so a pasted link shows it. `cloudflare/src/preview.js` copies
app.js's rules (`WEEKS4`, `SEL_BASES`, the name-layer row `R`, `cityHistory`, `worldPart`). Change one, change the
other.

## Look and conventions

**StreetComplete's own look** ([design/topics/site-look-streetcompletes-own.md](../design/topics/site-look-streetcompletes-own.md)).
The colours are the app's theme, as CSS variables at the top of `style.css`: indigo `--series-1` for "needs mapping",
orange `--series-2` for "aged", green `--good` and red `--bad` for changes, each with a dark-theme value. Charts
read the variables with `css()` when they draw, and the page redraws when the colour scheme changes. Use the
variables; don't write colours into `app.js`.

**Texts.** Plain English, short sentences, sentence case. Numbers say "as of" their day; a change says what it is
measured against. The current wording rules
([journal/2026-12-01-site-texts-and-credits.md](../journal/2026-12-01-site-texts-and-credits.md)):

- The 147 are "cities with history", not "counted cities": every place is counted now.
- Greyed quest rows say "Not offered in X".
- A place without numbers says why, in one of three sentences (`noCountCard`).
- "Other places", not "every other place": about 5,200 named places have no world file.
- The site describes the app and "takes no position on borders".
- Canadian spelling: neighbourhood, colour.

**Accessibility.** Keep what is there:

- every control has a label: `aria-label`, a `visually-hidden` span, or a `title`;
- pins use `aria-pressed`, sortable headers `aria-sort`, table headers `scope`;
- chart notes are `aria-live`; each sparkline is `role="img"` with an `aria-label` that reads out its numbers;
- the city picker is a `<dialog>` that works from the keyboard (arrows, Enter);
- `:focus-visible` outlines;
- layouts for narrow screens in `style.css`'s `@media (max-width: …)` blocks.

**Credits.** The footer of `index.html` credits StreetComplete (code, icons, titles), OpenStreetMap, Geofabrik,
Overture Maps, and links [`icons/authors.txt`](../docs/icons/authors.txt) for each icon's author and licence. The
Leaflet map adds its own attribution. A new icon, library or data source gets a credit there, and in README's
licence section.

**Privacy** ([docs/privacy/](../docs/privacy/index.html)). No cookies, no accounts, no forms. The page keeps one
thing in the browser: recent cities, in `localStorage` under `sc-open-quests-cities` (`RECENT_KEY`). It talks to
Cloudflare (the site and sc-data), GoatCounter (page counts, the script tag in `index.html`), and OpenStreetMap's
tile servers on the Map tab only. The privacy page promises it loads no fonts, scripts or images from anywhere else.
A new outside request (a CDN, a web font, an embed) needs the owner's agreement and a matching change to that page.

## Recipes

**Change a text.** Find it in `docs/index.html` (static labels, the footer) or `docs/app.js` (anything with a number
or a name in it; grep for a few words). Check it against the wording rules above. The same words may also be in
`cloudflare/src/preview.js` or the privacy and terms pages.

**Add a view element.** Put a container with an `id` in `index.html`, inside the view's `<section>` (`view-city`,
`view-compare`, `view-map`, `view-places`). Fill it from that view's render function (`renderCityCharts`,
`renderCompare`, …) with `el()`. Style it in `style.css` with the existing variables and the `card`, `sub` and
`tile` classes. If the reader can change it, add a `state` field, read it in `readURL`, write it in `queryString`,
and call `writeURL` on change.

**Add a field from the data.** First the producer: `run.py history` or `tools/site_quests.py` for `docs/data`, the
world publisher for sc-data. Document the field in [DATA-FORMAT.md](../DATA-FORMAT.md) in the same change. Then
read it in `app.js` where that file is used: `cities` and `quests` are global after `main`; a series field passes
through `joinWorld`, `partHistory` and `worldSeries`, which build their outputs field by field. Rerun
`make_site_fixture.py` so the fixture has it. If the share preview should show it, update `preview.js` and its
tests (`node --test cloudflare/test/`, `python -m unittest tests.test_preview_worker`).

**Change the chart.** `lineChart` builds the uPlot options. Series colours come from `css("--series-…")`, the
release lines from `releaseLayer`, the break lines and step marks from the `draw` hook. The text under the chart is
`renderCityCharts` (`#chart-sub`, `#breaks`, `#arrivals`). Check a long series (`range=all` on a city) and a single
count (`?data=../tests/fixtures/data-single`), in light and dark.

**Update a vendored library.** Follow [docs/vendor/README.md](../docs/vendor/README.md): put the new version's
`dist` files in a new versioned folder (`docs/vendor/<name>-<version>/`), change the path in `index.html` (uPlot)
or `LEAFLET` in `app.js` (Leaflet), add its hashes to the README's table, and delete the old folder. `_headers`
caches `/vendor/*` for a year, which is why a new version needs a new path.
