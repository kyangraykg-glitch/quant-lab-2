"""Analysis only (no new configuration): split gross R of existing trades into in-session,
overnight-gap and exit-slippage parts, and compare the overnight part with random long
overnights matched by instrument, year and gap type (one night vs weekend/holiday)."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from reconcile import prepare

HERE = Path(__file__).resolve().parent
SLIPPED = {"stop", "stop_gap", "ema_open", "scheduled_open", "fill_beyond_stop_unwind"}
REPS = 10000


def pool(P):
    rows = []
    for sym, (_, m, _, _) in P.items():
        k = np.flatnonzero(np.diff(m["sid"]) != 0) + 1
        day = pd.to_datetime(m["t"][k], utc=True).tz_convert("America/New_York").normalize()
        prev = pd.to_datetime(m["t"][k - 1], utc=True).tz_convert("America/New_York").normalize()
        rows.append(pd.DataFrame({"instrument": sym, "k": k, "gap": m["open"][k] - m["close"][k - 1],
                                  "year": day.year, "multi": (day - prev).days > 1}))
    return pd.concat(rows, ignore_index=True)


def decompose(tr, P, slip=0.02):
    out = []
    for r in tr.itertuples():
        _, m, _, _ = P[r.instrument]
        sid = m["sid"]
        nights = []
        for k in range(r.e + 1, r.xi + 1):
            if sid[k] == sid[k - 1]:
                continue
            op = m["open"][k]
            if k == r.xi and r.why == "target_gap_capped":
                op = r.exit  # realized at the target, not the full opening print
            nights.append(op - m["close"][k - 1])
        s = -slip / r.risk if r.why in SLIPPED else 0.
        o = sum(nights) / r.risk
        out.append({"overnight_R": o, "slippage_R": s, "in_session_R": r.R - o - s, "n_nights": len(nights),
                    "night_k": [k for k in range(r.e + 1, r.xi + 1) if sid[k] != sid[k - 1]]})
    return pd.DataFrame(out, index=tr.index)


def analyse(tr, P, gaps, rng):
    d = decompose(tr, P)
    x = pd.concat([tr[["instrument", "opp", "t", "session", "risk", "R", "why"]], d.drop(columns="night_k")], axis=1)
    key = gaps.set_index(["instrument", "k"])
    strata = {g: v.gap.to_numpy() for g, v in gaps.groupby(["instrument", "year", "multi"])}
    means = {g: v.mean() for g, v in strata.items()}
    draws = []  # (stratum, 1/risk, trade index)
    expected = np.zeros(len(tr))
    for i, (r, ks) in enumerate(zip(tr.itertuples(), d.night_k)):
        for k in ks:
            row = key.loc[(r.instrument, k)]
            g = (r.instrument, int(row.year), bool(row.multi))
            draws.append((g, 1 / r.risk, i))
            expected[i] += means[g] / r.risk
    x["expected_drift_R"] = expected
    x["excess_overnight_R"] = x.overnight_R - expected
    # Null: each held overnight replaced by a random overnight from its stratum.
    null = np.zeros(REPS)
    by = {}
    for g, w, _ in draws:
        by.setdefault(g, []).append(w)
    for g, ws in by.items():
        v = strata[g]
        null += (v[rng.integers(0, len(v), (REPS, len(ws)))] * np.array(ws)).sum(axis=1)
    actual = float(x.overnight_R.sum())
    # Dependence-aware CI of total excess: resample entry weeks.
    wk = pd.DatetimeIndex(pd.to_datetime(x.t, utc=True)).tz_convert("America/New_York").to_period("W").astype(str)
    per = x.groupby(wk).excess_overnight_R.sum().to_numpy()
    boot = per[rng.integers(0, len(per), (REPS, len(per)))].sum(axis=1)
    held = x[x.n_nights > 0]
    res = {"trades": len(x), "trades_held_overnight": int(len(held)), "overnights_held": int(x.n_nights.sum()),
           "gross_R": float(x.R.sum()), "in_session_R": float(x.in_session_R.sum()),
           "overnight_R": actual, "exit_slippage_R": float(x.slippage_R.sum()),
           "expected_drift_R": float(expected.sum()), "excess_overnight_R": float(x.excess_overnight_R.sum()),
           "null_mean_R": float(null.mean()), "null_p05_p95": [float(np.quantile(null, .05)), float(np.quantile(null, .95))],
           "p_null_ge_actual": float((null >= actual).mean()),
           "excess_week_block_ci95": [float(np.quantile(boot, .025)), float(np.quantile(boot, .975))],
           "per_overnight_mean_R_actual": actual / max(int(x.n_nights.sum()), 1),
           "per_overnight_mean_R_drift": float(expected.sum()) / max(int(x.n_nights.sum()), 1)}
    for col in ["instrument", "year", "why"]:
        g = x.assign(year=pd.DatetimeIndex(x.session).year).groupby(col)
        res[f"by_{col}"] = g[["R", "in_session_R", "overnight_R", "expected_drift_R", "excess_overnight_R"]].sum().round(3) \
            .join(g.n_nights.sum()).to_dict(orient="index")
    res["by_year"] = {str(k): v for k, v in res["by_year"].items()}
    return res, x


def main(dev, out):
    out.mkdir(exist_ok=False)
    R, R3, P, reserved = prepare(dev)
    gaps = pool(P)
    run = HERE / "evidence/run"
    result = {"pool": {s: {"overnights": int(len(g)), "mean_gap_usd": float(g.gap.mean()),
                           "mean_gap_bps": float((g.gap / P[s][1]["close"][g.k - 1]).mean() * 1e4)}
                       for s, g in gaps.groupby("instrument")}}
    for name in ["capped_entry_025R_portfolio", "capped_entry_025R_setup", "control_portfolio"]:
        tr = pd.read_csv(run / f"{name}_trades.csv.gz", float_precision="round_trip")
        res, x = analyse(tr, P, gaps, np.random.default_rng(20261209))
        result[name] = res
        x.to_csv(out / f"{name}_decomposition.csv.gz", index=False)
        print(name, {k: res[k] for k in ["gross_R", "in_session_R", "overnight_R", "exit_slippage_R", "expected_drift_R",
                                         "excess_overnight_R", "null_p05_p95", "p_null_ge_actual", "excess_week_block_ci95"]}, flush=True)
    (out / "overnight.json").write_text(json.dumps(result, indent=1, default=str))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
