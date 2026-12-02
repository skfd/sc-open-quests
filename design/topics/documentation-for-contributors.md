## Documentation for contributors (2026-12-01)

Owner's choices, 12-01. The docs are treated as a project, one reader at a time: the operator first
([OPERATING.md](../../OPERATING.md), done 12-01), contributors second. Reader docs live in repo Markdown only, nothing new
on the site. Story: [journal/2026-12-01-documentation-as-a-project.md](../../journal/2026-12-01-documentation-as-a-project.md).

**Reader: both, layered.** `CONTRIBUTING.md` is the front door for an outside contributor: the site, quest logic and
engine tests need no big machine. The architecture, data-flow and data-structure docs go deep enough for a future
maintainer, or a cold agent session, to take over the whole pipeline.

**In scope:**

- `CONTRIBUTING.md`: what to work on without the big machine, setup per component, tests, house rules.
- Architecture: context, the parts and what each owns, the invariants.
- Data flows: the world day, quest definitions, places, notes, the two release flows (SC repin, Overture switch).
- Data structures: the internal formats. `DATA-FORMAT.md` stays the published contract for data reusers.
- Glossary and code map.
- Component guides: refresh `engine/README.md`; new guides for `tilestore/`, `tools/stream/` and the site.
- Recipes (task how-tos) and a testing guide.

**Out of scope:** generated API reference; the "keeping it true" set (a docs checker, status lines on design topics, a
CLAUDE.md rule), which the owner left out on 12-01.

**Diagrams:** Mermaid in the Markdown, which GitHub renders.

**Not under `docs/`:** that folder is the published site and a change there deploys. The site's own guide lives with
the other contributor docs.

**After contributors (owner, 12-01):** no docs for data reusers or site visitors for now (BACKLOG).
