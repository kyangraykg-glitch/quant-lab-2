"""A2 16.10: size of the inference procedures on synthetic null data (no market data).
Scenarios: independent events; AR(1) serial dependence within weeks; same-date shocks shared by the
two instruments (clustered market events). A procedure passes when its rejection rate at 0.05 lies
within 2 Monte Carlo SE of 0.05. Writes results/lab5_a2_null_check.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from lab5 import stats_a2 as sa  # noqa: E402

OUT = c5.ROOT / "results" / "lab5_a2_null_check.json"


def sample(rng, scenario, weeks=300, per_week=8):
    wk = np.repeat(np.arange(weeks), per_week)
    date = wk * 5 + rng.integers(0, 5, len(wk))
    if scenario == "iid":
        x = rng.normal(0, 1, len(wk))
    elif scenario == "ar1":
        e = rng.normal(0, 1, len(wk)); x = np.empty_like(e); x[0] = e[0]
        for i in range(1, len(e)):
            x[i] = (0.5 * x[i - 1] if wk[i] == wk[i - 1] else 0) + e[i]
    else:                                     # clustered: a shock per date shared by both instruments
        shock = rng.normal(0, 1, date.max() + 1)
        x = 0.8 * shock[date] + rng.normal(0, 0.6, len(wk))
    return x - 0.0, wk, date


def main() -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    nc = cfg["a2.null_check"]
    rng = np.random.default_rng(nc["seed"])
    a = 0.05
    tol = nc["tolerance_se"] * np.sqrt(a * (1 - a) / nc["sims"])
    out = {"alpha": a, "sims": nc["sims"], "tolerance": round(float(tol), 4), "results": {}}
    for sc in ("iid", "ar1", "clustered"):
        rej_b = rej_p = 0
        for s in range(nc["sims"]):
            x, wk, date = sample(rng, sc)
            rej_b += sa.block_bootstrap_t(x, wk, nc["boot_reps"], int(rng.integers(1 << 30)))["p"] < a
            lab = rng.integers(0, 2, len(x))          # a label independent of the outcome
            stat = lambda L: x[L == 1].mean() - x[L == 0].mean()
            # permutation within day blocks: valid when labels are exchangeable within a block
            rej_p += sa.permutation_p(stat, lab, date, nc["perm_reps"], int(rng.integers(1 << 30)))["p"] < a
        for name, r in (("week_block_bootstrap_t", rej_b), ("within_day_permutation", rej_p)):
            rate = r / nc["sims"]
            out["results"][f"{sc}:{name}"] = {"rejection_rate": round(rate, 4), "pass": bool(abs(rate - a) <= tol)}
    # walk-forward ridge + policy under the null: the permutation test of M1 - M0 keeps its size
    rej, sims = 0, nc["model_sims"]
    for s in range(sims):
        n = 1200
        year = np.sort(rng.integers(2016, 2025, n)); rank = np.argsort(np.argsort(year + rng.random(n)))
        X0 = rng.normal(size=(n, 3)); z = rng.integers(0, 2, n).astype(float)
        y = 0.3 * X0[:, 0] + rng.normal(0, 1, n); cost = np.full(n, 0.05)
        yrs = cfg["a2.models.walk_forward_test_years"]

        def stat(zz):
            p0 = sa.walk_forward(X0, y, year, rank, yrs, cfg["a2.models.purge_sessions"], cfg["a2.models.ridge_alphas"], 3)
            p1 = sa.walk_forward(np.c_[X0, zz], y, year, rank, yrs, cfg["a2.models.purge_sessions"], cfg["a2.models.ridge_alphas"], 3)
            m = ~np.isnan(p0)
            return float(np.mean(sa.policy_net(p1[m], y[m], cost[m]) - sa.policy_net(p0[m], y[m], cost[m])))
        rej += sa.permutation_p(stat, z, rank // 20, nc["model_perm_reps"], int(rng.integers(1 << 30)))["p"] < a
    rate = rej / sims
    mtol = nc["tolerance_se"] * np.sqrt(a * (1 - a) / sims)
    out["results"]["walk_forward_policy_permutation"] = {"rejection_rate": round(rate, 4), "sims": sims,
                                                         "tolerance": round(float(mtol), 4),
                                                         "pass": bool(abs(rate - a) <= mtol)}
    out["all_pass"] = all(v["pass"] for v in out["results"].values())
    OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
