"""Descriptive diagnostics of frozen V2_6 trades (no new configuration, no rule change). Design 2016-2021 is
primary; 2022-2024 is shown as previously examined reference. Writes results/strategy_v2_diagnostics.json."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np, pandas as pd
from lab5 import config as c5
from scripts import strategy_v2 as S

R = S.rules(); c = c5.load(); fz = S.ledger()["frozen"]; cfg = R["configurations"][fz["config"]]
P, res, sess = S.prepare(R, c)
out = {}
for tag, yrs in (("design", [2016, 2021]), ("reference_2022_2024", [2022, 2024])):
    tr, _ = S.run_config(R, P, res, sess, cfg, yrs)
    d = S.distinct(tr); d = d[d.cell.isin(fz["cells"])].copy()
    d["net"] = S.net_R(R, d, 2.0); d["win"] = d.net > 0
    f = {}
    for sym in P:
        cx = P[sym]["X"]["cx"]; j0 = {o["id"]: o["j0"] for o in P[sym]["opps"]}
        g = d[d.instrument == sym]
        e20 = cx["e20"].to_numpy(); C = cx["C"].to_numpy(); A = cx["A"].to_numpy(); e5 = cx["e5"].to_numpy(); e9 = cx["e9"].to_numpy()
        H = cx["H"].to_numpy(); L = cx["L"].to_numpy()
        for i, r in g.iterrows():
            q = int(r.jd); k0 = j0[r.opp]
            f[i] = {"bars_id_to_entry": q - k0, "ext_T_atr": (r.trigger_close - r["T"]) / r.atr, "risk_atr": r.risk / r.atr,
                    "floor_stop": r.risk <= max(0.4 * r.atr, 0.2) + 1e-9, "dist_e20_atr": (C[q] - e20[q]) / A[q],
                    "ema_spread_atr": (e5[q] - e9[q]) / A[q], "st15": cx["st15"].iat[q], "ema1h": cx["ema1h"].iat[q],
                    "st4h": cx["st4h"].iat[q], "range8_atr": (H[q-7:q+1].max() - L[q-7:q+1].min()) / A[q],
                    "tod": int(cx["tod"].iat[q]), "retest": "retest" in str(r.setup_note)}
    d = d.join(pd.DataFrame.from_dict(f, orient="index"))
    def grp(col, bins=None):
        x = pd.cut(d[col], bins) if bins is not None else d[col]
        g = d.groupby(x, observed=True)
        return {str(k): {"n": int(len(v)), "win": round(v.win.mean(), 3), "net2x": round(v.net.mean(), 3),
                         "pf": round(v.net[v.net > 0].sum() / -v.net[v.net < 0].sum(), 2) if (v.net < 0).any() else None,
                         "mfe": round(v.mfe_R.median(), 2), "mae": round(v.mae_R.median(), 2)} for k, v in g}
    o = {"n": len(d)}
    for col, b in (("ext_T_atr", [0, .1, .25, .5]), ("risk_atr", [0, .5, .8, 1.2, 2.6]), ("dist_e20_atr", [-9, 0, .5, 1, 1.5, 9]),
                   ("bars_id_to_entry", [-1, 0, 2, 5, 40]), ("range8_atr", [0, 2, 3, 4, 50]), ("tod", [0, 600, 690, 780, 870, 931]),
                   ("ema_spread_atr", [-9, 0, .1, .2, .4, 9]), ("area_strength", [0, 2, 3, 4, 20]), ("target_R", [0, 1.5, 2, 2.99, 3.1])):
        o[col] = grp(col, b)
    for col in ("st15", "ema1h", "st4h", "condition", "retest", "floor_stop", "gradeA", "fam", "why", "area"):
        o[col] = grp(col)
    lose = d[~d.win]
    o["losers"] = {"n": len(lose), "mfe_ge_0.5": round((lose.mfe_R >= .5).mean(), 3), "mfe_lt_0.2": round((lose.mfe_R < .2).mean(), 3),
                   "stopped_within_30min": round(((lose.xi - lose.e) <= 30).mean(), 3), "by_exit": lose.why.value_counts().to_dict()}
    det = d[d.why == "deterioration"]
    o["deterioration_exits"] = {"n": len(det), "net2x": round(det.net.mean(), 3), "win": round(det.win.mean(), 3),
                                "later_reached_1R_before_stop": round(det["p1.0_before_stop"].mean(), 3),
                                "share_reaching_1R_only_after_exit": round(det["p1.0_after_exit"].mean(), 3)}
    o["stops"] = {"n": int((d.why.str.startswith("stop")).sum()), "median_minutes": float((d.xi - d.e)[d.why.str.startswith("stop")].median())}
    # drawdown episodes: equity of 2x net in exit order; worst 3 peak-to-trough windows
    dd = d.sort_values("exit_t"); eq = dd.net.cumsum().to_numpy(); pk = np.maximum.accumulate(eq)
    trough = int(np.argmax(pk - eq)); peak = int(np.argmax(eq[:trough + 1]))
    w = dd.iloc[peak + 1:trough + 1]
    o["worst_drawdown"] = {"R": round(float(pk[trough] - eq[trough]), 2), "from": str(pd.Timestamp(w.t.iloc[0], tz="UTC").date()), "to": str(pd.Timestamp(w.t.iloc[-1], tz="UTC").date()),
                           "n": len(w), "win": round(w.win.mean(), 3), "condition": w.condition.value_counts().to_dict(),
                           "low_vol_share": round(float((w.atr / d.groupby("instrument").atr.transform("median").loc[w.index] < 1).mean()), 3),
                           "floor_stop_share": round(float(w.floor_stop.mean()), 3), "st4h": w.st4h.value_counts().to_dict()}
    q = d.sort_values("t"); roll = q.net.rolling(30).sum()
    q["bad"] = (roll < -5).to_numpy()
    o["rolling30_below_-5R_share"] = round(float(q.bad.mean()), 3)
    o["bad_vs_rest"] = {k: {"bad": round(float(q.loc[q.bad, k].mean()), 3), "rest": round(float(q.loc[~q.bad, k].mean()), 3)}
                        for k in ("floor_stop", "risk_atr", "ext_T_atr", "range8_atr", "dist_e20_atr")}
    o["by_year_dd"] = {str(y): S.metrics(R, v, 2.0, False)["max_drawdown_R"] for y, v in d.groupby(S._et(d.t).year)}
    out[tag] = o
(c5.ROOT / "results" / "strategy_v2_diagnostics.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
