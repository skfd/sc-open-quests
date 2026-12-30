# 2026-12-16 18:30: the backfill talk, what was found and proposed

Proposals until the owner answers; nothing was deleted or started.

- **Speed queue:** steps 3-6 are not in. `speed-read-order`, `engine-guard` and `speed-t2-paired` are unmerged, and
  `tilestore.exe` is 12-04's.
- **The power-throttling trial** had not been judged on 12-14. Run now, `day_model.py qos`: "cannot tell: with 7 high and
  12 default days, no phase's pairs across the arms stand clear of the pairs inside an arm".
- **StreetComplete v65.0 (12-15) and v65.1 (12-16) are out;** issue 6, "Repin to StreetComplete v65.1", is open. The
  repin rides the 01-01 switch (design/topics/engine-fixes-ride-the-monthly-reseed.md).
  So the backfill must choose its version. With 64.1 the months meet the dailies since 10-27 without a seam, and the
  series has one step on 01-01. With 65.1 the dailies of 10-27 to 12-31 lie between two 65.1 stretches: two steps.
- **The 4-pass cut and "Januaries first" work against each other:** a January of the world needs all 128 files, so
  with 4 passes every round over the dates needs all four cuts made again.
- **A smaller history file, tried on Berlin** (`berlin-history-261005`, 413.4 MB): `osmium time-filter` to the range
  2017-01-01 to 2027-01-01 leaves 343.2 MB (31 s), and `add_metadata=version+timestamp` 294.6 MB (15 s), 71%.
  Slices at 2017-01-01, 2020-01-01 and 2026-09-01 (12:00Z) from it and from the whole clip are equal, compared as OPL
  with version and timestamp. Not counted by the engine; the planet's ratio is not known.
  At 71% the planet's 170.7 GB would be about 122 GB, and its 128 files about 125 GB.
- **The time-filter reads its input once, so it might run on the download as a stream** and the 171 GB would never lie
  on the disk. Not tried; osm-extracts would need it (it is the only downloader).
- **Disk, 18:31:** 195 GiB free. One cut of all 128 trimmed files: peak about 230 GiB (trimmed planet and files
  together), then about 116 GiB for as long as the months are counted, beside the 115 a world day needs to start.
  So about 55 GiB more must be free for the cut with 20 spare. The Overture switch (net about 112 GB until the old
  world goes) and the Rust shadow days (178 GiB free at the start) do not fit beside it.
- **Docker** (63.6 GB on disk): volumes 39.1 GB, the largest `opbench-full` 18.7, `osmium-windows-fast-data` 9.0,
  `osm-extracts-overpass-ontario` 7.6 (in use). The cut itself runs in Docker. Emulators: `mapsme-fork-watch` 17.4 GB,
  `Medium_Phone` 11.6, `SC_Video` 8.0.

## Corrections and the rest, 18:50

- **The world's own days start 2026-11-01** (its `counts/`); 10-27 above is the first day of the cities' parts. So 64.1
  months through 2026-10 meet the world's dailies without a seam; 65.1 would leave 11-01 to 12-31 between two stretches.
- **Free now: 226.6 GiB,** 31 more than at 18:31; nothing of this session's freed it, cause not looked for.
- **Project leftovers, measured again** (GB in files with no other hard link): `planet/world-1101` 21.4 (2.3 of it
  `counts/`), `planet-cut/oracle-1101` 6.1, `switch/2026-11-18.0` 2.7, `planet-cut/clip-1102` 2.6, `planet/world-places`
  1.3; 34.1 in all. The live world's `plan.json`, `world.json`, `files/*/cities.json` and the head of `places.json` name
  none of them. Without world-1101's `counts/` and `days/`, which would stay: 31.8 GB, 29.6 GiB.
- **The decided 4-pass cut against one trimmed cut** (GiB; the second from Berlin's 71%, so to be measured first):

  | | on disk at the peak | while months are counted | with the 115 a world day needs |
  |---|---:|---:|---:|
  | 4 passes, the history file kept | 201 or more | 201 | 316 |
  | one cut of a trimmed file | 230 | 116 | 231 |

  Free with the leftovers gone: about 256. The first does not fit without Docker and the emulators; the second does.
- **Weekly or monthly:** the dates come coarse to fine, so weekly could follow monthly with the same driver and files.
  The files would then lie through the 02-01 switch too, which has no room beside them.

## Decided (owner, 12-16 about 18:50)

- **Monthly first.** Weekly may follow later.
- **StreetComplete: "latest when we start"** (typed "latestcwhen we start"), not the proposed 64.1. Today that is v65.1. Known cost: the world's
  days 2026-11-01 to 12-31, counted with 64.1, lie between two stretches of the later version.
- **One trimmed cut in January,** after the 01-01 switch, in place of the 4 passes of 12-10.
- **The leftovers deleted now** (18:54): `planet/world-1101` without `counts/` (33 days) and `days/`,
  `planet-cut/oracle-1101`, `planet-cut/clip-1102`, `switch/2026-11-18.0`, `planet/world-places`. Checked before: no
  junction in or into them, no process using them, no live world file naming them. Kept beyond the question:
  `planet/world-places/plan.json` (0.4 MB), which `tests/test_world_tier2.py` reads. 38.6 GB freed, 262.6 GiB free after.
  Emulators and Docker untouched. The one-shot task `kk-SCOpenQuests-backfilltalk` is deleted too.

## Speed step 3 proven again (22:44)

`speed-read-order` with main merged in (768bcdc9b), built, 16 unit tests pass, exe sha256 25a0a39e.... Against the
installed tilestore (def6ed85...), both with `--blobs zlib1` as the day passes it: the 16 rehearsal groups (88 checks) and
14 planet files with 250 random boxes each on 12-16's store (214 checks, every flag combination): **all equal by sha256**.
The 12-03 proof's planet groups had been deleted with `rectgroups`, hence new boxes. Warm, mean seconds a read over the
14 planet files: 1.14 installed, 0.32 new, nearly all of it the mapped index. Small boxes and a warm cache: what a day
saves needs a day on it.

## 12-19, 18:23 to 18:30: speed step 3 checked, step 4 (the engine guard) installed

12-19's day: gate PASS (+18; 20 of 32 cities equal, worst 0.00177%), 7,035 s, published 17:05, 0 mismatches. Step 3's
measure, `finish: tier 2 reads`: 942 s, 12-18 2,548 s. `finish: tier 2 engine` went the other way, 1,794 s against 695:
the loop books the wait to whichever it waits for, so the pair is the fair figure: 2,736 s against 3,243.

Step 4: main merged into `engine-guard` (debfca471; one conflict, rules L30/L31 in the Rust loop's topic, both kept);
147 tests of the touched files passed on the branch and again on main. A first try at 18:24 merged nothing (`git merge -F -`
does not read stdin) and lifted its HOLD; the second, HOLD 18:25:11 to 18:25:32, merged as c931bfa7b. No engine rebuild.

`adopt` is meant for the engine the world was seeded with. The installed one is not literally that: since the seed
(12-01) `engine-inline-boxes` went in on 12-17, proven equal in counts. The record's `why` says this; `status` says `same`
(`aa231f22fb49`). The engine before it is `20803c52f7cb`: going back to it now needs a `neutral` line. `world.json` is otherwise
unchanged; its copy from before is `.scratch/speed/guard-1219/world-before-adopt.json`. The guard refuses with a log line and no
STOPPED, as built; the question to the owner stays open.

## 12-20, 18:23 to 19:15: step 4 checked, speed step 5 (the engine with job lists) installed

12-20's day: `engine guard: the installed engine aa231f22fb49 is the one world-2026-11-18.0 was seeded with` at 14:45,
gate PASS (+17; 21 of 32 cities equal), 6,844 s, published 17:02, 0 mismatches. Tier 2 reads 1,092 s, engine 1,702.

Step 5: main merged into `speed-t2-paired` with no conflict (553f2c8f0); its engine `8f45cf9e70b4` built in the worktree. Tests:
engine 124 (4 skipped, data-bound), pytest over the touched and launcher files 336 (3 skipped). The 12-03 proof had
compared an engine two changes old (`20803c52f7cb`, before the inline boxes), so it was run again against the installed
one (`aa231f22fb49`), both ways it can reach the day:

- `cmp.py` (12-03's script, the new tree swapped in) on the rehearsal day `.scratch/r1/eu` 2026-11-10, each tree through
  its own launchers: tier 2 f13, f12, f15; `jobs --file` with two jobs on f12 against two lone counts; tier 1 f13, f0,
  f6 and f13 without the parts cache; notes f0, f13. All equal (rows with their place sets, side files, quests.json,
  snapshots but for their seconds). 5.6 min. No parts cache this time on either side (12-03's is gone).
- `engineproof.py` (a copy of `inlineproof.py` with both sides on the inline form): every tier 2 group of 12-20,
  generation 49, the installed engine against the new one on the same map data. **127 of 127 equal, 54,949,477 rows**,
  snapshots equal; engines 4,342 against 4,398 s summed, peak heap 7,185 against 7,321 MB. 18:31 to 19:11.

Install, HOLD 19:12:15 to 19:12:52 (`install.sh` there, with its own way back on any failure): the install saved to
`.scratch/engine-back/before-paired-1220` (its id checked), merge 210c40c43, `installDist` in main gave the proven id,
`neutral` declared and committed (f3055dd16), `status` said `neutral`. `SCOQ_T2_PAIRED` is unset: step 6 turns it on.

Owner, 12-20 19:20, asked which evenings for the last two installs before the 01-01 switch: "12-21 step 6, 12-22 months
(Recommended)". Step 6 changes `T2_PAIRED`'s default in `world_day.py`, since the scheduled task passes no variables.

## 12-21, 00:25 to 00:30: the planet history as a stream (osm-extracts 2895aff)

Owner, asked who downloads the history in January, with A = osm-extracts gets a streaming fetch, B = a one-off here: "ok
agree on A". `osm_extracts.py stream planet-history [--date YYMMDD] [--info]`: a weekly dump to stdout, nothing on disk.

- **Berlin's history (413,350,646 bytes) through a local server that ends every connection after 90 MB,** piped into
  `world_months.trim` (branch `world-months`; its `trim` called directly, on a folder without `init`): four connections
  lost, the trimmed file byte-equal to the one from the file on disk (294,561,668 bytes, sha256 ba9628d9...).
- **A server gone for good after 270 MB:** the stream exits 1, `trim` says "not the whole file" and exits 1; only a
  `.part` is left.
- **The real server** (planet-full-history on S3): the first 25 MB, the connection cut by the test after 10 MB, resumed
  with a Range request: equal to one plain request. The newest dump, 261214: 166,278,180,203 bytes; at Berlin's 71.3%
  about 119 GB trimmed.
- Not tried: a whole planet's worth. Its speed is not known, and a killed stream or a wrong MD5 starts over.

## 12-21, about 01:00: the paired tier 2 lacked the empty-read fix

Found by the agent on the Rust port, before step 6 turned it on: `rect_rows_paired` (written 12-03) never got the fix of
12-07 (65bbdea64), so a group whose read finds no tile would have stopped the day. Step 5's proof could not see it: it
launched the engines one at a time, and none of 12-20's 127 groups was empty. The log shows one day with such a read, 12-07.

Fixed on `t2-paired-empty` (0f1f89ec8): the empty side has no engine and no rows, the other runs as a lone engine. Two new
tests fail on the code before it; the suite passes (591, without `test_qos`). With the installed engine on generation 49,
three small groups (empty at both dates, at neither, at the first only): the two phases and the pair give the same rows.

## 12-21 04:10: the Rust port's slow steps reported and checked

The agent's report is `journal/2026-12-21-the-rust-ports-slow-steps.md` on `rust-world-day`. Checked here: `cargo test` 26
passed; main's `tilestore ways` against the branch's on 179,264 ways of generation 49 picked at random (631 of them absent):
six arrays equal byte for byte, 5.8 s for the branch, run first, 15.1 for main, run second. 98ca0b086 alone applies clean to
main (`git merge-tree`), and `t2-paired-empty` merges clean into the branch. Not repeated here: the whole pytest suite (654
passed, the agent's run), the engine files and the rewrite's timings. Putting 98ca0b086 on main is asked of the owner.

## 12-21 13:50: the faster way lookup goes on the live loop on 12-23

Owner, 12-21: "yes install". 98ca0b086 picked alone onto main as `ways-side-by-side`. Tests on it: `cargo test` 17, pytest 604
passed and 1 skipped (`test_qos` included, run alone). Main's build against the branch's on generation 49, the changed
relations of diff 5211 (15,078) with all their 1,160,907 member ways, called as the day calls it (`--rels`): six arrays equal,
and equal with `TILESTORE_WAYS_RELS_ONLY=1`. The branch 26 s, run first; main 50 s, run second on a warm cache. Peak memory 5.9
GiB against 3.8 (the agent's 5.0 was on a smaller list).

## 12-21 18:45: speed step 6 installed, the paired tier 2 by default

12-21's day, step 5's first: the guard's `declared count-neutral` line, gate PASS +22, 7,184 s, published 17:08. `finish:
tier 2 engine` 2,354 s against 12-20's 1,702. Not the engine: its seconds per MB of map data were 0.557 (12-20 0.520, two weeks
0.48-0.65), CPU 49,006 s against 48,209; the engines waited for memory 2,991 s summed (12-20: 43; 12-13: 3,232; 12-08: 7,386),
on a day with 4.3 M changed nodes against 2.4 M. Installed: main merged into `t2-paired-empty`, the default turned (fc234967b),
the suite in four parts 604 passed and 3 skipped, `test_qos` alone 13 passed; HOLD, merge 0aa8e7df1, `T2_PAIRED` reads True,
`engine_guard.py status` neutral, HOLD lifted.

## 12-22 18:40: step 6's first day passed; the month driver merged

12-22, the first paired day: no group stopped it; gate PASS +16, published 17:28. Tier 2's engines: 40,416 CPU s on 22,691 MB
(11,338 at D-1, 11,353 at D), 1.78 s/MB; 12-21 49,006 on 19,519, 2.51 s/MB; 12-20 2.59. `finish: tier 2 reads` 1,170 s and
`engine` 1,529 s (12-21: 817 and 2,354); memory waits 1,009 s summed over 128 launches. The day was 8,429 s: compaction took
1,283 s (the log's watch: 49 times its median), merging packs 45, 48 and 49 into pack-0051 (74 GB), as 12-16 (1,544 s) and
12-03 (845 s). The day's lowest free disk is not logged; 234 GiB at its end, 216 the evening before.

Then `world-months`: main merged in; its changes to `world_cells.py` and `place_counts.py` read, new options with the old
defaults; the suite in four parts 619 passed, 3 skipped, `test_world_months` 28, `test_qos` 13. HOLD, merge 8c0e181dc, on
main 621 passed, 1 skipped, `test_qos` 13; HOLD lifted. The worktree's Berlin proof files kept in `.scratch/months-proof-berlin/`.

## 12-23 18:20: the faster way lookup installed

12-23's day: gate PASS +15, 6,460 s, published 16:55. `ways-side-by-side` with main merged: cargo 17, pytest 621 passed and 1
skipped in four parts, `test_qos` 13. HOLD; the old exe kept as `.scratch/engine-back/tilestore-before-ways-1223.exe`; merge
1bf8d6899; `cargo build --release`. Old exe against new on generation 52, diff 5215's 14,325 relations and their 1,108,510
member ways: six arrays equal; new 23.6 s run first, old 37.4 s run second; peak 5.22 GiB against 3.71. HOLD lifted.

## 12-23 18:50: the Rust shadow day set for 12-24

Checked first: 12-23 PASS and published; step 6 and the month driver on main; the agent's report's demands on `shadowday.py`
in 515c9c7cd. Main merged into `rust-world-day` (2f3280765, no conflict); `T2_PAIRED` the same line as main's; tilestore built,
cargo 26; pytest in four parts 671 passed, 1 skipped; `test_qos` 13. `shadowday.main_paired()` True, `engine_ok()` True (the
guard's neutral line). 224 GiB free, battery status 2 (on AC; sleep on AC off), no `.scratch/rust-shadow`. Task
`kk-SCOpenQuests-rustshadow` registered for 12-24 11:26 as on 12-17 (priority 7, 9 h limit).

## 12-24 18:05: the second whole shadow day

Task `kk-SCOpenQuests-rustshadow` 11:26, result 0; the shadow ended 12:53 (5,216 s sampled), tier 2 paired as main. The live day:
gate PASS +15, 6,383 s, published 16:55. Compared 16:58: 404 results, 0 differ, 6 only by the places' numbers (`counts.npz`
m/part/quest, `counts/2026-12-24/counts.json`, `files/f97/world.bin`, `place-sets.json`). Seconds, Rust / Python (12-18 in brackets):
prepare 293 / 392 (431 / 529), update 528 / 533 (760 / 723), finish 3,940 / 4,707 (5,632 / 5,528). By step: read diff 15 / 93;
old ways 25 / 28 (168 / 175; both sides have the faster lookup now); member ways 104 / 54 (338 / 131); store context before 205 / 181;
after 329 / 205; cover 129 / 185; rectangles 8 / 126; engine files 15 / 19 (207 / 19); tier 1 rewrite 169 / 146 (310 / 147); tier 2
reads 1,328 / 1,176 (2,498 / 2,548); tier 2 engine 906 / 1,396 (the same Java program, so the machine, not the port); tier 2 delta
213 / 397; counts and note quests 293 / 392; touched and rects 5 / 124. Memory outside the engines, peak: 19.7 GiB against 29.9;
all, peak 35.4 against 42.1. Disk 218 GiB free before, low 91.9. `.scratch/rust-shadow` gone; 211 GiB free at 17:52. Not answered:
`tilestore rows`' find/write split, logged on its stderr, is not in the shadow's kept log.

## 12-24 18:20: the faster way lookup's first day

12-24's day passed (gate +15, published 16:55, no control files). From steps.json, old ways / member ways, seconds: 12-20 143 /
125, 12-21 42 / 83, 12-22 165 / 142, 12-23 165 / 110, **12-24 27 / 54**; old ways looked up 437,757, 440,232, 526,690, 504,201,
537,617. The shadow day ran 11:26-12:53 and the live day's prepare 14:50-14:57: no overlap, though the shadow read the same store
files (hard links) two hours before, so part of the store may have been in the cache; 12-21's 42 s shows the cache can matter.
The day's `ways.json` (secondsPairs) went with its work folder. Nothing to take back.

**12-27 13:10.** The way lookup on the next two days, old ways / member ways, seconds: 12-25 51.4 / 65.6 (451,567 old ways
looked up), 12-26 51.9 / 74.4 (365,135). So 12-24's 27 s was partly the shadow day's warm cache; the settled gain is about a
third of the old time for old ways (143-165 s before, 42 on a warm day) and about half for member ways (83-142 before).
Gates PASS +14 both days, published 16:48 and 16:47. 197 GiB free.

**12-29 08:07-08:50, the v65.1 repin's second half.** Step 0: `package_ages.py` on SC v65.1's catalog, 75 checked, 0
young (youngest osm-opening-hours 0.5.0, 14.7 days); no GitHub advisories (repository or global) for osmfeatures,
osm-opening-hours, Kermit or Nucleus; all four poms and the Nucleus plugin marker served (200); no SC release after
v65.1 (12-16). Nucleus has 3.0.8-3.0.10 since, macOS and Linux fixes only. osmfeatures 9.0.0's sources jar equals master
ba8f91a22 (12-11) in all 25 Kotlin files. Main merged into `sc-v65.1` (3a91d787f; HANDOFF.md taken from main). The engine
bump built (installDist 51 s); resolved packages 0 young: engine 38 + 23 plugins, SC 352 + 159. The SC dump took 6 min 17 s:
195 quests (141 filter, 53 custom, 1 note), no quest differs from the provisional dump in the eight keys, 50 overpassQL
differ only in dates. pytest 620 passed, 3 skipped (four parts in parallel); test_qos 13; node 4 of 4.

Engine tests: 124, **25 failed**, every one `UnsupportedClassVersionError` on `FeatureDictionary` (class file 69) or what
follows from it. Class versions read from the jars: osmfeatures-jvm 8.0.0 65, 9.0.0 69; osm-opening-hours-jvm 0.4.0 65,
0.5.0 69. With the test launcher on Java 25 (init script, no file edits): 2 failed, JobsTest, which main's speed stage 2b
had pointed at v64.1.json (AddBicycleRepairStationServices is custom in v65.1); moved to v65.1.json, then 124 with 2
skipped, 0 failed. On Java 25 the oracle passed in Guelph, Bremerhaven and Matsuyama (08:26-08:29), verifyFast ("fast twins
matched their ports on 30 map data runs") and matchCache both exit 0 on Bremen. Then the bump set aside (branch
`sc-v65.1-jdk25`, a758ea91a) and the engine rebuilt on 8.0.0 / 0.4.0 with the shim: oracle against SC on the real versions
PASS in all three (08:34-08:36), engine tests on Java 21 124 with 2 skipped (SnapshotReproduction, TorontoRegression).
The same engine on Bremen: Java 21 7.3 and 6.8 s, Java 25 6.7 and 6.2 s; snapshots equal but for runSeconds. The choice
(A Java 25, B a version behind) went to the owner; recommended B for 01-01 and A after a shadow day on Java 25.

**12-29 08:43-08:50.** A against B directly: the 9.0.0/0.5.0 engine on Java 25 and the 8.0.0/0.4.0 engine on Java 21,
side by side on Berlin (2026-11-24), Hamburg (11-24) and Ontario's 53 cities (12-16), the same `--today`: every output
file identical but `runSeconds`; times 18/19, 12/12, 57/57 s. The Bremen timing above was the old-version engine on both
Javas, 7 s runs mostly JVM start: "no slower", not a gain. Corrected in HANDOFF: under B the engine does *not* ask for
hours like "1999 Nov-Feb" where the app (0.5.0, refusing the string) does.

**12-29 about 10:30, the owner chose "A, after a shadow day first"** (the question: which engine goes in at the 01-01
switch; options B a version behind, recommended; A Java 25 on 01-01; A after a shadow day). Then:
- Temurin 25.0.5.1+2 (released 2026-11-18, updated 12-08; 25.0.4.1 was what Gradle had fetched): zip sha256 849d380a...
  checked, unpacked to `~/.jdks/temurin-25.0.5.1`. The v65.1 engine on it counts Berlin as on the Gradle copy.
- `tools/stream/tilecheck/jdkshadow.py` on main (ca40d746a): the Rust shadow without its switches, JAVA_HOME set for the
  shadow's process, the java.exe under it listed by path. Task `kk-SCOpenQuests-jdkshadow` at 11:26 on 12-29 and 12-30
  (conhost headless, priority 7, 9 h), as the Rust one was. 196 GiB free.
- On `sc-v65.1-jdk25` (6fcaa21ad): every launcher on that Temurin 25; Gradle 8.14 cannot run on 25, so `run.py`'s
  build and europe-area.sh's Gradle calls keep the jbr; `tasks.test` on 25 by javaLauncher, found by
  `org.gradle.java.installations.paths`. Engine 124 (2 skipped) by plain gradlew, pytest 620 + 3 skipped, test_qos 13.
  The Rust loop's `engine.rs` also defaults JAVA_HOME to the jbr: noted for its merge.

**12-29, the first Java 25 shadow day.** Started 11:26 on time; copy 24 s, 178 GiB free; prepare 502 s; tilestore
update 713 s; the first engines 12:05-12:06, every java.exe under the shadow `~/.jdks/temurin-25.0.5.1/bin/java.exe`.
Finish 13:17 (5097 s), copy deleted 13:21, the live store as it was (7,919 files). The live day: finish 16:31 (4859 s),
published 17:19; compared 17:23.

404 results; 10 differ. Four only in place numbering: `files/f52/world.bin`, `place-sets.json`, `counts.json`,
`counts.npz/part` (the compare's rule blanked its "only numbering" list as soon as any by-place key differed, which hid
this; `by place/parts`, `sets`, `counts` and `counts' totals` all equal, and f52 by place). **Every published count is
equal.** Three files differ in row content: `f36` (17,209,715 rows), `f61` (5,202,162), `f92` (8,125,949), the same row
count on both sides; the record (tier 1, tier 2's added/removed/changed, notes) equal. The shadow's files were gone by
then, so which rows and fields cannot be said for 12-29. The Rust shadows of 12-18 and 12-24 used the same by-place
hash with Java 21 on both sides and had every file equal: the difference points at the JVM (Math intrinsics, a float
in a position?), on two control days.

Seconds, live Java 21 / shadow Java 25: prepare 504 / 502, update 681 / 713, finish 4859 / 5097. In finish: tier 2
engine 1647 / 1587, tier 1 engines 322 / 320, note engines 167 / 203; tier 1 rewrite 147 / 210, tier 2 delta rewrite
114 / 190, second pass 169 / 217, member ways 87 / 118, tier 2 reads 905 / 962, notes 82 / 127. Java CPU 47,377 /
43,864 s. Memory, over the day's own steps (the live day's 31 GiB java peak at 16:32 is its Europe gate, not in the
shadow): java 13.2 / 17.0 GiB, all 30.1 / 35.5. Disk low 83 GiB of 191.

Then (17:50-18:00) `jdkshadow.py`'s compare learnt to say where rows differ: per file the sum of each field's values
alone (place as its set) and the rows' sums by quest index, both sides; numbering-only now judged per result against its
view without numbers. Smoke-tested on a copy of 12-29's outputs against the live world: the four numbering ones sorted
out, the three named; 5 min 15 s (the shadow's side lacks the new sums, so its rows show every field). The 12-30 shadow
runs with it.

**12-29 evening, the owner: "can you please keep working to figure out 25 upgrade. what is wrong, whay is slow".**
- The slowness against the Rust shadows (Java 21 on both sides): their reports show the same pattern in the steps Rust
  had not taken over. Note engines 207 / 166 s (12-18) and 189 / 165 (12-24), shadow / live; tier 1 rewrite 310 / 147
  and 169 / 146; tier 2 delta rewrite 138 / 113 and 138 / 124. A shadow runs first, on a cold cache, and the live day
  after it on files the shadow read; the engine steps swing more than that from day to day (tier 2 engine 12-24: 1396
  live, 906 shadow, both Java 21).
- The engine alone (`scratchpad/jdkab.py`): the installed engine counted the gate's four regions on
  europe-2026-12-29.osm.pbf at the day's clock, -Xmx31g, Java 21, 25, 21, 25 in turn on an idle machine. Seconds
  west/central/east/msk: 54/113/40/48, 53/101/44/49, 52/112/42/49, 52/114/50/50; totals 255, 247, 256, 266. Heap
  peaks on 25 no higher (west 31.5 / 28.7 / 28.2 / 26.5 GB). Rows: every region equal, 21 against 21 and 21 against 25
  (6.93 M, 18.06 M, 4.07 M, 6.66 M rows).
- The three differing groups are f36 (lon -8.3..-4.5, lat 13.5..45.9: Spain, Portugal, Morocco), f61 (-180..-122.3,
  47.8..56.9: BC, Washington, Alaska), f92 (-122.3..-106.6: Alberta, Montana). Each cell carries its own zone. tzdb.dat:
  jbr 21.0.9 **2025b**, Temurin 25.0.5.1 **2026f**. Every zone's transitions 2015-2032 from both: Vancouver, Edmonton,
  Winnipeg, Yellowknife, Inuvik, Rainy River (and Canada/*) have no fall-back from 2026-11-01 in 2026f; Casablanca
  and El Aaiun go to UTC+0 on 2026-09-20 with no Ramadan switches after; Havana stops falling back; Chisinau's
  2022-24 transitions an hour apart. Nothing else.
- The engine on british-columbia- and alberta-2026-11-24.osm.pbf, the 2026-12-29 clock, each on both Javas
  (`scratchpad/bcab.sh`, rows by `scratchpad/rowcmp.py`): BC 303 of 3,431,394 rows differ, Alberta 356 of 3,431,549,
  **only `due`, every one 1,440 minutes later on Java 25**, the dates in November 2042-2058 (e.g. 2050-11-04 ->
  11-05); AddRoadSurface 284 + 132, AddPathSurface 3 + 177, AddWayLit 2 + 36, CheckShopExistence, AddOpeningHours, a
  few more. No row only on one side, no position or flag apart. Times 33.1 / 32.3 and 24.5 / 24.4 s.
- So: Java 25 is not wrong and not slower. Its zone rules are newer than the jbr's, which is why the rows differ. The
  phone app reads its own tzdata, so Java 25 is the closer of the two. The counts can only part where a quest falls due
  in those zones within a day of such a date.
- Corrections and the control (19:40-19:50): rowcmp's dict by (key, quest, kind) folded repeated rows; compared in
  sorted order, BC has 909 rows apart and Alberta 1,139, `due` only, by +/-1,440 minutes, November (4 in May) 2027-2058.
  Chisinau's transitions are an hour apart 2022-2031, not 2022-24. "The phone app is closer" was not checked: say newer.
  **Control:** BC with every city's zone set to America/Los_Angeles (unchanged in both), both Javas: 3,431,394 rows
  EQUAL, so tzdata is the cause. 11 of 128 world groups have a cell in a changed zone (f108, f17, f34, f36, f53, f54,
  f61, f71, f86, f88, f92); the three that differed on 12-29 are among them. Memory: the Java 21 Rust shadows' java
  peaks were 19.7 (12-18) and 22.5 GiB (12-24) against this shadow's 17.0. The cutover reseeds the world, so after it
  every row is on one set of zone rules; the jbr floats with Android Studio and the engine guard hashes the jar only.
- **Owner, 12-29 about 19:50 (AskUserQuestion), "Java 25 if 12-30 agrees (Recommended)"**: switch at 01-01 if 12-30
  shows only `due` differing, only in groups with a changed zone, and the engine steps not slower (the options: that;
  stay on Java 21 for now; decide after 12-30).

**12-30, the second Java 25 shadow day: PASS.** Started 11:26; update 728 s; the first engines 12:08, java only
`~/.jdks/temurin-25.0.5.1/bin/java.exe`; finish 13:18 (5108 s); copy deleted 13:24, the live store as it was (7,927
files). Live day finish 4941 s, published 17:10; compared 17:16, 660 results (the new sums).
- 6 differ only in place numbering (counts.npz m/part/quest, counts.json, f97, place-sets.json); `by place/counts`,
  `counts' totals`, `parts`, `sets` equal: every published count equal.
- In content: f36, f53, f61, f86, f92 (Morocco, Cuba, BC, Manitoba, Alberta: all in the 11 changed-zone groups), the
  same rows each, **field `due` only**. By quest (computed from the two results files: the report's own quest list
  compared the live side's int keys with the shadow's text keys and listed every quest; fixed in the compare): f36
  CheckShopExistence + AddRoadSurface, f53 AddRoadSurface + AddWayLit, f61 AddRoadSurface + AddWayLit, f86
  AddPathSurface + AddWayLit, f92 AddAirCompressor. `record/tier2`: changed 395,197 / 395,195, rows added 1,168,974 /
  1,168,968, dropped 1,125,356 / 1,125,350: two elements whose rows' `due` moved, net equal.
- Engines, shadow / live: tier 1 303 / 306 s, tier 2 1591 / 1650, note engines 197 / 167 (+18 %; the Java 21 shadows
  had +25 % and +15 %). Other steps: prepare 534 / 508, tier 2 delta 456 / 380, notes 144 / 82 (Python, cold cache).
  Java peak 16.8 GiB shadow; live 29.6 is its Europe gate. Disk low 90.6 GiB.
- Verdict by the owner's rule of 12-29: pass. `sc-v65.1-jdk25` merges on 01-01. Task kk-SCOpenQuests-jdkshadow deleted.
