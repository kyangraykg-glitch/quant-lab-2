"""Synthetic, side-normalised contexts for the rb.py tests and the runner's --synthetic mode. No market data."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import model as F
from lab5.structure.common import fractal_idx

MIN = 60 * 10**9
DAY = 24 * 60 * MIN
OPEN0 = pd.Timestamp("2030-01-07 14:30", tz="UTC").value          # 09:30 ET (EST)
BPS = 26                                                            # 15m bars per regular session
CN = F.Contract(**json.loads((Path(__file__).resolve().parents[1] / "execution_foundation/contract.json").read_text()))


def empty_ema(n):
    z = lambda: np.zeros(n, int)
    return {"avail": np.zeros(n, bool), "src_end": z(), "loose": z(), "broad": z(), "broad_prev": z(), "mom": z(),
            "cross": z(), "cross_ts": z(), "new_event": np.zeros(n, bool), "last_cross_dir": z(), "last_cross_ts": z()}


def world(C, H=None, L=None, O=None, A=1.0, sessions=None, early_close=None, d=1, sym="SYN"):
    """15m bars laid into regular sessions (26 bars each), with 1H candles of 4 bars from the open,
    minute arrays tracing each bar (open, high at minute 5, low at minute 10, close at minute 14)."""
    C = np.asarray(C, float)
    n = len(C)
    O = np.r_[C[0], C[:-1]] if O is None else np.asarray(O, float)
    H = np.maximum(O, C) + 0.0 if H is None else np.asarray(H, float)
    L = np.minimum(O, C) - 0.0 if L is None else np.asarray(L, float)
    ns = (n + BPS - 1) // BPS if sessions is None else sessions
    opens = np.array([OPEN0 + s * DAY for s in range(ns)])
    closes = opens + 390 * MIN
    if early_close:
        for s, mins in early_close.items():
            closes[s] = opens[s] + mins * MIN
    sid15 = np.arange(n) // BPS
    j = np.arange(n) % BPS
    start15 = opens[sid15] + j * 15 * MIN
    t15 = start15 + 15 * MIN
    et_min = 9 * 60 + 30 + (j + 1) * 15
    last15 = (t15 == closes[sid15]) | (j == BPS - 1)
    mask = t15 <= closes[sid15]
    X = {"sym": sym, "d": d, "t15": t15, "start15": start15, "O": O, "H": H, "L": L, "C": C,
         "A": np.full(n, float(A)) if np.isscalar(A) else np.asarray(A, float),
         "mask": mask, "last15": last15, "et_min": et_min, "close_ns": closes[sid15], "sess15": sid15.copy(),
         "zones": [np.zeros((0, 4)) for _ in range(n)], "tl_self": np.full(n, np.nan), "tl_proj": np.full(n, np.nan),
         "st1h": np.zeros(n, int), "st4h": np.zeros(n, int), "al1h": np.zeros(n, int), "al15": np.zeros(n, int),
         "sid15": sid15.copy(), "sess_ok": np.ones(ns, bool),
         "prot": np.full(n, np.nan), "prot_id": np.full(n, -1),
         "ema": {tf: empty_ema(n) for tf in ("1h", "4h")}}
    df = pd.DataFrame({"high": H, "low": L})
    hi, lo = fractal_idx(df, 2)
    X["sup"] = (lo, lo + 2, L[lo])
    X["fav"] = (hi, hi + 2, H[hi])
    # 1H candles: bars 0-3, 4-7, ... of each session
    g = sid15 * 100 + j // 4
    ends = np.flatnonzero(np.r_[g[1:] != g[:-1], True])
    starts = np.r_[0, ends[:-1] + 1]
    X["h1_start"], X["h1_end"], X["h1_C"] = start15[starts], t15[ends], C[ends].copy()
    # minutes
    t, sid, op, hi_, lo_, cl = [], [], [], [], [], []
    for b in range(n):
        for i in range(15):
            tt = start15[b] + i * MIN
            if tt >= closes[sid15[b]]:
                continue
            p = O[b] + (C[b] - O[b]) * i / 14
            t.append(tt); sid.append(sid15[b]); op.append(p); cl.append(p)
            hi_.append(H[b] if i == 5 else max(p, min(H[b], p)))
            lo_.append(L[b] if i == 10 else min(p, max(L[b], p)))
    t = np.array(t)
    m = {"t": t, "sid": np.array(sid), "su": np.arange(ns), "open": np.array(op), "high": np.array(hi_),
         "low": np.array(lo_), "close": np.array(cl)}
    m["flat"] = np.searchsorted(t, closes - 5 * MIN)
    X["m"] = m
    X["verify"] = {"fractal_n": 2, "flat_minutes": 5, "session_close": closes,
                   "major": {"type": np.zeros(0, int), "price": np.zeros(0), "c": np.zeros(0, np.int64),
                             "e": np.zeros(0, np.int64)},
                   "bos_bars": np.zeros(0, int), "tl_snapshot_time": np.full(n, -1, np.int64),
                   "tf_end": {"15m": t15, "1h": X["h1_end"]}, "tf_start": {"15m": start15, "1h": X["h1_start"]}}
    X["MT"] = {"15m": {"end": t15, "start": start15, "H": H, "L": L, "C": C, "O": O,
                       "fav": np.sort(hi), "sup": np.sort(lo)}}
    return X


def set_zone(X, lo, hi, strength=2, bits=1, frm=0, to=None):
    to = len(X["C"]) if to is None else to
    for q in range(frm, to):
        X["zones"][q] = np.vstack([X["zones"][q], [lo, hi, strength, bits]])


def base_breakout(n=104, after=100.9):
    """A long breakout of the significant zone edge 100.0 at k=10, confirmed at q=11.
    Swing low 98.0 at bar 6 (confirmed bar 8). Stop 97.95, anchor 100.92, rho 2.97, target 103.89."""
    C = np.full(n, 99.0)
    O = np.full(n, 99.0)
    H = np.full(n, 99.3)
    L = np.full(n, 98.7)
    L[6] = 98.0
    O[10], H[10], L[10], C[10] = 99.2, 100.6, 99.1, 100.5
    O[11], H[11], L[11], C[11] = 100.5, 101.0, 100.45, 100.9
    O[12:], C[12:] = 100.85, after
    H[12:], L[12:] = np.maximum(O[12:], C[12:]) + 0.05, np.minimum(O[12:], C[12:]) - 0.05
    return C, H, L, O


def breakout_world(**kw):
    C, H, L, O = base_breakout(kw.pop("n", 104), kw.pop("after", 100.9))
    for key in ("C", "H", "L", "O"):
        if key in kw:
            for i, v in kw.pop(key).items():
                {"C": C, "H": H, "L": L, "O": O}[key][i] = v
    X = world(C, H, L, O, **kw)
    set_zone(X, 99.5, 100.0, 2, 1)
    return X


def random_world(seed, n=BPS * 10, sym="SYN", d=1, reserved_session=3):
    """A seeded random-walk world with significant zones, structure, protected levels, EMA states, one reserved
    session and an early close: exercises every rb.py path (stops, targets, gaps, rejections, cancellations,
    re-breaks). Synthetic only."""
    rng = np.random.default_rng(seed)
    C = 100 + np.cumsum(rng.normal(0, 0.35, n))
    O = np.r_[C[0], C[:-1]] + rng.normal(0, 0.05, n)
    H = np.maximum(O, C) + rng.uniform(0, 0.3, n)
    L = np.minimum(O, C) - rng.uniform(0, 0.3, n)
    X = world(C, H, L, O, A=1.0, d=d, sym=sym, early_close={5: 210})
    for q in range(n):
        lv = np.round(C[max(q - 8, 0)], 1)
        X["zones"][q] = np.array([[lv - 0.3, lv, 2 + (q % 3 == 0), 1 + 2 * (q % 2)]])
    X["st1h"][:] = rng.choice([1, 1, 0, -1], n)
    X["st4h"][:] = rng.choice([1, 0, -1], n)
    X["al1h"][:] = rng.choice([1, 0, -1], n)
    X["al15"][:] = rng.choice([1, 0, -1], n, p=[0.45, 0.45, 0.1])
    X["prot"][:] = np.where(rng.random(n) < 0.7, np.minimum.accumulate(C) - 0.5, np.nan)
    X["prot_id"][:] = np.where(np.isfinite(X["prot"]), np.arange(n) // 20, -1)
    if reserved_session is not None:
        X["mask"][reserved_session * BPS:(reserved_session + 1) * BPS] = False
        X["sess_ok"][reserved_session] = False
    for tf in ("1h", "4h"):
        X["ema"][tf]["avail"][:] = True
        X["ema"][tf]["mom"][:] = rng.choice([1, -1], n)
        X["ema"][tf]["broad"][:] = rng.choice([1, 0, -1], n)
    return X
