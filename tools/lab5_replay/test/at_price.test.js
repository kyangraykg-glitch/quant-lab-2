// At-price entries, cancel and play to end (Q82). Synthetic episodes only.
// Run: node --test tools/lab5_replay/test/
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const R = require("../src/engine.js");

const TAGS = {
  intent: ["intraday", "swing"], entry_type: ["close_beyond_structure", "break_and_retest", "other"],
  context: ["continuation", "potential_reversal", "countertrend_correction", "range_breakout", "other"],
  reason: ["trendline_break", "range_break", "level_reclaim", "internal_choch", "momentum", "sweep", "target_room", "other"],
};
const BASE = 100;                       // every synthetic minute is flat at this price unless overridden

// bars: {minute-of-session-1: {o,h,l,c}}; every other minute is flat at BASE
function synth(bars) {
  const sessions = [-2, -1, 1, 2, 3].map((n) => ({ n, open: 570, close: 960 }));
  const price = (s, t) => (s === 1 && bars[t]) || { o: BASE, h: BASE, l: BASE, c: BASE };
  const m1 = { s: [], t: [], o: [], h: [], l: [], c: [] }, all = [];
  for (const S of sessions) for (let t = S.open; t < S.close; t++) {
    const b = price(S.n, t);
    all.push({ s: S.n, t, ...b });
    if (S.n > 0) { m1.s.push(S.n); m1.t.push(t); m1.o.push(b.o); m1.h.push(b.h); m1.l.push(b.l); m1.c.push(b.c); }
  }
  const out = {};
  for (const [tf, len] of [["5m", 5], ["15m", 15], ["1h", 60], ["4h", 240]]) {
    const o = { s: [], t: [], e: [], o: [], h: [], l: [], c: [] };
    for (const S of sessions) for (let a = S.open; a < S.close; a += len) {
      const z = Math.min(a + len, S.close), xs = all.filter((x) => x.s === S.n && x.t >= a && x.t < z);
      o.s.push(S.n); o.t.push(a); o.e.push(z); o.o.push(xs[0].o);
      o.h.push(Math.max(...xs.map((x) => x.h))); o.l.push(Math.min(...xs.map((x) => x.l))); o.c.push(xs[xs.length - 1].c);
    }
    out[tf] = o;
  }
  return { schema: "lab5-replay-episode-1", id: "T1", kind: "practice", scale: 1, sessions, bars: out, m1, tags: TAGS };
}
let n = 0;
const wall = () => "2026-12-09T00:00:" + String(n++ % 60).padStart(2, "0") + "Z";
const E = (ep) => new R.Engine(ep, { wall });
const entry = (dir, extra) => ({ dir, intent: "intraday", entryType: "other", context: "continuation",
  reasons: ["momentum"], confidence: 3, text: "t", ...extra });
const fills = (e) => e.records.filter((r) => r.action === "fill").map((r) => r.params);
const TOUCH = 600;                      // 10:00 in session 1

test("a buy limit below the close fills at its price when a bar trades through it", () => {
  const e = E(synth({ [TOUCH]: { o: 99.5, h: 99.6, l: 98.9, c: 99.4 } }));
  e.enter(entry(1, { order: "limit", entry: 99, stop: 98, target: 102 }));
  assert.equal(e.queue[0].order, "limit");
  e.autoplay({ text: "play" });
  const f = fills(e);
  assert.deepEqual([f[0].kind, f[0].price, f[0].gap, f[0].order], ["entry", 99, false, "limit"]);
  assert.equal(e.ended, true);
  assert.equal(e.status, "unresolved");          // neither stop nor target reached afterwards
});

test("a gap through the price fills at the open", () => {
  const e = E(synth({ [TOUCH]: { o: 98.5, h: 98.6, l: 98.4, c: 98.5 } }));
  e.enter(entry(1, { order: "limit", entry: 99, stop: 98, target: 102 }));
  e.autoplay({ text: "play" });
  assert.deepEqual([fills(e)[0].price, fills(e)[0].gap], [98.5, true]);
});

test("a buy stop above and a sell limit above / sell stop below the close", () => {
  let e = E(synth({ [TOUCH]: { o: 100.5, h: 101.2, l: 100.4, c: 101 } }));
  e.enter(entry(1, { order: "stop", entry: 101, stop: 100, target: 104 }));
  e.autoplay({ text: "play" });
  assert.equal(fills(e)[0].price, 101);
  e = E(synth({ [TOUCH]: { o: 100.5, h: 101.2, l: 100.4, c: 101 } }));
  e.enter(entry(-1, { order: "limit", entry: 101, stop: 102, target: 98 }));
  e.autoplay({ text: "play" });
  assert.equal(fills(e)[0].price, 101);
  e = E(synth({ [TOUCH]: { o: 99.5, h: 99.6, l: 98.9, c: 99 } }));
  e.enter(entry(-1, { order: "stop", entry: 99, stop: 100.5, target: 97 }));
  e.autoplay({ text: "play" });
  assert.equal(fills(e)[0].price, 99);
});

test("wrong order type or a stop/target on the wrong side of the entry is refused", () => {
  const e = E(synth({}));
  assert.throws(() => e.enter(entry(1, { order: "stop", entry: 99, stop: 98, target: 102 })), /buy limit/);
  assert.throws(() => e.enter(entry(1, { order: "limit", entry: 99, stop: 99.5, target: 102 })), /stop must be below/);
  assert.throws(() => e.enter(entry(1, { order: "limit", entry: 99, stop: 98, target: 98.5 })), /target must be above/);
  assert.throws(() => e.enter(entry(-1, { order: "limit", entry: 101, stop: 100.5, target: 98 })), /stop must be above/);
  assert.throws(() => e.enter(entry(1, { order: "limit", entry: BASE, stop: 98, target: 102 })), /market order/);
  assert.equal(e.records.length, 1);             // nothing logged
});

test("on the bar of an in-bar fill the stop counts and the target does not", () => {
  let e = E(synth({ [TOUCH]: { o: 99.5, h: 102.5, l: 98.9, c: 99.4 } }));
  e.enter(entry(1, { order: "limit", entry: 99, stop: 98, target: 102 }));
  e.autoplay({ text: "play" });
  assert.deepEqual(fills(e).map((f) => f.kind), ["entry"]);
  e = E(synth({ [TOUCH]: { o: 99.5, h: 99.6, l: 97.5, c: 99.4 } }));
  e.enter(entry(1, { order: "limit", entry: 99, stop: 98, target: 102 }));
  e.autoplay({ text: "play" });
  const f = fills(e);
  assert.deepEqual(f.map((x) => x.kind), ["entry", "stop"]);
  assert.equal(f[1].entry_bar, true);
  assert.equal(e.status, "flat");
});

test("target and stop work normally after the fill bar", () => {
  const e = E(synth({ [TOUCH]: { o: 99.5, h: 99.6, l: 98.9, c: 99.4 }, [TOUCH + 30]: { o: 100, h: 102.4, l: 100, c: 102 } }));
  e.enter(entry(1, { order: "limit", entry: 99, stop: 98, target: 102 }));
  e.autoplay({ text: "play" });
  assert.deepEqual(fills(e).map((x) => [x.kind, x.price]), [["entry", 99], ["target", 102]]);
  assert.equal(e.status, "flat");
});

test("an order never reached stays unfilled and is recorded at the end", () => {
  const e = E(synth({}));
  e.enter(entry(1, { order: "limit", entry: 99, stop: 98, target: 102 }));
  e.autoplay({ text: "play" });
  assert.equal(fills(e).length, 0);
  const end = e.records[e.records.length - 1];
  assert.deepEqual([end.action, end.params.status, end.params.entry_order_unfilled], ["episode_end", "flat", true]);
});

test("cancel removes the unfilled entry order; a reason is required", () => {
  const e = E(synth({ [TOUCH]: { o: 99.5, h: 99.6, l: 98.9, c: 99.4 } }));
  assert.throws(() => e.cancel({ text: "x" }), /No unfilled/);
  e.enter(entry(1, { stop: 98, target: 102 }));                // a market order, before any reveal
  assert.throws(() => e.cancel({ text: "" }), /reason/);
  e.cancel({ text: "wrong order" });
  assert.equal(e.queue.length, 0);
  e.enter(entry(1, { order: "limit", entry: 99, stop: 98, target: 102 }));
  e.cancel({ text: "changed my mind" });
  e.autoplay({ text: "play" });
  assert.equal(fills(e).length, 0);
});

test("modify of a pending at-price order keeps the stop and target on their sides", () => {
  const e = E(synth({}));
  e.enter(entry(1, { order: "limit", entry: 99, stop: 98, target: 102 }));
  assert.throws(() => e.modify({ stop: 99.5, tags: ["other"], text: "m" }), /stop must be below/);
  e.modify({ stop: 98.5, tags: ["other"], text: "m" });
  assert.equal(e.queue[0].stop, 98.5);
});

test("play to end passes every remaining checkpoint as auto_checkpoint and ends the episode", () => {
  const e = E(synth({ [TOUCH]: { o: 99.5, h: 99.6, l: 98.9, c: 99.4 } }));
  e.enter(entry(1, { order: "limit", entry: 99, stop: 98, target: 102 }));
  e.autoplay({ text: "play" });
  const autos = e.records.filter((r) => r.action === "auto_checkpoint").map((r) => r.params.checkpoint);
  assert.deepEqual(autos, e.P.checkpoints.map((c) => c.id));
  assert.equal(e.records.filter((r) => r.action === "decide").length, 0);
  assert.equal(e.records[e.records.length - 1].action, "episode_end");
  assert.throws(() => e.autoplay({ text: "again" }), /ended/);
  assert.ok(e.records.every((r) => r.clock <= e.P.end));
  // export, import: identical
  const e2 = R.Engine.fromLog(synth({ [TOUCH]: { o: 99.5, h: 99.6, l: 98.9, c: 99.4 } }), e.exportLog());
  assert.equal(e2.records[e2.records.length - 1].hash, e.records[e.records.length - 1].hash);
});

test("a market order still logs and queues exactly the old fields", () => {
  const e = E(synth({}));
  const rec = e.enter(entry(1, { stop: 98, target: 102 }));
  for (const k of ["order", "entry", "reference_close"]) assert.ok(!(k in rec.params), k);
  assert.deepEqual(Object.keys(e.queue[0]).sort(), ["at", "dir", "intent", "kind", "noStop", "qty", "seq", "stop", "target"]);
});

test("the stored official logs replay to their exact head under this engine", () => {
  const dir = path.join(__dirname, "..", "..", "..", "data", "replay", "logs");
  const eps = path.join(__dirname, "..", "dist_split", "episodes_official.json");
  if (!fs.existsSync(dir) || !fs.existsSync(eps)) return;
  const all = JSON.parse(fs.readFileSync(eps, "utf8"));
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".json"))) {
    const log = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8"));
    const ep = all.find((x) => x.id === log.episode);
    const e = R.Engine.fromLog({ ...ep, tags: {} }, log);     // integrity only; nothing about outcomes is read
    assert.equal(e.records[e.records.length - 1].hash, log.head, f);
  }
});
