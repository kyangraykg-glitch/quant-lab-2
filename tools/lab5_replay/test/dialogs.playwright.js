// Approved-interface checks (port of the owner-approved page): export shows the full log text,
// Copy writes it to the clipboard, Paste resumes it with the same head hash, the autosave and
// switch-episode prompts are in-page dialogs, and the end-of-episode export dialog is forced.
// Run: node tools/lab5_replay/test/dialogs.playwright.js [path to a built html]
"use strict";
const { chromium } = require("playwright");
const path = require("node:path");
const assert = require("node:assert/strict");

const ROOT = path.resolve(__dirname, "..", "..", "..");
const FILE = "file://" + path.resolve(process.argv[2] || path.join(ROOT, "tools/lab5_replay/dist/replay_practice.html"));

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1180, height: 820 }, hasTouch: true });
  const page = await ctx.newPage();
  const errors = [], requests = [], dialogs = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("dialog", (d) => { dialogs.push(d.type()); d.dismiss(); });
  page.on("request", (r) => { if (!/^(file|data|blob):/.test(r.url())) requests.push(r.url()); });
  await page.goto(FILE);
  await page.waitForTimeout(200);
  const ui = (fn, a) => page.evaluate(fn, a);
  const out = {};
  const answer = async () => {
    const st = await ui(() => { const e = window.LAB5_UI.engine; return { cp: !!e.pendingCheckpoint(), pos: !!e.position, end: e.ended }; });
    if (st.end) return false;
    if (st.cp) { await page.tap(st.pos ? "#btn-hold" : "#btn-wait"); await page.fill("#r-text", "go"); await page.tap("#r-ok"); }
    else await page.tap('[data-adv="1h"]');
    return true;
  };
  for (let k = 0; k < 4; k++) await answer();

  // 1. Export: the dialog shows the full log; Copy writes the same text to the clipboard
  await page.tap("#btn-export");
  const shown = await page.inputValue("#x-text");
  const log = await ui(() => JSON.stringify(window.LAB5_UI.engine.exportLog()));
  out.export_equals_log = shown === log;
  assert.ok(out.export_equals_log);
  await ctx.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.tap("#x-copy");
  await page.waitForTimeout(150);
  out.clipboard_equals_log = (await ui(() => navigator.clipboard.readText())) === log;
  assert.ok(out.clipboard_equals_log);
  await page.tap("#x-close");
  assert.equal(await page.isHidden("#modal"), true);

  // 2. Paste: a fresh start, then the pasted log resumes with the same head hash and state
  const head = await ui(() => window.LAB5_UI.engine.exportLog().head);
  const state = await ui(() => JSON.stringify(window.LAB5_UI.engine.state()));
  await ui(() => localStorage.clear());
  await page.reload(); await page.waitForTimeout(200);
  assert.equal(await page.isHidden("#modal"), true);              // nothing autosaved: no prompt
  assert.equal(await ui(() => window.LAB5_UI.engine.records.length), 1);
  await page.tap("#btn-paste");
  await page.fill("#p-text", log);
  await page.tap("#p-ok");
  out.paste_head_identical = (await ui(() => window.LAB5_UI.engine.exportLog().head)) === head;
  const strip = (s) => { const o = JSON.parse(s); delete o.messages; return JSON.stringify(o); };
  out.paste_state_identical = strip(await ui(() => JSON.stringify(window.LAB5_UI.engine.state()))) === strip(state);
  assert.ok(out.paste_head_identical && out.paste_state_identical);
  // a tampered paste is refused and changes nothing
  await page.tap("#btn-paste");
  await page.fill("#p-text", log.replace('"text":"go"', '"text":"gone"'));
  await page.tap("#p-ok");
  out.tampered_paste_refused = (await ui(() => window.LAB5_UI.engine.exportLog().head)) === head && !(await page.isHidden("#modal"));
  assert.ok(out.tampered_paste_refused);
  await page.tap("#p-cancel");

  // 3. Autosave: reload shows the in-page Resume / Start fresh dialog
  await answer();
  const head2 = await ui(() => window.LAB5_UI.engine.exportLog().head);
  await page.reload(); await page.waitForTimeout(200);
  out.autosave_dialog = !(await page.isHidden("#a-yes")) && !(await page.isHidden("#a-new"));
  assert.ok(out.autosave_dialog);
  await page.tap("#a-yes");
  out.autosave_resumed = (await ui(() => window.LAB5_UI.engine.exportLog().head)) === head2;
  assert.ok(out.autosave_resumed);

  // 4. Switch episode: Stay keeps the episode, Switch changes it
  const first = await page.inputValue("#episode");
  const other = await ui(() => Array.from(document.querySelectorAll("#episode option")).map((o) => o.value)[1]);
  await page.selectOption("#episode", other);
  assert.ok(!(await page.isHidden("#s-no")));
  await page.tap("#s-no");
  assert.equal(await ui(() => window.LAB5_UI.engine.ep.id), first);
  await page.selectOption("#episode", other);
  await page.tap("#s-yes");
  if (!(await page.isHidden("#a-new"))) await page.tap("#a-new");
  out.switch_dialog = (await ui(() => window.LAB5_UI.engine.ep.id)) === other;
  assert.ok(out.switch_dialog);

  // 5. Forced export at the end of the episode; it stays open until Close
  for (let k = 0; k < 400 && await answer(); k++) { /* run to the end */ }
  assert.equal(await ui(() => window.LAB5_UI.engine.ended), true);
  await page.waitForTimeout(300);                                   // the dialog opens on the next tick
  out.forced_export_shown = !(await page.isHidden("#x-text"));
  assert.ok(out.forced_export_shown);
  assert.equal(await page.inputValue("#x-text"), await ui(() => JSON.stringify(window.LAB5_UI.engine.exportLog())));
  await page.mouse.click(5, 5);                                     // tapping outside does not close it
  out.forced_export_stays = !(await page.isHidden("#modal"));
  assert.ok(out.forced_export_stays);
  await page.tap("#x-close");
  assert.equal(await page.isHidden("#modal"), true);

  out.native_dialogs = dialogs; out.console_errors = errors; out.network_requests = requests;
  assert.deepEqual(dialogs, []); assert.deepEqual(errors, []); assert.deepEqual(requests, []);
  await browser.close();
  console.log("dialogs ok", JSON.stringify(out));
})().catch((e) => { console.error("DIALOGS FAILED", e); process.exit(1); });
