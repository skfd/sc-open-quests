# The world's monthly backfill: how it is built (2026-12-16, release 2)

Decided by the owner on 12-16 ([journal/2026-12-16-the-backfill-talk.md](../../journal/2026-12-16-the-backfill-talk.md)):
monthly first, the latest StreetComplete version when it starts, one cut of a trimmed history file in January. The rest
here is the builder's, and can be changed until the first month is counted.

## What is counted

- **118 months:** 2017-01-01 to 2026-10-01; the world's own days start 2026-11-01. Order: the ten Januaries, then
  July, then April and October, then the rest.
- **The clock is 00:00Z,** as the world's days (the cities' own months are at 12:00Z and stay as they are).
- **One engine for all 118.** At `init` the driver copies the installed engine and the newest quests file into its own
  folder and records their hashes; a month counted by anything else is refused. So a repin or an engine fix during the
  backfill cannot split it. The real `init` runs after the 01-01 switch, when the repin is in; a test uses a root of its own.
- **One plan for all 118:** the live world's at `init` (files, cells, parts, outlines, parts.cache), by hard link or copy,
  so an Overture switch during the backfill does not move it.

## The steps (`tools/world_months.py`)

1. `init`: the folder `.scratch/world-months/`, with engine, quests and plan as above.
2. `trim`: the planet history file, 2017 on (`osmium time-filter` to a range that starts a day before the first
   month), user metadata dropped (`add_metadata=version+timestamp`). It takes a local file or stdin. It reads its input
   once, so the download could be piped through it and the 171 GB never lie on the disk; but only osm-extracts
   downloads, so who fetches is the owner's question (HANDOFF, "Waiting").
3. `cut`: the trimmed file into the plan's 128 files with history, `complete_ways`, regions first, as `world_cells.cut`.
4. `run`: for each month in order, for each file, slice at T and count. Work only in the gap: never from 40 minutes
   before 14:45 until the loop's publish has ended, nor while RUNNING, the publish lock, `.scratch/rust-shadow` or a PAUSE file is there.
   A file counted is marked and its slice deleted; a rerun goes on at the marks.
5. `sum`: the month's cells added up by place into `months/<YYYY-MM-01>/counts.{json,npz}`.
6. `check`: cities counted whole from the trimmed file before the cut (so the check does not lean on the cut) against the same month's `osm-<city>` parts; the owner's 0.1% bar.
   A month without a passing check is not published.

## The format between the driver and the site

`months/<YYYY-MM-01>/counts.{json,npz}` is a world day's `counts/<D>/` (`tools/stream/place_counts.py`): `part`, `quest`,
`m`, and beside it clock, measures, quests, parts. `measures` holds only `open` and `agedOnly`, read by name. A passing
check is `months/<M>/check.json` with `"ok": true`.

## On the site

The daily files do not change. A place's months are a file of their own, `months/<id[:2]>/<id>.json`, in a place file's
form, with change points counted in months; `latest.json` names the months that are published. The page puts them
before the days, and must work with no month published. So a round of months rewrites only months files, and the daily publish stays as it is. A
round is about 1M files written to R2, about $5: publish after the Januaries and at the end, not after each month.
