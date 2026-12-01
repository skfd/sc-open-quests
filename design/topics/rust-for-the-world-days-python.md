## Rust for the world day's Python: the world day only, later (2026-11-28)

Owner, 11-28 about 00:05: "we need to consider replacing all python code with rust please"; chose at 00:33 "World day
only, later". The survey and its numbers: journal/2026-11-28-rust-for-the-world-days-python.md.

**Since (as of 11-30):** under way on branch `rust-world-day`, not merged: sixteen steps in `tilestore`, each proven
equal on real data behind a `SCOQ_RUST_*` switch; the loop's rules and the order of the rest in
[the-world-loop-in-rust-what-it-must-keep.md](the-world-loop-in-rust-what-it-must-keep.md). Merged only once the whole
world day is in Rust (owner, 11-28 01:55).

- **Only the world day's data work is a candidate** (~8.8k lines: `tools/stream/` `world_day`, `world_tier2`,
  `world_state`, `tier2`, `store_context`, `stream`, `notes_day`, `planet_store_day` and the rest it reaches, plus
  `world_cells.py`). It goes into the `tilestore` binary, step by step, where the pieces mostly exist: the diff parser
  (`osc.rs`), the node file (`locfile.rs`), the PBF writer. `stream.py`'s pyosmium (`read_diff`, the node lookups,
  `write_small_pbf`) is part of it.
- **The glue stays Python:** `run.py`, the publish, the Overture tool, cloud upload, spend breaker, site and share-card
  scripts. Their time is uploads, DuckDB, the Claude judge and a browser; Rust buys little there.
- **The Kotlin engine stays:** it is the quest logic, pinned to StreetComplete and checked against it (the 11-06 topic,
  "A rewrite in a systems language: discussed, nothing built").
- **Not run daily is deleted, not ported:** the Python tile store (BACKLOG), `proto/`, the Overpass bench and the like.
- **Each step is proven the house way:** its output equal to the Python step's over real days before the Python goes;
  its tests re-pointed to the Rust.
- **Order is decided by measure, not by size:** a step is ported only if 11-28's (or a later clean day's) `steps.json`
  shows it costs, after the 11-26 pools. What Rust may buy: speed on Python loops (tier 1's rewrite, tier 2's delta,
  the diff read, node lookups) and less of the commit the loop's own process takes from the engines (17 GB on 11-24;
  unmeasured). Little for the 558,000 small engine files, which are bound by the file count.
- **When:** building brought forward (owner, 11-28 about 00:40: "I think I would like to start building now in work
  tree please", then "work autonomously thorugh the night pls"): code on branch `rust-world-day` (worktree
  `../sc-open-quests-rust-day`) from 11-28; nothing of it merged into the live loop before the 12-01 cutover and
  release 1. Builds and equal-output runs in loop gaps or under a HOLD, never beside a running world day.
- **The whole world day, merged only when complete (owner, 11-28 about 01:55: "will merge after complete rust rewrite
  is done"; then, asked as a wizard, "The world day" and "Step by step, loop last").** Every step `planet_store_day`
  runs moves to Rust on branch `rust-world-day`, one at a time, each proven equal on real data; the orchestrator
  (`planet_store_day`, `world_day`'s skeleton, `engine_room`, `day_cache`, `qos`, `day_metrics`) goes last; then whole
  days run in shadow against main's before the merge. The branch is rebased on main often (other sessions change the
  same Python). Publish, the Overture tool, cloud and site scripts stay Python; the Kotlin engine stays. The order is
  no longer "only what costs": all of it goes, the largest measured costs first.
- **The first step, chosen by the agent overnight (the owner left it to it):** tier 1's small PBF
  (`stream.write_small_pbf`) as `tilestore smallpbf`, then the diff reader (`stream.read_diff`) if a Rust read plus
  the Python load beats pyosmium. Self-contained, provable equal on real diffs without the world's files, and it
  takes pyosmium off the daily path; the larger costs wait for 11-28's `steps.json`.
