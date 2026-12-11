// docs/preset.js against the owner's preset "kosta" (SC 64.1) and docs/data/quests.json's ordinals.
// node --test tests/preset_link.test.js   (tests/test_preset_link.py runs it under pytest)
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { parsePresetLink, presetQ, presetLink, SITE_PRESET_NAME } = require("../docs/preset.js");

const KOSTA_Q = "2fesdxoie01ygpr2porjr878j5eykkzc4mwz1kan";
const KOSTA = `https://streetcomplete.app/s?n=kosta&q=${KOSTA_Q}&os=e7&o=1`;
const quests = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "docs", "data", "quests.json"), "utf8")).quests;
const byOrdinal = new Map(quests.filter((q) => q.ordinal != null).map((q) => [q.ordinal, q]));

test("the kosta link decodes to its 156 quests", () => {
  const p = parsePresetLink(KOSTA);
  assert.equal(p.name, "kosta");
  assert.equal(p.q, KOSTA_Q);
  assert.equal(p.ordinals.length, 156);
  const names = new Set(p.ordinals.map((o) => byOrdinal.get(o).name));
  assert.equal(names.size, 156);
  const defaults = new Set(quests.filter((q) => !q.defaultDisabled).map((q) => q.name));
  assert.deepEqual([...names].filter((n) => !defaults.has(n)).sort(),
    ["AddBikeRepairAvailability", "AddBuildingLevels", "AddBuildingType", "AddGritBinSeasonal",
      "AddSecondHandBicycleAvailability"]);
  assert.deepEqual([...defaults].filter((n) => !names.has(n)).sort(),
    ["AddMotorcycleParkingFee", "AddParkingAccess", "AddParkingCharge", "AddParkingFee", "AddPitchLit",
      "AddPostboxCollectionTimes", "AddRecyclingContainerMaterials", "AddTrafficSignalsVibration"]);
});

test("encoding the decoded ordinals gives the same q, and the link reads back", () => {
  const p = parsePresetLink(KOSTA);
  assert.equal(presetQ(p.ordinals), KOSTA_Q);
  assert.equal(SITE_PRESET_NAME, "Open Quests");
  assert.equal(presetLink(p.ordinals), `https://streetcomplete.app/s?n=Open+Quests&q=${KOSTA_Q}`);
  const back = parsePresetLink(presetLink(p.ordinals));
  assert.deepEqual(back.ordinals, p.ordinals);
  assert.equal(back.q, KOSTA_Q);
  assert.equal(back.name, "Open Quests");
  assert.equal(parsePresetLink(presetLink([1], "a&b=c d")).name, "a&b=c d");
  assert.equal(presetQ([]), "0");
  assert.equal(presetQ([0, 1, 36]), (2n ** 36n + 3n).toString(36));
});

test("the app's other prefixes, case and the name's encoding", () => {
  for (const prefix of ["http://streetcomplete.app/s?", "streetcomplete://s?", "HTTPS://StreetComplete.app/S?"])
    assert.equal(parsePresetLink(`${prefix}n=kosta&q=${KOSTA_Q}`).ordinals.length, 156, prefix);
  assert.equal(parsePresetLink(`https://streetcomplete.app/s?N=my+bike%20quests&Q=${KOSTA_Q.toUpperCase()}`).name, "my bike quests");
  assert.equal(parsePresetLink(`  ${KOSTA}\n`).ordinals.length, 156);
  assert.equal(parsePresetLink(`My preset: ${KOSTA}.`).ordinals.length, 156);
  const noName = parsePresetLink(`https://streetcomplete.app/s?q=${KOSTA_Q}`);
  assert.equal(noName.name, null);
  assert.deepEqual(parsePresetLink("https://streetcomplete.app/s?n=empty&os=e7"), { name: "empty", ordinals: [], q: null });
});

test("what is not a preset link", () => {
  for (const bad of ["", "kosta", "https://streetcomplete.app/", "https://example.com/s?q=1",
    "https://streetcomplete.app/s", `https://streetcomplete.app/s?n=kosta&q=${KOSTA_Q}&flag`,
    "https://streetcomplete.app/s?q=1=2", "https://streetcomplete.app/s?q=not-base-36", "https://streetcomplete.app/s?q="])
    assert.equal(parsePresetLink(bad), null, bad);
});
