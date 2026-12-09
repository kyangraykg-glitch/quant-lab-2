// Completeness and integrity of one replay log (used by scripts/lab5_replay_check_logs.py).
// Re-runs every record through the approved engine (Engine.fromLog must reproduce the exact head
// hash), then reports only whether the episode ended and how many checkpoints were answered.
// It prints nothing about fills, prices or outcomes.
// Usage: node check_log.js <episodes.json> <tags.json> <log.json>
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const R = require(path.join(__dirname, "..", "src", "engine.js"));

const [epsPath, tagsPath, logPath] = process.argv.slice(2);
const out = { ok: false };
try {
  const log = JSON.parse(fs.readFileSync(logPath, "utf8"));
  const eps = JSON.parse(fs.readFileSync(epsPath, "utf8"));
  const tags = JSON.parse(fs.readFileSync(tagsPath, "utf8"));
  out.episode = log.episode; out.kind = log.kind; out.records = log.records.length;
  const ep = eps.find((x) => x.id === log.episode);
  if (!ep) throw new Error("the log's episode is not in the delivered episodes file");
  if (ep.kind !== log.kind) throw new Error("the log's kind does not match its episode");
  const e = R.Engine.fromLog({ ...ep, tags }, log);
  const cps = e.P.checkpoints.map((c) => c.id);
  out.ended = e.ended;
  out.end_status = e.status;
  out.checkpoints_total = cps.length;
  out.checkpoints_answered = cps.filter((c) => e.decided.has(c)).length;
  const auto = new Set(log.records.filter((r) => r.action === "auto_checkpoint").map((r) => r.params.checkpoint));
  out.checkpoints_passed_by_play_to_end = auto.size;          // included in checkpoints_answered
  out.head = log.head;
  out.ok = true;
} catch (err) {
  out.why = err.message;
}
console.log(JSON.stringify(out));
