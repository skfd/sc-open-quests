## Don't

Today's rules, rewritten 2026-12-05 (see [do.md](do.md) for where the 10-11 text went).

### What a number is

- **Don't publish a count of a subset of quests (the owner, 2026-11-16).** Any number that goes on the site,
  in a snapshot, a series or a place page, covers every quest type of the pinned SC version, as the full
  count does: filter quests, custom quests, area quests, notes and ageing. A faster path that handles only
  some of them (the stream's tier 1, element-only quests, a world day without area quests or their dates)
  is a test or a building block, never a publication. A world day is publishable only when it gives every
  quest, checked against a full count.
- Don't hand-write Overpass queries, and don't take filters from the OSM wiki's Turbo links (#2072). They
  drift and some are wrong.
- Don't use ohsome as the engine. Its filter language can't express regex, numbers, dates or element age.
- Don't silently approximate. A quest counted with simplified logic says so on the page.
- **Don't mix runs from different SC versions, settings or engines in one series without marking the break.**
  An engine fix rides the monthly reseed instead of blending two engines
  ([engine-fixes-ride-the-monthly-reseed.md](engine-fixes-ride-the-monthly-reseed.md)).
- Don't treat open OSM notes as noise. The app hides a quest whose centre sits exactly on an open note.
- **Don't normalize by road length (owner, 2026-12-05).** Per km² or per resident is open, for later (BACKLOG).

### Running it

- **Don't work beside the running loop.** That covers builds, tests, engine runs, and walking `.scratch` or
  `~/Code` from 14:45 until the publish ends. Work in the gaps or under HOLD.
- **Don't publish a day that hasn't passed the gate.**
- **Don't delete under a live world without checking its paths.** A clean-up on 11-27 removed the live
  world's cells.
- **Don't trust a URL because its files are equal.** Check the production URL itself (11-11: every file was
  equal while `/` looped).
- **Don't leave dead code on the loop's path.** A retired job's leftovers can still stop the loop.
- Don't schedule at 12:00 or 12:30; the sibling trackers use those slots.
