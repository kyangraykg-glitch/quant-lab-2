"""S6: leg-size rank. Base swings are N = 3 fractal pivots on 15m bars (Q38), alternated. At its
confirmation c, a base swing is major if its leg (from the previous opposite base swing, as known
at c) ranks at or above the quartile threshold among the base legs confirmed in the 60 sessions
ending with c's session (Q40, Q55), by size in the base bars' ATR at c (or by duration). At least
20 legs are needed in the window. Major swings are then alternated like any other; internal swings
are the other base swings. No 4h context swings."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .common import elapsed_minutes, empty
from .fractal import pivots


def detect(cfg, bars, p):
    base = pivots(bars, p["base_tf"], p["base_n_bars"])
    # Legs are read from the alternated sequence as known at each c (section 4 alternation).
    seq_price, seq_type, seq_e = [], [], []
    size, prev_e = np.full(len(base), np.nan), np.full(len(base), -1, dtype="int64")
    typ, price, e = base["type"].to_numpy(), base["price"].to_numpy(), base["e"].to_numpy()
    atr = base["atr_c"].to_numpy()
    accepted = np.zeros(len(base), bool)
    for k in range(len(base)):
        if seq_type and seq_type[-1] == typ[k]:
            better = price[k] > seq_price[-1] if typ[k] == 1 else price[k] < seq_price[-1]
            if not better:
                continue
            seq_price.pop(); seq_type.pop(); seq_e.pop()
        accepted[k] = True
        if seq_type:
            size[k] = abs(price[k] - seq_price[-1]) / atr[k]
            prev_e[k] = seq_e[-1]
        seq_price.append(price[k]); seq_type.append(typ[k]); seq_e.append(e[k])
    dur = np.full(len(base), np.nan)
    has = prev_e >= 0
    dur[has] = elapsed_minutes(bars["1m"], prev_e[has], e[has])
    metric = size if p["rank_by"] == "size" else dur
    sess = bars["1m"]["session"]
    t1m = bars["1m"].index
    sess_of = sess.to_numpy()[np.searchsorted(t1m.asi8, base["c"].to_numpy(), side="left") - 1]
    sess_codes = pd.Index(pd.unique(sess.to_numpy()))
    code = sess_codes.get_indexer(sess_of)
    q = cfg["stage1a.s6_quartile_percentile"][str(p["quartile"])]
    major = np.zeros(len(base), bool)
    ok = accepted & ~np.isnan(metric)
    idx = np.flatnonzero(ok)
    for pos, k in enumerate(idx):
        lo = code[k] - p["window_sessions"] + 1
        prev = idx[:pos]
        win = prev[code[prev] >= lo]
        if len(win) >= p["min_legs_in_window"]:
            major[k] = metric[k] >= np.percentile(metric[win], q)
    out = base.copy()
    out["leg_size"], out["leg_minutes"], out["major_flag"] = size, dur, major
    return {"major": out[major].reset_index(drop=True), "internal": out[~major].reset_index(drop=True),
            "context": empty().assign(tf=pd.Series(dtype=str))}
