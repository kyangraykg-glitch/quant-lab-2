"""Statistics for stage 4: exact win-rate interval, week-block bootstrap, Holm, MDE."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import beta


def clopper_pearson(k: int, n: int, level: float = 0.95) -> tuple[float, float]:
    if n == 0:
        return (np.nan, np.nan)
    a = 1 - level
    lo = 0.0 if k == 0 else beta.ppf(a / 2, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(1 - a / 2, k + 1, n - k)
    return float(lo), float(hi)


def week_ids(times: pd.Series) -> np.ndarray:
    t = pd.to_datetime(times)
    wk = (t.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
          - pd.to_timedelta(t.dt.tz_convert("America/New_York").dt.weekday, unit="D"))
    return pd.factorize(wk)[0]


def block_bootstrap_means(values: dict[str, np.ndarray], blocks: np.ndarray, reps: int, seed: int) -> dict:
    """Resample whole blocks with replacement; return bootstrap distributions of the mean of each
    value array (all arrays share the same rows and blocks)."""
    rng = np.random.default_rng(seed)
    nb = blocks.max() + 1
    cnt = np.bincount(blocks, minlength=nb).astype(float)
    sums = {k: np.bincount(blocks, weights=v, minlength=nb) for k, v in values.items()}
    W = rng.multinomial(nb, np.full(nb, 1.0 / nb), size=reps).astype(float)
    den = W @ cnt
    return {k: (W @ s) / den for k, s in sums.items()}


def boot_summary(obs: float, dist: np.ndarray) -> dict:
    lo, hi = np.percentile(dist, [2.5, 97.5])
    p = float(np.mean(dist - obs >= obs))      # centred bootstrap, H1: mean > 0
    return {"mean": float(obs), "ci95": [float(lo), float(hi)], "se": float(dist.std(ddof=1)),
            "p_one_sided": p}


def holm(pvals: dict[str, float]) -> dict[str, float]:
    keys = sorted(pvals, key=lambda k: (np.nan_to_num(pvals[k], nan=1.0)))
    m = len(keys)
    out, running = {}, 0.0
    for i, k in enumerate(keys):
        p = 1.0 if pvals[k] is None or not np.isfinite(pvals[k]) else pvals[k]
        running = max(running, min(1.0, (m - i) * p))
        out[k] = running
    return out


def max_drawdown(r: np.ndarray) -> float:
    if len(r) == 0:
        return 0.0
    eq = np.cumsum(r)
    peak = np.maximum.accumulate(np.r_[0.0, eq])[1:]
    return float((eq - peak).min())


def longest_losing_streak(r: np.ndarray) -> int:
    best = cur = 0
    for x in r:
        cur = cur + 1 if x <= 0 else 0
        best = max(best, cur)
    return best
