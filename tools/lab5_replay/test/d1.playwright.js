// D1 fix (owner-approved): an official episode with saved progress can only be resumed, never
// restarted; practice episodes keep Start fresh. Plays only the first checkpoint of E01 (no outcome
// is read) on the official single build. Run: node tools/lab5_replay/test/d1.playwright.js
"use strict";
const { chromium } = require("playwright");
const path = require("node:path");
const assert = require("node:assert/strict");

const ROOT = path.resolve(__dirname, "..", "..", "..");
const FILE = "file://" + path.join(ROOT, "tools/lab5_replay/dist/replay_official.html");

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1180, height: 820 }, hasTouch: true });
  const page = await ctx.newPage();
  const errors = [], dialogs = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("dialog", (d) => { dialogs.push(d.type()); d.dismiss(); });
  const ui = (fn) => page.evaluate(fn);
  const head = () => ui(() => window.LAB5_UI.engine.exportLog().head);
  const id = () => ui(() => window.LAB5_UI.engine.ep.id);
  const out = {};
  await page.goto(FILE); await page.waitForTimeout(200);
  await ui(() => localStorage.clear());
  await page.reload(); await page.waitForTimeout(200);

  // some progress on practice P1 and on official E01
  const step = async () => { await page.tap('[data-adv="5m"]'); await page.tap("#btn-wait"); await page.fill("#r-text", "first look"); await page.tap("#r-ok"); };
  await step();
  const p1Head = await head();
  await page.selectOption("#episode", "E01"); await page.tap("#s-yes");
  assert.equal(await id(), "E01");
  await step();
  const e1Head = await head();
  const e1Saved = await ui(() => localStorage.getItem("lab5_replay_E01"));

  // reopen E01 (reload): Resume only, no Start fresh
  await page.reload(); await page.waitForTimeout(200);
  await page.selectOption("#episode", "E01");
  out.official_prompt = !(await page.isHidden("#a-yes"));
  out.official_has_start_fresh = (await page.locator("#a-new").count()) > 0;
  assert.ok(out.official_prompt && !out.official_has_start_fresh);
  // Paste, then Cancel, returns to the Resume prompt (not to a fresh log)
  await page.tap("#a-paste"); await page.tap("#p-cancel");
  assert.ok(!(await page.isHidden("#a-yes")));
  await page.tap("#a-yes");
  out.official_resumed_identical = (await id()) === "E01" && (await head()) === e1Head;
  assert.ok(out.official_resumed_identical);
  out.autosave_untouched = (await ui(() => localStorage.getItem("lab5_replay_E01"))) === e1Saved;
  assert.ok(out.autosave_untouched);

  // a broken autosave: the prompt stays open with a message, nothing is overwritten, Paste works
  const good = await ui(() => JSON.stringify(window.LAB5_UI.engine.exportLog()));
  await ui(() => localStorage.setItem("lab5_replay_E01", "{broken"));
  await page.reload(); await page.waitForTimeout(200);
  await page.selectOption("#episode", "E01");
  await page.tap("#a-yes");
  out.broken_autosave_kept_prompt = !(await page.isHidden("#a-yes")) && /could not be resumed/.test(await page.textContent("#a-msg"));
  assert.ok(out.broken_autosave_kept_prompt);
  assert.equal(await ui(() => localStorage.getItem("lab5_replay_E01")), "{broken");
  await page.tap("#a-paste"); await page.fill("#p-text", good); await page.tap("#p-ok");
  out.paste_resumed_identical = (await id()) === "E01" && (await head()) === e1Head;
  assert.ok(out.paste_resumed_identical);

  // practice P1 keeps Start fresh
  await page.selectOption("#episode", "P1"); await page.tap("#s-yes");
  out.practice_has_start_fresh = !(await page.isHidden("#a-new"));
  assert.ok(out.practice_has_start_fresh);
  await page.tap("#a-yes");
  assert.equal(await head(), p1Head);

  out.native_dialogs = dialogs; out.errors = errors;
  assert.deepEqual(dialogs, []); assert.deepEqual(errors, []);
  await browser.close();
  console.log("d1 ok", JSON.stringify(out));
})().catch((e) => { console.error("D1 FAILED", e); process.exit(1); });
