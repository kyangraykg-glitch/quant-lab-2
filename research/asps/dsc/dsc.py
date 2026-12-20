"""DSC: Daily-Structure Session Continuation (DSC_STRATEGY_SPEC.md, including the §13 pre-freeze clarifications;
frozen terms in dsc_contract.json). SPY and QQQ, intraday, both directions.

Bearish setups are computed by the bullish code on the price-mirrored instrument (every price p -> -p, highs and lows
swapped). The mirror maps every bullish rule onto its bearish twin exactly (swing highs <-> swing lows, above <->
below, slippage and trade-through adverse in both directions), so the two directions cannot drift apart.

Bars: 1m regular-session bars (execution), 15m bars anchored at the session open, daily bars from the 1m bars.
Every decision at time t uses only bars that have closed by t."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(ASPS / "data_expansion"))
import bars as B  # noqa: E402

LAB5 = ASPS / "dev/data/cache/lab5"
SYMS = ("SPY", "QQQ")
NS_MIN = 60_000_000_000

P = dict(daily_fractal=2, m15_fractal=1, atr_n=14, or_bars=2, window_first_end_min=45, window_last_end_min=300,
         window_last_end_min_early=120, min_pullback_atr=0.20, stop_buf_atr15=0.10, risk_min_atr=0.15,
         risk_max_atr=0.60, room_min=1.5, reach_range_atr=1.0, reach_move_atr=0.60, ref_lookback=60,
         time_exit_before_close_min=5, warmup_sessions=60, entry_slip=0.02, exit_slip=0.02, trade_through=0.01,
         cost_stress=0.04, cost_base=0.02)
# window: trigger bar end between open + 45 min (10:15) and open + 300 min (14:30); early close: open + 120 (11:30)


def wilder(h, l, c, n=14):
    tr = np.maximum(h - l, np.maximum(np.abs(h - np.r_[np.nan, c[:-1]]), np.abs(l - np.r_[np.nan, c[:-1]])))
    tr[0] = h[0] - l[0]
    a = np.full(len(tr), np.nan)
    if len(tr) >= n:
        a[n - 1] = np.nanmean(tr[:n])
        for i in range(n, len(tr)):
            a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    return a


def fractals(h, l, k):
    """Swing highs/lows k/k: high > the k previous highs and >= the k next highs (lows mirrored).
    Bar i is confirmed when bar i+k has closed."""
    n = len(h)
    sh = np.zeros(n, bool)
    sl = np.zeros(n, bool)
    for i in range(k, n - k):
        if h[i] > h[i - k:i].max() and h[i] >= h[i + 1:i + k + 1].max():
            sh[i] = True
        if l[i] < l[i - k:i].min() and l[i] <= l[i + 1:i + k + 1].min():
            sl[i] = True
    return sh, sl


@dataclass
class Inst:
    sym: str
    sess: pd.DataFrame
    m: dict            # 1m arrays: t0 (ns), o, h, l, c, s
    b: dict            # 15m arrays: t0, t1, o, h, l, c, s, mi0 (first minute index), mi1 (last minute index)
    d: dict            # daily arrays per session: o, h, l, c
    atr_d: np.ndarray  # per session (through that session)
    atr15: np.ndarray  # per 15m bar
    first_bar: np.ndarray   # per session: first 15m bar index (-1 if none)
    last_bar: np.ndarray
    eligible: np.ndarray    # per session: not reserved, complete, past warm-up
    t_exit: np.ndarray      # per session: time-exit minute start (ns)
    t_close: np.ndarray
    t_open: np.ndarray
    mirrored: bool = False


# ===================================================================== data
def read_minutes(sym, years=range(2016, 2022)):
    if sym not in SYMS or any(y < 2016 or y > 2021 for y in years):
        raise PermissionError("DSC development data: SPY/QQQ 2016-2021 only")
    x = pd.concat([pd.read_csv(LAB5 / f"{sym}_sip_split_1m_{y}.csv.gz", index_col="start") for y in years])
    x.index = pd.to_datetime(x.index, utc=True)
    return x.sort_index()[["open", "high", "low", "close"]]


def make_inst(sym, sess, minutes, reserved_dates=(), warmup=None) -> Inst:
    """minutes: DataFrame indexed by tz-aware minute start (open, high, low, close)."""
    warmup = P["warmup_sessions"] if warmup is None else warmup
    t = pd.DatetimeIndex(minutes.index).as_unit("ns").asi8
    so = pd.DatetimeIndex(sess["open"]).as_unit("ns").asi8
    sc = pd.DatetimeIndex(sess["close"]).as_unit("ns").asi8
    pos = np.searchsorted(so, t, side="right") - 1
    ok = (pos >= 0)
    ok[ok] &= t[ok] < sc[pos[ok]]
    t, s = t[ok], pos[ok]
    o, h, l, c = (minutes[k].to_numpy(float)[ok] for k in ("open", "high", "low", "close"))
    m = dict(t0=t, o=o, h=h, l=l, c=c, s=s)
    # 15m bars anchored at the open
    k = (t - so[s]) // (15 * NS_MIN)
    key = s.astype(np.int64) * 1000 + k
    brk = np.r_[0, np.flatnonzero(np.diff(key)) + 1]
    end = np.r_[brk[1:], len(t)] - 1
    bs, bk = s[brk], k[brk]
    b = dict(t0=so[bs] + bk * 15 * NS_MIN, s=bs, mi0=brk, mi1=end,
             o=o[brk], h=np.maximum.reduceat(h, brk), l=np.minimum.reduceat(l, brk), c=c[end])
    b["t1"] = np.minimum(b["t0"] + 15 * NS_MIN, sc[bs])
    nS = len(sess)
    first_bar = np.full(nS, -1)
    last_bar = np.full(nS, -1)
    for i in range(len(bs) - 1, -1, -1):
        first_bar[bs[i]] = i
    for i in range(len(bs)):
        last_bar[bs[i]] = i
    nb = np.bincount(bs, minlength=nS)
    expect = np.ceil((sc - so) / (15 * NS_MIN)).astype(int)
    complete = nb == expect
    d = {kk: np.full(nS, np.nan) for kk in ("o", "h", "l", "c")}
    have = first_bar >= 0
    for kk, arr, f in (("h", b["h"], np.max), ("l", b["l"], np.min)):
        for si in np.flatnonzero(have):
            d[kk][si] = f(arr[first_bar[si]:last_bar[si] + 1])
    d["o"][have] = b["o"][first_bar[have]]
    d["c"][have] = b["c"][last_bar[have]]
    atr_d = wilder(*(pd.Series(d[kk]).ffill().to_numpy() for kk in ("h", "l", "c")), P["atr_n"])
    atr15 = wilder(b["h"], b["l"], b["c"], P["atr_n"])
    reserved = sess.index.isin(pd.DatetimeIndex(list(reserved_dates)))
    eligible = complete & ~reserved & (np.arange(nS) >= warmup)
    t_exit = sc - P["time_exit_before_close_min"] * NS_MIN
    return Inst(sym, sess, m, b, d, atr_d, atr15, first_bar, last_bar, eligible, t_exit, sc, so)


def mirror(I: Inst) -> Inst:
    m = dict(I.m, o=-I.m["o"], h=-I.m["l"], l=-I.m["h"], c=-I.m["c"])
    b = dict(I.b, o=-I.b["o"], h=-I.b["l"], l=-I.b["h"], c=-I.b["c"])
    d = dict(o=-I.d["o"], h=-I.d["l"], l=-I.d["h"], c=-I.d["c"])
    return Inst(I.sym, I.sess, m, b, d, I.atr_d, I.atr15, I.first_bar, I.last_bar, I.eligible, I.t_exit, I.t_close,
                I.t_open, mirrored=not I.mirrored)


def load(sym, reserved=True) -> Inst:
    sess = B.sessions()
    res = pd.DatetimeIndex(pd.read_csv(ASPS / "dev/replay_reserved_sessions_2016_2021.csv").session) if reserved else ()
    return make_inst(sym, sess, read_minutes(sym), res)


# ===================================================================== daily context (spec §2; bullish form)
def daily_context(I: Inst) -> np.ndarray:
    """ok[s]: bullish daily context for session s, from daily bars through s-1 (HTC D1 and C2)."""
    h, l, c = I.d["h"], I.d["l"], I.d["c"]
    k = P["daily_fractal"]
    hh = np.nan_to_num(h, nan=-np.inf)
    ll = np.nan_to_num(l, nan=np.inf)
    sh, sl = fractals(hh, ll, k)
    shi, sli = np.flatnonzero(sh), np.flatnonzero(sl)
    nS = len(h)
    ok = np.zeros(nS, bool)
    for s in range(1, nS):
        x = s - 1
        a = shi[shi + k <= x]
        if len(a) == 0:
            continue
        seg = hh[a[-1]:x + 1]
        hs = a[-1] + int(np.argmax(seg))
        H = seg.max()
        pl = sli[(sli + k <= x) & (sli < hs)]
        if len(pl) < 2:
            continue
        PL, PL0 = ll[pl[-1]], ll[pl[-2]]
        shp = a[a < pl[-1]]
        if len(shp) == 0:
            continue
        SHp = hh[shp[-1]]
        ok[s] = (PL > PL0) and (H > SHp) and np.all(c[hs:x + 1] >= PL)
    return ok


def session_momentum(I: Inst) -> tuple:
    """Bullish opening momentum per session (spec §3) and the opening range (ORH, ORL)."""
    nS = len(I.sess)
    ok = np.zeros(nS, bool)
    orh = np.full(nS, np.nan)
    orl = np.full(nS, np.nan)
    for s in range(1, nS):
        j0 = I.first_bar[s]
        if j0 < 0 or I.last_bar[s] < j0 + P["or_bars"] - 1:
            continue
        jj = slice(j0, j0 + P["or_bars"])
        orh[s], orl[s] = I.b["h"][jj].max(), I.b["l"][jj].min()
        c10 = I.b["c"][j0 + P["or_bars"] - 1]
        pc = I.d["c"][s - 1]
        ok[s] = np.isfinite(pc) and (c10 > pc) and (c10 > (orh[s] + orl[s]) / 2)
    return ok, orh, orl


def references(I: Inst, s: int, above: float):
    """Nearest unreached daily reference strictly above `above` (spec §5): prior-day high and confirmed daily swing
    highs of the last 60 sessions (confirmed by s-1)."""
    h = np.nan_to_num(I.d["h"], nan=-np.inf)
    k = P["daily_fractal"]
    lo = max(0, s - P["ref_lookback"])
    lv = [h[s - 1]]
    for i in range(max(k, lo), s - 1 - k + 1):
        if h[i] > h[i - k:i].max() and h[i] >= h[i + 1:i + k + 1].max():
            lv.append(h[i])
    lv = np.array([v for v in lv if v > above])
    return float(lv.min()) if len(lv) else None


# ===================================================================== recognition (spec §4, §7)
def scan(I: Inst, use_daily=True, use_session=True, ctx=None, mom=None, ctx_opp=None):
    """Every trigger (one per distinct opportunity), with the target and the fill checks. Returns a list of dicts."""
    ctx = daily_context(I) if ctx is None else ctx
    if ctx_opp is None and use_daily:
        ctx_opp = daily_context(mirror(I))
    mom_ok, orh, orl = session_momentum(I) if mom is None else mom
    b = I.b
    out = []
    for s in np.flatnonzero(I.eligible):
        if s < 1 or not np.isfinite(orl[s]) or not np.isfinite(I.atr_d[s - 1]):
            continue
        if (use_daily and not ctx[s]) or (use_session and not mom_ok[s]):
            continue
        if use_daily and ctx_opp is not None and ctx_opp[s]:
            continue                                    # conflicting daily structure (§13): no trade either way
        j0, j1 = I.first_bar[s], I.last_bar[s]
        early = (I.t_close[s] - I.t_open[s]) < 390 * NS_MIN
        w_lo = I.t_open[s] + P["window_first_end_min"] * NS_MIN
        w_hi = I.t_open[s] + (P["window_last_end_min_early"] if early else P["window_last_end_min"]) * NS_MIN
        A = I.atr_d[s - 1]
        IH, ihj = -np.inf, -1
        consumed = set()
        for j in range(j0, j1 + 1):
            if j >= j0 + P["or_bars"] and b["l"][j] < orl[s]:
                break                                   # opening range lost: no further triggers this session
            if b["h"][j] > IH:
                IH, ihj = b["h"][j], j
                continue
            if b["t1"][j] < w_lo or b["t1"][j] > w_hi or ihj in consumed:
                continue
            K = None
            for i in range(j - 1, ihj, -1):            # latest confirmed 1/1 swing high after IH (confirmed by j)
                if i + 1 <= j and b["h"][i] > b["h"][i - 1] and b["h"][i] >= b["h"][i + 1] and b["h"][i] < IH:
                    K = b["h"][i]
                    break
            if K is None:
                continue
            PB = b["l"][ihj + 1:j + 1].min()
            if not (b["c"][j] > K and b["c"][j] < IH and PB > orl[s] and IH - PB >= P["min_pullback_atr"] * A):
                continue
            consumed.add(ihj)
            sig = dict(sym=I.sym, direction="bear" if I.mirrored else "bull", s=int(s), j=int(j), ihj=int(ihj),
                       trig_end=int(b["t1"][j]), IH=float(IH), PB=float(PB), K=float(K), ORL=float(orl[s]),
                       sess_high=float(b["h"][j0:j + 1].max()), sess_low=float(b["l"][j0:j + 1].min()),
                       atr_d=float(A), atr15=float(I.atr15[j]),
                       stop=float(PB - P["stop_buf_atr15"] * I.atr15[j]))
            sig["T"] = references(I, s, sig["sess_high"])
            out.append(entry_check(I, sig))
    return out


def entry_check(I: Inst, sig: dict) -> dict:
    """Fill and the checks at the fill (spec §4-§5, §13): the structural stop is never moved to satisfy room or
    reachability; a setup that fails any check is not traded."""
    sig = dict(sig)
    if sig["T"] is None:
        sig["status"] = "no_target"
        return sig
    e = int(np.searchsorted(I.m["t0"], sig["trig_end"], side="left"))
    if e >= len(I.m["t0"]) or I.m["s"][e] != sig["s"]:
        sig["status"] = "no_entry_bar"
        return sig
    o = I.m["o"][e]
    T, S, A = sig["T"], sig["stop"], sig["atr_d"]
    sig.update(e=e, entry_time=int(I.m["t0"][e]))
    if o >= T or o <= S:
        sig["status"] = "cancel_gap"
        return sig
    fill = o + P["entry_slip"]
    risk = fill - S
    sig.update(fill=float(fill), risk=float(risk), risk_atr=float(risk / A), room_R=float((T - fill) / risk),
               day_range_atr=float((max(T, sig["sess_high"]) - sig["sess_low"]) / A), move_atr=float((T - fill) / A))
    chk = [("risk_band_fail", P["risk_min_atr"] <= sig["risk_atr"] <= P["risk_max_atr"]),
           ("room_fail", sig["room_R"] >= P["room_min"]),
           ("reach_range_fail", sig["day_range_atr"] <= P["reach_range_atr"]),
           ("reach_move_fail", sig["move_atr"] <= P["reach_move_atr"])]
    sig["status"] = next((name for name, passed in chk if not passed), "entry_ok")
    return sig


# ===================================================================== management and exits (spec §6, §13)
def simulate(I: Inst, sig: dict, control=None, cost=None) -> dict:
    """Execute an entry_ok signal (or a control: dict(e, j, atr_d, atr15, risk_atr, target_R)).
    Structural stop: moves only to a confirmed 15m swing low formed after entry (1/1, confirmed when the next bar
    closes) once a later 15m bar closes above the highest high from the entry bar through that low; new stop = low -
    0.10 ATR15 (ATR15 at the trigger bar); never down; effective from the next minute. Exits: stop (stop-first on an
    ambiguous minute, gap-through at the open), target limit (needs $0.01 trade-through; a gap above fills at T),
    time exit at the open of the minute 5 minutes before the close."""
    cost = P["cost_stress"] if cost is None else cost
    m, b = I.m, I.b
    if control is None:
        e, j, fill, S, T, A15 = sig["e"], sig["j"], sig["fill"], sig["stop"], sig["T"], sig["atr15"]
    else:
        e, j, A15 = control["e"], control["j"], control["atr15"]
        fill = m["o"][e] + P["entry_slip"]
        risk = control["risk_atr"] * control["atr_d"]
        S, T = fill - risk, fill + control["target_R"] * risk
    risk = fill - S
    s = int(m["s"][e])
    jl = I.last_bar[s]
    stop, n_adj = S, 0
    events = []                       # (effective time ns, new stop)
    pend = []                         # pending swing lows: (p, ref high)
    for q in range(j + 1, jl + 1):    # 15m bars from the entry bar; events computed causally at each bar close
        p = q - 1
        if p >= j + 1 and b["l"][p] < b["l"][p - 1] and b["l"][p] <= b["l"][q]:
            pend.append((p, b["h"][j + 1:p + 1].max()))
        keep = []
        for (pp, ref) in pend:
            if q >= pp + 1 and b["c"][q] > ref:
                events.append((int(b["t1"][q]), float(b["l"][pp] - P["stop_buf_atr15"] * A15)))
            else:
                keep.append((pp, ref))
        pend = keep
    events.sort()
    ev = 0
    mfe = mae = 0.0
    ambiguous = False
    hist = [(int(m["t0"][e]), float(S))]
    exit_px = reason = None
    i = e
    n = len(m["t0"])
    while i < n and m["s"][i] == s:
        t0 = m["t0"][i]
        o, h, l = m["o"][i], m["h"][i], m["l"][i]
        if t0 >= I.t_exit[s]:
            exit_px, reason = o - P["exit_slip"], "time"
            break
        while ev < len(events) and events[ev][0] <= t0:
            if events[ev][1] > stop:
                stop = events[ev][1]
                n_adj += 1
                hist.append((int(events[ev][0]), stop))
            ev += 1
        if i > e and o <= stop:
            exit_px, reason = o - P["exit_slip"], "stop_gap"
            break
        if i > e and o >= T + P["trade_through"]:
            exit_px, reason = T, "target_gap"
            break
        mfe, mae = max(mfe, (h - fill) / risk), min(mae, (l - fill) / risk)
        if l <= stop:
            ambiguous = h >= T + P["trade_through"]
            exit_px, reason = min(stop, o) - P["exit_slip"], ("stop" if stop == S else "structural_stop")
            break
        if h >= T + P["trade_through"]:
            exit_px, reason = T, "target"
            break
        i += 1
    if exit_px is None:
        i -= 1
        exit_px, reason = m["c"][i] - P["exit_slip"], "session_end"
    gross = exit_px - fill
    out = dict(sig) if control is None else {"sym": I.sym, "direction": "bear" if I.mirrored else "bull"}
    out.update(status="trade", s=s, entry_time=int(m["t0"][e]), exit_time=int(m["t0"][i] + NS_MIN), fill=float(fill),
               stop0=float(S), T=float(T), risk=float(risk), exit_px=float(exit_px), exit_reason=reason,
               R=float((gross - cost) / risk), R_base=float((gross - P["cost_base"]) / risk), R_gross=float(gross / risk),
               cost_R=float(cost / risk), mfe_R=float(mfe), mae_R=float(mae), n_stop_adj=int(n_adj),
               ambiguous=bool(ambiguous), hold_min=int((m["t0"][i] - m["t0"][e]) // NS_MIN), stops_hist=hist)
    return out


PRICE_FIELDS = ("IH", "PB", "K", "ORL", "sess_high", "sess_low", "stop", "T", "fill", "stop0", "exit_px")


def realize(rec: dict, mirrored: bool) -> dict:
    """Report a mirrored (bearish) record in real prices."""
    if not mirrored:
        return rec
    r = dict(rec)
    for k in PRICE_FIELDS:
        if r.get(k) is not None:
            r[k] = -r[k]
    if "stops_hist" in r:
        r["stops_hist"] = [(t, -v) for t, v in r["stops_hist"]]
    return r


# ===================================================================== books
def portfolio(trades: pd.DataFrame) -> pd.DataFrame:
    """One open DSC position per instrument (spec §7); SPY and QQQ may be open together."""
    if len(trades) == 0:
        return trades
    t = trades.sort_values(["entry_time", "sym", "trig_end"])
    busy = {}
    keep = []
    for idx, r in t.iterrows():
        if busy.get(r["sym"], -1) > r["entry_time"]:
            continue
        busy[r["sym"]] = r["exit_time"]
        keep.append(idx)
    return t.loc[keep]


def run_all(insts: dict, use_daily=True, use_session=True):
    """All signals and trades for both directions. Returns (signals DataFrame, trades DataFrame)."""
    sigs, trades = [], []
    for sym, I in insts.items():
        for J in (I, mirror(I)):
            for sg in scan(J, use_daily, use_session):
                sigs.append(realize(sg, J.mirrored))
                if sg["status"] == "entry_ok":
                    trades.append(realize(simulate(J, sg), J.mirrored))
    S = pd.DataFrame(sigs)
    T = pd.DataFrame(trades)
    if len(T):
        T["year"] = [int(insts[r.sym].sess.index[r.s].year) for r in T.itertuples()]
        T["entry_hour"] = pd.to_datetime(T["entry_time"], utc=True).dt.tz_convert(B.TZ).dt.hour
    return S, T
