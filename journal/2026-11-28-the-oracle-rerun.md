# The oracle rerun (2026-11-28, branch `oracle-rerun`)

Part 1 of "make sure our quest counts match what the app sees" (design/topics/checking-counts-against-streetcomplete.md):
SC's own classes (`tools/sc-harness` CheckCustomQuests) against today's custom-quest ports, the first run since the v64.1
repin (11-03); speed-up rounds 4-6 rewrote ports and never reran it. Background agent in a worktree; engine = main's
installed one (jar built 11-26 09:08, after the last engine commit 1650e0cad 08:17).

## Setup, 17:53-18:30

- **The old SC checkout is gone.** `%TEMP%/sc-v64.1` holds only empty folders (dated 11-23 03:18): Windows' temp
  clean-up deleted every file, `.git` included. `sc-v64.1-emu` is the emulator agent's fresh clone (17:54), left alone.
  New checkout outside Temp: `C:/Users/kk/AppData/Local/sc-oracle/sc-v64.1` (`git clone --depth 1 --branch v64.1`),
  set up per tools/sc-harness/README.md (foojay in both settings files, `local.properties`, both harness files into
  `app/src/androidHostTest/...`, the snippet appended). `compileAndroidHostTestKotlinAndroid` no longer exists as a
  task name; the first build is just `:app:checkCustomQuests` on a one-line input.
- **Harness: `-PcheckZone=<zone>`** added to the snippet: the oracle JVM's `user.timezone`, the same as
  `JAVA_TOOL_OPTIONS=-Duser.timezone=...` but for that JVM only.
- **A city outside Canada and Europe.** None in the shared store (only Canadian provinces, German city states, Europe,
  Ukraine and the planet's history). `osm_extracts.py fetch --url` takes any Geofabrik URL, so two small ones came in:
  `shikoku` (88 MB, data 11-27) and `district-of-columbia` (20 MB, data 11-27). Cities by `tools/add_city.py --out`
  into `tools/oracle_cities.json` (not config/cities.json, so the site does not see them): **Matsuyama** (relation
  4050217, JP-38/JP, Asia/Tokyo, 1,150 km2) and **Washington** (relation 162069, the District's administrative
  boundary; 5396194 is `boundary=place` and add_city refuses it; US/US-DC, America/New_York). Japan is the more
  telling one: UTC+9, so a different date from Toronto in the evening; AddAddressStreet is off in JP, AddCycleway on.
- **Same quarter-day, not only the same day.** SC's parser makes `-N years` 365.25 N days and `-N months` 30.5 N
  days, and RelativeDate subtracts `deltaDays * 24` whole hours from now before taking the date. So `older today -1
  years` is the date of (now - 365 d 6 h): the cut-off moves at 00:00, 06:00, 12:00 and 18:00 local. Both sides must
  read the clock in the same quarter of the city's day, which the README's "the same day" does not say. The script
  checks it (verdict CLOCK otherwise).
