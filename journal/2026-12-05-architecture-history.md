# The architecture history (2026-12-05, 14:30-15:00; owner: "write me a architecture history of development of this project. have some diagrams. i want to see the stages and approaches we went through. lets discuss, look at does and donts")

- Written to [design/architecture-history.md](../design/architecture-history.md), with a pointer in DESIGN.md. Five
  read-only readers, one per period (10-11 to 10-23, 10-24 to 11-08, 11-09 to 11-13, 11-14 to 11-20, 11-21 to 12-05),
  worked from git, design/topics and the journal while the world day ran. Nothing was built or tested.
- Line counts by part come from git objects at fifteen dates (a throwaway script, `git ls-tree` plus
  `git cat-file --batch`, leaving out `engine/src/main/kotlin/sc/`, `docs/data`, `docs/places`, `data/` and test
  fixtures). Main: `tools/stream` 13,234 Python lines, Rust 7,747. `rust-world-day`: 14,824 and 12,229.
- About twenty headline figures were grep-checked against their sources; the rest are as the readers cited them.
  One reader's framing was corrected: an incremental day (8,675 s on 12-01) is half of a full rebuild's 17,058 s
  (cut 3,447 + count 9,080 + seed 4,531), not "about as much as a full count".
- The ten Mermaid blocks were parsed and rendered with Mermaid 11.4.1 in headless Edge. Two labels that began with
  "+ " rendered as "Unsupported markdown: list" and were reworded. The owner got a standalone HTML with the SVGs
  inline, because a phone shows the Markdown's Mermaid as code.
- Not verified: whether world-2026-11-18.0 has had its monthly state checkpoint. The last one the commits name is
  11-26's (3e4af1732), of world-1101, whose rows were deleted on 12-04. No journal from 12-01 on mentions a newer one.
- Not verified: whether release 1 has been declared. HANDOFF still lists release day under Next.
- `do.md` and `dont.md` are unchanged. The proposed additions and five questions wait on the owner.

## The owner's answers (12-05, about 15:00, through the wizard; the first round of questions in chat text was
corrected: "wizard means use interactive wizard (as in installation wizard) to ask questions instead of just text in chat")

- Dos and don'ts: "Rewrite as today's rules". do.md and dont.md rewritten; the old text verbatim in
  [2026-12-05-the-dos-and-donts-of-10-11.md](2026-12-05-the-dos-and-donts-of-10-11.md).
- "Adding a city is a line of config": "Retire the rule".
- Normalizing: "never by road length, but maybe by km2 or population, will explore this later".
- The checkpoint: "Check after tonight's publish" (state_checkpoint.py list; make one under HOLD if missing).
- The Rust merge: "Decide later".

## The checkpoint (12-05, 20:46)

- The day of 12-05 published at 19:28 and zlib1's install lifted its HOLD. `state_checkpoint.py list`: `2026-11-14: whole`,
  `2026-11-25: whole`, nothing of world-2026-11-18.0. HOLD written 20:47; `upload --from-world` detached, pid 48940.
- 21:33 the upload ended: "uploaded 2026-12-05 to r2:sc-open-quests-archive/state/2026-12-05; every file there at its
  size; done written; the local links removed". `list`: `2026-12-05: whole`. HOLD deleted 21:35. Spend line $15.95 of $40.
