## Selection, pins and the link (2026-10-21)

- **The reader picks the quests that count.** Every quest in the table has a tick; the totals, the tiles
  and the summary chart sum the ticked ones. The default is the app's own: every quest it turns on by
  default, so the off-by-default ones sit in the table unticked and muted rather than behind a checkbox.
  The header tick ticks or unticks every row the search box leaves ("bench", tick), and "App defaults"
  resets. The compare view still ranks by the app-default total, which `cities.json` carries
  precomputed; it says so.
- **Pins are the per-quest charts.** The pin button beside a quest adds its own chart above the table,
  up to six, in the app's pin shape; the old tick-to-chart is gone.
- **The query string reproduces the view**, hash-free since this date: `city`, `view=compare`,
  `pin=A,B`, `cq` (compare quest), `rel=0`, and the selection as a base plus a diff: `base=app` (left
  out), `none` or `all`, with `on=A,B` ticked on top and `off=C,D` unticked from it. The site writes the
  base whose diff names the fewest quests, in registry order, so one selection gives one link. Quest
  class names are the key because they outlive releases: a name the site no longer knows is dropped,
  and a new quest follows the base, so a link made under v63 still opens under v64 and means what it
  said. Old `#city=…&q=…` links are read once (`q` were the charted quests, now pins) and rewritten.
  `?data=` is carried through.

## StreetComplete preset links (2026-12-11, branch `sc-preset-link`, not merged)

- **A player's own preset drives the ticks.** Under the quest table's note, a box takes a preset link as the app shares
  it (`https://streetcomplete.app/s?n=<name>&q=<base 36>&...`, also `http://` and `streetcomplete://s?`); Enter, "Use
  preset" or a paste ticks exactly the preset's quests and the usual path follows (URL as base plus diff, totals,
  charts). A quest the site doesn't know is left out and counted in the message; a link that isn't one, or names no
  quest the site knows, gets an inline error and leaves the ticks alone. "Copy as StreetComplete preset link" writes the
  ticks back out as `n=Open+Quests&q=...` (owner, 12-11; no name box), copies it and leaves it selected in the box. The
  app applies a named link to the preset of that name, made if missing and replaced if there, and leaves Default alone
  (a nameless link would replace the Default preset's quests: SC's `UrlConfigController.apply`, preset id 0); the copy
  message says it makes or replaces the app's preset "Open Quests".
- **The key is SC's registry ordinal, not `order`.** `q`'s bit i is the quest of ordinal i in `QuestTypesRegistry.kt`
  (fixed, with gaps: 64.1 has 193 quests, 0 to 202). `tools/site_quests.py` puts `ordinal` into `quests.json` and
  `ordinals` (parallel to `names`, null where unknown) into `widget-quests.json` from `data/quests/v<scVersion>.json`,
  that exact version only, so a repin without its dump gives no ordinals (a test fails), never wrong ones. The site
  hides the box when `quests.json` has none.
- **Parsing mirrors `UrlConfig.kt`:** prefix ignoring case, split on `&` then `=`, a part without exactly one `=`
  invalidates the link, keys lowercased, `n` URL-decoded with `+` as space; `qo`, `os`, `o`, `od` ignored. The pure
  functions are `docs/preset.js` (BigInt), tested by `tests/preset_link.test.js` (run by `tests/test_preset_link.py`).
