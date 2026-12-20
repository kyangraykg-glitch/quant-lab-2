"""P-MR3 (PMR3_SPEC.md): NB events, matched non-bullish controls, structure state, next-session excursions."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pmr  # noqa: E402
import pmr2  # noqa: E402


def structure_state(I):
    """Mirror of htc_eval.d1_simple: bullish / bearish / mixed / insufficient, confirmed by close x."""
    import htc
    d = I.d
    H, L = d["high"].to_numpy(), d["low"].to_numpy()
    sh, sl = htc.fractals(np.nan_to_num(H, nan=-np.inf), np.nan_to_num(L, nan=np.inf), 2)
    out = np.empty(len(d), object)
    for x in range(len(d)):
        a = np.flatnonzero(sh[:max(x - 1, 0)])
        b = np.flatnonzero(sl[:max(x - 1, 0)])
        if len(a) < 2 or len(b) < 2:
            out[x] = "insufficient"
            continue
        hr, lr = H[a[-1]] > H[a[-2]], L[b[-1]] > L[b[-2]]
        hf, lf = H[a[-1]] < H[a[-2]], L[b[-1]] < L[b[-2]]
        out[x] = "bullish" if hr and lr else "bearish" if hf and lf else "mixed"
    return out


def add_next_session(T, I):
    h, l, c = (I.d[k].to_numpy(float) for k in ("high", "low", "close"))
    A = np.asarray(I.atr, float)
    m = T["sym"].to_numpy() == I.sym
    s = T.loc[m, "s"].to_numpy()
    nx = np.minimum(s + 1, len(c) - 1)
    ok = s + 1 < len(c)
    T.loc[m, "mfe1"] = np.where(ok, (h[nx] - c[s]) / A[s], np.nan)
    T.loc[m, "mae1"] = np.where(ok, (c[s] - l[nx]) / A[s], np.nan)
    return T


def excess(T, ev, ctl, H):
    cm = T[ctl].groupby(["sym", "year"])[f"fwd{H}"].mean()
    E = T[ev]
    return E[f"fwd{H}"].to_numpy() - np.array([cm.get(k, np.nan) for k in zip(E["sym"], E["year"])])


def frames(T):
    """Returns (NB events, bullish events) with matched (xm*) and secondary (xs*) excess columns."""
    ev = pmr2.events(T)
    ctx = T["ctx"].to_numpy()
    base = ~T["reserved"].to_numpy() & T["complete"].to_numpy()
    ctl_nb = base & ~ctx & ~ev
    ctl_all = base & ~ev
    out = []
    for sel in (ev & ~ctx, ev & ctx):
        E = T[sel].copy()
        for H in pmr.HORIZONS:
            E[f"xm{H}"] = excess(T, sel, ctl_nb, H)
            E[f"xs{H}"] = excess(T, sel, ctl_all, H)
        out.append(E)
    return out[0], out[1], int(ctl_nb.sum())


def boot_diff(A, B, col, first, last, reps=5000, seed=0):
    months = pd.period_range(first, last, freq="M")
    ma, mb = pd.DatetimeIndex(A["date"]).to_period("M"), pd.DatetimeIndex(B["date"]).to_period("M")
    va, vb = A[col].to_numpy(), B[col].to_numpy()
    S = np.array([[va[ma == m].sum(), (ma == m).sum(), vb[mb == m].sum(), (mb == m).sum()] for m in months])
    idx = np.random.default_rng(seed).integers(0, len(months), size=(reps, len(months)))
    a = S[idx].sum(1)
    d = a[:, 0] / np.maximum(a[:, 1], 1) - a[:, 2] / np.maximum(a[:, 3], 1)
    return float(np.quantile(d, .05)), float(np.quantile(d, .95))
