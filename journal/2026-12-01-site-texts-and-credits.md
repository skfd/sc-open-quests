# Site texts and credits brought up to date (2026-12-01)

A read-through of every text on the site, the apps page, the widget script and README, for claims that stopped
being true once the world day counted every place, and for credits.

What changed:

- **Credits.** The app icon is elegantthemes' (GPL 2.0, per SC's authors.txt), not CC-BY-SA; quest titles are SC's
  strings (GPL-3.0); quest icons mostly CC-BY-SA 4.0 with per-file exceptions in authors.txt. StreetComplete is now
  linked by name from the footer and the terms. Overture Maps Foundation is credited on the terms page. The
  id-tagging-schema presets got their ISC notice (`engine/src/main/resources/sc/osmfeatures/LICENSE`), and
  `engine/sync-sc.ps1` keeps it across a repin.
- **"Counted" no longer means "one of the 147 cities".** Those are "cities with history" now (chips, picker, roll-up,
  Map tab heading and sentence; the owner chose to reword the Map sentence today rather than wait for the Map
  redesign). The "Ask for this place" card is gone: a place without numbers says why (the world host answered 404:
  "The daily world count has no numbers for X"; a country with no file of its own: "open a place inside it"; the
  host did not answer: "try reloading"). About 5,200 of 1,023,765 named places have no world file (their Overture
  outline does not come from OSM), so the Map says "other places", not "every other place".
- **Greyed quest rows** say "Not offered in X" (the only group seen today); the "missing" and "unsupported" groups
  got plain heads.
- **The chart note** no longer says every count uses v64.1 whatever the date (city histories before 11-01 were
  counted with 64.0).
- **The apps page and widget script** (widget repo f7f869c, its generator too): title no longer "the StreetComplete
  widget", nothing claimed released, two hosts named, the iOS 26 black-widget caveat, correct credits.
- **README** starts with a "Start here", describes the world day, marks the city run as legacy (retired 11-26),
  shrinks Scheduling to a paragraph and completes the licence section. `.gitignore` covers `.env`, `*.env`,
  `.dev.vars` (nothing had leaked). PRIOR-ART's #869 quote got its 2018 context. BACKLOG links #7428, the upstream
  report of the isInPolygon vertex case filed today.

Left as they were (owner): HANDOFF.md, CLAUDE.md, journal/ and BACKLOG.md stay public; the favicon and header logo
stay SC's icon, now credited correctly.

Not done: `tests/fixtures/world/check_world.py` fails at its first page, before the changed texts, because its
fixture uses Saxony's old place id (de/3e1aa55a1b9b), which the name list no longer has. `docs/style.css` `.ask`
and `.btn.primary` and `.github/ISSUE_TEMPLATE/place-request.yml` are unused now.

Checked: `node --test cloudflare/test/` 22 pass; `tests.test_cloud_publish`, `tests.test_preview_worker`,
`tests.test_site_run` 23 pass; the widget repo's `tools/check.js --no-gradle` all ok; the page loaded locally with
no errors but the world host's CORS refusal of localhost (expected).
