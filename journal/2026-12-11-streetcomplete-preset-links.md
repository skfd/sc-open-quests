## StreetComplete preset links on the site (2026-12-11, branch `sc-preset-link`)

- **Asked:** let a StreetComplete player's own quest preset drive the site's selection, and publish what the widgets need
  to decode such presets. Test link, the owner's preset "kosta":
  `https://streetcomplete.app/s?n=kosta&q=2fesdxoie01ygpr2porjr878j5eykkzc4mwz1kan&os=e7&o=1`.
- **Source read:** SC's `data/urlconfig/UrlConfig.kt` and `Ordinals.kt` (checkout `~/Code/StreetComplete-fast`).
  `q` is a base-36 big integer, bit i the quest of registry ordinal i; ordinals have gaps and are not quests.json's
  `order`. `data/quests/v64.1.json` already carried them.
- **Checked:** kosta decodes to 156 quests, all known to the site; against the app's defaults it adds
  AddBikeRepairAvailability, AddSecondHandBicycleAvailability, AddBuildingType, AddBuildingLevels, AddGritBinSeasonal
  and leaves out AddPitchLit, AddParkingAccess, AddParkingFee, AddParkingCharge, AddMotorcycleParkingFee,
  AddRecyclingContainerMaterials, AddTrafficSignalsVibration, AddPostboxCollectionTimes. Encoding those ordinals gives
  the same `q` back.
- **Built:** `ordinal` per quest in `docs/data/quests.json`, `ordinals` in `docs/data/widget-quests.json` (schema stays
  1), both regenerated with `python tools/site_quests.py build` on the branch (`check` said `same` before the change,
  and the diff is only the new keys); `docs/preset.js`; the paste box and the copy button in the quest card.
- **In a browser** (Playwright on the worktree's docs/, Guelph): before, "Counting the 159 quest types the app turns
  on by default"; after pasting kosta, `Preset "kosta": 156 quest types.`, "Counting the 156 of 193 quest types ticked",
  URL `on=` the five and `off=` the eight above, the same after a reload; copy gave
  `https://streetcomplete.app/s?q=2fesdxoie01ygpr2porjr878j5eykkzc4mwz1kan`. No page errors.
- **The copied link has no `n` (as asked), and SC applies a nameless link to the Default preset**, replacing its quests
  (`UrlConfigController.apply`: `presetId = 0` when `presetName` is null; a named link goes to that preset, made if
  missing). The copy message says so; adding an `n` would send it to its own preset instead, the owner's call.
- **Other readers of `quests.json`:** the Android widget parses with org.json (extra keys are fine), the Worker
  (`cloudflare/src/site.js`, `preview.js`) reads named fields; `docs/` deploys as a whole folder, so `preset.js` ships.
- **Not done:** merging (it publishes the site and the two data files). The widget repo's work on presets (a reader of
  `ordinals` / `ordinal` appeared in its `ios/open-quests.js` from another session) is that repo's, with its
  `features.json` row.
- **Owner decided (12-11, via the coordinator): the copied link always carries `n=Open+Quests`**, no name box, so the
  app makes or replaces a preset named "Open Quests" and leaves Default alone; this replaces the nameless link above.
  `n` is encoded as SC's `createConfigUrl` does (a space as `+`). Copy now gives
  `https://streetcomplete.app/s?n=Open+Quests&q=2fesdxoie01ygpr2porjr878j5eykkzc4mwz1kan` for kosta, the same `q`.

- **12:30, merged and published (owner: "yes merge and push everything").** sc-preset-link merged into main (9b22b9197);
  the apps page rebuilt from the widget repo (both widgets now read a preset link). Live with the next deploy.
