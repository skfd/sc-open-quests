# 2026-12-05: the repo's first impression

Night-advisor suggestion mkt-20261109-5 (marked taken 12-04): one description for site and repo, topics, a real
picture at the top of the README. The site's og tags and monthly share card were already done (11-23 to 12-02).
Owner's boundary: repo hygiene only, no public posts before release 1.

- Topics added on GitHub (owner: "2,3 -- yes"): streetcomplete, openstreetmap, osm, open-data, statistics,
  data-visualization. The advice's `canada` was dropped: the project counts the world now.
- README: the share card (`docs/img/share-card.png`, linked to the site) sits above "Start here". The path is
  relative, so the monthly "Share card" commit updates it; the alt text names no date or number so it never goes
  stale. The fixture screenshot under the preview steps stays.
- Still open: the GitHub description (still "per Ontario city"), being compared with the site's text. The repo's
  social preview is GitHub's generated card; uploading the share card is a manual step, left for near release.
- Description (owner chose their own wording, "k", 12-05): "How many StreetComplete quests are still open in your part
  of the world." Set on GitHub and as the site's `description` and `og:description` (`docs/index.html`), so it
  deploys with the next `run.py site`. Weighed and set aside: adding "and how that has changed" (history) and "counted
  daily with the app's own filters".
