/* Lab 5 replay engine (tool R1). Pure JavaScript, no DOM: the browser UI and the Node tests use the
   same code. Rules: docs/lab5_replay_protocol.md section 7.
   - The clock is a minute ordinal; a bar is visible only once its end <= clock.
   - Fills are simulated on 1-minute bars: market orders at the next 1-minute open, stops are
     stop-market and targets limits, a bar opening beyond a level fills at its open, both touched in
     one bar = stop first (ambiguous_bar), the entry bar counts, modifications apply from the next
     1-minute bar.
   - At-price entries (owner request, Q82): a pending buy/sell limit or stop at a chosen price waits in the
     queue until a 1-minute bar trades through it. A bar opening beyond the price fills at its open (then
     the bar counts as for a market fill); a fill inside the bar is at the price, and on that bar the stop
     counts and the target does not (conservative). Unfilled orders can be cancelled.
   - Play to end (Q82): the owner may let the episode run to its end; each checkpoint reached is then
     recorded as auto_checkpoint (no decision by the owner) and the position is managed only by its stop
     and target.
   - Advancing halts at the requested step, the next required checkpoint, a stop or target fill
     (at the close of the 5m bar holding it) or the session close. A pending checkpoint blocks it.
   - Every action is appended to a hash-chained log before any later bar is revealed. No profit,
     loss or aggregate is computed or shown anywhere. */
(function (root) {
  "use strict";

  // ------------------------------------------------------------------ SHA-256 (sync, UTF-8)
  const K = new Uint32Array([
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2]);

  function utf8(str) {
    if (typeof TextEncoder !== "undefined") return new TextEncoder().encode(str);
    return Buffer.from(str, "utf8");
  }

  function sha256(str) {
    const msg = utf8(str);
    const len = msg.length;
    const total = ((len + 9 + 63) >> 6) << 6;
    const buf = new Uint8Array(total);
    buf.set(msg);
    buf[len] = 0x80;
    const bits = len * 8;
    const view = new DataView(buf.buffer);
    view.setUint32(total - 4, bits >>> 0);
    view.setUint32(total - 8, Math.floor(bits / 0x100000000));
    const H = new Uint32Array([0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
      0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]);
    const W = new Uint32Array(64);
    for (let off = 0; off < total; off += 64) {
      for (let i = 0; i < 16; i++) W[i] = view.getUint32(off + 4 * i);
      for (let i = 16; i < 64; i++) {
        const a = W[i - 15], b = W[i - 2];
        const s0 = ((a >>> 7) | (a << 25)) ^ ((a >>> 18) | (a << 14)) ^ (a >>> 3);
        const s1 = ((b >>> 17) | (b << 15)) ^ ((b >>> 19) | (b << 13)) ^ (b >>> 10);
        W[i] = (W[i - 16] + s0 + W[i - 7] + s1) >>> 0;
      }
      let [a, b, c, d, e, f, g, h] = H;
      for (let i = 0; i < 64; i++) {
        const S1 = ((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7));
        const ch = (e & f) ^ (~e & g);
        const t1 = (h + S1 + ch + K[i] + W[i]) >>> 0;
        const S0 = ((a >>> 2) | (a << 30)) ^ ((a >>> 13) | (a << 19)) ^ ((a >>> 22) | (a << 10));
        const mj = (a & b) ^ (a & c) ^ (b & c);
        const t2 = (S0 + mj) >>> 0;
        h = g; g = f; f = e; e = (d + t1) >>> 0; d = c; c = b; b = a; a = (t1 + t2) >>> 0;
      }
      H[0] = (H[0] + a) >>> 0; H[1] = (H[1] + b) >>> 0; H[2] = (H[2] + c) >>> 0; H[3] = (H[3] + d) >>> 0;
      H[4] = (H[4] + e) >>> 0; H[5] = (H[5] + f) >>> 0; H[6] = (H[6] + g) >>> 0; H[7] = (H[7] + h) >>> 0;
    }
    return Array.from(H, (x) => x.toString(16).padStart(8, "0")).join("");
  }

  // Canonical JSON: keys sorted, no spaces (scripts/lab5_replay_verify.py reproduces it).
  function canon(x) {
    if (x === null || typeof x !== "object") return JSON.stringify(x === undefined ? null : x);
    if (Array.isArray(x)) return "[" + x.map(canon).join(",") + "]";
    return "{" + Object.keys(x).sort().filter((k) => x[k] !== undefined)
      .map((k) => JSON.stringify(k) + ":" + canon(x[k])).join(",") + "}";
  }

  const GENESIS = "0".repeat(64);
  function chainHash(prev, content) { return sha256(prev + canon(content)); }

  function verifyChain(records) {
    let prev = GENESIS;
    for (let i = 0; i < records.length; i++) {
      const r = records[i];
      const { hash, prev: p, ...content } = r;
      if (r.seq !== i) return { ok: false, at: i, why: "sequence" };
      if (p !== prev) return { ok: false, at: i, why: "previous hash" };
      if (chainHash(prev, content) !== hash) return { ok: false, at: i, why: "content hash" };
      prev = hash;
    }
    return { ok: true, head: prev, n: records.length };
  }

  // ------------------------------------------------------------------ time
  const DAY = 1440, OFFSET = 64;            // session numbers run from about -31 to 3
  const G = (s, m) => (s + OFFSET) * DAY + m;
  const sessOf = (g) => Math.floor(g / DAY) - OFFSET;
  const minOf = (g) => g - (sessOf(g) + OFFSET) * DAY;
  function fmtTime(g) {
    const s = sessOf(g), m = minOf(g);
    const hh = String(Math.floor(m / 60)).padStart(2, "0"), mm = String(m % 60).padStart(2, "0");
    return (s > 0 ? "D" + s : "D" + s) + " " + hh + ":" + mm;
  }
  const px = (p) => (Math.round(p * 100) / 100).toFixed(2);

  const ACTIONS_USER = new Set(["start", "decide", "enter", "add", "exit", "modify", "advance",
    "draw_create", "draw_edit", "draw_delete", "undo", "redo", "marker", "note", "cancel", "autoplay"]);

  function prepare(ep) {
    const bars = {};
    for (const tf of Object.keys(ep.bars)) {
      const b = ep.bars[tf];
      const n = b.s.length;
      const out = { gs: new Array(n), ge: new Array(n), o: b.o, h: b.h, l: b.l, c: b.c, s: b.s };
      for (let i = 0; i < n; i++) { out.gs[i] = G(b.s[i], b.t[i]); out.ge[i] = G(b.s[i], b.e[i]); }
      bars[tf] = out;
    }
    const m = ep.m1, n1 = m.s.length;
    const m1 = { gs: new Array(n1), o: m.o, h: m.h, l: m.l, c: m.c };
    for (let i = 0; i < n1; i++) m1.gs[i] = G(m.s[i], m.t[i]);
    const epiSessions = ep.sessions.filter((x) => x.n > 0);
    const checkpoints = [];
    for (const s of epiSessions) {
      const list = [["first_bar", s.open + 5], ["10:00", 600], ["14:00", 840], ["last_bar", s.close]];
      const seen = new Set();
      for (const [name, t] of list) {
        if (t < s.open + 5 || t > s.close || seen.has(t)) continue;
        seen.add(t);
        checkpoints.push({ id: "S" + s.n + "-" + name, g: G(s.n, t), session: s.n, name: name,
          last: name === "last_bar" });
      }
    }
    checkpoints.sort((a, b) => a.g - b.g);
    return { bars, m1, epiSessions, checkpoints,
      start: G(epiSessions[0].n, epiSessions[0].open),
      end: G(epiSessions[epiSessions.length - 1].n, epiSessions[epiSessions.length - 1].close),
      closes: epiSessions.map((s) => G(s.n, s.close)) };
  }

  // ------------------------------------------------------------------ engine
  class Engine {
    constructor(episode, opts) {
      opts = opts || {};
      this.ep = episode;
      this.P = prepare(episode);
      this.wall = opts.wall || (() => new Date().toISOString());
      this.records = [];
      this.clock = this.P.start;
      this.decided = new Set();
      this.position = null;            // {dir, qty, avg, stop, target, noStop, intent}
      this.queue = [];                 // market orders waiting for the next 1-minute open
      this.drawings = {};
      this.undoStack = [];
      this.redoStack = [];
      this.nextId = 1;
      this.ended = false;
      this.messages = [];
      this.status = null;              // "unresolved" | "flat" at the end
      this._wallNow = null;
      this.log("start", { episode: episode.id, kind: episode.kind, schema: episode.schema });
    }

    // ---------------- records
    snapshot() {
      return { position: this.position ? { ...this.position } : null,
        queue: this.queue.map((q) => ({ ...q })), ended: this.ended };
    }
    log(action, params, wall) {
      const prev = this.records.length ? this.records[this.records.length - 1].hash : GENESIS;
      const content = { seq: this.records.length, clock: this.clock, clock_label: fmtTime(this.clock),
        wall: wall || this._wallNow || this.wall(), action: action, params: params || {},
        snapshot: this.snapshot() };
      const rec = { ...content, prev: prev, hash: chainHash(prev, content) };
      this.records.push(rec);
      return rec;
    }
    say(text) { this.messages.push(fmtTime(this.clock) + "  " + text); }
    _user(wall, fn) {               // wrap a user action so its system records share its wall time
      this._wallNow = wall || this.wall();
      try { return fn(); } finally { this._wallNow = null; }
    }

    // ---------------- views
    visible(tf) {
      const b = this.P.bars[tf];
      let n = 0;
      while (n < b.ge.length && b.ge[n] <= this.clock) n++;
      return { gs: b.gs.slice(0, n), ge: b.ge.slice(0, n), o: b.o.slice(0, n), h: b.h.slice(0, n),
        l: b.l.slice(0, n), c: b.c.slice(0, n), s: b.s.slice(0, n) };
    }
    lastClose() {
      const b = this.visible("5m");
      return b.c.length ? b.c[b.c.length - 1] : null;
    }
    pendingCheckpoint() {
      for (const cp of this.P.checkpoints) if (cp.g <= this.clock && !this.decided.has(cp.id)) return cp;
      return null;
    }
    nextCheckpoint() {
      for (const cp of this.P.checkpoints) if (cp.g > this.clock) return cp;
      return null;
    }
    state() {
      return { clock: this.clock, clock_label: fmtTime(this.clock), position: this.position ? { ...this.position } : null,
        queue: this.queue.map((q) => ({ ...q })), drawings: JSON.parse(JSON.stringify(this.drawings)),
        decided: Array.from(this.decided).sort(), ended: this.ended, status: this.status,
        pending: (this.pendingCheckpoint() || {}).id || null, head: this.records[this.records.length - 1].hash,
        n: this.records.length, messages: this.messages.slice() };
    }

    // ---------------- decisions and orders
    _refuseIfEnded() { if (this.ended) throw new Error("The episode has ended."); }
    decide(d, wall) {
      return this._user(wall, () => {
        this._refuseIfEnded();
        const cp = this.pendingCheckpoint();
        if (!d || !["wait", "skip", "hold"].includes(d.kind)) throw new Error("A decision is wait, skip or hold.");
        if (!d.text || !String(d.text).trim()) throw new Error("A decision needs a one-line reason.");
        if (d.kind === "hold" && !this.position) throw new Error("Hold needs an open position.");
        const rec = this.log("decide", { checkpoint: cp ? cp.id : null, kind: d.kind, tags: d.tags || [], text: d.text });
        if (cp) this._clear(cp);
        return rec;
      });
    }
    _clear(cp) {
      this.decided.add(cp.id);
      if (cp.g === this.P.end && cp.last) this._end();
    }
    _validateEntry(t, isAdd) {
      const T = (this.ep.tags || {});
      const need = ["intent", "entryType", "context", "confidence", "text"];
      for (const k of need) if (t[k] === undefined || t[k] === null || t[k] === "") throw new Error("Entry needs " + k + ".");
      if (!t.reasons || !t.reasons.length) throw new Error("Entry needs at least one reason tag.");
      if (!String(t.text).trim()) throw new Error("Entry needs one line of reasoning.");
      if (![1, 2, 3, 4, 5].includes(Number(t.confidence))) throw new Error("Confidence is 1 to 5.");
      if (T.intent && !T.intent.includes(t.intent)) throw new Error("Unknown intent tag.");
      if (T.entry_type && !T.entry_type.includes(t.entryType)) throw new Error("Unknown entry-type tag.");
      if (T.context && !T.context.includes(t.context)) throw new Error("Unknown context tag.");
      if (T.reason) for (const r of t.reasons) if (!T.reason.includes(r)) throw new Error("Unknown reason tag " + r + ".");
      if (!isAdd && (t.stop === undefined || t.stop === null) && !t.noStop) throw new Error("Set a stop, or tick 'no stop'.");
    }
    enter(t, wall) {
      return this._user(wall, () => {
        this._refuseIfEnded();
        if (t.dir !== 1 && t.dir !== -1) throw new Error("Direction is long (1) or short (-1).");
        if (this.position || this.queue.some((q) => q.kind !== "exit")) throw new Error("Already in a position; use add.");
        this._validateEntry(t, false);
        if (t.stop !== undefined && t.stop !== null && t.target !== undefined && t.target !== null) {
          if (t.dir === 1 && !(t.stop < t.target)) throw new Error("A long's stop must be below its target.");
          if (t.dir === -1 && !(t.stop > t.target)) throw new Error("A short's stop must be above its target.");
        }
        const lim = t.order === "limit" || t.order === "stop" ? this._atPrice(t) : null;
        const cp = this.pendingCheckpoint();
        const p = { dir: t.dir, qty: t.qty || 1, intent: t.intent, entryType: t.entryType, context: t.context,
          reasons: t.reasons, confidence: Number(t.confidence), text: t.text,
          stop: t.stop === undefined ? null : t.stop, target: t.target === undefined ? null : t.target,
          noStop: !!t.noStop && (t.stop === undefined || t.stop === null), plannedEntry: t.plannedEntry ?? null,
          reenter: !!t.reenter, checkpoint: cp ? cp.id : null };
        if (lim) { p.order = lim.order; p.entry = lim.entry; p.reference_close = lim.ref; }   // market orders keep the old record
        const rec = this.log(t.reenter ? "enter" : "enter", p);
        const q = { kind: "entry", dir: p.dir, qty: p.qty, stop: p.stop, target: p.target, noStop: p.noStop,
          intent: p.intent, at: this.clock, seq: rec.seq };
        if (lim) { q.order = lim.order; q.entry = lim.entry; }
        this.queue.push(q);
        this.say((p.dir === 1 ? "buy" : "sell short") + (lim ? " " + lim.order + " order at " + px(lim.entry)
          + " placed; fills when a 1-minute bar trades through it" : " market order placed; fills at the next 1-minute open")
          + (p.noStop ? " (NO STOP, flagged)" : ""));
        if (cp) this._clear(cp);
        return rec;
      });
    }
    _atPrice(t, placed) {           // order type follows the side of the price against the last close
      const e = Number(t.entry), ref = this.lastClose();
      if (!isFinite(e) || e <= 0) throw new Error("An at-price order needs an entry price.");
      if (ref === null) throw new Error("No bar is visible yet.");
      if (!placed && e === ref) throw new Error("The entry price equals the last close; use a market order.");
      const below = e < ref;
      const order = (t.dir === 1) === below ? "limit" : "stop";
      if (!placed && t.order !== order) throw new Error("At " + px(e) + " against the last close " + px(ref) + " this is a "
        + (t.dir === 1 ? "buy " : "sell ") + order + ", not a " + t.order + ".");
      const S = t.stop, T = t.target, has = (x) => x !== undefined && x !== null;
      if (t.dir === 1 && has(S) && !(S < e)) throw new Error("A long's stop must be below its entry price.");
      if (t.dir === 1 && has(T) && !(T > e)) throw new Error("A long's target must be above its entry price.");
      if (t.dir === -1 && has(S) && !(S > e)) throw new Error("A short's stop must be above its entry price.");
      if (t.dir === -1 && has(T) && !(T < e)) throw new Error("A short's target must be below its entry price.");
      return { order: order, entry: e, ref: ref };
    }
    cancel(t, wall) {               // cancel the unfilled entry order
      return this._user(wall, () => {
        this._refuseIfEnded();
        const q = this.queue.find((x) => x.kind === "entry");
        if (!q) throw new Error("No unfilled entry order to cancel.");
        if (!t || !t.text || !String(t.text).trim()) throw new Error("A cancellation needs a one-line reason.");
        const rec = this.log("cancel", { order_seq: q.seq, text: t.text });
        this.queue = this.queue.filter((x) => x !== q);
        this.say("entry order cancelled");
        return rec;
      });
    }
    autoplay(t, wall) {             // play to the end: checkpoints are passed without the owner's decision
      return this._user(wall, () => {
        this._refuseIfEnded();
        if (!t || !t.text || !String(t.text).trim()) throw new Error("Play to end needs a one-line reason.");
        const rec = this.log("autoplay", { text: t.text });
        while (!this.ended) {
          const cp = this.pendingCheckpoint();
          if (cp) { this.log("auto_checkpoint", { checkpoint: cp.id }); this._clear(cp); continue; }
          const before = this.clock;
          this._reveal("1h");
          if (this.clock === before && !this.pendingCheckpoint()) throw new Error("Play to end made no progress.");
        }
        return rec;
      });
    }
    add(t, wall) {
      return this._user(wall, () => {
        this._refuseIfEnded();
        if (!this.position) throw new Error("No open position to add to.");
        this._validateEntry(t, true);
        const cp = this.pendingCheckpoint();
        const p = { dir: this.position.dir, qty: t.qty || 1, intent: t.intent, entryType: t.entryType, context: t.context,
          reasons: t.reasons, confidence: Number(t.confidence), text: t.text, checkpoint: cp ? cp.id : null };
        const rec = this.log("add", p);
        this.queue.push({ kind: "add", dir: p.dir, qty: p.qty, at: this.clock, seq: rec.seq });
        this.say("add order placed; fills at the next 1-minute open");
        if (cp) this._clear(cp);
        return rec;
      });
    }
    exit(t, wall) {
      return this._user(wall, () => {
        this._refuseIfEnded();
        if (!this.position && !this.queue.length) throw new Error("No position to exit.");
        if (!t || !t.text || !String(t.text).trim()) throw new Error("An exit needs a one-line reason.");
        const cp = this.pendingCheckpoint();
        const rec = this.log("exit", { tags: t.tags || [], text: t.text, checkpoint: cp ? cp.id : null });
        this.queue.push({ kind: "exit", at: this.clock, seq: rec.seq });
        this.say("exit market order placed; fills at the next 1-minute open");
        if (cp) this._clear(cp);
        return rec;
      });
    }
    modify(t, wall) {
      return this._user(wall, () => {
        this._refuseIfEnded();
        const pos = this.position || this.queue.find((q) => q.kind === "entry");
        if (!pos) throw new Error("No position or entry order to modify.");
        if (!t || !t.tags || !t.tags.length || !t.text || !String(t.text).trim())
          throw new Error("A modification needs a reason tag and one line of text.");
        const ch = {};
        if ("stop" in t) ch.stop = t.stop;
        if ("target" in t) ch.target = t.target;
        if (!Object.keys(ch).length) throw new Error("Nothing to modify.");
        if (pos.order) this._atPrice({ dir: pos.dir, order: pos.order, entry: pos.entry,   // a pending at-price order
          stop: "stop" in ch ? ch.stop : pos.stop, target: "target" in ch ? ch.target : pos.target }, true);
        const rec = this.log("modify", { ...ch, tags: t.tags, text: t.text, effective: "next 1-minute bar" });
        Object.assign(pos, ch);
        if ("stop" in ch && ch.stop !== null) pos.noStop = false;
        this.say("order modified (" + Object.keys(ch).join(", ") + "); effective from the next 1-minute bar");
        return rec;
      });
    }
    marker(t, wall) {               // a planned entry / stop / target marker placed by tap
      return this._user(wall, () => this.log("marker", { kind: t.kind, price: t.price, g: t.g ?? this.clock }));
    }
    note(text, wall) { return this._user(wall, () => this.log("note", { text: String(text) })); }

    // ---------------- drawings (time and price; shown on every panel)
    _applyDraw(op) {
      if (op.type === "create") this.drawings[op.id] = { id: op.id, kind: op.kind, points: op.points, tf: op.tf, deleted: false };
      else if (op.type === "edit") this.drawings[op.id].points = op.after;
      else if (op.type === "delete") this.drawings[op.id].deleted = true;
    }
    _revertDraw(op) {
      if (op.type === "create") this.drawings[op.id].deleted = true;
      else if (op.type === "edit") this.drawings[op.id].points = op.before;
      else if (op.type === "delete") this.drawings[op.id].deleted = false;
    }
    _checkPoints(kind, pts) {
      const n = { hline: 1, zone: 2, trend: 2 }[kind];
      if (!n) throw new Error("Drawing kinds: hline, zone, trend.");
      if (!Array.isArray(pts) || pts.length !== n) throw new Error(kind + " needs " + n + " point(s).");
      for (const p of pts) {
        if (typeof p.p !== "number" || typeof p.g !== "number") throw new Error("A point has g (time) and p (price).");
        if (p.g > this.clock) throw new Error("A point cannot be later than the replay clock.");
      }
    }
    drawCreate(kind, points, tf, wall) {
      return this._user(wall, () => {
        this._checkPoints(kind, points);
        const id = "d" + this.nextId++;
        const op = { type: "create", id: id, kind: kind, points: points, tf: tf || null };
        const rec = this.log("draw_create", { id: id, kind: kind, points: points, tf: tf || null });
        this._applyDraw(op); op.seq = rec.seq; this.undoStack.push(op); this.redoStack = [];
        return id;
      });
    }
    drawEdit(id, points, wall) {
      return this._user(wall, () => {
        const d = this.drawings[id];
        if (!d || d.deleted) throw new Error("No such drawing.");
        this._checkPoints(d.kind, points);
        const op = { type: "edit", id: id, before: d.points, after: points };
        const rec = this.log("draw_edit", { id: id, before: d.points, after: points });
        this._applyDraw(op); op.seq = rec.seq; this.undoStack.push(op); this.redoStack = [];
        return rec;
      });
    }
    drawDelete(id, wall) {
      return this._user(wall, () => {
        const d = this.drawings[id];
        if (!d || d.deleted) throw new Error("No such drawing.");
        const op = { type: "delete", id: id };
        const rec = this.log("draw_delete", { id: id });
        this._applyDraw(op); op.seq = rec.seq; this.undoStack.push(op); this.redoStack = [];
        return rec;
      });
    }
    undo(wall) {
      return this._user(wall, () => {
        const op = this.undoStack.pop();
        if (!op) throw new Error("Nothing to undo.");
        const rec = this.log("undo", { target_seq: op.seq, id: op.id, type: op.type });
        this._revertDraw(op); this.redoStack.push(op);
        return rec;
      });
    }
    redo(wall) {
      return this._user(wall, () => {
        const op = this.redoStack.pop();
        if (!op) throw new Error("Nothing to redo.");
        const rec = this.log("redo", { target_seq: op.seq, id: op.id, type: op.type });
        this._applyDraw(op); this.undoStack.push(op);
        return rec;
      });
    }

    // ---------------- advancing and the 1-minute simulation
    advance(tf, wall) {
      return this._user(wall, () => {
        this._refuseIfEnded();
        const cp = this.pendingCheckpoint();
        if (cp) throw new Error("Checkpoint " + cp.id + " needs a decision (wait, skip or an action) first.");
        const b = this.P.bars[tf];
        if (!b || !["5m", "15m", "1h"].includes(tf)) throw new Error("Advance by 5m, 15m or 1h.");
        return this._reveal(tf, true);
      });
    }
    _reveal(tf, logAdvance) {
      const b = this.P.bars[tf];
      let target = null;
      for (let i = 0; i < b.ge.length; i++) if (b.ge[i] > this.clock && b.s[i] > 0) { target = b.ge[i]; break; }
      if (target === null) throw new Error("No later bar in this episode.");
      let stop = target, why = "step";
      const ncp = this.nextCheckpoint();
      if (ncp && ncp.g < stop) { stop = ncp.g; why = "checkpoint " + ncp.id; }
      for (const c of this.P.closes) if (c > this.clock && c < stop) { stop = c; why = "session close"; break; }
      if (logAdvance) this.log("advance", { tf: tf, from: this.clock, requested: target });
      const m = this.P.m1, b5 = this.P.bars["5m"];
      let j = 0;
      while (j < m.gs.length && m.gs[j] < this.clock) j++;
      for (; j < m.gs.length && m.gs[j] + 1 <= stop; j++) {
        const hit = this._minute(j);
        if (hit) {
          for (let k = 0; k < b5.gs.length; k++) {
            if (b5.gs[k] <= m.gs[j] && m.gs[j] < b5.ge[k]) {
              if (b5.ge[k] < stop) { stop = b5.ge[k]; why = hit; }
              break;
            }
          }
        }
      }
      const from = this.clock;
      this.clock = stop;
      const at = this.pendingCheckpoint();
      this.log("reveal", { from: from, to: stop, halted: why, checkpoint: at ? at.id : null });
      return { halted: why, clock: stop, checkpoint: at ? at.id : null };
    }

    _fill(kind, price, extra) {
      this.log("fill", { kind: kind, price: price, ...(extra || {}) });
    }

    _minute(j) {
      const m = this.P.m1, g = m.gs[j], o = m.o[j], h = m.h[j], l = m.l[j];
      let enteredNow = false, halt = null;
      // market orders queued at or before this minute fill at its open
      const touch = (q) => {        // an at-price entry: null (not reached), "open" (gap) or "bar"
        const lo = (q.dir === 1) === (q.order === "limit");     // fills when the price falls to it
        if (lo ? o <= q.entry : o >= q.entry) return "open";
        if (lo ? l <= q.entry : h >= q.entry) return "bar";
        return null;
      };
      const how = new Map();
      for (const q of this.queue) if (q.at <= g && q.order) how.set(q, touch(q));
      const ready = this.queue.filter((q) => q.at <= g && (!q.order || how.get(q)));
      this.queue = this.queue.filter((q) => !ready.includes(q));
      const saveClock = this.clock;
      this.clock = g;
      let inBar = false;
      for (const q of ready) {
        if (q.kind === "entry" && q.order) {
          const gap = how.get(q) === "open", f = gap ? o : q.entry;
          this.position = { dir: q.dir, qty: q.qty, avg: f, stop: q.stop, target: q.target, noStop: q.noStop, intent: q.intent };
          enteredNow = true; inBar = !gap; halt = "entry fill";
          this._fill("entry", f, { dir: q.dir, qty: q.qty, order_seq: q.seq, order: q.order, gap: gap });
          this.say((q.dir === 1 ? "buy " : "sell ") + q.order + " filled at " + px(f) + (gap ? " (gap through the price)" : ""));
        } else if (q.kind === "entry") {
          this.position = { dir: q.dir, qty: q.qty, avg: o, stop: q.stop, target: q.target, noStop: q.noStop, intent: q.intent };
          enteredNow = true;
          this._fill("entry", o, { dir: q.dir, qty: q.qty, order_seq: q.seq });
          this.say((q.dir === 1 ? "buy" : "sell short") + " filled at " + px(o));
        } else if (q.kind === "add" && this.position) {
          const p = this.position, nq = p.qty + q.qty;
          p.avg = (p.avg * p.qty + o * q.qty) / nq; p.qty = nq;
          this._fill("add", o, { qty: q.qty, order_seq: q.seq });
          this.say("add filled at " + px(o));
        } else if (q.kind === "exit" && this.position) {
          this._fill("exit", o, { qty: this.position.qty, order_seq: q.seq });
          this.say("exit filled at " + px(o));
          this.position = null;
        }
      }
      const p = this.position;
      if (p) {
        const long = p.dir === 1;
        const sOpen = !inBar && p.stop !== null && (long ? o <= p.stop : o >= p.stop);
        const tOpen = !inBar && p.target !== null && (long ? o >= p.target : o <= p.target);
        if (sOpen || tOpen) {
          const kind = sOpen ? "stop" : "target";
          this._fill(kind, o, { gap: true, ambiguous_bar: false, qty: p.qty });
          this.say("gap through " + kind + ": filled at the open " + px(o));
          this.position = null; halt = kind + " fill";
        } else {
          const sT = p.stop !== null && (long ? l <= p.stop : h >= p.stop);
          const tT = !inBar && p.target !== null && (long ? h >= p.target : l <= p.target);   // Q82: no target on an in-bar fill
          if (sT) {
            this._fill("stop", p.stop, { gap: false, ambiguous_bar: tT, qty: p.qty, entry_bar: enteredNow });
            this.say("stop filled at " + px(p.stop) + (tT ? " (stop and target in one bar: stop taken first, flagged)" : ""));
            this.position = null; halt = "stop fill";
          } else if (tT) {
            this._fill("target", p.target, { gap: false, ambiguous_bar: false, qty: p.qty, entry_bar: enteredNow });
            this.say("target filled at " + px(p.target));
            this.position = null; halt = "target fill";
          }
        }
      }
      this.clock = saveClock;
      return halt;
    }

    _end() {
      this.ended = true;
      this.status = this.position ? "unresolved" : "flat";
      const pendingExit = this.queue.some((q) => q.kind === "exit");
      const params = { status: this.status, position: this.position ? { ...this.position } : null,
        exit_order_unfilled: pendingExit };
      if (this.queue.some((q) => q.kind === "entry" && q.order)) params.entry_order_unfilled = true;
      this.log("episode_end", params);
      this.say(this.status === "unresolved" ? "episode ended with an open position: recorded as unresolved"
        : "episode ended");
    }

    // ---------------- export / import
    exportLog() {
      return { schema: "lab5-replay-log-1", episode: this.ep.id, kind: this.ep.kind,
        head: this.records[this.records.length - 1].hash, records: this.records };
    }

    static fromLog(episode, log) {
      const v = verifyChain(log.records);
      if (!v.ok) throw new Error("The log's hash chain is broken at record " + v.at + " (" + v.why + ").");
      if (log.episode !== episode.id) throw new Error("This log belongs to another episode.");
      const first = log.records[0];
      const e = new Engine(episode, { wall: () => first.wall });
      for (const r of log.records.slice(1)) {
        if (!ACTIONS_USER.has(r.action) || r.action === "start") continue;
        const a = r.params, w = r.wall;
        if (r.action === "decide") e.decide({ kind: a.kind, tags: a.tags, text: a.text }, w);
        else if (r.action === "enter") e.enter({ ...a }, w);
        else if (r.action === "add") e.add({ ...a }, w);
        else if (r.action === "exit") e.exit({ tags: a.tags, text: a.text }, w);
        else if (r.action === "modify") {
          const t = { tags: a.tags, text: a.text };
          if ("stop" in a) t.stop = a.stop;
          if ("target" in a) t.target = a.target;
          e.modify(t, w);
        } else if (r.action === "advance") e.advance(a.tf, w);
        else if (r.action === "draw_create") e.drawCreate(a.kind, a.points, a.tf, w);
        else if (r.action === "draw_edit") e.drawEdit(a.id, a.after, w);
        else if (r.action === "draw_delete") e.drawDelete(a.id, w);
        else if (r.action === "undo") e.undo(w);
        else if (r.action === "redo") e.redo(w);
        else if (r.action === "marker") e.marker({ kind: a.kind, price: a.price, g: a.g }, w);
        else if (r.action === "note") e.note(a.text, w);
        else if (r.action === "cancel") e.cancel({ text: a.text }, w);
        else if (r.action === "autoplay") e.autoplay({ text: a.text }, w);
      }
      const head = e.records[e.records.length - 1].hash;
      if (e.records.length !== log.records.length || head !== log.head)
        throw new Error("Replaying the log did not reproduce it exactly; refused.");
      return e;
    }
  }

  const api = { Engine, sha256, canon, verifyChain, chainHash, GENESIS, G, sessOf, minOf, fmtTime, prepare };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.ReplayEngine = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
