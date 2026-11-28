# 2026-11-28: the app on the emulator (check 3 of "checking counts against StreetComplete")

Branch `app-emulator-check`. Decision being executed: design/topics/checking-counts-against-streetcomplete.md,
part 3 ("Same as a phone?").

## What the app does between "applicable element" and "quest on the map" (SC v64.1, 18:00-18:40)

Read from a fresh clone of tag v64.1 (the old `%TEMP%/sc-v64.1` had been emptied by a Temp cleanup: its folders
are there, its files are not). `~/Code/StreetComplete-fast` is not v64.1: it is the owner's branch `fast` on
top of master (CHANGELOG already says v64.2, pin-tap work), so it was not used. Paths below are under
`app/src/commonMain/kotlin/de/westnordost/streetcomplete/`.

The chain, in order, for a download the user starts:

1. **The box is whole z16 tiles.** `screens/main/MainViewModelImpl.kt:209-219`: the displayed area is widened
   to the z16 tiles that enclose it (`asBoundingBoxOfEnclosingTiles`, `data/download/tiles/TilesRect.kt:93-111`);
   over 12 km² nothing is downloaded, under 0.1 km² a circle of 0.1 km² around the centre is used instead
   (`ApplicationConstants.kt:14-15`). `data/download/Downloader.kt:53-54` again takes the enclosing tiles
   (`DOWNLOAD_TILE_ZOOM = 16`, `ApplicationConstants.kt:26`). An automatic download (GPS) skips tiles
   downloaded in the last 12 hours (`Downloader.kt:63`, `REFRESH_DATA_AFTER`); a user-started one never does.
2. **Map data is fetched for the tiles padded by 20 m.** `data/osm/mapdata/MapDataDownloader.kt:22`
   (`QUEST_FILTER_PADDING = 20.0`, `ApplicationConstants.kt:71`), `enlargedBy` = the corners moved 20 m at
   225°/45° (`util/math/SphericalEarthMath.kt:513-517`). One `GET map?bbox=` (`MapDataApiClientImpl.kt:72`,
   7 decimals, `BoundingBox.kt:53`); if the API says too big, split in four, recursively
   (`MapDataDownloader.kt:33-44`).
3. **Relations of some types are dropped while parsing** (`MapDataApiParser.kt:70`,
   `ApplicationConstants.ignoreRelation`, `ApplicationConstants.kt:93-112`): non-ferry routes, route_master,
   superroute, network, disused:route, boundary, water, waterway, watershed, collection, person, power,
   pipeline, railway. Their member ways and nodes stay (the API lists them anyway).
4. **Incomplete relations are completed from local storage** (`MapDataControllerImpl.kt:52`,
   `completeMapData` at `:121-149`): member ways and nodes the download lacks are taken from the database if an
   earlier download left them there. On a fresh install there is nothing to take.
5. **Geometry** for every element (`MapDataControllerImpl.kt:54,115-119`) with `allowIncomplete = true`:
   a relation is built from whichever member ways are present (`data/osm/geometry/ElementGeometryCreator.kt:28-41,
   242-254`); a way missing a node has none.
6. **Quests are made for the unpadded tile box**: `MapDataControllerImpl.kt:80` passes `bbox` (not the padded
   one) to `onReplacedForBBox`, through `MapDataWithEditsSourceImpl.kt:135-144` (local unsynced edits applied;
   none on a fresh install) to `OsmQuestController.onReplacedForBBox` (`data/osm/osmquests/OsmQuestController.kt:98-110`).
7. **`createQuestsForBBox`** (`OsmQuestController.kt:135-185`), every `OsmElementQuestType` in the registry
   (`:53`), **enabled or not**:
   - **Country gating by box** (`:154`): skipped if `countryBoundaries.intersects(bbox, enabledInCountries)` is
     false (`util/countryboundaries/CountryBoundaries.kt:46-50`: AllCountriesExcept is off only if a region in
     the list *contains* the whole box; NoCountriesExcept is on if a listed region *intersects* it).
   - **Untagged elements** are withheld from filter quests whose filter cannot match without tags (`:148,160-164`).
   - `getApplicableElements(mapData)` on the whole downloaded (padded) map data (`:165`).
   - **No geometry, no quest** (`:166-167`).
   - **`mayCreateQuest`** (`:240-255`): the quest's centre (`geometry.center`) must be inside the **unpadded
     tile box** (`:248`, inclusive, `SphericalEarthMath.kt:520-525`), and `isInAny(centre, enabledInCountries)`
     (`:252`, per position).
8. **Stored**: `db.putAll` (`:230-238`) into `osm_quests` (`OsmQuestTable.kt`: quest_type, element_id,
   element_type, latitude, longitude; primary key element and type, so a quest that returns an element twice
   is one row). Quests in the box that were not made again are deleted (`:103-105,215-228`). **Nothing below
   here changes the table: it holds every quest type, default-disabled ones too, and quests at notes.**
9. **Notes** are downloaded for the **unpadded** tile box (`Downloader.kt:74`), `notes?bbox=&limit=10000&closed=0`
   (`NotesApiClientImpl.kt:84-89`, `NotesDownloader.kt:20-23`), dropping notes without comments (#1338), and
   replace the notes in that box (`NoteControllerImpl.kt:20-45`).
10. **Read time** (what the map shows), `OsmQuestController.getAllInBBox` (`:269-284`): quests whose position,
    truncated to 6 decimals, equals the truncated position of any stored note (open, quest or not) or unsynced
    note edit within the box enlarged by 0.2 m are dropped (`:292-299`, `NotesWithEditsSourceImpl.kt:99-101`);
    also `filterVisible` (`:319-326`) for quests pushed to listeners. A quest also needs its element's geometry
    to still be stored (`:286-290`).
11. **`VisibleQuestsSource`** (`data/quest/VisibleQuestsSource.kt:139-172`): only quest types visible in the
    selected preset: `VisibleEditTypeController.isVisible` = the stored choice, else `defaultDisabledMessage ==
    null` (`data/visiblequests/VisibleEditTypeController.kt:92-93`; AddMaxPhysicalHeight is default-disabled only
    on a phone without AR, `quests/max_height/AddMaxPhysicalHeight.kt:72-73`); not in the selected overlay's
    `hidesQuestTypes` (`:164-166`; no overlay is selected after install, `SelectedOverlayController.kt:27`);
    not hidden by the user (`:168-169`); team mode off shows all (`TeamModeQuestFilterControllerImpl.kt:19-27`).
12. **Note quests** (`data/osmnotes/notequests/OsmNoteQuestController.kt:79-142`): not stored as quests, made
    on read from the stored notes by `shouldShowAsQuest` (question mark in the first comment, or `#surveyme` /
    `#surveyneeded`, unless "show all notes"; notes the logged-in user wrote last or opened via the app without
    replies are hidden).
13. Edits change quests element by element (`OsmQuestController.kt:63-94`, `createQuestsForElementDeferred`
    `:187-213`: quests needing surroundings get the map data within 20 m of the element) and **with no box
    check** (`mayCreateQuest(..., null)`), so after an edit an element just outside the downloaded tiles can get
    a quest. Not relevant to a fresh download.

What the engine models, against this list:

- Modelled: tile box only as `--area-unit tiles` (the default unit is the whole city: one box per city padded by
  1 km, the centre-in-box test against the city's polygon, so tile edges never cut anything); 20 m padding
  (city unit: 1 km); ignoreRelation (`IgnoreRelation.kt`, both passes); allowIncomplete geometry; no geometry
  no quest; centre inside the box (`AreaPass.kt:524`; main pass: the city polygon); untagged elements skipped
  for filter quests; country gating by `countryCodes` per city, or for a city without them by box then by
  position as the app (`Gating.kt`); one quest per element and type; quests at open-note positions hidden
  (6-decimal truncation, `Notes.kt:98-100`); the note quest's `shouldShowAsQuest` (ported verbatim), for a user
  who wrote none of the notes; notes without comments dropped.
- Not modelled, by choice: local storage completing relations from earlier downloads (step 4: the engine has
  every member way of the extract, the app only what it downloaded so far); the 0.2 m enlargement of the note
  box (irrelevant: positions are compared exactly); the read-time need for stored geometry; quests after edits
  (step 13); the 10,000-note limit (logged, not applied); the API's too-big split (no effect on content).
- Counted differently on purpose: default-disabled quest types are counted and flagged (`defaultDisabled`),
  where the map hides them; AddMaxPhysicalHeight is counted as default-disabled (the harness mocks AR).
- Locale: SC's feature dictionary is asked in the phone's locale; the engine pins en-CA.

## The app on the emulator: three downloads, 3,317 quests, one difference (18:00-19:30)

**Build.** Fresh `git clone --depth 1 --branch v64.1` into `%TEMP%/sc-v64.1-emu` (foojay in both settings files
as in tools/sc-harness/README.md, `local.properties`, Gradle heap lowered to 4 GB and the Kotlin daemon to 3 GB in
that checkout's `gradle.properties`), JDK 25 from `~/.gradle/jdks`, `./gradlew :androidApp:assembleDebug`:
21 min, `androidApp-debug.apk` (112 MB, id `de.westnordost.streetcomplete.debug`). Then `./gradlew --stop`, which
said "3 Daemons stopped": `--stop` stops every daemon of that Gradle version, so if another session had an SC
Gradle 9.7.1 build running at 18:16 it was stopped too (no java process was running a minute later).

**Emulator.** The owner's `Medium_Phone_API_36.1` (started `-read-only`, so nothing of it changes) had 364 MB free
in /data and refused the APK ("not enough space"); the only third-party app on it is `com.surveyme.debug`, left
alone. So a new AVD of my own, `sc-appcheck` (`~/.android/avd/sc-appcheck.avd`, a copy of Medium_Phone's config
with a 12 GB data partition, 3 GB RAM; same Google Play x86_64 API 36.1 image), headless on port 5556. Another
emulator (`mapsme-fork-watch`, port 5580) belonged to another session the whole time; every adb call named
`-s emulator-5556`. The app's locale set to en-CA with `cmd locale set-app-locales` (the image is en-US; `pm
clear` resets it, so it is set again after each clear); device zone America/New_York; the emulator's clock ran
175 s behind the host's. No login, no location permission (so no automatic downloads): the map opened with a
`geo:` intent, then Menu, "Download data here". Each run on a cleared app (`pm clear`), so one download, one
rectangle of tiles, nothing for `completeMapData` to take from earlier downloads. Pixel Launcher's "isn't
responding" dialog came up twice (swiftshader is slow) and once the tutorial's last page opened Chrome; neither
touched the app's data. Play Store was disabled on my AVD after the second run's map request timed out once
behind its background downloads (the retry worked; a failed download stores no tiles).

**Comparison** (`tools/app_check.py`, reports in `journal/2026-11-28-the-app-on-the-emulator/`): the app's
`osm_quests` against main's installed engine (jar of 11-26, not rebuilt), run on the API's answer for the same
tiles plus 20 m, fetched 16-26 s after the app's download, `--today` the app's download time on the device clock,
in the device's zone, on a city that is exactly the tile box with no `countryCodes` (gated by box and position as
the app). The app's stored elements and the API answer had the same ids and versions in all three runs (the
API's extra relations are exactly the `ignoreRelation` ones: 7, 19, 80), so no edit fell between the downloads.

| run | box (z16 tiles) | app | engine | quest types | notes |
|---|---|---:|---:|---:|---|
| Elora ON, south edge | 2 x 3, 1.1 km² | 101 | 101 | 26 | 2 open, no quest at them, no note quest |
| Elora ON, downtown | 2 x 4, 1.5 km² | 1,921 | 1,920 | 80 | none; 2 relation quests |
| Worpswede DE | 3 x 4, 1.6 km² | 1,295 | 1,295 | 57 | 4 open: 10 quests at their positions, 3 note quests |

Every quest the two share sits at the same position (to 1e-7 degrees). Worpswede exercises note hiding: the app
holds 10 quests whose 6-decimal position equals an open note's (hidden on its map); the engine with `--notes`
hides exactly those 10, and both make 3 note quests of the 4 notes.

**The one difference: AddHousenumber, way 1446014097** (a `building=house` straddling the downtown box's north
edge, centre 7 cm inside). The app has the quest, the engine does not. Found by bisection: with
`-Dopenquests.areaPaddingM` 500, 700 or 900 the engine has it, with 600, 800 or 1000 not, on the very same map
data (8,970 nodes, 1,044 ways, 3 relations each time); stripping the address of one node, 4023789699 (30 m west
of the house), brings it back. Cause, in SC itself:
- Step 4 of `AddHousenumber.getApplicableElements` asks a `LatLonRaster(mapData.boundingBox, 0.0005)` for the
  address nodes in the cells the house's bounds touch, then `isInMultipolygon`. The raster's cells start at the
  map data's south-west corner, so which nodes come back depends on the box.
- `SphericalEarthMath.kt` `isInPolygon` (lines 397-424) counts a ray that passes exactly through a polygon's
  lowest vertex as one crossing: node 4023789699 has exactly the latitude of the house's southern vertex
  (43.6916530), lies west of it, and so tests as inside the house.
- In the app's raster (origin = the padded tile box, lon -80.4365772) the node is in cell 13 and the house starts
  in cell 14: never tested, quest kept. In the engine's (origin = the city box padded by 1 km) both are in cell
  38: tested, "inside", quest dropped. The cell numbers for every padding tried match the bisection exactly.
So it is neither an edit nor an engine bug: SC's answer for this house depends on where the download box starts,
and any box (a phone's, ours) is one sample of it. Upstream bug worth reporting (the vertex case in
`isInPolygon`). For the counts it is noise: one building in 147.

**Not exercised by these boxes** (so "not checked", not "matches"): a quest hidden at a note position in Ontario;
a relation whose members were not all downloaded (the 2 relation quests had their members); a `CA-*`-only or
`DE`-excluded quest whose box gating differs from position gating; default-enabled types (the table holds every
type, so this rule is checked from source only: `VisibleEditTypeController.isVisible`); a box that the API
splits as too big. Locale: the app ran in en-CA like the engine, so the feature-dictionary quests (66
CheckShopExistence, 69 AddOpeningHours in Elora) say nothing about other locales.

Left: the AVD `sc-appcheck` (deleted at the end, see below) and `%TEMP%/sc-v64.1-emu` (the built checkout, 112 MB
APK; scratch, kept for a rerun).

## The engine on the app's own box: 3,317 of 3,317 (19:40)

`app_check.py engine` now also runs the engine with the area quests' box as the app's
(`-Dopenquests.areaPaddingM` = SC's 20 m at 225°/45°, 14.142 m per axis, converted to the engine's 111,320 m per
degree: 14.158), and `compare` reports it. Result, all three runs: **app and engine identical, 101/101, 1,921/1,921,
1,295/1,295**; the downtown run's report names AddHousenumber way/1446014097 as box-dependent (the 1 km box lacks
it). So the one difference is the box, and the cause above is shown, not only computed. The same raster origin
makes the engine's own AddHousenumber and AddIsAmenityIndoor (both `LatLonRaster(mapData.boundingBox, 0.0005)`)
depend on how the engine cuts its map data, city or world cell: worth knowing for check 2 (pipeline vs direct run).

The two relation quests of the downtown run (AddParkingAccess, AddParkingType on multipolygon 10316211) had both
member ways downloaded, so the incomplete-relation rule was not exercised. Engine heap 4 GB (`maxHeap=4096 MB`).

## Cleanup (19:45)

- My emulator stopped (`adb -s emulator-5556 emu kill`); the AVD `sc-appcheck` deleted. `mapsme-fork-watch`
  (port 5580) is another session's and still runs.
- The owner's `Medium_Phone.avd`: started once `-read-only` at 18:06, the install failed for space, nothing was
  added. Its `userdata-qemu.img.qcow2`, `sdcard.img.qcow2` and `encryptionkey.img.qcow2` nevertheless show mtime
  11-28 18:06 (the boot said "starting from scratch: different renderer configured"); whether `-read-only` only
  touched them or wrote is not known.
- Gradle: `./gradlew --stop` at 18:16 stopped three 9.7.1 daemons. Their logs (`~/.gradle/daemon/9.7.1/`): mine
  (`%TEMP%/sc-v64.1-emu`), and two of the oracle session's (`%LOCALAPPDATA%/sc-oracle/sc-v64.1`): 43708 had already
  ended its single-use build at 18:15, 11064 was idle (health checks only). No build was cut short; the oracle
  session started new builds at 18:18 and 18:42. Lesson: never `--stop` while another session uses the same Gradle
  version; stop one's own daemon by PID.
- `%TEMP%/appcheck/` holds the work directories (app databases, API answers, engine runs) and the bisection scripts.
