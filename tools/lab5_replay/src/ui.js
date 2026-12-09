/* Lab 5 replay UI (tool R1): four synchronized canvas panels on one replay clock, touch gestures,
   drawings stored in time and price, order tickets, checkpoint dialogs, export / import, autosave.
   All logic that decides anything lives in engine.js; this file only draws and collects input.
   It shows execution events only: no profit, loss, R-multiple or running total anywhere. */
(function () {
  "use strict";
  const R = window.ReplayEngine;
  const TAGS = window.LAB5_TAGS;
  const EPISODES = window.LAB5_EPISODES;
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  const COL = { cup: "#ff7eb6", cdown: "#8a8f9c", up: "#26a69a", down: "#ef5350", grid: "#1f2430", axis: "#787b86", text: "#d1d4dc",
    draw: "#f0b90b", sel: "#2962ff", stop: "#ef5350", target: "#26a69a", entry: "#2962ff", plan: "#b39ddb" };
  const AXIS_W = 60, TIME_H = 20, HANDLE = 9;

  let engine = null, episode = null;
  let mode = "cursor", snap = false, selected = null;
  let pick = null;                   // {field, resolve} while waiting for a price tap
  let plan = {};                     // planned entry / stop / target markers (prices) for the open ticket
  const panels = [];

  // ------------------------------------------------------------------ helpers
  function toast(msg, err) {
    const d = document.createElement("div");
    d.textContent = msg; if (err) d.className = "err";
    const box = $("#toast");
    box.appendChild(d);
    while (box.children.length > 3) box.firstChild.remove();
    setTimeout(() => d.remove(), err ? 5000 : 2500);
  }
  function guard(fn) {
    try { const r = fn(); afterAction(); return r; } catch (e) { toast(e.message, true); return null; }
  }
  const fmt = (p) => (p === null || p === undefined) ? "-" : (Math.round(p * 100) / 100).toFixed(2);

  function bsearch(arr, g) {          // last index with arr[i] <= g, or -1
    let lo = 0, hi = arr.length - 1, ans = -1;
    while (lo <= hi) { const m = (lo + hi) >> 1; if (arr[m] <= g) { ans = m; lo = m + 1; } else hi = m - 1; }
    return ans;
  }

  // ------------------------------------------------------------------ panel
  class Panel {
    constructor(el) {
      this.el = el; this.tf = el.dataset.tf; this.cv = el.querySelector("canvas"); this.ctx = this.cv.getContext("2d");
      this.reset(); this.pointers = new Map(); this.draft = null; this.drag = null; this.lastTap = 0;
      this.cv.addEventListener("pointerdown", (e) => this.down(e));
      this.cv.addEventListener("pointermove", (e) => this.move(e));
      this.cv.addEventListener("pointerup", (e) => this.up(e));
      this.cv.addEventListener("pointercancel", (e) => this.up(e));
      this.cv.addEventListener("wheel", (e) => this.wheel(e), { passive: false });
      el.querySelector(".expand").addEventListener("click", () => toggleExpand(this));
    }
    reset() { this.spacing = { "4h": 9, "1h": 7, "15m": 6, "5m": 6 }[this.tf]; this.offset = 0; this.auto = true; this.pmin = 0; this.pmax = 1; }
    size() {
      const r = this.cv.getBoundingClientRect(), d = window.devicePixelRatio || 1;
      if (this.cv.width !== Math.round(r.width * d) || this.cv.height !== Math.round(r.height * d)) {
        this.cv.width = Math.round(r.width * d); this.cv.height = Math.round(r.height * d);
      }
      this.W = r.width; this.H = r.height; this.dpr = d; this.pw = this.W - AXIS_W; this.ph = this.H - TIME_H;
    }
    // index <-> x
    right() { return this.n - 1 + 4 - this.offset; }
    x(i) { return this.pw - (this.right() - i) * this.spacing - this.spacing / 2; }
    idx(x) { return this.right() - (this.pw - x - this.spacing / 2) / this.spacing; }
    y(p) { return 22 + (this.pmax - p) / (this.pmax - this.pmin) * (this.ph - 30); }
    price(y) { return this.pmax - (y - 22) / (this.ph - 30) * (this.pmax - this.pmin); }
    gx(g) {                            // a drawing time on this panel's x axis
      const b = this.b, n = this.n;
      if (!n) return null;
      const i = bsearch(b.gs, g);
      if (i < 0) return this.x(0) - this.spacing / 2;
      const left = this.x(i) - this.spacing / 2;
      if (g >= b.ge[i]) return i + 1 < n ? this.x(i + 1) - this.spacing / 2 : left + this.spacing;
      return left + (g - b.gs[i]) / (b.ge[i] - b.gs[i]) * this.spacing;
    }
    xg(x) {                            // x -> a time no later than the clock
      const f = this.idx(x), i = Math.max(0, Math.min(this.n - 1, Math.floor(f + 0.5)));
      const frac = Math.max(0, Math.min(1, f + 0.5 - i));
      const g = Math.round(this.b.gs[i] + frac * (this.b.ge[i] - this.b.gs[i]));
      return Math.min(g, engine.clock);
    }
    snapPoint(x, y) {
      let p = this.price(y), g = this.xg(x);
      if (snap && this.n) {
        const i = Math.max(0, Math.min(this.n - 1, Math.round(this.idx(x))));
        const yh = this.y(this.b.h[i]), yl = this.y(this.b.l[i]);
        const dh = Math.abs(y - yh), dl = Math.abs(y - yl);
        if (Math.min(dh, dl) < 28) {
          p = dh <= dl ? this.b.h[i] : this.b.l[i];
          g = Math.min(Math.floor((this.b.gs[i] + this.b.ge[i]) / 2), engine.clock);
        }
      }
      return { g: g, p: Math.round(p * 10000) / 10000 };
    }

    // ---------------- drawing
    render() {
      this.size();
      const c = this.ctx, d = this.dpr;
      c.setTransform(d, 0, 0, d, 0, 0);
      c.fillStyle = "#131722"; c.fillRect(0, 0, this.W, this.H);
      this.b = engine.visible(this.tf); this.n = this.b.gs.length;
      if (!this.n) return;
      const i0 = Math.max(0, Math.floor(this.idx(0))), i1 = Math.min(this.n - 1, Math.ceil(this.idx(this.pw)));
      if (this.auto) {
        let lo = Infinity, hi = -Infinity;
        for (let i = i0; i <= i1; i++) { lo = Math.min(lo, this.b.l[i]); hi = Math.max(hi, this.b.h[i]); }
        if (!isFinite(lo)) { lo = this.b.l[this.n - 1]; hi = this.b.h[this.n - 1]; }
        const pad = Math.max((hi - lo) * 0.08, 0.01);
        this.pmin = lo - pad; this.pmax = hi + pad;
      }
      this.grid(c, i0, i1);
      c.save(); c.beginPath(); c.rect(0, 0, this.pw, this.ph); c.clip();
      this.sessions(c, i0, i1);
      this.candles(c, i0, i1);
      this.drawings(c);
      this.orders(c);
      if (this.draft) this.drawDraft(c);
      c.restore();
      this.axis(c);
    }
    grid(c, i0, i1) {
      const span = this.pmax - this.pmin, raw = span / 8, mag = Math.pow(10, Math.floor(Math.log10(raw)));
      const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) || raw;
      c.strokeStyle = COL.grid; c.lineWidth = 1; c.fillStyle = COL.axis; c.font = "11px -apple-system, sans-serif";
      c.textBaseline = "middle"; c.textAlign = "left";
      for (let p = Math.ceil(this.pmin / step) * step; p < this.pmax; p += step) {
        const y = Math.round(this.y(p)) + 0.5;
        c.beginPath(); c.moveTo(0, y); c.lineTo(this.pw, y); c.stroke();
        c.fillText(p.toFixed(step < 0.1 ? 2 : (step < 1 ? 2 : 1)), this.pw + 6, y);
      }
      // time labels: every k bars
      const every = Math.max(1, Math.ceil(70 / this.spacing));
      c.textAlign = "center"; c.textBaseline = "top";
      for (let i = i0; i <= i1; i++) {
        if (i % every) continue;
        const x = Math.round(this.x(i)) + 0.5;
        c.strokeStyle = COL.grid; c.beginPath(); c.moveTo(x, 0); c.lineTo(x, this.ph); c.stroke();
        c.fillStyle = COL.axis; c.fillText(R.fmtTime(this.b.gs[i]), x, this.ph + 4);
      }
    }
    sessions(c, i0, i1) {
      c.fillStyle = "rgba(120,123,134,.9)"; c.font = "11px -apple-system, sans-serif"; c.textAlign = "left"; c.textBaseline = "top";
      let lastLabel = -Infinity;
      for (let i = Math.max(1, i0); i <= i1; i++) {
        if (this.b.s[i] !== this.b.s[i - 1]) {
          const x = Math.round(this.x(i) - this.spacing / 2) + 0.5;
          c.strokeStyle = this.b.s[i] > 0 ? "rgba(41,98,255,.55)" : "rgba(120,123,134,.35)";
          c.setLineDash([3, 3]); c.beginPath(); c.moveTo(x, 0); c.lineTo(x, this.ph); c.stroke(); c.setLineDash([]);
          if (x - lastLabel > 34 || this.b.s[i] > 0) { c.fillText("D" + this.b.s[i], x + 3, 24); lastLabel = x; }
        }
      }
    }
    candles(c, i0, i1) {
      const w = Math.max(1, this.spacing * 0.7);
      for (let i = i0; i <= i1; i++) {
        const o = this.b.o[i], h = this.b.h[i], l = this.b.l[i], cl = this.b.c[i], x = this.x(i);
        const up = cl >= o; c.strokeStyle = c.fillStyle = up ? COL.cup : COL.cdown;
        c.beginPath(); c.moveTo(Math.round(x) + 0.5, this.y(h)); c.lineTo(Math.round(x) + 0.5, this.y(l)); c.stroke();
        const y1 = this.y(Math.max(o, cl)), y2 = this.y(Math.min(o, cl));
        c.fillRect(Math.round(x - w / 2), Math.round(y1), Math.max(1, Math.round(w)), Math.max(1, Math.round(y2 - y1)));
      }
      const last = this.b.c[this.n - 1], yl = this.y(last);
      c.strokeStyle = "rgba(209,212,220,.35)"; c.setLineDash([2, 3]);
      c.beginPath(); c.moveTo(0, yl); c.lineTo(this.pw, yl); c.stroke(); c.setLineDash([]);
      this.lastY = yl; this.last = last;
    }
    hitDrawing(x, y) {
      let best = null, bd = 14;
      for (const d of Object.values(engine.drawings)) {
        if (d.deleted) continue;
        const pts = d.points.map((p) => ({ x: this.gx(p.g), y: this.y(p.p) }));
        let dist = Infinity;
        if (d.kind === "hline") dist = Math.abs(y - pts[0].y);
        else if (d.kind === "zone") {
          const top = Math.min(pts[0].y, pts[1].y), bot = Math.max(pts[0].y, pts[1].y);
          if (x >= pts[0].x - 6) dist = (y >= top && y <= bot) ? 0 : Math.min(Math.abs(y - top), Math.abs(y - bot));
        } else {
          const [a, b] = pts, vx = b.x - a.x, vy = b.y - a.y, L = vx * vx + vy * vy || 1;
          const t = Math.max(0, Math.min(1, ((x - a.x) * vx + (y - a.y) * vy) / L));
          dist = Math.hypot(x - (a.x + t * vx), y - (a.y + t * vy));
        }
        if (dist < bd) { bd = dist; best = d.id; }
      }
      return best;
    }
    drawShape(c, d, pts, color, sel) {
      c.strokeStyle = color; c.fillStyle = color; c.lineWidth = sel ? 2 : 1.5;
      if (d.kind === "hline") {
        c.beginPath(); c.moveTo(0, pts[0].y); c.lineTo(this.pw, pts[0].y); c.stroke();
      } else if (d.kind === "zone") {
        const top = Math.min(pts[0].y, pts[1].y), h = Math.abs(pts[1].y - pts[0].y);
        c.globalAlpha = 0.16; c.fillRect(pts[0].x, top, this.pw - pts[0].x, h); c.globalAlpha = 1;
        c.strokeRect(pts[0].x, top, this.pw - pts[0].x, h);
      } else {
        c.beginPath(); c.moveTo(pts[0].x, pts[0].y); c.lineTo(pts[1].x, pts[1].y); c.stroke();
      }
      if (sel) for (const p of pts) { c.fillStyle = "#131722"; c.beginPath(); c.arc(p.x, p.y, HANDLE - 2, 0, 7); c.fill(); c.strokeStyle = COL.sel; c.stroke(); }
      c.lineWidth = 1;
    }
    drawings(c) {
      for (const d of Object.values(engine.drawings)) {
        if (d.deleted) continue;
        const pts = d.points.map((p) => ({ x: this.gx(p.g), y: this.y(p.p) }));
        if (this.drag && this.drag.id === d.id) pts[this.drag.k] = { x: this.drag.x, y: this.drag.y };
        this.drawShape(c, d, pts, d.id === selected ? COL.sel : COL.draw, d.id === selected);
      }
    }
    drawDraft(c) {
      const d = this.draft, pts = d.points.map((p) => ({ x: this.gx(p.g), y: this.y(p.p) }));
      if (d.hover) pts.push({ x: d.hover.x, y: d.hover.y });
      if (d.kind !== "hline" && pts.length < 2) { c.fillStyle = COL.draw; c.beginPath(); c.arc(pts[0].x, pts[0].y, 4, 0, 7); c.fill(); return; }
      this.drawShape(c, d, pts, COL.draw, false);
    }
    level(c, p, color, label, dash) {
      if (p === null || p === undefined) return;
      const y = this.y(p);
      c.strokeStyle = color; c.setLineDash(dash || []); c.beginPath(); c.moveTo(0, y); c.lineTo(this.pw, y); c.stroke(); c.setLineDash([]);
      c.font = "11px -apple-system, sans-serif"; c.textAlign = "left"; c.textBaseline = "bottom"; c.fillStyle = color;
      c.fillText(label + " " + fmt(p), 6, y - 2);
    }
    orders(c) {
      const p = engine.position;
      if (p) {
        this.level(c, p.avg, COL.entry, (p.dir === 1 ? "LONG" : "SHORT") + " x" + p.qty);
        this.level(c, p.stop, COL.stop, "STOP", [6, 4]);
        this.level(c, p.target, COL.target, "TARGET", [6, 4]);
      }
      for (const q of engine.queue) {
        if (q.kind === "entry") { this.level(c, q.stop, COL.stop, "STOP (pending)", [2, 4]); this.level(c, q.target, COL.target, "TARGET (pending)", [2, 4]); }
        if (q.kind === "entry" && q.order) this.level(c, q.entry, COL.entry, orderName(q).toUpperCase() + " (pending)", [2, 4]);
      }
      this.level(c, plan.entry, COL.plan, "plan entry", [2, 3]);
      this.level(c, plan.stop, COL.plan, "plan stop", [2, 3]);
      this.level(c, plan.target, COL.plan, "plan target", [2, 3]);
    }
    axis(c) {
      c.strokeStyle = "#2a2e39"; c.beginPath(); c.moveTo(this.pw + 0.5, 0); c.lineTo(this.pw + 0.5, this.H); c.moveTo(0, this.ph + 0.5); c.lineTo(this.W, this.ph + 0.5); c.stroke();
      if (this.lastY !== undefined) {
        const up = this.b.c[this.n - 1] >= this.b.o[this.n - 1];
        c.fillStyle = up ? COL.cup : COL.cdown; c.fillRect(this.pw + 1, this.lastY - 8, AXIS_W - 1, 16);
        c.fillStyle = "#fff"; c.textAlign = "left"; c.textBaseline = "middle"; c.font = "11px -apple-system, sans-serif";
        c.fillText(fmt(this.last), this.pw + 6, this.lastY);
      }
      if (this.draft && this.draft.hover) {
        const y = this.draft.hover.y; c.fillStyle = COL.draw; c.fillRect(this.pw + 1, y - 8, AXIS_W - 1, 16);
        c.fillStyle = "#111"; c.fillText(fmt(this.draft.hover.p), this.pw + 6, y);
      }
    }

    // ---------------- input
    local(e) { const r = this.cv.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
    down(e) {
      this.cv.setPointerCapture(e.pointerId);
      const pt = this.local(e);
      this.pointers.set(e.pointerId, pt);
      if (this.pointers.size === 2) {
        const [a, b] = Array.from(this.pointers.values());
        this.pinch = { d0: Math.hypot(a.x - b.x, a.y - b.y), s0: this.spacing, mid: (a.x + b.x) / 2, f: this.idx((a.x + b.x) / 2) };
        this.pan = null; this.drag = null; return;
      }
      if (pick) { const sp = this.snapPoint(pt.x, pt.y); finishPick(sp.p, sp.g); return; }
      const now = Date.now();
      if (mode === "cursor" && now - this.lastTap < 300 && Math.hypot(pt.x - (this.tapPt || pt).x, pt.y - (this.tapPt || pt).y) < 20) {
        this.reset(); this.lastTap = 0; renderAll(); return;
      }
      this.lastTap = now; this.tapPt = pt;
      if (mode !== "cursor") {
        if (pt.x > this.pw) return;
        const sp = this.snapPoint(pt.x, pt.y);
        if (!this.draft) this.draft = { kind: mode, points: [sp] };
        else this.draft.points.push(sp);
        const need = mode === "hline" ? 1 : 2;
        if (this.draft.points.length >= need) {
          const d = this.draft; this.draft = null;
          guard(() => { selected = engine.drawCreate(d.kind, d.points, this.tf); });
          setMode("cursor");
        }
        renderAll(); return;
      }
      if (selected) {
        const d = engine.drawings[selected];
        if (d && !d.deleted) {
          for (let k = 0; k < d.points.length; k++) {
            const hx = this.gx(d.points[k].g), hy = this.y(d.points[k].p);
            if (Math.hypot(pt.x - hx, pt.y - hy) < HANDLE + 8) { this.drag = { id: selected, k: k, x: hx, y: hy }; return; }
          }
        }
      }
      const hit = this.hitDrawing(pt.x, pt.y);
      if (hit) { selected = hit; renderAll(); return; }
      if (selected) { selected = null; renderAll(); }
      this.pan = { x: pt.x, y: pt.y, off: this.offset, pmin: this.pmin, pmax: this.pmax, axis: pt.x > this.pw };
    }
    move(e) {
      const pt = this.local(e);
      if (this.pointers.has(e.pointerId)) this.pointers.set(e.pointerId, pt);
      if (this.pinch && this.pointers.size === 2) {
        const [a, b] = Array.from(this.pointers.values());
        const d = Math.hypot(a.x - b.x, a.y - b.y) || 1;
        this.spacing = Math.max(1.5, Math.min(40, this.pinch.s0 * d / this.pinch.d0));
        // keep the bar under the pinch midpoint in place
        const mid = (a.x + b.x) / 2;
        this.offset = (this.n - 1 + 4) - this.pinch.f - (this.pw - mid - this.spacing / 2) / this.spacing;
        this.clampOffset(); this.render(); return;
      }
      if (this.drag) { this.drag.x = pt.x; this.drag.y = pt.y; this.render(); return; }
      if (this.draft) { const sp = this.snapPoint(pt.x, pt.y); this.draft.hover = { x: this.gx(sp.g), y: this.y(sp.p), p: sp.p }; this.render(); return; }
      if (this.pan) {
        const dx = pt.x - this.pan.x, dy = pt.y - this.pan.y;
        if (this.pan.axis) {
          const f = Math.exp(dy / 150), mid = (this.pan.pmin + this.pan.pmax) / 2, half = (this.pan.pmax - this.pan.pmin) / 2 * f;
          this.auto = false; this.pmin = mid - half; this.pmax = mid + half;
        } else {
          this.offset = this.pan.off + dx / this.spacing; this.clampOffset();
          if (!this.auto) { const per = (this.pan.pmax - this.pan.pmin) / (this.ph - 30); this.pmin = this.pan.pmin + dy * per; this.pmax = this.pan.pmax + dy * per; }
        }
        this.render();
      }
    }
    up(e) {
      this.pointers.delete(e.pointerId);
      if (this.pointers.size < 2) this.pinch = null;
      if (this.drag) {
        const dr = this.drag; this.drag = null;
        const d = engine.drawings[dr.id], sp = this.snapPoint(dr.x, dr.y);
        const pts = d.points.map((p, k) => (k === dr.k ? sp : p));
        if (d.kind === "hline") pts[0] = { g: d.points[0].g, p: sp.p };
        guard(() => engine.drawEdit(dr.id, pts));
      }
      this.pan = null;
    }
    clampOffset() { this.offset = Math.max(-(this.pw / this.spacing) * 0.5, Math.min(this.n + 4, this.offset)); }
    wheel(e) {
      e.preventDefault();
      if (e.shiftKey || Math.abs(e.deltaX) > Math.abs(e.deltaY)) { this.offset += (e.deltaX || e.deltaY) / this.spacing; }
      else {
        const pt = this.local(e), f = this.idx(pt.x);
        this.spacing = Math.max(1.5, Math.min(40, this.spacing * Math.exp(-e.deltaY / 400)));
        this.offset = (this.n - 1 + 4) - f - (this.pw - pt.x - this.spacing / 2) / this.spacing;
      }
      this.clampOffset(); this.render();
    }
  }

  function toggleExpand(p) {
    const grid = $("#grid");
    if (grid.classList.contains("single")) { grid.classList.remove("single"); panels.forEach((q) => q.el.classList.remove("big")); }
    else { grid.classList.add("single"); p.el.classList.add("big"); }
    $$(".expand").forEach((b) => { b.innerHTML = grid.classList.contains("single") ? "&#x2921;" : "&#x2922;"; b.title = grid.classList.contains("single") ? "Back to four panels" : "Expand"; });
    requestAnimationFrame(renderAll);
  }

  function renderAll() { for (const p of panels) if (p.el.offsetParent !== null) p.render(); status(); }

  // ------------------------------------------------------------------ status, buttons
  function status() {
    $("#clock").textContent = R.fmtTime(engine.clock) + (engine.ended ? "  (ended)" : "");
    const cp = engine.pendingCheckpoint();
    const el = $("#cp");
    if (engine.ended) { el.textContent = engine.status === "unresolved" ? "Episode ended: position unresolved" : "Episode ended"; el.className = "pill"; }
    else if (cp) { el.textContent = "Checkpoint " + cp.id + ": wait, skip or act"; el.className = "pill pending"; }
    else { const n = engine.nextCheckpoint(); el.textContent = n ? "next checkpoint " + n.id : ""; el.className = "pill"; }
    const p = engine.position, q = engine.queue;
    let s = p ? (p.dir === 1 ? "Long " : "Short ") + p.qty + " @ " + fmt(p.avg) + " | stop " + (p.stop === null ? "none" : fmt(p.stop)) + " | target " + fmt(p.target) : "Flat";
    if (q.length) s += " | pending: " + q.map((x) => (x.order ? orderName(x) + " " + fmt(x.entry) : x.kind)).join(", ");
    $("#pos").textContent = s;
    const blocked = !!cp || engine.ended;
    $$(".adv").forEach((b) => (b.disabled = blocked));
    $("#btn-long").disabled = $("#btn-short").disabled = engine.ended || !!p || q.some((x) => x.kind === "entry");
    $("#btn-add").disabled = engine.ended || !p;
    $("#btn-exit").disabled = engine.ended || (!p && !q.some((x) => !x.order));
    $("#btn-cancel-order").disabled = engine.ended || !q.some((x) => x.kind === "entry");
    $("#btn-play").disabled = engine.ended;
    $("#btn-modify").disabled = engine.ended || (!p && !q.some((x) => x.kind === "entry"));
    $("#btn-hold").disabled = engine.ended || !p || !cp;
    $("#btn-wait").disabled = $("#btn-skip").disabled = engine.ended;
    $("#btn-undo").disabled = !engine.undoStack.length; $("#btn-redo").disabled = !engine.redoStack.length;
    $("#btn-del").disabled = !selected;
    $("#logbody").textContent = engine.messages.slice().reverse().join("\n") + "\n\nrecords: " + engine.records.length +
      "\nchain head: " + engine.records[engine.records.length - 1].hash.slice(0, 16) + "...";
  }

  let shown = 0;
  function afterAction() {
    while (shown < engine.messages.length) toast(engine.messages[shown++].replace(/^\S+ \S+\s+/, ""));
    autosave(); renderAll();
    if (engine.ended && !engine._exportPrompted) { engine._exportPrompted = true; setTimeout(forceExport, 0); }  // after the decision dialog closes
  }

  function setMode(m) {
    mode = m; panels.forEach((p) => (p.draft = null));
    $$("#tools [data-mode]").forEach((b) => b.classList.toggle("on", b.dataset.mode === m));
  }

  // ------------------------------------------------------------------ dialogs
  function open(html, bind) { $("#card").innerHTML = html; $("#modal").hidden = false; bind && bind($("#card")); }
  function close() { $("#modal").hidden = true; $("#card").innerHTML = ""; }
  const chips = (name, list, multi, sel) => list.map((v) => `<button type="button" class="chip${(multi ? (sel || []).includes(v) : sel === v) ? " on" : ""}" data-g="${name}" data-v="${v}">${String(v).replace(/_/g, " ")}</button>`).join("");
  function chipBind(card, multi) {
    card.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
      const g = b.dataset.g;
      if (multi.includes(g)) b.classList.toggle("on");
      else card.querySelectorAll(`.chip[data-g="${g}"]`).forEach((x) => x.classList.toggle("on", x === b));
    }));
  }
  const chosen = (card, g) => Array.from(card.querySelectorAll(`.chip.on[data-g="${g}"]`)).map((b) => b.dataset.v);
  const num = (v) => (v === "" || v === null || v === undefined || isNaN(Number(v))) ? null : Number(v);

  function startPick(field, reopen) {
    close(); $("#pickhint").hidden = false;
    pick = { field: field, reopen: reopen };
  }
  function finishPick(p, g) {
    $("#pickhint").hidden = true;
    const k = pick; pick = null;
    plan[k.field] = Math.round(p * 100) / 100;
    guard(() => engine.marker({ kind: k.field, price: plan[k.field], g: g }));
    afterRelease(k.reopen);
  }
  // The pick happens on pointer-down; the click that follows the release would land on the reopened
  // ticket (on "Place & play to end"). Swallow that click, reopen after it (or after REOPEN_MS).
  const REOPEN_MS = 600, SWALLOW_MS = 1500;
  function afterRelease(fn) {
    let opened = false;
    const go = () => { if (!opened) { opened = true; fn(); } };
    const swallow = (e) => { e.stopPropagation(); e.preventDefault(); stop(); setTimeout(go, 0); };
    const stop = () => window.removeEventListener("click", swallow, true);
    window.addEventListener("click", swallow, true);
    setTimeout(go, REOPEN_MS); setTimeout(stop, SWALLOW_MS);
  }
  $("#btn-cancel-pick").addEventListener("click", () => { const k = pick; pick = null; $("#pickhint").hidden = true; if (k) k.reopen(); });

  const orderName = (q) => (q.dir === 1 ? "buy " : "sell ") + q.order;
  function orderFor(dir, entry) {          // the order an entry price makes against the last close (engine rule, Q82)
    const ref = engine.lastClose();
    if (entry === null || ref === null || entry === ref) return null;
    return (dir === 1) === (entry < ref) ? "limit" : "stop";
  }
  function sideCheck(dir, ref, t) {        // D4: a stop and a target must sit on their own side of the fill price
    const has = (x) => x !== undefined && x !== null, L = dir === 1, what = t.order ? "entry price" : "current price " + fmt(ref);
    if (has(t.stop) && (L ? !(t.stop < ref) : !(t.stop > ref))) throw new Error("The stop must be " + (L ? "below" : "above") + " the " + what + ".");
    if (has(t.target) && (L ? !(t.target > ref) : !(t.target < ref))) throw new Error("The target must be " + (L ? "above" : "below") + " the " + what + ".");
  }
  function ticket(kind, dir, keep) {
    keep = keep || {};
    const isAdd = kind === "add";
    const atPrice = !isAdd && keep.market !== true;
    const title = isAdd ? "Add to position" : (dir === 1 ? "Long entry" : "Short entry") + (keep.reenter ? " (re-enter)" : "");
    const html = `<h3>${title} <span class="flag">${atPrice ? "at your entry price: waits until the price trades there" : "market order: fills at the next 1-minute open"}</span></h3>
      ${isAdd ? "" : `<div class="row"><span class="lab">Order</span><button type="button" class="chip${atPrice ? " on" : ""}" id="o-at">At entry price</button><button type="button" class="chip${atPrice ? "" : " on"}" id="o-mkt">Market (now)</button></div>`}
      <div class="row"><span class="lab">Intent</span>${chips("intent", TAGS.intent, false, keep.intent)}</div>
      <div class="row"><span class="lab">Entry type</span>${chips("entryType", TAGS.entry_type, false, keep.entryType)}</div>
      <div class="row"><span class="lab">Context</span>${chips("context", TAGS.context, false, keep.context)}</div>
      <div class="row"><span class="lab">Reasons</span>${chips("reasons", TAGS.reason, true, keep.reasons)}</div>
      <div class="row"><span class="lab">Confidence</span>${chips("confidence", TAGS.confidence, false, keep.confidence)}</div>
      ${isAdd ? "" : `<div class="row"><span class="lab">Stop</span><input type="number" step="0.01" id="t-stop" value="${plan.stop ?? ""}"><button type="button" id="pk-stop">Tap chart</button>
        <label><input type="checkbox" id="t-nostop"${keep.noStop ? " checked" : ""}> no stop <span class="flag">(flagged)</span></label></div>
      <div class="row"><span class="lab">Target</span><input type="number" step="0.01" id="t-target" value="${plan.target ?? ""}"><button type="button" id="pk-target">Tap chart</button></div>
      <div class="row"><span class="lab">${atPrice ? "Entry price" : "Planned entry"}</span><input type="number" step="0.01" id="t-entry" value="${plan.entry ?? ""}"><button type="button" id="pk-entry">Tap chart</button> <span class="flag" id="t-kind"></span></div>`}
      <div class="row"><span class="lab">Size (units)</span><input type="number" min="1" step="1" id="t-qty" value="${keep.qty || 1}"></div>
      <div class="row"><span class="lab">Reasoning</span><input type="text" id="t-text" maxlength="200" placeholder="one line" value="${(keep.text || "").replace(/"/g, "&quot;")}"></div>
      <div class="actions"><button type="button" id="t-cancel">Cancel</button><button type="button" id="t-ok">Place order</button>${isAdd ? "" : `<button type="button" class="primary" id="t-play">Place &amp; play to end</button>`}</div>`;
    open(html, (card) => {
      chipBind(card, ["reasons"]);
      const read = () => ({ dir: dir, intent: chosen(card, "intent")[0], entryType: chosen(card, "entryType")[0],
        context: chosen(card, "context")[0], reasons: chosen(card, "reasons"), confidence: num(chosen(card, "confidence")[0]),
        text: card.querySelector("#t-text").value, qty: Math.max(1, Math.round(num(card.querySelector("#t-qty").value) || 1)),
        stop: isAdd ? undefined : num(card.querySelector("#t-stop").value), target: isAdd ? undefined : num(card.querySelector("#t-target").value),
        plannedEntry: isAdd ? undefined : num(card.querySelector("#t-entry").value), noStop: !isAdd && card.querySelector("#t-nostop").checked,
        reenter: keep.reenter, market: !atPrice });
      const kindEl = card.querySelector("#t-kind");
      const showKind = () => {
        if (!kindEl || !atPrice) return;
        const o = orderFor(dir, num(card.querySelector("#t-entry").value));
        kindEl.textContent = o ? (dir === 1 ? "buy " : "sell ") + o : "";
      };
      if (kindEl) { card.querySelector("#t-entry").addEventListener("input", showKind); showKind(); }
      for (const [id, m] of [["#o-at", false], ["#o-mkt", true]]) {
        const b = card.querySelector(id);
        if (b) b.addEventListener("click", () => { const st = read(); st.market = m; plan.entry = st.plannedEntry ?? undefined; plan.stop = st.stop ?? undefined; plan.target = st.target ?? undefined; ticket(kind, dir, st); });
      }
      const order = () => {               // the engine ticket, with the D4 side checks
        const t = read();
        if (isAdd) return t;
        const ref = engine.lastClose();
        if (atPrice) {
          if (t.plannedEntry === null) throw new Error("Set the entry price (or choose Market).");
          t.order = orderFor(dir, t.plannedEntry);
          if (!t.order) throw new Error("The entry price is the current price; choose Market.");
          t.entry = t.plannedEntry;
          sideCheck(dir, t.entry, t);
        } else sideCheck(dir, ref, t);
        delete t.market;
        return t;
      };
      for (const f of ["stop", "target", "entry"]) {
        const b = card.querySelector("#pk-" + f);
        if (b) b.addEventListener("click", () => { const st = read(); startPick(f, () => ticket(kind, dir, st)); });
      }
      card.querySelector("#t-cancel").addEventListener("click", () => { plan = {}; close(); renderAll(); });
      card.querySelector("#t-ok").addEventListener("click", () => {
        const ok = guard(() => (isAdd ? engine.add(order()) : engine.enter(order())));
        if (ok) { plan = {}; close(); renderAll(); }
      });
      const pl = card.querySelector("#t-play");
      if (pl) pl.addEventListener("click", () => {
        const ok = guard(() => engine.enter(order()));
        if (!ok) return;
        plan = {}; close();
        guard(() => engine.autoplay({ text: PLAY_TEXT }));
      });
    });
  }

  const PLAY_TEXT = "placed the order; play to end";
  function reasonDialog(kind) {
    const lab = { wait: "Wait", skip: "Skip", hold: "Hold the position", exit: "Exit (market order at the next 1-minute open)",
      cancel: "Cancel the unfilled entry order", play: "Play to the end (stop and target manage the trade; no more checkpoints)" }[kind];
    const pre = kind === "play" ? "play to end" : "";
    open(`<h3>${lab}</h3>
      <div class="row"><span class="lab">Tags (optional)</span>${chips("tags", TAGS.reason, true, [])}</div>
      <div class="row"><span class="lab">Reason</span><input type="text" id="r-text" maxlength="200" placeholder="one line (required)" value="${pre}"></div>
      <div class="actions"><button type="button" id="r-cancel">Cancel</button><button type="button" class="primary" id="r-ok">Record</button></div>`, (card) => {
      chipBind(card, ["tags"]);
      card.querySelector("#r-cancel").addEventListener("click", close);
      card.querySelector("#r-ok").addEventListener("click", () => {
        const t = { kind: kind, tags: chosen(card, "tags"), text: card.querySelector("#r-text").value };
        const ok = guard(() => (kind === "exit" ? engine.exit(t) : kind === "cancel" ? engine.cancel(t)
          : kind === "play" ? engine.autoplay(t) : engine.decide(t)));
        if (ok) close();
      });
      setTimeout(() => { const t = card.querySelector("#r-text"); if (t) t.focus(); }, 50);
    });
  }

  function modifyDialog(keep) {
    keep = keep || {};
    const pos = engine.position || engine.queue.find((q) => q.kind === "entry");
    const cur = { stop: keep.stop ?? pos.stop, target: keep.target ?? pos.target };
    open(`<h3>Modify stop / target <span class="flag">effective from the next 1-minute bar</span></h3>
      <div class="row"><span class="lab">Stop</span><input type="number" step="0.01" id="m-stop" value="${cur.stop ?? ""}"><button type="button" id="mk-stop">Tap chart</button></div>
      <div class="row"><span class="lab">Target</span><input type="number" step="0.01" id="m-target" value="${cur.target ?? ""}"><button type="button" id="mk-target">Tap chart</button></div>
      <div class="row"><span class="lab">Reason tags</span>${chips("tags", TAGS.modify_reason, true, keep.tags || [])}</div>
      <div class="row"><span class="lab">Reason</span><input type="text" id="m-text" maxlength="200" placeholder="one line (required)" value="${(keep.text || "").replace(/"/g, "&quot;")}"></div>
      <div class="actions"><button type="button" id="m-cancel">Cancel</button><button type="button" class="primary" id="m-ok">Modify</button></div>`, (card) => {
      chipBind(card, ["tags"]);
      const read = () => ({ stop: num(card.querySelector("#m-stop").value), target: num(card.querySelector("#m-target").value),
        tags: chosen(card, "tags"), text: card.querySelector("#m-text").value });
      for (const f of ["stop", "target"]) card.querySelector("#mk-" + f).addEventListener("click", () => {
        const st = read(); startPick(f, () => { st[f] = plan[f]; plan = {}; modifyDialog(st); });
      });
      card.querySelector("#m-cancel").addEventListener("click", close);
      card.querySelector("#m-ok").addEventListener("click", () => {
        const r = read(), t = { tags: r.tags, text: r.text };
        if (r.stop !== pos.stop) t.stop = r.stop;
        if (r.target !== pos.target) t.target = r.target;
        const ok = guard(() => engine.modify(t));
        if (ok) close();
      });
    });
  }

  // ------------------------------------------------------------------ export, import, autosave
  const TA = 'style="width:100%;font:11px ui-monospace,Menlo,monospace;background:#131722;color:#d1d4dc;border:1px solid #2a2e39;border-radius:6px;padding:6px;-webkit-user-select:text;user-select:text"';
  function showExport(force) {
    const log = engine.exportLog(), text = JSON.stringify(log);
    open(`<h3>${force ? "Episode finished: save the log" : "Export the log"}</h3>
      <p>${force && engine.status === "unresolved" ? "The open position is recorded as unresolved. " : ""}Downloads are blocked in this viewer. Tap Copy log, then paste the text into a note or into the chat. If Copy is refused, tap the text, select all and copy it by hand.</p>
      <div class="row"><textarea id="x-text" readonly rows="8" ${TA}></textarea></div>
      <div class="actions"><button type="button" id="x-close">Close</button><button type="button" class="primary" id="x-copy">Copy log</button></div>`, (card) => {
      const ta = card.querySelector("#x-text"); ta.value = text;
      ta.addEventListener("focus", () => ta.select());
      const refused = () => { ta.focus(); ta.select(); toast("Copy refused: select all and copy by hand", true); };
      card.querySelector("#x-copy").addEventListener("click", () => {
        try { navigator.clipboard.writeText(text).then(() => toast("log copied (" + log.records.length + " records)"), refused); }
        catch (e) { refused(); }
      });
      card.querySelector("#x-close").addEventListener("click", close);
    });
  }
  function download() { showExport(false); }
  function forceExport() { showExport(true); }
  function pasteDialog(back) {
    open(`<h3>Resume from a pasted log</h3><p>Paste the full log text you copied earlier.</p>
      <div class="row"><textarea id="p-text" rows="8" ${TA}></textarea></div>
      <div class="actions"><button type="button" id="p-cancel">Cancel</button><button type="button" class="primary" id="p-ok">Resume</button></div>`, (card) => {
      card.querySelector("#p-cancel").addEventListener("click", typeof back === "function" ? back : close);
      card.querySelector("#p-ok").addEventListener("click", () => {
        try {
          const log = JSON.parse(card.querySelector("#p-text").value);
          const ep = EPISODES.find((x) => x.id === log.episode);
          if (!ep) throw new Error("This log is for an episode not in this build.");
          const e = R.Engine.fromLog(withTags(ep), log);
          close(); load(ep, e); toast("resumed " + ep.id + " at " + R.fmtTime(e.clock) + " (" + e.records.length + " records)");
        } catch (err) { toast("Import refused: " + err.message, true); }
      });
    });
  }
  function autosave() {
    try { localStorage.setItem("lab5_replay_" + episode.id, JSON.stringify(engine.exportLog())); } catch (e) { /* convenience only */ }
  }
  function importFile(file) {
    const fr = new FileReader();
    fr.onload = () => {
      try {
        const log = JSON.parse(fr.result);
        const ep = EPISODES.find((x) => x.id === log.episode);
        if (!ep) throw new Error("This log is for an episode not in this build.");
        const e = R.Engine.fromLog(withTags(ep), log);
        load(ep, e); toast("resumed " + ep.id + " at " + R.fmtTime(e.clock) + " (" + e.records.length + " records)");
      } catch (err) { toast("Import refused: " + err.message, true); }
    };
    fr.readAsText(file);
  }
  const withTags = (ep) => Object.assign({}, ep, { tags: TAGS });

  function load(ep, e) {
    episode = ep; engine = e || new R.Engine(withTags(ep));
    shown = engine.messages.length; selected = null; plan = {};
    $("#episode").value = ep.id;
    panels.forEach((p) => p.reset());
    renderAll();
  }

  // D1 (owner-approved fix): an official episode with saved progress can only be resumed
  // (from its autosave or a pasted log), never restarted. Practice episodes keep Start fresh.
  function officialResume(ep, saved) {
    let n = null;
    try { n = JSON.parse(saved).records.length; } catch (e) { n = null; }
    if (n === 1) return;
    open(`<h3>Resume ${ep.id}</h3><p>This official episode has saved progress${n ? " (" + n + " records)" : ""}. Start fresh is not available for official episodes.</p>
      <p id="a-msg" class="flag"></p>
      <div class="actions"><button type="button" id="a-paste">Paste a log</button><button type="button" class="primary" id="a-yes">Resume</button></div>`, (card) => {
      card.querySelector("#a-paste").addEventListener("click", () => pasteDialog(() => officialResume(ep, saved)));
      card.querySelector("#a-yes").addEventListener("click", () => {
        try { load(ep, R.Engine.fromLog(withTags(ep), JSON.parse(saved))); close(); }
        catch (e) { card.querySelector("#a-msg").textContent = "The autosave could not be resumed (" + e.message + "). Paste your last exported log instead."; }
      });
    });
  }

  function startEpisode(ep) {
    let saved = null;
    try { saved = localStorage.getItem("lab5_replay_" + ep.id); } catch (e) { saved = null; }
    load(ep);
    if (saved && ep.kind !== "practice") { officialResume(ep, saved); return; }  // D1
    if (saved) {
      try {
        const log = JSON.parse(saved);
        if (log.records.length > 1) {
          open(`<h3>Resume ${ep.id}?</h3><p>An autosaved state exists (${log.records.length} records).</p>
            <div class="actions"><button type="button" id="a-new">Start fresh</button><button type="button" class="primary" id="a-yes">Resume</button></div>`, (card) => {
            card.querySelector("#a-new").addEventListener("click", close);
            card.querySelector("#a-yes").addEventListener("click", () => {
              try { load(ep, R.Engine.fromLog(withTags(ep), log)); } catch (e) { toast("Autosave refused: " + e.message, true); }
              close();
            });
          });
        }
      } catch (e) { /* ignore a bad autosave */ }
    }
  }

  // ------------------------------------------------------------------ wiring
  function init() {
    for (const el of $$(".panel")) panels.push(new Panel(el));
    const sel = $("#episode");
    for (const ep of EPISODES) { const o = document.createElement("option"); o.value = ep.id; o.textContent = "Practice " + ep.id; sel.appendChild(o); }
    sel.addEventListener("change", () => {
      const ep = EPISODES.find((x) => x.id === sel.value);
      if (engine && engine.records.length > 1) {
        sel.value = episode.id;
        open(`<h3>Switch episode?</h3><p>Use Export first if you want to keep this episode's log.</p>
          <div class="actions"><button type="button" id="s-no">Stay</button><button type="button" class="primary" id="s-yes">Switch</button></div>`, (card) => {
          card.querySelector("#s-no").addEventListener("click", close);
          card.querySelector("#s-yes").addEventListener("click", () => { close(); startEpisode(ep); });
        });
        return;
      }
      startEpisode(ep);
    });
    $$("#tools [data-mode]").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
    $("#btn-snap").addEventListener("click", () => { snap = !snap; $("#btn-snap").classList.toggle("on", snap); });
    $("#btn-undo").addEventListener("click", () => guard(() => engine.undo()));
    $("#btn-redo").addEventListener("click", () => guard(() => engine.redo()));
    $("#btn-del").addEventListener("click", () => { if (selected) guard(() => { engine.drawDelete(selected); selected = null; }); });
    $("#btn-long").addEventListener("click", () => ticket("enter", 1, { reenter: lastDir() !== null }));
    $("#btn-short").addEventListener("click", () => ticket("enter", -1, { reenter: lastDir() !== null }));
    $("#btn-add").addEventListener("click", () => ticket("add", engine.position.dir));
    $("#btn-exit").addEventListener("click", () => reasonDialog("exit"));
    $("#btn-wait").addEventListener("click", () => reasonDialog("wait"));
    $("#btn-skip").addEventListener("click", () => reasonDialog("skip"));
    $("#btn-hold").addEventListener("click", () => reasonDialog("hold"));
    $("#btn-modify").addEventListener("click", () => modifyDialog());
    $("#btn-cancel-order").addEventListener("click", () => reasonDialog("cancel"));
    $("#btn-play").addEventListener("click", () => reasonDialog("play"));
    $$(".adv").forEach((b) => b.addEventListener("click", () => guard(() => {
      const r = engine.advance(b.dataset.adv);
      if (r.halted !== "step") toast("halted: " + r.halted);
    })));
    $("#btn-export").addEventListener("click", download);
    $("#btn-paste").addEventListener("click", pasteDialog);
    $("#file-import").addEventListener("change", (e) => { if (e.target.files[0]) importFile(e.target.files[0]); e.target.value = ""; });
    $("#btn-log").addEventListener("click", () => { $("#drawer").hidden = !$("#drawer").hidden; });
    $("#btn-close-log").addEventListener("click", () => { $("#drawer").hidden = true; });
    window.addEventListener("resize", () => requestAnimationFrame(renderAll));
    document.addEventListener("gesturestart", (e) => e.preventDefault());
    startEpisode(EPISODES[0]);
  }
  function lastDir() {
    const f = engine.records.filter((r) => r.action === "fill" && r.params.kind === "entry");
    return f.length ? f[f.length - 1].params.dir : null;
  }

  window.LAB5_UI = { get engine() { return engine; }, panels, renderAll };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
