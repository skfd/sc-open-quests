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

## Guelph, Bremerhaven, Washington, 18:33-19:10 (`--kind all`: 52 custom + 140 filter quests)

- Engine steps at 18:33-18:35 with `--today 2026-11-29T00:15:00Z` (19:15 EST, 01:15 CET), so that the oracle, run
  after 19:01, falls in the same quarter-day with an hour to spare on either side (these zones have DST). Engine
  wall times: Bremerhaven 18 s, Washington 52 s, Guelph 44 s (`ontario-2026-11-24`, the whole province read for one
  city). Oracle 20-105 s a run. Inputs: Guelph 837,313 element lines (104,488 context), Bremerhaven 314,427
  (24,873), Washington 2,246,942 (33,021).
- Each city twice: as the oracle always ran (no gating; quests off in the city's `countryCodes` allowed for), then
  with `--gate` (the oracle gates by SC's own boundaries, no allowance).

| city | custom quests | filter quests | ungated | gated |
|---|---:|---:|---|---|
| Guelph (CA, CA-ON) | 33,765 | 139,922 | PASS (oracle +1,969 in quests off in CA) | PASS |
| Bremerhaven (DE) | 20,423 | 45,600 | PASS (oracle +1,697 off in DE) | PASS |
| Washington (US, US-DC) | 238,210 | 350,927 | PASS (oracle +7,917 off in US) | **DIFF: AddCycleway +53 engine only** |
| Matsuyama (JP), above | 62,515 | 167,724 | PASS | PASS |

  Every custom and filter set is equal element for element in all four cities without gating. Against 11-03 (Guelph
  33,311, Bremerhaven 20,413 custom quests on the 11-02 extracts) the custom totals are close and not empty, so the
  passes compare real sets. 37-42 custom and 94-109 filter quests are non-empty per city.

## The one difference: Washington's AddCycleway, typed countryCodes against SC's boundaries

- With SC's own gating, the oracle drops 267 AddCycleway results "not enabled in the country", 53 of them inside the
  city polygon; the engine counts those 53 (9,576 against 9,523, +0.56%). The engine's `regionids` at their positions:
  52 `US-MD,US`, 1 `US-VA,US`. They lie inside OSM's District of Columbia boundary (relation 162069) but outside SC's
  simplified `US-DC` in `boundaries.ser`; AddCycleway is `NoCountriesExcept(..., US-DC, ...)` with no US-MD or US-VA.
- **Cause: the engine, not a port.** `Gating.gateOf` decides a city with typed `countryCodes` as a whole
  (`city.countryCodes?.let { return if (countries.isEnabledIn(it)) Gate.ON else Gate.OFF }`), while the app asks
  `countryBoundaries.isInAny(position, enabledInCountries)` of each quest (`OsmQuestController.mayCreateQuest`). The
  two differ wherever a city's OSM polygon reaches past SC's simplified border and a quest's list tells the two
  regions apart.
- **Proof of the other path**: the same run with Washington's `countryCodes` removed (as the world day's cells are)
  gives 589,084 = the gated oracle's 589,084, PASS. DC's box meets US-MD and US-VA, so AddCycleway is
  `Gate.BY_POSITION` there: this exercises the per-position branch of `gateOf`, the one the world day uses.
- **Fix, not made (engine code)**: in `gateOf`, let typed `countryCodes` decide only where SC's boundaries agree for
  the whole box, or drop the shortcut and gate every city as a cell (box first, then position; `questStatus` would
  then say "not-in-region" only where no region of the list meets the box). `CountriesTest` keeps checking that the
  typed codes are SC's ids at the city's centre. Where it matters: only runs over config/cities.json with typed codes
  (region runs, the oracle, and the daily gate's direct engine runs of 32 European cities if those carry codes),
  not the world day's cells. Which config cities have such a sliver is a question for SC's boundaries per city
  (`gateOf` with and without codes, cheap); the gate's 0.1% bar would hide a gap this size.

## Scope: the oracle beyond the custom quests

**(a) The 140 filter quests against SC's unpatched filter code: built, no new code.** `CheckCustomQuests` accepts any
`OsmElementQuestType`, filter quests included; `tools/oracle_check.py --kind filter|all` names them. Four cities
pass (above), so the seven patches (`clock, multiplier, nolazy, fastreject, zone, onepoint, pairs`) change no set
there at the default settings. Not covered yet, by size:
- agedOnly and the resurvey settings 0.5 and 2: the oracle runs at multiplier 1 only. SC's `RelativeDate.MULTIPLIER`
  is a settable companion var, so a `-Dsc.multiplier` in the harness plus `--resurvey-multiplier` on the engine side
  would check them: about 1 h. agedOnly (the engine's clock at 1900) has no app equivalent to compare with.
- The note quest (`OsmNoteQuestType`) and notes hiding quests: outside `getApplicableElements`; a second small harness
  over SC's `NoteController`-side filter: half a day, and it belongs with check 3 (the emulator).
- `fastreject` and `onepoint` are only as exercised as the four cities' data exercise them; Toronto (1.1 GB input)
  is the next size up, minutes on both sides.

**(b) Country gating: built (`-PcheckGate=true`, `--gate`).** The oracle now gates with SC's own
`CountryBoundariesImpl` as `createQuestsForBBox` does (`intersects` on the box, `isInAny` on each centre); the diff then
gives no allowance for the hand-typed codes. It found the DC difference above at once. Left:
- A cell that crosses a country border, with no `countryCodes`, so `Gate.BY_POSITION` meets two countries (DC only
  met subdivisions). No stored extract crosses one: Geofabrik's Ontario, Monaco and Liechtenstein polygons hug the
  border. Take one world-day cell file that does (Basel, Görlitz, Baarle-Nassau/Hertog), a box "city" without codes
  in tools/oracle_cities.json, `--kind all --gate`: 1-2 h once the file is found, minutes to run.
- `enabledInCountries` per position is checked; default-disabled quests (AddRoadWidth, AddMaxPhysicalHeight) are
  listed by both sides alike and stay out of scope (check 3, the app's settings).

**Standing check.** `python tools/oracle_check.py guelph bremerhaven matsuyama washington --kind all --gate`: about
10 min for four cities on a built checkout (engine 20-60 s, oracle 20-105 s each), heap 24 GB engine, 20 GB oracle,
never beside the world day. Exit code 0 only when all pass, so it can go behind REPIN section 4 and after any
engine change. Until the gating fix, Washington fails under `--gate` by design of the typed path.

## Ontario region with both verify switches, 19:10-19:41

`-Dopenquests.matchCache=verify -Dopenquests.verifyFast=true`, all 53 Ontario cities of config/cities.json,
`ontario-2026-11-24.osm.pbf`, `-Xmx24g`: exit 0 in 30 min 38 s (area pass 1,795 s with ports beside twins). "area: fast
twins matched their ports on 689 map data runs"; the match cache met no element on which it and the full ask differ.

## Checks before the hand-back, 19:45

- The oracle's checkout is at f8a754b1674a316d2fd01b7870d69ff371cf74e2, the `commit=` of engine/SC-VERSION.txt.
- `-Dopenquests.matchCache=verify` took effect: `MATCH_CACHE` reads the property and `Engine.offerInZone` calls
  `verifySettled` for every settled element when it is `verify`; no log line on success, so "no difference met".
- **Where the typed path runs** (the DC gap above): the world day's cells carry `countryCodes: None`
  (tools/world_cells.py, tools/stream/world_tier2.py), so they gate by position as the app does. The daily gate's
  direct side (tools/stream/world_gate.py `clip_side` -> `run.region_cities`) cuts config/cities.json with its typed
  codes. So the gate compares typed gating (clip) with position gating (world): a city whose OSM outline reaches past
  SC's simplified border shows a DC-like gap there, inside the 0.1% bar, and the `gate-beyond-europe` branch would
  meet the same for cities outside Europe (Washington: AddCycleway +53 on the clip side).
- Nothing reads data/boundaries by glob (only by the paths in a cities file), so the two new boundary files are inert
  outside the oracle.
- SC's unpatched `RelativeDate.MULTIPLIER` is a plain `var MULTIPLIER: Float = 1f` in the companion, so the
  resurvey-setting check (scope above) can set it from the harness.
- Left: no Gradle daemon (`gradlew --status`: none; no `--stop` run, since it reaches every checkout's daemons), no
  java process. The shikoku and district-of-columbia extracts stay in the shared store, unpinned (14-day retention).
  Run files (about 3 GB) in C:/Users/kk/AppData/Local/sc-oracle/runs, the built checkout beside them.
