"""HCR: Higher-timeframe Correction Recovery, intraday (HCR_STRATEGY_SPEC.md incl. §13; frozen terms in hcr_contract.json).
SPY and QQQ, bullish and bearish (exact price mirror), flat by the close.

Long form (the bearish case is the same code on the price-mirrored instrument):
  R0  daily context at the prior close = HTC-A's frozen daily definitions (htc.context / htc.fractals, imported read-only)
      on 30m bars built from the 1m data: D1 (PL > PL0, H > SH_prev), C1 (H - L_d >= 1.0 ATR_d, L_d = lowest 30m low after
      H's 30m bar through the prior close), C2 (no daily close below PL since H's session), C3 (1 <= s - session(H) <= 20).
  R1  intraday correction: P = session high, Lc = lowest low after P's bar; genuine when P - Lc >= 0.40 ATR_d; K = latest
      confirmed 15m 1/1 swing high whose 15m bar starts after P's 5m bar, with K < P.
  R2  trigger: the first completed 5m bar closing above K while the correction is genuine; one per correction (re-armed
      only by a new session high).
  R3  window: trigger bar end 10:00-15:00 (early close: to 12:30).
  Qualification at the DECISION (trigger close; reference price ref = close + 0.02), never at the fill (§13.3):
  R4  stop = Lc - 0.05 ATR_d; planned risk Rp = ref - stop >= 0.15 ATR_d (position size is fixed by Rp)
  R5  T1 = nearest significant level above ref and <= P (P, ORH/ORL once known, PDH, PDL, daily H); T1 - ref >= 1.0 Rp
  R6  T1 - ref <= reach = ATR_d * sqrt(minutes from decision to time exit / 390)
  T2  next significant level above T1, used only if T2 - ref <= reach; otherwise the whole position exits at T1.
Execution: market order at the next 1m open + 0.02, always executed (no cancellation after the decision).
Management: 50% at T1 (100% if no T2), runner at T2; structural stop; after T1 the runner's stop moves only to a confirmed
15m higher low (formed after entry; later 15m close above the highest high since entry) - 0.05 ATR_d, never down; time
exit at the open of the minute 5 minutes before the close."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(ASPS / "fbr"))
sys.path.insert(0, str(ASPS / "htc"))
import fbr  # noqa: E402  (frozen; read-only: instrument construction, mirror, minute reader)
import htc  # noqa: E402  (frozen; read-only: daily context and fractals)

B = fbr.B
NS_MIN = fbr.NS_MIN
SYMS = ("SPY", "QQQ")
REF = ASPS / "dev/data/cache/lab5_ref"

P = dict(depth_d_atr=1.0, age=(1, 20), intraday_depth_atr=0.40, stop_buf_atr=0.05, risk_min_atr=0.15, room_min_R=1.0,
         t1_frac=0.5, win_first_end_min=30, win_last_end_min=330, win_last_end_min_early=180, or_min=30,
         time_exit_before_close_min=5, warmup_sessions=60, entry_slip=0.02, exit_slip=0.02, trade_through=0.01,
         cost_stress=0.04, cost_base=0.02)


# ===================================================================== data
def minutes(sym, years):
    """SPY/QQQ 1m bars: 2016-2021 via the frozen FBR reader, 2022-2024 from lab5_ref. Never 2025 or later."""
    if sym not in SYMS or any(y < 2016 or y > 2024 for y in years):
        raise PermissionError("HCR data: SPY/QQQ 2016-2024 only (holdout sealed)")
    parts = []
    dev = [y for y in years if y <= 2021]
    if dev:
        parts.append(fbr.read_minutes(sym, years=dev))
    for y in (y for y in years if y >= 2022):
        x = pd.read_parquet(REF / f"{sym}_sip_split_1m_{y}.parquet")
        x.index = pd.DatetimeIndex(x.index).tz_convert("UTC")
        parts.append(x[["open", "high", "low", "close", "volume"]])
    x = pd.concat(parts).sort_index()
    return x[~x.index.duplicated(keep="first")]


def reserved_sessions():
    sys.path.insert(0, str(ASPS / "source"))
    import json
    from lab5 import config
    from lab5 import replay_exclusion as rx
    c = config.load()
    dev_res = pd.DatetimeIndex(pd.read_csv(ASPS / "dev/replay_reserved_sessions_2016_2021.csv").session)
    cal = B.sessions(c["periods.dev_start"], c["periods.dev_end"])
    manifest = json.loads((ASPS.parent.parent / c["replay.manifest"]).read_text())   # sealed: script only, no dates printed
    ref = rx.reserved_sessions(manifest, cal.index, c["replay_exclusion.buffer_sessions"])
    ref = ref[(ref.year >= 2022) & (ref.year <= 2024)]
    return dev_res.union(ref), int(len(ref))


def build(sym, sess, mins, reserved):
    I = fbr.make_inst(sym, sess, mins, reserved, warmup=P["warmup_sessions"])
    return I


def load_all(last="2024-12-31"):
    res, n_ref = reserved_sessions()
    sess = B.sessions("2016-01-04", last)
    years = sorted(set(sess.index.year))
    return {s: build(s, sess, minutes(s, years), res) for s in SYMS}, n_ref


# ===================================================================== daily context (HTC-A definitions)
def bars30(I):
    m = I.m
    return fbr._agg(m["t0"], m["s"], I.t_open, I.t_close, m["o"], m["h"], m["l"], m["c"], 30)


def daily_context(I, only=None):
    """Per session s (as of the close of s-1), long form: dict with ok, H, Hs, PL, L_d, depth (ATR_d), age; via htc.context.
    only: compute just these sessions (verification)."""
    b = bars30(I)
    nS = len(I.sess)
    h30, l30, s30 = b["h"], b["l"], b["s"]
    first30 = np.full(nS + 1, len(s30))
    u, idx = np.unique(s30, return_index=True)
    first30[u] = idx
    for i in range(nS - 1, -1, -1):
        first30[i] = min(first30[i], first30[i + 1])
    dh, dl, dc = I.d["h"], I.d["l"], I.d["c"]
    dsh, dsl = htc.fractals(np.nan_to_num(dh, nan=-np.inf), np.nan_to_num(dl, nan=np.inf), htc.P["fractal"])
    out = dict(ok=np.zeros(nS, bool), d1=np.zeros(nS, bool), H=np.full(nS, np.nan), Hs=np.full(nS, -1),
               PL=np.full(nS, np.nan), L_d=np.full(nS, np.nan), depth=np.full(nS, np.nan), age=np.full(nS, -1))
    for s in (range(1, nS) if only is None else only):
        dd = s - 1
        if dd < htc.P["atr_n"] + 5:
            continue
        ctx = htc.context(dd, dh, dl, dsh, dsl, h30, s30, first30)
        if ctx is None:
            continue
        H, h30i, Hs, PL, _ = ctx
        out["d1"][s] = True
        a, z = h30i + 1, first30[dd + 1]
        L_d = l30[a:z].min() if z > a else np.inf
        A = I.atr_d[dd]
        age = s - Hs
        c2 = bool(np.all(dc[Hs:dd + 1] >= PL))
        depth = (H - L_d) / A if np.isfinite(A) and np.isfinite(L_d) else np.nan
        out["H"][s], out["Hs"][s], out["PL"][s], out["L_d"][s], out["depth"][s], out["age"][s] = H, Hs, PL, L_d, depth, age
        out["ok"][s] = bool(c2 and P["age"][0] <= age <= P["age"][1] and np.isfinite(depth) and depth >= P["depth_d_atr"])
    return out


def contexts(I, only=None):
    """Bull and bear (mirrored) contexts; a session where both hold is not traded in either direction."""
    bull, bear = daily_context(I, only), daily_context(fbr.mirror(I), only)
    both = bull["ok"] & bear["ok"]
    return bull, bear, both


# ===================================================================== recognition (long form)
def levels(I, s, j, ctx):
    """Significant levels known at the close of 5m bar j (long form)."""
    j0 = I.f5[s]
    lv = {"PDH": I.d["h"][s - 1], "PDL": I.d["l"][s - 1]}
    or_end = I.t_open[s] + P["or_min"] * NS_MIN
    if I.b5["t1"][j] >= or_end:
        jz = j0 + int(np.searchsorted(I.b5["t1"][j0:j + 1], or_end, side="right"))
        lv["ORH"], lv["ORL"] = I.b5["h"][j0:jz].max(), I.b5["l"][j0:jz].min()
    if ctx is not None and ctx["ok"][s] and np.isfinite(ctx["H"][s]):
        lv["DH"] = ctx["H"][s]
    return {k: float(v) for k, v in lv.items() if np.isfinite(v)}


def k15(I, s, after_t, until_t):
    """Latest confirmed 15m 1/1 swing high of session s whose bar starts at/after after_t, confirmed (next 15m bar
    closed) by until_t. Returns (K, bar index) or (None, None)."""
    b = I.b15
    q0, q1 = I.f15[s], I.l15[s]
    best = (None, None)
    for q in range(q0 + 1, q1):
        if b["t1"][q + 1] > until_t:
            break
        if b["t0"][q] < after_t:
            continue
        if b["h"][q] > b["h"][q - 1] and b["h"][q] >= b["h"][q + 1]:
            best = (float(b["h"][q]), q)
    return best


def scan(I, ctx=None, sessions=None):
    """All triggers (long form). ctx: daily_context dict (levels use its H); sessions: boolean mask of sessions to scan
    (default: every eligible session with ctx ok). Every trigger is qualified at the decision (qualify)."""
    b = I.b5
    out = []
    mask = (I.eligible & ctx["ok"]) if sessions is None else (I.eligible & sessions)
    for s in np.flatnonzero(mask):
        A = I.atr_d[s - 1]
        if s < 1 or not np.isfinite(A):
            continue
        j0, j1 = I.f5[s], I.l5[s]
        early = (I.t_close[s] - I.t_open[s]) < 390 * NS_MIN
        w_lo = I.t_open[s] + P["win_first_end_min"] * NS_MIN
        w_hi = I.t_open[s] + (P["win_last_end_min_early"] if early else P["win_last_end_min"]) * NS_MIN
        Pv, Pj, Lc, consumed = -np.inf, -1, np.inf, False
        for j in range(j0, j1 + 1):
            if b["h"][j] > Pv:
                Pv, Pj, Lc, consumed = b["h"][j], j, np.inf, False
                continue
            Lc = min(Lc, b["l"][j])
            if consumed or Pv - Lc < P["intraday_depth_atr"] * A:
                continue
            K, kq = k15(I, s, b["t1"][Pj], b["t1"][j])
            if K is None or not K < Pv or not b["c"][j] > K:
                continue
            consumed = True
            if not (w_lo <= b["t1"][j] <= w_hi) or b["t1"][j] >= I.t_exit[s]:
                continue
            sig = dict(sym=I.sym, direction="bear" if I.mirrored else "bull", s=int(s), j=int(j), trig_end=int(b["t1"][j]),
                       P=float(Pv), Pj=int(Pj), Lc=float(Lc), K=float(K), kq=int(kq), atr_d=float(A),
                       depth_atr=float((Pv - Lc) / A), close=float(b["c"][j]))
            out.append(qualify(I, sig, ctx))
    return out


def qualify(I, sig, ctx):
    """All checks at the decision (trigger close). ref = close + slippage is the planned entry; Rp fixes the size."""
    sig = dict(sig)
    s, j, A = sig["s"], sig["j"], sig["atr_d"]
    ref = sig["close"] + P["entry_slip"]
    stop = sig["Lc"] - P["stop_buf_atr"] * A
    Rp = ref - stop
    rem = (I.t_exit[s] - sig["trig_end"]) / NS_MIN
    reach = A * np.sqrt(max(rem, 0.0) / 390.0)
    lv = levels(I, s, j, ctx)
    lv["P"] = sig["P"]
    sig.update(ref=float(ref), stop=float(stop), Rp=float(Rp), risk_atr=float(Rp / A), reach_atr=float(reach / A),
               levels={k: round(v, 4) for k, v in lv.items()})
    if Rp < P["risk_min_atr"] * A:
        sig["status"] = "risk_floor_fail"
        return sig
    above = {k: v for k, v in lv.items() if v > ref}
    t1c = {k: v for k, v in above.items() if v <= sig["P"]}
    if not t1c:
        sig["status"] = "no_room"
        return sig
    k1 = min(t1c, key=t1c.get)
    T1 = t1c[k1]
    sig.update(T1=float(T1), t1_kind=k1, room1_R=float((T1 - ref) / Rp), move1_atr=float((T1 - ref) / A))
    if T1 - ref < P["room_min_R"] * Rp:
        sig["status"] = "room_fail"
        return sig
    if T1 - ref > reach:
        sig["status"] = "reach_fail"
        return sig
    t2c = {k: v for k, v in above.items() if v > T1}
    T2, k2 = None, None
    if t2c:
        k2 = min(t2c, key=t2c.get)
        if t2c[k2] - ref <= reach:
            T2 = t2c[k2]
        else:
            k2 = None
    sig.update(T2=None if T2 is None else float(T2), t2_kind=k2, room2_R=None if T2 is None else float((T2 - ref) / Rp),
               status="entry_ok")
    return sig


# ===================================================================== execution and management
def higher_low_events(I, s, t_e, A):
    """Confirmed 15m higher lows after entry: (effective time, new stop level)."""
    b = I.b15
    q0 = int(np.searchsorted(b["t0"], t_e, side="left"))
    ev, pend = [], []
    for q in range(q0 + 1, I.l15[s] + 1):
        p = q - 1
        if p >= 1 and b["s"][p - 1] == s and b["l"][p] < b["l"][p - 1] and b["l"][p] <= b["l"][q]:
            pend.append((p, b["h"][q0:p + 1].max()))
        keep = []
        for pp, ref in pend:
            if b["c"][q] > ref:
                ev.append((int(b["t1"][q]), float(b["l"][pp] - P["stop_buf_atr"] * A)))
            else:
                keep.append((pp, ref))
        pend = keep
    return sorted(ev)


def simulate(I, sig, control=None):
    """Long form. sig: qualified signal (status entry_ok). control: dict(e, atr_d, risk_atr, room1_R, room2_R or None)
    for matched random entries (decision at the 5m close before minute e; ref = that close + slippage)."""
    m = I.m
    if control is None:
        e = int(np.searchsorted(m["t0"], sig["trig_end"], side="left"))
        A, S, T1, T2, Rp = sig["atr_d"], sig["stop"], sig["T1"], sig["T2"], sig["Rp"]
    else:
        e, A = control["e"], control["atr_d"]
        ref = control["ref"]
        Rp = control["risk_atr"] * A
        S = ref - Rp
        T1 = ref + control["room1_R"] * Rp
        T2 = None if control["room2_R"] is None else ref + control["room2_R"] * Rp
    s = int(m["s"][e])
    fill = m["o"][e] + P["entry_slip"]
    entry_raw = m["o"][e]
    t_e = m["t0"][e]
    w1 = P["t1_frac"] if T2 is not None else 1.0
    legs = [[w1, T1, None, None, None], [1.0 - w1, T2, None, None, None]] if T2 is not None else [[1.0, T1, None, None, None]]
    # leg: [weight, target, exit_px, exit_raw, reason]
    events = higher_low_events(I, s, t_e, A)
    stop, ev, n_adj, t1_done = S, 0, 0, False
    mfe = mae = 0.0
    i, n = e, len(m["t0"])
    last = e

    def close_open(px, raw, why):
        for g in legs:
            if g[2] is None:
                g[2], g[3], g[4] = px, raw, why

    while i < n and m["s"][i] == s and any(g[2] is None for g in legs):
        o, h, l = m["o"][i], m["h"][i], m["l"][i]
        last = i
        if m["t0"][i] >= I.t_exit[s]:
            close_open(o - P["exit_slip"], o, "time")
            break
        if t1_done:
            while ev < len(events) and events[ev][0] <= m["t0"][i]:
                if events[ev][1] > stop:
                    stop, n_adj = events[ev][1], n_adj + 1
                ev += 1
        if i > e and o <= stop:
            close_open(o - P["exit_slip"], o, "stop_gap" if not t1_done else "runner_stop_gap")
            break
        if i > e:
            for g in legs:
                if g[2] is None and o >= g[1] + P["trade_through"]:
                    g[2], g[3], g[4] = g[1], g[1], "target_gap"
                    if g is legs[0]:
                        t1_done = True
            if all(g[2] is not None for g in legs):
                break
        mfe, mae = max(mfe, (h - fill) / Rp), min(mae, (l - fill) / Rp)
        if l <= stop:
            px = min(stop, o)
            close_open(px - P["exit_slip"], px, "stop" if not t1_done else ("runner_stop" if stop == S else "runner_structural_stop"))
            break
        for g in legs:
            if g[2] is None and h >= g[1] + P["trade_through"]:
                g[2], g[3], g[4] = g[1], g[1], "target"
                if g is legs[0]:
                    t1_done = True
        i += 1
    if any(g[2] is None for g in legs):
        c = m["c"][last]
        close_open(c - P["exit_slip"], c, "session_end")
    gross_move = sum(g[0] * (g[3] - entry_raw) for g in legs)
    net = sum(g[0] * (g[2] - fill) for g in legs)
    final = legs[-1][4]
    out = dict(sig) if control is None else {"sym": I.sym, "direction": "bear" if I.mirrored else "bull"}
    out.update(status="trade", e=int(e), entry_time=int(t_e), exit_time=int(m["t0"][last] + NS_MIN), fill=float(fill),
               entry_raw=float(entry_raw), stop0=float(S), T1=float(T1), T2=None if T2 is None else float(T2), Rp=float(Rp),
               fill_slip_R=float((fill - (sig["ref"] if control is None else control["ref"])) / Rp),
               t1_hit=bool(legs[0][4] in ("target", "target_gap")), runner=T2 is not None,
               t1_leg_R=float((legs[0][2] - fill) / Rp), runner_leg_R=float((legs[1][2] - fill) / Rp) if T2 is not None else None,
               exit_reason=final, first_exit_reason=legs[0][4],
               R_gross=float(gross_move / Rp), R_base=float((net - P["cost_base"]) / Rp), R=float((net - P["cost_stress"]) / Rp),
               cost_R=float(P["cost_stress"] / Rp), mfe_R=float(mfe), mae_R=float(mae), n_stop_adj=int(n_adj),
               hold_min=int((m["t0"][last] - t_e) // NS_MIN))
    return out


PRICE_FIELDS = ("P", "Lc", "K", "close", "ref", "stop", "T1", "T2", "fill", "entry_raw", "stop0")


def realize(rec, mirrored):
    if not mirrored:
        return rec
    r = dict(rec)
    for k in PRICE_FIELDS:
        if r.get(k) is not None:
            r[k] = -r[k]
    if isinstance(r.get("levels"), dict):
        r["levels"] = {k: -v for k, v in r["levels"].items()}
    return r


def portfolio(trades: pd.DataFrame) -> pd.DataFrame:
    """One open position per instrument (either direction)."""
    if len(trades) == 0:
        return trades
    t = trades.sort_values(["entry_time", "sym", "trig_end"])
    busy, keep = {}, []
    for idx, r in t.iterrows():
        if busy.get(r["sym"], -1) > r["entry_time"]:
            continue
        busy[r["sym"]] = r["exit_time"]
        keep.append(idx)
    return t.loc[keep]


def all_signals(insts, mode="hcr", only=None, ctxs=None):
    """mode 'hcr': sessions with that direction's daily context (and no conflict).
    mode 'nocontext': every eligible session, both directions; each signal tagged ctx_aligned."""
    S = []
    for sym, I in insts.items():
        bull, bear, both = contexts(I, only) if ctxs is None else ctxs[sym]
        for J, ctx in ((I, bull), (fbr.mirror(I), bear)):
            if mode == "hcr":
                sess = ctx["ok"] & ~both
            else:
                sess = np.ones(len(I.sess), bool)
            for g in scan(J, ctx, sessions=sess):
                g["_m"] = J.mirrored
                g["ctx_aligned"] = bool(ctx["ok"][g["s"]] and not both[g["s"]])
                g["d_depth_atr"] = float(ctx["depth"][g["s"]]) if np.isfinite(ctx["depth"][g["s"]]) else None
                g["year"] = int(I.sess.index[g["s"]].year)
                S.append(g)
    return S
