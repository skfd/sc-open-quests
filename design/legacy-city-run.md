# The legacy city run (retired 2026-11-26)

**2026-12-03:** `run.py planet`, its task `kk-SCOpenQuests-planet` and `schedule-planet-*.ps1` are removed (owner: the
planet job is not needed; [topics/the-planet-job-monthly-with-clips.md](topics/the-planet-job-monthly-with-clips.md)).
The lines on them below are as they were moved here.

The per-city run's operator text, moved here byte for byte from README.md on 2026-12-01 so the README and
OPERATING.md describe only the world day. The run's code stays until its clean-up
([journal/2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md](../journal/2026-11-26-the-city-runs-clean-up-after-the-world-dailies-run-well.md)).
`run.py history` is not part of it: it still writes the city files up to `config/city-files.json`'s day, and
DATA-FORMAT.md still describes the files it reads and writes.

## What it was (README, "How it works")

**Legacy, retired 2026-11-26:** the per-city run counted each region's Geofabrik extract or osm-extracts clip
(`config/regions.json`) per city polygon into `data/archive/` and rebuilt `docs/data/` with `run.py history`.
The world day counts the cities now; the city files in `docs/data` end on 2026-11-25 (`config/city-files.json`).

## Setup (README, "Setup")

- Legacy city run: about 40 GB of free RAM for a full Ontario pass (53 cities; the engine's heap is 40 GB).

## Commands (README, "Usage")

Legacy, the city run (retired 2026-11-26; kept until its clean-up):

```bash
python run.py download   # osm-extracts fetch <extract> once per distinct extract (it skips an unchanged one)
python run.py count      # engine on each region's newest extract -> data/archive/<region>/snapshots/ (skipped if counted)
python run.py backfill   # count every dated extract still in the store
python run.py update     # download, count, history, then commit "data <asOfDate>" and push (--no-push: commit only)
python run.py planet     # (its monthly task is disabled, its fate undecided) osm-extracts fetch planet-history, osm-extracts recut (every clip), the
                         # months the regions on clips lack, the "cadence": "weekly" regions -> archive,
                         # history, commit "data planet <date>", push (--no-push)
python tools/backfill_history.py months --region europe-west --region europe-central --region europe-east --region europe-msk [--step 12]   # a clip's regions by hand, sharing each slice
python tools/clip_polygon.py europe   # after adding a city to a clip's region: its polygon and .poly files
```

`update` was the city run's scheduled entry point and `planet` its monthly one. A region counted from an
osm-extracts clip (`"extract": "europe"`: the planet inside a polygon, kept current by the daily
diffs) went through `update` like a Geofabrik one; `planet` re-cuts the clip and adds its monthly points. A second
run on the same extract downloads nothing, counts nothing and commits nothing. `count --force` recounts.

## Scheduling (README, "Scheduling (Windows)")

`schedule-add.ps1`/`schedule-remove.ps1` are the retired city run's and
`schedule-planet-*.ps1` the disabled monthly planet job's.
