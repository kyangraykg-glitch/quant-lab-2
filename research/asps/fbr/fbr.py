"""FBR: intraday failed-breakout reversal (FBR_STRATEGY_SPEC.md as corrected in §11; frozen terms in fbr_contract.json).
SPY and QQQ, both directions.

The code is written for the LONG case (a failed breakdown below a lower level); the short case (a failed upside break)
is the same code on the exactly price-mirrored instrument (p -> -p, highs and lows swapped), as in DSC.

Every decision uses only bars closed at the decision time. A trigger is evaluated at the close of a 5m bar; the order
is a market order at the next 1m open; every qualification check is recomputed at that actual fill."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(ASPS / "data_expansion"))
sys.path.insert(0, str(ASPS / "dsc"))
import bars as B  # noqa: E402
import dsc as D  # noqa: E402  (frozen; used read-only for wilder/fractals/daily_context)

LAB5 = ASPS / "dev/data/cache/lab5"
SYMS = ("SPY", "QQQ")
NS_MIN = 60_000_000_000

P = dict(atr_n=14, break_atr=0.05, accept_closes=2, failure_bars=12, stop_buf_atr=0.05, risk_min_atr=0.10,
         max_cost_share=0.10, room_min=1.5, pd_trigger_first_end_min=15, or_bars_min=30, trigger_last_end_min=330,
         trigger_last_end_min_early=180, time_exit_before_close_min=5, warmup_sessions=20, entry_slip=0.02,
         exit_slip=0.02, trade_through=0.01, cost_stress=0.04, cost_base=0.02, rvol_lookback=20)


@dataclass
class Inst:
    sym: str
    sess: pd.DataFrame
    m: dict                 # 1m: t0, o, h, l, c, v, s
    b5: dict                # 5m: t0, t1, o, h, l, c, s, mi0
    b15: dict               # 15m: t0, t1, o, h, l, c, s
    d: dict                 # daily per session: o, h, l, c
    atr_d: np.ndarray
    f5: np.ndarray          # per session first 5m bar index
    l5: np.ndarray
    f15: np.ndarray
    l15: np.ndarray
    eligible: np.ndarray
    t_open: np.ndarray
    t_close: np.ndarray
    t_exit: np.ndarray
    mirrored: bool = False


def read_minutes(sym, years=range(2016, 2022)):
    if sym not in SYMS or any(y < 2016 or y > 2021 for y in years):
        raise PermissionError("FBR development data: SPY/QQQ 2016-2021 only")
    x = pd.concat([pd.read_csv(LAB5 / f"{sym}_sip_split_1m_{y}.csv.gz", index_col="start") for y in years])
    x.index = pd.to_datetime(x.index, utc=True)
    return x.sort_index()[["open", "high", "low", "close", "volume"]]


def _agg(t, s, so, sc, o, h, l, c, minutes):
    k = (t - so[s]) // (minutes * NS_MIN)
    key = s.astype(np.int64) * 10000 + k
    brk = np.r_[0, np.flatnonzero(np.diff(key)) + 1]
    end = np.r_[brk[1:], len(t)] - 1
    bs, bk = s[brk], k[brk]
    t0 = so[bs] + bk * minutes * NS_MIN
    return dict(t0=t0, t1=np.minimum(t0 + minutes * NS_MIN, sc[bs]), s=bs, mi0=brk, mi1=end, o=o[brk],
                h=np.maximum.reduceat(h, brk), l=np.minimum.reduceat(l, brk), c=c[end])


def _first_last(bs, nS):
    f = np.full(nS, -1)
    la = np.full(nS, -1)
    idx = np.arange(len(bs))
    first = np.r_[True, bs[1:] != bs[:-1]]
    last = np.r_[bs[1:] != bs[:-1], True]
    f[bs[first]] = idx[first]
    la[bs[last]] = idx[last]
    return f, la


def make_inst(sym, sess, minutes, reserved_dates=(), warmup=None) -> Inst:
    warmup = P["warmup_sessions"] if warmup is None else warmup
    t = pd.DatetimeIndex(minutes.index).as_unit("ns").asi8
    so = pd.DatetimeIndex(sess["open"]).as_unit("ns").asi8
    sc = pd.DatetimeIndex(sess["close"]).as_unit("ns").asi8
    pos = np.searchsorted(so, t, side="right") - 1
    ok = pos >= 0
    ok[ok] &= t[ok] < sc[pos[ok]]
    t, s = t[ok], pos[ok]
    o, h, l, c = (minutes[k].to_numpy(float)[ok] for k in ("open", "high", "low", "close"))
    v = minutes["volume"].to_numpy(float)[ok] if "volume" in minutes else np.zeros(len(t))
    m = dict(t0=t, o=o, h=h, l=l, c=c, v=v, s=s)
    b5 = _agg(t, s, so, sc, o, h, l, c, 5)
    b15 = _agg(t, s, so, sc, o, h, l, c, 15)
    nS = len(sess)
    f5, l5 = _first_last(b5["s"], nS)
    f15, l15 = _first_last(b15["s"], nS)
    expect5 = np.ceil((sc - so) / (5 * NS_MIN)).astype(int)
    complete = np.bincount(b5["s"], minlength=nS) == expect5
    d = {k: np.full(nS, np.nan) for k in ("o", "h", "l", "c")}
    have = f5 >= 0
    d["h"][have] = np.maximum.reduceat(b5["h"], f5[have])     # bars are ordered by session: segments = sessions
    d["l"][have] = np.minimum.reduceat(b5["l"], f5[have])
    d["o"][have] = b5["o"][f5[have]]
    d["c"][have] = b5["c"][l5[have]]
    atr_d = D.wilder(*(pd.Series(d[k]).ffill().to_numpy() for k in ("h", "l", "c")), P["atr_n"])
    reserved = sess.index.isin(pd.DatetimeIndex(list(reserved_dates)))
    eligible = complete & ~reserved & (np.arange(nS) >= warmup)
    return Inst(sym, sess, m, b5, b15, d, atr_d, f5, l5, f15, l15, eligible, so, sc,
                sc - P["time_exit_before_close_min"] * NS_MIN)


def mirror(I: Inst) -> Inst:
    neg = lambda x: dict(x, o=-x["o"], h=-x["l"], l=-x["h"], c=-x["c"])
    return Inst(I.sym, I.sess, neg(I.m), neg(I.b5), neg(I.b15), dict(o=-I.d["o"], h=-I.d["l"], l=-I.d["h"], c=-I.d["c"]),
                I.atr_d, I.f5, I.l5, I.f15, I.l15, I.eligible, I.t_open, I.t_close, I.t_exit, mirrored=not I.mirrored)


def load(sym) -> Inst:
    res = pd.DatetimeIndex(pd.read_csv(ASPS / "dev/replay_reserved_sessions_2016_2021.csv").session)
    return make_inst(sym, B.sessions(), read_minutes(sym), res)


# ===================================================================== recognition (long form)
def levels_for(I: Inst, s: int):
    """Lower reference levels of session s (long form): PDL if the session opened above it; ORL from 10:00.
    Returns (pdl or None, orl, orh, or_end_time). ORL/ORH use only the opening-range bars that exist (they are used, and
    recorded, only once the opening range is complete)."""
    j0, j1 = I.f5[s], I.l5[s]
    or_end = int(I.t_open[s] + P["or_bars_min"] * NS_MIN)
    pdl = I.d["l"][s - 1] if I.d["o"][s] > I.d["l"][s - 1] else None
    jz = j0 + int(np.searchsorted(I.b5["t1"][j0:j1 + 1], or_end, side="right"))
    orl = I.b5["l"][j0:jz].min() if jz > j0 else np.nan
    orh = I.b5["h"][j0:jz].max() if jz > j0 else np.nan
    return pdl, orl, orh, or_end


def scan(I: Inst):
    """Every opportunity (episode) that produced a trigger, with the fill checks. Long form."""
    b = I.b5
    out = []
    for s in np.flatnonzero(I.eligible):
        if s < 1 or not np.isfinite(I.atr_d[s - 1]):
            continue
        A = I.atr_d[s - 1]
        exc = P["break_atr"] * A
        j0, j1 = I.f5[s], I.l5[s]
        pdl, orl, orh, or_end = levels_for(I, s)
        early = (I.t_close[s] - I.t_open[s]) < 390 * NS_MIN
        w_lo = I.t_open[s] + P["pd_trigger_first_end_min"] * NS_MIN
        w_hi = I.t_open[s] + (P["trigger_last_end_min_early"] if early else P["trigger_last_end_min"]) * NS_MIN
        retired = set()
        ep = None
        for j in range(j0, j1 + 1):
            avail = {}
            if pdl is not None and "PD" not in retired:
                avail["PD"] = pdl
            if b["t0"][j] >= or_end and "OR" not in retired:
                avail["OR"] = orl
            broken = {k: L for k, L in avail.items() if b["l"][j] <= L - exc}
            if ep is None:
                if not broken:
                    continue
                ep = dict(start=j, broken=dict(broken), E=b["l"][j], Ej=j, cnt=0)
            else:
                ep["broken"].update(broken)
                if b["l"][j] < ep["E"]:
                    ep["E"], ep["Ej"] = b["l"][j], j
            X = min(ep["broken"].values())                  # outermost broken level of the episode
            kind = min(ep["broken"], key=lambda k: ep["broken"][k])
            done = False
            if b["c"][j] > X and b["c"][j] > b["o"][j]:     # failure observed and directional control: trigger
                done = True
                if w_lo <= b["t1"][j] <= w_hi:
                    sig = dict(sym=I.sym, direction="bear" if I.mirrored else "bull", s=int(s), j=int(j),
                               trig_end=int(b["t1"][j]), level=kind, levels_broken="+".join(sorted(ep["broken"])),
                               X=float(X), E=float(ep["E"]), ep_start=int(ep["start"]), bars_from_break=int(j - ep["start"]),
                               bars_from_extreme=int(j - ep["Ej"]), atr_d=float(A),
                               stop=float(ep["E"] - P["stop_buf_atr"] * A), pdl=pdl,
                               or_known=bool(b["t1"][j] >= or_end))
                    sig.update(orl=float(orl) if sig["or_known"] else None, orh=float(orh) if sig["or_known"] else None)
                    out.append(entry_check(I, sig))
            elif b["c"][j] < X:
                ep["cnt"] += 1
                done = ep["cnt"] >= P["accept_closes"]       # accepted beyond: the level holds no failure setup
            else:
                ep["cnt"] = 0
            if not done and j - ep["start"] >= P["failure_bars"] - 1:
                done = True                                   # expired
            if done:
                retired.update(ep["broken"])
                ep = None
    return out


def destinations(I: Inst, sig: dict, fill: float):
    """Significant obstacles and confirmed internal destinations above the fill (long form), known at the trigger."""
    s, A = sig["s"], sig["atr_d"]
    j0 = I.f5[s]
    sig_lv = {"PDH": I.d["h"][s - 1], "PDL": I.d["l"][s - 1], "PDM": (I.d["h"][s - 1] + I.d["l"][s - 1]) / 2,
              "SESSION_HIGH": I.b5["h"][j0:sig["j"] + 1].max()}
    if sig["or_known"]:
        sig_lv.update(ORH=sig["orh"], ORL=sig["orl"])
    sig_lv = {k: float(v) for k, v in sig_lv.items() if np.isfinite(v) and v > fill}
    internal = []
    b = I.b15
    q0, q1 = I.f15[s], I.l15[s]
    for i in range(q0 + 1, q1):
        if b["t1"][i + 1] > sig["trig_end"]:
            break
        if b["h"][i] > b["h"][i - 1] and b["h"][i] >= b["h"][i + 1] and b["h"][i] > fill:
            internal.append(float(b["h"][i]))
    return sig_lv, internal


def entry_check(I: Inst, sig: dict) -> dict:
    """Order at the next 1m open; every check at the actual fill (spec §11). The structural stop is never moved."""
    sig = dict(sig)
    e = int(np.searchsorted(I.m["t0"], sig["trig_end"], side="left"))
    if e >= len(I.m["t0"]) or I.m["s"][e] != sig["s"] or I.m["t0"][e] >= I.t_exit[sig["s"]]:
        sig["status"] = "no_entry_bar"
        return sig
    o = I.m["o"][e]
    A, S = sig["atr_d"], sig["stop"]
    sig.update(e=int(e), entry_time=int(I.m["t0"][e]), entry_raw=float(o))
    if o <= S:
        sig["status"] = "cancel_gap_stop"
        return sig
    fill = o + P["entry_slip"]
    risk = fill - S
    sig_lv, internal = destinations(I, sig, fill)
    rem = (I.t_exit[sig["s"]] - I.m["t0"][e]) / NS_MIN
    reach = A * np.sqrt(max(rem, 0.0) / 390.0)
    sig.update(fill=float(fill), risk=float(risk), risk_atr=float(risk / A), reach_atr=float(reach / A),
               n_internal=len(internal))
    if not sig_lv:
        sig["status"] = "no_destination"
        return sig
    nk = min(sig_lv, key=sig_lv.get)
    N = sig_lv[nk]
    sig.update(obstacle=nk, obstacle_R=float((N - fill) / risk))
    if risk < P["risk_min_atr"] * A or P["cost_stress"] > P["max_cost_share"] * risk:
        sig["status"] = "risk_floor_fail"
        return sig
    if N - fill < P["room_min"] * risk:
        sig["status"] = "room_fail"                      # a significant obstacle inside 1.5R is never bypassed
        return sig
    cands = [x for x in internal if fill + P["room_min"] * risk <= x < N] + [N]
    T = min(cands)
    sig.update(T=float(T), target_kind="internal" if T < N else nk, room_R=float((T - fill) / risk),
               move_atr=float((T - fill) / A))
    if T - fill > reach:
        sig["status"] = "reach_fail"
        return sig
    sig["status"] = "entry_ok"
    return sig


# ===================================================================== management and exits
def simulate(I: Inst, sig: dict, control=None) -> dict:
    """Long form. Full position; structural stop moves only to a confirmed 15m swing low (1/1) formed in a 15m bar that
    starts at or after entry, once a later 15m bar closes above the highest high from the first such bar through that
    low; new stop = low - 0.05 ATR_d; never down; effective from the next minute. Exits: stop (stop-first on an
    ambiguous minute, gap-through at the open), target limit with $0.01 trade-through (also on a gap open), time exit at
    the open of the minute 5 minutes before the close. control: dict(e, atr_d, risk_atr, target_R)."""
    m, b = I.m, I.b15
    if control is None:
        e, fill, S, T, A = sig["e"], sig["fill"], sig["stop"], sig["T"], sig["atr_d"]
    else:
        e, A = control["e"], control["atr_d"]
        fill = m["o"][e] + P["entry_slip"]
        S = fill - control["risk_atr"] * A
        T = fill + control["target_R"] * (fill - S)
    risk = fill - S
    entry_raw = m["o"][e]
    s = int(m["s"][e])
    t_e = m["t0"][e]
    q0 = int(np.searchsorted(b["t0"], t_e, side="left"))
    ql = I.l15[s]
    events, pend = [], []
    for q in range(q0 + 1, ql + 1):
        p = q - 1                                   # candidate swing low, confirmed by the close of bar q
        if p >= 1 and b["l"][p] < b["l"][p - 1] and b["l"][p] <= b["l"][q]:
            pend.append((p, b["h"][q0:p + 1].max()))
        keep = []
        for pp, ref in pend:
            if q >= pp + 1 and b["c"][q] > ref:
                events.append((int(b["t1"][q]), float(b["l"][pp] - P["stop_buf_atr"] * A)))
            else:
                keep.append((pp, ref))
        pend = keep
    events.sort()
    stop, ev, n_adj = S, 0, 0
    mfe = mae = 0.0
    amb = False
    exit_px = exit_raw = reason = None
    i, n = e, len(m["t0"])
    while i < n and m["s"][i] == s:
        o, h, l = m["o"][i], m["h"][i], m["l"][i]
        if m["t0"][i] >= I.t_exit[s]:
            exit_raw, exit_px, reason = o, o - P["exit_slip"], "time"
            break
        while ev < len(events) and events[ev][0] <= m["t0"][i]:
            if events[ev][1] > stop:
                stop, n_adj = events[ev][1], n_adj + 1
            ev += 1
        if i > e and o <= stop:
            exit_raw, exit_px, reason = o, o - P["exit_slip"], "stop_gap"
            break
        if i > e and o >= T + P["trade_through"]:
            exit_raw, exit_px, reason = T, T, "target_gap"
            break
        mfe, mae = max(mfe, (h - fill) / risk), min(mae, (l - fill) / risk)
        if l <= stop:
            amb = h >= T + P["trade_through"]
            exit_raw = min(stop, o)
            exit_px, reason = exit_raw - P["exit_slip"], ("stop" if stop == S else "structural_stop")
            break
        if h >= T + P["trade_through"]:
            exit_raw, exit_px, reason = T, T, "target"
            break
        i += 1
    if exit_px is None:
        i -= 1
        exit_raw, exit_px, reason = m["c"][i], m["c"][i] - P["exit_slip"], "session_end"
    net = exit_px - fill
    out = dict(sig) if control is None else {"sym": I.sym, "direction": "bear" if I.mirrored else "bull"}
    out.update(status="trade", entry_time=int(t_e), exit_time=int(m["t0"][i] + NS_MIN), fill=float(fill), stop0=float(S),
               T=float(T), risk=float(risk), exit_px=float(exit_px), exit_reason=reason,
               R_gross=float((exit_raw - entry_raw) / risk), R_base=float((net - P["cost_base"]) / risk),
               R=float((net - P["cost_stress"]) / risk), cost_R=float(P["cost_stress"] / risk), mfe_R=float(mfe),
               mae_R=float(mae), n_stop_adj=int(n_adj), ambiguous=bool(amb), hold_min=int((m["t0"][i] - t_e) // NS_MIN))
    return out


PRICE_FIELDS = ("X", "E", "stop", "pdl", "orl", "orh", "fill", "T", "stop0", "exit_px", "entry_raw")


def realize(rec: dict, mirrored: bool) -> dict:
    if not mirrored:
        return rec
    r = dict(rec)
    for k in PRICE_FIELDS:
        if r.get(k) is not None:
            r[k] = -r[k]
    return r


def portfolio(trades: pd.DataFrame) -> pd.DataFrame:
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
