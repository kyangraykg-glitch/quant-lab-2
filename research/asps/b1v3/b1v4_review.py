"""B1 V4 independent critical review: post-hoc DESCRIPTIVE diagnostics on the committed evaluation ledgers
(evidence/v4_eval). Not part of the frozen contract; changes no criterion, rule or result; selects nothing.
Run from research/asps/source: python ../b1v3/b1v4_review.py ../b1v3/evidence/v4_eval"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import b1v4 as V4  # noqa: E402

KEY = ["instrument", "opp"]
COST = 0.04


def s(v):
    return {"n": int(len(v)), "net_R": round(float(v.sum()), 3), "exp_R": round(float(v.mean()), 4) if len(v) else None}


def main(ev):
    ev = Path(ev)
    R, R3, P, FIVE, ST, reserved, _ = V4.prepare(ASPS / "dev")
    out = {"note": "post-hoc descriptive review diagnostics; not criteria; computed after the single run"}
    for bk in ("setup", "portfolio"):
        a = pd.read_csv(ev / f"A0_{bk}_trades.csv.gz")
        b = pd.read_csv(ev / f"V4_{bk}_trades.csv.gz")
        att = pd.read_csv(ev / f"attribution_{bk}.csv.gz")
        o = {}
        # costs: gross vs stressed
        o["cost_decomposition"] = {n: {"gross_R": round(float(x.gross_R.sum()), 3), "stress_cost_R": round(float((COST / x.risk).sum()), 3),
                                       "net_R": round(float(x.net_R.sum()), 3), "median_cost_per_trade_R": round(float((COST / x.risk).median()), 4),
                                       "median_risk_usd": round(float(x.risk.median()), 3)} for n, x in (("A0", a), ("V4", b))}
        # false breakouts: a completed 15m close at or below the broken edge before TP1 (or before exit without TP1)
        fb = {}
        for n, x in (("A0", a), ("V4", b)):
            flag = []
            for r in x.itertuples():
                X, m = P[r.instrument][0], P[r.instrument][1]
                t15, C15 = X["cx"]["t"].to_numpy(), X["cx"]["C"].to_numpy(float)
                end_t = int(r.exit_t)
                js = np.nonzero((t15 > int(r.fill_ns)) & (t15 <= end_t))[0]
                flag.append(bool((C15[js] <= r.edge).any()) if len(js) else False)
            x = x.assign(close_back_below_edge=flag)
            fb[n] = {"with_close_back_below_edge": s(x[x.close_back_below_edge].net_R), "without": s(x[~x.close_back_below_edge].net_R),
                     "no_tp1_and_close_below_edge": int((x.close_back_below_edge & ~x.tp1_hit.astype(bool)).sum())}
        o["false_breakouts"] = fb
        # entry extension (cut points = A0 terciles of fill above trigger high T in ATR, fixed from A0) and delay
        cuts = a.entry_above_T_atr.quantile([1 / 3, 2 / 3]).to_numpy()
        lab = lambda v: "low" if v < cuts[0] else ("mid" if v < cuts[1] else "extended")
        o["entry_extension_terciles_A0_cuts_atr"] = [round(float(c), 3) for c in cuts]
        o["entry_extension"] = {n: {k: s(g.net_R) for k, g in x.groupby(x.entry_above_T_atr.map(lab))} for n, x in (("A0", a), ("V4", b))}
        o["pre_tp1_failures"] = {n: {"no_tp1": s(x[~x.tp1_hit.astype(bool)].net_R),
                                     "no_tp1_same_session": s(x[~x.tp1_hit.astype(bool) & ~x.overnight_before_tp1].net_R),
                                     "mfe_u_60m_below_0.25": s(x[x.mfe_u_60m < .25].net_R)} for n, x in (("A0", a), ("V4", b))}
        # same-entry matched trades: where the V4 plan/exit changed the result
        sm = att[att["class"] == "same entry"].set_index(KEY)
        bb, aa = b.set_index(KEY).loc[sm.index], a.set_index(KEY).loc[sm.index]
        d = bb.net_R - aa.net_R
        diffw = (d.abs() > 1e-9)
        o["same_entry"] = {"n": int(len(d)), "delta_net_R": round(float(d.sum()), 3), "changed_trades": int(diffw.sum()),
                           "by_v4_runner_decision": {k: {"n": int(len(g)), "delta_R": round(float(g.sum()), 3)}
                                                     for k, g in d.groupby(bb.runner_decision_tp1)},
                           "by_tp1_capped": {str(k): {"n": int(len(g)), "delta_R": round(float(g.sum()), 3)} for k, g in d.groupby(bb.tp1_capped)},
                           "by_target_count_change": {f"{int(i)}->{int(j)}": {"n": int(len(g)), "delta_R": round(float(g.sum()), 3)}
                                                      for (i, j), g in d.groupby([aa.n_plan_targets, bb.n_plan_targets])},
                           "stop_differs": int((bb.stop != aa.stop).sum()), "tp1_differs": int((bb.tps.map(lambda t: json.loads(t)[0]) != aa.tps.map(lambda t: json.loads(t)[0])).sum())}
        # sized runners vs what R3 did on the same entry
        sz = bb.runner_decision_tp1 == "sized"
        o["sized_vs_A0_same_entry"] = {"n": int(sz.sum()), "v4_net_R": round(float(bb[sz].net_R.sum()), 3), "a0_net_R": round(float(aa[sz].net_R.sum()), 3),
                                       "a0_decisions": aa[sz].runner_decision_tp1.value_counts().to_dict()}
        # new and lost trades
        new = b.set_index(KEY).loc[att[att["class"] == "new"].set_index(KEY).index]
        o["new_trades"] = {"n": int(len(new)), "gross_R": round(float(new.gross_R.sum()), 3), "net_R": round(float(new.net_R.sum()), 3),
                           "stress_cost_R": round(float((COST / new.risk).sum()), 3), "friction_band": new.friction_band.value_counts().to_dict(),
                           "n_type": int(new.n_type.sum())}
        # concentration
        for n, x in (("A0", a), ("V4", b)):
            v = x.net_R.sort_values(ascending=False)
            o.setdefault("concentration", {})[n] = {f"top{k}": round(float(v.iloc[:k].sum()), 3) for k in (5, 10, 15, 20)} | {"total": round(float(v.sum()), 3)}
        o["year_x_instrument"] = {n: {f"{y}-{i}": round(float(g.net_R.sum()), 3) for (y, i), g in x.groupby(["year", "instrument"])} for n, x in (("A0", a), ("V4", b))}
        o["giveback_tp1_trades_median_R"] = {n: round(float((x[x.tp1_hit.astype(bool)].mfe_R - x[x.tp1_hit.astype(bool)].R).median()), 3) for n, x in (("A0", a), ("V4", b))}
        o["hold_min_median"] = {n: float(x.hold_min.median()) for n, x in (("A0", a), ("V4", b))}
        out[bk] = o
    (ev / "review.json").write_text(json.dumps(out, indent=1, default=lambda z: z.item() if hasattr(z, "item") else str(z)))
    print(json.dumps(out, indent=0, default=str)[:12000])


if __name__ == "__main__":
    main(sys.argv[1])
