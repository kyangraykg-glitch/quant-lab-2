"""A2 inference (rules sections 8 and 16). Pure functions of arrays; validated on synthetic null data
(scripts/lab5_a2_null_check.py) before any real outcome is computed.

- block_bootstrap_t: mean of per-event values (Delta = event minus its controls' mean), two-sided
  p-value from the studentized statistic with calendar-week blocks resampled (cluster-robust SE).
- permutation_p: labels shuffled within blocks; any statistic.
- cluster_ci: percentile interval from resampling clusters (sessions).
- walk_forward: expanding-window ridge, penalty by inner CV inside each training fold, purge before
  each test year; returns out-of-fold predictions."""
from __future__ import annotations

import numpy as np


def _cluster_sums(x: np.ndarray, g: np.ndarray):
    u, inv = np.unique(g, return_inverse=True)
    return np.bincount(inv, weights=x, minlength=len(u)), np.bincount(inv, minlength=len(u)).astype(float)


def block_bootstrap_t(x, blocks, reps: int, seed: int, alpha: float = 0.05) -> dict:
    x = np.asarray(x, float)
    s, n = _cluster_sums(x, np.asarray(blocks))
    N, W = n.sum(), len(n)
    m = s.sum() / N
    se = np.sqrt(np.sum((s - n * m) ** 2)) / N
    rng = np.random.default_rng(seed)
    cnt = np.stack([np.bincount(rng.integers(0, W, W), minlength=W) for _ in range(reps)]).astype(float)
    Sb, Nb = cnt @ s, cnt @ n
    mb = Sb / Nb
    # cluster-robust SE inside each resample: sum_w c_w (s_w - n_w mb)^2
    seb = np.sqrt(np.einsum("rw,rw->r", cnt, (s[None, :] - n[None, :] * mb[:, None]) ** 2)) / Nb
    t = (mb - m) / seb
    tobs = m / se if se > 0 else 0.0
    p = float((np.sum(np.abs(t) >= abs(tobs)) + 1) / (reps + 1))
    lo, hi = np.quantile(t, [1 - alpha / 2, alpha / 2])
    return {"mean": float(m), "se": float(se), "t": float(tobs), "p": p, "n": int(N), "blocks": int(W),
            "ci": [float(m - lo * se), float(m - hi * se)], "alpha": alpha}


def permutation_p(stat, labels, blocks, reps: int, seed: int) -> dict:
    """stat(labels) -> float. Labels are permuted within each block."""
    labels, blocks = np.asarray(labels), np.asarray(blocks)
    obs = stat(labels)
    rng = np.random.default_rng(seed)
    base = np.argsort(blocks, kind="stable")              # positions grouped by block
    null = np.empty(reps)
    for r in range(reps):
        shuf = np.lexsort((rng.random(len(blocks)), blocks))   # grouped by block, random order inside
        perm = labels.copy()
        perm[base] = labels[shuf]
        null[r] = stat(perm)
    return {"stat": float(obs), "p": float((np.sum(np.abs(null) >= abs(obs)) + 1) / (reps + 1)), "reps": reps}


def cluster_ci(fn, clusters, reps: int, seed: int, alpha: float = 0.05) -> list[float]:
    """fn(index array) -> float; clusters resampled with replacement."""
    clusters = np.asarray(clusters)
    u, inv = np.unique(clusters, return_inverse=True)
    members = [np.flatnonzero(inv == k) for k in range(len(u))]
    rng = np.random.default_rng(seed)
    vals = [fn(np.concatenate([members[k] for k in rng.integers(0, len(u), len(u))])) for _ in range(reps)]
    return [float(np.quantile(vals, alpha / 2)), float(np.quantile(vals, 1 - alpha / 2))]


# ------------------------------------------------------------------ walk-forward ridge
def _ridge(X, y, lam):
    Xm, ym = X.mean(0), y.mean()
    sd = X.std(0); sd[sd == 0] = 1
    Z = (X - Xm) / sd
    b = np.linalg.solve(Z.T @ Z + lam * np.eye(Z.shape[1]), Z.T @ (y - ym))
    return lambda Xn: ((Xn - Xm) / sd) @ b + ym


def _inner_lambda(X, y, groups, lams, folds):
    u = np.unique(groups)
    parts = np.array_split(u, folds)
    best, err = lams[0], np.inf
    for lam in lams:
        e = 0.0
        for p in parts:
            te = np.isin(groups, p)
            if te.all() or not te.any():
                continue
            f = _ridge(X[~te], y[~te], lam)
            e += float(np.sum((f(X[te]) - y[te]) ** 2))
        if e < err:
            best, err = lam, e
    return best


def walk_forward(X, y, year, session_rank, test_years, purge: int, lams, inner_folds: int):
    """Out-of-fold predictions for events in test_years; training uses earlier years only, minus the
    `purge` sessions before the test year's first session. Preprocessing (standardisation) and the
    penalty are fitted inside the training fold."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    pred = np.full(len(y), np.nan)
    for ty in test_years:
        te = year == ty
        if not te.any():
            continue
        first = session_rank[te].min()
        tr = (year < ty) & (session_rank < first - purge)
        if tr.sum() < X.shape[1] + 2:
            continue
        lam = _inner_lambda(X[tr], y[tr], year[tr], lams, inner_folds)
        pred[te] = _ridge(X[tr], y[tr], lam)(X[te])
    return pred


def policy_net(pred, y_gross, cost):
    """Trade an event when its predicted gross outcome exceeds its stress round trip; net per candidate
    event (not traded = 0). Cost is applied once, to traded events only."""
    trade = pred > cost
    return np.where(trade, y_gross - cost, 0.0)


def auc(y, s) -> float:
    y, s = np.asarray(y, bool), np.asarray(s, float)
    r = np.argsort(np.argsort(s)) + 1.0
    n1, n0 = y.sum(), (~y).sum()
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else float("nan")
