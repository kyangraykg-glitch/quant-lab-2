"""S3: prominence. An N = 3 fractal pivot counts only if it stands out by at least k ATR from the
extreme opposite point among the W bars before the pivot and the bars from the pivot up to its
confirmation (Q36), ATR = the definition's own timeframe ATR at c. Q53: the pivot needs a full
window of W earlier bars."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .common import finish, fractal_idx, records, warm_mask


def prominent(bars, tf, n, k, w):
    b = bars[tf]
    h, l, a = (b[c].to_numpy(float) for c in ("high", "low", "atr"))
    hi, lo = fractal_idx(b, n)
    hi, lo = hi[warm_mask(b, hi) & (hi >= w)], lo[warm_mask(b, lo) & (lo >= w)]
    keep_h = np.array([h[i] - l[i - w:i + n + 1].min() >= k * a[i + n] for i in hi], bool)
    keep_l = np.array([h[i - w:i + n + 1].max() - l[i] >= k * a[i + n] for i in lo], bool)
    hi = hi[keep_h] if len(hi) else hi
    lo = lo[keep_l] if len(lo) else lo
    df = pd.concat([records(b, 1, hi, hi + n), records(b, -1, lo, lo + n)], ignore_index=True)
    df = finish(df, bars["1m"])
    df["tf"] = tf
    return df


def detect(cfg, bars, p):
    args = (p["base_n_bars"], p["k_atr"], p["window_bars"])
    return {"major": prominent(bars, cfg["bars.major_tf"], *args),
            "internal": prominent(bars, cfg["bars.internal_tf"], *args),
            "context": prominent(bars, cfg["bars.context_tf"], *args)}
