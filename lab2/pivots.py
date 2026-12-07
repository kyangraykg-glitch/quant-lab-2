"""Confirmed swing pivots and trend (docs/rules.md sections 2 and 3).

A pivot at bar i needs N bars on each side, so it is CONFIRMED at the end of bar i+N.
Nothing may use it before then.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import ns


@dataclass
class Pivots:
    price: np.ndarray        # pivot price (high for swing highs, low for swing lows)
    idx: np.ndarray          # bar index of the pivot in its timeframe
    confirmed_ns: np.ndarray # end of bar idx+N
    start_ns: np.ndarray     # start of the pivot bar

    def known(self, t_ns: int) -> int:
        """How many pivots are confirmed at or before t_ns (they are sorted by confirmation)."""
        return int(np.searchsorted(self.confirmed_ns, t_ns, side="right"))


def find_pivots(bars: pd.DataFrame, n: int) -> tuple[Pivots, Pivots]:
    """Swing high: strictly above the N highs before, at least as high as the N highs after
    (ties go to the first bar). Swing low mirrors it. Returns (highs, lows)."""
    h = bars["high"].to_numpy(float)
    l = bars["low"].to_numpy(float)
    end = ns(bars["end"])
    start = ns(bars.index)
    m = len(h)
    hi_i, lo_i = [], []
    for i in range(n, m - n):
        if h[i] > h[i - n:i].max() and h[i] >= h[i + 1:i + n + 1].max():
            hi_i.append(i)
        if l[i] < l[i - n:i].min() and l[i] <= l[i + 1:i + n + 1].min():
            lo_i.append(i)

    def mk(ids, arr):
        ids = np.asarray(ids, dtype=np.int64)
        return Pivots(arr[ids], ids, end[ids + n] if len(ids) else ids, start[ids])

    return mk(hi_i, h), mk(lo_i, l)


def trend_up(highs: Pivots, lows: Pivots, t_ns: int) -> bool:
    """Last two confirmed highs rising AND last two confirmed lows rising, as known at t_ns."""
    kh, kl = highs.known(t_ns), lows.known(t_ns)
    if kh < 2 or kl < 2:
        return False
    return highs.price[kh - 1] > highs.price[kh - 2] and lows.price[kl - 1] > lows.price[kl - 2]


def break_times(highs: Pivots, bars: pd.DataFrame) -> np.ndarray:
    """For each swing high, the end time of the first later bar that CLOSED above it (int64 max if never)."""
    c = bars["close"].to_numpy(float)
    end = ns(bars["end"])
    out = np.full(len(highs.price), np.iinfo(np.int64).max, dtype=np.int64)
    for j, (i, p) in enumerate(zip(highs.idx, highs.price)):
        later = np.flatnonzero(c[i + 1:] > p)
        if len(later):
            out[j] = end[i + 1 + later[0]]
    return out
