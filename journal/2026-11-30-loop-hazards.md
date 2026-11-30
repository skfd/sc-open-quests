# 2026-11-30: the loop's hazard fixes

The owner's word, 11-30: "Tonight" (fix H1-H5, H7-H9 in the live loop, after the 11-30 day; the decision itself
13:51, journal/2026-11-28-rust-for-the-world-days-python.md).

## Built beside the day, merged after it

- Branch `loop-hazards`, worktree `../sc-open-quests-hazards`, off main; the 39 loop tests cherry-picked from
  `rust-world-day` (ca72bd023) first. `tests/test_loop_hazards.py`: 14 tests failed on the loop before the fixes.
- Four commits by group, not one each (fixes share lines in `main` and `finish`): start and stop (H1 H2 H4 H9),
  the record written whole (H3 H8), the log and the cover's marker (H5 H7), and the review's narrowing.
- The advisor's review caught three: H5's hook set at import would let a tool or test importing
  planet_store_day write into the live log (now set in `main()` after `started`); H8 had moved day.json's first
  write after touched/rects, widening the window where a stop leaves world.json with no day.json (now written where
  it was, then again with the seconds); H9 wrapped the whole day, turning a failed read of store.json before any day
  was taken into a STOPPED someone must clear, on a cutover day's unattended run (now only `store_tail` and the
  kept diff, once a day is taken).
- H7's caveat: a day stopped before the merge and resumed after has an old t2 marker naming no files, so its
  cover runs again (slower, same output).

## The 11-30 day and the merge

- Day 2026-11-30 done 16:41 (tier 2 reads 2,950 s, 2.3x their 21-day median), `== day done` 16:52 at generation 29,
  ended `1 days`, `publish: exit 0 in 897 s` at 17:07. No STOPPED, world-days empty, no java or tilestore running.
- `loop-hazards` rebased onto main (main had moved by a handoff commit), fast-forwarded: main at 38b7f18d1. Suite in
  main 549 passed, 1 skipped.
- main merged into `rust-world-day` (056f28b6f): two conflicts. world_day's `record_day` keeps the branch's
  `accum_rust` (SCOQ_RUST_ROWS) for touched.npy and rects.npy, with the day's log passed in; test_loop_rules took
  main's side (the LOG_HOOK reset, the H4 docstring). Suite there 593 passed, 1 skipped.
- First live run with the fixes: 12-01 14:45.
