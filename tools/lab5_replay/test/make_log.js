// Writes a replay log from a scripted session on a practice episode (used by tests/test_lab5_replay.py).
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const R = require("../src/engine.js");
const tags = JSON.parse(process.argv[3]);
const ep = { ...JSON.parse(fs.readFileSync(path.join(__dirname, "..", "episodes", "P1.json"), "utf8")), tags };
let n = 0;
const e = new R.Engine(ep, { wall: () => "2026-12-08T10:00:" + String(n++ % 60).padStart(2, "0") + "Z" });
e.advance("5m");
e.enter({ dir: 1, intent: "swing", entryType: "other", context: "range_breakout", reasons: ["sweep", "other"],
  confidence: 4, text: "unicode ok: é — “quote”", stop: 95.5, target: 104.25 });
e.drawCreate("zone", [{ g: e.clock - 3, p: 99.123 }, { g: e.clock - 1, p: 100.5 }], "5m");
e.undo(); e.redo();
for (let k = 0; k < 400 && !e.ended; k++) {
  if (e.pendingCheckpoint()) e.decide({ kind: e.position ? "hold" : "wait", text: "step " + k, tags: ["momentum"] });
  else e.advance(["5m", "15m", "1h"][k % 3]);
  if (k === 30 && e.position) e.modify({ stop: 96.75, tags: ["reduce_risk"], text: "raise stop" });
}
fs.writeFileSync(process.argv[2], JSON.stringify(e.exportLog()));
console.log(JSON.stringify({ n: e.records.length, status: e.status, ended: e.ended }));
