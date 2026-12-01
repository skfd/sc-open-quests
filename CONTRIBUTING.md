# Contributing

Thanks for looking. This project counts the open [StreetComplete](https://streetcomplete.app/) quests in every place
in the world, every day, with StreetComplete's own code, and publishes them at
[street-complete-statistics.comentality.com](https://street-complete-statistics.comentality.com). What it is and why:
[README.md](README.md). As of 2026-12-01.

## What you can work on without the big machine

The daily world count needs a large Windows machine with a local planet store (about 200 GiB free on a good day and
a large commit charge: [OPERATING.md](OPERATING.md); the 11-06 hardware plan is [HARDWARE.md](HARDWARE.md)). Most useful
changes don't:

- **The site** (`docs/`: plain HTML and JavaScript, no build step). Serve the repo root, open `/docs/`, point it at the
  test fixture. [contributing/site.md](contributing/site.md).
- **Quest logic** (`engine/`, Kotlin). The engine runs StreetComplete's vendored code; its unit tests run anywhere with
  JDK 21, and a count runs on any small `.osm.pbf` extract. Ports of StreetComplete's custom quests follow
  StreetComplete's code and nothing else. [engine/README.md](engine/README.md),
  [contributing/recipes.md](contributing/recipes.md).
- **Tests and tools** (`tests/`, `tools/`): most Python tests run without the planet.
  [contributing/testing.md](contributing/testing.md).
- **The docs**, including these.

The world day itself (`tools/stream/`, `tilestore/`) can be read, tested in parts and changed, but only proven on the
machine that runs it: say what you changed and why, and the operator lands it between two days.

## Set up

| For | You need |
|---|---|
| Python tools and tests | Python 3.14, `python -m pip install -r requirements.txt` (no venv) |
| The engine | JDK 21 (the project uses Android Studio's bundled JBR); `cd engine; .\gradlew.bat installDist` |
| The tile store | Rust stable, MSVC (Windows only); `cargo build --release` in `tilestore/` |
| The Worker's tests | Node; `npm install` in `cloudflare/` |
| The site | a browser and `python -m http.server` |
| The full pipeline | all of the above, Docker (osmium), the owner's osm-extracts tool next to this repo (not public), rclone and wrangler set up for Cloudflare, and the prerequisites in [OPERATING.md](OPERATING.md), "Prerequisites of the machine" |

**What runs where.** The project is developed and run on Windows. The site, the Python tests and the docs work
anywhere (Python tests that need the built engine or tilestore skip without them). The engine is plain Kotlin on the JVM, but its launcher is a `.bat` and its Gradle build defaults to the
owner's paths (`osmData`, a 24 GB test heap in `engine/build.gradle.kts`): on macOS or Linux, run it through
`./gradlew` and pass your own paths. The tile store builds on Windows only (it calls Windows' disk APIs), and the
world day and its scheduled tasks are Windows-only too.

## Run the tests

```bash
python -m pytest tests                # Python, from the repo root (not unittest: it misses eight files)
cd engine && ./gradlew.bat test       # the engine
cd tilestore && cargo test            # the tile store
```

There is no CI: run the suites that cover your change before you send it. What each suite needs and skips:
[contributing/testing.md](contributing/testing.md).

## Read in this order

**To fix the site or a quest's count:**

1. [contributing/architecture.md](contributing/architecture.md): the parts and the rules they keep (ten minutes).
2. For the site, [contributing/site.md](contributing/site.md). For a count,
   [engine/README.md](engine/README.md) ("Build, run, test", "How a count is made") and
   [contributing/recipes.md](contributing/recipes.md) (investigating a count, porting a quest).
3. [contributing/testing.md](contributing/testing.md) before you send it.

Look words up in [contributing/glossary.md](contributing/glossary.md) as you meet them; don't read it first.

**To take over the pipeline:**

1. [contributing/architecture.md](contributing/architecture.md).
2. [HANDOFF.md](HANDOFF.md) (what is live now) and [OPERATING.md](OPERATING.md) (how to run, stop, resume, repair).
3. [contributing/data-flows.md](contributing/data-flows.md), the world day first.
4. The component guides: [tools/stream/README.md](tools/stream/README.md), [tilestore/README.md](tilestore/README.md),
   [engine/README.md](engine/README.md), [cloudflare/README.md](cloudflare/README.md),
   [tools/sc-harness/README.md](tools/sc-harness/README.md).
5. [contributing/data-structures.md](contributing/data-structures.md) as a reference for the formats;
   [DATA-FORMAT.md](DATA-FORMAT.md) for the published JSON.
6. [contributing/recipes.md](contributing/recipes.md) for tasks; [REPIN.md](REPIN.md) for a new StreetComplete
   release.

For either: [contributing/code-map.md](contributing/code-map.md) says where everything is and where to change what;
the design topics, indexed in [DESIGN.md](DESIGN.md), say why.

## The rules

1. **StreetComplete's code decides what a quest is.** No hand-written filters; ports copy StreetComplete's logic, and
   the vendored source under `engine/src/main/kotlin/sc/` changes only through `engine/sync-sc.ps1` at a repin.
2. **Every quest is counted.** Nothing published counts an easier subset.
3. **Read-only to OpenStreetMap.** Nothing here edits OSM.
4. **No build step for the site**, and no server of its own. Anything under `docs/` is the published site: it goes
   live on the next publish.
5. **Dependencies are few and listed**: Python packages in `requirements.txt`; the site vendors its two libraries in
   `docs/vendor/`.
6. **Text files are LF.** Scripts write text with `newline="\n"`.
7. **Nothing the world day runs changes while a day runs** (from 14:45 until its publish, Toronto time): the loop
   loads code from disk mid-day. Such changes land between days ([OPERATING.md](OPERATING.md), "Changing code or
   binaries").

## Sending a change

- Issues and pull requests: [github.com/skfd/sc-open-quests](https://github.com/skfd/sc-open-quests).
- `main` moves every day (the publish commits site data), so rebase onto it before you send. The owner merges.
- Say which suites you ran and what they printed. For a count change, say which places and quests move and why
  (an oracle or app check if you can: [contributing/testing.md](contributing/testing.md)). A change that moves
  counts is installed with the next monthly reseed, on the 1st, not the next day: the world keeps rows counted by the
  engine of its seed ([design/topics/engine-fixes-ride-the-monthly-reseed.md](design/topics/engine-fixes-ride-the-monthly-reseed.md)).
- If the app itself is wrong, that is StreetComplete's to fix: report it
  [upstream](https://github.com/streetcomplete/StreetComplete/issues); this project follows the app.
- Keep a pull request to one change; the operator installs at most one change to the world day per day, so a failed
  gate has one suspect.
- By contributing you agree your work is licensed under the [GPL-3.0](LICENSE), like the rest of the code. The
  published counts are ODbL ([README.md](README.md), "Licence and attribution").

## Writing the project's own docs

The repository keeps its working state in Markdown, with rules of its own ([CLAUDE.md](CLAUDE.md)):
[HANDOFF.md](HANDOFF.md) holds what is live and is rewritten in place; `journal/` is the append-only story; a settled
decision gets a file in `design/topics/` and a line in [DESIGN.md](DESIGN.md); a parked idea goes to
[BACKLOG.md](BACKLOG.md). None of it goes under `docs/`.
