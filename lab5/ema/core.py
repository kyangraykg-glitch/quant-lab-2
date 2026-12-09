"""Causal EMA states on one timeframe's bars (lab5/ema/spec.py). Every value at bar i uses bars <= i."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .spec import BARS_PER_SESSION


def emas(close: np.ndarray, valid: np.ndarray, restart: np.ndarray, periods) -> np.ndarray:
    out = np.full((len(close), len(periods)), np.nan)
    cur = np.full(len(periods), np.nan)
    al = np.array([2 / (n + 1) for n in periods])
    for i in range(len(close)):
        if restart[i]:
            cur[:] = np.nan
        if valid[i]:
            cur = np.where(np.isnan(cur), close[i], cur + al * (close[i] - cur))
        out[i] = cur
    return out


def _trailing_pct(x: np.ndarray, window: int, q: float) -> np.ndarray:
    s = pd.Series(x).shift(1)
    return s.rolling(window, min_periods=window).quantile(q / 100).to_numpy()


def classify(bars: pd.DataFrame, tf: str, p: dict, variant: str = "loose", k: int | None = None) -> pd.DataFrame:
    k = p["k_primary"] if k is None else k
    close = bars["close"].to_numpy(float)
    valid = ~bars["low_coverage"].to_numpy(bool)
    atr = bars["atr"].to_numpy(float)
    sess = pd.DatetimeIndex(bars["session"])
    su = pd.Index(sess.unique()).sort_values()
    sidx = su.get_indexer(sess)
    restart = np.r_[True, np.diff(sidx) > 1] if len(sidx) else np.array([], bool)
    # a missing exchange session shows as a calendar gap between consecutive sessions present
    cal = bars.attrs.get("calendar")
    if cal is not None:
        pos = pd.Index(cal).get_indexer(sess)
        restart = np.r_[True, np.diff(pos) > 1]
    e = emas(close, valid, restart, p["periods"])
    e5, e9, e20 = e[:, 0], e[:, 1], e[:, 2]
    n = len(close)
    # warm-up and the invalid-bar exclusion
    warm = np.zeros(n, bool); excl = np.zeros(n, bool)
    cnt, ex = 0, 0
    for i in range(n):
        if restart[i]:
            cnt = 0
        if valid[i]:
            cnt += 1
        else:
            ex = p["invalid_bar_exclusion"] + 1
        warm[i] = cnt <= p["warmup_bars"]
        excl[i] = ex > 0
        ex = max(0, ex - 1)
    if variant == "strict":
        bull = (e5 > e9) & (e9 > e20); bear = (e20 > e9) & (e9 > e5)
    elif variant == "mirrored":
        bull = (e5 > e9) & (e5 > e20); bear = (e5 < e9) & (e5 < e20)
    else:
        bull = (e5 > e9) & (e5 > e20); bear = (e20 > e5) & (e20 > e9)
    trig_b = (e5 > e9) if variant != "mirrored" else (e5 > e9)
    trig_s = (e20 > e5) if variant != "mirrored" else (e5 < e9)
    with np.errstate(invalid="ignore", divide="ignore"):
        spread = (np.nanmax(e, 1) - np.nanmin(e, 1)) / atr
        slope = (e20 - np.r_[np.full(p["slope_lookback"], np.nan), e20[:-p["slope_lookback"]]]) / atr
        sep_b = e5 - e9
        sep_s = e20 - np.maximum(e5, e9)
    w = p["percentile_sessions"] * BARS_PER_SESSION[tf]
    sp_th = _trailing_pct(spread, w, p["percentile"])
    fl_th = _trailing_pct(np.abs(slope), w, p["percentile"])
    unavail = np.isnan(sp_th) | np.isnan(fl_th)
    cross = np.r_[False, np.diff(np.sign(sep_b)) != 0] & ~np.isnan(sep_b)
    ncross = pd.Series(cross.astype(int)).rolling(p["crossing_window"], min_periods=1).sum().to_numpy()
    cons_raw = (spread <= sp_th) & (ncross >= p["crossing_min"])
    H, L = p["hysteresis"], p["slope_lookback"]
    tw, est = p["transition_window"], p["established_bars"]
    rows = []
    cons, off = False, 0
    side, phase, t0, a0, held, lost = 0, None, -1, -1, 0, 0      # phase: None, "trans", "aligned"
    weak, wk_on, wk_off = False, 0, 0
    ev = []                                                     # transition episodes
    prev_tb = prev_ts = False
    for i in range(n):
        sup = warm[i] or unavail[i]
        if not sup:
            if cons_raw[i]:
                cons, off = True, 0
            elif cons:
                off += 1
                if off >= H:
                    cons = False
        else:
            cons = False
        tb, ts = bool(trig_b[i]), bool(trig_s[i])
        new_b, new_s = tb and not prev_tb and i > 0, ts and not prev_ts and i > 0
        prev_tb, prev_ts = tb, ts
        al_b, al_s = bool(bull[i]), bool(bear[i])
        # start a transition on a fresh trigger (a new trigger in the other direction replaces it)
        for d, new in ((1, new_b), (-1, new_s)):
            if new and not warm[i] and not (phase == "aligned" and side == d):
                if phase == "trans":
                    ev[-1]["end"] = "canceled"
                side, phase, t0, a0, held = d, "trans", i, -1, 0
                ev.append({"dir": d, "raw": i, "initial": None, "aligned": None, "confirmed": None,
                           "established": None, "end": None, "immediate": False})
        if phase == "trans":
            trig_ok = tb if side == 1 else ts
            aligned = al_b if side == 1 else al_s
            if ev[-1]["initial"] is None and not (sup or cons) and i - t0 < tw:
                ev[-1]["initial"] = i
            if not trig_ok:
                ev[-1]["end"] = "canceled"; phase = None
            elif a0 < 0:
                if aligned:
                    a0, held = i, 0
                    ev[-1]["aligned"] = i
                    ev[-1]["immediate"] = i == t0
                    if k == 0:
                        phase, lost = "aligned", 0; ev[-1]["confirmed"] = i; ev[-1]["end"] = "confirmed"
                elif i - t0 >= tw:
                    ev[-1]["end"] = "expired"; phase = None
            else:
                if aligned:
                    held += 1
                    if held >= k:
                        phase, lost = "aligned", 0; ev[-1]["confirmed"] = i; ev[-1]["end"] = "confirmed"
                else:
                    ev[-1]["end"] = "canceled"; phase = None
        elif phase == "aligned":
            aligned = al_b if side == 1 else al_s
            if aligned:
                lost = 0
            else:
                lost += 1
                if lost >= H:
                    phase, weak = None, False
        # weakening and established inside confirmed alignment
        st_w = st_e = False
        if phase == "aligned":
            sep = sep_b if side == 1 else sep_s
            narrowing = i >= L and sep[i] < sep[i - L]
            if narrowing:
                wk_on, wk_off = wk_on + 1, 0
            else:
                wk_off, wk_on = wk_off + 1, 0
            if not weak and wk_on >= H:
                weak = True
            elif weak and wk_off >= H:
                weak = False
            st_w = weak
            band = fl_th[i]
            st_e = (i - a0 >= est) and ((slope[i] > band) if side == 1 else (slope[i] < -band))
            if st_e and ev and ev[-1]["established"] is None:
                ev[-1]["established"] = i
        else:
            weak, wk_on, wk_off = False, 0, 0
        if warm[i]:
            label = "warmup"
        elif unavail[i]:
            label = "unavailable"
        elif cons:
            label = "consolidation"
        elif phase == "trans" and ev[-1]["initial"] is not None:
            label = "transition"
        elif st_w:
            label = "weakening"
        elif st_e:
            label = "established"
        elif phase == "aligned":
            label = "aligned"
        else:
            label = "unclassified"
        dirn = side if label in ("transition", "weakening", "established", "aligned") else 0
        base = 1 if al_b else (-1 if al_s else 0)
        strict = bool((e5[i] > e9[i] > e20[i]) if base == 1 else ((e20[i] > e9[i] > e5[i]) if base == -1 else False))
        rows.append((label, dirn, base, strict, excl[i]))
    df = pd.DataFrame(rows, columns=["state", "dir", "alignment", "strict_too", "excluded_primary"], index=bars.index)
    df["end"] = bars["end"].to_numpy()
    df.attrs["episodes"] = ev
    return df
