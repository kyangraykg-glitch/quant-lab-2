"""Setup B (trend-line bounce) and Setup C (break of the last lower high), docs/rules_lab3.md v1.1.

Longs are coded; shorts run the long rules on mirrored bars (every price negated, high <-> low),
exactly as Lab 2 does, and prices are negated back on output. Everything is evaluated at the
close of a 15m bar using only bars whose `end` is at or before that close. The detector stops at
the signal and the next-open entry price: no exit, cost or outcome is computed here.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from lab2.config import ns
from lab2.detector import _hour_bucket, mirror
from lab2.indicators import atr
from lab2.pivots import find_pivots, trend_up

IDLE, PENDING, IN_TRADE = 0, 1, 2
NONE = np.nan


@dataclass
class Params:
    setup: str                 # "B" or "C"
    swing_n: int
    trend_filter: bool
    hl_cancel: str             # "close" or "wick"
    line_min_gap_bars: int
    touch_atr: float
    buffer_atr: float
    stop_offset_atr: float
    min_target_r: float
    expiry_bars: int
    atr_length: int
    replace_on_new_touch: bool
    consolidation_bars_1h: int
    consolidation_atr_mult: float
    trend_timeframes: tuple = ("1h",)      # v1.2: 1h only; the 4h is a tag
    c_min_bars_after_confirm: int = 1      # v1.2: C cannot trigger on the confirming bar

    @classmethod
    def from_cfg(cls, cfg, setup: str) -> "Params":
        s = "lab3.setups."
        return cls(setup, cfg[s + "swing_n"], bool(cfg[s + "trend_filter"]), cfg[s + f"hl_cancel.{setup}"],
                   cfg[s + "line_min_gap_bars"], cfg[s + "touch_atr"], cfg[s + "buffer_atr"],
                   cfg[s + "stop_offset_atr"], cfg[s + "min_target_r"], cfg[s + "expiry_bars"],
                   cfg["atr.length"], bool(cfg[s + "replace_on_new_touch"]),
                   cfg["lab3.tags.consolidation_bars_1h"], cfg["lab3.tags.consolidation_atr_mult"],
                   tuple(cfg[s + "trend_timeframes"]), int(cfg[s + "c_min_bars_after_pullback_confirm"]))


def _line_value(line, t):
    i1, p1, i2, p2 = line
    return p2 + (p2 - p1) / (i2 - i1) * (t - i2)


def run(b15: pd.DataFrame, b1h: pd.DataFrame, b4h: pd.DataFrame, p: Params, direction: str,
        symbol: str = "", exit_ns_fn=None) -> dict:
    """One setup, one symbol, one direction. exit_ns_fn(signal) -> exit time (ns) keeps the book
    busy until then (one trade at a time); None returns to idle at every signal.
    Returns 'signals', 'setups' (every pending setup with its fate), 'notes' (counters) and
    'state' (per-bar frame, for the causality check)."""
    sign = 1.0 if direction == "long" else -1.0
    real15 = b15
    if direction == "short":
        b15, b1h, b4h = mirror(b15), mirror(b1h), mirror(b4h)
    n_sw = p.swing_n
    h1, l1 = find_pivots(b1h, n_sw)
    h4, l4 = find_pivots(b4h, n_sw)
    h15, l15 = find_pivots(b15, n_sw)

    o = b15["open"].to_numpy(float)
    hi = b15["high"].to_numpy(float)
    lo = b15["low"].to_numpy(float)
    cl = b15["close"].to_numpy(float)
    end = ns(b15["end"])
    a15 = atr(b15, p.atr_length)
    first = b15["session"].ne(b15["session"].shift()).to_numpy()
    end1h = ns(b1h["end"])
    hi1h, lo1h = b1h["high"].to_numpy(float), b1h["low"].to_numpy(float)
    a1h = atr(b1h, p.atr_length)
    n = len(cl)
    tol, buf = p.touch_atr, p.buffer_atr

    st_t1 = np.zeros(n, bool); st_t4 = np.zeros(n, bool)
    st_HL = np.full(n, NONE); st_lvl = np.full(n, NONE); st_line = np.full(n, NONE)
    st_state = np.zeros(n, np.int8)

    signals, setups = [], []
    notes = {"touch_no_resistance_above": 0, "touch_ignored_while_pending_other_line": 0,
             "touch_ignored_no_trend_or_hl": 0, "c_pullback_ignored_no_trend_or_hl": 0,
             "c_pullback_ignored_reentry_rule": 0, "c_trigger_blocked_on_confirm_bar": 0}
    state, pend = IDLE, None
    busy_until = -1
    cur_line, cur_dead = None, False
    used_L = {}            # Setup C, Q11: pivot index of L -> {"exit_ns", "closed_below"}

    for t in range(n):
        e, c, A = end[t], cl[t], a15[t]
        t1, t4 = trend_up(h1, l1, e), trend_up(h4, l4, e)
        st_t1[t], st_t4[t] = t1, t4
        tf_ok = {"1h": t1, "4h": t4}
        trend_ok = all(tf_ok[k] for k in p.trend_timeframes) if p.trend_filter else True
        kl1 = l1.known(e)
        HL = l1.price[kl1 - 1] if kl1 else NONE
        st_HL[t] = HL
        hl_bad = (not np.isfinite(HL)) or ((c < HL) if p.hl_cancel == "close" else (lo[t] < HL))
        k15h, k15l = h15.known(e), l15.known(e)

        # --- Setup B: the current line (last two confirmed 15m swing lows) and its drop state
        lv = NONE
        if p.setup == "B":
            line = None
            if k15l >= 2:
                i1, i2 = int(l15.idx[k15l - 2]), int(l15.idx[k15l - 1])
                p1, p2 = l15.price[k15l - 2], l15.price[k15l - 1]
                if p2 > p1 and i2 - i1 >= p.line_min_gap_bars:
                    line = (i1, p1, i2, p2)
            if line != cur_line:
                cur_line, cur_dead = line, False
            if cur_line is not None:
                lv = _line_value(cur_line, t)
                if np.isfinite(A) and c < lv - tol * A:
                    cur_dead = True          # dead for good (rule 3.4)
            st_line[t] = lv if (cur_line is not None and not cur_dead) else NONE

        # --- Setup C, Q11 bookkeeping: a close back below a used L after its exit
        if p.setup == "C":
            for j2, u in used_L.items():
                if not u["closed_below"] and e > u["exit_ns"] and c < u["L"]:
                    u["closed_below"], u["closed_below_ns"] = True, e

        if state == IN_TRADE:
            if e >= busy_until:
                state = IDLE
            else:
                st_state[t] = state
                continue

        # 1. cancel checks
        if state == PENDING:
            reason = None
            if hl_bad:
                reason = "hl_break"
            elif not trend_ok:
                reason = "trend_lost"
            elif p.setup == "B" and np.isfinite(A) and c < _line_value(pend["line"], t) - tol * A:
                reason = "line_drop"
            elif p.setup == "C" and k15h and int(h15.idx[k15h - 1]) != pend["j2"]:
                reason = "new_swing_high"
            elif t - pend["bar"] >= p.expiry_bars:
                reason = "expired"
            if reason:
                pend["fate"], pend["end_ns"] = reason, e
                state, pend = IDLE, None

        # 2. new-setup checks
        if p.setup == "B" and cur_line is not None and not cur_dead and np.isfinite(A):
            i2 = cur_line[2]
            if t > i2 + n_sw and abs(lo[t] - lv) <= tol * A and c > lv:          # a touch (Q5)
                R = h15.price[k15h - 1] if k15h else NONE
                r_ok = np.isfinite(R) and R > c                                   # Q6
                if not r_ok:
                    notes["touch_no_resistance_above"] += 1
                elif state == IDLE:
                    if trend_ok and not hl_bad:
                        pend = {"setup": "B", "bar": t, "start_ns": e, "line": cur_line, "touch_bar": t,
                                "touch_low": lo[t], "level": R, "level_bar": int(h15.idx[k15h - 1]),
                                "fate": None, "end_ns": None}
                        setups.append(pend)
                        state = PENDING
                    else:
                        notes["touch_ignored_no_trend_or_hl"] += 1
                elif state == PENDING and pend["touch_bar"] != t:
                    if pend["line"] == cur_line and p.replace_on_new_touch:       # Q7: replace
                        pend["fate"], pend["end_ns"] = "replaced", e
                        pend = {"setup": "B", "bar": t, "start_ns": e, "line": cur_line, "touch_bar": t,
                                "touch_low": lo[t], "level": R, "level_bar": int(h15.idx[k15h - 1]),
                                "fate": None, "end_ns": None}
                        setups.append(pend)
                    else:
                        notes["touch_ignored_while_pending_other_line"] += 1

        if p.setup == "C" and state == IDLE and k15l and l15.confirmed_ns[k15l - 1] == e and k15h >= 2:
            j1, j2 = int(h15.idx[k15h - 2]), int(h15.idx[k15h - 1])
            Hp, L = h15.price[k15h - 2], h15.price[k15h - 1]
            ipl = int(l15.idx[k15l - 1])
            if L < Hp and ipl > j2:                                               # Q9
                u = used_L.get(j2)
                reentry_ok = u is None or (u["closed_below"] and l15.start_ns[k15l - 1] >= u["exit_ns"]
                                           and u["closed_below_ns"] <= e)        # Q11
                if not reentry_ok:
                    notes["c_pullback_ignored_reentry_rule"] += 1
                elif trend_ok and not hl_bad:
                    pend = {"setup": "C", "bar": t, "start_ns": e, "j1": j1, "j2": j2, "H_prev": Hp,
                            "level": L, "level_bar": j2, "pullback_pivot_bar": ipl, "fate": None, "end_ns": None}
                    setups.append(pend)
                    state = PENDING
                else:
                    notes["c_pullback_ignored_no_trend_or_hl"] += 1

        # 3. trigger
        if state == PENDING and np.isfinite(A) and c > pend["level"] + buf * A and p.setup == "C" \
                and t - pend["bar"] < p.c_min_bars_after_confirm:
            notes["c_trigger_blocked_on_confirm_bar"] += 1
        if state == PENDING and np.isfinite(A) and c > pend["level"] + buf * A and \
                (t > pend["touch_bar"] if p.setup == "B" else t - pend["bar"] >= p.c_min_bars_after_confirm):
            sig = _signal(t, pend, A, p, real15, b15, o, lo, cl, first, h1, end1h, hi1h, lo1h, a1h, sign,
                          direction, symbol, t1, t4, HL, e, a15)
            signals.append(sig)
            pend["fate"], pend["end_ns"] = "signal", e
            exit_ns = e
            if exit_ns_fn is not None and sig["skip_reason"] == "":
                busy_until = exit_ns = exit_ns_fn(sig)
                state = IN_TRADE
            else:
                state = IDLE
            if p.setup == "C":
                used_L[pend["j2"]] = {"L": pend["level"], "exit_ns": exit_ns, "closed_below": False,
                                      "closed_below_ns": None}
            pend = None
        st_lvl[t] = pend["level"] if pend is not None else NONE
        st_state[t] = state

    tz = real15["end"].dt.tz
    frame = pd.DataFrame({"trend_1h": st_t1, "trend_4h": st_t4, "HL": sign * st_HL, "level": sign * st_lvl,
                          "line": sign * st_line, "state": st_state},
                         index=pd.DatetimeIndex(end, tz="UTC").tz_convert(tz))
    out_setups = []
    for s in setups:
        d = {"setup": s["setup"], "symbol": symbol, "direction": direction,
             "start_time": pd.Timestamp(s["start_ns"], tz="UTC").tz_convert(tz), "start_ns": int(s["start_ns"]),
             "level": sign * s["level"], "fate": s["fate"] or "open_at_end",
             "end_time": pd.Timestamp(s["end_ns"], tz="UTC").tz_convert(tz) if s["end_ns"] else pd.NaT}
        out_setups.append(d)
    return {"signals": signals, "setups": out_setups, "notes": notes, "state": frame,
            "pivots_15m": (h15, l15), "pivots_1h": (h1, l1), "pivots_4h": (h4, l4), "sign": sign}


def _signal(t, pend, A, p, real15, b15, o, lo, cl, first, h1, end1h, hi1h, lo1h, a1h, sign, direction,
            symbol, t1, t4, HL, e, a15):
    c = cl[t]
    kh1 = h1.known(e)
    above = np.flatnonzero(h1.price[:kh1] > c) if kh1 else np.zeros(0, int)
    T = h1.price[above[-1]] if len(above) else NONE                         # Q2: Lab 2's T
    if p.setup == "B":
        stop = pend["touch_low"] - p.stop_offset_atr * A
        extreme = pend["touch_low"]
    else:
        extreme = lo[pend["j1"]:t + 1].min()                                   # P, rule 4.3
        stop = extreme - p.stop_offset_atr * A
    has_next = t + 1 < len(o)
    o_next = o[t + 1] if has_next else np.nan
    tr = (T - o_next) / (o_next - stop) if (has_next and np.isfinite(T) and o_next > stop) else NONE
    skip = ("no_next_bar" if not has_next else "no_target" if not np.isfinite(T)
            else "open_beyond_stop" if o_next <= stop else "open_beyond_target" if o_next >= T
            else "target_under_min_r" if tr < p.min_target_r else "")
    sig_end = real15["end"].iloc[t]
    tz = sig_end.tz
    sig_open = sig_end.normalize() + pd.Timedelta(hours=9, minutes=30)
    ts = lambda x: pd.Timestamp(int(x), tz="UTC").tz_convert(tz)
    # consolidation tag: last 8 completed 1h bars
    kk = int(np.searchsorted(end1h, e, side="right"))
    m = p.consolidation_bars_1h
    consol = bool(kk >= m and np.isfinite(a1h[kk - 1]) and
                  hi1h[kk - m:kk].max() - lo1h[kk - m:kk].min() < p.consolidation_atr_mult * a1h[kk - 1])
    level = pend["level"]
    gap_trigger = bool(first[t] and o[t] > level + p.buffer_atr * A)
    out = {
        "setup": p.setup, "symbol": symbol, "direction": direction,
        "pending_time": ts(pend["start_ns"]), "signal_time": sig_end, "signal_bar": t,
        "entry_time": b15.index[t + 1] if has_next else pd.NaT, "entry_open": sign * o_next,
        "trigger_level": sign * level, "support": sign * level,   # 'support' = level key for episodes
        "level_time": real15.index[pend["level_bar"]],
        "target": sign * T, "invalidation": sign * HL, "stop": sign * stop, "stop_extreme": sign * extreme,
        "atr15": A, "buffer": p.buffer_atr * A, "risk_at_open": o_next - stop if has_next else NONE,
        "target_r_at_open": tr, "skip_reason": skip,
        "entry_position_pct": 100.0 * (o_next - stop) / (T - stop) if (has_next and np.isfinite(T) and T > stop) else NONE,
        "gap_trigger": gap_trigger, "consolidation": consol,
        "trend_1h": bool(t1), "trend_4h": bool(t4),
        "weekday": sig_end.day_name(), "signal_slot": (sig_end - pd.Timedelta(minutes=15)).strftime("%H:%M"),
        "hour_bucket": _hour_bucket(sig_end - pd.Timedelta(minutes=1), sig_open), "year": sig_end.year,
    }
    if p.setup == "B":
        i1, p1, i2, p2 = pend["line"]
        tb = pend["touch_bar"]
        cnt = 2
        for i in range(i2 + 1, tb + 1):
            v = _line_value(pend["line"], i)
            if np.isfinite(a15[i]) and abs(lo[i] - v) <= p.touch_atr * a15[i] and cl[i] > v:
                cnt += 1
        out.update({"touch_time": real15["end"].iloc[tb], "touch_bar": tb, "line_i1": i1, "line_i2": i2,
                    "line_p1": sign * p1, "line_p2": sign * p2,
                    "line_t1": real15.index[i1], "line_t2": real15.index[i2],
                    "line_at_touch": sign * _line_value(pend["line"], tb), "line_touches": cnt,
                    "gap_touch": bool(first[tb])})
        out["gap_flag"] = gap_trigger or out["gap_touch"]
    else:
        out.update({"touch_time": pd.NaT, "line_touches": np.nan, "gap_touch": False, "gap_flag": gap_trigger,
                    "H_prev": sign * pend["H_prev"], "H_prev_time": real15.index[pend["j1"]],
                    "pullback_low_time": real15.index[pend["pullback_pivot_bar"]],
                    "pullback_low_pivot": sign * lo[pend["pullback_pivot_bar"]]})
    return out
