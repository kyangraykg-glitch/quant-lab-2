"""Working behind the 'about 1 in 12' false-pass figure in HTC_30_TRADE_REVIEW_DRAFT.md, and how far it moves when the
assumptions change. Reads only the committed HTC-A setup ledger (75 past trades). No market data; no strategy code.
"""
import pathlib

import numpy as np
import pandas as pd

EV = pathlib.Path(__file__).resolve().parents[2] / "consolidated/evidence"
N, DRAWS, LB = 30, 20_000, 1.282      # LB: one-sided 90%
d = pd.concat([pd.read_csv(EV / f"trades_HTC-A_frozen_setup_P{i}.csv.gz") for i in (1, 2, 3)], ignore_index=True)
d = d.sort_values("entry_ns").reset_index(drop=True)
r = d.stress_R.to_numpy()
week = (d.entry_ns // (7 * 86400 * 10**9)).to_numpy()
groups = [np.flatnonzero(week == w) for w in np.unique(week)]


def score(x):
    n = x.shape[1]
    mu = x.mean(1)
    loss = np.where(x <= 0, -x, 0).sum(1)
    pf = np.where(x > 0, x, 0).sum(1) / np.maximum(loss, 1e-9)
    c = np.c_[np.zeros(len(x)), x.cumsum(1)]
    dd = (np.maximum.accumulate(c, 1) - c).max(1)
    return {"average >= +0.30R": mu >= .30, "profit factor >= 1.75": pf >= 1.75, "drawdown <= 15R": dd <= 15,
            "positive without best 3": np.sort(x, 1)[:, :-3].sum(1) > 0,
            "90% lower bound > 0": mu - LB * x.std(1, ddof=1) / n ** .5 > 0}


def singles(v, rng):
    return rng.choice(v, (DRAWS, N))


def weeks(v, rng):
    out = np.empty((DRAWS, N))
    for i in range(DRAWS):
        idx = []
        while len(idx) < N:
            idx.extend(groups[rng.integers(len(groups))])
        out[i] = v[idx[:N]]
    return out


shifted = r - r.mean()
win = r > 0
scaled = np.where(win, r * (-r[~win].sum() / r[win].sum()), r)
print(f"input: {len(r)} trades, average {r.mean():+.3f}R, spread {r.std(ddof=1):.2f}R")
print(f"worthless version, shifted : average {shifted.mean():+.3f}R, wins {(shifted > 0).mean():.0%}")
print(f"worthless version, smaller wins: average {scaled.mean():+.3f}R, wins {(scaled > 0).mean():.0%}, spread {scaled.std(ddof=1):.2f}R")
base = score(singles(shifted, np.random.default_rng(0)))
print("\nbase case: chance a worthless strategy meets each test, and all tests up to that point")
run = np.ones(DRAWS, bool)
for k, v in base.items():
    run &= v
    print(f"  {k:26s} {v.mean():6.1%}   cumulative {run.mean():6.1%}")
p = run.mean()
print(f"  all five: {p:.2%} = 1 in {1 / p:.1f}; simulation error about +/-{1.96 * (p * (1 - p) / DRAWS) ** .5:.2%}")
print("\nsensitivity (all five tests)")
for name, v, f in (("shifted, single trades (reported)", shifted, singles), ("shifted, whole weeks together", shifted, weeks),
                   ("smaller wins, single trades", scaled, singles), ("smaller wins, whole weeks together", scaled, weeks)):
    q = np.logical_and.reduce(list(score(f(v, np.random.default_rng(1))).values())).mean()
    print(f"  {name:36s} {q:.1%} = 1 in {1 / q:.0f}")
