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
- **Not done:** merging (it publishes the site and the two data files). The widgets (`~/Code/sc-open-quests-widget`)
  don't read `ordinals` yet; a preset feature there needs its `features.json` row for every product.
