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

## Matsuyama, 18:06-18:32 (engine 36 s, oracle 56-138 s)

- Engine (main's install, `-Xmx16g`, JVM in Asia/Tokyo, `--today` 2026-11-28T23:06:11Z = 08:06 JST 11-29) on
  `shikoku-2026-11-27.osm.pbf`: 1,396,627 element lines (466,608 of them context outside the city), 207 MB.
- **First oracle run killed from outside**: "Gradle build daemon has been stopped: stop command received" after four
  quests. Someone else's `gradlew --stop` (the emulator agent works in its own SC checkout with the same Gradle
  9.7.1) stops every daemon of that version, single-use ones mid-build too. So the script no longer goes through a
  daemon: a new snippet task `writeCheckClasspath` writes the task's classpath (343 entries) once, and
  `tools/oracle_check.py` starts `CheckCustomQuestsKt` itself from `app/` with the same system properties (an
  `@argfile` for the classpath). It also no longer runs `gradlew --stop` at the end, for the same reason.
- **Custom quests: PASS, 62,515 quests, all 52 sets equal** (38 quests non-empty). The oracle lists 20 more, all
  AddAddressStreet, which is off in JP (`AllCountriesExcept JP`): the engine skips it, the app would too.
- **SC's region ids**: the engine's `regionids` gives only `JP` at two points in Matsuyama (no subdivision in SC's
  boundaries for Japan), `US-DC,US` in Washington, `CA-ON,CA` in Guelph, `DE` in Bremerhaven. Matsuyama's
  `countryCodes` corrected to `["JP"]` (add_city had been given JP-38; no quest list names JP-38, so no count moved).
- **Gating by position**: the same run with Matsuyama's `countryCodes` removed (the world day's cells carry none,
  Gating.kt then decides from SC's boundaries) gives a byte-identical `engine.tsv` and `elements.jsonl`. Here the
  whole box lies in JP, so this is the box-level branch of `gateOf`, not the per-position one.
- **The 140 filter quests too: PASS, 167,724 quests, every set equal** (`--kind filter`; 97 quests non-empty) against
  SC's own unpatched filter code: the oracle takes any `OsmElementQuestType` by name, and `OsmFilterQuestType` is one
  (its `getApplicableElements` is `mapData.filter(elementFilter)`). The oracle lists 28,186 more in nine quests off in
  JP (AddRoadName 26,183, AddAcceptsCash 1,201, AddBusStopRef 607, AddPostboxRoyalCypher 118, AddMopedAccess 52,
  AddPoliceType 23, two fire hydrant quests 1 each, AddFirewood 0). So part (a) of the scope needed no new code.

## Bremen region with both verify switches, 18:24-18:30

`-Dopenquests.matchCache=verify -Dopenquests.verifyFast=true`, both cities of `bremen` (Bremen, Bremerhaven),
`bremen-2026-11-24.osm.pbf`, `-Xmx16g`: exit 0 in 6 min 10 s (area pass 348 s with the ports run beside their twins).
"area: fast twins matched their ports on 30 map data runs"; the match cache found no element on which it and the
full ask differ (it stops at the first).
