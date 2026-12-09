"""Exit simulation on 1-minute bars (docs/rules.md section 7), in "long space".

Shorts are simulated on mirrored prices (high <-> -low), exactly as the detector does, so
one routine serves both directions. All prices passed in must already be mirrored for shorts.

Kinds: 0 = A fixed target, 1 = B runner, 2 = C half at target + runner, 3 = D breakeven at 1R.
Reasons: 1 stop, 2 target, 3 trail, 4 time, 5 breakeven stop.
"""
from __future__ import annotations

import numpy as np
from numba import njit

A, B, C, D = 0, 1, 2, 3
REASONS = {1: "stop", 2: "target", 3: "trail", 4: "time", 5: "breakeven"}
KINDS = {"A": A, "B": B, "C": C, "D": D}


@njit(cache=True)
def simulate(mo, mh, ml, mc, m15, b_close, b_low, b_m0, b_m1,
             m_entry, E, stop, T, kind, ts_m, ts_mode):
    """One trade. m_entry = first minute of the entry 15m bar (entry at its open, E).
    Time stop: exit at the open of minute ts_m (ts_mode 0) or at the close of minute ts_m - 1
    (ts_mode 1). Returns (gross pnl per share, exit minute, exit-at-close flag, reason, mfe, mae,
    first-exit minute)."""
    R = E - stop
    cur_stop = stop
    rem = 1.0
    pnl = 0.0
    mfe = 0.0
    mae = 0.0
    trail_on = False
    pending = -1
    be_next = False
    reason = 0
    first_exit = -1
    last_m = m_entry
    at_close = 0
    for m in range(m_entry, ts_m):
        o = mo[m]; h = mh[m]; l = ml[m]
        last_m = m
        if be_next and cur_stop < E:
            cur_stop = E
        be_next = False
        if m == pending:
            pnl += rem * (o - E); rem = 0.0; reason = 3
            mfe = max(mfe, o - E); mae = max(mae, E - o)
            break
        need_target = (kind == A or kind == D or (kind == C and rem > 0.75)) and not trail_on
        stop_reason = 5 if (kind == D and cur_stop >= E) else 1
        if o <= cur_stop:
            pnl += rem * (o - E); rem = 0.0; reason = stop_reason
            mae = max(mae, E - o)
            break
        if need_target and o >= T:
            if kind == C:
                pnl += 0.5 * (o - E); rem = 0.5; trail_on = True; first_exit = m
                mfe = max(mfe, h - E); mae = max(mae, E - l)
                if l <= cur_stop:
                    pnl += rem * (cur_stop - E); rem = 0.0; reason = 1
                    break
            else:
                pnl += rem * (o - E); rem = 0.0; reason = 2
                mfe = max(mfe, o - E)
                break
        elif l <= cur_stop:
            pnl += rem * (cur_stop - E); rem = 0.0; reason = stop_reason
            mae = max(mae, E - cur_stop)
            break
        elif need_target and h >= T:
            if kind == C:
                pnl += 0.5 * (T - E); rem = 0.5; trail_on = True; first_exit = m
                mfe = max(mfe, h - E); mae = max(mae, E - l)
            else:
                pnl += rem * (T - E); rem = 0.0; reason = 2
                mfe = max(mfe, T - E); mae = max(mae, E - l)
                break
        else:
            mfe = max(mfe, h - E); mae = max(mae, E - l)
            if kind == B and h >= T:
                trail_on = True
        if kind == D and h >= E + R:
            be_next = True
        # end of a 15m bar: trailing check on the close (B and C after the target)
        bar = m15[m]
        if trail_on and m == b_m1[bar] - 1 and bar > 0:
            if b_close[bar] < b_low[bar - 1] and bar + 1 < len(b_m0):
                pending = b_m0[bar + 1]
                if pending >= ts_m:
                    pending = -1
    if rem > 0.0:
        if ts_mode == 0 and ts_m < len(mo):
            px = mo[ts_m]; last_m = ts_m
        else:
            px = mc[ts_m - 1]; last_m = ts_m - 1; at_close = 1
            mfe = max(mfe, mh[ts_m - 1] - E); mae = max(mae, E - ml[ts_m - 1])
        pnl += rem * (px - E); rem = 0.0; reason = 4
        mfe = max(mfe, px - E); mae = max(mae, E - px)
    if first_exit < 0:
        first_exit = last_m
    return pnl, last_m, at_close, reason, mfe, mae, first_exit


@njit(cache=True)
def simulate_many(mo, mh, ml, mc, m15, b_close, b_low, b_m0, b_m1,
                  m_entry, E, stop, T, kind, ts_m, ts_mode):
    n = len(m_entry)
    pnl = np.empty(n); mfe = np.empty(n); mae = np.empty(n)
    reason = np.empty(n, np.int64); last = np.empty(n, np.int64)
    for i in range(n):
        p, lm, ac, r, f, a, fe = simulate(mo, mh, ml, mc, m15, b_close, b_low, b_m0, b_m1,
                                          m_entry[i], E[i], stop[i], T[i], kind, ts_m[i], ts_mode[i])
        pnl[i] = p; mfe[i] = f; mae[i] = a; reason[i] = r; last[i] = lm
    return pnl, mfe, mae, reason, last
