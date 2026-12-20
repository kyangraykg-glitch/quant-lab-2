"""P-MR premise measurements (PMR_PREMISE_SPEC.md). No trade rules: forward returns vs matched controls only.
Daily inputs come from the frozen HTC construction (htc.load: RTH daily bars, Wilder ATR(14), reserved sessions,
reconciled dividends) and the HTC daily bullish-structure context (htc_eval.d1_simple)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(ASPS / "htc"))

HORIZONS = (1, 2, 3, 5)
PRIMARY_H = 3
COST = 0.04            # stressed round trip per share
DEFS = ("P1", "A2", "A3")


def tr_index(close, divs):
    """Total-return close: P_t = P_{t-1} (close_t + div_t) / close_{t-1}."""
    c = np.asarray(close, float)
    d = np.zeros(len(c))
    for i, v in divs.items():
        if 0 <= i < len(c):
            d[i] += v
    r = np.ones(len(c))
    r[1:] = (c[1:] + d[1:]) / c[:-1]
    r[~np.isfinite(r)] = np.nan
    P = np.full(len(c), np.nan)
    P[0] = c[0]
    for i in range(1, len(c)):
        P[i] = P[i - 1] * r[i] if np.isfinite(r[i]) and np.isfinite(P[i - 1]) else np.nan
    return P, d


def rsi2(P):
    """Wilder RSI(2) of P."""
    x = np.diff(P, prepend=np.nan)
    up, dn = np.where(x > 0, x, 0.0), np.where(x < 0, -x, 0.0)
    out = np.full(len(P), np.nan)
    au = ad = np.nan
    for i in range(1, len(P)):
        if not np.isfinite(x[i]):
            au = ad = np.nan
            continue
        if not np.isfinite(au):
            au, ad = up[i], dn[i]
            continue
        au, ad = (au + up[i]) / 2, (ad + dn[i]) / 2
        out[i] = 100.0 if ad == 0 else 100 - 100 / (1 + au / ad)
    return out


def conditions(P):
    n = len(P)
    p1 = np.zeros(n, bool)
    p1[2:] = (P[2:] < P[1:-1]) & (P[1:-1] < P[:-2])
    a2 = np.nan_to_num(rsi2(P), nan=100.0) < 10
    a3 = np.zeros(n, bool)
    for t in range(5, n):
        w = P[t - 5:t]
        a3[t] = np.isfinite(P[t]) and np.isfinite(w).all() and P[t] < w.min()
    return {"P1": p1, "A2": a2, "A3": a3}


def table(I, ctx):
    """One row per session with context, conditions and forward measurements (forward values NaN if incomplete)."""
    d = I.d
    o, h, l, c = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    P, div = tr_index(c, I.divs)
    n = len(c)
    A = np.asarray(I.atr, float)
    cond = conditions(P)
    T = pd.DataFrame({"sym": I.sym, "s": np.arange(n), "date": I.sess.index, "year": I.sess.index.year,
                      "ctx": np.asarray(ctx, bool), "reserved": np.asarray(I.reserved, bool), "atr": A, "close": c})
    for k, v in cond.items():
        T[k] = v
    T["cost"] = COST / A
    Popen = np.full(n, np.nan)
    Popen[1:] = P[:-1] * (o[1:] + div[1:]) / c[:-1]
    on_inc = np.full(n, np.nan)
    in_inc = np.full(n, np.nan)
    on_inc[1:] = P[:-1] * (o[1:] + div[1:] - c[:-1]) / c[:-1]
    in_inc[1:] = P[:-1] * (c[1:] - o[1:]) / c[:-1]
    scale = c / A
    for H in HORIZONS:
        f = np.full(n, np.nan)
        on = np.full(n, np.nan)
        nx = np.full(n, np.nan)
        for t in range(n - H):
            if np.isfinite(P[t]) and np.isfinite(P[t + H]):
                f[t] = (P[t + H] / P[t] - 1) * scale[t]
                on[t] = np.nansum(on_inc[t + 1:t + H + 1]) / P[t] * scale[t]
                nx[t] = (P[t + H] / Popen[t + 1] - 1) * scale[t]
        T[f"fwd{H}"], T[f"on{H}"], T[f"nextopen{H}"] = f, on, nx
        T[f"in{H}"] = f - on
    mae = np.full(n, np.nan)
    mfe = np.full(n, np.nan)
    complete = np.zeros(n, bool)
    for t in range(n - 5):
        w = slice(t + 1, t + 6)
        if not (np.isfinite(P[w]).all() and np.isfinite(l[w]).all() and np.isfinite(c[w]).all() and np.isfinite(P[t]) and np.isfinite(A[t])):
            continue
        complete[t] = True
        pos = np.flatnonzero(c[w] > c[t])           # first close above close_t (spec section 4)
        k = pos[0] if len(pos) else 4
        mae[t] = max(0.0, c[t] - l[t + 1:t + 2 + k].min()) / A[t]   # adverse excursion as a non-negative size
        mfe[t] = (h[t + 1:t + 4].max() - c[t]) / A[t]
    T["mae"], T["mfe3"], T["complete"] = mae, mfe, complete
    return T


def events(T, name):
    cond = T[name].to_numpy()
    prev = np.r_[False, cond[:-1]]
    ok = T["ctx"].to_numpy() & cond & ~prev & ~T["reserved"].to_numpy() & np.isfinite(T["atr"].to_numpy())
    return ok


def with_excess(T, name):
    """Events of a definition with excess over matched controls and over drift, per instrument-year."""
    ev = events(T, name)
    base = ~T["reserved"].to_numpy() & T["complete"].to_numpy()
    ctl = base & T["ctx"].to_numpy() & ~ev
    E = T[ev & T["complete"].to_numpy()].copy()
    for H in HORIZONS:
        cm = T[ctl].groupby(["sym", "year"])[f"fwd{H}"].mean()
        dm = T[base].groupby(["sym", "year"])[f"fwd{H}"].mean()
        key = list(zip(E["sym"], E["year"]))
        E[f"xs{H}"] = E[f"fwd{H}"].to_numpy() - np.array([cm.get(k, np.nan) for k in key])
        E[f"xd{H}"] = E[f"fwd{H}"].to_numpy() - np.array([dm.get(k, np.nan) for k in key])
    return E, int(ctl.sum())


def month_boot(E, col, reps=5000, seed=0, first="2016-01", last="2021-12"):
    months = pd.period_range(first, last, freq="M")
    em = pd.DatetimeIndex(E["date"]).to_period("M")
    v = E[col].to_numpy()
    sums = np.array([v[em == m].sum() for m in months])
    cnt = np.array([(em == m).sum() for m in months])
    idx = np.random.default_rng(seed).integers(0, len(months), size=(reps, len(months)))
    nn = cnt[idx].sum(1)
    mm = np.where(nn > 0, sums[idx].sum(1) / np.maximum(nn, 1), np.nan)
    return float(np.nanquantile(mm, .05)), float(np.nanquantile(mm, .95))
