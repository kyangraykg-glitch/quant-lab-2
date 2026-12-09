"""S2: ATR zigzag. A swing is confirmed once price reverses by k ATR from the running extreme, with
ATR = the Wilder ATR(14) of the bars the definition runs on, at the confirming bar's close (Q4).
Q52: the bar that sets a running extreme cannot confirm it (the order of a bar's high and low is
unknown); before the first swing both extremes are tracked and, if both reverse on the same bar, the
older extreme is confirmed first; ties keep the first bar."""
from __future__ import annotations

import numpy as np
from numba import njit

from .common import finish, records


@njit(cache=True)
def _zigzag(h, l, a, k):
    m = len(h)
    ext = np.empty(m, np.int64)
    conf = np.empty(m, np.int64)
    typ = np.empty(m, np.int64)
    n = 0
    s = 0
    while s < m and np.isnan(a[s]):
        s += 1
    if s >= m:
        return ext[:0], conf[:0], typ[:0]
    mode = 0                      # 0 undetermined, 1 tracking a high, -1 tracking a low
    hi, hidx, lo, lidx = h[s], s, l[s], s
    for j in range(s + 1, m):
        if mode == 0:
            if h[j] > hi:
                hi, hidx = h[j], j
            if l[j] < lo:
                lo, lidx = l[j], j
            up = j > lidx and h[j] >= lo + k * a[j]
            dn = j > hidx and l[j] <= hi - k * a[j]
            if up and (not dn or lidx <= hidx):
                ext[n], conf[n], typ[n] = lidx, j, -1
                n += 1
                mode = 1
                hi, hidx = h[lidx + 1], lidx + 1
                for q in range(lidx + 1, j + 1):
                    if h[q] > hi:
                        hi, hidx = h[q], q
            elif dn:
                ext[n], conf[n], typ[n] = hidx, j, 1
                n += 1
                mode = -1
                lo, lidx = l[hidx + 1], hidx + 1
                for q in range(hidx + 1, j + 1):
                    if l[q] < lo:
                        lo, lidx = l[q], q
        elif mode == 1:
            if h[j] > hi:
                hi, hidx = h[j], j
            elif l[j] <= hi - k * a[j]:
                ext[n], conf[n], typ[n] = hidx, j, 1
                n += 1
                mode = -1
                lo, lidx = l[hidx + 1], hidx + 1
                for q in range(hidx + 1, j + 1):
                    if l[q] < lo:
                        lo, lidx = l[q], q
        else:
            if l[j] < lo:
                lo, lidx = l[j], j
            elif h[j] >= lo + k * a[j]:
                ext[n], conf[n], typ[n] = lidx, j, -1
                n += 1
                mode = 1
                hi, hidx = h[lidx + 1], lidx + 1
                for q in range(lidx + 1, j + 1):
                    if h[q] > hi:
                        hi, hidx = h[q], q
    return ext[:n], conf[:n], typ[:n]


def zigzag(bars, tf, k):
    import pandas as pd
    b = bars[tf]
    ext, conf, typ = _zigzag(b["high"].to_numpy(float), b["low"].to_numpy(float), b["atr"].to_numpy(float),
                             float(k))
    df = pd.concat([records(b, 1, ext[typ == 1], conf[typ == 1]),
                    records(b, -1, ext[typ == -1], conf[typ == -1])], ignore_index=True)
    df = finish(df, bars["1m"])
    df["tf"] = tf
    return df


def detect(cfg, bars, p):
    return {"major": zigzag(bars, cfg["bars.major_tf"], p["k_atr"]),
            "internal": zigzag(bars, cfg["bars.internal_tf"], p["k_atr"]),
            "context": zigzag(bars, cfg["bars.context_tf"], p["k_atr"])}
