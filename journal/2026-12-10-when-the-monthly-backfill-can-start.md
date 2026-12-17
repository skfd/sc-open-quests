## When the world's monthly backfill (release 2) can start (2026-12-10, evening)

- **Asked (owner, ~18:00):** "how about monthly back fill when can we start doing that?"
- **Answer given:** not before 12-14 (speed queue steps 3-6 and the power-throttling trial, judged by engine CPU on
  12-14, would be disturbed by engines in the gaps); 118 months at 2.5-3.5 h are 12-17 days of the machine, about
  three weeks in the gaps between daily runs; months coarse to fine (ten Januaries first, about 30 h); pause for the
  01-01 Overture switch (its reseed needs disk and memory). The switch is not a blocker for months: past days already
  join a new world by place id (`overture_switch.join_days`). Still to build: a driver for world months, a planet
  canary of the history cut (border-crossing multipolygons), a per-month check against a Europe clip cut from the same
  history, the site's world monthly points. Known seam: the cities' months before 11-02 predate the 64.1 repin.
- **Disk measured 18:05 (read-only, no day running):** C: 1,704 GiB used, 184 free. Live: tile store 348 GB, world
  2026-11-18.0 136 GB, `planet.loc` 108 GB. Freeable: `~/Downloads/Old_Downloads` 159 GB (owner's own), Docker data
  about 60 GB, `~/.android/avd` 30 GB (three AVDs: `mapsme-fork-watch`, `Medium_Phone`, `SC_Video`, two of them other
  projects'), project leftovers about 32 GB not hard-linked elsewhere (`world-1101` 20.0 of 33.4, `oracle-1101` 5.7,
  `clip-1102` 2.4, `switch/2026-11-18.0` 2.6 of 15.2, `world-places` 1.2 of 6.6), temp and caches about 13 GB.
- **Owner's choices:** disk on C: (not an external drive or a second machine); "Everything but Old_Downloads". The cut in
  4 passes brings the peak from about 345 GB to about 205 GB, so about 135 GB must be freed beyond the 70 spare; without
  Old_Downloads that is tight (Docker's share uncertain) and may need 5-6 passes.
- **Not done yet:** nothing deleted. The AVDs and Docker are machine-wide and other projects use them: ask before
  touching them (which AVD; Docker prune or compact). The project leftovers go when the backfill starts.
- **Follow-up scheduled (owner, 12-10 ~18:05 local):** "we will reconvine on 15th, schedule a session on 16th to continue discussion"; a one-shot message into this session at 12-16 18:30 Eastern (trigger trig_01Th3VAry7Z3GQxhV6Y9aziB).
  **Changed (owner: "maybe new session not this one"):** that trigger deleted; instead the one-shot Windows task
  `kk-SCOpenQuests-backfilltalk` at 12-16 18:30 runs `.scratch/backfill-talk/start.ps1`, which opens a new session in
  the repo with `SessionCli new --in <repo> --prompt` (text in `prompt.txt`, output to `start.log`). Delete the task
  after it has fired.
