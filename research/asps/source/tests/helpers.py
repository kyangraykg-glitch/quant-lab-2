"""Hand-made and synthetic bars for tests. Never written to results/."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab2.calendar import sessions

TZ = "America/New_York"


def minutes_for(days: list[str], path_fn=None, seed: int = 0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """1-minute RTH bars (UTC index) for the given sessions with a random-walk path."""
    sess = sessions(days[0], days[-1], "XNYS", TZ)
    sess = sess.loc[pd.DatetimeIndex(days)]
    rng = np.random.default_rng(seed)
    idx = []
    for _, r in sess.iterrows():
        idx.append(pd.date_range(r["open"], r["close"], freq="1min", inclusive="left"))
    idx = idx[0].append(idx[1:]) if len(idx) > 1 else idx[0]
    n = len(idx)
    c = 100 + np.cumsum(rng.normal(0, 0.05, n)) if path_fn is None else path_fn(n)
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + 0.01
    l = np.minimum(o, c) - 0.01
    df = pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "volume": 100.0},
                      index=pd.DatetimeIndex(idx).tz_convert("UTC").as_unit("ns"))
    df.index.name = "start"
    return df, sess


class Cfg(dict):
    def __getitem__(self, k):
        return dict.__getitem__(self, k)


def cfg():
    from lab2.config import Config
    return Config.load()
