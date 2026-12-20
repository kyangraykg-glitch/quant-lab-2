"""HTC v1: higher-timeframe trend continuation (HTC_STRATEGY_SPEC.md, as amended by the owner's three corrections;
frozen terms in htc_contract.json). Long only.

Recognition (decision time t = end of a completed trigger bar; trigger timeframe 1h, or 30m for V30):
  daily context as of the last completed session d = s - 1; H = highest high since the latest confirmed daily swing
  high SH1 (from 30m bars); PL = latest confirmed daily swing low before H's session, PL0 the one before it,
  SH_prev the latest confirmed daily swing high before PL.
  D1  PL > PL0 and H > SH_prev                          (higher low, higher high)
  C1  H - L >= 1.0 ATR_d (L = lowest low after H's 30m bar up to t)
  C2  no daily close below PL from H's session to t
  C3  1 <= s - session(H) <= 20 (and the current session has not exceeded H)
  T   close of the trigger bar > K, the latest confirmed trigger-timeframe swing high after H's bar with high < H
  The first trigger per correction (key = instrument, H's 30m bar) consumes it.
  R1  0.4 <= (close - stop)/ATR_d <= 2.5, stop = L - 0.10 ATR_d
  R2  (H - close) >= 1.0 (close - stop)
Execution on 30m bars: market at the next 30m open; cancelled if that open >= H or <= stop; slippage +0.02;
R1/R2 rechecked at the fill (correction 2). 50% limit at H (fills when high >= H + 0.01). Before T1 the stop stays
structural. After T1 (correction 1) the runner's stop moves only to a confirmed 4h higher low (a 4h swing low formed
after entry, later confirmed by a 4h close above the highest 4h high between entry and that low) minus 0.10 ATR_d;
runner target H + (H - L). Time exits at the close of session e+15 (no T1) and e+30 (runner). Stop-first on
ambiguous bars; gap-through fills at the open."""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(ASPS / "data_expansion"))
import bars as B  # noqa: E402

C = json.loads((HERE / "htc_contract.json").read_text()) if (HERE / "htc_contract.json").exists() else None
PRIMARY = ("SPY", "QQQ")
SECONDARY = ("IWM", "XLB", "XLF", "XLI", "XLP", "XLU", "XLV", "XLY")
SYMS = PRIMARY + SECONDARY

P = dict(fractal=2, atr_n=14, depth_atr=1.0, age_min=1, age_max=20, stop_buf_atr=0.10, risk_min_atr=0.4,
         risk_max_atr=2.5, room_min=1.0, t1_frac=0.5, t1_sessions=15, runner_sessions=30,
         entry_slip=0.02, exit_slip=0.02, trade_through=0.01, cost_stress=0.04, cost_base=0.02, open_risk_cap=3.0)


# ===================================================================== data
@dataclass
class Inst:
    sym: str
    sess: pd.DataFrame
    b30: pd.DataFrame
    tf: dict
    d: pd.DataFrame
    atr: np.ndarray
    reserved: np.ndarray            # bool per session index
    divs: dict = field(default_factory=dict)   # session index -> verified rate (both directions)
    disc: list = field(default_factory=list)   # session indices of recorded discontinuities


def wilder_atr(h, l, c, n=14):
    tr = np.maximum(h - l, np.maximum(np.abs(h - np.r_[np.nan, c[:-1]]), np.abs(l - np.r_[np.nan, c[:-1]])))
    tr[0] = h[0] - l[0]
    a = np.full(len(tr), np.nan)
    if len(tr) >= n:
        a[n - 1] = tr[:n].mean()
        for i in range(n, len(tr)):
            a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    return a


def fractals(h, l, k=2):
    """Swing highs/lows (k/k). Returns (is_sh, is_sl); bar i is confirmed when bar i+k has closed."""
    n = len(h)
    sh = np.zeros(n, bool)
    sl = np.zeros(n, bool)
    for i in range(k, n - k):
        if h[i] > h[i - k:i].max() and h[i] >= h[i + 1:i + k + 1].max():
            sh[i] = True
        if l[i] < l[i - k:i].min() and l[i] <= l[i + 1:i + k + 1].min():
            sl[i] = True
    return sh, sl


def load(sym, sess=None) -> Inst:
    sess = B.sessions() if sess is None else sess
    x = B.load30(sym, "raw")
    r = B.rth30(x, sess)
    sidx = pd.Series(np.arange(len(sess)), index=sess.index)
    b30 = pd.DataFrame({"start": r.index, "end": r["end"].to_numpy(), "open": r["open"].to_numpy(),
                        "high": r["high"].to_numpy(), "low": r["low"].to_numpy(), "close": r["close"].to_numpy(),
                        "s": sidx.reindex(r["session"]).to_numpy()})
    return make_inst(sym, sess, b30)


def make_inst(sym, sess, b30, reserved_dates=None, divs=None, disc=None) -> Inst:
    """Build an instrument from regular-session 30m bars (columns start, end, open, high, low, close, s)."""
    b30 = b30.sort_values("start").reset_index(drop=True)
    b30["t0"] = pd.DatetimeIndex(b30["start"]).asi8
    b30["t1"] = pd.DatetimeIndex(b30["end"]).asi8
    tf = {"30m": b30.assign(complete=True)}
    for name, m in (("1h", 60), ("4h", 240)):
        f = agg(b30, sess, m)
        f["t0"] = pd.DatetimeIndex(f["start"]).asi8
        f["t1"] = pd.DatetimeIndex(f["end"]).asi8
        tf[name] = f
    g = b30.groupby("s")
    d = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                      "close": g["close"].last()}).reindex(range(len(sess)))
    atr = wilder_atr(d["high"].to_numpy(), d["low"].to_numpy(), d["close"].to_numpy(), P["atr_n"])
    if reserved_dates is None:
        reserved_dates = pd.DatetimeIndex(pd.read_csv(ASPS / "dev/replay_reserved_sessions_2016_2021.csv").session)
    reserved = sess.index.isin(reserved_dates)
    if divs is None:
        divs = {}
        try:
            dv = B.dividends_reconciled(sym)
            dv = dv[dv["usage"] == "both_directions"]
            pos = {t: i for i, t in enumerate(sess.index)}
            for t, rate in zip(dv["ex_date"], dv["rate"]):
                if t in pos:
                    divs[pos[t]] = divs.get(pos[t], 0.0) + float(rate)
        except FileNotFoundError:
            pass
    if disc is None:
        disc = []
        try:
            pos = {t: i for i, t in enumerate(sess.index)}
            disc = [pos[t] for t in B.discontinuities().get(sym, []) if t in pos]
        except FileNotFoundError:
            pass
    return Inst(sym, sess, b30, tf, d, atr, reserved, divs, disc)


def agg(b30, sess, minutes):
    so = sess["open"].to_numpy()[b30["s"].to_numpy()]
    off = (pd.DatetimeIndex(b30["start"]) - pd.DatetimeIndex(so)).to_numpy()
    k = (off // np.timedelta64(minutes, "m")).astype(int)
    df = b30.assign(k=k)
    gg = df.groupby(["s", "k"], sort=True)
    out = gg.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                 close=("close", "last"), n=("open", "size")).reset_index()
    o = pd.DatetimeIndex(sess["open"].to_numpy()[out["s"].to_numpy()])
    c = pd.DatetimeIndex(sess["close"].to_numpy()[out["s"].to_numpy()])
    st = o + pd.to_timedelta(out["k"].to_numpy() * minutes, "m")
    en = pd.DatetimeIndex(np.minimum((st + pd.Timedelta(minutes=minutes)).asi8, c.asi8), tz="UTC").tz_convert(o.tz)
    out["start"] = st
    out["end"] = en
    out["complete"] = out["n"].to_numpy() == np.ceil((en - st) / pd.Timedelta(minutes=30)).astype(int)
    return out.drop(columns=["k", "n"])[["s", "start", "end", "open", "high", "low", "close", "complete"]]


# ===================================================================== recognition
def scan(inst: Inst, trig_tf="1h", cut=None):
    """All recognised setups (signals). cut: only use bars ending at or before cut (prefix check)."""
    cutn = None if cut is None else pd.Timestamp(cut).value
    b30 = inst.b30 if cut is None else inst.b30[inst.b30["t1"] <= cutn]
    tb = inst.tf[trig_tf] if cut is None else inst.tf[trig_tf][inst.tf[trig_tf]["t1"] <= cutn]
    d = inst.d
    nS = len(inst.sess)
    dh, dl, dc = d["high"].to_numpy(), d["low"].to_numpy(), d["close"].to_numpy()
    dsh, dsl = fractals(np.nan_to_num(dh, nan=-np.inf), np.nan_to_num(dl, nan=np.inf), P["fractal"])
    h30, l30 = b30["high"].to_numpy(), b30["low"].to_numpy()
    s30 = b30["s"].to_numpy()
    st30 = b30["t0"].to_numpy()
    # first 30m index of each session
    first30 = np.full(nS + 1, len(b30))
    u, idx = np.unique(s30, return_index=True)
    first30[u] = idx
    for i in range(nS - 1, -1, -1):
        first30[i] = min(first30[i], first30[i + 1])
    th, tl, tc = tb["high"].to_numpy(), tb["low"].to_numpy(), tb["close"].to_numpy()
    ts, tst, ten = tb["s"].to_numpy(), tb["t0"].to_numpy(), tb["t1"].to_numpy()
    tcomp = tb["complete"].to_numpy()
    tsh, _ = fractals(th, tl, P["fractal"])
    sh_idx = np.flatnonzero(tsh)                     # trigger-tf swing highs, confirmed at idx + 2
    last_bar_of_session = np.r_[ts[1:] != ts[:-1], True]
    consumed = set()
    out = []
    ctx_cache = {}
    for j in range(len(tb)):
        if not tcomp[j]:
            continue
        s = ts[j]
        dd = s - 1
        if dd < P["atr_n"] + 5:
            continue
        if dd not in ctx_cache:
            ctx_cache[dd] = context(dd, dh, dl, dsh, dsl, h30, s30, first30)
        ctx = ctx_cache[dd]
        if ctx is None:
            continue
        H, h30i, Hs, PL, PL0s = ctx
        # current session must not exceed H (else H moves into the current session: C3 fails)
        cur0 = first30[s]
        jend = np.searchsorted(st30, ten[j], side="left")          # 30m bars ending <= trigger end
        if jend > cur0 and h30[cur0:jend].max() > H:
            continue
        age = s - Hs
        if age < P["age_min"] or age > P["age_max"]:
            continue
        L = l30[h30i + 1:jend].min() if jend > h30i + 1 else np.inf
        A = inst.atr[dd]
        if not np.isfinite(A) or not np.isfinite(L) or H - L < P["depth_atr"] * A:
            continue
        closes = dc[Hs:dd + 1]
        if (closes < PL).any() or (last_bar_of_session[j] and tc[j] < PL):
            continue
        # K: latest confirmed trigger-tf swing high after H's 30m bar, high < H
        conf_ok = sh_idx[sh_idx + P["fractal"] <= j - 1]
        cand = conf_ok[tst[conf_ok] > st30[h30i]]
        if len(cand) == 0:
            continue
        k = cand[-1]
        K = th[k]
        if K >= H or tc[j] <= K:
            continue
        key = (inst.sym, h30i)
        if key in consumed:
            continue
        consumed.add(key)
        stop = L - P["stop_buf_atr"] * A
        risk = tc[j] - stop
        rec = dict(sym=inst.sym, key_h30=int(h30i), trig_j=int(j), trig_end=int(ten[j]), s=int(s), session=inst.sess.index[s],
                   H=float(H), H_session=int(Hs), L=float(L), PL=float(PL), K=float(K), atr=float(A), stop=float(stop),
                   close=float(tc[j]), risk_atr=float(risk / A), room_r=float((H - tc[j]) / risk) if risk > 0 else -np.inf,
                   age=int(age), reserved=bool(inst.reserved[s]), status="signal")
        if inst.reserved[s]:
            rec["status"] = "reserved_session"
        elif inst.disc and any(PL0s <= x <= s for x in inst.disc):
            rec["status"] = "discontinuity_window"
        elif not (P["risk_min_atr"] <= risk / A <= P["risk_max_atr"]):
            rec["status"] = "R1_fail"
        elif rec["room_r"] < P["room_min"]:
            rec["status"] = "R2_fail"
        out.append(rec)
    return pd.DataFrame(out)


def context(dd, dh, dl, dsh, dsl, h30, s30, first30):
    """Daily context as of the close of session dd (swings confirmed by dd)."""
    k = P["fractal"]
    shs = np.flatnonzero(dsh[:dd - k + 1])
    sls = np.flatnonzero(dsl[:dd - k + 1])
    if len(shs) < 2 or len(sls) < 2:
        return None
    sh1 = shs[-1]
    a, b = first30[sh1], first30[dd + 1]
    if b <= a:
        return None
    seg = h30[a:b]
    h30i = a + int(np.argmax(seg))                      # first occurrence of the maximum
    H = float(seg.max())
    Hs = int(s30[h30i])
    pls = sls[sls < Hs]
    if len(pls) < 2:
        return None
    pl, pl0 = pls[-1], pls[-2]
    prev_sh = shs[shs < pl]
    if len(prev_sh) == 0:
        return None
    if not (dl[pl] > dl[pl0] and H > dh[prev_sh[-1]]):
        return None
    return H, h30i, Hs, float(dl[pl]), int(pl0)


# ===================================================================== execution
def higher_low_events(inst, entry_start, A):
    """4h confirmed higher lows after entry: list of (effective_time, level). A 4h swing low i (start >= entry 4h bar)
    is confirmed at bar i+2; it becomes a higher low when a later 4h bar closes above the highest 4h high between the
    entry 4h bar and bar i-1. Effective at that confirming bar's end. Level = low_i - 0.10 ATR_d."""
    f = inst.tf["4h"]
    st = f["t0"].to_numpy()
    i0 = max(int(np.searchsorted(st, entry_start, side="right")) - 1, 0)
    h, l, c, en = f["high"].to_numpy(), f["low"].to_numpy(), f["close"].to_numpy(), f["t1"].to_numpy()
    if not hasattr(inst, "_sl4"):
        inst._sl4 = np.flatnonzero(fractals(h, l, P["fractal"])[1])
    ev = []
    for i in inst._sl4:
        if i <= i0:
            continue
        if i > i0 + 400:                                   # beyond any holding horizon (30 sessions = 60 4h bars)
            break
        ref = h[i0:i].max()
        for kk in range(i + P["fractal"], len(f)):
            if c[kk] > ref:
                ev.append((en[kk], float(l[i] - P["stop_buf_atr"] * A)))
                break
    return sorted(ev, key=lambda e: e[0])


def simulate(inst: Inst, sig: dict, cost=None, control=None, entry_only=False):
    """Execute one signal. Returns a trade dict (status 'trade' or a cancellation).
    control=(risk_atr, room_r, t2_r): matched random-entry control; levels are placed relative to the fill and the
    gap/recheck cancellations do not apply."""
    cost = P["cost_stress"] if cost is None else cost
    b = inst.b30
    st, op, hi, lo, cl, ss = (b[c].to_numpy() for c in ("t0", "open", "high", "low", "close", "s"))
    e = int(np.searchsorted(st, sig["trig_end"], side="left"))
    out = dict(sig)
    if e >= len(b):
        out["status"] = "no_entry_bar"
        return out
    A = sig["atr"]
    o = op[e]
    if control is None:
        H, S = sig["H"], sig["stop"]
        if o >= H:
            out["status"] = "cancel_gap_above_H"
            return out
        if o <= S:
            out["status"] = "cancel_gap_below_stop"
            return out
        fill = o + P["entry_slip"]
        risk = fill - S
        room = (H - fill) / risk if risk > 0 else -np.inf
        if not (P["risk_min_atr"] <= risk / A <= P["risk_max_atr"]) or room < P["room_min"]:
            out.update(status="cancel_recheck_at_fill", fill=float(fill), room_fill=float(room), risk_fill_atr=float(risk / A))
            return out
        T2 = H + (H - sig["L"])
        if entry_only:
            out.update(status="entry_ok", fill=float(fill), entry_time=int(st[e]), room_fill=float(room),
                       risk_fill_atr=float(risk / A))
            return out
    else:
        fill = o + P["entry_slip"]
        risk = control[0] * A
        S, H, T2 = fill - risk, fill + control[1] * risk, fill + control[2] * risk
        room = control[1]
    es = int(ss[e])
    ev = higher_low_events(inst, st[e], A)
    ev_t = [x[0] for x in ev]
    frac, stop, t1 = 1.0, S, False
    legs = []          # (fraction, price, reason, time)
    divs = 0.0
    gap_pnl = 0.0
    ambiguous = False
    mfe, mae = 0.0, 0.0
    stops_hist = [(st[e], S)]
    t1_time = None
    nxt_ev = 0
    disc_stop = min([x for x in inst.disc if x >= es], default=None)
    prev_close = None
    i = e
    while i < len(b) and frac > 1e-9:
        s = int(ss[i])
        # dividends: position held into an ex-date session (entered before it)
        if prev_close is not None and s != ss[i - 1]:
            if s in inst.divs:
                divs += frac * inst.divs[s]
            gap_pnl += frac * (op[i] - prev_close)
        # structural protection updates (only after T1), from events that ended at or before this bar's start
        if t1:
            while nxt_ev < len(ev) and ev_t[nxt_ev] <= st[i]:
                if ev[nxt_ev][1] > stop:
                    stop = ev[nxt_ev][1]
                    stops_hist.append((st[i], stop))
                nxt_ev += 1
        o, h, l, c = op[i], hi[i], lo[i], cl[i]
        # ---- open
        if i > e and o <= stop:
            legs.append((frac, o - P["exit_slip"], "stop_gap", st[i]))
            frac = 0.0
            break
        if not t1 and i > e and o >= H:
            legs.append((P["t1_frac"], H, "t1_gap", st[i]))
            frac -= P["t1_frac"]
            t1, t1_time = True, st[i]
            while nxt_ev < len(ev) and ev_t[nxt_ev] <= st[i]:
                if ev[nxt_ev][1] > stop:
                    stop = ev[nxt_ev][1]
                    stops_hist.append((st[i], stop))
                nxt_ev += 1
            if o >= T2:
                legs.append((frac, T2, "t2_gap", st[i]))
                frac = 0.0
                break
        # ---- intrabar (stop first on ambiguity)
        mfe = max(mfe, (h - fill) / risk)
        mae = min(mae, (l - fill) / risk)
        if not t1:
            if l <= stop:
                ambiguous = ambiguous or h >= H + P["trade_through"]
                legs.append((frac, min(stop, o) - P["exit_slip"], "stop", st[i]))
                frac = 0.0
                break
            if h >= H + P["trade_through"]:
                legs.append((P["t1_frac"], H, "t1", st[i]))
                frac -= P["t1_frac"]
                t1, t1_time = True, st[i]
                while nxt_ev < len(ev) and ev_t[nxt_ev] <= st[i]:
                    if ev[nxt_ev][1] > stop:
                        stop = ev[nxt_ev][1]
                        stops_hist.append((st[i], stop))
                    nxt_ev += 1
                if l <= stop:                       # conservative: runner stopped in the same bar
                    ambiguous = True
                    legs.append((frac, stop - P["exit_slip"], "runner_stop_same_bar", st[i]))
                    frac = 0.0
                    break
                if h >= T2 + P["trade_through"]:
                    legs.append((frac, T2, "t2", st[i]))
                    frac = 0.0
                    break
        else:
            if l <= stop:
                ambiguous = ambiguous or h >= T2 + P["trade_through"]
                legs.append((frac, min(stop, o) - P["exit_slip"], "runner_stop", st[i]))
                frac = 0.0
                break
            if h >= T2 + P["trade_through"]:
                legs.append((frac, T2, "t2", st[i]))
                frac = 0.0
                break
        # ---- end of bar: time exits, discontinuity, data end
        last_of_sess = (i + 1 >= len(b)) or ss[i + 1] != s
        if last_of_sess:
            if not t1 and s >= es + P["t1_sessions"]:
                legs.append((frac, c - P["exit_slip"], "time_t1", st[i]))
                frac = 0.0
                break
            if t1 and s >= es + P["runner_sessions"]:
                legs.append((frac, c - P["exit_slip"], "time_runner", st[i]))
                frac = 0.0
                break
            if disc_stop is not None and s + 1 == disc_stop:
                legs.append((frac, c - P["exit_slip"], "discontinuity_exit", st[i]))
                frac = 0.0
                break
            if i + 1 >= len(b):
                legs.append((frac, c - P["exit_slip"], "data_end", st[i]))
                frac = 0.0
                break
        prev_close = c
        i += 1
    pnl = sum(f * (p - fill) for f, p, _, _ in legs) + divs - cost
    pnl_base = pnl + cost - P["cost_base"]
    exit_time = int(legs[-1][3]) if legs else int(st[min(i, len(b) - 1)])
    if legs:      # the exit happens during bar legs[-1][3]; the position is open until that bar ends
        exit_time = int(b["t1"].to_numpy()[np.searchsorted(st, legs[-1][3])])
    out.update(status="trade", entry_time=int(st[e]), entry_s=es, fill=float(fill), risk=float(risk), room_fill=float(room),
               risk_fill_atr=float(risk / A), T2=float(T2), R=float(pnl / risk), R_base=float(pnl_base / risk),
               R_gross=float((pnl + cost - divs) / risk), div_R=float(divs / risk), cost_R=float(cost / risk),
               win=bool(pnl > 0), t1_hit=bool(t1), t1_time=None if t1_time is None else int(t1_time), exit_time=exit_time,
               exit_s=int(ss[min(i, len(b) - 1)]), exit_reason=legs[-1][2] if legs else "none",
               legs=[(float(f), float(p), r) for f, p, r, _ in legs], mfe_R=float(mfe), mae_R=float(mae),
               hold_sessions=int(ss[min(i, len(b) - 1)] - es),
               t1_leg_R=float(sum(f * (p - fill) for f, p, r, _ in legs if r.startswith("t1")) / risk),
               runner_leg_R=float(sum(f * (p - fill) for f, p, r, _ in legs if not r.startswith("t1")) / risk) if t1 else np.nan,
               stops_hist=[(int(t), float(v)) for t, v in stops_hist])
    # overnight vs intraday attribution (gross price P&L of held fraction): gaps between sessions vs the rest
    gross = sum(f * (p - fill) for f, p, _, _ in legs)
    out["overnight_R"] = float(gap_pnl / risk)
    out["intraday_R"] = float((gross - gap_pnl) / risk)
    out["ambiguous_exit"] = bool(ambiguous)
    return out


def open_risk_at(tr, t):
    """Open risk (R) of trade tr at time t: 1R before T1; after T1, runner fraction x distance to its stop.
    Management B trades use open_risk_full."""
    if tr.get("mgmt") == "B":
        return open_risk_full(tr, t)
    if t < tr["entry_time"] or t >= tr["exit_time"]:
        return 0.0
    if tr["t1_time"] is None or (isinstance(tr["t1_time"], float) and np.isnan(tr["t1_time"])) or t < tr["t1_time"]:
        return 1.0
    stop = tr["stops_hist"][0][1]
    for ts, v in tr["stops_hist"]:
        if ts <= t:
            stop = v
    return max(0.0, (1 - P["t1_frac"]) * (tr["fill"] - stop) / tr["risk"])


def portfolio(trades: pd.DataFrame, syms=None, cap=None):
    """Portfolio book: <= 1 open position per instrument; total open risk <= cap; priority SPY, QQQ, then signal time,
    then alphabetical."""
    cap = P["open_risk_cap"] if cap is None else cap
    t = trades if syms is None else trades[trades["sym"].isin(syms)]
    pri = {"SPY": 0, "QQQ": 1}
    t = t.assign(_p=t["sym"].map(lambda s: pri.get(s, 2))).sort_values(["entry_time", "_p", "trig_end", "sym"])
    taken = []
    for _, r in t.iterrows():
        now = r["entry_time"]
        if any(x["sym"] == r["sym"] and x["entry_time"] <= now < x["exit_time"] for x in taken):
            continue
        risk = sum(open_risk_at(x, now) for x in taken)
        if risk + 1.0 > cap + 1e-9:
            continue
        taken.append(r.to_dict())
    return pd.DataFrame(taken).drop(columns=["_p"], errors="ignore")


def clusters(entry_sessions, window=5):
    """Greedy non-chaining clusters: a cluster holds entries within `window` sessions of its first entry."""
    order = np.argsort(entry_sessions, kind="stable")
    lab = np.empty(len(entry_sessions), int)
    cid, first = -1, None
    for i in order:
        s = entry_sessions[i]
        if first is None or s - first > window:
            cid += 1
            first = s
        lab[i] = cid
    return lab


# ===================================================================== HTC continuation cycle: full-position management B
def simulate_full(inst: Inst, sig: dict, cost=None, control=None):
    """Management B (HTC2_SPEC.md): identical recognition, entry, cancellations, recheck at the fill and initial
    structural stop as management A. The whole position is held: no partial exit at H. From entry, the stop moves only
    to a confirmed 4h higher low (higher_low_events) minus 0.10 ATR_d, never down. Exit: stop, or the whole position at
    T2 = H + (H - L), or at the close of session e+15 if H has not been traded through (high >= H + 0.01) by then, or at
    the close of session e+30. Stop-first on ambiguous bars; gap-through fills at the open; a gap above T2 fills at T2."""
    cost = P["cost_stress"] if cost is None else cost
    b = inst.b30
    st, op, hi, lo, cl, ss = (b[c].to_numpy() for c in ("t0", "open", "high", "low", "close", "s"))
    e = int(np.searchsorted(st, sig["trig_end"], side="left"))
    out = dict(sig)
    if e >= len(b):
        out["status"] = "no_entry_bar"
        return out
    A = sig["atr"]
    o = op[e]
    if control is None:
        H, S = sig["H"], sig["stop"]
        if o >= H:
            out["status"] = "cancel_gap_above_H"
            return out
        if o <= S:
            out["status"] = "cancel_gap_below_stop"
            return out
        fill = o + P["entry_slip"]
        risk = fill - S
        room = (H - fill) / risk if risk > 0 else -np.inf
        if not (P["risk_min_atr"] <= risk / A <= P["risk_max_atr"]) or room < P["room_min"]:
            out.update(status="cancel_recheck_at_fill", fill=float(fill), room_fill=float(room), risk_fill_atr=float(risk / A))
            return out
        T2 = H + (H - sig["L"])
    else:
        fill = o + P["entry_slip"]
        risk = control[0] * A
        S, H, T2 = fill - risk, fill + control[1] * risk, fill + control[2] * risk
        room = control[1]
    es = int(ss[e])
    ev = higher_low_events(inst, st[e], A)
    stop, nxt = S, 0
    stops_hist = [(st[e], S)]
    progress, prog_t = False, None
    divs, gap_pnl, mfe, mae, ambiguous = 0.0, 0.0, 0.0, 0.0, False
    disc_stop = min([x for x in inst.disc if x >= es], default=None)
    exit_px, reason, prev_close = None, None, None
    i = e
    while i < len(b):
        s = int(ss[i])
        if prev_close is not None and s != ss[i - 1]:
            if s in inst.divs:
                divs += inst.divs[s]
            gap_pnl += op[i] - prev_close
        while nxt < len(ev) and ev[nxt][0] <= st[i]:
            if ev[nxt][1] > stop:
                stop = ev[nxt][1]
                stops_hist.append((st[i], stop))
            nxt += 1
        o, h, l, c = op[i], hi[i], lo[i], cl[i]
        if i > e and o <= stop:
            exit_px, reason = o - P["exit_slip"], "stop_gap"
            break
        if i > e and o >= T2:
            exit_px, reason = T2, "t2_gap"
            break
        mfe = max(mfe, (h - fill) / risk)
        mae = min(mae, (l - fill) / risk)
        if not progress and h >= H + P["trade_through"]:
            progress, prog_t = True, st[i]
        if l <= stop:
            ambiguous = h >= T2 + P["trade_through"]
            exit_px, reason = min(stop, o) - P["exit_slip"], ("stop" if stop == S else "structural_stop")
            break
        if h >= T2 + P["trade_through"]:
            exit_px, reason = T2, "t2"
            break
        last_of_sess = (i + 1 >= len(b)) or ss[i + 1] != s
        if last_of_sess:
            if not progress and s >= es + P["t1_sessions"]:
                exit_px, reason = c - P["exit_slip"], "time_no_progress"
                break
            if s >= es + P["runner_sessions"]:
                exit_px, reason = c - P["exit_slip"], "time_max"
                break
            if disc_stop is not None and s + 1 == disc_stop:
                exit_px, reason = c - P["exit_slip"], "discontinuity_exit"
                break
            if i + 1 >= len(b):
                exit_px, reason = c - P["exit_slip"], "data_end"
                break
        prev_close = c
        i += 1
    i = min(i, len(b) - 1)
    gross = exit_px - fill
    pnl = gross + divs - cost
    out.update(status="trade", mgmt="B", entry_time=int(st[e]), entry_s=es, fill=float(fill), risk=float(risk),
               room_fill=float(room), risk_fill_atr=float(risk / A), T2=float(T2), R=float(pnl / risk),
               R_base=float((pnl + cost - P["cost_base"]) / risk), R_gross=float(gross / risk), div_R=float(divs / risk),
               cost_R=float(cost / risk), win=bool(pnl > 0), t1_hit=bool(progress),
               t1_time=None if prog_t is None else int(prog_t), exit_time=int(b["t1"].to_numpy()[i]), exit_s=int(ss[i]),
               exit_reason=reason, legs=[(1.0, float(exit_px), reason)], mfe_R=float(mfe), mae_R=float(mae),
               hold_sessions=int(ss[i] - es), t1_leg_R=np.nan, runner_leg_R=np.nan,
               stops_hist=[(int(t), float(v)) for t, v in stops_hist], overnight_R=float(gap_pnl / risk),
               intraday_R=float((gross - gap_pnl) / risk), ambiguous_exit=bool(ambiguous))
    return out


def open_risk_full(tr, t):
    if t < tr["entry_time"] or t >= tr["exit_time"]:
        return 0.0
    stop = tr["stops_hist"][0][1]
    for ts, v in tr["stops_hist"]:
        if ts <= t:
            stop = v
    return max(0.0, (tr["fill"] - stop) / tr["risk"])
