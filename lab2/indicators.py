"""ATR (Wilder) computed causally."""
from __future__ import annotations

import numpy as np
import pandas as pd


def atr(bars: pd.DataFrame, length: int) -> np.ndarray:
    h = bars["high"].to_numpy(float)
    l = bars["low"].to_numpy(float)
    c = bars["close"].to_numpy(float)
    pc = np.r_[np.nan, c[:-1]]
    tr = np.where(np.isnan(pc), h - l, np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc))))
    out = np.full(len(tr), np.nan)
    if len(tr) < length:
        return out
    out[length - 1] = tr[:length].mean()
    for i in range(length, len(tr)):
        out[i] = (out[i - 1] * (length - 1) + tr[i]) / length
    return out
