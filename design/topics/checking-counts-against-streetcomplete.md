## Checking our counts against StreetComplete: three questions, three checks (2026-11-28; owner: "c")

The owner, 11-28 about 17:45: "we walked far now and has complex system. how do we make sure our quest counts match
what streetcomplete app would see?" Whether our numbers match the app comes down to three separate questions. Each one
has its own check:

1. **Same rules as SC?** The quest logic, element by element, against SC's own classes. What existed: the oracle
   (`tools/sc-harness` CheckCustomQuests) covers the 52 custom quests, last recorded run at the v64.1 repin (11-03,
   identical sets); speed-up rounds 4-6 (11-15) rewrote ports and say "not rerun". `SnapshotReproductionTest` holds
   the engine to its own earlier output, not to SC. Nothing holds the 138 filter quests against unpatched SC code
   (`SC-VERSION.txt` lists seven patches). The note quest and country gating are outside the oracle.
   **Check:** rerun the oracle on today's engine (Guelph, Bremerhaven, a city outside Canada and Europe), then make
   it a standing check after any engine change, extended to filter quests and country gating.
2. **Same numbers through the pipeline?** The world day (cells, tier 1/2, store, Rust steps) against a direct engine
   run. What existed: the daily gate, 32 European cities, 0.1% bar. Nothing recurring outside Europe (other
   countries' rules, time zones, polar and antimeridian cells). **Check:** a few cities outside Europe in the gate.
3. **Same as a phone?** Everything above `getApplicableElements` is modelled, never compared with the app: download
   extent (our unit is "the whole city downloaded"; per z16 tile some quests read up to 59% lower), the
   centre-in-downloaded-area rule, note hiding, default-enabled quests, locale, relations with members not
   downloaded. **Check:** one run of SC v64.1 (debug build) in the Android emulator on a small quiet area, the
   app's own stored quests against the engine on the same box, each difference explained element by element (the
   app downloads live data).

The owner chose all three (11-28, "c"). Rules for all three: engine runs, builds and the emulator only in a gap, never
beside the world day; nothing the loop runs (the gate included) changes on main without the owner.
