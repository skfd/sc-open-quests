# Documentation as a project (2026-12-01)

The owner asked (12:19): "we probably have some docs in the project but i want to have a look at it as technical
writers. we want to design the documentation as project and build it. lets discuss".

## The survey (12:20)

Who reads what today:

- Site visitors: `docs/index.html`, `apps/`, `privacy/`, `terms/`. The footer's "How it's counted" and "Data format"
  go to GitHub. The best method text for them is the unpublished draft `blog/how-streetcomplete-quests-age.md`.
- Data reusers: `DATA-FORMAT.md` (28 KB). It describes the files the frozen city run and `run.py history` still
  write next to the world's place files, so its "legacy" sections are not dead text: they describe files that are
  still published.
- Contributors: one line in README; `engine/README.md` (39 KB) is the real reference.
- The operator: README "Usage" and "Scheduling", HANDOFF's task lines, `REPIN.md`, `HARDWARE.md`,
  `cloudflare/README.md`, `design/topics/the-world-day-resumable.md` (PAUSE, HOLD), the `tools/overture_*.py`
  docstrings.
- Cold agent sessions: CLAUDE.md, HANDOFF, DESIGN.md's 96 topics, journal. Settled, left alone.

Gaps named: README serves five readers at once; no method page for visitors; design topics are decision records,
not the current state (22 say something was superseded); hand-typed figures ("3,317 of 3,317", "147 cities",
"67 of 192") drift.

## The owner's choices (12:25, 12:30)

- First reader: **the operator** (over site visitors, data reusers, contributors).
- Where reader docs live: **repo Markdown only**, nothing new on the site. (The build question, hand-written HTML vs
  a generator, was skipped: moot without site pages.)
- Legacy city-run text: **moved byte for byte into one file**, one link from README.
- The scheduled-task table **moves from HANDOFF into OPERATING.md**; HANDOFF names a task only when something about
  it is live.
- The "when it goes wrong" entries are **mined from the journal** by read-only agents.
- **Do it now, commit as it goes** (Markdown only, safe beside the 14:45 world day).

## Step 1: the legacy move (12:40)

README's legacy paragraph, the 40 GB setup line, the legacy command block with its paragraph and the retired
`schedule-*.ps1` sentence went byte for byte to `design/legacy-city-run.md`. DATA-FORMAT.md was left as it is, for
the reason above; it belongs to the data reusers' pass.
