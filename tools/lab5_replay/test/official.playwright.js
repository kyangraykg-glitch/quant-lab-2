// Official builds in the iPad viewport (1180 x 820, touch): the single file opens with practice
// warm-ups and 20 neutral episodes; the split build refuses a wrong episodes file, then loads the
// right one through the file picker and starts the same UI. No episode data is analysed here:
// the test reads only ids, kinds and labels, and that no bar after the clock is visible.
// Run: node tools/lab5_replay/test/official.playwright.js
"use strict";
const { chromium } = require("playwright");
const path = require("node:path");
const fs = require("node:fs");
const os = require("node:os");
const assert = require("node:assert/strict");

const ROOT = path.resolve(__dirname, "..", "..", "..");
const SINGLE = "file://" + path.join(ROOT, "tools/lab5_replay/dist/replay_official.html");
const SPLIT = "file://" + path.join(ROOT, "tools/lab5_replay/dist_split/replay.html");
const EPS = path.join(ROOT, "tools/lab5_replay/dist_split/episodes_official.json");

async function check(page, out, key) {
  const ui = (fn) => page.evaluate(fn);
  const menu = await ui(() => Array.from(document.querySelectorAll("#episode option")).map((o) => [o.value, o.textContent]));
  const ids = menu.map((m) => m[0]);
  assert.deepEqual(ids.slice(0, 2), ["P1", "P2"]);
  assert.deepEqual(ids.slice(2), Array.from({ length: 20 }, (_, i) => "E" + String(i + 1).padStart(2, "0")));
  assert.ok(menu.slice(0, 2).every((m) => m[1] === "Practice " + m[0]));
  assert.ok(menu.slice(2).every((m) => m[1] === "Episode " + m[0]));
  await page.selectOption("#episode", "E07");
  const st = await ui(() => { const e = window.LAB5_UI.engine; return { id: e.ep.id, kind: e.ep.kind, n: e.records.length,
    ok: ["4h", "1h", "15m", "5m"].every((tf) => e.visible(tf).ge.every((g) => g <= e.clock)) }; });
  assert.deepEqual([st.id, st.kind, st.n, st.ok], ["E07", "official", 1, true]);
  await page.tap('[data-adv="5m"]');
  assert.match(await page.textContent("#cp"), /Checkpoint S1-first_bar/);
  out[key] = { menu: ids.length, practice: 2, official: ids.length - 2, opened: st.id };
}

(async () => {
  const browser = await chromium.launch();
  const out = {}, errors = [], requests = [], dialogs = [];
  const ctx = await browser.newContext({ viewport: { width: 1180, height: 820 }, hasTouch: true });
  const watch = (page) => {
    page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
    page.on("pageerror", (e) => errors.push(String(e)));
    page.on("dialog", (d) => { dialogs.push(d.type()); d.dismiss(); });
    page.on("request", (r) => { if (!/^(file|data|blob):/.test(r.url())) requests.push(r.url()); });
  };
  let page = await ctx.newPage(); watch(page);
  await page.goto(SINGLE); await page.waitForTimeout(300);
  await check(page, out, "single");

  page = await ctx.newPage(); watch(page);
  await page.goto(SPLIT); await page.waitForTimeout(200);
  await page.evaluate(() => localStorage.clear());                                   // the single page's autosave (shared file origin)
  assert.equal(await page.evaluate(() => window.LAB5_UI === undefined), true);        // nothing starts before the file
  const wrong = path.join(os.tmpdir(), "lab5_wrong_episodes.json");
  fs.writeFileSync(wrong, fs.readFileSync(EPS, "utf8").replace('"id":"E01"', '"id":"E00"'));
  await page.setInputFiles("#ld-file", wrong);
  await page.waitForFunction(() => /Refused/.test(document.querySelector("#ld-status").textContent), null, { timeout: 60000 });
  out.split_wrong_file_refused = true;
  await page.setInputFiles("#ld-file", EPS);
  await page.waitForFunction(() => !document.querySelector("#loader") && window.LAB5_UI, null, { timeout: 60000 });
  await check(page, out, "split");

  out.native_dialogs = dialogs; out.console_errors = errors; out.network_requests = requests;
  assert.deepEqual(dialogs, []); assert.deepEqual(errors, []); assert.deepEqual(requests, []);
  await browser.close();
  console.log("official ok", JSON.stringify(out));
})().catch((e) => { console.error("OFFICIAL FAILED", e); process.exit(1); });
