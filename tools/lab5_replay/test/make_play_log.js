// Writes a replay log on practice P1 with an at-price order, a cancel and play to end (Q82),
// for the Python verifier (tests/test_lab5_replay_play.py). Prints counts only.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const R = require("../src/engine.js");
const tags = JSON.parse(process.argv[3]);
const ep = { ...JSON.parse(fs.readFileSync(path.join(__dirname, "..", "episodes", "P1.json"), "utf8")), tags };
let n = 0;
const e = new R.Engine(ep, { wall: () => "2026-12-09T10:00:" + String(n++ % 60).padStart(2, "0") + "Z" });
const t = { intent: "intraday", entryType: "other", context: "continuation", reasons: ["momentum"], confidence: 3, text: "q82" };
const OFFSET = 0.5;                     // entry distance from the last close (practice prices)
const ref = e.lastClose(), off = OFFSET;
e.enter({ ...t, dir: 1, order: "limit", entry: ref - off, stop: ref - 3 * off, target: ref + 3 * off });
e.cancel({ text: "re-plan" });
e.enter({ ...t, dir: -1, order: "limit", entry: ref + off, stop: ref + 3 * off, target: ref - 3 * off });
e.autoplay({ text: "play to end" });
fs.writeFileSync(process.argv[2], JSON.stringify(e.exportLog()));
console.log(JSON.stringify({ n: e.records.length, ended: e.ended }));
