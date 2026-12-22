# The month driver, built and proved on Berlin (2026-12-16 evening to 12-18 evening)

`tools/world_months.py` (init, trim, cut, run, sum, check, status), its tests `tests/test_world_months.py`, and
`tools/world_months_proof.py`, which holds it against the old order. Written 12-16 22:30-22:55; the proof waited for the
Rust shadow rehearsal (22:50 to about 01:30), then the PC crashed on 12-17, and it ran on 12-18 18:24-18:36.

## What was built

- **world_cells, reused, not copied:** `extract`/`cut` take `history` (`--with-history`, `complete_ways`, outputs
  `osh.pbf,add_metadata=version+timestamp`, osmium -v's lines in `extract-<tag>-<pass>.log`) and a `gate`; the
  memory-gated loop of `count` is `schedule(queue, one, ..., gate, ready)`; `engine` takes `bat` and `cwd`; `notes` a
  dump; `failure` tells memory refusals from errors. place_counts.write takes other measures and more head keys.
  Without the new arguments nothing changes (its tests and the whole suite pass: 582 passed, 3 skipped, 12-18).
- **The pin:** init copies the engine, the quests file, the plan's cells (boundaries rewritten relative to the root)
  and parts registries (as written: their `geometry` strings are parts.cache's keys), the check cities' config and
  boundaries, and clips the notes dump once. parts.cache is hard-linked for the whole plan; for `--only` a small one
  with only the plan's outlines is written (PartsCache.kt's layout; Berlin's f4+f113: 167 MB of 5.8 GB). The engine
  runs with its cwd in the root, so the root stands alone. One digest over all of it is in every marker.
- **The gap is `closed(now, markers, lines, ahead)`,** pure, tested case by case; the markers are the loop's own paths
  (store_lock, day_cache, overture_switch) rebased on `--base`, since a worktree's are not the loop's. Held against
  the real log of 12-10 to 12-16 by the half hour: closed 14:05 to each day's publish (17:10-18:02), and 12-10
  01:00-05:39 for the catch-up run started by hand at 00:55.
- **Sum's format:** `parts` is the plan's whole list (every place of every registry, sorted, then `city:<cell>`),
  the same each month, so a place with nothing open is listed without a row; sum refuses a month with a plan file
  uncounted, of another pin, or whose snapshot lacks a part of its registry. `quests` is every quest the engine
  counted (quests.json's `supported`, the note quest first), equal in every file or refused; 193 with 64.1.
  `scVersion` ("64.1") comes from the pinned quests file, and a snapshot saying another version is no count. The
  note quest is in the snapshot's parts already (the engine counts it per part from the notes clip): 732, 1,150 and
  3,593 of it in the cells at the three months.

## The Berlin proof (root `.scratch/proof-berlin` in the worktree, deleted after; logs kept in this entry)

Engine: the copy of main's install taken 12-16 22:36 (built 11-26, SC 64.1, *before* `engine-inline-boxes`), quests
v64.1, notes `planet-notes-261218`, plan f4 and f113 of `world-2026-11-18.0` (16 cells, 19,269 parts with the
`city:` cells), check city Berlin. Clip `berlin-history-261005.osh.pbf` (413,350,646 bytes), read only.

| step | seconds | in | out | osmium peak |
|---|---:|---:|---:|---:|
| init (plan, subset parts.cache) | 8.3 | | 0.3 GB root | |
| init notes (one pass over the 261218 dump, 3 clips) | 169.8 | | 81+25+... MB | |
| trim | 16.4 | 413,350,646 | 294,561,668 (71.3%) | 7,969 MB |
| cut: check clip of Berlin | 21 | 294.6 MB | | 11,226 MB |
| cut: stage 1, r14 | 22 | 294.6 MB | | 11,347 MB |
| cut: stage 2, f4 + f113 | 25 | r14 | | 14,812 MB |
| cut in all | 68 | | 582,850,965 (three outputs) | |
| a month: slice f4 / f113 | 5.0-7.1 / 1.0-1.2 | | 46.5-99.5 MB / 1.2-2.2 MB | |
| a month: engine f4 / f113 | 13.4-19.4 / 3.9-4.8 | | | |
| a month: sum | 0.1-0.2 | | npz 41-49 KB, json 313 KB | |
| a month: check (slice and count Berlin whole) | 20-32 | | | |
| a month in all | 86-97 | | | |

(A month's count step is 60-65 s for 18-24 s of engine: world_cells' STARTUP_S keeps 45 s between engine starts.
On the planet's files, which run longer than that, it costs nothing.)

**Trimmed against whole, every object as OPL with version and timestamp, at 00:00Z:** 2017-01-01 5,194,321
objects, 2020-01-01 6,263,846, 2026-09-01 9,286,425: equal (sha256 of the OPL). The trimmed file's slices are 11-15%
smaller (no user metadata). The unit test `test_a_slice_of_the_trimmed_file_is_the_slice_of_the_whole` does the same
on a small history made for it (created, changed and deleted just before, at and after the first clock), from a file
and through stdin, and a stdin short by a byte is refused.

**The driver against the old order** (the untrimmed clip sliced at the month, cut with `-s smart` into f4 and f113,
counted by the same pinned engine, quests, notes, cells, parts and flags):

| month | numbers of the 16 cells (quests, denominators, parts, partsAged) | differ | rows of the month's counts held against the old order's cells added up | differ |
|---|---:|---:|---:|---:|
| 2017-01-01 | 44,568 | 0 | 20,757 | 0 |
| 2020-01-01 | 47,070 | 0 | 22,314 | 0 |
| 2026-09-01 | 47,409 | 0 | 21,596 | 0 |

**No difference at all.** The check (Berlin whole from its own clip against osm-berlin over the cells):
951,464 / 951,460 (AddHousenumber -4), 1,105,102 / 1,105,104 (AddHousenumber +1, AddBarrierOnRoad +1), 1,115,608 /
1,115,610 (AddHousenumber +2): the outline against the boundary file, as on 11-27, far under the 0.1% bar. (11-27's
numbers were at 12:00Z, these at 00:00Z.)

## What was not tested

- A planet-sized cut: memory of 8 history outputs at once, the read rate, the 16 regions.
- Two engines at once, and the gap closing in the middle of a real month (only in unit tests, with fakes).
- `trim` from a real download on stdin (only a file through stdin in the test), and a pause of hours inside a month.
- Check cities other than Berlin, and the `init` of the whole plan (the hard link of parts.cache, 128 notes clips).
- The months' publish (the site side is another branch).

## The planet, estimated

Assumptions: the history file in January about 172 GB (history-261102 was 170.7); Berlin's ratios hold; osmium
through Docker's bind mount, as here; the world's 128 files counted in 2.2-2.5 h a month at today's size
(design, "Batch engine speed-up"), and 2017 at about half of that (Berlin's 2017 slice is 47% of 2026-09's).

- **trim:** 172 GB to about 122 GB. At Berlin's 25 MB/s in, 1.9 h; at the 54 MB/s the Ontario clip read, 0.9 h.
- **cut:** a pass for the 8 check clips, 2 stage-1 passes over 122 GB, then 16 region passes over about 125 GB: about
  4 x 122 GB read at 13-14 MB/s (Berlin, everything written) = about 10 h, or 2.5 h if read-bound at 54 MB/s.
  **Memory is the risk:** osmium's peak was 11.2 GB for one history output of a 0.3 GB file and 14.8 GB for two,
  so about 7.6 GB plus 3.6 per output (dense id sets over 14 billion node ids, the same size on the planet). Eight
  outputs: about 36 GB of docker's 43. Watch the first stage-1 pass; `WORLD_CELLS_MAX_OUTPUTS=6` lowers it at the cost
  of a third pass.
- **Disk:** at the end of stage 1 the trimmed file and the 16 regions, about 122 + 125 = 250 GB (more than 12-16's
  230), then about 125 GB of files and the check clips for as long as the months run, after `--drop-trim`. A month's
  work folder holds its 128 snapshots (about 2 GB) and two slices until it passes.
- **A month:** slicing 125 GB at Berlin's 50-60 MB/s is about 40 min of one thread, hidden behind the engines; the
  engines 1.2-2.5 h; sum minutes; the check's 8 cities about 5-10 min. About 1.5-3 h a month: 118 months in about
  175-350 h of gap, at about 20 h of gap a day **9-18 days**.
