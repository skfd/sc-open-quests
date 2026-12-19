## The world loop in Rust: what it must keep (2026-11-29)

Owner, 11-28: "Yes, start the loop"; 11-29 about 13:40, asked whether to write these rules first: "yes". The last
phase of [the Rust port](rust-for-the-world-days-python.md): `planet_store_day`, `world_day`'s skeleton (prepare,
finish), `engine_room`, `day_cache`, `qos`, `day_metrics`, `world_gate`, `file_pool`, `store_lock`. Nothing of it is
built. These are the rules a Rust loop keeps, read from the Python at branch `rust-world-day` cb08721dc (line numbers
are that commit's) and its tests. Each rule says what pins it today: a test, or **none**. Abbreviations: PSD
`tools/stream/planet_store_day.py`, WD `world_day.py`, DC `day_cache.py`, ER `engine_room.py`, SL `store_lock.py`,
CUT `.scratch/planet-cut/`, DD `.scratch/planet-day/world-days/<D>/`, W the world folder.

### How it would be built (proposed, owner's call)

- **The tests come first, against the Python.** Every rule below pinned by none gets a test before any Rust, and the
  test runs on the Python loop and on the Rust loop alike (one fixture, two entry points). The tests are the
  interface; a rule a test cannot reach (a kill mid-step) gets a scripted crash in a rehearsal world.
- **The log is an interface.** Its lines are read by `day_metrics` (`steps.json`), by `store_lock` and by people.
  A Rust loop writes the same lines, the same stamps and the same JSON keys; a test feeds a real day's log (kept from
  a live day, not hand-written) to `day_steps` and compares `steps.json`.
- **Python stays where it is glue:** the publish (`run.py site`), `tools/facts.py world`, the notes refresh's
  download, the Kotlin engine. The Rust loop runs them as child processes and reads their exit codes, as now.
- **A day in flight never crosses.** `day.pkl` is a pickle (PSD 514-520), so the switch from the Python loop to the
  Rust one happens between days, with no DD open; a Rust loop that finds a DD it did not write stops.
- **Shadow days, then the merge:** whole days run by the Rust loop on a copy (the rehearsal world, then a planet
  copy under a HOLD) and compared file by file with the Python day's, as the steps were.

### 1. Starting a run (PSD `main`, 656-712)

- L1. STOPPED exists: log `refusing: CUT/STOPPED says <text>`, exit 1, nothing else. Pinned: test_loop_rules `RunStartAndEnd`.
- L2. Wait for the daily run (up to 3 h, `logs/scheduler.log`), the inputs (up to 1 h, `data/inputs.lock` with a live
  pid). STOPPED is checked again after the waits (H1, since 11-30): a stop written during them refuses as L1.
  Pinned: test_loop_rules `RunStartAndEnd`, test_loop_hazards `Start`. Removed 12-03 with the planet job (owner:
  not needed): the wait for the monthly planet job (up to 8 h, then "no days this run", no publish); the Rust loop
  does not copy it.
- L3. RUNNING is made exclusively (`open(..., "x")`, `claim_running`) as `"<iso> <pid>\n"`, before anything else
  of the run (H2, since 11-30; it used to be checked, then written after the binary's copy). If it exists: pid alive
  or unreadable: log `another run holds ...: not starting`, return (exit 0, no publish). Pid gone: log `taking
  over`, `end_orphans(pid)` (pinned in test_day_cache for its choice of processes), move it aside to
  `RUNNING.gone-<pid>-by-<mypid>` and read it back; the text changed (another run took over first): put it back,
  log `... took ... over first: not starting`, return; else make RUNNING again. Pinned: test_loop_rules
  `RunStartAndEnd` (unreadable, live, dead), test_loop_hazards `Start` (two runs at once, two takeovers).
- L4. Copy the binary (`tilestore.exe` to the run's own copy, so a rebuild does not touch the one in use; a failed
  copy removes RUNNING), log `planet store run started; binary ... copied`, point WD's own log at the loop's log
  (H5: set by the run, never on import), start QoS. Pinned: test_loop_rules `RunStartAndEnd`.
- L5. In `finally`, always and in this order: remove RUNNING, log `planet store run ended: <n> days` (n: the days
  done, also after a stop: H4, since 11-30), run the publish (also after a stop; not after L1-L3's early returns).
  Pinned: test_loop_rules `RunStartAndEnd`, test_loop_hazards `Days`.
- L6. RUNNING's format is read by six others: PSD (`split()[1]`), `overture_switch.loop_alive` (`split()[-1]`),
  `rename_places`, `state_checkpoint`, `run.py redraw_card`, `tilecheck/d1window.sh`. Two tokens, ISO then pid.

### 2. The markers

| Marker | Written by | Read by the loop | Removed by | Effect |
|---|---|---|---|---|
| CUT/STOPPED `"<iso> <reason>"` | `stop()` only (PSD 117-120) | `main` at start | a person only | no run starts |
| CUT/HOLD | SL `reading` (if none), `overture_switch cutover`, a person | start of each `one_day` (PSD 425) | its writer (SL removes only its own) | no new day and no resume; the running day finishes |
| CUT/PAUSE | a person | start of each `one_day`, before the update (PSD 528), and at every checkpoint in `finish` | a person | `Paused`: the run ends, exit 0, no STOPPED |
| CUT/RUNNING `"<iso> <pid>"` | `main` (L4) | `main` (L3) | `main`'s `finally` | others keep off the store |

- L7. **Any failure inside a day is a stop:** `guarded` (PSD 278-292) turns every exception, KeyboardInterrupt
  included, into STOPPED with the reason, a log line `STOPPED: <reason>`, the traceback appended raw, exit 1; an
  earlier STOPPED's reason is kept. `Paused` and `MemoryBusy` pass through: no STOPPED, no `STOPPED:` text, exit 0.
  Any child process with a non-zero exit is a stop (`run()`, PSD 148), except `subcmp` (0 or 1). Once a day is
  taken, its tail is a step too (H9, since 11-30): `guarded("store tail <day>", store_tail, ...)` at its three
  calls (`store_tail`'s JSON reads, `record_work`'s copy) and `guarded("keep the diff <seq>", keep_diff, osc)`.
  **On purpose not:** a read before a day is taken (`store.json`, the diff list) leaves nothing half done; it exits 1
  with no STOPPED and the next run tries again. Pinned: test_loop_safety `GuardedAndDays`, test_day_cache (Paused),
  test_loop_rules `Guarded` (the first reason), test_loop_hazards `Days` (the tail, the pre-day read).
- L8. **`STOPPED:` appears in the log only on a real stop:** `store_lock.run_going` reads a run as ended at the
  first `STOPPED:` after `planet store run started` (SL 32-40). Pinned: test_loop_safety (the gate's no-memory line), test_loop_rules `StoreLock`.
- L9. HOLD is checked before the resume branches, so it holds a half-done day too. Pinned: test_loop_rules `OneDay`.
- L10. PAUSE checkpoints, each before work and never killing work begun: before the cover (WD 957), tier 1 (1030),
  each engine without a marker (356), each tier-2 group read (466), tier 2 (1076), the delta (1090), the notes
  (1103), each note engine (824), inside a wait for room (ER 256), and right before the store's update (PSD 528).
  Not in the snapshot, `prepare`, the update itself, the gate or the store's checks. Pinned: test_day_cache (engine
  starts, kept groups, the room wait), test_loop_rules (PAUSE first in `one_day`, and before the update), none for those inside `finish`.

### 3. The day, in order (PSD `one_day` 421-541, `store_tail` 367-418)

- L11. Checks before a new day: the world's clock is a day's start (`T00:00:00Z`) or stop; the diff to D+1 exists
  or "done for now"; the disk has 115 GiB (75 + 40) or no day, nothing written (pinned: test_loop_safety
  `DayDisk`, `NewDayAsksTheDisk`); the notes are refreshed if they end before D; the quests file is `v64.1.json`
  or stop. The diff is hard-linked into diffs-keep.
- L12. **The order:** snapshot (DD/before, `before/done` written last) → `prepare` → `day.pkl` saved (via
  `.writing`), read back and compared, stop on a mismatch → PAUSE check → **the store's update** (`tilestore update
  --world --group-mib 512 --prune-pairs`) → `finishing` → `WD.finish` → `finished` → the gate → `loc advance`,
  `loc check`, `cut`, `subcmp` (stop on `onlyClip`), `why` (stop on `notExplained`) → `record_work` (`recorded`) →
  `delete_bulk` beside `compact --min-dead 0.25` (the delete thread joined even when compact fails) → **only then**
  `gate.json` copied to `W/days/D` → unpin the clip, remove notes-prev, remove DD (last), punch under 60 GiB free
  → `== day D done` → `qos.day_done` → `steps.json` and facts (never a stop). Pinned: snapshot/restore
  (test_planet_world_day `SnapshotTest`), `day.pkl`'s round trip (`SaveDayTest`), `record_work` once
  (`DayWorkDeletedTest`); the order: test_loop_rules `NewDay`, `StoreTail`.
- L13. **The update is the one step that cannot be redone:** `--prune-pairs` removes D-1's way pairs, so
  everything `finish` needs from D-1 is asked before it and kept in `day.pkl` and `work/context`.
- L14. **`gate.json` in `W/days/D` is what says a day is gated** (`world_publish.gated_days`, `overture_switch`,
  `archive_backup`), so it is copied after compaction and nothing after it can fail the day. Pinned: test_loop_rules `StoreTail`.
- L15. Inside `finish` (WD 936-1151), the world is written in a fixed order, because place-set numbering depends on
  it: tier 1's rewrite, tier 2's delta, `sets.save`, the hidden flags, the counts (`W/counts/D`), then `world.json`
  (clock D, `applied += diff`, `days += rec`) and `work/day.json`, then `touched.npy` and `rects.npy`. Engine
  results are taken in input order (file order, group order), never in the order engines end.

### 4. Resume (the three clocks)

- L16. The state is three clocks: the store's last generation and day (`store.json`), the node file's day
  (`planet.loc.state`), the world's clock (`world.json`). Store D, node file D-1, world D-1 or D: resume the
  finish (needs `day.pkl` and the diff; skips `finish` when the world is at D and `finished` exists), then the gate,
  then the store's checks. All three at D with DD/finished: the store's checks and compaction, then on to D+1 in
  the same run. Any other mix: stop. Pinned: test_loop_rules `OneDay`, `WorldFinish`.
- L17. **The world's writes are never kept, always replayed:** `finishing` present, or the clock not D-1, means
  `restore` from `before/` first (links back, rebuilds `world-keys.npy`, copies the small files, deletes ones
  `before/` lacks, removes `counts/D`), and the writes run again in order. A hidden-flag write on a hard-linked file
  copies first, so `before/` keeps its bytes. Pinned: `SnapshotTest`.
- L18. **What is kept behind `done.json`:** the cover and its rectangles (`work/t2`), tier 1's small PBF, every
  engine (tier 1 per file, tier 2 per group and side, notes per file). A marker is written last, whole, via
  `done.json.writing` and a replace; it counts only when its `clock` is the day's and every file it `needs` exists;
  a folder without one is emptied before its step runs; `SCOQ_DAY_CACHE=0` ignores every marker. Pinned:
  test_day_cache.
- L19. Skipped on resume: the gate when `gate.json` says ok (regions with `done` are not counted again),
  `loc advance` when the node file is at D, `record_work` when `recorded` exists, the disk check. Rerun: `loc
  check`, `cut`, `subcmp`, `why`, compaction. Pinned: the gate's regions (test_loop_safety `ClipSide`); test_loop_rules `WorldGate`, `OneDay`, `StoreTail` (loc
  advance); not the disk check's skip.

### 5. Engines (ER, `stream.engine`, `notes_day.note_quests`)

- L20. **Admission by the commit charge:** an engine starts when commit left (`ullAvailPageFile`) minus 8 GB is at
  least its cap (heap + 0.5 GB) plus what each alive engine of ours can still take (cap minus its process tree's
  private bytes, floored at 0; whole when it has no pid or no reading). With engines of ours alive it waits
  without limit; with none, a line every 5 minutes and a stop after 60 minutes (`SCOQ_HEAP_WAIT_MINUTES`). Room
  decisions are made one at a time under one lock. `SCOQ_ROOM_SIZED=0` is the old rule. Pinned: test_engine_room,
  test_engine_room_sized, including the wait lines' text.
- L21. **The heap:** 1.5 × the highest peak of the newest three kept days before today (`W/days/*/engines.json`,
  keys `t1/<f>`, `t2/groups/<g>/{old,new}`, `notes/<f>`), rounded up to a GB, at least min(3, the day's heap), at
  most the day's heap; `-XX:+ExitOnOutOfMemoryError` only under the day's heap. **One retry**, at the day's heap,
  only when a smaller heap failed for memory (the log's signs, or an `hs_err` newer than the start); the output
  cleared first, the failed log kept as `engine-failed.log`, `given.json` written. Pinned: `Heaps`, `InRoom`.
- L22. **Running engines are never killed:** not on PAUSE, not on a sibling's failure (the pool waits for every
  submitted engine, which writes its marker), not on a stop. There is no timeout. The one exception: a run taking
  over a dead RUNNING ends that run's processes (`end_orphans`, L3). Pinned: none.
- L23. A failed engine's message starts `engine failed (<rc>), see ...`; the retry reads that prefix. Pinned only
  through the `Launch` tests' exact text.
- L24. **QoS** (`SCOQ_QOS`, else `data/qos.txt`, dated line before bare word): `high` takes each process of ours off
  power throttling and sets it below normal, once, as a watcher first sees it (every 3 s, every 0.1 s for 6 s after
  an engine starts); only descendants of the root, a reused pid never touched; never undone; every failure only
  logged (the first 5), never a stop. Outputs `logs/qos/*-procs.csv`, `*-cores.csv`, `cpu.json` per engine (also
  for a failed one), `W/days/D/qos.json`, `cores.csv`. Pinned: test_qos.

### 6. Files other tools read

- L25. `W/counts/D/counts.json` (`clock`, `measures` with open first, `quests` before `parts`, read by its first
  64 KB) and `counts.npz` (`part u32`, `quest u16`, `m int64`): `world_publish`, `facts`, `world_cities`,
  `world_compare`, `overture_switch`, `archive_backup`.
- L26. `W/days/D/{day,gate,engines,steps,qos}.json`: the backup, the publish, the heap rule (L21), the facts. The
  `world finish` seconds keys are metric names across days (`day_metrics.step_watch`).
- L27. `world.json` (`clock`, `quests`, `applied`, `days`, `record`, `placeSets`; `scVersion` for the publish).
- L28. The log lines `day_steps` parses (stamp `[YYYY-MM-DDTHH:MM:SS] `, `== day D: diff`, `== day D done`,
  `<what>: exit RC in N s`, `world snapshot|prepare|finish ...: N s; {json}`, `timer:`, `tilestore read: N s`,
  `gate: <r> counted on ...`, and tilestore's unstamped `update to D: {json}` and `pack N: ...` stderr). A drift
  degrades `steps.json` silently (its writer is in a try). Pinned: test_loop_rules `DayStepsOnARealLog` (11-29's real log against the steps.json it gave).
- L29. Any folder under `.scratch/planet-day/world-days` means a day is open (`rename_places`).
- L30. The command line and switches: `--no-wait`, `--max-days`, `--console` (else the run writes its own
  `logs/planet-store-<stamp>-<pid>.out`); `WORLD_T2_WORKERS=4` (set by PSD before import), `WORLD_FILE_POOL`,
  `WORLD_T2_KEEP_PBF`, `SCOQ_DAY_CACHE`, `SCOQ_ROOM_SIZED`, `SCOQ_HEAP_WAIT_MINUTES`, `SCOQ_QOS`, every `SCOQ_RUST_*`.
  Exit codes: 1 on a stop or L1's refusal; 0 when held, paused, short of memory for the gate (`MemoryBusy`), short
  of disk, with no diff or notes yet, or beside a live RUNNING.
- L31. **The engine guard (added 2026-12-03, branch `engine-guard`):** at the start of each `one_day`, after PAUSE
  and HOLD and before `store.json` is read, so before the resume branches too: when W`/world.json` has an `engine`
  record and neither `SCOQ_ENGINE_GUARD=0` nor CUT/`ENGINE-GUARD-OFF` turns the guard off, the installed engine's
  identity (`tools/stream/engine_guard.py` `identify`: the source hash packed into the engine's jar, the other jars'
  entries, the start scripts with LF line ends) must be the record's `id` or be joined to it by the lines of
  `data/engine-neutral.json` (either direction, through other engines). Else one log line beginning `no day taken
  or resumed:`, never the text `STOPPED:` (L8), no marker, nothing written, exit 0, the run's publish as usual.
  An install or a declarations file that cannot be read refuses the same way. A world with no record is not
  checked. Once a run, after `qos.start`, a line `engine guard: ...` says what was found (the seed's engine, a
  declared one, no record, off); it never stops a run. The loop never writes the record: the seed
  (`overture_switch.py` steps `engine`, `engine-record`) and `engine_guard.py adopt` do, by replacing `world.json`
  whole; a day's own write of `world.json` keeps the key. Pinned: test_engine_guard (`Loop`, `Verdict`, `Record`,
  `Seed`).

### 7. Not copied: hazards the Rust loop would fix (proposed, owner's call; each with a test that fails on the Python first)

- H1. STOPPED is checked before L2's waits (up to 12 h then; 4 h since 12-03) and RUNNING after them; check STOPPED again after the waits.
- H2. RUNNING is checked, then written: two runs starting together both pass. Create it exclusively.
- H3. `world.json` and `work/day.json` are written in place (WD 1136); write and replace, as `done.json` is.
- H4. `planet store run ended: 0 days` after a stop (n is never set on SystemExit); count the days done.
- H5. Some lines reach only the run's `.out`, not `planet-store.log` (`tilestore rows`, the numpy fallbacks: they
  get WD's own `_log`); every line goes to the loop's log.
- H6. An engine's kill hits only the `cmd.exe` launcher, leaving `java.exe`; and `hs_err` is looked for in the repo
  root, where a sibling engine's file can be taken for this one's. Put each engine's tree in a job object **without**
  kill-on-close (so engines still outlive a dying loop and keep their output, L22), used to read the tree's memory
  and to end it on an explicit `end_orphans`; and give each engine its own working folder for its `hs_err`, **to be
  proven**: the engine has only ever run from the repo root, so an equal-output run comes first.
- H7. The `t2/` marker names no files (`needs` empty): add `codes.npy` and the rectangles.
- H8. `day.json` lacks the touched-and-rects seconds the log line has.
- H9. Failures outside `guarded` exit 1 with no STOPPED (L7's exception): wrap them, or keep and test it.

Each is a change of behaviour, so it lands in Python too when it is cheap (H1-H5, H7-H9), to keep the two loops
equal in the shadow days; H6 is the Rust loop's own.

**Decided (owner, 11-30 13:51):** all of H1-H5 and H7-H9 go into the live Python loop on main, a failing test first,
one commit each, made between days (never beside a running day); the branch then takes main. H6 is the Rust loop's
only.

**Done (11-30, merged after 11-30's publish):** H1-H5 and H7-H9 are in the Python loop, each with a test that failed
on the loop before (`tests/test_loop_hazards.py`); four commits by group (start and stop, the record written whole,
the log and the cover's marker, the review's narrowing), not one each, as some share lines. What changed from the
list above: H3 writes `day.json` beside `world.json` first, as before, and again with the seconds (H8), so a stop
leaves no state the loop did not know; H9 guards only what runs once a day is taken (L7); H7's marker names
`codes.npy`, `rects.npy`, `cities.json`, so a day stopped before 11-30 and resumed after reruns its cover (slower,
same result). The Rust loop copies these as rules now (L1-L7), not as hazards.

### 8. Order of the work (proposed, owner's call)

1. The missing tests (every "Pinned: none", L28 with a real day's log), against the Python, on the branch. Tests
   only: no live code changes. **Done 11-29** (`tests/test_loop_rules.py`, 39 tests, commit ca72bd023; three
   mutations of the loop each caught). Still pinned by none: L22 (engines never killed), L29, L30's switches.
2. **The data work still in Python between the ported steps**, each ported and proven equal on real days as the
   twelve steps were, before any skeleton can run in-process. Read from WD `prepare` (181-244) and `finish`
   (936-1151): the diff held as Python dicts (`last_node`, `last_way`, `last_rel`, used by every step);
   `T2.changed_keys`; the node file's overlay (`NodeFile`, `SparsePlaces`); the relations' member ways; the
   engines' dumps to rows with place-set numbering (`dump_rows`, `P.PlaceSets`, `sets.save`), `WS.tier1_mask`,
   `WS.route`; tier 2's `rect_rows` and `rect_groups` around `tilestore read`; the parts of `T2.after_cover` not yet
   Rust; `world_notes` and `N.notes_table`; the gate's `compare`; snapshot and restore. Any order taken from
   CPython's dict or set iteration is reproduced, as for the cover and the rectangles.
   **Split (11-29), by whether a whole-day comparison could say where a difference came from:**
   - its own command and proof, **done 11-29**: the engines' dumps to rows (`tilestore ingest`: rehearsal dumps
     equal on the rehearsal's and the planet's 369 MB table; no planet dumps exist, a day deletes its work),
     `WS.route` (`tilestore rows` route: 231M planet rows equal), `notes_day.empty_pbf` (`tilestore emptypbf`,
     proven by equal note-engine output on three plan files; pyosmium is then off the planet's daily path, by
     reading the code: the fallbacks and a region's sparse node index still use it), and the gate's `compare`
     (`tilestore gate`: gate.json's text equal on 11-29's real gate and on 11-28's and 11-27's counts against its
     snapshots, a FAIL among them; `counts.npz` read without zip sizes, which move to the zip64 extra past 2^31-1
     bytes, proven on a synthetic 2.16 GB `m.npy`; each entry read to its end and its CRC-32 checked, as
     zipfile does);
   - its own command and proof, left (**ported too: owner, 11-30**, so the merge rule stays literal): `notes_table`
     with `open_keys`
     (rebuilt only when the notes clip changes, cached as `.npz`: nothing gained a day, and its 6-decimal truncation
     of parsed floats needs a float parse that rounds as Python's does);
   - left to the skeleton's whole-day comparison: `changed_keys`, the overlay, snapshot and restore, `sets.save`,
     and (moved here 11-29: glue whose outputs a day's files show directly) `rect_groups` and what is left of
     `after_cover` (the plan's cells, the place boxes' cache, the areas and quantiles, `rects.npy`).
   No order by cost for these: 11-29's timings are main's Python, and the branch has no planet day yet.
3. The hazards' tests and their Python fixes (H1-H5, H7-H9), owner's word first for each that changes live code.
   **Done 11-30** (§7).
4. The Rust skeleton: `tilestore day` running the steps in-process, the engines and the glue as children; the
   markers, the clocks and the log as above; `day.pkl` replaced by a JSON day file. **Decided (owner, 11-30): JSON
   in the Rust loop only**; the Python loop keeps its pickle until the merge, which happens between days.
5. The tests pointed at both loops; the rehearsal world's replayed day (`replayday.py`) through the Rust loop.
6. Shadow days on a planet copy under a HOLD; then the merge, between days. **Decided (owner, 11-30): measure
   first** what a planet copy needs (read-only big files hard-linked, as `replayday.py` does) and bring the number
   before anything is copied.

**A rule that moves with the v65.1 repin (as of 12-18; from the session "World monthly backfill plan").** SC v65's
AddLevel and AddLevelThing ask in more buildings, so tier 2's recount marks more containers: `container_kind` in
`tools/stream/world_tier2.py`, commit 2d21dd314 on `sc-v65.1` (with its test); live only with the 01-01 reseed. The Rust
twin is `container_kind` in `tilestore/src/cover.rs` (the "mall or station" clause, about line 103). Change it in the
first merge of main into `rust-world-day` that brings 2d21dd314, not before: until then the live day and every shadow
day count by v64.1's rule. Port the test with it.

### 9. How the parts meet (12-16, from the Python at `rust-world-day` 656dd540b; built on `rust-world-loop`)

Built from the inside out, each part proven before the next: the engines with their room and markers (`tilestore/src/day/`,
**done 12-16**: L10's checks before and during an engine's wait, L18's marker rules, L20-L23, each with its tests), `finish`,
`prepare`, then the state machine (L1-L19, L30), QoS last.

- **Steps stay child processes first.** `finish` and `prepare` call the proven steps as the Python does: the run's own copy of
  the binary with the step's JOB.json. So a wrong result can only come from the glue, a step's panic is an exit code, and its
  memory goes back when it ends. This departs from §8's "in-process": a step moves in-process later, one at a time, where a
  measured day says the reading twice costs more than it is worth.
- **What `prepare` hands `finish` across the update (L13): `DD/prepared.json`**, written last and whole, instead of `day.pkl`:
  the scalars (the paths, `today`, `prev`, the generation before, the heap, the seconds and counts so far) and the size of each
  file they go with. The rest is on disk already: the diff (kept, read again: the Python pickled its dicts), `work/ways-old`,
  `work/context`; the old rows become `work/old-rows.npy`. Read back and compared before the update (L12). A `DD` with
  `day.pkl` is the Python loop's: the Rust loop stops on it, and the other way round.
- **How a step ends:** a value, a failure (its reason is STOPPED's text) or a pause (no STOPPED). A panic is caught at the
  step and is a failure. `MemoryBusy` comes with the gate.
- **The log:** one writer, the loop's, with today's line shape; a step's own text goes to the run's `.out` as now.
- **H6:** the JVM writes its crash file into the engine's own output folder (`-XX:ErrorFile`), so the working folder stays the
  repo root and the equal-output proof H6 asked for is not needed. Ending a dead run's engines (L3) is still to do.
