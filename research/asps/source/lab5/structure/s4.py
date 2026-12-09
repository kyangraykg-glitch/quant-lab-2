"""S4: rank by lookback (Donchian style). An N = 3 fractal pivot counts only if it is the extreme of
the L bars ending at the pivot bar (Q37), confirmed by the fractal rule. Q53: strictly above (below)
the L - 1 bars before it, and a full window is needed."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .common import finish, fractal_idx, records, warm_mask


def ranked(bars, tf, n, L):
    b = bars[tf]
    h, l = b["high"].to_numpy(float), b["low"].to_numpy(float)
    hi, lo = fractal_idx(b, n)
    hi, lo = hi[warm_mask(b, hi) & (hi >= L - 1)], lo[warm_mask(b, lo) & (lo >= L - 1)]
    keep_h = np.array([h[i] > h[i - L + 1:i].max() for i in hi], bool)
    keep_l = np.array([l[i] < l[i - L + 1:i].min() for i in lo], bool)
    hi = hi[keep_h] if len(hi) else hi
    lo = lo[keep_l] if len(lo) else lo
    df = pd.concat([records(b, 1, hi, hi + n), records(b, -1, lo, lo + n)], ignore_index=True)
    df = finish(df, bars["1m"])
    df["tf"] = tf
    return df


def detect(cfg, bars, p):
    args = (p["base_n_bars"], p["lookback_bars"])
    return {"major": ranked(bars, cfg["bars.major_tf"], *args),
            "internal": ranked(bars, cfg["bars.internal_tf"], *args),
            "context": ranked(bars, cfg["bars.context_tf"], *args)}
