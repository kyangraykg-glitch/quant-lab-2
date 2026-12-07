"""Setup detector: the long state machine of docs/rules.md sections 4 and 5.

Shorts are run as the exact mirror: every price is negated (high <-> -low), the long rules
run on the mirrored bars, and prices are negated back. That makes the short rules the long
rules by construction (section 6), including the pivot tie rule.

Everything is evaluated at the close of a 15m bar using only bars whose `end` is at or
before that close. The detector stops at the signal and the next-open entry price; exits,
costs and benchmarks are stage 4 and are not computed here.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .config import ns
from .indicators import atr
from .pivots import Pivots, break_times, find_pivots, trend_up

IDLE, ARMED, IN_TRADE, DIP = 0, 1, 2, 3
NONE = np.nan
DEPTH_LABELS = ["<38", "38-50", "50-62", "62-79", "79-100", ">100"]


@dataclass
class Params:
    swing_n: int
    cancel: str            # "wick" or "close"
    trend_filter: bool
    buffer_atr: float
    stop_atr: float
    expiry_bars: int
    atr_length: int
    depth_edges: list = field(default_factory=list)
    lock_levels_at_arm: bool = False   # approved rule: False (S and T recomputed every bar)
    arm_depth_atr: float = 0.0         # v1.2: 1.0 (dip must reach S - 1.0 x atr15); 0 = v1.1
    min_target_r: float = 0.0          # v1.2: 1.0 (skip if target under 1.0R); 0 = v1.1

    @classmethod
    def from_cfg(cls, cfg, variant: str) -> "Params":
        v = cfg[f"detector.entry_variants.{variant}"]
        return cls(v["swing_n"], v["cancel"], bool(v["trend_filter"]), cfg["detector.buffer_atr"],
                   cfg["detector.stop_atr"], cfg["detector.expiry_bars"], cfg["atr.length"],
                   list(cfg["depth_buckets"]), bool(cfg["detector.lock_levels_at_arm"]),
                   float(cfg["detector.arm_depth_atr"]), float(cfg["detector.min_target_r"]))


def mirror(bars: pd.DataFrame) -> pd.DataFrame:
    out = bars.copy()
    out["open"], out["close"] = -bars["open"], -bars["close"]
    out["high"], out["low"] = -bars["low"], -bars["high"]
    return out


def depth_bucket(d: float, edges: list) -> str:
    if not np.isfinite(d):
        return "none"
    return DEPTH_LABELS[int(np.searchsorted(np.asarray(edges), d, side="right"))]


def _hour_bucket(ts: pd.Timestamp, sess_open: pd.Timestamp) -> str:
    k = int((ts - sess_open) // pd.Timedelta(hours=1))
    return (sess_open + pd.Timedelta(hours=k)).strftime("%H:%M")


def run(b15: pd.DataFrame, b1h: pd.DataFrame, b4h: pd.DataFrame, p: Params, direction: str,
        symbol: str = "", exit_ns_fn=None) -> dict:
    """Run the detector for one symbol and direction ('long' or 'short').

    exit_ns_fn(signal_dict) -> exit time (ns) is the stage-4 hook for 'one trade at a time'
    (Q6). With None, every signal returns the machine to IDLE (a raw signal list).
    Returns dict with 'signals', 'arms', 'q3_skips' (lists of dicts) and 'state' (per-bar frame).
    """
    sign = 1.0 if direction == "long" else -1.0
    if direction == "short":
        b15, b1h, b4h = mirror(b15), mirror(b1h), mirror(b4h)

    h1, l1 = find_pivots(b1h, p.swing_n)
    h4, l4 = find_pivots(b4h, p.swing_n)
    brk = break_times(h1, b1h)
    h1_start = h1.start_ns

    o = b15["open"].to_numpy(float)
    hi = b15["high"].to_numpy(float)
    lo = b15["low"].to_numpy(float)
    cl = b15["close"].to_numpy(float)
    end = ns(b15["end"])
    start = ns(b15.index)
    a15 = atr(b15, p.atr_length)
    n = len(cl)

    st_trend1 = np.zeros(n, bool); st_trend4 = np.zeros(n, bool)
    st_HL = np.full(n, NONE); st_S = np.full(n, NONE); st_T = np.full(n, NONE)
    st_state = np.zeros(n, np.int8)

    signals, arms, q3 = [], [], []
    state = IDLE
    arm = None
    busy_until = -1

    for t in range(n):
        e = end[t]
        c = cl[t]
        t1 = trend_up(h1, l1, e)
        t4 = trend_up(h4, l4, e)
        st_trend1[t], st_trend4[t] = t1, t4
        trend_ok = (t1 and t4) if p.trend_filter else True
        kh, kl = h1.known(e), l1.known(e)
        HL = l1.price[kl - 1] if kl else NONE
        T = S = NONE
        jT = -1
        if kh:
            above = np.flatnonzero(h1.price[:kh] > c)
            if len(above):
                jT = int(above[-1])
                T = h1.price[jT]
                if kl:
                    pr = h1.price[:kh]
                    m = (pr > HL) & (pr < T) & (h1.idx[:kh] < h1.idx[jT]) & (brk[:kh] <= e)
                    if m.any():
                        S = pr[m].max()
        st_HL[t], st_S[t], st_T[t] = HL, S, T
        pc = cl[t - 1] if t else NONE

        if state == IN_TRADE:
            if e >= busy_until:
                state = IDLE
            else:
                st_state[t] = state
                continue

        def hl_broken(HLv):
            return (lo[t] < HLv) if p.cancel == "wick" else (c < HLv)

        # 1. cancel checks on an existing DIP or ARMED setup
        if state in (DIP, ARMED):
            reason = None
            if not np.isfinite(HL) or hl_broken(HL):
                reason = "hl_break"
            elif not trend_ok:
                reason = "trend_lost"
            elif not p.lock_levels_at_arm and not (S == arm["S"] and T == arm["T"]):
                reason = "levels_changed"
            elif t - arm["bar"] >= p.expiry_bars:
                reason = "expired"
            if reason:
                arm["cancel_reason"], arm["cancel_time"] = reason, e
                arm["S_at_cancel"], arm["T_at_cancel"] = S, T
                arm["cancel_state"] = "dip" if state == DIP else "armed"
                state, arm = IDLE, None
            else:
                arm["HL"] = HL

        # 2. dip-start check (may restart on the same bar after a cancel)
        new_dip = False
        if state == IDLE and t > 0 and trend_ok and np.isfinite(HL):
            if np.isfinite(S) and np.isfinite(T):
                if pc > S and lo[t] < S:
                    arm = {"bar": t, "dip_ns": e, "arm_ns": None, "S": S, "T": T, "HL": HL, "jT": jT,
                           "cancel_reason": None, "cancel_time": None, "cancel_state": None}
                    arms.append(arm)
                    state, new_dip = DIP, True
            elif not np.isfinite(T):
                # Q3 skip count: no swing high above price, but a would-be support is entered
                pr = h1.price[:kh]
                m = (pr > HL) & (pr < pc) & (brk[:kh] <= e) if kh else np.zeros(0, bool)
                if m.any():
                    s_alt = pr[m].max()
                    if pc > s_alt and lo[t] < s_alt:
                        q3.append({"symbol": symbol, "direction": direction, "time": pd.Timestamp(e, tz="UTC"),
                                   "would_be_support": sign * s_alt})

        # 3. HL break on the dip-start bar itself
        if new_dip and hl_broken(HL):
            arm["cancel_reason"], arm["cancel_time"], arm["cancel_state"] = "hl_break", e, "dip"
            state, arm = IDLE, None

        # 4. arm check (v1.2): the low must reach S - arm_depth x atr15 of this bar
        if state == DIP and np.isfinite(a15[t]) and lo[t] <= arm["S"] - p.arm_depth_atr * a15[t]:
            arm["arm_ns"], arm["atr_at_arm"] = e, a15[t]
            state = ARMED

        # 5. shallow dip ends (v1.2): a close above S before the depth was reached
        if state == DIP and c > arm["S"]:
            arm["cancel_reason"], arm["cancel_time"], arm["cancel_state"] = "shallow_dip", e, "dip"
            state, arm = IDLE, None

        # 6. trigger check
        if state == ARMED and np.isfinite(a15[t]) and c >= arm["S"] + p.buffer_atr * a15[t]:
            # The signal fires on the bar close whether or not a next bar exists yet, so the
            # state never depends on later data. Entry fields need the next bar.
            sig = _signal(t, arm, a15[t], p, b15, start, lo, o, h1, l1, h1_start, kl, sign,
                          direction, symbol, t1, t4)
            signals.append(sig)
            arm["triggered"] = e
            if exit_ns_fn is not None and sig["skip_reason"] == "":
                busy_until = exit_ns_fn(sig)
                state = IN_TRADE
            else:
                state = IDLE
            arm = None
        st_state[t] = state

    frame = pd.DataFrame({"trend_1h": st_trend1, "trend_4h": st_trend4, "HL": sign * st_HL,
                          "S": sign * st_S, "T": sign * st_T, "state": st_state},
                         index=pd.DatetimeIndex(end, tz="UTC").tz_convert(b15["end"].dt.tz))
    for a in arms:
        for k in ("S", "T", "HL", "S_at_cancel", "T_at_cancel"):
            if k in a:
                a[k] = sign * a[k]
    return {"signals": signals, "arms": arms, "q3_skips": q3, "state": frame,
            "pivots_1h": (h1, l1), "pivots_4h": (h4, l4), "sign": sign}


def _signal(t, arm, a, p, b15, start, lo, o, h1, l1, h1_start, kl, sign, direction, symbol, t1, t4):
    S, T, jT = arm["S"], arm["T"], arm["jT"]
    stop = S - p.stop_atr * a
    # depth tag: leg low = last confirmed 1h swing low with pivot before T's pivot
    prior = np.flatnonzero(l1.idx[:kl] < h1.idx[jT])
    leg_low = l1.price[prior[-1]] if len(prior) else NONE
    i0 = int(np.searchsorted(start, h1_start[jT], side="left"))
    pb_low = lo[i0:t + 1].min()
    depth = (T - pb_low) / (T - leg_low) if np.isfinite(leg_low) and T > leg_low else NONE
    sig_end = b15["end"].iloc[t]
    has_next = t + 1 < len(o)
    entry_ts = b15.index[t + 1] if has_next else pd.NaT
    o_next = o[t + 1] if has_next else np.nan
    tr = (T - o_next) / (o_next - stop) if o_next > stop else NONE
    sig_open = sig_end.normalize() + pd.Timedelta(hours=9, minutes=30)
    return {
        "symbol": symbol, "direction": direction,
        "dip_time": pd.Timestamp(arm["dip_ns"], tz="UTC").tz_convert(sig_end.tz),
        "arm_time": pd.Timestamp(arm["arm_ns"], tz="UTC").tz_convert(sig_end.tz),
        "signal_time": sig_end, "signal_bar": t, "entry_time": entry_ts,
        "entry_open": sign * o_next,
        "support": sign * S, "target": sign * T, "invalidation": sign * arm["HL"],
        "atr15": a, "atr_at_arm": arm["atr_at_arm"], "stop": sign * stop, "buffer": p.buffer_atr * a,
        "risk_at_open": (o_next - stop),
        "target_r_at_open": tr,
        "skip_reason": ("no_next_bar" if not has_next else "open_beyond_stop" if o_next <= stop
                        else "open_beyond_target" if o_next >= T
                        else "target_under_min_r" if tr < p.min_target_r else ""),
        "target_pivot_time": pd.Timestamp(h1_start[jT], tz="UTC").tz_convert(sig_end.tz),
        "leg_low": sign * leg_low if np.isfinite(leg_low) else NONE,
        "pullback_extreme": sign * pb_low,
        "depth": depth, "depth_bucket": depth_bucket(depth, p.depth_edges),
        "trend_1h": bool(t1), "trend_4h": bool(t4),
        "weekday": sig_end.day_name(), "signal_slot": (sig_end - pd.Timedelta(minutes=15)).strftime("%H:%M"),
        "hour_bucket": _hour_bucket(sig_end - pd.Timedelta(minutes=1), sig_open),
        "year": sig_end.year,
    }
