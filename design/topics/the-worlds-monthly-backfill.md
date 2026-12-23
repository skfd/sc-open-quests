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
- **One plan for all 118:** the live world's at `init`, so an Overture switch during the backfill does not move it. The
  cells' boundaries and the parts registries are copied. The outlines are only in `parts.cache` (hard-linked, else
  copied): the registries' `geometry` strings are its keys, so they stay as written, `init` refuses a plan with an
  outline the cache lacks, and no GeoJSON is copied. The engine runs in the driver's folder, so the old world can go.
- **One notes dump for all 118,** the newest at `init`, clipped once per plan file: it holds every note with its dates.
- **The pin** is one digest over engine, quests file, plan and (by size and time) parts.cache and the notes clips. It is
  checked before every month and stands in every marker, in counts.json and in check.json.

## The steps (`tools/world_months.py`)

Every command takes `--root`; a canary or a proof is a root of its own (`init --only f4,f113 --check-cities berlin`).
Every step goes on at its markers, and every output is written under a temporary name and renamed. One process at a time
works on a root (`driver.pid`).

1. `init`: the folder `.scratch/world-months/`, with engine, quests, plan and notes clips as above. `--base` is the
   checkout they come from and whose loop is kept clear of: the markers of a worktree are not the loop's.
2. `trim`: the planet history file, 2017 on (`osmium time-filter` to the range 2016-12-31 to 2027-01-01, so a finer grid
   of dates can follow from the same files), user metadata dropped (`add_metadata=version+timestamp`). It takes a local
   file or stdin. It reads its input once, so the download could be piped through it and the 171 GB never lie on the
   disk. From stdin it wants the bytes or the md5 the source names, since a download that breaks off between two blocks
   reads as a whole file. Only osm-extracts downloads, so who fetches is the owner's question (HANDOFF, "Waiting").
3. `cut`: first the check cities' own clips out of the trimmed file, then the plan's 128 files with history,
   `complete_ways`, regions first, as `world_cells.cut`. After it nothing reads the trimmed file; `--drop-trim` deletes it.
   Its memory (Berlin, 12-18): osmium's peak about 7.6 GB plus 3.6 GB per history output, so 8 outputs a pass are
   about 36 GB of docker's 43; watch the first pass (`WORLD_CELLS_MAX_OUTPUTS`). Disk at the end of stage 1: trimmed
   file and regions, about 250 GB.
4. `run`: for each month in order, for each file, slice at T and count, then `sum` and `check`. A thread slices at most two
   files ahead of the engines; `world_cells.schedule` (the loop of `world_cells.count`) starts engines as the commit
   charge allows. A file counted is marked and its slice deleted. A month that passes loses its work folder (its
   snapshots are GBs); one that fails stops the run.
5. `sum`: the month's cells added up by place into `months/<YYYY-MM-01>/counts.{json,npz}`. Refused while a plan file is
   uncounted or of another pin. As on a world day, each cell is also a part, `city:<cell>`.
6. `check`: cities counted whole from their own clips (so the check does not lean on the cut) against the same month's
   `osm-<city>` parts; the owner's 0.1% bar on open quests, per city and over all, as the daily gate. Eight cities, one
   cut pass: Toronto, Vancouver, Berlin (in two plan files), Paris, London, Moscow, Istanbul, Stockholm. A month
   without a passing check is not published.

**The gap** (`closed`): nothing starts from 40 minutes before the daily run (19:45Z, 14:45 in winter; a long step looks
as far ahead as it takes) until that run has published. The markers alone do not say that: RUNNING goes before the publish,
the publish lock is there only inside it, and a started task may wait hours before it claims RUNNING. So the loop's
log must hold the day's `publish:` line, or `refusing:` (a STOPPED); a run that never says it counts as gone after the
task's 12 h. RUNNING, the publish lock, `.scratch/rust-shadow` and the loop's PAUSE close it at any hour. HOLD does not: it
only keeps days from being taken. The driver's own `PAUSE` file in its root holds it alone: place it for an Overture
switch's engines. Below 60 GiB free it waits too.

## The format between the driver and the site

`months/<YYYY-MM-01>/counts.{json,npz}` is a world day's `counts/<D>/` (`tools/stream/place_counts.py`): `part`, `quest`,
`m`, and beside it clock, measures, quests, parts. `measures` holds only `open` and `agedOnly`, read by name. A passing
check is `months/<M>/check.json` with `"ok": true`.

## On the site

The daily files do not change. A place's months are a file of their own, `months/<id[:2]>/<id>.json`, in a place file's
form, with change points counted in months; `latest.json` names the months that are published. The page puts them
before the days, and must work with no month published. So a round of months rewrites only months files, and the daily publish stays as it is. A
round is about 1M files written to R2, about $5: publish after the Januaries and at the end, not after each month.
