# iPhone widgets blank or timing out (2026-11-28, 01:20-01:45)

- **The owner, 01:20:** "widgets show nothing for some reason". Asked: the iPhone (Scriptable) widgets. Two tiles
  black, two "Couldn't reach the site, and nothing is saved yet." with "request timed out" under it. "are you sure we
  did not break looking up places by name from scriptable or something?" Which copy of `open-quests.js` the phone
  holds: not sure.
- **Checked from this machine, all fine:**
  - The four published copies (11-13/14, 11-16, 11-25) run through the widget repo's `ios/test/preview.js` against the
    live files: Toronto, Berlin, Toronto/Parkdale draw in small, medium, large (the 11-14 copy has no neighbourhoods,
    as expected). Current copy: Toronto 371,884, -1,591 in 4 wk, as of 11-27; Parkdale 1,683.
  - The Android model (`Summary`, `Movers`) on the same live files gives the same numbers.
  - Every URL the script reads answers 200 in under 0.12 s cold (site `data/cities.json`, `quests.json`,
    `parts/toronto.json`, `icons/index.json`; sc-data `latest.json`, `city/toronto.json?v=`, `place/52/...`), with
    phone user agents too. The share-preview Worker runs only for `/` and `/index.html`, so it does not touch the
    data. No file the script reads has grown (quests.json 742 KB since 11-02).
  - Both hosts resolve to the same Cloudflare address (172.64.80.1 and a v6 one). IPv6 not tested: this machine has
    no v6 route.
- **What the message means:** the script falls back to its saved copy on any failure but a 404, so "nothing is saved
  yet" plus "timed out" means a file was being fetched for the first time on the phone (a re-added widget, a new
  parameter, or the 11-25 script's new `world-*` files) and the request did not answer in 20 s. Black tiles in
  Scriptable are usually a widget run iOS ended before it finished. Not settled: needs the phone (HANDOFF, Waiting
  on the owner).
- **The owner, 01:50:** "running script from scriptable itself showed widget preview but for some reason actual widget
  show black fill". So the code, data and network work in the app; the widget run is what fails. Not memory from
  icons (184 PNGs, 96 px, at most 11 KB); quests.json (742 KB) was parsed the same way by every copy since 11-14,
  once a day per widget. Candidates: the first fetches on a widget run taking long enough that iOS ends it (the two
  "timed out" tiles point there), or memory. Test asked: preview each widget's Parameter in the app, then Edit Widget
  so a run needs no network.
- **The owner, about 02:00:** the Parameters are Kyiv and Guelph (both draw here: Kyiv 188,295, +1,073 in 4 wk;
  Guelph 38,337, +165). After previewing both in the app and Edit Widget: "Still black". With every file saved a
  widget run needs no network, so neither time spent on the network nor our files explain it; the sparkline is a
  340-pt image, far under WidgetKit's image limit. A web search found the same on iOS 26: Scriptable widgets blank
  on the home screen while the in-app preview works, other apps' widgets too (Home Assistant); the fixes reported are
  re-adding the widget, a restart, reinstalling the app. Passed to the owner.
- **Built anyway, owner's "Yes, build it":** a widget run shares 10 s of network (`timeoutFor`, `setDeadline` in
  `ios/open-quests.js`); once spent a fetch fails at once and the saved copy is drawn, so a slow network gives the
  saved numbers or "Couldn't reach the site" instead of a run iOS ends. Widget repo 96ef164 (22 Scriptable tests,
  `check.js --no-gradle` all ok), apps page 4807719f0, deployed by the 11:15 `site` run.

## 2026-12-01, about 12:00: white now, and the error tile draws

- **The owner:** "its now a white screen, if i edit it and change city name to something nonexistant it immediatly
  showa City ABC does not exists. I tried removing widget and adding it again -- still white fill". It used to draw
  on the home screen at some point (owner, asked).
- **What that settles:** Scriptable widgets do run on the phone, so not iOS 26 or Scriptable in general (the 11-28
  guess); the fault is on the path a real city takes. White against 11-28's black is most likely light mode against
  dark: the same empty tile. The error path reads only `cities.json` (46 KB); a real city goes on to
  `quests.json` (742 KB, fetched again once its saved copy is a day old), `latest.json`, its world file (Kyiv
  15 KB, 30 days), the icon index (22 KB), up to nine icons, the sparkline. Suspect: the widget's memory (about 30 MB
  for the whole process) on the 742 KB parse; not proven, and 11-28's run with every file saved should have avoided it.
- **Built, owner's "Build the diagnostic":** widget 0a80f93. Each widget run writes its steps (with ms) to
  `open-quests/trace-<parameter>-<size>.json`; the next run, finding the last one unfinished, draws "The last refresh
  stopped at <step> after N s" and the one after tries again; running the script in the app lists every widget's
  last refreshes in the first alert. A throw while drawing is an error tile now, not an empty one. 23 Scriptable
  tests, `check.js --no-gradle` all ok; a three-run simulation of the real entry point (run 1 hung on quests.json)
  drew the stopped tile, then finished in 1.0 s. Apps page 9b7934982 (deploys with the next `site` run);
  `~/Dropbox/my-apps/open-quests.js` replaced (the 11-25 copy, c3cf6d6, was there: likely what the phone has, without
  11-28's network budget).
- **Read it:** if the tile says it stopped at a step, that step is the cause; if the app says a refresh "finished"
  while the tile stays empty, iOS fails after the script, drawing what it was given (the images then).

## 2026-12-01, 12:27: the first breadcrumbs

- **The phone (owner's screenshot):** Guelph medium, "The last refresh stopped at quests-guelph: fetching after 0.0 s,
  at 12:27". So the city list came from the saved copy and the run died during the 742 KB quests.json request;
  0.0 s is when the request began, not when iOS ended the run, so time against memory is still open.
- **Second diagnostic, widget ca01ed3:** a request's step is rewritten every 250 ms with the time waited
  (Scriptable's Timer), a failed request leaves a step, and a widget run fetches latest.json (5 KB, conditional)
  before quests.json. Simulated: a run hung on quests.json then shows "stopped at quests-guelph: fetching, still
  waiting after 2.1 s". In Dropbox as open-quests-debug-0.1.0-ca01ed3.js; apps page rebuilt.

## 2026-12-01, about 12:40: production fails loudly

- **The owner:** "i think production script should also fail loudly if it fails, give information so users can help
  us find and fix bugs". Asked: reports go to a GitHub issue on skfd/sc-open-quests ("GitHub issue"), and the
  Parameter stays in the report ("Keep it").
- **Built, widget 7b88bef:** "Couldn't reach the site" only for the network's failures; a bug says "Something
  broke: <message>" and the step; every failure tile ends "Tap to report · 0.1.0 (<build>)" and opens a filled-in
  issue (label bug: what happened, version and build, iOS, size, Parameter, the steps with times); a guard round the
  whole run; the app's alert shows the build and offers "Copy report". The apps page stamps BUILD with the script's
  last commit. Simulated: a hung run, offline with nothing saved, an unreadable latest.json, no file access, an
  unknown city: each a tile that says so, none empty; the unknown city has no report link (a Parameter, not a bug).
  The site's privacy page says what a report holds and that nothing is sent unless the person posts it.

## 2026-12-01, 12:32 to 13:20: the cause, and the site file

- **The phone (owner's screenshot, still the ca01ed3 build):** "The last refresh stopped at quests-guelph: fetching
after 0.3 s, at 12:32". The cities list was the saved copy and latest.json (5 KB, fetched every widget run in that
build) got through; the run died within a quarter second of starting quests.json (742 KB), no "still waiting".
So iOS ends the widget while it takes the big file in (memory, most likely), nowhere near the 10 s budget.
- **What the widget needs of it:** 193 names, 159 on by default, and each of 147 cities' not-counted (13.7 on
average, 2,007 in all): about 14 KB. Asked: both phased, widget only, or a site file now; **the owner chose "Site
file now"**.
- **Built:** 	ools/site_quests.py build also writes docs/data/widget-quests.json (schema 1: names, on, notCounted
as indices; 13,716 bytes) and check compares it; tests: the published file is what build writes, and it reads as
quests.json does for Toronto, Guelph, Kyiv; full suite 550 passed, 1 skipped. Widget bf9b272 reads it (a test
compares both files' lists in all 147 cities), keeps an older copy's saved list as a fallback, and fetches
quests.json only in the app. A simulated widget run for Guelph, Kyiv and Toronto/Parkdale fetched no quests.json and
drew the same numbers as before. latest.json is back to every 2 h.

## 2026-12-01, 13:00: published, and quests.json parked for modernising

- **The owner:** "can you publsih this part now?" un.py site at 13:01-13:02: the world's 11-30 already up, history
  0 files changed, pushed, 4 files uploaded (apps page, script, privacy page, widget-quests.json). Checked live:
  widget-quests.json 13,716 bytes, the script's BUILD bf9b272, the privacy paragraph.
- **Why quests.json is 742 KB** (asked): the status map is 690,823 bytes of it (93%), one entry per quest and city
  (193 x 147 = 28,371), 26,364 of them "counted" and 2,007 "not-in-region"; the per-region engines' way of saying
  what they counted, now derived from each quest's country rule and each city's codes. **The owner:** "yes i want
  it, its a legacy leftover that needs modernisation": BACKLOG, after the switch.

## 2026-12-01, 13:30: it works; closed

- **The owner:** "ok it works, ae can make it prod or there is something else to do?" It was prod already (the apps
  page served bf9b272 since 13:02). ~/Dropbox/my-apps/open-quests.js is now that build (the debug-named copies
  deleted); the apps page's Scriptable note says it works on the home screen again (widget ad2eec2; deploys with the
  next site run). Left: the phone's widgets can point back at the main script; quests.json for every reader is in
  BACKLOG. The widget repo has no GitHub remote, so its commits exist only on this machine.
