// StreetComplete preset links, read and written as the app does (SC's data/urlconfig/UrlConfig.kt and Ordinals.kt):
// https://streetcomplete.app/s?n=<name>&q=<base 36>&... where bit i of q (bit 0 the least significant) means the quest
// whose ordinal in QuestTypesRegistry.kt is i is in the preset. Ordinals have gaps and are not quests.json's `order`;
// quests.json carries them as `ordinal` (DATA-FORMAT.md). Pure functions: app.js uses them, tests/preset_link.test.js
// tests them in node.
"use strict";

const SC_PRESET_PREFIXES = ["https://streetcomplete.app/s?", "http://streetcomplete.app/s?", "streetcomplete://s?"];

// The preset in a link: { name (null if none), ordinals (ascending), q (the parameter as given, or null) }, or null if
// the text is not a StreetComplete preset link. The link may sit inside other text (a shared message).
function parsePresetLink(text) {
  const s = String(text || "").trim();
  const lower = s.toLowerCase();
  let start = -1, prefix = "";
  for (const p of SC_PRESET_PREFIXES) {
    const i = lower.indexOf(p);
    if (i >= 0 && (start < 0 || i < start)) { start = i; prefix = p; }
  }
  if (start < 0) return null;
  let query = s.slice(start + prefix.length).split(/\s/)[0];
  if (start > 0) query = query.replace(/[.,;:!?)\]]+$/, "");   // "... my preset: <link>." in a message
  const params = new Map();
  for (const part of query.split("&")) {
    const kv = part.split("=");
    if (kv.length !== 2) return null;   // as the app: any part without exactly one "=" makes the link invalid
    params.set(kv[0].toLowerCase(), kv[1]);
  }
  let name = null;
  if (params.has("n")) {
    try { name = decodeURIComponent(params.get("n").replace(/\+/g, " ")); } catch { name = params.get("n"); }
  }
  const q = params.has("q") ? params.get("q") : null;
  let ordinals = [];
  if (q != null) {
    const n = parseBase36(q);
    if (n == null) return null;
    ordinals = bitsOf(n);
  }
  return { name, ordinals, q };
}

function parseBase36(str) {
  if (!/^[0-9a-z]+$/i.test(str)) return null;
  let n = 0n;
  for (const c of str.toLowerCase()) n = n * 36n + BigInt(parseInt(c, 36));
  return n;
}

function bitsOf(n) {
  const out = [];
  for (let i = 0; n > 0n; i++, n >>= 1n) if (n & 1n) out.push(i);
  return out;
}

// q for a set of ordinals: one bit each, in base 36 ("0" for none).
function presetQ(ordinals) {
  let n = 0n;
  for (const o of ordinals) n |= 1n << BigInt(o);
  return n.toString(36);
}

// The site's links are named (owner, 2026-12-11): the app applies a named link to the preset of that name, made if
// missing and replaced if there, and a nameless one to its Default preset (UrlConfigController.kt, apply: presetId 0).
const SITE_PRESET_NAME = "Open Quests";

// The link the app reads for these ordinals, n encoded as SC's createConfigUrl does (a space as +).
function presetLink(ordinals, name = SITE_PRESET_NAME) {
  const n = encodeURIComponent(name).replace(/%20/g, "+");
  return `https://streetcomplete.app/s?n=${n}&q=${presetQ(ordinals)}`;
}

if (typeof module !== "undefined") module.exports = { parsePresetLink, presetQ, presetLink, SC_PRESET_PREFIXES, SITE_PRESET_NAME };
