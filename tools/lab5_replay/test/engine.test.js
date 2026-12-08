// Engine tests (node --test). Synthetic episodes are built here; the practice episodes are used only
// for the visibility check. Run: node --test tools/lab5_replay/test/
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

// ------------------------------------------------------------------ synthetic episodes
// price(s, minute) -> {o,h,l,c}; sessions -2..-1 history, 1..3 episode, 09:30 to 16:00
function synth(price, opts) {
  opts = opts || {};
  const sessions = [];
  const hist = opts.hist || [-2, -1];
  for (const n of [...hist, 1, 2, 3]) sessions.push({ n, open: 570, close: opts.close && opts.close[n] || 960 });
  const m1 = { s: [], t: [], o: [], h: [], l: [], c: [] };
  const all = [];
  for (const S of sessions) {
    for (let t = S.open; t < S.close; t++) {
      const b = price(S.n, t);
      all.push({ s: S.n, t, ...b });
      if (S.n > 0) { m1.s.push(S.n); m1.t.push(t); m1.o.push(b.o); m1.h.push(b.h); m1.l.push(b.l); m1.c.push(b.c); }
    }
  }
  const bars = {};
  for (const [tf, len] of [["5m", 5], ["15m", 15], ["1h", 60], ["4h", 240]]) {
    const out = { s: [], t: [], e: [], o: [], h: [], l: [], c: [] };
    for (const S of sessions) {
      for (let a = S.open; a < S.close; a += len) {
        const z = Math.min(a + len, S.close);
        const xs = all.filter((x) => x.s === S.n && x.t >= a && x.t < z);
        out.s.push(S.n); out.t.push(a); out.e.push(z);
        out.o.push(xs[0].o); out.h.push(Math.max(...xs.map((x) => x.h)));
        out.l.push(Math.min(...xs.map((x) => x.l))); out.c.push(xs[xs.length - 1].c);
      }
    }
    bars[tf] = out;
  }
  return { schema: "lab5-replay-episode-1", id: opts.id || "T1", kind: "practice", scale: 1, sessions, bars, m1, tags: TAGS };
}
const flat = (v) => () => ({ o: v, h: v + 0.1, l: v - 0.1, c: v });
let wallN = 0;
const wall = () => "2026-12-08T00:00:" + String(wallN++ % 60).padStart(2, "0") + "Z";
const E = (ep) => new R.Engine(ep, { wall });
const entry = (dir, extra) => ({ dir, intent: "intraday", entryType: "other", context: "continuation",
  reasons: ["momentum"], confidence: 3, text: "test entry", ...extra });
const G = R.G;

function clearTo(e, tf, stopAt) {          // advance, answering checkpoints with "wait", until clock >= stopAt
  let guard = 0;
  while (e.clock < stopAt && !e.ended && guard++ < 10000) {
    if (e.pendingCheckpoint()) e.decide({ kind: e.position ? "hold" : "wait", text: "w" });
    else e.advance(tf);
  }
}

// ------------------------------------------------------------------ tests
test("sha256 matches known vectors", () => {
  assert.equal(R.sha256(""), "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
  assert.equal(R.sha256("abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
  assert.equal(R.sha256("é".repeat(100)), require("node:crypto").createHash("sha256").update("é".repeat(100)).digest("hex"));
});

test("no bar later than the clock is visible, on every panel (practice episodes)", () => {
  const dir = path.join(__dirname, "..", "episodes");
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".json"))) {
    const ep = { ...JSON.parse(fs.readFileSync(path.join(dir, f), "utf8")), tags: TAGS };
    const e = E(ep);
    for (let k = 0; k < 60 && !e.ended; k++) {
      for (const tf of ["4h", "1h", "15m", "5m"]) {
        const v = e.visible(tf);
        assert.ok(v.ge.every((x) => x <= e.clock), tf + " shows a bar after the clock");
        const all = e.P.bars[tf];
        const nextIdx = v.ge.length;
        if (nextIdx < all.ge.length) assert.ok(all.ge[nextIdx] > e.clock);
      }
      if (e.pendingCheckpoint()) e.decide({ kind: "wait", text: "w" }); else e.advance(["5m", "15m", "1h"][k % 3]);
    }
  }
});

test("history is shown before the start and meets the minimum bar counts", () => {
  const dir = path.join(__dirname, "..", "episodes");
  const need = { "4h": 60, "1h": 150, "15m": 300, "5m": 400 };
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".json"))) {
    const e = E({ ...JSON.parse(fs.readFileSync(path.join(dir, f), "utf8")), tags: TAGS });
    for (const tf in need) assert.ok(e.visible(tf).ge.length >= need[tf], f + " " + tf);
    assert.equal(e.visible("5m").s.filter((s) => s > 0).length, 0);
  }
});

test("advancing halts at every checkpoint and cannot pass one", () => {
  const e = E(synth(flat(100)));
  const r = e.advance("1h");                      // from the open: halts after the first 5m bar
  assert.equal(r.checkpoint, "S1-first_bar");
  assert.equal(e.clock, G(1, 575));
  assert.throws(() => e.advance("5m"), /needs a decision/);
  e.decide({ kind: "wait", text: "nothing yet" });
  const r2 = e.advance("1h");                     // 09:35 -> 10:00 checkpoint, not 10:30
  assert.equal(r2.checkpoint, "S1-10:00");
  e.decide({ kind: "skip", text: "no setup" });
  const seen = [];
  let guard = 0;
  while (!e.ended && guard++ < 500) {
    if (e.pendingCheckpoint()) { seen.push(e.pendingCheckpoint().id); e.decide({ kind: "wait", text: "w" }); }
    else e.advance("1h");
  }
  assert.deepEqual(seen, ["S1-14:00", "S1-last_bar", "S2-first_bar", "S2-10:00", "S2-14:00", "S2-last_bar",
    "S3-first_bar", "S3-10:00", "S3-14:00", "S3-last_bar"]);
  assert.ok(e.ended);
});

test("a decision without a reason is refused", () => {
  const e = E(synth(flat(100)));
  e.advance("5m");
  assert.throws(() => e.decide({ kind: "wait", text: " " }), /reason/);
});

test("advance halts at the session close and never runs into the next session", () => {
  const e = E(synth(flat(100)));
  clearTo(e, "1h", G(1, 900));
  while (!e.pendingCheckpoint()) e.advance("1h");
  assert.equal(e.clock, G(1, 960));
  e.decide({ kind: "wait", text: "w" });
  const r = e.advance("1h");
  assert.equal(r.clock, G(2, 575));               // first 5m bar of session 2, a checkpoint
});

test("market entry fills at the next 1-minute open", () => {
  const ep = synth((s, t) => ({ o: 100 + t / 1000, h: 100 + t / 1000 + 0.05, l: 100 + t / 1000 - 0.05, c: 100 + t / 1000 }));
  const e = E(ep);
  e.advance("5m");                                // clock 09:35
  e.enter(entry(1, { stop: 99, target: 105 }));
  assert.equal(e.position, null);                 // not filled until the next minute
  e.advance("5m");
  const fill = e.records.find((r) => r.action === "fill" && r.params.kind === "entry");
  assert.equal(fill.params.price, 100 + 575 / 1000);   // open of the 09:35 minute
  assert.equal(fill.clock, G(1, 575));
});

test("stop and target fill at their price; halt at the close of the 5m bar holding the fill", () => {
  const price = (s, t) => (s === 1 && t === 583) ? { o: 100, h: 100.1, l: 98.5, c: 99 } : { o: 100, h: 100.1, l: 99.9, c: 100 };
  const e = E(synth(price));
  e.advance("5m"); e.enter(entry(1, { stop: 99, target: 105 }));
  const r = e.advance("1h");
  assert.equal(r.halted, "stop fill");
  assert.equal(e.clock, G(1, 585));               // the fill is in minute 09:43; its 5m bar closes 09:45
  const st = e.records.find((x) => x.action === "fill" && x.params.kind === "stop");
  assert.equal(st.params.price, 99); assert.equal(st.params.gap, false);
});

test("gap through a stop or a target fills at the open (overnight and intraday)", () => {
  // long; session 2 opens below the stop
  const p1 = (s, t) => (s === 2 && t === 570) ? { o: 97, h: 97.2, l: 96.8, c: 97 } : (s >= 2 ? { o: 97, h: 97.1, l: 96.9, c: 97 } : { o: 100, h: 100.1, l: 99.9, c: 100 });
  const e = E(synth(p1));
  e.advance("5m"); e.enter(entry(1, { stop: 99, target: 105, intent: "swing" }));
  clearTo(e, "1h", G(2, 575));
  const f = e.records.find((x) => x.action === "fill" && x.params.kind === "stop");
  assert.equal(f.params.price, 97); assert.equal(f.params.gap, true);
  assert.ok(e.messages.some((m) => m.includes("gap through stop: filled at the open 97.00")));
  // short; a minute opens beyond the target
  const p2 = (s, t) => (s === 1 && t === 600) ? { o: 95, h: 95.2, l: 94.8, c: 95 } : { o: 100, h: 100.1, l: 99.9, c: 100 };
  const e2 = E(synth(p2));
  e2.advance("5m"); e2.enter(entry(-1, { stop: 101, target: 96 }));
  clearTo(e2, "5m", G(1, 610));
  const f2 = e2.records.find((x) => x.action === "fill" && x.params.kind === "target");
  assert.equal(f2.params.price, 95); assert.equal(f2.params.gap, true);
});

test("both touched in one bar: stop first, flagged ambiguous", () => {
  const price = (s, t) => (s === 1 && t === 590) ? { o: 100, h: 106, l: 98, c: 100 } : { o: 100, h: 100.1, l: 99.9, c: 100 };
  const e = E(synth(price));
  e.advance("5m"); e.enter(entry(1, { stop: 99, target: 105 }));
  e.advance("1h");
  const f = e.records.find((x) => x.action === "fill" && (x.params.kind === "stop" || x.params.kind === "target"));
  assert.equal(f.params.kind, "stop"); assert.equal(f.params.ambiguous_bar, true); assert.equal(f.params.price, 99);
});

test("the entry bar counts", () => {
  const price = (s, t) => (s === 1 && t === 575) ? { o: 100, h: 100.1, l: 98.5, c: 99 } : { o: 100, h: 100.1, l: 99.9, c: 100 };
  const e = E(synth(price));
  e.advance("5m"); e.enter(entry(1, { stop: 99, target: 105 }));
  e.advance("5m");
  const f = e.records.find((x) => x.action === "fill" && x.params.kind === "stop");
  assert.ok(f && f.params.entry_bar === true);
});

test("modifications take effect from the next 1-minute bar, with a reason", () => {
  const price = (s, t) => (s === 1 && t === 580) ? { o: 100, h: 100.1, l: 99.4, c: 100 } : { o: 100, h: 100.1, l: 99.9, c: 100 };
  const e = E(synth(price));
  e.advance("5m"); e.enter(entry(1, { stop: 99, target: 105 }));
  e.advance("5m");                                // 09:40, position open, stop 99
  assert.throws(() => e.modify({ stop: 99.5 }), /reason/);
  e.modify({ stop: 99.5, tags: ["reduce_risk"], text: "tighten" });
  assert.equal(e.records.filter((x) => x.action === "fill" && x.params.kind === "stop").length, 0);
  e.advance("5m");                                // minute 09:40 (580) touches 99.4 <= 99.5
  const f = e.records.find((x) => x.action === "fill" && x.params.kind === "stop");
  assert.equal(f.params.price, 99.5); assert.equal(f.clock, G(1, 580));
});

test("entries need every tag; no stop is allowed only when ticked, and flagged", () => {
  const e = E(synth(flat(100)));
  e.advance("5m");
  assert.throws(() => e.enter(entry(1, { stop: 99, reasons: [] })), /reason tag/);
  assert.throws(() => e.enter(entry(1, { stop: 99, confidence: 7 })), /Confidence/);
  assert.throws(() => e.enter(entry(1, {})), /no stop/);
  e.enter(entry(1, { noStop: true }));
  assert.equal(e.records[e.records.length - 1].params.noStop, true);
  assert.ok(e.messages.some((m) => m.includes("NO STOP")));
});

test("add and exit; re-enter after exit", () => {
  const e = E(synth(flat(100)));
  e.advance("5m"); e.enter(entry(1, { stop: 90, target: 110 }));
  e.advance("5m");
  e.add(entry(1, { qty: 2 }));
  e.advance("5m");
  assert.equal(e.position.qty, 3);
  e.exit({ text: "done" });
  e.advance("5m");
  assert.equal(e.position, null);
  e.enter(entry(-1, { stop: 110, target: 90, reenter: true }));
  e.advance("5m");
  assert.equal(e.position.dir, -1);
});

test("an open position at the episode end is unresolved", () => {
  const e = E(synth(flat(100)));
  e.advance("5m"); e.enter(entry(1, { stop: 90, target: 110, intent: "swing" }));
  clearTo(e, "1h", G(3, 960));
  assert.equal(e.pendingCheckpoint().id, "S3-last_bar");
  assert.throws(() => e.decide({ kind: "hold" }), /reason/);
  e.decide({ kind: "hold", text: "swing hold" });
  assert.ok(e.ended);
  assert.equal(e.status, "unresolved");
  const end = e.records[e.records.length - 1];
  assert.equal(end.action, "episode_end"); assert.equal(end.params.status, "unresolved");
  assert.throws(() => e.advance("5m"), /ended/);
});

test("hash chain detects an edit, a deletion and a reorder", () => {
  const e = E(synth(flat(100)));
  e.advance("5m"); e.decide({ kind: "wait", text: "a" }); e.advance("5m");
  e.drawCreate("hline", [{ g: e.clock - 5, p: 100.05 }], "5m");
  const recs = e.exportLog().records;
  assert.ok(R.verifyChain(recs).ok);
  const edited = JSON.parse(JSON.stringify(recs)); edited[2].params.text = "changed";
  assert.equal(R.verifyChain(edited).ok, false);
  const deleted = recs.filter((_, i) => i !== 2);
  assert.equal(R.verifyChain(deleted).ok, false);
  const reordered = recs.slice(); [reordered[2], reordered[3]] = [reordered[3], reordered[2]];
  assert.equal(R.verifyChain(reordered).ok, false);
  const tail = recs.slice(0, -1);
  assert.ok(R.verifyChain(tail).ok);                     // truncation is visible only against the head
  assert.notEqual(R.verifyChain(tail).head, e.exportLog().head);
});

test("undo and redo preserve the history", () => {
  const e = E(synth(flat(100)));
  e.advance("5m");
  const id = e.drawCreate("zone", [{ g: e.clock - 5, p: 100 }, { g: e.clock - 1, p: 100.1 }], "5m");
  e.drawEdit(id, [{ g: e.clock - 5, p: 99.9 }, { g: e.clock - 1, p: 100.1 }]);
  e.undo();
  assert.equal(e.drawings[id].points[0].p, 100);
  e.redo();
  assert.equal(e.drawings[id].points[0].p, 99.9);
  e.drawDelete(id); e.undo();
  assert.equal(e.drawings[id].deleted, false);
  const acts = e.records.map((r) => r.action);
  assert.deepEqual(acts.filter((a) => a.startsWith("draw") || a === "undo" || a === "redo"),
    ["draw_create", "draw_edit", "undo", "redo", "draw_delete", "undo"]);
  assert.throws(() => e.drawCreate("hline", [{ g: e.clock + 60, p: 1 }]), /later than the replay clock/);
});

test("export then import reproduces the identical state", () => {
  const ep = synth((s, t) => ({ o: 100 + Math.sin(t / 7), h: 100 + Math.sin(t / 7) + 0.3, l: 100 + Math.sin(t / 7) - 0.3, c: 100 + Math.sin(t / 7) }));
  const e = E(ep);
  e.advance("5m"); e.enter(entry(1, { stop: 98, target: 101.2 }));
  e.advance("15m");
  const id = e.drawCreate("trend", [{ g: e.clock - 20, p: 99 }, { g: e.clock - 2, p: 100 }], "15m");
  e.drawEdit(id, [{ g: e.clock - 20, p: 99.2 }, { g: e.clock - 2, p: 100 }]); e.undo();
  clearTo(e, "15m", G(2, 700));
  const log = JSON.parse(JSON.stringify(e.exportLog()));
  const back = R.Engine.fromLog(ep, log);
  const a = e.state(), b = back.state();
  assert.deepEqual(b, a);
  const bad = JSON.parse(JSON.stringify(log)); bad.records[3].wall = "x";
  assert.throws(() => R.Engine.fromLog(ep, bad), /hash chain/);
});

test("no profit, loss or aggregate appears in any message or record", () => {
  const e = E(synth((s, t) => ({ o: 100 + (t % 50) / 25, h: 100 + (t % 50) / 25 + 0.2, l: 100 + (t % 50) / 25 - 0.2, c: 100 + (t % 50) / 25 })));
  e.advance("5m"); e.enter(entry(1, { stop: 99.5, target: 101.5 }));
  clearTo(e, "1h", G(3, 960));
  const text = JSON.stringify(e.records) + e.messages.join("\n");
  for (const bad of [/p&l/i, /pnl/i, /profit/i, /\bloss/i, /r-multiple/i, /\bgain/i, /\breturn\b/i, /equity/i, /win rate/i])
    assert.ok(!bad.test(text), "found " + bad);
});
