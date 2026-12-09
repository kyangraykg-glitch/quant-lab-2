// Q82 in the browser (practice page only): an at-price ticket with stop and target, "Place & play
// to end", the forced export at the end, "Cancel order", and the D4 side checks on a market ticket.
// Prints only pass/fail facts, nothing about fills or outcomes.
// Run: node tools/lab5_replay/test/play.playwright.js [page.html]
"use strict";
const { chromium } = require("playwright");
const path = require("node:path");
const assert = require("node:assert/strict");

const ROOT = path.resolve(__dirname, "..", "..", "..");
const FILE = "file://" + (process.argv[2] || path.join(ROOT, "tools/lab5_replay/dist/replay_practice.html"));

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1180, height: 820 }, hasTouch: true });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("dialog", (d) => { errors.push("native dialog " + d.type()); d.dismiss(); });
  const ui = (fn, a) => page.evaluate(fn, a);
  const n = () => ui(() => window.LAB5_UI.engine.records.length);
  const out = {};
  await page.goto(FILE); await page.waitForTimeout(200);
  await ui(() => localStorage.clear());
  await page.reload(); await page.waitForTimeout(200);
  assert.equal(await ui(() => window.LAB5_UI.engine.ep.kind), "practice");
  const ref = await ui(() => window.LAB5_UI.engine.lastClose());

  const tags = async () => {
    for (const g of ["intent", "entryType", "context", "reasons", "confidence"]) await page.tap(`.chip[data-g="${g}"]`);
    await page.fill("#t-text", "test");
  };
  const fill = async (entry, stop, target) => {
    if (entry !== null) await page.fill("#t-entry", String(entry));
    await page.fill("#t-stop", String(stop)); await page.fill("#t-target", String(target));
  };

  // D4: a market long with its stop above the current price is refused, nothing logged
  await page.tap("#btn-long"); await page.tap("#o-mkt"); await tags();
  const before = await n();
  await fill(null, ref + 1, ref + 3); await page.tap("#t-ok");
  out.market_wrong_side_refused = (await n()) === before && !(await page.isHidden("#t-ok"));
  // at price: a long with its stop above the entry is refused too
  await page.tap("#o-at");                  // the ticket keeps the chosen tags
  await fill(ref - 1, ref - 0.5, ref + 3); await page.tap("#t-ok");
  out.at_price_wrong_side_refused = (await n()) === before;
  // a valid buy limit, then Cancel order
  await fill(ref - 1, ref - 2, ref + 3);
  out.kind_label = await page.textContent("#t-kind");
  await page.tap("#t-ok");
  const q = await ui(() => window.LAB5_UI.engine.queue.map((x) => x.order));
  out.limit_queued = q.length === 1 && q[0] === "limit" && out.kind_label === "buy limit";
  await page.tap("#btn-cancel-order"); await page.fill("#r-text", "test cancel"); await page.tap("#r-ok");
  out.cancelled = (await ui(() => window.LAB5_UI.engine.queue.length)) === 0;

  // place & play to end
  await page.tap("#btn-short"); await tags();
  await fill(ref + 0.5, ref + 2, ref - 3);
  out.short_label = await page.textContent("#t-kind");
  await page.tap("#t-play");
  await page.waitForTimeout(400);
  const st = await ui(() => { const e = window.LAB5_UI.engine; return { ended: e.ended,
    autos: e.records.filter((r) => r.action === "auto_checkpoint").length, total: e.P.checkpoints.length,
    play: e.records.filter((r) => r.action === "autoplay").length }; });
  out.played_to_end = st.ended && st.play === 1 && st.autos > 0 && st.autos <= st.total && out.short_label === "sell limit";
  out.export_forced = !(await page.isHidden("#x-copy")) || (await page.locator("text=Copy log").count()) > 0;
  // a chart pick (touch, then a laptop with a mouse and no touch) reopens the ticket and does not
  // click anything on it: the click after the release used to land on "Place & play to end"
  const pickCheck = async (pg, touch) => {
    await pg.goto(FILE); await pg.waitForTimeout(200);
    await pg.evaluate(() => localStorage.clear()); await pg.reload(); await pg.waitForTimeout(200);
    const press = (sel) => (touch ? pg.tap(sel) : pg.click(sel));   // touch input throughout on the iPad run
    const r0 = await pg.evaluate(() => window.LAB5_UI.engine.records.length);
    await press('[data-mode="trend"]');                       // as on the iPad smoke run, where it was seen
    await press("#btn-short"); await press("#o-mkt");      // a ticket that would go through if clicked (stop above)
    for (const g of ["intent", "entryType", "context", "reasons", "confidence"]) await press(`.chip[data-g="${g}"]`);
    await pg.fill("#t-text", "test");
    const bp = await pg.locator("#t-play").boundingBox();          // tap the chart right where that button reappears
    const x = bp.x + bp.width / 2, y = bp.y + bp.height / 2;
    await press("#pk-stop");
    const box = await pg.locator('.panel[data-tf="5m"] canvas').boundingBox();
    if (!(x > box.x && x < box.x + box.width && y > box.y && y < box.y + box.height)) throw new Error("button not over the 5m panel");
    if (touch) await pg.touchscreen.tap(x, y); else await pg.mouse.click(x, y);
    await pg.waitForTimeout(900);
    const e = await pg.evaluate(() => { const e = window.LAB5_UI.engine; return { n: e.records.length, ended: e.ended, q: e.queue.length,
      acts: e.records.map((r) => r.action) }; });
    return !(await pg.isHidden("#t-play")) && !e.ended && e.q === 0 && e.n === r0 + 1 && e.acts[e.acts.length - 1] === "marker"
      && (await pg.inputValue("#t-stop")) !== "";
  };
  out.pick_touch_no_stray_click = await pickCheck(page, true);
  const laptop = await browser.newContext({ viewport: { width: 1440, height: 900 } });   // MacBook Air size, mouse
  const lp = await laptop.newPage();
  lp.on("pageerror", (e) => errors.push(String(e)));
  out.pick_laptop_no_stray_click = await pickCheck(lp, false);
  out.page_errors = errors;
  console.log(JSON.stringify(out));
  for (const k of ["pick_touch_no_stray_click", "pick_laptop_no_stray_click", "market_wrong_side_refused", "at_price_wrong_side_refused", "limit_queued", "cancelled", "played_to_end", "export_forced"])
    assert.ok(out[k], k);
  assert.deepEqual(errors, []);
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
