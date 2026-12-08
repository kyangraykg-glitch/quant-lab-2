"""N-bar fractal pivots on one timeframe (shared by S0, S1, S5)."""
from __future__ import annotations

import pandas as pd

from .common import finish, fractal_idx, records, warm_mask


def pivots(bars: dict, tf: str, n: int) -> pd.DataFrame:
    b = bars[tf]
    hi, lo = fractal_idx(b, n)
    hi, lo = hi[warm_mask(b, hi)], lo[warm_mask(b, lo)]
    df = pd.concat([records(b, 1, hi, hi + n), records(b, -1, lo, lo + n)], ignore_index=True)
    df = finish(df, bars["1m"])
    df["tf"] = tf
    return df
