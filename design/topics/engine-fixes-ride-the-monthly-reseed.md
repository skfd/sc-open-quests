## Engine fixes ride the monthly reseed (2026-12-01; owner: "Ride the monthly reseed")

**The problem.** A world's rows are counted by the engine installed at its seed. Each day only what the diff touched is
recounted, with the engine installed that day; every other row is carried forward. So an engine change that moves a
count (a corrected port, a fixed geometry rule) reaches only elements edited after it is installed: the world becomes
a blend of the old and the new logic, and the blend drifts toward the new one as mappers edit, which reads as a trend
that is not real. The gate runs today's engine from scratch on the Europe clip: a fix that moves the 32 cities by more
than 0.1% stops the day; a smaller one passes and the blend goes unnoticed. Nothing records which engine a world was
seeded with (`W/world.json` holds the quests file, not the engine). A new StreetComplete quests file already stops the
loop and asks for a reseed (`QUESTS` in `tools/stream/planet_store_day.py`); engine code had no such guard.

**The decision.**

- An engine change that moves any count is installed only together with a reseed. The one reseed there is, is the
  Overture switch on the 1st (`tools/overture_switch.py cutover`, after the loop's publish): merge the change and run
  `engine\gradlew.bat installDist` in the gap before `cutover`, so the new world is seeded with it. A StreetComplete
  repin rides the same reseed.
- Between reseeds, an engine change must move no count. Speed-ups are proven equal before they go in, as the 11-26
  ones were (OPERATING.md §5), and installed between days, one per day.
- The published series show one step on the reseed day, not a drift. The gate's margin after a reseed starts from the
  new engine.

**To build (after the 12-01 switch; not built as of 12-01; built 12-03, see below):**

1. Record the seed's engine in `W/world.json` (the engine's git commit and a hash of `engine/src/main` and its
   resources, as installed), written by the seed in `overture_switch.py`.
2. At the start of a day the loop compares the installed engine's hash with the world's; a difference stops the run
   (STOPPED, like a new quests file), unless the change is declared count-neutral, e.g. by a line naming the new hash
   in a small committed file, written by whoever proved it equal.
3. OPERATING.md and contributing/recipes.md updated with the two paths: count-neutral (prove, declare, install between
   days) and count-changing (wait for the 1st).

**Built 2026-12-03 (branch `engine-guard`; `tools/stream/engine_guard.py`, 32 tests), with these choices where the
list above left one open:**

- **The identity comes from the sources, carried in the install.** The build packs a sha256 of every file of
  `engine/src/main` and of the build files into the engine's jar (`openquests/engine-source-id.txt`, task
  `engineSourceId` in `engine/build.gradle.kts`; text hashed with LF line ends). The guard's identity is that hash,
  every dependency jar's entries (names and bytes) and the start scripts with LF line ends (they hold the JVM's time
  zone and locale). Not the class files: two builds of one source differed in one class, `ArrayMapData`, whose two
  bridge methods (`isEmpty`, `getSize`) came out in the other order. Measured: a clean build twice, a build after a
  line was added and taken away, and a build of the committed sources unpacked into another folder all gave one
  identity; one comment line added gave another. The engine's git commit is recorded beside it for people and is
  not compared.
- **An engine built before that** (the install of 11-26, which the world of 12-01 was seeded with) has no such file
  and is taken by its jars' entries: the same after a copy, another after any rebuild. So the first rebuild after
  the guard is a declared change, with a proof, as every engine install is from then on.
- **A changed engine is not a STOPPED** (item 2 said "STOPPED, like a new quests file"): nothing is wrong with the
  store or the world and nothing is half written, so the loop takes and resumes no day, says why in one line, and
  the next run goes on once the engine is put back or declared; as a HOLD or a short disk does. It is asked before
  a resume too: a day stopped in its middle is not finished by another engine.
- **Declarations** are entries in `data/engine-neutral.json` (committed): from, to, when, who, why, the proof.
  They join engines in both directions and through others (the seed's, a speed-up, the next speed-up; the old one
  put back).
- **The seed** (`overture_switch.py cutover`) keeps the engine's identity before its first count and writes it into
  the new world's `world.json` after `seed`; an engine replaced in between fails the cutover.
- **A world seeded before the guard** is not checked until `engine_guard.py adopt` records the installed engine as
  its seed's; adopt refuses a world that has a record. **The way back:** a file `ENGINE-GUARD-OFF` beside the
  store, or `SCOQ_ENGINE_GUARD=0`.
- Not part of the identity: the JDK, the quests file (it has its own check), the loop's Python and `tilestore`.

**Not chosen:** a reseed on demand on the same Overture release (new tooling, about 4.5 h under HOLD per fix);
recounting only the affected quests (a new world-day path, still reading every map file); accepting the blend.
