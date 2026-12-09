"""Synthetic random-walk minutes with volatility matched to a real symbol by minute of session.

Used to check the pipeline on data that has no edge by construction (plan section 7.2).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .bars import rth_minutes
from .config import ns


def vol_profile(minutes_utc: pd.DataFrame, sess: pd.DataFrame) -> tuple[np.ndarray, float]:
    """Std of 1-minute log returns by minute of session (0..389), and std of the overnight gap."""
    rth = rth_minutes(minutes_utc, sess)
    lc = np.log(rth["close"].to_numpy())
    lo = np.log(rth["open"].to_numpy())
    slot = ((ns(rth.index) - ns(sess["open"].reindex(rth["session"]))) // 60_000_000_000).astype(int)
    first = rth["session"].ne(rth["session"].shift()).to_numpy()
    r = lc - lo                       # within-minute move
    prof = pd.Series(r).groupby(slot).std().reindex(range(390)).ffill().to_numpy()
    prev_close = np.r_[np.nan, lc[:-1]]
    gap = (lo - prev_close)[first][1:]
    return prof, float(np.nanstd(gap))


def simulate(sess: pd.DataFrame, prof: np.ndarray, gap_sd: float, start_price: float, substeps: int,
             seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx, sl = [], []
    for _, r in sess.iterrows():
        x = pd.date_range(r["open"], r["close"], freq="1min", inclusive="left")
        idx.append(x)
        sl.append(np.arange(len(x)))
    index = idx[0].append(idx[1:])
    slot = np.concatenate(sl)
    n = len(index)
    sd = prof[slot] / np.sqrt(substeps)
    steps = rng.normal(0.0, 1.0, (n, substeps)) * sd[:, None]
    gaps = np.where(slot == 0, rng.normal(0.0, gap_sd, n), 0.0)
    gaps[0] = 0.0
    path = np.cumsum(steps, axis=1)
    start_lvl = np.cumsum(gaps + np.r_[0.0, path[:-1, -1]])
    lv = start_lvl[:, None] + path
    o = start_lvl
    c = lv[:, -1]
    h = np.maximum(o, lv.max(axis=1))
    l = np.minimum(o, lv.min(axis=1))
    p = lambda a: start_price * np.exp(a)
    df = pd.DataFrame({"open": p(o), "high": p(h), "low": p(l), "close": p(c), "volume": 1.0},
                      index=pd.DatetimeIndex(index).tz_convert("UTC").as_unit("ns"))
    df.index.name = "start"
    return df
