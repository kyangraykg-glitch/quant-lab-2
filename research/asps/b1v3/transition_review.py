"""Transition-cohort review (descriptive, read-only). Reuses committed A0 x R3 ledgers (evidence/d5_eval, which equal the
committed BASE ledgers), evidence/concentration and evidence/ea_audit features, and other arms' committed ledgers.
Loads development data only to read the decision-bar 1H alignment and opportunity counts. No replay, no new outcome.
Run from research/asps/source."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
EV = HERE / "evidence"
OUT = EV / "transition_review"
K = ["instrument", "opp"]


def pf(v):
    l_ = -v[v < 0].sum()
    return round(float(v[v > 0].sum() / l_), 3) if l_ > 0 else None


def dd(x):
    y = x.sort_values("exit_t")
    eq = y.net_R.cumsum().to_numpy()
    return round(float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()), 2)


def boot(v, n=4000, seed=7):
    r = np.random.default_rng(seed)
    m = [r.choice(v, len(v)).mean() for _ in range(n)]
    return [round(float(np.quantile(m, .025)), 3), round(float(np.quantile(m, .975)), 3)]


def s(x):
    v = x.net_R
    if not len(x):
        return {"n": 0}
    top = v.sort_values(ascending=False)
    return {"n": len(x), "gross_R": round(float(x.gross_R.sum()), 2), "net_R": round(float(v.sum()), 2),
            "exp": round(float(v.mean()), 3), "exp_ci95": boot(v.to_numpy()), "win": round(float((v > 0).mean()), 3),
            "PF": pf(v), "max_dd": dd(x), "avg_win": round(float(v[v > 0].mean()), 3), "avg_loss": round(float(v[v <= 0].mean()), 3),
            "cost_R": round(float((x.gross_R - x.net_R).sum()), 2), "cost_share_med": round(float(x.cost_share.median()), 3),
            "top1": round(float(top.iloc[0]), 2), "top5": round(float(top.iloc[:5].sum()), 2),
            "ex_top5": round(float(top.iloc[5:].sum()), 2), "ex_top10": round(float(top.iloc[10:].sum()), 2),
            "tp1": round(float(x.tp1_hit.mean()), 3), "validity_ft": round(float((x.validity == "follow-through").mean()), 3)}


def main():
    import b1v2 as B
    R, R3, P, FIVE, reserved = B.prepare(HERE.parent / "dev")
    res = {}
    for bk in ("setup", "portfolio"):
        a = pd.read_csv(EV / f"d5_eval/A0_{bk}_trades.csv.gz")
        c = pd.read_csv(EV / f"concentration/trades_{bk}.csv.gz")
        d = pd.read_csv(EV / f"ea_audit/decomposition_{bk}.csv.gz")[K + ["trigger_minus_e20_atr", "breakout_close_above_edge_atr"]]
        st = pd.read_csv(EV / "ea_audit/structure_a0_r3.csv.gz")[K + ["strength", "next_sig_zone_above_atr", "major_swing_confirm_delay_min"]]
        x = a.merge(c[K + ["category", "runner15", "polarity", "violated_prior_5_sessions", "edge_below_ctrl_high_atr", "st4h", "kinds",
                           "st15", "vol_tercile", "overnight_pre_tp1", "overnight_post_tp1", "overnight_incremental_R",
                           "post_tp1_overnight_incremental_R", "adverse_gap_R", "cohort_internal", "cohort_fresh"]], on=K, how="left")
        x = x.merge(d, on=K, how="left").merge(st.drop_duplicates(K), on=K, how="left")
        al = []
        for r in x.itertuples():
            cx = P[r.instrument][0]["cx"]
            al.append(int(cx["al1h"].iat[int(r.kb)]))
        x["al1h_k"] = al
        x["hour"] = pd.to_datetime(x.fill_ns, utc=True).dt.tz_convert("America/New_York").dt.hour
        x["above_ctrl_high"] = x.edge_below_ctrl_high_atr <= 0
        x.to_csv(OUT / f"A0_{bk}_with_features.csv.gz", index=False)
        tr, rest = x[x.type == "transition"], x[x.type != "transition"]
        o = {"transition": s(tr), "other": s(rest), "by_type": {t: s(g) for t, g in x.groupby("type")}}
        o["years"] = {str(k): (len(g), round(float(g.net_R.sum()), 2)) for k, g in tr.groupby("year")}
        o["years_other"] = {str(k): (len(g), round(float(g.net_R.sum()), 2)) for k, g in rest.groupby("year")}
        o["instruments"] = {k: s(g) for k, g in tr.groupby("instrument")}
        o["bands"] = {k: (len(g), round(float(g.gross_R.sum()), 2), round(float(g.net_R.sum()), 2)) for k, g in tr.groupby("band")}
        o["overnight"] = {"held_overnight_any": (int(tr.overnight.sum()), round(float(tr[tr.overnight].net_R.sum()), 2)),
                          "intraday": (int((~tr.overnight).sum()), round(float(tr[~tr.overnight].net_R.sum()), 2)),
                          "overnight_incremental_R": round(float(tr.overnight_incremental_R.sum()), 2),
                          "post_tp1_overnight_incremental_R": round(float(tr.post_tp1_overnight_incremental_R.sum()), 2),
                          "gap_R": round(float(tr.gap_R.sum()), 2), "adverse_gap_R": round(float(tr.adverse_gap_R.sum()), 2),
                          "runner15_in_cohort": (int(tr.runner15.sum()), round(float(tr[tr.runner15].net_R.sum()), 2)),
                          "ex_runner15": s(tr[~tr.runner15])}
        o["categories"] = {k: (len(g), round(float(g.net_R.sum()), 2)) for k, g in tr.groupby("category")}
        o["al1h_k"] = {str(k): (len(g), round(float(g.net_R.sum()), 2)) for k, g in tr.groupby("al1h_k")}
        o["above_ctrl_high"] = {str(k): (len(g), round(float(g.net_R.sum()), 2)) for k, g in tr.groupby("above_ctrl_high")}
        o["edge_below_ctrl_high_atr_q"] = tr.edge_below_ctrl_high_atr.quantile([.1, .25, .5, .75, .9]).round(2).to_dict()
        w, l_ = tr[tr.net_R > 0], tr[tr.net_R <= 0]
        feats = ["fill_edge_atr", "risk_atr", "breakout_close_above_edge_atr", "trigger_minus_e20_atr", "edge_below_ctrl_high_atr",
                 "strength", "next_sig_zone_above_atr", "major_swing_confirm_delay_min", "cost_share", "hour"]
        o["win_vs_loss_median"] = {f: (round(float(w[f].median()), 3), round(float(l_[f].median()), 3)) for f in feats}
        o["win_rate_by"] = {c_: {str(k): (len(g), round(float((g.net_R > 0).mean()), 2), round(float(g.net_R.sum()), 2))
                                 for k, g in tr.groupby(c_)}
                            for c_ in ("polarity", "violated_prior_5_sessions", "st4h", "st15", "vol_tercile", "kinds",
                                       "cohort_internal", "al1h_k", "instrument")}
        res[bk] = o
    # other arms (committed ledgers; types recorded by the D5 evaluation or V4 report)
    oth = {}
    for nm in ("N", "D5"):
        y = pd.read_csv(EV / f"d5_eval/{nm}_setup_trades.csv.gz")
        oth[nm] = {t: (len(g), round(float(g.net_R.sum()), 2), round(float(g.net_R.mean()), 3)) for t, g in y.groupby("type")}
    res["other_arms_setup"] = oth
    # opportunity counts by type at the breakout bar (A0 opportunities, long)
    cnt = {}
    for sym, (X, m, opps, mask) in P.items():
        cx = X["cx"]
        for o_ in opps:
            if o_["fam"] != "A" or o_["d"] != 1:
                continue
            k = o_["j0"]
            st1, a1 = cx["st1h"].iat[k], int(cx["al1h"].iat[k])
            t = "transition" if st1 == "bearish" and a1 != -1 else ("bearish+EMA against (rejected)" if st1 == "bearish"
                                                                     else "trend expansion" if st1 == "bullish" else "range expansion")
            cnt[t] = cnt.get(t, 0) + bool(mask[k])
    res["a0_opportunities_by_type"] = cnt
    (OUT / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    sys.exit(main())
