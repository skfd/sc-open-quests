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
