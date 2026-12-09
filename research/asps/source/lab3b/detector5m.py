"""Lab 3b detector: rules v1.2 Setups B and C (docs/rules_lab3.md) with the 5m trigger of
docs/rules_lab3b.md v1.1.

The 15m state machine is Lab 3's, step for step (cancel checks, then new-setup checks, at each
15m close). Lab 3b replaces only the trigger:
- the 5m bars of a 15m bar that close BEFORE its close are checked first, against the state as of
  the previous 15m close (rules 3.2);
- at the 15m close, the v1.2 cancel and new-setup checks run, then the 5m bar that shares that
  close is checked (rules 3.3, Q2);
- a 5m bar can trigger only if it starts at or after the close of the 15m bar that made the setup
  pending (rules 3.1, Q1).
`trigger="15m"` runs the v1.2 15m trigger instead; it exists only so tests can check that this
module reproduces lab3.detector exactly. Longs are coded; shorts run on mirrored bars.
The detector stops at the signal and the next-open entry: no exit or outcome is computed here.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from lab2.config import ns
from lab2.detector import _hour_bucket, mirror
from lab2.indicators import atr
from lab2.pivots import find_pivots, trend_up
from lab3 import detector as d3
from lab3.detector import IDLE, IN_TRADE, PENDING, NONE, _line_value

ONE_MIN = 60_000_000_000


@dataclass
class Params5:
    buffer_atr5: float
    atr5_length: int
    min_target_r: float

    @classmethod
    def from_cfg(cls, cfg) -> "Params5":
        s = "lab3b.trigger5m."
        return cls(float(cfg[s + "buffer_atr5"]), int(cfg[s + "atr5_length"]), float(cfg[s + "min_target_r"]))


def run(b5: pd.DataFrame, b15: pd.DataFrame, b1h: pd.DataFrame, b4h: pd.DataFrame, p: d3.Params, q: Params5,
        direction: str, symbol: str = "", exit_ns_fn=None, trigger: str = "5m") -> dict:
    sign = 1.0 if direction == "long" else -1.0
    real15, real5 = b15, b5
    if direction == "short":
        b5, b15, b1h, b4h = mirror(b5), mirror(b15), mirror(b1h), mirror(b4h)
    n_sw = p.swing_n
    h1, l1 = find_pivots(b1h, n_sw)
    h4, l4 = find_pivots(b4h, n_sw)
    h15, l15 = find_pivots(b15, n_sw)

    o = b15["open"].to_numpy(float); hi = b15["high"].to_numpy(float)
    lo = b15["low"].to_numpy(float); cl = b15["close"].to_numpy(float)
    end = ns(b15["end"]); start15 = ns(b15.index)
    a15 = atr(b15, p.atr_length)
    first = b15["session"].ne(b15["session"].shift()).to_numpy()
    end1h = ns(b1h["end"])
    hi1h, lo1h = b1h["high"].to_numpy(float), b1h["low"].to_numpy(float)
    a1h = atr(b1h, p.atr_length)
    n = len(cl)
    tol, buf = p.touch_atr, p.buffer_atr

    # 5m arrays and the parent 15m bar of each 5m bar
    o5 = b5["open"].to_numpy(float); h5 = b5["high"].to_numpy(float)
    l5 = b5["low"].to_numpy(float); c5 = b5["close"].to_numpy(float)
    end5 = ns(b5["end"]); start5 = ns(b5.index)
    a5 = atr(b5, q.atr5_length)
    first5 = b5["session"].ne(b5["session"].shift()).to_numpy()
    par = np.searchsorted(end, end5, side="left")
    okp = par < n
    if not (start5[okp] >= start15[par[okp]]).all():
        raise ValueError("5m bars do not nest in 15m bars")
    k_lo = np.searchsorted(par, np.arange(n + 1), side="left")      # index n: 5m bars whose 15m bar
    k_hi = np.searchsorted(par, np.arange(n + 1), side="right")     # has not closed yet (end of data)

    # ---- state-independent 15m arrays (also used by the shadow 15m machine, Q12)
    t1a = np.zeros(n, bool); t4a = np.zeros(n, bool); tok = np.zeros(n, bool)
    HLa = np.full(n, NONE); hlbad = np.zeros(n, bool)
    k15h_a = np.zeros(n, np.int64); k15l_a = np.zeros(n, np.int64)
    line_a = [None] * n; dead_a = np.zeros(n, bool); lv_a = np.full(n, NONE)
    touch_a = np.zeros(n, bool); R_a = np.full(n, NONE)
    cur_line, cur_dead = None, False
    for t in range(n):
        e, c, A = end[t], cl[t], a15[t]
        t1, t4 = trend_up(h1, l1, e), trend_up(h4, l4, e)
        t1a[t], t4a[t] = t1, t4
        tf_ok = {"1h": t1, "4h": t4}
        tok[t] = all(tf_ok[k] for k in p.trend_timeframes) if p.trend_filter else True
        kl1 = l1.known(e)
        HL = l1.price[kl1 - 1] if kl1 else NONE
        HLa[t] = HL
        hlbad[t] = (not np.isfinite(HL)) or ((c < HL) if p.hl_cancel == "close" else (lo[t] < HL))
        k15h, k15l = h15.known(e), l15.known(e)
        k15h_a[t], k15l_a[t] = k15h, k15l
        R_a[t] = h15.price[k15h - 1] if k15h else NONE
        if p.setup == "B":
            line = None
            if k15l >= 2:
                i1, i2 = int(l15.idx[k15l - 2]), int(l15.idx[k15l - 1])
                p1, p2 = l15.price[k15l - 2], l15.price[k15l - 1]
                if p2 > p1 and i2 - i1 >= p.line_min_gap_bars:
                    line = (i1, p1, i2, p2)
            if line != cur_line:
                cur_line, cur_dead = line, False
            lv = NONE
            if cur_line is not None:
                lv = _line_value(cur_line, t)
                if np.isfinite(A) and c < lv - tol * A:
                    cur_dead = True
            line_a[t], dead_a[t], lv_a[t] = cur_line, cur_dead, lv
            if cur_line is not None and not cur_dead and np.isfinite(A):
                touch_a[t] = t > cur_line[2] + n_sw and abs(lo[t] - lv) <= tol * A and c > lv

    st_lvl = np.full(n, NONE); st_line = np.full(n, NONE); st_state = np.zeros(n, np.int8)
    st5_lvl = np.full(len(c5), NONE)       # level the 5m bar was checked against (armed), else NaN
    for t in range(n):
        if p.setup == "B" and line_a[t] is not None and not dead_a[t]:
            st_line[t] = lv_a[t]

    signals, setups = [], []
    notes = {"touch_no_resistance_above": 0, "touch_ignored_while_pending_other_line": 0,
             "touch_ignored_no_trend_or_hl": 0, "c_pullback_ignored_no_trend_or_hl": 0,
             "c_pullback_ignored_reentry_rule": 0, "c_trigger_blocked_on_confirm_bar": 0,
             "trigger_5m_intrabar": 0, "trigger_5m_shared_close": 0, "trigger_15m_without_5m": 0}
    S = {"state": IDLE, "pend": None, "busy": -1}
    used_L = {}

    def shadow(pend):
        """Q12: the v1.2 15m machine on this pending episode, ignoring the 5m trade."""
        for u in range(pend["bar"] + 1, n):
            if hlbad[u]:
                return None, "hl_break"
            if not tok[u]:
                return None, "trend_lost"
            if p.setup == "B" and np.isfinite(a15[u]) and cl[u] < _line_value(pend["line"], u) - tol * a15[u]:
                return None, "line_drop"
            if p.setup == "C" and k15h_a[u] and int(h15.idx[k15h_a[u] - 1]) != pend["j2"]:
                return None, "new_swing_high"
            if u - pend["bar"] >= p.expiry_bars:
                return None, "expired"
            if (p.setup == "B" and p.replace_on_new_touch and touch_a[u] and line_a[u] == pend["line"]
                    and np.isfinite(R_a[u]) and R_a[u] > cl[u]):
                return None, "replaced"
            if np.isfinite(a15[u]) and cl[u] > pend["level"] + buf * a15[u] and \
                    (u > pend["touch_bar"] if p.setup == "B" else u - pend["bar"] >= p.c_min_bars_after_confirm):
                return u, "trigger"
        return None, "open_at_end"

    def fire(sig, pend, e_sig):
        signals.append(sig)
        pend["fate"], pend["end_ns"] = "signal", e_sig
        exit_ns = e_sig
        if exit_ns_fn is not None and sig["skip_reason"] == "":
            S["busy"] = exit_ns = exit_ns_fn(sig)
            S["state"] = IN_TRADE
        else:
            S["state"] = IDLE
        if p.setup == "C":
            used_L[pend["j2"]] = {"L": pend["level"], "exit_ns": exit_ns, "closed_below": False,
                                  "closed_below_ns": None}
        S["pend"] = None

    def try5(k, t, tl, A15):
        pend = S["pend"]
        if start5[k] < pend["start_ns"] or not np.isfinite(a5[k]):
            return False
        st5_lvl[k] = pend["level"]
        if not np.isfinite(A15) or not c5[k] > pend["level"] + q.buffer_atr5 * a5[k]:
            return False
        sig = _signal5(k, t, tl, A15, pend)
        notes["trigger_5m_shared_close" if tl == t else "trigger_5m_intrabar"] += 1
        fire(sig, pend, end5[k])
        return True

    def _signal5(k, t, tl, A, pend):
        c, e5 = c5[k], end5[k]
        kh1 = h1.known(e5)
        above = np.flatnonzero(h1.price[:kh1] > c) if kh1 else np.zeros(0, int)
        T = h1.price[above[-1]] if len(above) else NONE
        if p.setup == "B":
            extreme = pend["touch_low"]
        else:                                                         # Q4: P through the 5m signal bar
            extreme = lo[pend["j1"]:tl + 1].min()
            if tl < t:
                extreme = min(extreme, l5[k_lo[t]:k + 1].min())
        stop = extreme - p.stop_offset_atr * A                       # Q3: atr15 of the last completed 15m bar
        has_next = k + 1 < len(o5)
        o_next = o5[k + 1] if has_next else np.nan
        tr = (T - o_next) / (o_next - stop) if (has_next and np.isfinite(T) and o_next > stop) else NONE
        skip = ("no_next_bar" if not has_next else "no_target" if not np.isfinite(T)
                else "open_beyond_stop" if o_next <= stop else "open_beyond_target" if o_next >= T
                else "target_under_min_r" if tr < q.min_target_r else "")
        sig_end = real5["end"].iloc[k]
        tz = sig_end.tz
        sig_open = sig_end.normalize() + pd.Timedelta(hours=9, minutes=30)
        ts = lambda x: pd.Timestamp(int(x), tz="UTC").tz_convert(tz)
        kk = int(np.searchsorted(end1h, e5, side="right"))
        m = p.consolidation_bars_1h
        consol = bool(kk >= m and np.isfinite(a1h[kk - 1]) and
                      hi1h[kk - m:kk].max() - lo1h[kk - m:kk].min() < p.consolidation_atr_mult * a1h[kk - 1])
        kl1 = l1.known(e5)
        HL = l1.price[kl1 - 1] if kl1 else NONE
        level = pend["level"]
        gap_trigger = bool(first5[k] and o5[k] > level + q.buffer_atr5 * a5[k])
        entry_time = real5.index[k + 1] if has_next else pd.NaT
        # Q12 shadow 15m trigger
        u, why = shadow(pend)
        if u is not None and u + 1 < n:
            e15_time = real15.index[u + 1]
            mins = (ns([e15_time])[0] - ns([entry_time])[0]) / ONE_MIN if has_next else np.nan
            dpx_r = (o[u + 1] - o_next) / (o_next - stop) if (has_next and o_next > stop) else NONE
            timing = "earlier" if mins > 0 else "same" if mins == 0 else "later"
        else:
            e15_time, mins, dpx_r, timing = pd.NaT, np.nan, NONE, f"no 15m trigger ({why})"
        out = {
            "setup": p.setup, "symbol": symbol, "direction": direction, "entry_tf": "5m",
            "pending_time": ts(pend["start_ns"]), "signal_time": sig_end, "signal_bar": k, "signal_bar5": k,
            "parent_bar15": t, "last_bar15": tl, "shared_close": bool(tl == t),
            "entry_time": entry_time, "entry_open": sign * o_next,
            "trigger_level": sign * level, "support": sign * level, "level_time": real15.index[pend["level_bar"]],
            "target": sign * T, "invalidation": sign * HL, "stop": sign * stop, "stop_extreme": sign * extreme,
            "atr15": A, "atr5": a5[k], "buffer": q.buffer_atr5 * a5[k],
            "risk_at_open": o_next - stop if has_next else NONE, "target_r_at_open": tr, "skip_reason": skip,
            "entry_position_pct": 100.0 * (o_next - stop) / (T - stop) if (has_next and np.isfinite(T) and T > stop) else NONE,
            "gap_trigger": gap_trigger, "consolidation": consol,
            "trend_1h": bool(trend_up(h1, l1, e5)), "trend_4h": bool(trend_up(h4, l4, e5)),
            "weekday": sig_end.day_name(), "signal_slot": (sig_end - pd.Timedelta(minutes=5)).strftime("%H:%M"),
            "hour_bucket": _hour_bucket(sig_end - pd.Timedelta(minutes=1), sig_open), "year": sig_end.year,
            "entry15_time": e15_time, "minutes_earlier_vs_15m": mins, "entry15_minus_entry5_r": dpx_r,
            "timing_vs_15m": timing,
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

    for t in range(n):
        e, c, A = end[t], cl[t], a15[t]
        # (a) 5m bars of this 15m bar that close before it: state as of the previous 15m close
        if trigger == "5m" and S["state"] == PENDING:
            for k in range(k_lo[t], k_hi[t]):
                if end5[k] >= e:
                    break
                if try5(k, t, t - 1, a15[t - 1] if t > 0 else NONE):
                    break
        HL, hl_bad, trend_ok = HLa[t], hlbad[t], tok[t]
        k15h, k15l = k15h_a[t], k15l_a[t]
        cur_line, cur_dead, lv = line_a[t], dead_a[t], lv_a[t]

        if p.setup == "C":
            for j2, u in used_L.items():
                if not u["closed_below"] and e > u["exit_ns"] and c < u["L"]:
                    u["closed_below"], u["closed_below_ns"] = True, e

        if S["state"] == IN_TRADE:
            if e >= S["busy"]:
                S["state"] = IDLE
            else:
                st_state[t] = S["state"]
                continue

        # 1. cancel checks (v1.2)
        pend = S["pend"]
        if S["state"] == PENDING:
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
                S["state"], S["pend"] = IDLE, None

        # 2. new-setup checks (v1.2)
        if p.setup == "B" and cur_line is not None and not cur_dead and np.isfinite(A):
            i2 = cur_line[2]
            if t > i2 + n_sw and abs(lo[t] - lv) <= tol * A and c > lv:
                R = h15.price[k15h - 1] if k15h else NONE
                r_ok = np.isfinite(R) and R > c
                if not r_ok:
                    notes["touch_no_resistance_above"] += 1
                elif S["state"] == IDLE:
                    if trend_ok and not hl_bad:
                        S["pend"] = {"setup": "B", "bar": t, "start_ns": e, "line": cur_line, "touch_bar": t,
                                     "touch_low": lo[t], "level": R, "level_bar": int(h15.idx[k15h - 1]),
                                     "fate": None, "end_ns": None}
                        setups.append(S["pend"])
                        S["state"] = PENDING
                    else:
                        notes["touch_ignored_no_trend_or_hl"] += 1
                elif S["state"] == PENDING and S["pend"]["touch_bar"] != t:
                    if S["pend"]["line"] == cur_line and p.replace_on_new_touch:
                        S["pend"]["fate"], S["pend"]["end_ns"] = "replaced", e
                        S["pend"] = {"setup": "B", "bar": t, "start_ns": e, "line": cur_line, "touch_bar": t,
                                     "touch_low": lo[t], "level": R, "level_bar": int(h15.idx[k15h - 1]),
                                     "fate": None, "end_ns": None}
                        setups.append(S["pend"])
                    else:
                        notes["touch_ignored_while_pending_other_line"] += 1

        if p.setup == "C" and S["state"] == IDLE and k15l and l15.confirmed_ns[k15l - 1] == e and k15h >= 2:
            j1, j2 = int(h15.idx[k15h - 2]), int(h15.idx[k15h - 1])
            Hp, L = h15.price[k15h - 2], h15.price[k15h - 1]
            ipl = int(l15.idx[k15l - 1])
            if L < Hp and ipl > j2:
                u = used_L.get(j2)
                reentry_ok = u is None or (u["closed_below"] and l15.start_ns[k15l - 1] >= u["exit_ns"]
                                           and u["closed_below_ns"] <= e)
                if not reentry_ok:
                    notes["c_pullback_ignored_reentry_rule"] += 1
                elif trend_ok and not hl_bad:
                    S["pend"] = {"setup": "C", "bar": t, "start_ns": e, "j1": j1, "j2": j2, "H_prev": Hp,
                                 "level": L, "level_bar": j2, "pullback_pivot_bar": ipl, "fate": None, "end_ns": None}
                    setups.append(S["pend"])
                    S["state"] = PENDING
                else:
                    notes["c_pullback_ignored_no_trend_or_hl"] += 1

        # 3. trigger
        pend = S["pend"]
        cond15 = (S["state"] == PENDING and np.isfinite(A) and c > pend["level"] + buf * A and
                  (t > pend["touch_bar"] if p.setup == "B" else t - pend["bar"] >= p.c_min_bars_after_confirm))
        if trigger == "15m":
            if S["state"] == PENDING and np.isfinite(A) and c > pend["level"] + buf * A and p.setup == "C" \
                    and t - pend["bar"] < p.c_min_bars_after_confirm:
                notes["c_trigger_blocked_on_confirm_bar"] += 1
            if cond15:
                sig = d3._signal(t, pend, A, p, real15, b15, o, lo, cl, first, h1, end1h, hi1h, lo1h, a1h, sign,
                                 direction, symbol, t1a[t], t4a[t], HL, e, a15)
                fire(sig, pend, e)
        elif S["state"] == PENDING:
            ks = k_hi[t] - 1
            if ks >= k_lo[t] and end5[ks] == e:
                try5(ks, t, t, A)
            if S["state"] == PENDING and cond15:
                notes["trigger_15m_without_5m"] += 1
        st_lvl[t] = S["pend"]["level"] if S["pend"] is not None else NONE
        st_state[t] = S["state"]

    # 5m bars after the last completed 15m bar (data cut inside a 15m bar): checked against the
    # state at the last 15m close, exactly as they would be live
    if trigger == "5m" and S["state"] == PENDING and n > 0:
        for k in range(k_lo[n], k_hi[n]):
            if try5(k, n, n - 1, a15[n - 1]):
                break

    tz = real15["end"].dt.tz
    frame = pd.DataFrame({"trend_1h": t1a, "trend_4h": t4a, "HL": sign * HLa, "level": sign * st_lvl,
                          "line": sign * st_line, "state": st_state},
                         index=pd.DatetimeIndex(end, tz="UTC").tz_convert(tz))
    frame5 = pd.DataFrame({"atr5": a5, "armed_level": sign * st5_lvl},
                          index=pd.DatetimeIndex(end5, tz="UTC").tz_convert(tz))
    out_setups = []
    for s in setups:
        out_setups.append({"setup": s["setup"], "symbol": symbol, "direction": direction,
                           "start_time": pd.Timestamp(s["start_ns"], tz="UTC").tz_convert(tz),
                           "start_ns": int(s["start_ns"]), "level": sign * s["level"],
                           "fate": s["fate"] or "open_at_end",
                           "end_time": pd.Timestamp(s["end_ns"], tz="UTC").tz_convert(tz) if s["end_ns"] else pd.NaT})
    return {"signals": signals, "setups": out_setups, "notes": notes, "state": frame, "state5": frame5,
            "pivots_15m": (h15, l15), "pivots_1h": (h1, l1), "pivots_4h": (h4, l4), "sign": sign}
