"""Shared pieces of the Lab 5 structure detectors (docs/rules_lab5.md sections 2 to 4).

A raw swing is produced only from bars that have closed by its confirmation time c. Every record
carries: type (+1 high, -1 low), price, extreme bar index and times, e (start of the 1-minute bar
holding the extreme price, first such minute, Q5), c (close of the confirming bar), the
definition's own ATR at c (Q4, Q36, Q45) and ATR15 at c. "Known at t" means c <= t. Alternation
(section 4) is applied to the swings in confirmation order, so it uses nothing after c either.
No function here looks at any price after the bar that confirms a swing."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab2.config import ns

COLS = ["type", "price", "ext_idx", "ext_start", "ext_end", "e", "c_idx", "c", "atr_c", "close_c"]


def empty() -> pd.DataFrame:
    return pd.DataFrame({k: pd.Series(dtype="int64" if k not in ("price", "atr_c", "close_c") else float)
                         for k in COLS})


def warm_mask(bars: pd.DataFrame, idx: np.ndarray) -> np.ndarray:
    """Q45 warm-up: the extreme bar must already have its timeframe's ATR (14 bars)."""
    return ~np.isnan(bars["atr"].to_numpy(float)[idx])


def fractal_idx(bars: pd.DataFrame, n: int) -> tuple[np.ndarray, np.ndarray]:
    """S0 rule (Lab 2's find_pivots): a high at bar i is strictly above the n highs before it and at
    least as high as the n highs after it. Confirmed at the close of bar i + n. Returns the pivot
    bar indices (highs, lows), each needing n bars after it to exist."""
    h = bars["high"].to_numpy(float)
    l = bars["low"].to_numpy(float)
    m = len(h)
    if m < 2 * n + 1:
        return np.array([], int), np.array([], int)
    win = np.lib.stride_tricks.sliding_window_view
    i = np.arange(n, m - n)
    hb = win(h[:-1], n)[i - n].max(axis=1)          # bars i-n .. i-1
    ha = win(h[1:], n)[i].max(axis=1)               # bars i+1 .. i+n
    lb = win(l[:-1], n)[i - n].min(axis=1)
    la = win(l[1:], n)[i].min(axis=1)
    hi = i[(h[i] > hb) & (h[i] >= ha)]
    lo = i[(l[i] < lb) & (l[i] <= la)]
    return hi, lo


def records(bars: pd.DataFrame, typ: int, ext_idx: np.ndarray, c_idx: np.ndarray) -> pd.DataFrame:
    """Swing records for pivots of one type, from extreme and confirming bar indices."""
    if len(ext_idx) == 0:
        return empty()
    ext_idx = np.asarray(ext_idx, int)
    c_idx = np.asarray(c_idx, int)
    price = bars["high" if typ == 1 else "low"].to_numpy(float)[ext_idx]
    starts = ns(bars.index)
    ends = ns(bars["end"])
    return pd.DataFrame({
        "type": np.full(len(ext_idx), typ, dtype="int64"), "price": price, "ext_idx": ext_idx,
        "ext_start": starts[ext_idx], "ext_end": ends[ext_idx], "e": np.zeros(len(ext_idx), "int64"),
        "c_idx": c_idx, "c": ends[c_idx], "atr_c": bars["atr"].to_numpy(float)[c_idx],
        "close_c": bars["close"].to_numpy(float)[c_idx]})


def finish(df: pd.DataFrame, minutes: pd.DataFrame) -> pd.DataFrame:
    """Sort in confirmation order and fill e from the 1-minute bars (Q5). Ties in c: earlier
    extreme first, then the high before the low (Q51)."""
    if len(df) == 0:
        return empty()
    df = df.sort_values(["c", "ext_start", "type"], ascending=[True, True, False], kind="mergesort")
    df = df.reset_index(drop=True)
    df["e"] = extreme_minute(minutes, df["ext_start"].to_numpy(), df["ext_end"].to_numpy(),
                             df["type"].to_numpy(), df["price"].to_numpy())
    return df


def extreme_minute(minutes: pd.DataFrame, start: np.ndarray, end: np.ndarray, typ: np.ndarray,
                   price: np.ndarray) -> np.ndarray:
    """Start (ns) of the first 1-minute bar inside [start, end) whose high (for a high) or low (for a
    low) equals the swing price (Q5: ties go to the first minute)."""
    t = ns(minutes.index)
    hi = minutes["high"].to_numpy(float)
    lo = minutes["low"].to_numpy(float)
    a = np.searchsorted(t, start, side="left")
    b = np.searchsorted(t, end, side="left")
    out = np.empty(len(start), dtype="int64")
    for k in range(len(start)):
        seg = (hi if typ[k] == 1 else lo)[a[k]:b[k]]
        j = np.flatnonzero(seg == price[k])
        if len(j) == 0:
            raise ValueError("extreme price not found in its own bar's minutes")
        out[k] = t[a[k] + j[0]]
    return out


def alternate(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """Section 4: swings alternate high, low, high. A same-type swing that is strictly more extreme
    replaces the earlier one at its own confirmation time; otherwise it is dropped. Processing is in
    confirmation order, so the result for swings with c <= t uses nothing after t."""
    keep: list[int] = []
    log: list[dict] = []
    typ = df["type"].to_numpy()
    price = df["price"].to_numpy()
    for k in range(len(df)):
        if keep and typ[keep[-1]] == typ[k]:
            j = keep[-1]
            better = price[k] > price[j] if typ[k] == 1 else price[k] < price[j]
            log.append({"replaced": int(j) if better else int(k), "by": int(k) if better else int(j),
                        "at_c": int(df["c"].iat[k]), "kept_new": bool(better)})
            if better:
                keep[-1] = k
            continue
        keep.append(k)
    return df.iloc[keep].reset_index(drop=True), log


def known_at(raw: pd.DataFrame, t_ns: int) -> pd.DataFrame:
    """The alternated swing list as known at t: alternation over the raw swings with c <= t."""
    return alternate(raw[raw["c"].to_numpy() <= t_ns])[0]


def inside_leg(internal: pd.DataFrame, major: pd.DataFrame) -> pd.DataFrame:
    """Q6: internal swings after the start of the current major leg (the earlier of the last major
    high and low) and strictly between that major low and high. Both lists as known at t."""
    hs, ls = major[major["type"] == 1], major[major["type"] == -1]
    if len(hs) == 0 or len(ls) == 0:
        return internal.iloc[0:0]
    H, L = hs.iloc[-1], ls.iloc[-1]
    start = min(H["e"], L["e"])
    m = (internal["e"].to_numpy() > start) & (internal["price"].to_numpy() < H["price"]) & (
        internal["price"].to_numpy() > L["price"])
    return internal[m]


def atr15_at(bars15: pd.DataFrame, t_ns: np.ndarray) -> np.ndarray:
    """ATR15 of the last 15m bar closed at or before each time (the 15m close coinciding with a 1h
    or 4h close)."""
    end = ns(bars15["end"])
    k = np.searchsorted(end, t_ns, side="right") - 1
    a = bars15["atr"].to_numpy(float)
    out = np.full(len(k), np.nan)
    ok = k >= 0
    out[ok] = a[k[ok]]
    return out


def elapsed_minutes(minutes: pd.DataFrame, a_ns: np.ndarray, b_ns: np.ndarray) -> np.ndarray:
    """Regular-session minutes from a to b (overnight and weekends count zero)."""
    t = ns(minutes.index)
    return np.searchsorted(t, b_ns, side="left") - np.searchsorted(t, a_ns, side="left")


def measures(sw: pd.DataFrame, minutes: pd.DataFrame, bars15: pd.DataFrame) -> pd.DataFrame:
    """Q5, Q46: lag c - e and the bar-close lag in elapsed regular-session minutes; move before
    usable in ATR15(c) and in the definition's own ATR at c. Uses only prices up to c."""
    out = sw.copy()
    out["lag_min"] = elapsed_minutes(minutes, sw["e"].to_numpy(), sw["c"].to_numpy())
    out["lag_bar_close_min"] = elapsed_minutes(minutes, sw["ext_end"].to_numpy(), sw["c"].to_numpy())
    out["atr15_c"] = atr15_at(bars15, sw["c"].to_numpy())
    move = (sw["price"] - sw["close_c"]) * sw["type"]
    out["move_atr15"] = move / out["atr15_c"]
    out["move_own_atr"] = move / sw["atr_c"]
    return out
