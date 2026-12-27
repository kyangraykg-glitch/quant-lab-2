"""Arithmetic for the two draft HTC observation documents.

Reads only the committed HTC-A/HTC-B trade ledgers (75 setups, 2016 to 2026-12-18). Reads no market data and runs no
strategy code. The odds resample past HTC-A results (20,000 draws, seed 0), shifted so that their true average is a chosen
value. They show how a 30-trade review behaves; they are not a forecast.
"""
import pathlib
from math import exp, factorial

import numpy as np
import pandas as pd

EV = pathlib.Path(__file__).resolve().parents[2] / "consolidated/evidence"
DRAWS = 20_000
LB = 1.282      # one-sided 90%


def book(c, kind):
    return pd.concat([pd.read_csv(EV / f"trades_{c}_frozen_{kind}_P{i}.csv.gz") for i in (1, 2, 3)], ignore_index=True)


def describe(name, d):
    r = d.sort_values("exit_ns").stress_R.to_numpy()
    s = np.sort(r)[::-1]
    c = np.r_[0, r.cumsum()]
    print(f"{name}: n={len(r)} win={(r > 0).mean():.1%} mean={r.mean():+.3f}R sd={r.std(ddof=1):.2f} median={np.median(r):+.2f} "
          f"PF={r[r > 0].sum() / -r[r <= 0].sum():.2f} DD={(np.maximum.accumulate(c) - c).max():.1f}R "
          f"best 1/3/5 share={s[:1].sum() / r.sum():.0%}/{s[:3].sum() / r.sum():.0%}/{s[:5].sum() / r.sum():.0%} "
          f"worst={r.min():.2f}R losses beyond 1.2R={(r < -1.2).sum()}")


def outcomes(r0, true, n, rng):
    x = rng.choice(r0 - r0.mean() + true, (DRAWS, n))
    mu = x.mean(1)
    loss = np.where(x <= 0, -x, 0).sum(1)
    pf = np.where(x > 0, x, 0).sum(1) / np.maximum(loss, 1e-9)
    c = np.c_[np.zeros(DRAWS), x.cumsum(1)]
    dd = (np.maximum.accumulate(c, 1) - c).max(1)
    ex3 = np.sort(x, 1)[:, :-3].sum(1)
    lb = mu - LB * x.std(1, ddof=1) / n ** .5
    ok = (mu >= .30) & (pf >= 1.75) & (dd <= 15) & (ex3 > 0) & (lb > 0)
    return (mu <= 0).mean(), ((mu > 0) & ~ok).mean(), ok.mean(), (ok & ((x > 0).mean(1) >= .5)).mean()


for kind in ("setup", "portfolio"):
    for c in ("HTC-A", "HTC-B"):
        describe(f"{c} {kind}", book(c, kind))
a, b = book("HTC-A", "setup"), book("HTC-B", "setup")
m = a.merge(b, on=["instrument", "entry_ns"], suffixes=("_a", "_b"), validate="1:1")
d = m.stress_R_b - m.stress_R_a
print(f"\npairs={len(m)} same fill and risk={np.allclose(m.fill_a, m.fill_b) and np.allclose(m.risk_a, m.risk_b)} "
      f"B-A mean={d.mean():+.3f}R sd={d.std():.2f} better/worse/equal={(d > 1e-6).sum()}/{(d < -1e-6).sum()}/{(d.abs() <= 1e-6).sum()} "
      f"90% range of a 30-pair average=+/-{1.645 * d.std() / 30 ** .5:.2f}R correlation={m.stress_R_a.corr(m.stress_R_b):.2f}")
t = a.sort_values("entry_ns")
day = pd.to_datetime(t.entry_ns).dt.normalize()
start, n = None, 0
for x in day:
    if start is None or (x - start).days > 7:
        start, n = x, n + 1
print(f"{len(t)} setups fall in {n} separate one-week entry clusters")
r0 = a.stress_R.to_numpy()
rng = np.random.default_rng(0)
print("\ntrue average | reject | inconclusive | consider | consider and win>=50%   (30 trades)")
for true in (0, .15, .30, r0.mean()):
    print(f"{true:+.2f}R | " + " | ".join(f"{v:.0%}" for v in outcomes(r0, true, 30, rng)))
years = 4.99
print("\nchance of enough closed trades by 2031-12-31 (Poisson)")
for name, rate in (("2016-2026 setup rate", 75 / 10.96), ("2025-26 rate", 9 / 1.96)):
    tail = lambda k: 1 - sum(exp(-rate * years) * (rate * years) ** i / factorial(i) for i in range(k))
    print(f"{name} {rate:.1f}/year: 30 trades take {30 / rate:.1f} years; P(>=30)={tail(30):.0%} P(>=12)={tail(12):.0%}")
