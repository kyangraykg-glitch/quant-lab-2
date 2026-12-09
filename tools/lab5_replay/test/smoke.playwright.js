// iPad-viewport smoke test (1180 x 820, touch): loads the built practice file, drives a short
// session through the real UI and saves screenshots. Run: node tools/lab5_replay/test/smoke.playwright.js
"use strict";
const { chromium } = require("playwright");
const path = require("node:path");
const fs = require("node:fs");
const assert = require("node:assert/strict");

const ROOT = path.resolve(__dirname, "..", "..", "..");
const FILE = "file://" + path.join(ROOT, "tools/lab5_replay/dist/replay_practice.html");
const OUT = path.join(ROOT, "docs/lab5_replay_screens");
const BAD = [/p&l/i, /\bpnl\b/i, /profit/i, /\bloss(es)?\b/i, /r-multiple/i, /\bgain/i, /equity/i, /win rate/i, /\$\s?\d/];

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1180, height: 820 }, deviceScaleFactor: 2, hasTouch: true });
  const page = await ctx.newPage();
  const errors = [], requests = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("request", (r) => { if (!r.url().startsWith("file:") && !r.url().startsWith("data:") && !r.url().startsWith("blob:")) requests.push(r.url()); });
  await page.goto(FILE);
  await page.waitForTimeout(300);
  const results = {};
  const ui = (fn) => page.evaluate(fn);
  results.start_clock = await page.textContent("#clock");
  await page.screenshot({ path: path.join(OUT, "01_start.png") });

  // panel data never includes a bar after the clock
  const check = () => ui(() => { const e = window.LAB5_UI.engine; return ["4h", "1h", "15m", "5m"].every((tf) => e.visible(tf).ge.every((g) => g <= e.clock)); });
  assert.ok(await check());

  // advance: the first 5m bar halts at a checkpoint and the advance buttons lock
  await page.tap('[data-adv="1h"]');
  results.cp_after_first = await page.textContent("#cp");
  assert.match(results.cp_after_first, /Checkpoint S1-first_bar/);
  assert.equal(await page.isDisabled('[data-adv="5m"]'), true);
  // wait, with a reason
  await page.tap("#btn-wait");
  await page.fill("#r-text", "opening range forming");
  await page.tap("#r-ok");
  assert.equal(await page.isDisabled('[data-adv="5m"]'), false);
  await page.tap('[data-adv="15m"]'); await page.tap('[data-adv="15m"]');
  results.cp_second = await page.textContent("#cp");

  // draw a horizontal line on the 15m panel and a trendline on the 1h panel
  const box15 = await page.locator('.panel[data-tf="15m"] canvas').boundingBox();
  await page.tap('[data-mode="hline"]');
  await page.touchscreen.tap(box15.x + box15.width * 0.6, box15.y + box15.height * 0.45);
  const box1 = await page.locator('.panel[data-tf="1h"] canvas').boundingBox();
  await page.tap('[data-mode="trend"]');
  await page.touchscreen.tap(box1.x + box1.width * 0.3, box1.y + box1.height * 0.7);
  await page.touchscreen.tap(box1.x + box1.width * 0.8, box1.y + box1.height * 0.4);
  results.drawings = await ui(() => Object.values(window.LAB5_UI.engine.drawings).filter((d) => !d.deleted).map((d) => d.kind));
  assert.deepEqual(results.drawings, ["hline", "trend"]);
  await page.tap("#btn-undo"); await page.tap("#btn-redo");

  // a long ticket: tags, stop by tap, target typed
  if (await page.textContent("#cp").then((t) => /Checkpoint/.test(t))) { await page.tap("#btn-wait"); await page.fill("#r-text", "w"); await page.tap("#r-ok"); }
  await page.tap("#btn-long");
  await page.tap("#o-mkt");                                         // a market order (Q82: at price is the default)
  for (const sel of ['[data-g="intent"][data-v="intraday"]', '[data-g="entryType"][data-v="close_beyond_structure"]',
    '[data-g="context"][data-v="continuation"]', '[data-g="reasons"][data-v="range_break"]', '[data-g="confidence"][data-v="3"]']) await page.tap(sel);
  await page.fill("#t-text", "break of the morning range");
  await page.screenshot({ path: path.join(OUT, "02_ticket.png") });
  await page.tap("#pk-stop");
  const box5 = await page.locator('.panel[data-tf="5m"] canvas').boundingBox();
  await page.touchscreen.tap(box5.x + box5.width * 0.5, box5.y + box5.height * 0.85);
  const last = await ui(() => window.LAB5_UI.engine.lastClose());
  results.picked_stop = await page.inputValue("#t-stop");            // tap-to-pick filled the field
  assert.ok(results.picked_stop !== "");
  await page.fill("#t-stop", String((last * 0.995).toFixed(2)));    // then a stop safely below the price
  await page.fill("#t-target", String((last * 1.01).toFixed(2)));
  await page.tap("#t-ok");
  assert.equal(await ui(() => window.LAB5_UI.engine.queue.length), 1);
  await page.tap('[data-adv="5m"]');
  results.position = await page.textContent("#pos");
  assert.match(results.position, /Long 1 @/);
  // pinch-free gestures: drag pan and double-tap reset on the 5m panel
  await page.mouse.move(box5.x + 200, box5.y + 150); await page.mouse.down(); await page.mouse.move(box5.x + 320, box5.y + 150); await page.mouse.up();
  await page.touchscreen.tap(box5.x + 100, box5.y + 100); await page.touchscreen.tap(box5.x + 100, box5.y + 100);
  // run on to the end of session 1 answering checkpoints
  for (let k = 0; k < 60; k++) {
    const st = await ui(() => { const e = window.LAB5_UI.engine; return { cp: e.pendingCheckpoint() && e.pendingCheckpoint().id, pos: !!e.position, end: e.ended, clock: e.clock_label }; });
    if (st.cp === "S1-last_bar") break;
    if (st.cp) { await page.tap(st.pos ? "#btn-hold" : "#btn-wait"); await page.fill("#r-text", "continue"); await page.tap("#r-ok"); }
    else await page.tap('[data-adv="1h"]');
  }
  await page.screenshot({ path: path.join(OUT, "03_session1_close.png") });
  // expand one panel and back
  await page.tap('.panel[data-tf="1h"] .expand');
  await page.screenshot({ path: path.join(OUT, "04_expanded_1h.png") });
  await page.tap('.panel[data-tf="1h"] .expand');
  assert.ok(await check());

  // export -> import reproduces the state
  const before = await ui(() => JSON.stringify(window.LAB5_UI.engine.state()));
  const log = await ui(() => JSON.stringify(window.LAB5_UI.engine.exportLog()));
  const tmp = path.join(require("node:os").tmpdir(), "lab5_replay_smoke.json");
  fs.writeFileSync(tmp, log);
  await page.setInputFiles("#file-import", tmp);
  await page.waitForTimeout(400);
  const after = await ui(() => JSON.stringify(window.LAB5_UI.engine.state()));
  const strip = (s) => { const o = JSON.parse(s); delete o.messages; return JSON.stringify(o); };
  results.import_identical = strip(before) === strip(after);
  assert.ok(results.import_identical);

  // no P&L wording anywhere in the rendered text
  const text = await page.evaluate(() => document.body.innerText);
  for (const b of BAD) assert.ok(!b.test(text), "rendered text matches " + b);
  results.console_errors = errors; results.network_requests = requests;
  assert.deepEqual(errors, []); assert.deepEqual(requests, []);
  await browser.close();
  fs.writeFileSync(path.join(OUT, "smoke_results.json"), JSON.stringify(results, null, 1) + "\n");
  console.log("smoke ok", JSON.stringify(results));
})().catch((e) => { console.error("SMOKE FAILED", e); process.exit(1); });
