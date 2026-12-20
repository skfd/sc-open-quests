// Variables used by Scriptable.
// These must be at the very top of the file. Do not edit.
// icon-color: deep-blue; icon-glyph: map-marked-alt;

// Open Quests for StreetComplete — an iPhone home-screen widget for the Scriptable app.
//
// How many StreetComplete quests are open in a city or one of its neighbourhoods, or for one quest type
// there, how that moved over four weeks, and which quests moved this week. Data:
// https://street-complete-statistics.comentality.com and its daily count of the whole world,
// https://sc-data.comentality.com (a day or more old: the widget always says "as of").
//
// Install: get Scriptable from the App Store, put this file in Scriptable (iCloud Drive › Scriptable,
// or paste it into a new script), add a Scriptable widget to the home screen, long-press it › Edit
// Widget, pick this script and type a city as the Parameter: "Berlin", "Toronto/Parkdale" for a
// neighbourhood, and "; Bus stop shelter" after either for one quest type. No parameter shows Toronto.
// To count your own quests, add "; " and a StreetComplete preset link (in the app: quest selection ›
// presets › Share): "Toronto; https://streetcomplete.app/s?n=…&q=…".
// Small, medium and large work, and the lock screen's rectangular and inline slots. A refresh iOS ends
// shows where it stopped on the next one; running the script in the app lists the widgets' last refreshes.
// When something fails the widget says so, and tapping it opens a new GitHub issue filled in with what
// went wrong, for you to post if you like: that is how bugs get found and fixed.
//
// A port of the Android widget's model, tested against the same fixtures. GPL-3.0. Quest symbols are
// StreetComplete's, © Tobias Zwick and contributors, mostly CC-BY-SA 4.0
// (https://street-complete-statistics.comentality.com/icons/authors.txt). The short quest names are
// made from StreetComplete's quest class names.
//
// Not made by the StreetComplete project. The script fetches only from the two hosts below and sends
// nothing about you: https://street-complete-statistics.comentality.com/privacy/ and .../terms/

const BASE = "https://street-complete-statistics.comentality.com";
// The world's daily counts, which the site reads too.
const WORLD = "https://sc-data.comentality.com";
const DEFAULT_CITY = "Toronto";
const VERSION = "0.1.0";
// The commit of this copy; tools/apps-page.js stamps it into the published one.
const BUILD = "b694475";

// ---------------------------------------------------------------------------------------------------
// Model: plain JavaScript, no Scriptable API, so Node can test it.

/** Days since 1970-01-01 for an ISO yyyy-mm-dd date. */
function epochDay(iso) {
  return Math.round(Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10)) / 86400000);
}

/** epochDay's inverse. */
function isoDate(day) {
  return new Date(day * 86400000).toISOString().slice(0, 10);
}

/**
 * The newest published day, from the world's latest.json: v is the publish's token, first is day 0 of every
 * series, questsFrom the first counted day's number of a quest StreetComplete added after it. (The format is
 * in sc-open-quests' DESIGN.md.) Throws on a schema this script does not read, so the last good copy stays.
 */
function parseLatest(json) {
  const root = typeof json === "string" ? JSON.parse(json) : json;
  if (root.schema !== 2 || !root.v || !root.city) throw new Error("latest.json is not one this script reads");
  const { v, date, first, city, place, cityParts } = root;
  return { v, date, first, city, place, cityParts, questsFrom: root.questsFrom || {} };
}

/**
 * A city's or neighbourhood's series from its world file, whose quests hold change points [day, open, aged],
 * each good until the next. The quests are those [counted] (the site counts them in the city): one the file
 * leaves out has been 0 on every day. Points past [latest]'s date are not read, so a file newer than [latest]
 * gives that day's numbers. Before a quest's first counted day it is null, never 0. [place]: { cityId, name,
 * part }, part being { id, in } or null.
 */
function worldHistory(latest, file, counted, place) {
  const first = epochDay(latest.first);
  const days = [];
  for (let k = file.from || 0; k <= epochDay(latest.date) - first; k++) days.push(k);
  const quests = {};
  for (const name of counted) {
    const points = file.quests[name] || [];
    const since = latest.questsFrom[name] || 0;
    const open = [], agedOnly = [];
    let next = 0, o = 0, a = 0;
    for (const day of days) {
      while (next < points.length && points[next][0] <= day) [, o, a] = points[next++];
      open.push(day < since ? null : o);
      agedOnly.push(day < since ? null : a);
    }
    quests[name] = { open, agedOnly };
  }
  return { ...place, dates: days.map((k) => isoDate(first + k)), quests };
}

/**
 * From the site's data/widget-quests.json (quests.json's share for the widget, 14 KB instead of 742; iOS ends a widget
 * run that takes in the big one): { on, counted }, the names on by default and those counted in [cityId]. A city the
 * file does not list counts none, as in quests.json.
 */
function parseWidgetQuests(json, cityId) {
  const root = typeof json === "string" ? JSON.parse(json) : json;
  if (root.schema !== 1 || !Array.isArray(root.names)) throw new Error("widget-quests.json is not one this script reads");
  const off = root.notCounted[cityId];
  const offSet = new Set(off || []);
  return {
    on: root.on.map((i) => root.names[i]),
    counted: off ? root.names.filter((_, i) => !offSet.has(i)) : [],
    ordinals: parseOrdinals(root),
  };
}

/**
 * StreetComplete's ordinal of each quest (QuestTypesRegistry.kt), as { ordinal: name }, from widget-quests.json's
 * `ordinals` (parallel to `names`) or quests.json's `ordinal`; null when the file has none (before 2026-12).
 */
function parseOrdinals(json) {
  const root = typeof json === "string" ? JSON.parse(json) : json;
  const out = {};
  if (Array.isArray(root.ordinals)) root.ordinals.forEach((o, i) => { if (o != null) out[o] = root.names[i]; });
  else if (Array.isArray(root.quests)) for (const q of root.quests) if (q.ordinal != null) out[q.ordinal] = q.name;
  return Object.keys(out).length ? out : null;
}

// A StreetComplete preset link, as the app shares one (quest selection › presets › Share): its `n` is the preset's
// name, its `q` a base-36 number whose bit n is the quest with ordinal n (data/urlconfig/UrlConfig.kt, Ordinals.kt).
const PRESET_LINK = /(?:https?:\/\/streetcomplete\.app\/s|streetcomplete:\/\/s)\?[^\s;|]*/i;

/** The preset in [link] as { name, quests }, the quests by name ([ordinals] from parseOrdinals); null if it is none. */
function parsePreset(link, ordinals) {
  const found = PRESET_LINK.exec(String(link || ""));
  if (!found || !ordinals) return null;
  const params = {};
  for (const kv of found[0].slice(found[0].indexOf("?") + 1).split("&")) {
    const at = kv.indexOf("=");
    if (at > 0) params[kv.slice(0, at).toLowerCase()] = kv.slice(at + 1);
  }
  if (!/^[0-9a-z]+$/i.test(params.q || "")) return null;
  let n = 0n;
  for (const ch of params.q.toLowerCase()) n = n * 36n + BigInt(parseInt(ch, 36));
  const quests = new Set();
  for (let i = 0; n > 0n; i++, n >>= 1n) if (n & 1n && ordinals[i]) quests.add(ordinals[i]);
  let name = params.n || null;
  if (name) try { name = decodeURIComponent(name.replace(/\+/g, " ")); } catch (e) { /* kept as it came */ }
  return { name, quests };
}

/** The names of the quests on by default, from the site's data/quests.json. */
function parseDefaultOn(json) {
  const root = typeof json === "string" ? JSON.parse(json) : json;
  return new Set(root.quests.filter((q) => !q.defaultDisabled).map((q) => q.name));
}

/** The names of the quests the site counts in a city, from the same file. */
function parseCounted(json, cityId) {
  const root = typeof json === "string" ? JSON.parse(json) : json;
  return root.quests.filter((q) => q.status && q.status[cityId] === "counted").map((q) => q.name);
}

const WINDOW_DAYS = 28;
const SLACK_DAYS = 2;

/**
 * The headline, the change over four weeks and its split, and the sparkline's points. [quest]: one
 * quest type, counted whether or not it is on by default; null counts every quest on by default, as
 * the site's headline does. Null when the city or quest has no data.
 */
function summarize(h, defaultOn, quest = null, windowDays = WINDOW_DAYS) {
  if (h.dates.length === 0) return null;
  const b = h.dates.length - 1;
  const last = epochDay(h.dates[b]);
  const first = last - windowDays;
  const on = Object.keys(h.quests)
    .filter((k) => (quest == null ? defaultOn.has(k) : k === quest))
    .map((k) => h.quests[k]);
  if (quest != null && on.every((s) => s.open[b] == null)) return null;
  // One quest type new in the window starts where it was first counted, not at a zero.
  let a = 0;
  while (a < b && !(epochDay(h.dates[a]) >= first && (quest == null || on[0].open[a] != null))) a++;
  const sum = (list, f) => list.reduce((t, s) => t + (f(s) || 0), 0);
  const open = sum(on, (s) => s.open[b]);
  const aged = sum(on, (s) => s.agedOnly[b]);

  // Like for like: a quest new since the window began must not show up as a rise.
  const both = on.filter((s) => s.open[a] != null && s.open[b] != null);
  const total = (i) => sum(both, (s) => s.open[i]);
  const agedTotal = (i) => sum(both, (s) => s.agedOnly[i]);
  const change = total(b) - total(a);
  const resurvey = agedTotal(b) - agedTotal(a);

  const points = [];
  for (let i = a; i <= b; i++) {
    // A day on which a counted quest is missing is left out rather than drawn as a dip.
    if (both.every((s) => s.open[i] != null)) points.push({ day: epochDay(h.dates[i]) - first, value: total(i) });
  }
  return {
    cityId: h.cityId,
    name: h.name,
    part: h.part || null,
    quest,
    asOf: h.dates[b],
    open,
    agedOnly: aged,
    since: h.dates[a],
    fullWindow: epochDay(h.dates[a]) - first <= SLACK_DAYS,
    change,
    mapChange: change - resurvey,
    resurveyChange: resurvey,
    windowDays,
    points,
  };
}

/**
 * The sparkline's y-range: its points' own, never closer than 15 times the line's mean daily move over
 * the graph (at least 20 quests): the line's own pace, so a quiet line is not drawn as a storm (owner, 12-11).
 */
function chartRange(s) {
  let lo = Math.min(...s.points.map((p) => p.value));
  let hi = Math.max(...s.points.map((p) => p.value));
  let moved = 0, days = 0;
  for (let i = 1; i < s.points.length; i++) {
    if (s.points[i].day - s.points[i - 1].day !== 1) continue;
    moved += Math.abs(s.points[i].value - s.points[i - 1].value);
    days++;
  }
  const floor = Math.max(JUMP.zoomMin, JUMP.zoomPace * (days ? moved / days : 0));
  if (hi - lo < floor) { const mid = (hi + lo) / 2; lo = mid - floor / 2; hi = mid + floor / 2; }
  return { lo, hi };
}

// Slope pins (README, "A preset's pins and graph"; owner, 12-11). On the graph's own total, day to day:
// - a steep day moves at least JUMP.steep times the usual move (the median daily move of the 21 days
//   before it, 7 of them at least) and at least 20;
// - a slope is steep days in a row, the same way, whose biggest mover is the same quest; it may bridge one
//   quiet day between two of them. A slope of more than 7 days is left to the footer's movers;
// - a slope is a pin when it moves at least JUMP.K times the usual, at least 55% of it comes from one or
//   two quests moving the same way, they moved at least 80 together, and the slope as a whole is at least
//   20% of the graph's height;
// - one pin per quest: the biggest slope names it.
const JUMP = { steep: 1.5, K: 3, baseDays: 21, minBaseDays: 7, floor: 20, bridge: 1, maxDays: 7, share: 0.55,
  maxQuests: 2, minChange: 80, minHeight: 0.2, zoomMin: 20, zoomPace: 15 };

/**
 * The graph's slopes, biggest first (ties: earlier first): { from, to, quests, change, height }, [from] and
 * [to] days as in [s].points, [change] the quests' own, [height] the slope's share of the graph's height.
 * Only for a city's or neighbourhood's headline: a graph of one quest type has nothing to explain.
 */
function jumps(h, defaultOn, s) {
  if (s.quest != null || s.points.length < 2) return [];
  const a = h.dates.indexOf(s.since);
  const b = h.dates.length - 1;
  const first = epochDay(h.dates[b]) - s.windowDays;
  // The graph's quests (summarize's like for like), and their total on each day they all have, before the
  // window too, for the days the baseline needs.
  const names = Object.keys(h.quests).filter((n) => defaultOn.has(n) &&
    h.quests[n].open[a] != null && h.quests[n].open[b] != null).sort();
  const day = h.dates.map(epochDay);
  const complete = (i) => names.every((n) => h.quests[n].open[i] != null);
  const total = (i) => names.reduce((t, n) => t + h.quests[n].open[i], 0);
  const qd = (n, i) => h.quests[n].open[i] - h.quests[n].open[i - 1];
  const steps = []; // { i, end, change } for each pair of following days both complete
  for (let i = 1; i <= b; i++) {
    if (day[i] - day[i - 1] === 1 && complete(i) && complete(i - 1)) steps.push({ i, end: day[i], change: total(i) - total(i - 1) });
  }
  const byEnd = new Map(steps.map((st) => [st.end, st]));
  const steep = (st) => {
    if (st.i - 1 < a) return null; // the step starts inside the graph
    const base = steps.filter((x) => x.end < st.end && x.end >= st.end - JUMP.baseDays).map((x) => Math.abs(x.change))
      .sort((x, y) => x - y);
    if (base.length < JUMP.minBaseDays) return null;
    const usual = base[base.length >> 1];
    if (Math.abs(st.change) < Math.max(JUMP.floor, JUMP.steep * Math.max(usual, 1))) return null;
    const lead = names.map((n) => ({ n, d: qd(n, st.i) })).filter((x) => x.d * st.change > 0)
      .sort((x, y) => Math.abs(y.d) - Math.abs(x.d) || (x.n < y.n ? -1 : 1))[0];
    return lead ? { usual, lead: lead.n } : null;
  };
  // Slopes: { steps, lead, usual } with steps the run's own, bridged quiet days included.
  const runs = [];
  let run = null;
  for (const st of steps) {
    const s1 = steep(st);
    if (run && s1 && s1.lead === run.lead && st.change * run.steps[0].change > 0) {
      const gap = st.end - run.steps[run.steps.length - 1].end - 1;
      const between = [];
      for (let d = 1; d <= gap; d++) between.push(byEnd.get(run.steps[run.steps.length - 1].end + d));
      if (gap <= JUMP.bridge && between.every(Boolean)) { run.steps.push(...between, st); continue; }
    }
    if (run && !s1 && st.end - run.steps[run.steps.length - 1].end <= JUMP.bridge) continue; // perhaps bridged
    if (run) runs.push(run);
    run = s1 ? { steps: [st], lead: s1.lead, usual: s1.usual } : null;
  }
  if (run) runs.push(run);
  const { lo, hi } = chartRange(s);
  const found = [];
  for (const r of runs) {
    if (r.steps.length > JUMP.maxDays) continue;
    const move = r.steps.reduce((t, x) => t + x.change, 0);
    if (Math.abs(move) < JUMP.K * Math.max(r.usual, 1)) continue;
    const sums = names.map((n) => ({ n, d: r.steps.reduce((t, x) => t + qd(n, x.i), 0) }))
      .filter((x) => x.d * move > 0)
      .sort((x, y) => Math.abs(y.d) - Math.abs(x.d) || (x.n < y.n ? -1 : 1));
    let take = null;
    for (let k = 1; k <= Math.min(JUMP.maxQuests, sums.length) && !take; k++) {
      const sum = sums.slice(0, k).reduce((t, x) => t + x.d, 0);
      if (Math.abs(sum) >= JUMP.share * Math.abs(move)) take = { quests: sums.slice(0, k).map((x) => x.n).sort(), change: sum };
    }
    if (!take || Math.abs(take.change) < JUMP.minChange) continue;
    const height = Math.abs(move) / (hi - lo);
    if (height < JUMP.minHeight) continue;
    const from = r.steps[0].end - 1 - first;
    found.push({ from, to: r.steps[r.steps.length - 1].end - first, quests: take.quests, change: take.change, height });
  }
  found.sort((x, y) => Math.abs(y.change) - Math.abs(x.change) || x.from - y.from);
  const named = new Set();
  return found.filter((j) => {
    if (j.quests.some((n) => named.has(n))) return false;
    j.quests.forEach((n) => named.add(n));
    return true;
  });
}

const PLACE = { clear: 3, near: 6, before: 2, column: 200, side: 400, floor: 8, row: 600, beside: 60, reach: 90, leader: 1000, cell: 4, keep: 200 };

/**
 * Where up to [max] of [pins] go on a graph [g] = { width, height, pad, pillHeight }, drawn as the sparkline
 * draws ([range] from chartRange, x by day, y by value). Label placement in the slider model (van Kreveld,
 * Strijk and Wolff, 1999): each pill slides along its own slope, touching it, with no leader line; and since a
 * graph has at most three pills, every combination is tried rather than first-fit (journal, 2026-12-12).
 * - A spot: whole units, at least PLACE.clear from the line and its dots, inside the graph, and no nearer
 *   another placed pin's slope than its own. It touches the slope (within PLACE.near of its segments), or else
 *   stands in line with the step's end on the usual side, straight under a drop's bottom or over a rise's
 *   summit, as far as it needs (owner, 12-12: "down can fit below graph"), for PLACE.column more.
 * - Its cost: the distance to the step's end, a rise's summit or a drop's bottom (owner: "a rising pill should
 *   try to be at the top and falling try to be at the bottom"); plus PLACE.before for a pill centred before
 *   that end ("up can be just right of the summit"); plus PLACE.side for a touching spot on the other side
 *   from the usual one (above the line for a rise, under it for a drop).
 * - The set: the biggest pin placed beats any number of smaller ones, then the least cost; pills never overlap.
 * - The usual side is above the line for a rise and under it for a drop, unless the drop ends so low that a pill
 *   under its end would be nearer the graph's bottom than PLACE.floor: then above, right of the slope (owner, 12-16).
 * - Neighbouring pills at almost one height are put at one height (owner, 12-16).
 * - The order (owner, 12-15): pills stand left to right as their slopes do, side by side on the same side of the
 *   line. Where slopes are too close for each pill to be nearest its own, the order alone tells them apart: the
 *   pills stand on the line in a row, each within PLACE.beside of its slope, for PLACE.row more.
 * - The exception (owner, 12-12: no dropping): a pin with none of those sits on the line within PLACE.reach
 *   of its slope, as before, with a leader to its step's middle; each leader costs PLACE.leader.
 * Returns [{ pin, x, y, w, h, mx, my, leader }]: the pill's rect, the middle of its step and whether it needs a
 * leader, in the graph's units, biggest pin first.
 */
function placePins(pins, s, range, g, widthOf, max = 3) {
  const x = (d) => g.pad + (g.width - 2 * g.pad) * d / s.windowDays;
  const y = (v) => g.pad + (g.height - 2 * g.pad) * (1 - (v - range.lo) / (range.hi - range.lo));
  const pts = s.points;
  // The line as drawn: its segments (a gap over 2 days stays open) and each dot as a segment of no length.
  const line = [];
  for (let i = 0; i < pts.length; i++) {
    line.push([x(pts[i].day), y(pts[i].value), x(pts[i].day), y(pts[i].value)]);
    if (i > 0 && pts[i].day - pts[i - 1].day <= 2) line.push([x(pts[i - 1].day), y(pts[i - 1].value), x(pts[i].day), y(pts[i].value)]);
  }
  const lineAt = (px) => {
    for (let i = 1; i < pts.length; i++) {
      const x0 = x(pts[i - 1].day), x1 = x(pts[i].day);
      if (px >= x0 && px <= x1) return y(pts[i - 1].value) + (y(pts[i].value) - y(pts[i - 1].value)) * (px - x0) / (x1 - x0 || 1);
    }
    return null;
  };
  const at = (d) => pts.find((p) => p.day === d);
  const slopes = []; // each pin that can be drawn: its slope's segments and middle
  for (const pin of pins) {
    const segs = [];
    for (let d = pin.from; d < pin.to; d++) {
      const a = at(d), b = at(d + 1);
      if (a && b) segs.push([x(a.day), y(a.value), x(b.day), y(b.value)]);
    }
    const a = at(pin.from), b = at(pin.to);
    if (!a || !b || segs.length === 0) continue;
    slopes.push({ pin, segs, w: widthOf(pin), mx: (x(a.day) + x(b.day)) / 2, my: (y(a.value) + y(b.value)) / 2, ex: x(b.day), ey: y(b.value) });
  }
  const near = (r, segs, limit = null) => segs.reduce((m, sg) => Math.min(m, rectSegment(r, sg, limit)), Infinity);
  const h = g.pillHeight;
  const crossing = (px, w) => line.filter((sg) => Math.max(sg[0], sg[2]) >= px - PLACE.clear && Math.min(sg[0], sg[2]) <= px + w + PLACE.clear);
  const over = (sl, r) => {
    const cy = lineAt(r.x + r.w / 2);
    return r.y + r.h / 2 < (cy == null ? sl.my : cy);
  };
  // A rise's pill goes above the line, a drop's under it; but a drop that ends low, with no room for a pill
  // under its end and PLACE.floor to spare, has it above too, right of the slope (owner, 12-16).
  const high = (sl) => sl.pin.change > 0 || sl.ey + PLACE.clear + h > g.height - PLACE.floor;
  const usual = (sl, r) => over(sl, r) === high(sl);
  // kind: "touch", "column", "row" or "leader".
  const spot = (sl, r, kind) => {
    const cost = rectPoint(r, sl.ex, sl.ey) + (r.x + r.w / 2 < sl.ex ? PLACE.before : 0) + (kind === "touch" && !usual(sl, r) ? PLACE.side : 0) +
      (kind === "column" ? PLACE.column : 0) + (kind === "row" ? PLACE.row : 0) + (kind === "leader" ? PLACE.leader : 0);
    // Its distance to each slope, for telling them apart. A touching pill's own is within PLACE.near, so past it
    // any value past it will do; a pill with a leader is told by its leader.
    const d = kind === "leader" ? [] : slopes.map((o) => near(r, o.segs, kind === "touch" ? PLACE.near : null));
    // Tried in tiers, each only when the one before leaves a pin out: touching on the usual side, in line with
    // the step's end, touching on the other side, beside the slope in the slopes' order, with a leader.
    const tier = kind === "touch" ? (usual(sl, r) ? 0 : 2) : kind === "column" ? 1 : kind === "row" ? 3 : 4;
    return { ...r, cost, leader: kind === "leader", over: over(sl, r), d, tier };
  };
  const bySpot = (p, q) => p.cost - q.cost || p.x - q.x || p.y - q.y;
  for (const sl of slopes) {
    const w = sl.w;
    sl.spots = [];
    const left = Math.min(...sl.segs.map((sg) => Math.min(sg[0], sg[2]))), right = Math.max(...sl.segs.map((sg) => Math.max(sg[0], sg[2])));
    for (let px = Math.max(0, Math.ceil(left - w - PLACE.near)); px + w <= g.width && px <= right + PLACE.near; px++) {
      const by = crossing(px, w);
      let top = Infinity, bottom = -Infinity; // only rows that can come within PLACE.near of the slope here
      for (const sg of sl.segs) {
        if (Math.max(sg[0], sg[2]) < px - PLACE.near || Math.min(sg[0], sg[2]) > px + w + PLACE.near) continue;
        top = Math.min(top, sg[1], sg[3]);
        bottom = Math.max(bottom, sg[1], sg[3]);
      }
      for (let py = Math.max(0, Math.ceil(top - PLACE.near - h)); py + h <= g.height && py <= bottom + PLACE.near; py++) {
        const r = { x: px, y: py, w, h };
        if (near(r, sl.segs, PLACE.near) > PLACE.near) continue;
        if (by.some((sg) => rectSegment(r, sg, PLACE.clear) < PLACE.clear)) continue;
        sl.spots.push(spot(sl, r, "touch"));
      }
    }
    sl.spots.sort(bySpot);
  }
  // In line with the step's end: the pill's span holds its x, on the usual side, not touching (those are above).
  const withColumns = () => {
    for (const sl of slopes) {
      const w = sl.w, extra = [];
      for (let px = Math.max(0, Math.ceil(sl.ex - w)); px <= sl.ex && px + w <= g.width; px++) {
        const by = crossing(px, w);
        for (let py = 0; py + h <= g.height; py++) {
          const r = { x: px, y: py, w, h };
          if (high(sl) ? py + h > sl.ey : py < sl.ey) continue;
          if (!usual(sl, r) || near(r, sl.segs, PLACE.near) <= PLACE.near) continue;
          if (by.some((sg) => rectSegment(r, sg, PLACE.clear) < PLACE.clear)) continue;
          extra.push(spot(sl, r, "column"));
        }
      }
      sl.spots = sl.spots.concat(extra).sort(bySpot);
    }
  };
  // On the line, above or under it: within PLACE.beside of the slope ("row"), or within PLACE.reach of its
  // middle for a leader.
  const alongLine = (kind) => {
    for (const sl of slopes) {
      const w = sl.w, extra = [];
      for (let px = Math.max(0, Math.ceil(sl.mx - PLACE.reach - w)); px + w <= g.width && px <= sl.mx + PLACE.reach; px++) {
        const by = crossing(px, w);
        const ys = [];
        for (let q = px - PLACE.clear; q <= px + w + PLACE.clear; q++) { const ly = lineAt(q); if (ly != null) ys.push(ly); }
        if (ys.length === 0) continue;
        for (const py of [Math.floor(Math.min(...ys) - PLACE.clear - h), Math.ceil(Math.max(...ys) + PLACE.clear)]) {
          if (py < 0 || py + h > g.height) continue;
          const r = { x: px, y: py, w, h };
          const away = near(r, sl.segs);
          if (away <= PLACE.near || (kind === "row" && away > PLACE.beside)) continue; // touching: a spot already
          if (by.some((sg) => rectSegment(r, sg, PLACE.clear) < PLACE.clear)) continue;
          extra.push(spot(sl, r, kind));
        }
      }
      sl.spots = sl.spots.concat(extra).sort(bySpot);
    }
  };
  const clash = (p, q) => p.x < q.x + q.w + 3 && q.x < p.x + p.w + 3 && p.y < q.y + q.h + 2 && q.y < p.y + p.h + 2;
  const leaderOf = (p, sl) => [p.x + p.w / 2 < sl.mx ? p.x + p.w - 3 : p.x + 3, p.y + p.h / 2 < sl.my ? p.y + p.h - 1 : p.y + 1, sl.mx, sl.my];
  // Pills stand left to right as their slopes do (owner, 12-15): side by side on the same side of the line, by
  // their middles when one is above it and one under.
  const inOrder = (i, p, j, q) => {
    const [a, b] = slopes[i].mx < slopes[j].mx ? [p, q] : [q, p];
    return a.over === b.over ? a.x + a.w <= b.x : a.x + a.w / 2 < b.x + b.w / 2;
  };
  // Two pills fit together when they do not overlap, they stand in their slopes' order, neither is nearer the
  // other's slope than its own (until tier 3, where the order alone tells them apart), no leader crosses the
  // other pill, and two leaders do not cross.
  const fits = (i, p, j, q, tier) => !clash(p, q) && inOrder(i, p, j, q) &&
    (tier >= 3 || (p.d[i] <= p.d[j] && q.d[j] <= q.d[i])) &&
    (!p.leader || rectSegment(q, leaderOf(p, slopes[i]), 0) > 0) && (!q.leader || rectSegment(p, leaderOf(q, slopes[j]), 0) > 0) &&
    (!p.leader || !q.leader || !segmentsCross(...leaderOf(p, slopes[i]), ...leaderOf(q, slopes[j])));
  // The sets of pins to try, best first: the biggest pin placed beats any number of smaller ones.
  const n = slopes.length;
  const sets = [];
  for (let m = (1 << n) - 1; m > 0; m--) {
    const set = [];
    for (let i = 0; i < n; i++) if (m & (1 << (n - 1 - i))) set.push(i);
    if (set.length <= max) sets.push(set);
  }
  sets.sort((p, q) => {
    for (let i = 0; i < n; i++) { const a = p.includes(i), b = q.includes(i); if (a !== b) return a ? -1 : 1; }
    return 0;
  });
  // A pin's spots for a tier, cheapest first: one to a PLACE.cell square (its neighbours differ by a unit or
  // two) and at most PLACE.keep, so that proving a set has no room stays quick.
  const shortlist = (sl, tier) => {
    const cells = new Set(), out = [];
    for (const sp of sl.spots) {
      if (sp.tier > tier) continue;
      const key = Math.floor(sp.x / PLACE.cell) * 100000 + Math.floor(sp.y / PLACE.cell);
      if (cells.has(key)) continue;
      cells.add(key);
      out.push(sp);
      if (out.length === PLACE.keep) break;
    }
    return out;
  };
  const search = (tier) => {
    const spots = slopes.map((sl) => shortlist(sl, tier));
    for (const set of sets) {
      if (!set.every((i) => spots[i].length > 0)) continue;
      let best = null, bestCost = Infinity;
      const chosen = [];
      // Depth-first over the set's pins in order, each over its spots cheapest first, keeping for the pins
      // still to come only the spots that fit with those chosen.
      const go = (k, cost, lists) => {
        if (k === set.length) { if (cost < bestCost) { bestCost = cost; best = chosen.slice(); } return; }
        let rest = 0;
        for (let j = k + 1; j < set.length; j++) rest += lists[j][0].cost;
        for (const sp of lists[k]) {
          if (cost + sp.cost + rest >= bestCost) break; // cheapest first: none after does better
          const next = lists.slice();
          let ok = true;
          for (let j = k + 1; j < set.length && ok; j++) {
            next[j] = lists[j].filter((q) => fits(set[k], sp, set[j], q, tier));
            ok = next[j].length > 0;
          }
          if (!ok) continue;
          chosen.push({ sl: slopes[set[k]], sp });
          go(k + 1, cost + sp.cost, next);
          chosen.pop();
        }
      };
      go(0, 0, set.map((i) => spots[i]));
      if (best) return best;
    }
    return [];
  };
  let best = [];
  for (let tier = 0; tier <= 4 && best.length < Math.min(n, max); tier++) {
    if (tier === 1) withColumns();
    if (tier === 3) alongLine("row");
    if (tier === 4) alongLine("leader");
    best = search(tier);
  }
  // The shortlists may have missed a pin's room: any pin still out takes its cheapest spot of all that fits
  // beside those placed, so a pin is left out only when none does (owner, 12-12: no dropping).
  for (let i = 0; i < n && best.length < max; i++) {
    if (best.some((b) => b.sl === slopes[i])) continue;
    const sp = slopes[i].spots.find((q) => best.every((b) => fits(slopes.indexOf(b.sl), b.sp, i, q, 4)));
    if (sp) best.push({ sl: slopes[i], sp });
  }
  // Neighbours on the same side of the line, at most half a pill apart in height, stand at one height (owner,
  // 12-16): the one farther from the line's, else the other's, where both stay clear.
  const byX = best.slice().sort((p, q) => p.sp.x - q.sp.x);
  for (let i = 1; i < byX.length; i++) {
    const a = byX[i - 1], b = byX[i];
    if (a.sp.over !== b.sp.over || a.sp.y === b.sp.y || Math.abs(a.sp.y - b.sp.y) > h / 2 || b.sp.x - a.sp.x - a.sp.w > PLACE.beside) continue;
    const ys = [a.sp.y, b.sp.y].sort((p, q) => a.sp.over ? p - q : q - p);
    for (const py of ys) {
      const ok = [a, b].every(({ sp }) => crossing(sp.x, sp.w).every((sg) => rectSegment({ ...sp, y: py }, sg, PLACE.clear) >= PLACE.clear) &&
        byX.every((o) => o === a || o === b || !clash({ ...sp, y: py }, o.sp)));
      if (ok) { a.sp = { ...a.sp, y: py }; b.sp = { ...b.sp, y: py }; break; }
    }
  }
  best.sort((p, q) => slopes.indexOf(p.sl) - slopes.indexOf(q.sl));
  return best.map(({ sl, sp }) => ({ pin: sl.pin, x: sp.x, y: sp.y, w: sp.w, h: sp.h, mx: sl.mx, my: sl.my, leader: sp.leader }));
}

/** The distance from rect [r] to the point ([px], [py]): 0 inside. */
function rectPoint(r, px, py) {
  const dx = Math.max(r.x - px, 0, px - (r.x + r.w)), dy = Math.max(r.y - py, 0, py - (r.y + r.h));
  return Math.sqrt(dx * dx + dy * dy);
}

/**
 * The distance from rect [r] to the segment [[x0, y0, x1, y1]]: 0 if they meet. With [limit], a value at
 * past it stands for any distance past it.
 */
function rectSegment(r, sg, limit = null) {
  const x0 = sg[0], y0 = sg[1], x1 = sg[2], y1 = sg[3], rx = r.x + r.w, ry = r.y + r.h;
  // The gap to the segment's bounding box is a lower bound: past it, nothing nearer to find.
  const bx = Math.max(Math.min(x0, x1) - rx, 0, r.x - Math.max(x0, x1)), by = Math.max(Math.min(y0, y1) - ry, 0, r.y - Math.max(y0, y1));
  if (limit != null && (bx > limit || by > limit)) return Math.max(bx, by);
  if ((x0 >= r.x && x0 <= rx && y0 >= r.y && y0 <= ry) || (x1 >= r.x && x1 <= rx && y1 >= r.y && y1 <= ry)) return 0;
  if (segmentsCross(x0, y0, x1, y1, r.x, r.y, rx, r.y) || segmentsCross(x0, y0, x1, y1, rx, r.y, rx, ry) ||
    segmentsCross(x0, y0, x1, y1, r.x, ry, rx, ry) || segmentsCross(x0, y0, x1, y1, r.x, r.y, r.x, ry)) return 0;
  return Math.min(rectPoint(r, x0, y0), rectPoint(r, x1, y1), pointSegment(r.x, r.y, x0, y0, x1, y1),
    pointSegment(rx, r.y, x0, y0, x1, y1), pointSegment(r.x, ry, x0, y0, x1, y1), pointSegment(rx, ry, x0, y0, x1, y1));
}

function pointSegment(px, py, x0, y0, x1, y1) {
  const dx = x1 - x0, dy = y1 - y0, len = dx * dx + dy * dy;
  const t = len === 0 ? 0 : Math.max(0, Math.min(1, ((px - x0) * dx + (py - y0) * dy) / len));
  const ex = x0 + t * dx - px, ey = y0 + t * dy - py;
  return Math.sqrt(ex * ex + ey * ey);
}

function segmentsCross(ax, ay, bx, by, cx, cy, dx, dy) {
  const o1 = Math.sign((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)), o2 = Math.sign((bx - ax) * (dy - ay) - (by - ay) * (dx - ax));
  const o3 = Math.sign((dx - cx) * (ay - cy) - (dy - cy) * (ax - cx)), o4 = Math.sign((dx - cx) * (by - cy) - (dy - cy) * (bx - cx));
  return o1 !== o2 && o3 !== o4 && o1 * o2 <= 0 && o3 * o4 <= 0;
}

/** This week's movers less any group holding a quest a placed pin names: each shows once (owner, 12-11). */
function unpinned(week, placed) {
  const pinned = new Set(placed.flatMap((p) => p.pin.quests));
  return { ...week, groups: week.groups.filter((g) => !g.some((m) => pinned.has(m.quest))) };
}

// "Moving this week": the newest date against 7 days before (6, else 8), quests on
// by default counted at both ends; a rise shows at max(20, 5% of max(start, 200)), a drop at
// max(50, 5% of max(start, 500)); quests that moved together (same sign, within 25% of the lead's
// change, day-to-day steps correlated at r >= 0.9) are one group.
const RISE = { floor: 20, share: 0.05, minBase: 200 };
const DROP = { floor: 50, share: 0.05, minBase: 500 };
const LOOKBACK_DAYS = [7, 6, 8];

function threshold(rule, start) {
  return Math.max(rule.floor, rule.share * Math.max(start, rule.minBase));
}

function movers(h, defaultOn, asOf = null) {
  const b = asOf == null ? h.dates.length - 1 : h.dates.indexOf(asOf);
  if (b < 0) throw new Error(`${asOf} is not a date in history ${h.cityId}`);
  const days = h.dates.map(epochDay);
  const t = days[b];
  let a = null;
  for (const back of LOOKBACK_DAYS) {
    for (let i = 0; i < b; i++) {
      if (t - days[i] === back) { a = i; break; }
    }
    if (a != null) break;
  }

  // Name order (as the site writes them) settles ties the same way as the mockup.
  const names = Object.keys(h.quests).filter((n) => defaultOn.has(n)).sort();
  const top = names
    .filter((n) => h.quests[n].open[b] > 0)
    .map((n) => [n, h.quests[n].open[b]])
    .sort((x, y) => y[1] - x[1]) // stable: ties stay in name order
    .slice(0, 3);
  if (a == null) return { asOf: h.dates[b], since: null, groups: [], top };

  const candidates = [];
  for (const n of names) {
    const s = h.quests[n];
    const start = s.open[a];
    const end = s.open[b];
    if (start == null || end == null) continue;
    const dv = end - start;
    if (dv === 0) continue;
    if (Math.abs(dv) < threshold(dv > 0 ? RISE : DROP, start)) continue;
    // A missing day inside the week counts as 0 here, as in the mockup.
    const steps = [];
    for (let i = a; i < b; i++) steps.push((s.open[i + 1] || 0) - (s.open[i] || 0));
    const agedDv = (s.agedOnly[b] || 0) - (s.agedOnly[a] || 0);
    candidates.push({ quest: n, change: dv, aging: dv > 0 && agedDv >= 0.6 * dv, steps });
  }

  const groups = [];
  const bySize = candidates.slice().sort((x, y) => Math.abs(y.change) - Math.abs(x.change));
  for (const m of bySize) {
    const home = groups.find((g) => {
      const lead = g[0];
      return m.change * lead.change > 0 &&
        Math.abs(Math.abs(m.change) - Math.abs(lead.change)) <= 0.25 * Math.abs(lead.change) &&
        correlation(m.steps, lead.steps) >= 0.9;
    });
    if (home) home.push(m); else groups.push([m]);
  }
  // Rises first (they are the news), each side by severity.
  groups.sort((x, y) => (x[0].change < 0) - (y[0].change < 0) || Math.abs(y[0].change) - Math.abs(x[0].change));
  return {
    asOf: h.dates[b],
    since: h.dates[a],
    groups: groups.map((g) => g.map(({ quest, change, aging }) => ({ quest, change, aging }))),
    top,
  };
}

/** Pearson's r; where Python's statistics.correlation raises, 1.0 if the lists are equal, else 0.0. */
function correlation(x, y) {
  const n = x.length;
  let sx = 0, sy = 0, sxx = 0, syy = 0, sxy = 0;
  for (let i = 0; i < n; i++) {
    sx += x[i]; sy += y[i]; sxx += x[i] * x[i]; syy += y[i] * y[i]; sxy += x[i] * y[i];
  }
  const cxx = n * sxx - sx * sx;
  const cyy = n * syy - sy * sy;
  const cxy = n * sxy - sx * sy;
  if (n < 2 || cxx === 0 || cyy === 0) return x.length === y.length && x.every((v, i) => v === y[i]) ? 1 : 0;
  return cxy / (Math.sqrt(cxx) * Math.sqrt(cyy));
}

/** 1 chevron below 100, 2 below 300, 3 from 300, from the lead's |change|. */
function chevrons(group) {
  const c = Math.abs(group[0].change);
  return c < 100 ? 1 : c < 300 ? 2 : 3;
}

/**
 * The footer's movers (owner, 12-11): one pill per chevron, way and count, holding every quest of the
 * groups that have it (a group's other quests too), in the movers' order: [{ up, n, quests }].
 */
function moverPills(week) {
  const pills = [];
  for (const g of week.groups) {
    const up = g[0].change > 0, n = chevrons(g);
    const pill = pills.find((p) => p.up === up && p.n === n);
    if (pill) pill.quests.push(...g.map((m) => m.quest));
    else pills.push({ up, n, quests: g.map((m) => m.quest) });
  }
  return pills;
}

// A pill's widths in pt (dp): the gap before it, its chevrons, the first symbol and the pill's end, then
// each further symbol; "+N" when anything is left out.
const FOOT = { gap: 6, chevrons: 14, icon: 20, step: 21, end: 3, more: 22, room: 200 };

/**
 * As many of [pills]' quests as fit in [room], in order, then the count left out:
 * { pills: [{ up, n, quests }], more }. Neither Scriptable nor Glance measures a layout, so by FOOT.
 */
function fitPills(pills, room) {
  const total = pills.reduce((t, p) => t + p.quests.length, 0);
  const shown = [];
  let used = 0, count = 0;
  for (const p of pills) {
    const fit = [];
    for (const q of p.quests) {
      const w = fit.length ? FOOT.step : FOOT.gap + FOOT.chevrons + FOOT.icon + FOOT.end;
      const left = total - count - fit.length - 1;
      if (used + w + (left > 0 ? FOOT.more : 0) > room) break;
      used += w;
      fit.push(q);
    }
    if (fit.length) { shown.push({ up: p.up, n: p.n, quests: fit }); count += fit.length; }
    if (fit.length < p.quests.length) break;
  }
  return { pills: shown, more: total - count };
}

// The 4x3 / large section (owner, 12-12): no quest names. This week's movers as bubbles like the graph's pins
// (chevrons, the lead quest's own number unsigned, the group's symbols), then "·" and the most open quests
// (a short count and the symbol) filling the lines left; titled for what it shows. Widths in pt (dp), by
// estimate: neither Scriptable nor Glance measures a layout.
// room: the large widget is 321 pt wide on an SE, less 16 pt padding each side.
// dot: the dot sits centred in an empty 16 pt box between the kinds, no gaps (owner, 12-12: half the 32 it
// had); counted as 10, the gap before it being in the previous bubble's. times: the "each" ×, drawn centred in
// its own box (a glyph sits low beside digits). symbols: a Glance row holds 10 children: chevrons, number, ×. symbols: a Glance row
// holds 10 children, the chevrons and the number two of them.
const SECTION = { room: 288, lines: 3, gap: 6, pad: 4, chevrons: 12, textPad: 4, icon: 21, end: 3, dot: 10, more: 30,
  top: 12, symbols: 7, perLine: 9, times: 12 };

/** A label's width at 13 pt semibold, by character as pinTextWidth (12 pt) scaled: nothing measures text. */
function labelWidth(t) {
  let w = 0;
  for (const ch of t) w += ch === "," || ch === "." ? 3.5 : 7.8;
  return w;
}

/** 347193 -> "347k", 7349 -> "7.3k", 812 -> "812". */
function shortCount(n) {
  if (n >= 9950) return `${Math.round(n / 1000)}k`;
  if (n >= 1000) {
    const t = Math.round(n / 100);
    return t % 10 === 0 ? `${t / 10}k` : `${Math.floor(t / 10)}.${t % 10}k`;
  }
  return String(n);
}

/** The quests on by default with the most open at the newest date, biggest first (ties by name), less [skip]. */
function mostOpen(h, defaultOn, skip = new Set(), max = SECTION.top) {
  const b = h.dates.length - 1;
  return Object.keys(h.quests).filter((n) => defaultOn.has(n) && !skip.has(n) && h.quests[n].open[b] > 0).sort()
    .map((n) => [n, h.quests[n].open[b]])
    .sort((x, y) => y[1] - x[1])
    .slice(0, max);
}

/**
 * The section's bubbles: [{ kind: "mover", up, n, quests, label } ..., { kind: "top", quests: [q], label } ...].
 * The number and chevrons are the lead's even when its symbol is missing; [has] keeps the symbols there are
 * (SECTION.symbols at most), and a bubble with none left is dropped. With two symbols or more the number
 * is followed by "×" ([each]), "each" (owner, 12-12): a graph pin's number, without one, is the jump's whole move.
 */
function sectionBubbles(week, top, has = () => true) {
  return [
    ...week.groups.map((g) => {
      const quests = g.map((m) => m.quest).filter(has).slice(0, SECTION.symbols);
      return { kind: "mover", up: g[0].change > 0, n: chevrons(g), quests, each: quests.length > 1,
        label: formatCount(Math.abs(g[0].change), "en-US") };
    }),
    ...top.filter(([quest]) => has(quest)).map(([quest, open]) => ({ kind: "top", quests: [quest], label: shortCount(open) })),
  ].filter((b) => b.quests.length > 0);
}

function bubbleWidth(b) {
  return SECTION.pad + (b.kind === "mover" ? SECTION.chevrons : 0) + labelWidth(b.label) +
    (b.each ? SECTION.times : SECTION.textPad) +
    SECTION.icon * b.quests.length + SECTION.end;
}

/**
 * [bubbles] in up to [max] lines of [width]: the movers first, "+N" for those that don't fit (then no
 * most open); else "·" and the most open, as many as fit. { title, lines: [[bubble | { kind: "dot" }]], more }.
 */
function flowSection(bubbles, width, max = SECTION.lines) {
  const lines = [[]];
  let x = 0;
  // perLine: a Glance row holds 10 children, "+N" one of them.
  const place = (items, w) => {
    const line = lines[lines.length - 1];
    if (line.length > 0 && (x + w > width || line.length + items.length > SECTION.perLine)) {
      if (lines.length === max) return false;
      lines.push([]);
      x = 0;
    }
    if (w > width) return false;
    lines[lines.length - 1].push(...items);
    x += w + SECTION.gap;
    return true;
  };
  const movers = bubbles.filter((b) => b.kind === "mover");
  const tops = bubbles.filter((b) => b.kind === "top");
  let shownMovers = 0, shownTops = 0, more = 0;
  for (let i = 0; i < movers.length; i++) {
    let b = movers[i];
    // "+N" needs room on the last line when more movers follow, also for the bubble that starts that line:
    // alone there, it leaves out symbols to make it. A number is never cut (owner, 12-15).
    const line = lines[lines.length - 1];
    const wraps = line.length > 0 && (x + bubbleWidth(b) > width || line.length + 1 > SECTION.perLine);
    const reserve = i < movers.length - 1 && lines.length + (wraps ? 1 : 0) === max ? SECTION.more : 0;
    if (reserve && (wraps || line.length === 0)) {
      while (b.quests.length > 1 && bubbleWidth(b) + reserve > width) b = { ...b, quests: b.quests.slice(0, -1) };
      if (bubbleWidth(b) + reserve > width) { more = movers.length - i; break; }
    }
    if (!place([b], bubbleWidth(b) + reserve)) { more = movers.length - i; break; }
    if (reserve) x -= SECTION.more;
    shownMovers++;
  }
  if (more === 0) {
    for (const t of tops) {
      if (shownMovers > 0 && shownTops === 0) {
        // The dot goes with the first of the most open; when that one wraps, it ends the movers' line
        // instead (a line never starts with it), or the break alone parts the two.
        if (x + SECTION.dot + bubbleWidth(t) <= width) {
          place([{ kind: "dot" }, t], bubbleWidth(t) + SECTION.dot);
          shownTops++;
          continue;
        }
        if (x + SECTION.dot <= width && lines[lines.length - 1].length < SECTION.perLine) { lines[lines.length - 1].push({ kind: "dot" }); x += SECTION.dot; }
      }
      if (!place([t], bubbleWidth(t))) break;
      shownTops++;
    }
  }
  // A dot with nothing after it (the most open had no room) goes.
  const end = lines[lines.length - 1];
  if (end.length && end[end.length - 1].kind === "dot") end.pop();
  const title = shownMovers && shownTops ? "This week · Most open" : shownMovers ? "This week" : "Most open";
  const shown = lines.filter((l) => l.length > 0);
  // "+N" follows the last line shown; where that line has no room for it, it is left out.
  const used = (shown[shown.length - 1] || []).reduce((t, b) => t + (b.kind === "dot" ? SECTION.dot : bubbleWidth(b) + SECTION.gap), 0);
  return { title, lines: shown, more: more && used - SECTION.gap + SECTION.more <= width ? more : 0 };
}

// The small square (owner, 12-12): padding, the biggest number on the smallest phone and on the others, the
// height of a title line, the chip, a bubble line and the gap between two.
const SMALL = { padX: 13, padY: 10, number: 28, numberWide: 36, title: 16, chip: 20, bubble: 22, gap: 4 };

/** The small widget's side in points on a screen [width] wide, never more than Apple's table gives. */
function smallSide(width) {
  return width >= 428 ? 170 : width >= 414 ? 169 : width >= 390 ? 158 : 148;
}

/** The biggest size, up to [max], at which [t] fits [width]: a rounded bold digit is about 0.62 em wide. */
function fitSize(t, width, max) {
  let em = 0;
  for (const ch of t) em += /\d/.test(ch) ? 0.62 : 0.3;
  return Math.min(max, Math.floor(width / em));
}

/**
 * How the small square of [side] points is shared out: the room across, the title's lines (two for one quest
 * type, or a name that would have to shrink below 85 %), the number's size, the height left under the chip, and how
 * many lines of bubbles go there, two at most.
 */
function smallLayout(side, name, number, oneQuest) {
  const width = side - 2 * SMALL.padX;
  const titleLines = oneQuest || name.length * 6.5 * 0.85 > width ? 2 : 1;
  const size = fitSize(number, width, side > 148 ? SMALL.numberWide : SMALL.number);
  const room = side - 2 * SMALL.padY - titleLines * SMALL.title - Math.ceil(size * 1.2) - SMALL.chip;
  return { width, titleLines, size, room, lines: room >= 2 * (SMALL.bubble + SMALL.gap) ? 2 : 1 };
}

/** [bubbles], each with no more symbols than fit [width] beside its number: the first ones, at least one. */
function trimSymbols(bubbles, width) {
  return bubbles.map((b) => {
    const spare = Math.floor((width - bubbleWidth({ ...b, quests: [] })) / SECTION.icon);
    return { ...b, quests: b.quests.slice(0, Math.max(1, spare)) };
  });
}

/** "AddBusStopShelter" -> "Bus stop shelter"; "OsmNoteQuestType" -> "Notes". */
function questLabel(name) {
  if (name === "OsmNoteQuestType") return "Notes";
  const isUpper = (c) => c !== c.toLowerCase() && c === c.toUpperCase();
  const isLower = (c) => c !== c.toUpperCase() && c === c.toLowerCase();
  let out = "";
  for (let i = 0; i < name.length; i++) {
    const ch = name[i];
    if (isUpper(ch) && i > 0 && (isLower(name[i - 1]) || (i + 1 < name.length && isLower(name[i + 1])))) out += " ";
    out += ch;
  }
  let words = out.split(" ").filter((w) => w);
  if (words[0] === "Add" && words.length > 1) words = words.slice(1);
  if (words.length === 0) return name;
  return [words[0], ...words.slice(1).map((w) => w.toLowerCase())].join(" ");
}

/** The words all members' labels share (bar "on" and "status"), else the lead's label. */
function groupLabel(group) {
  if (group.length === 1) return questLabel(group[0].quest);
  const sets = group.map((m) => questLabel(m.quest).toLowerCase().split(" ").filter((w) => w));
  const words = sets[0].filter((w) => sets.slice(1).every((s) => s.includes(w)) && w !== "on" && w !== "status");
  if (words.length === 0) return questLabel(group[0].quest);
  const s = words.join(" ");
  return s[0].toUpperCase() + s.slice(1);
}

function formatCount(n, locale) {
  return new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(n).replace("-", "−");
}

/** "+234", "−923", "0". A typographic minus, as on the site. */
function formatSigned(n, locale) {
  return (n > 0 ? "+" : "") + formatCount(n, locale);
}

/** Python's round(): half to even. */
function roundHalfEven(x) {
  const r = Math.round(x);
  return Math.abs(x % 1) === 0.5 && r % 2 !== 0 ? r - 1 : r;
}

/** Two significant figures, signed: 125 -> "+120", as the mockup's about(). */
function about(n, locale) {
  const m = Math.abs(n);
  const digits = String(Math.trunc(m)).length;
  const k = Math.pow(10, Math.max(digits - 2, 0));
  return (n > 0 ? "+" : "−") + formatCount(roundHalfEven(m / k) * k, locale);
}

function median(values) {
  const s = values.slice().sort((x, y) => x - y);
  const mid = Math.floor(s.length / 2);
  return s.length % 2 === 1 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
}

/** The lead's signed change for one quest; for several, about(median), and the caller adds "each". */
function groupChangeText(group, locale) {
  return group.length === 1 ? formatSigned(group[0].change, locale) : about(median(group.map((m) => m.change)), locale);
}

/** True once the newest date is more than 3 days old: a site or phone that stopped is not current. */
function isStale(asOf, now = new Date()) {
  const today = epochDay(now.toISOString().slice(0, 10));
  return today - epochDay(asOf) > 3;
}

/** "2026-11-10" -> "11-10". */
function shortDate(iso) {
  return iso.slice(5);
}

/** "−689 in 4 wk", or "+40 since 10-27" when the data does not reach back four weeks. */
function chipText(s, locale) {
  return formatSigned(s.change, locale) + (s.fullWindow ? " in 4 wk" : ` since ${shortDate(s.since)}`);
}

function splitText(s, locale) {
  return `map ${formatSigned(s.mapChange, locale)} · resurvey ${formatSigned(s.resurveyChange, locale)}`;
}

/** "Montréal" -> "montreal". */
function fold(s) {
  return s.normalize("NFD").replace(/\p{Mn}+/gu, "").toLowerCase();
}

/** The cities in data/cities.json: id, name, group, aka, and the name-layer file its parts' pages are found by. */
function parseCities(json) {
  const root = typeof json === "string" ? JSON.parse(json) : json;
  const regionGroup = {};
  for (const r of root.regions || []) regionGroup[r.id] = r.group || r.name;
  return root.cities.map((c) => ({
    id: c.id,
    name: c.name,
    group: c.group || regionGroup[c.region] || "",
    aka: c.aka || [],
    in: c.in || null,
  }));
}

/**
 * The city a widget parameter names: an exact name, aka or id first (ignoring case and accents), then
 * the first city a word of whose name or aka starts with it. Null when none does.
 */
function findCity(cities, query) {
  const q = fold(query.trim());
  if (!q) return null;
  const exact = cities.find((c) => [c.name, c.id, ...c.aka].some((x) => fold(x) === q));
  if (exact) return exact;
  return cities.find((c) => [c.name, ...c.aka].some((x) => {
    const f = fold(x);
    return f.startsWith(q) || f.split(/[ \-(/]/).some((w) => w.startsWith(q));
  })) || null;
}

/** The quest type a parameter names, by class name or label ("AddBusStopShelter", "bus stop shelter"). */
function findQuest(h, query) {
  const q = fold(query.trim()).replace(/\s+/g, " ");
  if (!q) return null;
  const names = Object.keys(h.quests).sort();
  return names.find((n) => n.toLowerCase() === q) ||
    names.find((n) => fold(questLabel(n)) === q) ||
    names.find((n) => fold(questLabel(n)).startsWith(q)) ||
    null;
}

/** The parts (neighbourhoods) in data/parts/<cityId>.json: id, name, en. */
function parseParts(json) {
  const root = typeof json === "string" ? JSON.parse(json) : json;
  return root.parts.map((p) => ({ id: p.id, name: p.name, en: p.en || null }));
}

/**
 * The part a parameter names, as findCity does: an exact name, English name or id first, then the first
 * whose name starts with it, then one with a word that does. "Parkdale" is Parkdale, not South Parkdale.
 */
function findPart(parts, query) {
  const q = fold(query.trim()).replace(/\s+/g, " ");
  if (!q) return null;
  const names = (p) => [p.name, p.en].filter(Boolean).map(fold);
  return parts.find((p) => p.id === q || names(p).some((x) => x === q)) ||
    parts.find((p) => names(p).some((x) => x.startsWith(q))) ||
    parts.find((p) => names(p).some((x) => [...x].some((ch, i) => /[ \-(/—–]/.test(ch) && x.startsWith(q, i + 1)))) ||
    null;
}

/**
 * "Toronto/Parkdale; Bus stop shelter" -> { city: "Toronto", part: "Parkdale", quest: "Bus stop shelter" }.
 * ";" or "|" starts the quest type; the first "/", "›" or ">" the part (part names may hold a "/").
 */
function parseParameter(p) {
  // A StreetComplete preset link may stand anywhere in it: "Toronto; https://streetcomplete.app/s?n=…&q=…".
  let rest = String(p || "");
  const link = PRESET_LINK.exec(rest);
  let fields = rest.split(/[;|]/, 2).map((s) => s.trim());
  if (link) fields = rest.replace(link[0], ";").split(/[;|]/).map((s) => s.trim()).filter((s) => s);
  const [place = "", quest] = fields;
  const cut = place.search(/[/›>]/);
  const city = (cut < 0 ? place : place.slice(0, cut)).trim();
  const part = cut < 0 ? "" : place.slice(cut + 1).trim();
  return { city: city || DEFAULT_CITY, part: part || null, quest: quest || null, ...(link ? { preset: link[0] } : {}) };
}

/**
 * The site's page for the city, or for the part when [part] ({ id, in }) is given. [sel]: a preset's quests against
 * those on by default ({ on, off } names), which the site's ?on= and ?off= tick on and off.
 */
function placeUrl(cityId, quest, part = null, sel = null) {
  if (part && part.in) return `${BASE}/?place=${encodeURIComponent(part.id)}&in=${encodeURIComponent(part.in)}`;
  const diff = sel && !quest ? (sel.on.length ? `&on=${sel.on.join(",")}` : "") + (sel.off.length ? `&off=${sel.off.join(",")}` : "") : "";
  return `${BASE}/?city=${encodeURIComponent(cityId)}` + (quest ? `&pin=${encodeURIComponent(quest)}` : "") + diff;
}

// ---------------------------------------------------------------------------------------------------
// Data: fetched with conditional requests, kept on the phone, used stale when the network fails.

const HOUR = 3600 * 1000;

// A home-screen run gets far less time than the app, and iOS leaves a widget it stops black. So a widget run
// shares one budget for the network: each request may wait only for what is left of it, and once it is spent a
// fetch fails at once and the saved copy is drawn. The app's preview waits as long as a request takes.
const WIDGET_NETWORK_MS = 10 * 1000;
let deadline = Infinity;
function setDeadline(ms) { deadline = ms; }

/** Seconds a request may wait: [max], or less when the run's budget is nearly spent; throws once it is. */
function timeoutFor(max, now = Date.now()) {
  const left = (deadline - now) / 1000;
  if (left < 1) throw netError("The network was too slow for a widget refresh");
  return Math.min(max, left);
}

// Breadcrumbs. A home-screen run that iOS ends leaves an empty tile and no error, so a widget run writes down
// each step it reaches, in a file of its own (one per Parameter and size). The next run of that widget, finding
// the last one unfinished, draws where it stopped instead of trying, and the run after that tries again; the
// app lists the last runs. One small write per step: the file must be on disk before whatever ends the run.
let trace = null; // { fm, path, state } during a widget run
function setTrace(t) { trace = t; }

/** The file of the widget with [param] at [family]. */
function traceName(param, family) {
  const slug = fold(String(param || "")).replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "").slice(0, 40);
  return `trace-${slug || "default"}-${family || "medium"}.json`;
}

/**
 * The state for a widget run starting at [now], from the widget's last [state] (or null). "diagnose" when the
 * last run was a real one that never finished: this run should show where it stopped, not try again.
 */
function traceBegin(state, param, family, now) {
  const s = state || { stopped: null };
  const last = s.run;
  const unfinished = last && last.kind === "real" && !last.done;
  const stopped = unfinished ? {
    at: last.steps.length ? last.steps[last.steps.length - 1][0] : "the start",
    after: last.steps.length ? last.steps[last.steps.length - 1][1] : 0,
    when: last.start,
    // How long after the stopped run this one began: a short gap may mean that run was still going, not ended.
    next: now - last.start,
    steps: last.steps,
  } : s.stopped || null;
  const diagnose = !!unfinished;
  return {
    diagnose,
    state: { param: param || "", family: family || "", stopped,
      run: { kind: diagnose ? "diagnosis" : "real", start: now, steps: [], done: diagnose } },
  };
}

/** Writes down that the run reached [name]; nothing outside a widget run. */
function step(name, now = Date.now()) {
  if (!trace) return;
  trace.state.run.steps.push([name, now - trace.state.run.start]);
  writeTrace();
}

function writeTrace() {
  try { trace.fm.writeString(trace.path, JSON.stringify(trace.state)); } catch (e) { /* the widget matters more */ }
}

/**
 * Awaits [promise] (a request) as step [name], and while it waits rewrites that step every quarter second with
 * the time so far: a run iOS ends mid-request then says how long it had waited, not only when it began.
 */
async function waiting(name, promise) {
  step(name);
  if (!trace || typeof Timer === "undefined") return await promise;
  const steps = trace.state.run.steps;
  const i = steps.length - 1;
  const t = Timer.schedule(250, true, () => {
    if (!trace) return;
    steps[i] = [`${name}, still waiting`, Date.now() - trace.state.run.start];
    writeTrace();
  });
  try { return await promise; } finally { t.invalidate(); }
}

function traceDone() {
  if (!trace) return;
  trace.state.run.done = true;
  step("done");
}

/** "13:10" for an epoch ms, in the phone's time. */
function clock(ms) {
  const d = new Date(ms);
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

function seconds(ms) {
  return `${(ms / 1000).toFixed(1)} s`;
}

/** One line for the app about one widget's file. */
function traceLine(s) {
  const who = `${s.param || DEFAULT_CITY} (${s.family || "?"})`;
  const r = s.run;
  let now = "no run yet";
  if (r && r.error) now = `last refresh failed: ${r.error}, ${clock(r.start)}`;
  else if (r && r.kind === "diagnosis") now = `showed where the last refresh stopped, ${clock(r.start)}`;
  else if (r && r.done) now = `last refresh finished in ${seconds(r.steps[r.steps.length - 1][1])}, ${clock(r.start)}`;
  else if (r) {
    const at = r.steps.length ? r.steps[r.steps.length - 1] : ["the start", 0];
    now = `last refresh stopped at ${at[0]} after ${seconds(at[1])}, ${clock(r.start)}`;
  }
  const before = s.stopped && !(r && r.kind === "real" && !r.done)
    ? `; one stopped at ${s.stopped.at} after ${seconds(s.stopped.after)}, ${clock(s.stopped.when)}` : "";
  return `${who}: ${now}${before}.`;
}

/**
 * [e] marked as the network's (no answer, a timeout, an HTTP error, the run's budget spent), so the widget can tell
 * "couldn't reach the site" from a bug in this script, which it must not blame on the network.
 */
function netError(e) {
  const x = e instanceof Error ? e : new Error(String(e && e.message || e));
  x.network = true;
  return x;
}

/** A request's text, or its image when [image]; any failure to get an answer is the network's. */
async function answer(name, req, image = false) {
  try {
    return await waiting(name, image ? req.loadImage() : req.loadString());
  } catch (e) {
    throw netError(e);
  }
}

// Reports. Every failure tile can be tapped: it opens a new issue on the project's repository, filled in with
// what happened, the script's version, the phone, the widget's size and Parameter, and the run's steps. The person
// reads all of it before anything is sent, and sends it themselves; the script itself still sends nothing.
const ISSUES = "https://github.com/skfd/sc-open-quests/issues/new";

/** "iOS 26.1, iPhone"; what Scriptable can tell. */
function deviceLine() {
  try { return `iOS ${Device.systemVersion()}, ${Device.model()}`; } catch (e) { return "iOS (unknown)"; }
}

/**
 * A report's body (GitHub Markdown): [what] happened; the widget [family] and [param]; [steps] as [[name, ms]],
 * the first 20 and the last 40 when there are more.
 */
function reportText({ what, param, family, steps, device }) {
  const all = steps || [];
  const shown = all.length > 60 ? [...all.slice(0, 20), [`… ${all.length - 60} steps left out …`, ""], ...all.slice(-40)] : all;
  return [
    `**What happened:** ${what}`,
    "",
    `- Script: Open Quests for Scriptable ${VERSION} (${BUILD})`,
    `- Phone: ${device || "(unknown)"}`,
    `- Widget: ${family || "the app's preview"}, Parameter "${param || ""}"`,
    "",
    "Steps of the refresh (milliseconds since it began):",
    "```",
    ...shown.map(([name, ms]) => `${String(ms).padStart(6)}  ${name}`),
    "```",
    "",
    "Anything you can add helps: what you did, since when, how often.",
  ].join("\n");
}

/** A new issue's address, its title and [body] filled in, kept short enough for a link. */
function issueUrl(title, body) {
  // GitHub refuses links of about 8 KB and more; encoding grows the text, so the link itself is measured.
  const head = `${ISSUES}?labels=bug&title=${encodeURIComponent(title)}&body=`;
  let b = body;
  while (head.length + encodeURIComponent(b).length > 6000) b = body.slice(0, Math.floor(b.length * 0.9)) + "\n… (cut)";
  return head + encodeURIComponent(b);
}

/** The report for a failure of this run, as { title, url }; the steps so far when it is a widget run. */
function reportFor(what, param, family, steps) {
  const s = trace ? trace.state : null;
  const body = reportText({ what, param: s ? s.param : param, family: s ? s.family : family,
    steps: steps || (s ? s.run.steps : []), device: deviceLine() });
  return { url: issueUrl(`iPhone widget: ${what}`.slice(0, 120), body) };
}

async function cached(fm, dir, key, url, maxAgeMs, derive) {
  const body = fm.joinPath(dir, key + ".json");
  const meta = fm.joinPath(dir, key + ".meta.json");
  const have = fm.fileExists(body) && fm.fileExists(meta);
  const info = have ? JSON.parse(fm.readString(meta)) : null;
  if (info && Date.now() - info.fetched < maxAgeMs) {
    step(`${key}: saved copy`);
    return JSON.parse(fm.readString(body));
  }
  try {
    const req = new Request(url);
    req.timeoutInterval = timeoutFor(20);
    if (info && info.etag) req.headers = { "If-None-Match": info.etag };
    const text = await answer(`${key}: fetching`, req);
    const status = req.response.statusCode;
    step(`${key}: HTTP ${status}, ${text.length} chars`);
    if (status === 304 && have) {
      fm.writeString(meta, JSON.stringify({ ...info, fetched: Date.now() }));
      return JSON.parse(fm.readString(body));
    }
    if (status !== 200) throw netError(`HTTP ${status}`);
    const value = derive(text);
    step(`${key}: parsed`);
    const headers = req.response.headers || {};
    const etag = headers.ETag || headers.Etag || headers.etag || null;
    fm.writeString(body, JSON.stringify(value));
    fm.writeString(meta, JSON.stringify({ fetched: Date.now(), etag }));
    return value;
  } catch (e) {
    step(`${key}: failed (${String(e.message || e)})${have ? ", saved copy" : ""}`);
    if (have) return JSON.parse(fm.readString(body));
    throw e;
  }
}

/**
 * A world file and the latest.json it was fetched under, kept together: a series says when values change, so
 * yesterday's file under today's date would read as a day without changes. Fetched when [latest] is a newer
 * publish than the kept one's; the kept one when that fails.
 */
async function worldFile(fm, dir, key, latest, name) {
  const path = fm.joinPath(dir, "world-" + key + ".json");
  const have = fm.fileExists(path) ? JSON.parse(fm.readString(path)) : null;
  if (have && have.latest.v === latest.v) { step(`${key}: saved copy`); return have; }
  try {
    const req = new Request(`${WORLD}/${name}?v=${encodeURIComponent(latest.v)}`);
    req.timeoutInterval = timeoutFor(20);
    const text = await answer(`${key}: fetching`, req);
    step(`${key}: HTTP ${req.response.statusCode}, ${text.length} chars`);
    if (req.response.statusCode !== 200) throw netError(`HTTP ${req.response.statusCode}`);
    const value = { latest, file: JSON.parse(text) };
    fm.writeString(path, JSON.stringify(value));
    return value;
  } catch (e) {
    step(`${key}: failed (${String(e.message || e)})`);
    if (have && !/HTTP 404/.test(String(e.message))) return have;
    throw e;
  }
}

/** A neighbourhood's world file. One in its city's noFile has had no quest open on any day. */
async function partFile(fm, dir, latest, cityId, partId) {
  try {
    return await worldFile(fm, dir, "place-" + partId, latest, `${latest.place}${partId.slice(0, 2)}/${partId}.json`);
  } catch (e) {
    if (!/HTTP 404/.test(String(e.message))) throw e;
    const parts = await worldFile(fm, dir, "parts-" + cityId, latest, `${latest.cityParts}${encodeURIComponent(cityId)}.json`);
    if (!(parts.file.noFile || []).includes(partId)) throw e;
    return { latest: parts.latest, file: { quests: {} } };
  }
}

/** The script's folder on the phone, made if missing. */
function dataDir(fm) {
  const dir = fm.joinPath(fm.documentsDirectory(), "open-quests");
  if (!fm.fileExists(dir)) fm.createDirectory(dir, true);
  return dir;
}

/**
 * { on, counted } for [cityId], from the site's small data/widget-quests.json. Never quests.json in a widget run:
 * iOS ends a run that takes in its 742 KB (the owner's phone, 2026-12-01: small requests got through, the big one
 * died within a quarter second). When the small file can't be had: a list kept from quests.json by an older copy of
 * this script, else, in the app only, quests.json itself.
 */
async function questList(fm, dir, cityId) {
  try {
    return await cached(fm, dir, "wquests-" + cityId, `${BASE}/data/widget-quests.json`, 24 * HOUR,
      (t) => parseWidgetQuests(t, cityId));
  } catch (e) {
    const old = fm.joinPath(dir, "quests-" + cityId + ".json");
    if (fm.fileExists(old)) { step(`quests-${cityId}: an older script's saved list`); return JSON.parse(fm.readString(old)); }
    if (trace) throw e;
    return cached(fm, dir, "quests-" + cityId, `${BASE}/data/quests.json`, 24 * HOUR, (t) => {
      const root = JSON.parse(t);
      return { on: [...parseDefaultOn(root)], counted: parseCounted(root, cityId), ordinals: parseOrdinals(root) };
    });
  }
}

async function load(param) {
  const fm = FileManager.local();
  const dir = dataDir(fm);
  const p = parseParameter(param);

  const cities = await cached(fm, dir, "cities-2", `${BASE}/data/cities.json`, 24 * HOUR, (t) => parseCities(t));
  const city = findCity(cities, p.city);
  if (!city) return { error: `No city called “${p.city}”.`, hint: "Long-press › Edit Widget › Parameter" };
  const latest = await cached(fm, dir, "latest", `${WORLD}/latest.json`, 2 * HOUR, (t) => parseLatest(t));
  const { on, counted, ordinals } = await questList(fm, dir, city.id);
  const defaultOn = new Set(on);
  // A preset link counts its quests instead of those on by default.
  let counts = defaultOn, preset = null;
  if (p.preset) {
    if (!ordinals) return { error: "This phone’s quest list is older than preset links.", hint: "It is fetched again within a day" };
    preset = parsePreset(p.preset, ordinals);
    if (!preset) return { error: "That is not a StreetComplete preset link.", hint: "In StreetComplete: quest selection › presets › Share" };
    if (!preset.quests.size) return { error: "The preset link names no quest the site counts." };
    counts = preset.quests;
  }
  let place = city.name;
  let part = null;
  if (p.part) {
    let parts;
    try {
      parts = await cached(fm, dir, "parts-" + city.id, `${BASE}/data/parts/${encodeURIComponent(city.id)}.json`,
        24 * HOUR, (t) => parseParts(t));
    } catch (e) {
      if (/HTTP 404/.test(String(e.message))) return { error: `${city.name} has no neighbourhoods counted.` };
      throw e;
    }
    const found = findPart(parts, p.part);
    if (!found) return { error: `No neighbourhood “${p.part}” in ${city.name}.`, hint: "Its name as on the city’s page" };
    place = found.en || found.name;
    part = { id: found.id, in: city.in };
  }
  let got;
  try {
    got = part ? await partFile(fm, dir, latest, city.id, part.id)
      : await worldFile(fm, dir, "city-" + city.id, latest, `${latest.city}${encodeURIComponent(city.id)}.json`);
  } catch (e) {
    if (part && /HTTP 404/.test(String(e.message))) return { error: `No data for ${place} yet.` };
    throw e;
  }
  const h = worldHistory(got.latest, got.file, counted, { cityId: city.id, name: place, part });
  step(`the series: ${h.dates.length} days, ${Object.keys(h.quests).length} quests`);

  let quest = null;
  if (p.quest) {
    quest = findQuest(h, p.quest);
    if (!quest) return { error: `No quest “${p.quest}” in ${place}.`, hint: "Try a short name, like “bus stop shelter”" };
  }
  const summary = summarize(h, counts, quest);
  if (!summary && quest) return { error: `${questLabel(quest)} has no count in ${place} yet.`, hint: "Long-press › Edit Widget to pick another" };
  if (!summary) return { error: `No data for ${place} yet.` };
  if (preset && !quest) {
    summary.preset = preset.name || "Preset";
    summary.selection = {
      on: counted.filter((n) => preset.quests.has(n) && !defaultOn.has(n)),
      off: counted.filter((n) => defaultOn.has(n) && !preset.quests.has(n)),
    };
  }
  const week = quest ? null : movers(h, counts);
  // The most open for the large section, less the movers; 6 spare for the quests the graph's pins take.
  if (week) week.open = mostOpen(h, counts, new Set(week.groups.flat().map((m) => m.quest)), SECTION.top + 6);
  // The graph's jumps, among the quests it counts; the widget places up to three, so the first few's
  // symbols are fetched.
  const found = jumps(h, counts, summary);
  const wanted = quest ? [quest]
    : [...week.groups.flatMap((g) => g.slice(0, SECTION.symbols).map((m) => m.quest)), ...week.open.map((t) => t[0]),
      ...found.slice(0, 6).flatMap((j) => j.quests)];
  step("summary, movers and jumps");
  const icons = await loadIcons(fm, dir, wanted);
  step(`icons: ${Object.keys(icons).length} of ${new Set(wanted).size}`);
  return { summary, week, icons, jumps: found };
}

/**
 * StreetComplete's quest symbols, as the PNGs the site draws from its SVGs (Scriptable shows no
 * SVG): fetched once each and kept. An icon that can't be had is left out, and names stand in.
 */
async function loadIcons(fm, dir, quests) {
  const out = {};
  let index;
  try {
    index = await cached(fm, dir, "icon-index", `${BASE}/icons/index.json`, 7 * 24 * HOUR, (t) => {
      const q = JSON.parse(t).quests;
      const stems = {};
      for (const k of Object.keys(q)) if (q[k].icon) stems[k] = q[k].icon.replace(/\.svg$/, "");
      return stems;
    });
  } catch (e) {
    return out;
  }
  const idir = fm.joinPath(dir, "icons");
  if (!fm.fileExists(idir)) fm.createDirectory(idir, true);
  await Promise.all([...new Set(quests)].map(async (quest) => {
    const stem = index[quest];
    if (!stem) return;
    const file = fm.joinPath(idir, stem + ".png");
    try {
      if (!fm.fileExists(file)) {
        const req = new Request(`${BASE}/icons/png/${encodeURIComponent(stem)}.png`);
        req.timeoutInterval = timeoutFor(15);
        const img = await answer(`icon ${stem}: fetching`, req, true);
        if (req.response.statusCode !== 200) return;
        fm.writeImage(file, img);
      }
      out[quest] = fm.readImage(file);
      step(`icon ${stem}: read`);
    } catch (e) { /* no icon: the name stands in */ }
  }));
  return out;
}

// ---------------------------------------------------------------------------------------------------
// Widget.

const C = typeof Color === "undefined" ? null : {
  bg: Color.dynamic(new Color("#EEF0FF"), new Color("#262A3B")),
  text: Color.dynamic(new Color("#1B1B21"), new Color("#E4E1EC")),
  muted: Color.dynamic(new Color("#5B5D72"), new Color("#A9ABC2")),
  chipBg: Color.dynamic(new Color("#DDE1F9"), new Color("#3A3F57")),
  chipFg: Color.dynamic(new Color("#1B1B21"), new Color("#E4E1EC")),
  // A drop's green: the graph's see-through drop pill over this background (DROP_FILL), so all three match.
  fallingBg: Color.dynamic(new Color("#BCF2BD"), new Color("#3A713E")),
  fallingFg: Color.dynamic(new Color("#1B5E20"), new Color("#FFFFFF")),
  rise: Color.dynamic(new Color("#B07A00"), new Color("#FFD75E")),
  aging: Color.dynamic(new Color("#D84315"), new Color("#FF8A50")),
  drop: Color.dynamic(new Color("#2E7D32"), new Color("#7BD88F")),
  stale: Color.dynamic(new Color("#BA1A1A"), new Color("#FFB4AB")),
};

function text(stack, s, font, color, lines = 1) {
  const t = stack.addText(s);
  t.font = font;
  t.textColor = color;
  t.lineLimit = lines;
  return t;
}

/** The icons load() fetched, by quest name; set by makeWidget. */
let ICONS = {};
/** The graph's jumps load() found, biggest first; set by makeWidget. */
let JUMPS = [];

function title(s) {
  if (s.quest) return `${questLabel(s.quest)} · ${s.name}`;
  return s.preset ? `${s.name} · ${s.preset}` : s.name;
}

/**
 * The pills' and bubbles' colours, day and night (owner, 12-12): the pins' by day, Android's at night. Stacks
 * and texts take them as they are; the chevrons, drawn, are tinted with them. The graph's pins are in the
 * sparkline's ink (INK).
 */
const BUBBLE = typeof Color === "undefined" ? null : {
  rise: { bg: Color.dynamic(new Color("#DDE1F9"), new Color("#3A3F57")), fg: Color.dynamic(new Color("#1B1B21"), new Color("#E4E1EC")) },
  drop: { bg: Color.dynamic(new Color("#BCF2BD"), new Color("#3A713E")), fg: Color.dynamic(new Color("#1B5E20"), new Color("#FFFFFF")) },
  open: { bg: Color.dynamic(new Color("#E3E5F3"), new Color("#33384A")), fg: Color.dynamic(new Color("#3A3D4F"), new Color("#C5C7DD")) },
};

/** A chevron column tinted [color] (a day-and-night colour), [width] pt wide. */
function chevronImage(stack, n, up, color, width) {
  const chev = stack.addImage(chevronColumn(n, up, "#000000"));
  chev.imageSize = new Size(width, 20);
  chev.tintColor = color;
  return chev;
}

/** A quest's symbol at [size] pt, if there is one; true when it was added. */
function icon(stack, quest, size, gap) {
  const img = ICONS[quest];
  if (!img) return false;
  const i = stack.addImage(img);
  i.imageSize = new Size(size, size);
  if (gap) stack.addSpacer(gap);
  return true;
}

/** "Bus stop shelter · Berlin", with the quest's symbol first when it is one quest. */
function titleRow(stack, s, size) {
  const row = stack.addStack();
  row.centerAlignContent();
  if (s.quest) icon(row, s.quest, size + 2, 5);
  text(row, title(s), Font.mediumSystemFont(size), C.muted).minimumScaleFactor = 0.8;
  return row;
}

function chip(stack, s, locale, size) {
  const c = stack.addStack();
  c.setPadding(3, 7, 3, 7);
  c.cornerRadius = 9;
  const falling = s.change < 0;
  c.backgroundColor = falling ? C.fallingBg : C.chipBg;
  const t = text(c, chipText(s, locale), Font.semiboldSystemFont(size), falling ? C.fallingFg : C.chipFg);
  t.minimumScaleFactor = 0.7;
}

// The sparkline image's size and margin: drawn 340 wide and scaled by iOS (addSparkline).
const SPARK = { width: 340, pad: 4 };
// A jump pin: 18 high, 12 pt semibold change, 14 pt symbols, in the sparkline's ink (INK).
// chevron: the column's width at the pill's start, in place of the sign (owner, 12-12), then chevronGap.
const PIN = { height: 18, padX: 6, icon: 14, gap: 3, font: 12, beside: 6, chevron: 5.5, chevronGap: 3 };

/** The width of a pin's change at PIN.font semibold: Scriptable measures no text, so per character. */
function pinTextWidth(t) {
  let w = 0;
  for (const ch of t) w += ch === "," || ch === "." ? 3.2 : ch === " " || ch === "\u202f" || ch === "\u00a0" ? 3.5 : 7.2;
  return w;
}

/** A pin's number: unsigned, its chevrons say which way. */
function pinLabel(pin, locale) {
  return formatCount(Math.abs(pin.change), locale);
}

/** 1 chevron below 100, 2 below 300, 3 from 300: as a mover group's. */
function pinChevrons(change) {
  const a = Math.abs(change);
  return a < 100 ? 1 : a < 300 ? 2 : 3;
}

function pinWidth(pin, locale) {
  const icons = pin.quests.filter((q) => ICONS[q]).length;
  return Math.ceil(2 * PIN.padX + PIN.chevron + PIN.chevronGap + pinTextWidth(pinLabel(pin, locale)) +
    icons * (PIN.icon + PIN.gap));
}

/** The pins that fit on a sparkline [height] high: none on a graph of one quest type (JUMPS is empty then). */
function pinsFor(s, height, locale) {
  if (s.quest != null || JUMPS.length === 0) return [];
  return placePins(JUMPS, s, chartRange(s), { width: SPARK.width, height, pad: SPARK.pad, pillHeight: PIN.height, gap: PIN.beside },
    (p) => pinWidth(p, locale));
}

/**
 * The sparkline at night (owner, 12-12). iOS cannot swap a picture for night, and a colour drawn into
 * one is fixed when it is drawn; it can tint a whole picture with one day-and-night colour. So the
 * line, its leaders, the pills and their numbers are one black ink at each part's strength, which iOS
 * tints [day] or [night]. The quests' symbols and a drop's green, which keep their colours, are drawn
 * into a second picture under it (addSparkline). A pill is the ink's [pill] strength, its number full.
 */
const INK = { day: "#373B86", night: "#D9DBF7", line: 0.62, lead: 0.45, pill: 0.14, text: 1 };
// A drop's pill is green (owner, 12-12): see-through, in the picture under the ink, so the widget's own
// background shows through: #BCF2BD by day, #3A713E at night, the chip's and the bubbles' greens (C,
// BUBBLE). Android's #C8E6C9 / #2E7D32 can't both be hit this way: a see-through colour lightens all three
// channels alike, Android's pair does not. These are the nearest.
const DROP_FILL = { color: "#5FF543", alpha: 0.35 };

function newCanvas(width, height) {
  const ctx = new DrawContext();
  ctx.size = new Size(width, height);
  ctx.opaque = false;
  ctx.respectScreenScale = true;
  return ctx;
}

/** The ink at [part]'s strength (INK). */
function ink(part) {
  return new Color("#000000", INK[part]);
}

/**
 * The sparkline's two pictures, both [width] x [height]: { line } the ink, to be tinted, and { under }
 * the symbols and drop pills, drawn as they are. One is finished before the other is begun: Scriptable puts
 * text and images into, and getImage() returns, the picture begun last, whichever DrawContext is asked
 * (seen on the owner's iPhone, 12-16: drawn side by side, the two came out swapped).
 */
function sparkline(s, width, height, placed = [], locale = "en-US") {
  const line = sparklineInk(s, width, height, placed, locale);
  const under = newCanvas(width, height);
  for (const p of placed) drawPinUnder(under, p, locale);
  return { line, under: under.getImage() };
}

/** The sparkline's ink: the line, its leaders, and its pins' pills and numbers. */
function sparklineInk(s, width, height, placed, locale) {
  const ctx = newCanvas(width, height);
  const pts = s.points;
  if (pts.length === 0) return ctx.getImage();
  // Never zoom closer than the line's own pace (chartRange), so a wobble is not a cliff.
  const { lo, hi } = chartRange(s);
  const pad = SPARK.pad;
  const x = (d) => pad + (width - 2 * pad) * d / s.windowDays;
  const y = (v) => pad + (height - 2 * pad) * (1 - (v - lo) / (hi - lo));
  const segment = (a, b, lineWidth) => {
    const path = new Path();
    path.move(new Point(x(a.day), y(a.value)));
    path.addLine(new Point(x(b.day), y(b.value)));
    ctx.addPath(path);
    ctx.setLineWidth(lineWidth);
    ctx.strokePath();
  };
  ctx.setStrokeColor(ink("line"));
  for (let i = 1; i < pts.length; i++) {
    const gap = pts[i].day - pts[i - 1].day;
    if (gap > 2) continue; // a longer gap stays open
    segment(pts[i - 1], pts[i], gap === 1 ? 2 : 1); // one missing day: a faint bridge, never a value
  }
  // A pinned jump: its steps drawn thicker, in the line's own colour. Its pill touches them; only one that
  // found no room there has a thin leader to its step's middle (placePins).
  for (const p of placed) {
    for (let d = p.pin.from; d < p.pin.to; d++) {
      const a = pts.find((q) => q.day === d), b = pts.find((q) => q.day === d + 1);
      if (a && b) segment(a, b, 4);
    }
    if (!p.leader) continue;
    const ex = p.x + p.w / 2 < p.mx ? p.x + p.w - 3 : p.x + 3;
    const ey = p.y + p.h / 2 < p.my ? p.y + p.h - 1 : p.y + 1;
    const lead = new Path();
    lead.move(new Point(ex, ey));
    lead.addLine(new Point(p.mx, p.my));
    ctx.setStrokeColor(ink("lead"));
    ctx.addPath(lead);
    ctx.setLineWidth(1);
    ctx.strokePath();
    ctx.setStrokeColor(ink("line"));
  }
  ctx.setFillColor(ink("line"));
  for (const p of pts) ctx.fillEllipse(new Rect(x(p.day) - 2, y(p.value) - 2, 4, 4));
  for (const p of placed) drawPinInk(ctx, p, locale);
  return ctx.getImage();
}

/** Where a pin's number starts. */
function pinTextX(p) {
  return p.x + PIN.padX + PIN.chevron + PIN.chevronGap;
}

/** A pin's pill, filled with [color]. */
function fillPill(ctx, p, color) {
  const pill = new Path();
  pill.addRoundedRect(new Rect(p.x, p.y, p.w, p.h), p.h / 2, p.h / 2);
  ctx.setFillColor(color);
  ctx.addPath(pill);
  ctx.fillPath();
}

/** A pin's part of the picture under the ink: a drop's green pill, and its quests' symbols. */
function drawPinUnder(under, p, locale) {
  if (p.pin.change < 0) fillPill(under, p, new Color(DROP_FILL.color, DROP_FILL.alpha));
  let ix = pinTextX(p) + pinTextWidth(pinLabel(p.pin, locale)) + PIN.gap;
  for (const q of p.pin.quests) {
    if (!ICONS[q]) continue;
    under.drawImageInRect(ICONS[q], new Rect(ix, p.y + (p.h - PIN.icon) / 2, PIN.icon, PIN.icon));
    ix += PIN.icon + PIN.gap;
  }
}

/** A pin's part of the ink: its chevrons and number, and a rise's pill. */
function drawPinInk(ctx, p, locale) {
  const drop = p.pin.change < 0;
  if (!drop) fillPill(ctx, p, ink("pill"));
  // The chevrons as the footer's (5.5 wide, 2.8 high, 1.3 apart), centred on the pill's middle.
  const up = !drop, n = pinChevrons(p.pin.change), ch = 2.8, cg = 1.3;
  const cy0 = p.y + (p.h - (n * ch + (n - 1) * cg)) / 2, cx0 = p.x + PIN.padX;
  ctx.setStrokeColor(ink("text"));
  ctx.setLineWidth(1.6);
  for (let i = 0; i < n; i++) {
    const top = cy0 + i * (ch + cg), bottom = top + ch;
    const path = new Path();
    path.move(new Point(cx0, up ? bottom : top));
    path.addLine(new Point(cx0 + PIN.chevron / 2, up ? top : bottom));
    path.addLine(new Point(cx0 + PIN.chevron, up ? bottom : top));
    ctx.addPath(path);
    ctx.strokePath();
  }
  const label = pinLabel(p.pin, locale);
  ctx.setFont(Font.semiboldSystemFont(PIN.font));
  ctx.setTextColor(ink("text"));
  ctx.setTextAlignedLeft();
  ctx.drawTextInRect(label, new Rect(pinTextX(p), p.y + (p.h - PIN.font - 3) / 2, pinTextWidth(label) + PIN.icon, PIN.font + 3)); // room to spare: never cut
}

/**
 * The sparkline, drawn wide and scaled down by iOS to the width the widget has: a medium widget is
 * 292pt wide on an iPhone SE and 364pt on a Pro Max, so no one fixed width fits. The tinted ink fills
 * a stack whose background is the picture under it, so both scale together.
 */
function addSparkline(w, s, height, placed = [], locale = "en-US") {
  const pics = sparkline(s, SPARK.width, height, placed, locale);
  const st = w.addStack();
  st.backgroundImage = pics.under;
  const img = st.addImage(pics.line);
  img.tintColor = Color.dynamic(new Color(INK.day), new Color(INK.night));
  img.resizable = true;
  img.centerAlignImage();
}

function arrows(group) {
  return (group[0].change > 0 ? "▲" : "▼").repeat(chevrons(group));
}

function arrowColor(group) {
  return group[0].change < 0 ? C.drop : group[0].aging ? C.aging : C.rise;
}

/** One line of this week's movers: "▲▲ Cycleway part surface +313 · 3 more". */
function moverLine(stack, week, locale, size) {
  const g = week.groups[0];
  const row = stack.addStack();
  row.centerAlignContent();
  text(row, arrows(g) + " ", Font.boldSystemFont(size - 2), arrowColor(g));
  const more = week.groups.length - 1;
  text(row, `${groupLabel(g)} ${groupChangeText(g, locale)}${g.length > 1 ? " each" : ""}` +
    (more > 0 ? ` · ${more} more` : ""), Font.systemFont(size), C.muted).minimumScaleFactor = 0.8;
}

/** [n] chevrons stacked one over another, pointing up or down, in [color]: a pill's first cell. */
function chevronColumn(n, up, color) {
  const w = 5.5, h = 2.8, gap = 1.3, line = 1.6;
  const ctx = new DrawContext();
  ctx.size = new Size(FOOT.chevrons - 4, FOOT.icon);
  ctx.opaque = false;
  ctx.respectScreenScale = true;
  const x0 = (FOOT.chevrons - 4 - w) / 2;
  const y0 = (FOOT.icon - (n * h + (n - 1) * gap)) / 2;
  ctx.setStrokeColor(new Color(color));
  ctx.setLineWidth(line);
  for (let i = 0; i < n; i++) {
    const top = y0 + i * (h + gap), bottom = top + h;
    const path = new Path();
    path.move(new Point(x0, up ? bottom : top));
    path.addLine(new Point(x0 + w / 2, up ? top : bottom));
    path.addLine(new Point(x0 + w, up ? bottom : top));
    ctx.addPath(path);
    ctx.strokePath();
  }
  return ctx.getImage();
}

/**
 * This week's movers as pills (owner, 12-11): one per chevron, in the graph pins' colours, the chevrons
 * stacked at its start and every symbol under them after it, as many as fit in [room], then "+N". Quests
 * with no symbol are left out; false, drawing nothing, when that leaves no pill.
 */
function moverIcons(stack, week, room) {
  const pills = moverPills(week)
    .map((p) => ({ ...p, quests: p.quests.filter((q) => ICONS[q]) }))
    .filter((p) => p.quests.length > 0);
  if (pills.length === 0) return false;
  const fit = fitPills(pills, room);
  const row = stack.addStack();
  row.centerAlignContent();
  fit.pills.forEach((p, i) => {
    if (i > 0) row.addSpacer(FOOT.gap);
    const colours = p.up ? BUBBLE.rise : BUBBLE.drop;
    const pill = row.addStack();
    pill.centerAlignContent();
    pill.backgroundColor = colours.bg;
    pill.cornerRadius = 11;
    pill.setPadding(1, 4, 1, FOOT.end);
    chevronImage(pill, p.n, p.up, colours.fg, FOOT.chevrons - 4);
    p.quests.forEach((q, k) => {
      if (k > 0) pill.addSpacer(FOOT.step - FOOT.icon);
      icon(pill, q, FOOT.icon);
    });
  });
  if (fit.more > 0) { row.addSpacer(5); text(row, `+${fit.more}`, Font.mediumSystemFont(12), C.muted); }
  return true;
}

/** "as of 11-10", in the error colour once it is stale. */
function asOf(stack, s, size) {
  text(stack, `as of ${shortDate(s.asOf)}`, Font.systemFont(size), isStale(s.asOf) ? C.stale : C.muted);
}

function header(w, s, locale, chipSize) {
  const row = w.addStack();
  row.centerAlignContent();
  titleRow(row, s, 15);
  row.addSpacer();
  chip(row, s, locale, chipSize);
}

function bigNumber(w, s, locale, size) {
  const t = text(w, formatCount(s.open, locale), Font.boldRoundedSystemFont(size), C.text);
  t.minimumScaleFactor = 0.5;
}

function footer(w, s, week, locale) {
  const row = w.addStack();
  row.centerAlignContent();
  asOf(row, s, 12);
  row.addSpacer();
  if (week && week.groups.length > 0) { if (!moverIcons(row, week, FOOT.room)) moverLine(row, week, locale, 12); }
  else text(row, splitText(s, locale), Font.systemFont(12), C.muted).minimumScaleFactor = 0.8;
}

/**
 * The line alone, [width] x [height], over a faint fill, in the sparkline's ink (INK).
 */
function smallGraph(w, s, width, height) {
  const ctx = newCanvas(width, height);
  const pts = s.points;
  if (pts.length < 2) return;
  const { lo, hi } = chartRange(s);
  const pad = 2;
  const at = (p) => new Point(pad + (width - 2 * pad) * p.day / s.windowDays,
    pad + (height - 2 * pad) * (1 - (p.value - lo) / (hi - lo)));
  ctx.setStrokeColor(ink("line"));
  ctx.setFillColor(ink("pill"));
  // Whole runs, not steps: see-through steps would show where they meet. A longer gap than a day ends a run.
  const runs = [];
  pts.forEach((p, i) => {
    if (i === 0 || p.day - pts[i - 1].day > 2) runs.push([]);
    runs[runs.length - 1].push(at(p));
  });
  ctx.setLineWidth(2);
  for (const run of runs.filter((r) => r.length > 1)) {
    const area = new Path(), line = new Path();
    area.move(new Point(run[0].x, height));
    run.forEach((p, i) => { area.addLine(p); if (i === 0) line.move(p); else line.addLine(p); });
    area.addLine(new Point(run[run.length - 1].x, height));
    area.closeSubpath();
    ctx.addPath(area);
    ctx.fillPath();
    ctx.addPath(line);
    ctx.strokePath();
  }
  const img = w.addImage(ctx.getImage());
  img.imageSize = new Size(width, height);
  img.tintColor = Color.dynamic(new Color(INK.day), new Color(INK.night));
}

/**
 * The small square (owner, 12-12: "C"): the name, the number, the chip with the date, then this week's bubbles
 * and the most open, as many lines as fit. One quest type, or nothing to put in bubbles, gets the line.
 */
function buildSmall(w, s, week, locale) {
  w.setPadding(SMALL.padY, SMALL.padX, SMALL.padY, SMALL.padX);
  const screen = Device.screenSize();
  const number = formatCount(s.open, locale);
  const fit = smallLayout(smallSide(Math.min(screen.width, screen.height)), title(s), number, !!s.quest);
  if (s.quest) {
    const row = w.addStack();
    row.centerAlignContent();
    icon(row, s.quest, 16, 4);
    text(row, questLabel(s.quest), Font.semiboldSystemFont(13), C.text).minimumScaleFactor = 0.7;
    text(w, s.name, Font.mediumSystemFont(12), C.muted).minimumScaleFactor = 0.7;
  } else {
    text(w, title(s), Font.semiboldSystemFont(13), C.muted, fit.titleLines).minimumScaleFactor = 0.75;
  }
  text(w, number, Font.boldRoundedSystemFont(fit.size), C.text).minimumScaleFactor = 0.5;
  const row = w.addStack();
  row.centerAlignContent();
  chip(row, s, locale, 11);
  row.addSpacer(6);
  // The date alone, where the bigger sizes say "as of".
  text(row, shortDate(s.asOf), Font.mediumSystemFont(10), isStale(s.asOf) ? C.stale : C.muted).minimumScaleFactor = 0.8;
  row.addSpacer();
  w.addSpacer();
  const has = (q) => !!ICONS[q];
  const f = week && flowSection(trimSymbols(sectionBubbles(week, week.open.filter(([q]) => has(q)), has), fit.width),
    fit.width, fit.lines);
  if (f && f.lines.length > 0) bubbleLines(w, f, SMALL.gap);
  else smallGraph(w, s, fit.width, fit.room - 6);
}

function buildMedium(w, s, week, locale) {
  header(w, s, locale, 13);
  // The smallest phones' medium is 148 pt high: 34 pt had its foot cut when the footer has pills (owner, 12-15: 28).
  const screen = Device.screenSize();
  bigNumber(w, s, locale, smallSide(Math.min(screen.width, screen.height)) > 148 ? 34 : 28);
  w.addSpacer();
  const placed = pinsFor(s, 44, locale);
  addSparkline(w, s, 44, placed, locale);
  w.addSpacer();
  footer(w, s, week && unpinned(week, placed), locale);
}

function buildLarge(w, s, week, locale) {
  header(w, s, locale, 14);
  bigNumber(w, s, locale, 40);
  w.addSpacer(6);
  // One quest type has no "this week" section: the line takes its room.
  const placed = pinsFor(s, week ? 96 : 200, locale);
  addSparkline(w, s, week ? 96 : 200, placed, locale);
  const quiet = !week || week.groups.length === 0;
  if (week) week = unpinned(week, placed);
  w.addSpacer(6);
  const foot = w.addStack();
  asOf(foot, s, 12);
  foot.addSpacer();
  text(foot, splitText(s, locale), Font.systemFont(12), C.muted).minimumScaleFactor = 0.8;
  w.addSpacer(8);
  w.addSpacer();
  if (!week) return;
  sectionView(w, week, placed);
}

/** The dot between the section's movers and its most open: 3.5 pt across, in the middle of a 16 x 20 pt box. */
function sectionDot() {
  const w = SECTION.dot + SECTION.gap, h = 20, d = 3.5;
  const ctx = new DrawContext();
  ctx.size = new Size(w, h);
  ctx.opaque = false;
  ctx.respectScreenScale = true;
  ctx.setFillColor(new Color("#5B5D72"));
  ctx.fillEllipse(new Rect((w - d) / 2, (h - d) / 2, d, d));
  return ctx.getImage();
}

/**
 * The "each" ×: 5 pt across, its strokes 0.9, 3 pt into a SECTION.times x 20 pt box, on its middle
 * (owner, 12-12). The box runs on to the first symbol, so the × is never clipped.
 */
function timesImage() {
  const w = SECTION.times, h = 20, d = 5;
  const ctx = new DrawContext();
  ctx.size = new Size(w, h);
  ctx.opaque = false;
  ctx.respectScreenScale = true;
  ctx.setStrokeColor(new Color("#000000"));
  ctx.setLineWidth(0.9);
  const x0 = 3, y0 = (h - d) / 2;
  for (const [a, b] of [[[x0, y0], [x0 + d, y0 + d]], [[x0 + d, y0], [x0, y0 + d]]]) {
    const path = new Path();
    path.move(new Point(a[0], a[1]));
    path.addLine(new Point(b[0], b[1]));
    ctx.addPath(path);
    ctx.strokePath();
  }
  return ctx.getImage();
}

/** The 4x3 / large section (owner, 12-12): no names; the movers, a dot, then the most open, in up to 3 lines. */
function sectionView(w, week, placed) {
  const pinned = new Set(placed.flatMap((p) => p.pin.quests));
  const has = (q) => !!ICONS[q];
  const top = week.open.filter(([q]) => !pinned.has(q) && has(q)).slice(0, SECTION.top);
  const f = flowSection(sectionBubbles(week, top, has), SECTION.room);
  if (f.lines.length === 0) return;
  text(w, f.title, Font.semiboldSystemFont(14), C.text);
  w.addSpacer(5);
  bubbleLines(w, f, 5);
}

/** flowSection's lines as stacks in [w], [gap] apart: the large widget's section and the small square's. */
function bubbleLines(w, f, gap) {
  f.lines.forEach((line, i) => {
    if (i > 0) w.addSpacer(gap);
    const row = w.addStack();
    row.centerAlignContent();
    line.forEach((b, k) => {
      if (k > 0 && b.kind !== "dot" && line[k - 1].kind !== "dot") row.addSpacer(SECTION.gap);
      // The dot centred in a 16 pt box, no gaps: SECTION.gap + SECTION.dot, as flowSection counts it.
      if (b.kind === "dot") {
        const d = row.addImage(sectionDot());
        d.imageSize = new Size(SECTION.dot + SECTION.gap, 20);
        d.tintColor = C.muted;
        return;
      }
      const colours = b.kind === "top" ? BUBBLE.open : b.up ? BUBBLE.rise : BUBBLE.drop;
      const pill = row.addStack();
      pill.centerAlignContent();
      pill.backgroundColor = colours.bg;
      pill.cornerRadius = 11;
      pill.setPadding(1, SECTION.pad, 1, SECTION.end);
      if (b.kind === "mover") {
        // The footer's 10 pt chevrons, then 2: SECTION.chevrons.
        chevronImage(pill, b.n, b.up, colours.fg, FOOT.chevrons - 4);
        pill.addSpacer(SECTION.chevrons - (FOOT.chevrons - 4));
      }
      // Widths are estimates: should one be short, the number shrinks a little, never to "1…" (owner, 12-15).
      text(pill, b.label, Font.semiboldSystemFont(13), colours.fg).minimumScaleFactor = 0.6;
      if (b.each) {
        const t = pill.addImage(timesImage());
        t.imageSize = new Size(SECTION.times, 20);
        t.tintColor = colours.fg;
      }
      // The ×'s box takes the gap before the symbols: it reaches to 2.5 pt short of the first.
      if (!b.each) pill.addSpacer(SECTION.textPad);
      b.quests.forEach((q, j) => { if (j > 0) pill.addSpacer(1); icon(pill, q, 20); });
    });
    if (i === f.lines.length - 1 && f.more > 0) { row.addSpacer(5); text(row, `+${f.more}`, Font.mediumSystemFont(12), C.muted); }
  });
}

function buildAccessory(w, s, locale, family) {
  if (family === "accessoryInline") {
    w.addText(`${s.name} ${formatCount(s.open, locale)} ${formatSigned(s.change, locale)}`);
    return;
  }
  if (family === "accessoryCircular") {
    const t = w.addText(s.open >= 10000 ? Math.round(s.open / 1000) + "k" : formatCount(s.open, locale));
    t.font = Font.boldRoundedSystemFont(16);
    t.minimumScaleFactor = 0.5;
    return;
  }
  text(w, title(s), Font.mediumSystemFont(12), Color.white()).minimumScaleFactor = 0.8;
  text(w, formatCount(s.open, locale), Font.boldRoundedSystemFont(22), Color.white()).minimumScaleFactor = 0.6;
  text(w, chipText(s, locale), Font.systemFont(12), Color.white()).minimumScaleFactor = 0.8;
}

/** "Tap to report · 0.1.0 (ca01ed3)": the last line of a failure tile, which is a link to a new issue. */
function reportLine(w, report) {
  w.url = report.url;
  w.addSpacer();
  text(w, `Tap to report · ${VERSION} (${BUILD})`, Font.systemFont(10), C.muted).minimumScaleFactor = 0.7;
}

/** [result]: { error, hint, report }; report ({ url }) only for a failure, not for a Parameter that names nothing. */
function buildError(w, result) {
  text(w, "Open Quests", Font.mediumSystemFont(14), C.muted);
  w.addSpacer(6);
  text(w, result.error, Font.semiboldSystemFont(15), C.text, 3).minimumScaleFactor = 0.8;
  if (result.hint) { w.addSpacer(4); text(w, result.hint, Font.systemFont(12), C.muted, 2); }
  if (result.report) reportLine(w, result.report);
}

/** Where the last refresh of this widget stopped ([stopped] from traceBegin), drawn instead of trying again. */
function buildStopped(w, stopped, accessory, report) {
  if (accessory) { w.addText(`Stopped at ${stopped.at}`); w.url = report.url; return; }
  text(w, "Open Quests", Font.mediumSystemFont(14), C.muted);
  w.addSpacer(6);
  text(w, `The last refresh stopped at ${stopped.at}`, Font.semiboldSystemFont(14), C.text, 3)
    .minimumScaleFactor = 0.8;
  w.addSpacer(4);
  text(w, `after ${seconds(stopped.after)}, at ${clock(stopped.when)}. The next refresh tries again.`,
    Font.systemFont(12), C.muted, 3);
  reportLine(w, report);
}

function newWidget(accessory) {
  const w = new ListWidget();
  if (!accessory) { w.backgroundColor = C.bg; w.setPadding(14, 16, 14, 16); }
  return w;
}

function stoppedWidget(stopped, family) {
  const accessory = !!(family && family.startsWith("accessory"));
  const w = newWidget(accessory);
  const what = `the refresh stopped at ${stopped.at} after ${seconds(stopped.after)}; the next began ${seconds(stopped.next || 0)} after it`;
  buildStopped(w, stopped, accessory, reportFor(what, null, family, stopped.steps || []));
  w.refreshAfterDate = new Date(Date.now() + 15 * 60 * 1000);
  return w;
}

/** A failure tile for [result]; an hour before iOS is asked to run it again. */
function errorWidget(result, accessory) {
  const w = newWidget(accessory);
  if (!accessory) buildError(w, result);
  else { w.addText(result.error); if (result.report) w.url = result.report.url; }
  w.refreshAfterDate = new Date(Date.now() + HOUR);
  return w;
}

/**
 * What a thrown [e] means for the person: "couldn't reach the site" only when it was the network (netError);
 * anything else is a bug here, said as one, with the step it broke at. Both can be reported.
 */
function failure(e, param, family) {
  const msg = String((e && e.message) || e);
  const steps = trace ? trace.state.run.steps : [];
  // "latest: failed (…)" names its step and repeats the message: the step is enough.
  const at = steps.length ? steps[steps.length - 1][0].replace(/: failed \(.*$/, "") : null;
  if (trace) trace.state.run.error = msg;
  step(`error: ${msg}`);
  if (e && e.network) {
    return { error: "Couldn’t reach the site, and nothing is saved yet.", hint: msg,
      report: reportFor(`couldn't reach the site: ${msg}`, param, family) };
  }
  return { error: `Something broke: ${msg}`, hint: at ? `at ${at}` : null,
    report: reportFor(`broke${at ? ` at ${at}` : ""}: ${msg}`, param, family) };
}

async function makeWidget(param, family) {
  const accessory = !!(family && family.startsWith("accessory"));
  let w = newWidget(accessory);
  let locale = "en-US";
  try {
    const tag = Device.locale().replace(/_/g, "-");
    new Intl.NumberFormat(tag);
    locale = tag;
  } catch (e) { /* a tag Intl rejects: keep en-US */ }
  let result;
  try {
    result = await load(param);
  } catch (e) {
    result = failure(e, param, family);
  }
  if (result.error) return errorWidget(result, accessory);
  const s = result.summary;
  ICONS = result.icons || {};
  JUMPS = result.jumps || [];
  step("drawing");
  try {
    w.url = placeUrl(s.cityId, s.quest, s.part, s.selection);
    if (accessory) buildAccessory(w, s, locale, family);
    else if (family === "small") buildSmall(w, s, result.week, locale);
    else if (family === "large" || family === "extraLarge") buildLarge(w, s, result.week, locale);
    else buildMedium(w, s, result.week, locale);
  } catch (e) {
    // A widget that throws while drawing would be an empty tile: say so instead.
    return errorWidget(failure(e, param, family), accessory);
  }
  step("drawn");
  // The counts are published once a day; iOS decides when this really runs.
  w.refreshAfterDate = new Date(Date.now() + 3 * HOUR);
  return w;
}

/** A line per home-screen widget about its last refreshes, from their breadcrumb files. */
function traceReport(fm) {
  const dir = dataDir(fm);
  const lines = [];
  for (const name of fm.listContents(dir).filter((n) => /^trace-.*\.json$/.test(n)).sort()) {
    try { lines.push(traceLine(JSON.parse(fm.readString(fm.joinPath(dir, name))))); } catch (e) { /* half-written */ }
  }
  return lines.join("\n");
}

/** A widget's file's failure, as reportText's what and steps, or null when its last refreshes went well. */
function traceFailure(s) {
  const r = s.run;
  if (r && r.error) return { what: `failed: ${r.error} (${clock(r.start)})`, steps: r.steps };
  if (r && r.kind === "real" && !r.done) {
    const at = r.steps.length ? r.steps[r.steps.length - 1] : ["the start", 0];
    return { what: `stopped at ${at[0]} after ${seconds(at[1])} (${clock(r.start)})`, steps: r.steps };
  }
  // A stop is remembered for the app's list, but once a later refresh went well it is not a failure to report.
  if (s.stopped && !(r && r.kind === "real" && r.done)) {
    return { what: `stopped at ${s.stopped.at} after ${seconds(s.stopped.after)} (${clock(s.stopped.when)}); ` +
      `the next began ${seconds(s.stopped.next || 0)} after it`, steps: s.stopped.steps || [] };
  }
  return null;
}

/** One report of every home-screen widget whose last refreshes failed or stopped; "" when none did. */
function failureReport(fm) {
  const dir = dataDir(fm);
  const parts = [];
  for (const name of fm.listContents(dir).filter((n) => /^trace-.*\.json$/.test(n)).sort()) {
    let s;
    try { s = JSON.parse(fm.readString(fm.joinPath(dir, name))); } catch (e) { continue; }
    const f = traceFailure(s);
    if (f) parts.push(reportText({ what: f.what, param: s.param, family: s.family, steps: f.steps, device: deviceLine() }));
  }
  return parts.join("\n\n---\n\n");
}

/** Copies [report] and offers the new-issue page it can be pasted into. */
async function offerReport(report) {
  Pasteboard.copy(report);
  const done = new Alert();
  done.title = "Report copied";
  done.message = "Paste it into a new issue on GitHub, and add anything you know: what you did, since when.";
  done.addAction("Open GitHub");
  done.addCancelAction("Done");
  if (await done.present() === 0) Safari.open(issueUrl("iPhone widget: a home-screen refresh failed", "(paste the report here)"));
}

async function runInApp() {
  const fm = FileManager.local();
  const ask = new Alert();
  ask.title = "Open Quests";
  ask.message = "Preview a widget. A city, “city/neighbourhood”, and “; quest type” or “; ” and a StreetComplete preset link after either.";
  let failed = "";
  try {
    const report = traceReport(fm);
    if (report) ask.message += "\n\nOn the home screen:\n" + report;
    failed = failureReport(fm);
  } catch (e) { /* no report: the preview still works */ }
  ask.message += `\n\n${VERSION} (${BUILD})`;
  ask.addTextField("Toronto", DEFAULT_CITY);
  for (const size of ["Small", "Medium", "Large"]) ask.addAction(size);
  if (failed) ask.addAction("Copy report");
  ask.addCancelAction("Cancel");
  const choice = await ask.present();
  if (choice < 0) return;
  if (choice === 3) return offerReport(failed);
  const family = ["small", "medium", "large"][choice];
  const w = await makeWidget(ask.textFieldValue(0), family);
  if (family === "small") await w.presentSmall();
  else if (family === "large") await w.presentLarge();
  else await w.presentMedium();
}

// ---------------------------------------------------------------------------------------------------
// Entry. The tests and the preview cut the file here (ios/test/load.js) and run everything above.

if (config.runsInWidget) {
  const param = args.widgetParameter;
  const family = config.widgetFamily;
  try {
    setDeadline(Date.now() + WIDGET_NETWORK_MS);
    const fm = FileManager.local();
    const path = fm.joinPath(dataDir(fm), traceName(param, family));
    let last = null;
    try { if (fm.fileExists(path)) last = JSON.parse(fm.readString(path)); } catch (e) { /* half-written: start over */ }
    const begun = traceBegin(last, param, family, Date.now());
    setTrace({ fm, path, state: begun.state });
    step("start");
    const w = begun.diagnose ? stoppedWidget(begun.state.stopped, family) : await makeWidget(param, family);
    step("handing the widget to iOS");
    Script.setWidget(w);
    traceDone();
  } catch (e) {
    // Whatever broke outside makeWidget's own guards: a plain tile that says so, never an empty one.
    const w = new ListWidget();
    const msg = String((e && e.message) || e);
    w.addText(`Open Quests broke: ${msg}`);
    w.addText(`Tap to report · ${VERSION} (${BUILD})`);
    try { w.url = reportFor(`broke: ${msg}`, param, family).url; } catch (e2) { w.url = ISSUES; }
    Script.setWidget(w);
  }
} else {
  await runInApp();
}
Script.complete();
