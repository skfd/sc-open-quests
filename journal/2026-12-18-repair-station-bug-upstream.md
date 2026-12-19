# The repair station quest's bug in StreetComplete (2026-12-18)

- Confirmed by reading the source (v65.0, v65.1, master 73a8ad923; not tested in the app). SC PR 7412 (merged 12-13)
  made AddBicycleRepairStationServices a custom quest. `hasAnySupportedBicycleServices()` looks for the enum's short
  names (`pump`, `tools`, `stand`, `chain_tool`); the same quest reads and writes `service:bicycle:<name>`. So it finds
  no existing answer and always asks. No test covers the quest; no issue or PR about it was found.
- A second change in the same PR, not mentioned in its description: up to v64.1 the quest asked if any of the four tags
  was missing; the new check is shaped to ask only if none is present. Probably copied from
  AddRecyclingContainerMaterials (a guess).
- Our counts: unchanged, we count what the app does. If upstream fixes the prefix and we repin, the quest's count drops:
  with "none present" probably below v64.1's level, with "any missing" back to about that level. Not measured (the
  owner wanted the gist, not the effects).
- The owner chose a comment on PR 7412 over an issue. At 23:30 it was a pending review, visible only to the owner.
- Submitted by the owner at 23:38: https://github.com/streetcomplete/StreetComplete/pull/7412#discussion_r4986155265
  It asks about the prefix only, not about "any missing" against "none present". If nobody answers in a week or so, the
  fallback is an issue with the same content.
