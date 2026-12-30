# Handoff: sc-open-quests

Read first. This file holds only what is live, **rewritten in place** (never appended to); every item says "as of"
when it was last true. The story behind each item is in [journal/](journal/README.md). What the project is for:
[README.md](README.md), "Goals" (the original brief, verbatim). Release 1 = daily world updates with 30 published days,
12-01 the earliest date (owner, 11-24); release 2 = the world's monthly backfill
([journal/2026-11-16-release-goals.md](journal/2026-11-16-release-goals.md)). Standing rule: anything published counts
every quest, never an easier subset (DESIGN.md, "Don't").

## Now

- **The world dailies run on their own: 12-10 to 12-16 each in one unattended run, gates all PASS (12-16 +18) (as of
  12-16 17:55).** 12-16 took 10,400 s instead of the usual 7,400-8,400, because it compacted pack 38 (1,544 s); its
  publish ended 18:02, 0 mismatches. 198 GiB free at 17:47. 12-08 to 12-10, held for memory and caught up by hand:
  [journal/2026-12-08-the-gate-not-now-for-memory.md](journal/2026-12-08-the-gate-not-now-for-memory.md). Checked
  12-16 18:35: steps 3-6 of the speed queue are not in; the QoS trial cannot tell (Next 3).
- **Caught up: 12-06 and 12-07 published (16:50, 18:11) with two fixes installed 12-07 (as of 12-07 18:15).** The count in pieces (merge 0233cdb4f): 12-06 had stopped three times for memory in `place_counts.expand`; now about 8 M rows at a time, peak 8.6 GiB, `counts: count files` 218 s (202-210 before). Empty reads (merge 42aaa9177): a tier 2 group whose read finds no tile adds no rows and runs no engine (12-07, f71, a Yukon box). Gates PASS: 12-06 +11, 12-07 +11. Way back for either: `git revert -m 1` of its merge. 12-05 and 12-06 also stopped for commit charge beside many Claude sessions (60, about 26 GB); the engine room still reserves no room for the loop's own peaks. [journal/2026-12-06-the-day-stopped-for-memory-in-the-count.md](journal/2026-12-06-the-day-stopped-for-memory-in-the-count.md)
- **World dailies on the new world (as of 12-07 18:15): 12-02 to 12-07 done, gates PASS (+11, +11, +11, +14, +11,
  +11), 12-07 published 18:11; the old world's `world.bin` files are deleted (no way back to world-1101).** Live world
  `.scratch/planet/world-2026-11-18.0`, generation 32; task `kk-SCOpenQuests-planetstore` (schedule, logs, healthy
  lines: [OPERATING.md](OPERATING.md)). 12-02's day stopped once at `loc check` on 30 nodes the Europe clip had
  filled from the live API; the clip was repaired and osm-extracts fixed (ffc5a61), both on the owner's word.
  **Disk: 215.6 GiB free at 12-04 09:00** (a day needs 115; 52.7 freed 12-04 00:42; also gone 12-03: `rectgroups`, `storecheck`, P3's rehearsal data).
  The switch's checks are all done: the new `docs/places` is live (deployed 12-02 16:54Z), and the old
  `world-places/files/` and `geo/` are deleted (12-04 01:25). A stopped day resumes at
  its markers; PAUSE stops a running day at its next step, a HOLD takes no day
  ([design/topics/the-world-day-resumable.md](design/topics/the-world-day-resumable.md)). Loop rules:
  [design/topics/the-world-loop-in-rust-what-it-must-keep.md](design/topics/the-world-loop-in-rust-what-it-must-keep.md).
  [journal/2026-12-03-computer-science-and-statistics-for-speed.md](journal/2026-12-03-computer-science-and-statistics-for-speed.md)
- **Checks against StreetComplete (as of 11-28 20:10; owner chose "a").** Merged into main: `tools/oracle_check.py`
  (SC's own classes against the engine; four cities equal for all 52 custom and 140 filter quests) and
  `tools/app_check.py` (the real app in the emulator against the engine; 3,317 of 3,317). Neither runs on its own yet;
  their follow-ups are in BACKLOG. **`gate-beyond-europe` merges after the 12-01 switch** (owner): branch head
  558674fcd, worktree `.claude/worktrees/agent-ac85a897205a71a0d` (keep), `.scratch/gbe` 6 GB (keep); then seed the
  `gate-world` clip, a week report-only, then `"mode": "gate"`; its design topic lists the open decisions. Oracle
  checkout and runs in `~/AppData/Local/sc-oracle` (1.7 GB).
  [design/topics/checking-counts-against-streetcomplete.md](design/topics/checking-counts-against-streetcomplete.md)
- **The other tasks (as of 12-01):** their schedule and logs are in [OPERATING.md](OPERATING.md), "The daily picture".
  Live: the Overture watcher has said since 11-27 that 11-18.0 is staged; nothing new expected before 12-16.0.
  `kk-SCOpenQuests-d1window` is gone (checked 12-01). `kk-SCOpenQuests-planet` and the planet job are gone (as of
  12-03 18:30; owner: not needed), with the loop's no-op 8 h wait for it, live from the next run. **Whole suite
  not green on the final tree: 2 tests fail for disk (34 GiB free); rerun at 40 or more.**
  [journal/2026-12-03-the-planet-job-archived.md](journal/2026-12-03-the-planet-job-archived.md)
  **Keep `data/cities.paused`** (owner 11-27) until that clean-up; note
  that `WD.quiet` has waited for nothing since 11-27, so the file now guards only the legacy `backfill_history`, and
  the loop still reads `logs/scheduler.log` (keep it too).
  [journal/2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md](journal/2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md)
- **Rust port of the world day: measured on 12-16's diff (as of 12-16 18:15); owner, 12-16 about 18:10: "Finish the port", and 21:19, after the backfill was settled as monthly: "after finish the port we will measure some more".**
  Branch `rust-world-day`, worktree `../sc-open-quests-rust-day`, main merged in 12-16; sixteen steps behind
  `SCOQ_RUST_*=0`. **The main loop is begun (12-16 23:00)** in its own worktree `../sc-open-quests-rust-loop` (branch
  `rust-world-loop`, `tilestore/src/day/`): engine room, markers, launcher done; next `finish`, then `prepare`, the state
  machine, QoS (topic §9). 12-16's shadow ended itself for disk before its results (12-18's
  did not, below). On 12-16, prepare to the end of tier 2's recount: **Rust 7,687 s, Python 7,199**; the engine files
  alone 2,222 against 232 (tested alone 37 s against 18, not by `engfiles`' own code; the rest not explained); the rest 5,465 against 6,967. Peak memory outside the engines 20.6 GiB
  against 29.0.
  **The first whole shadow day ran 12-18 with equal results (as of 12-19 16:45):** 404 compared, none differ but three in how
  the places are numbered only. Rust 6,823 s, Python 6,780: no faster yet; memory outside the engines 20.5 GiB against
  29.0. The task is deleted.
  **The slow steps (as of 12-21 04:10; owner, 12-21: "do all of that please"):** `rust-world-day` (fadd1269c, not pushed)
  has main as of 12-21 00:13. Engine files: about 4 s against Python's 12 (the shadow's 207 s were Python's, put in by
  `shadowday.py`). Member ways: 23 s against 122-128, equal arrays. Tier 1's rewrite: about twice Python's speed on copies;
  the shadow's 310 s did not come back, **cause open**; `tilestore rows` now logs finding and writing apart. No shadow day has
  run with any of this. Story: `journal/2026-12-21-the-rust-ports-slow-steps.md` on that branch.
  **The second whole shadow day, 12-24, equal and Rust 15% faster (as of 12-24 18:05):** 404 results, none differ but six
  in how places are numbered. Prepare + update + finish: Rust 4,761 s, Python 5,632 (12-18: 6,823 / 6,780). Tier 2's
  engines alone (the same Java) 906 against 1,396, so without them 3,855 against 4,236. Fixed: engine files 15 / 19 s
  (12-18 207 / 19). Still slower in Rust: member ways 104 / 54, store context after 329 / 205, tier 2 reads 1,328 /
  1,176, tier 1's rewrite 169 / 146 (its find/write split did not reach the kept logs). Memory outside the engines 19.7
  GiB against 29.9; disk low 91.9 GiB. The task is deleted. Next for the port: the main loop (`rust-world-loop`), then
  more shadow days; owner, 12-16: "after finish the port we will measure some more".
  **The faster way lookup is on main's live loop (installed 12-23 18:20, owner 12-21: "yes install"); first day 12-24
  passed, and 12-25 and 12-26 too (as of 12-27 13:10).** Merge 1bf8d6899 (98ca0b086 alone). Old ways / member ways,
  seconds: 12-24 27 / 54 (the shadow day had warmed the cache), 12-25 51 / 66, 12-26 52 / 74; before it, 12-20 to 12-23
  143, 42, 165, 165 / 125, 83, 142, 110. Gates PASS +15, +14, +14. `ways.json` is not kept (the day's work is deleted).
  Way back: `git revert -m 1 1bf8d6899` and `cargo build --release` in `tilestore/`, or
  `.scratch/engine-back/tilestore-before-ways-1223.exe` over `tilestore/target/release/tilestore.exe`.
  When `rust-world-day` merges a main that has the v65.1 repin: `cover.rs` `container_kind` follows 2d21dd314 (topic §8, end).
  Order: 1. a whole shadow day (done 12-18); 2. the main loop (`notes_table` and `open_keys`
  done 12-16, the rehearsal day equal in 6,947 files); 3. whole shadow days
  with equal results (at least 130 GiB above the 48 floor free at the start); 4. the merge. **Merged only once the whole
  world day is in Rust (owner, 11-28)**. Keep `.scratch/r1/eu`; the worktree's `.scratch` holds junctions into main's
  (`r1`, `world-places`): unlink them, never delete through them. What is left of the port:
  [design/topics/the-world-loop-in-rust-what-it-must-keep.md](design/topics/the-world-loop-in-rust-what-it-must-keep.md) §8, §9.
  [journal/2026-12-16-the-rust-port-measured.md](journal/2026-12-16-the-rust-port-measured.md)
- **The 613,000 small engine files removed: installed 12-17 19:10, first day 12-18 (as of 12-17 19:15).** Merge
  b1cf9c81a. Smoke of the installed engine (f10, f60, 12-17 22:54): equal. The new engine proven on old files and on the inline form against the live one (equal; heap within 10%);
  Python 556 passed; engine 121, none failed, data-bound ones run where their data is (a CRLF checkout fails
  CountryMetadata, not the engine). Check 12-18's day: `finish: tier 2 engine` and the files' writing (about 7 min
  less expected), no engine failed for memory. Way back: `SCOQ_INLINE_BOXES=0`, or revert the merge and copy
  `.scratch/engine-back/before-inline-1217` over `engine/build/install/sc-open-quests-engine`
  (then `engine_guard.py neutral`, since 12-19 the guard refuses the old engine, `20803c52f7cb`, without it). `rust-world-day` merges
  main after the shadow day; `engfiles.rs` then follows the inline form.
  [journal/2026-12-16-the-rust-port-measured.md](journal/2026-12-16-the-rust-port-measured.md)
- **Worktrees (as of 11-30):** `.claude/worktrees/agent-a9b152efd4c2e1246` (P3's; its rehearsal data deleted 12-03), `.claude/worktrees/agent-ac85a897205a71a0d` (`gate-beyond-europe`, merges after 12-01),
  `../sc-open-quests-place-ids` (branch `place-ids`, merged), `../sc-open-quests-rust-day` (`rust-world-day`),
  `../sc-open-quests-rust-loop` (`rust-world-loop`, 12-16). Leave all five.

- **The backfill's parts are being built (as of 12-18 18:40: the PC's failed hibernation on 12-17 stopped the agents, resumed 18:35 with heavy work until 12-19 14:00; first written 12-16 22:45; owner, 22:31: "work autonomously to do all those").** Three
  agents of the session "World monthly backfill plan", each on its own branch, none merged: `sc-v65.1` (the repin; stays
  on its branch until the 01-01 gap, since a new quests file on main stops the loop), `world-months` (the driver; merged
  12-22), `world-months-site` (the site's months). Heavy work only until 12-17 11:15, then
  again after the publish; 170 GiB free left for the shadow day. If restarted: read the branches' logs; the design is
  [design/topics/the-worlds-monthly-backfill.md](design/topics/the-worlds-monthly-backfill.md).
- **Speed step 6, the paired tier 2 on by default (installed 12-21 18:45), passed on 12-22's day (as of 12-22 18:40).**
  Merge 0aa8e7df1: the empty-read fix (0f1f89ec8) and the default (fc234967b: unset `SCOQ_T2_PAIRED` means paired, `=0` the
  two phases). Way back: `git revert fc234967b` (keeps the fix). 12-22: gate PASS +16, published 17:28; tier 2's engines
  40,416 CPU s on 22,691 MB, 1.78 s/MB against 12-21's 2.51 (-29%); reads + engine 1,170 + 1,529 = 2,699 s against
  817 + 2,354. The day took 8,429 s for the store's big compaction (1,283 s, three packs into one of 74 GB, as 12-16's
  1,544). Free disk is not logged within the day; 234 GiB at its end.
- **Speed step 5, the engine with job lists (installed 12-20 19:12), passed on 12-21's day.** Engine `8f45cf9e70b4`
  declared count-neutral (f3055dd16). Way back, with step 6 reverted first: copy `.scratch/engine-back/before-paired-1220`
  over `engine/build/install/sc-open-quests-engine` and `git revert -m 1 210c40c43`.
- **Speed step 4, the engine guard, installed 12-19 18:25, checked on 12-20's day: passed (as of 12-20 18:25).** Merge
  c931bfa7b; the log said `engine guard: the installed engine aa231f22fb49 is the one ... was seeded with`, gate PASS +17,
  published 17:02, day 6,844 s. Way back: `ENGINE-GUARD-OFF` in `.scratch/planet-cut/` (its text the reason), or
  `git revert -m 1 c931bfa7b`. Every installed engine change, a way back too, needs its `engine_guard.py neutral` line
  in the same HOLD (OPERATING.md section 5).
- **Speed step 3 installed 12-18 18:27, checked on 12-19's day: passed (as of 12-19 18:30).** Gate PASS +18, published
  17:05, day 7,035 s; tier 2 reads 942 s against 12-18's 2,548, tier 2 engine 1,794 against 695 (reads and
  engines overlap: together 2,736 against 3,243). Way back: `TILESTORE_READ_INDEX=load`, `TILESTORE_READ_PAYLOADS=serial`, or
  copy `.scratch/speed/tilestore-before-read-order.exe` over `tilestore/target/release/tilestore.exe` and
  `git revert -m 1 9be6aec1a`.
- **The v65.1 repin: second half done; Java 25's one difference is its newer time-zone data, the engines are not
  slower (as of 12-29 19:40).** All
  four packages over 14 days, no yank, no advisory, no SC newer than v65.1. The real registry equals the provisional one
  in every quest (committed). **osmfeatures 9.0.0 and osm-opening-hours 0.5.0 are compiled for Java 25**, the engine ran
  on Android Studio's Java 21. **Owner, 12-29 about 10:30: "A, after a shadow day first"**: Java 25 at 01-01 only if a
  shadow day on it matches the live day and is not slower.
  - **Branch `sc-v65.1-jdk25`** (worktree `../sc-open-quests-v65.1` is on it; 6fcaa21ad): SC v65.1's exact versions,
    and every engine launcher on **Temurin 25.0.5.1+2 at `C:\Users\kk\.jdks\temurin-25.0.5.1`** (newest Java 25 over
    14 days, sha256 checked); Gradle 8.14 stays on the jbr (`run.py` `BUILD_JAVA_HOME`), `tasks.test` runs on 25.
    Tests: engine 124 (2 skipped), pytest 620 + 3 skipped, test_qos 13; oracle PASS in Guelph, Bremerhaven, Matsuyama
    and verify runs on Bremen (with the Gradle-provisioned 25); identical counts to the Java 21 engine in 55 cities.
    `sc-v65.1` itself is the fallback (B: 8.0.0 / 0.4.0 with the shim, on 21; tests and oracle pass).
  - **Shadow days: task `kk-SCOpenQuests-jdkshadow`, 12-29 and 12-30 at 11:26** (`tools/stream/tilecheck/jdkshadow.py
    all`, on main, ca40d746a): main's day with the engines on that Temurin 25 on a hard-linked copy (needs 165 GiB free,
    uses about 111; ends by 14:15), then it watches the live day; `.scratch/jdk-shadow-out/<day>/report.json` about
    17:30, `shadow.log` beside it. **Pass (owner, 12-29 about 19:50, "Java 25 if 12-30 agrees"):** every published
    count equal (by place), the rows that differ only in `due` and only in the groups with a changed zone (f108, f17,
    f34, f36, f53, f54, f61, f71, f86, f88, f92), every java.exe Temurin 25, the engine steps not slower (tier 1 / tier 2
    / note engines against the live day, read beside the Java 21 shadows' own gap). Pass: merge `sc-v65.1-jdk25` on
    01-01; else `sc-v65.1`. If `.scratch/jdk-shadow` is there after 14:20, delete it (hard links); a
    HOLD naming jdkshadow.py means live files moved: look before lifting it. Delete the task after 12-30.
  - **12-29's shadow: counts equal; rows differ in f36, f61, f92; finish +4.9 %.** Every published count equal by place;
    4 results differ only in place numbering; f36 (Spain/Portugal/Morocco), f61 (BC, Alaska) and f92 (Alberta) differ
    in row content. Finish 5097 s against 4859; java only Temurin 25; disk low 83 GiB.
  - **Why the rows differ (12-29 evening, found):** Temurin 25.0.5.1 carries **tzdata 2026f**, the jbr **2025b**. In
    2026f BC, Alberta, Manitoba, NWT stay on summer time after 2026-11-01, Morocco and Western Sahara are on UTC+0
    from 2026-09-20, Cuba stops falling back (every zone's transitions 2015-2032 dumped from both Javas; nothing else
    differs but Chisinau's transitions 2022-2031, an hour apart). The engine on BC and Alberta (11-24 extracts, the
    world day's clock) on both Javas: 909 and 1,139 rows of 3.43 M differ, **only `due`, by exactly one day**, in November
    (4 in May) 2027-2058 (AddRoadSurface, AddPathSurface, AddWayLit, ...); no row added, dropped or moved. **Control:**
    BC with every city on America/Los_Angeles (unchanged) is equal on both Javas. 11 of the 128 groups have a cell in a
    changed zone; f36, f61, f92 are among them. The Europe gate's four
    regions on the same clip: 35.7 M rows equal, 21 against 25 and 21 against 21. So Java 25 is not wrong; Java 21's
    zone rules are older. The jbr floats with Android Studio: its next update could move the same rows (the engine
    guard hashes the jar, not the JVM). The cutover reseeds the world, so after 01-01 every row has one set of rules.
  - **Why slower:** not the engine. The Europe gate's regions alternated 21, 25, 21, 25 on an idle machine: 255, 247,
    256, 266 s, heap peaks no higher on 25; the Java 21 Rust shadows' java peaks were 19.7 and 22.5 GiB against this
    shadow's 17.0. The shadow's slow steps are Python's, and the Java 21 Rust shadows (12-18,
    12-24) were as slow in them against their live days (note engines 207 / 166 and 189 / 165, tier 1 rewrite 310 /
    147 and 169 / 146): a shadow runs first, on a cold cache. Results in `.scratch/jdk-ab/` (about 5 GB; delete after
    01-01).
  - **For 12-30 the compare names where rows differ** (per file each field alone, the rows by quest index; smoke-tested
    on 12-29's copy, 5 min). Expected: `due` only, in the groups above.
  - **01-01, in order** (the switch is after that day's publish): HOLD before the merge, drop main's uncommitted
    `docs/data/sc-releases.json`, merge `sc-v65.1-jdk25` (or `sc-v65.1` if a shadow failed), the `world-versions.json`
    line if the site's months are merged, installDist and tests, **one engine run on the loop's own Java**, `cutover` (its
    "cities differing" is the repin), the driver's `init` after, close issue 6; the memory note on the JDK then. The
    list: the branch's design/topics/repin-to-streetcomplete-v65-1.md. The tier 2 recount rule follows v65's wider
    building filter (2d21dd314). **The Rust branches follow:** `cover.rs` the same rule, and `rust-world-loop`'s
    `tilestore/src/day/engine.rs` defaults `JAVA_HOME` to the jbr (line 76): Temurin 25 when it merges after 01-01.
  Upstream bug confirmed (12-18 23:30; SC PR 7412): `hasAnySupportedBicycleServices()` reads bare `pump`/`tools`/...
  keys, so every repair station is asked. The owner's comment is public on that PR (12-18 23:38); no answer yet (as of 12-19
  04:00), an issue is the fallback. We keep counting as the app does. [journal/2026-12-18-repair-station-bug-upstream.md](journal/2026-12-18-repair-station-bug-upstream.md)
- **The month driver is merged (8c0e181dc, 12-22 18:35, owner 12-20); nothing runs its `init` before 01-01.**
  `tools/world_months.py`: trim, cut, run, sum, check; on Berlin at 2017-01, 2020-01, 2026-09 no number differs from the
  old order. Tests: 621 passed on main, 1 skipped; its own 28. Its changes to `world_cells.py` and `place_counts.py` are
  new options, the defaults as before. Planet estimate: trim 1-2 h, cut 2.5-10 h with **about 250 GB at the end of stage
  1** (`WORLD_CELLS_MAX_OUTPUTS=6` if tight), then about 125 GB; 118 months in 9-18 days of gap.
  `journal/2026-12-17-the-month-driver.md`; the Berlin proof's files in `.scratch/months-proof-berlin/`.
  **The history comes as a stream from osm-extracts (owner, 12-21: "ok agree on A"; built 2895aff there, as of 12-21 00:30):**
  ask first, `python osm_extracts.py stream planet-history --info` (yymmdd, bytes, md5), then in **bash**
  `python <osm-extracts>/osm_extracts.py stream planet-history --date YYMMDD | python tools/world_months.py trim
  --history - --expect-bytes N --expect-md5 M`. Proven on Berlin's file only; a killed stream starts over, a dropped
  connection does not. The dump of 12-14 is 166.3 GB.

- **The site's months are built, nothing live (as of 12-18 19:20).** Branch `world-months-site` (3faef88e1, main merged
  in, worktree `../sc-open-quests-months-site`; 22 tests of its own, whole suite 575 passed, browser checks 29 + 62 ok):
  `tools/world_publish_months.py` (build, verify, upload only with `--cap`, check, hide), `months/<id[:2]>/<id>.json`,
  a `months` block in latest.json only once a round is up, `config/world-versions.json` (which SC version counted which
  days; the repin adds 65.1 from 2027-01-01). A round is about 970k writes, about $4.50. Merge only on the owner's word
  or in a gap: it changes `docs/app.js`, which deploys by itself. Seen on its screenshots, already on the live site: the
  chart's y axis cuts the first digit of 8-digit labels ("25,000,000" reads "5,000,000"), the hero tile cuts 8 digits.

- **Similar places on a place's page: built and checked on its branch, nothing live (as of 12-30 17:35; owner:
  "Build now, live after 01-01").** Branch `similar-places` (5ed9012b0), worktree `../sc-open-quests-similar`: a block
  under the heading (what the outline is, the same-name places inside and above, one outline read as one, the next
  larger place with the share), "Pilot cities" for "Cities with history"; no nearby list. Site files and the two
  browser checks only; both pass (`check_site.py` 22 ok, `check_world.py` 64 ok), and the head was seen with sc-data's
  numbers for Moscow, Paris and Los Angeles. The numbers read each linked place's own `place/` file: one more request
  a page view. **To do: merge after the 01-01 cutover's first clean day, in a loop gap (it deploys by itself);**
  `world-months-site` changes `docs/app.js` too, the second to merge rebases and reruns both checks. Later, with a
  name layer rebuild: km² and `local_type`.
  [design/topics/city-outlines-stay-administrative-the-display-changes.md](design/topics/city-outlines-stay-administrative-the-display-changes.md)

## Waiting on the owner

- **The engine guard refuses with a log line and no STOPPED (as of 12-19; installed that way).** The topic had said
  "STOPPED, like a new quests file"; the builder's brief said otherwise. Say if STOPPED is wanted.
- **Read the new docs (as of 12-01 15:45).** [OPERATING.md](OPERATING.md), [CONTRIBUTING.md](CONTRIBUTING.md) and
  `contributing/`; look at the Mermaid diagrams on GitHub (not render-checked). Eight code findings, not changed, are
  at the end of [journal/2026-12-01-documentation-as-a-project.md](journal/2026-12-01-documentation-as-a-project.md)
  (e.g. the text sort of `v*.json` in `notes_day`/`stream`; a new city before a reseed breaks the publish). Docs for
  data reusers and site visitors: not now (owner, BACKLOG). In a gap: `python -m pytest --collect-only -q` finds the
  same tests under the new `pytest.ini`.
- **Glance at the share-preview Worker's requests and CPU** in the Cloudflare dashboard over the first days (as of
  11-27 20:40; $5 limit, past it the home page fails with error 1103).

## Next, in order

- **The world's monthly backfill (release 2): decided 12-16, nothing built yet (as of 12-16 18:55).** Before 01-01: the
  v65.1 repin, the month driver (its own copy of engine and quests), the per-month check, the site's monthly points, an
  engine count of Berlin from a trimmed history file. After the 01-01 switch and a clean day: download and trim the
  planet history, measure its size, one cut of 128 files (peak about 230 GiB, then 116), the planet canary, then
  Januaries 2017-2026, then halving the gaps. It should end before the 02-01 switch, which has no room beside the files.
  The Rust shadow days (178 GiB free) go before the cut or after the backfill. 262.6 GiB free after the leftovers went.
  [journal/2026-12-16-the-backfill-talk.md](journal/2026-12-16-the-backfill-talk.md)
0. **The world's state checkpoint: done (as of 12-05 21:35).** `2026-12-05: whole` in
   `r2:sc-open-quests-archive/state/` (world-2026-11-18.0, 52.7 GiB of rows, 46 min); local links removed; HOLD lifted
   21:35. Next one due early January (OPERATING.md, "The world state checkpoint (monthly)").
   [journal/2026-12-05-architecture-history.md](journal/2026-12-05-architecture-history.md)
1. **The checks on a clean world day, not done yet (as of 11-30):** take 11-28 (not resumed, qos `default`; 11-26
   and 11-27 resumed and write no steps.json). The list "To check on the first world day after the HOLD is lifted"
   (the four speed-ups installed 11-26: engine room waits, `points` seconds, timers, the day's wall against 11-25's
   12,643 s), then `rename_places.py check`.
   [journal/2026-11-26-performance-review-of-the-traces-and-logs.md](journal/2026-11-26-performance-review-of-the-traces-and-logs.md)
2. **Merge branch `horizon-guard`, now unblocked; no longer urgent (as of 12-01 23:40).** The switch went through, so
   the live world-2026-11-18.0 ends 2027-02-03 (warns from 01-27), not world-1101's 2027-01-04.
   29 tests; merged cleanly onto main at 11-27. Open: days joined from the old world after a late
   switch are judged by the new seed. [journal/2026-11-27-the-horizon-guard.md](journal/2026-11-27-the-horizon-guard.md) (on the branch)
3. **The power-throttling trial is over, judged 12-16: "cannot tell"** (7 `high` and 12 `default` days; no phase clear of
   the spread between days). It runs on `default`. Left: osmium-windows-fast's README "Cause 3".
   [design/topics/the-world-day-off-power-throttling.md](design/topics/the-world-day-off-power-throttling.md)
4. **Release day (12-01 at the earliest):** redraw the share card (`python design/project_card.py && python
   design/render_share_card.py`, in a loop gap), look at `docs/img/share-card.png`, commit. From then on the 11:15
   `site` run redraws it when the world has a day in a later month (first automatic redraw 12-02, headless Edge
   under Task Scheduler unchecked) (as of 11-27).
   [journal/2026-11-10-idea-share-previews-for-links.md](journal/2026-11-10-idea-share-previews-for-links.md)
5. **Share previews, after the 12-01 switch (as of 11-27 20:20):** rerun `node cloudflare/test/parity.mjs docs
   https://sc-data.comentality.com/` (4,091 of 4,091 on 11-27). Live since 11-27; the daily `site` run deploys the
   Worker (`wrangler.jsonc`), the way back is `wrangler.static.jsonc` (`cloudflare/README.md`, "Share previews").
6. **The city run's clean-up, after the 12-01 switch** (its condition is met: 11-27 to 11-30 published cleanly; as of
   11-30). "docs/ and config/ are as deployed; nothing to do", no data commit: `run.py`'s `update`/`download`/`count`/`backfill`, their tests,
   `schedule-add.ps1`, README's Scheduling part, `WD.quiet`'s wait and `data/cities.paused` (owner, 11-26: "handoff
   the further cleanup"). **Also (owner, 12-01 19:43):**
   `planet_store_day.daily_run_going()` and its 3 h wait (it reads the dead task's `logs/scheduler.log`, unguarded: the
   file deleted first crashes the loop at start), then `logs/scheduler.log`; the rest of rule L2 in the Rust-loop
   topic, and the tests that patch it (`test_loop_hazards`, `test_loop_rules`).
   **The planet part is done (as of 12-03; owner: not needed):** task, `run.py planet`, `monthly_going()` removed.
   Left for this clean-up: `"cadence": "weekly"` (`region_cadence`, `regions_by_cadence`), which nothing counts now.
   [journal/2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md](journal/2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md)
7. **Overture 12-16.0, the first unattended monthly release:** the watcher prepares it (`narrow`, `propose`, `auto`, the
   judge: `claude-opus-5-5` at high effort), the operator gets only exceptions; switch on 2027-01-01 (as of 11-26; owner,
   about 12:05: "on first of the month we switch it").
   [journal/2026-11-26-the-overture-release-tool.md](journal/2026-11-26-the-overture-release-tool.md)
8. **The Map tab as a navigation tool, after the 12-01 switch** (as of 11-27; owner chose it 10:45): Overture outlines
   down to cities as one PMTiles file on sc-data, MapLibre, a tap gives the chain of places. Its sentence was reworded
   on 12-01 (owner): "the 147 cities with … history back to 2017; other places are counted daily". Design:
   [design/topics/the-map-tab-a-navigation-tool.md](design/topics/the-map-tab-a-navigation-tool.md)
9. **The engine guard: installed 12-19 (Now).** The loop takes no day on an engine other than the seed's unless it is
   declared count-neutral; the 01-01 cutover records the new world's engine by itself.
   [design/topics/engine-fixes-ride-the-monthly-reseed.md](design/topics/engine-fixes-ride-the-monthly-reseed.md)
10. **The speed plan: built on branches, installed one a day (as of 12-03 10:45; owner, 02:00: "ok go ahead with
    build"; 03:05: a session may install on its own).** On main: `tools/stream/day_model.py` only. The four
    builds of 12-03 are done, worktrees removed, proofs in `.scratch/speed/`, numbers in the journal.
    **The queue, each the one change of its day by OPERATING.md section 5 (HOLD, the old binary or engine saved,
    HOLD deleted whatever happens), never after a failed gate; whoever installs one schedules the next:**
    (1) **Installed 12-04 18:47, checked on 12-05's day: passed.** Merge 7ccba69a7, exe sha256 def6ed85...; gate PASS,
    published; the new timers in every read (new map: index 115 s, payloads 288, relation payloads 174, decode 69 of
    717 s summed; 12-04 655 s without them); f127 still the longest read, 36.6 s (12-04: 23.0), 25 s of it payloads
    over 86,499 tiles, the part (3) targets. Way back: `.scratch/speed/tilestore-before-read-blobs.exe` (a3c49f7e...)
    over `tilestore/target/release/tilestore.exe` and `git revert -m 1 7ccba69a7`.
    (2) **Installed 12-05 20:32: zlib1 as the read's default** (f0190afe7; `SCOQ_READ_BLOBS` unset now passes `--blobs
    zlib1`; rehearsal f13 through rect_rows' own arguments: blobcmp equal on 172 blobs; HOLD 20:31-20:32). Way back:
    `git revert f0190afe7`. `SCOQ_READ_BLOBS=zlib6` also gives the old blobs, but the task (`cmd /c ... python
    tools\stream\planet_store_day.py`) sets no variables and none is set for the user, so a `setx` reaching it is
    untested: prefer the revert. **Check on 12-06's day:** gate PASS, tier 2 reads' `secondsWrite` against 12-05's
    (148 s new, 143 old, summed), the day's disk low point (zlib1 files are about 7% larger until each engine runs).
    Step (3) is scheduled for 12-06 18:45 in that session.
    **Step 2 checked on 12-07's day: passed** (all reads zlib1; secondsWrite 62 / 50 s against zlib6's 148 / 143).
    **Steps 3 (12-18), 4 (12-19) and 5 (12-20) are installed (Now).** Left: 6.
    (5) the engine of `speed-t2-paired` (9e495b869, `jobs --file`): `installDist`, declared count-neutral
    through the guard in the same HOLD, the switch off. Proven 12-03: the merged tree's engine (id
    `c14b37841200`) gives the installed engine's rows, 11 of 11 (`.scratch/speed/merged-engine/`); if `engine/`
    changes first, the id changes and the comparison is run again.
    (6) not before 12-14: `SCOQ_T2_PAIRED` on; it cuts the engines' CPU by a third, the trial's measure (Next 3).
    **Dropped after measuring:** the class-data archive, `-XX:TieredStopAtLevel=1`. **Next to build:** tier 1 and
    the note run in one launch (2c), the batch read, the publish (stage 5).
    [design/topics/speed-after-release-1-the-build-plan.md](design/topics/speed-after-release-1-the-build-plan.md)

## Parked

- **The PC's unclean stops (owner, 12-19): taken as fixed by the display driver of 12-18 (32.0.32031.5009).** If it crashes
  again: read the dumps from an administrator PowerShell.
  [journal/2026-12-19-why-the-pc-stopped.md](journal/2026-12-19-why-the-pc-stopped.md)

One line each in [BACKLOG.md](BACKLOG.md): the world's monthly backfill (release 2) and doing it on several machines,
retiring the Python tile store, a native Windows osmium, the StreetComplete checks' follow-ups, other validators' backlogs, the blog, ended-place pages and
successor links, the performance review's leftovers, the engine's class-data archive, and statistics on a map.

## Where things are

- [journal/](journal/README.md): history, append-only; a code comment citing `HANDOFF, "<phrase>"` resolves with
  `grep -rn '<phrase>' journal/`.
- [DESIGN.md](DESIGN.md): settled design, an index of [design/topics/](design/topics/); `DESIGN.md, "<heading>"`
  resolves there. Not under `docs/`: that folder is the published site.
- [OPERATING.md](OPERATING.md): running, watching, stopping and repairing the world day; the task schedule.
- [BACKLOG.md](BACKLOG.md): parked ideas and later work.
- [REPIN.md](REPIN.md): moving to a new StreetComplete version.
- [DATA-FORMAT.md](DATA-FORMAT.md): the published JSON.
- [HARDWARE.md](HARDWARE.md): hardware for a daily world count (written 11-06).
- [PRIOR-ART.md](PRIOR-ART.md): related work.
- `tools/overture_release.py` and `tools/overture_switch.py`: their docstrings are the procedures.
