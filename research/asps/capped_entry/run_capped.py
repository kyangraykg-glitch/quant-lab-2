"""Run the single pre-registered 0.25R capped-entry configuration against the corrected control."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import model as F
from capped import replay_capped
from reconcile import prepare
from run import summarize
from scripts import strategy_v2 as S, strategy_v4 as V4

HERE = Path(__file__).resolve().parent
EF = HERE.parent / "execution_foundation"
CTRL_NET = -21.286623343577
COLS = ["instrument", "opp", "t", "fill", "exit_t", "risk", "R"]


def net(tr, C):
    return tr.R - C.stress_round_trip_per_share / tr.risk


def checks(tr, C, reserved, portfolio, capped):
    assert not pd.DatetimeIndex(tr.session).isin(reserved).any()
    assert not tr.duplicated(["instrument", "opp"]).any()
    assert ((tr.fill_ns - tr.t) == C.entry_latency_minutes * F.MIN).all()
    assert (tr.fill <= tr.limit + 1e-10).all()
    assert (tr.exit_t >= tr.fill_ns).all()
    tgt = tr.why.str.startswith("target")
    assert (tr.loc[tgt, "exit"] == tr.loc[tgt, "target"]).all()
    # Anchors: stop, planned risk and target are the decision-time values.
    lim = tr.trigger_close + C.entry_limit_tolerance_per_share
    assert np.allclose(tr.stop, tr.I - 0.05 * tr.atr, atol=1e-9, rtol=0)
    assert np.allclose(tr.risk, lim - tr.stop, atol=1e-9, rtol=0)
    assert np.allclose(tr.target, lim + tr.risk, atol=1e-9, rtol=0)
    assert np.allclose(tr.R, (tr.exit - tr.fill) / tr.risk, atol=1e-12, rtol=0)
    if capped:
        assert np.allclose(tr.cap, tr.trigger_close + 0.25 * tr.risk, atol=1e-9, rtol=0)
        assert (tr.limit == tr.cap).all()
        assert (tr.fill <= tr.cap + 1e-10).all()
    if portfolio:
        for _, g in tr.groupby("instrument"):
            g = g.sort_values("fill_ns")
            assert (g.exit_t.to_numpy()[:-1] <= g.fill_ns.to_numpy()[1:]).all()
        ev = sorted([(t, 1) for t in tr.fill_ns] + [(t, -1) for t in tr.exit_t], key=lambda x: (x[0], x[1]))
        assert max(np.cumsum([d for _, d in ev])) <= 2


def diagnostics(tr):
    anchor = tr.trigger_close + 0.02
    return pd.DataFrame({"entry_deterioration_R": (tr.fill - anchor) / tr.risk,
                         "fill_risk_R": (tr.fill - tr.stop) / tr.risk,
                         "target_room_R": (tr.target - tr.fill) / tr.risk,
                         "realized_reward_risk": (tr.target - tr.fill) / (tr.fill - tr.stop)})


def describe(d):
    return {c: {"mean": float(d[c].mean()), "median": float(d[c].median()), "p10": float(d[c].quantile(.1)),
                "p90": float(d[c].quantile(.9)), "min": float(d[c].min()), "max": float(d[c].max())}
            for c in d} if len(d) else {}


def gaps(tr, P):
    """Raw overnight open-minus-prior-close moves inside each holding, in planned R."""
    out = []
    for r in tr.itertuples():
        _, m, _, _ = P[r.instrument]
        sid = m["sid"]
        ks = [k for k in range(r.e + 1, r.xi + 1) if sid[k] != sid[k - 1]]
        out.append(sum((m["open"][k] - m["close"][k - 1]) / r.risk for k in ks))
    return pd.Series(out, index=tr.index)


def slices(tr, C, P):
    x = tr.assign(net=net(tr, C), year=pd.DatetimeIndex(tr.session).year, gap_R=gaps(tr, P))
    agg = lambda g: pd.DataFrame({"trades": g.net.size, "net_R": g.net.sum(), "expectancy": g.net.mean(),
                                  "win_rate": (g.net > 0).mean(), "gap_R": g.gap_R.sum()})
    res = {}
    for name, keys in [("year", "year"), ("instrument", "instrument"), ("setup", ["fam", "setup_note"]), ("exit", "why")]:
        g = x.groupby(keys).agg(trades=("net", "size"), net_R=("net", "sum"), expectancy=("net", "mean"),
                                win_rate=("net", lambda s: float((s > 0).mean())), gap_R=("gap_R", "sum"))
        g.index = ["|".join(map(str, i)) if isinstance(i, tuple) else str(i) for i in g.index]
        res[name] = g.round(6).to_dict(orient="index")
    res["overnight_gap_total_R"] = float(x.gap_R.sum())
    res["trades_held_overnight"] = int((x.gap_R != 0).sum())
    return res, x


def gates(tr, m, C, spec):
    x = tr.assign(net=net(tr, C), year=pd.DatetimeIndex(tr.session).year)
    inst = x.groupby("instrument").net.agg(["size", "mean"])
    yearly = x.groupby("year").net.sum()
    g = {"min_trades": len(x) >= spec["min_trades"],
         "min_per_instrument": all(s in inst.index and inst.at[s, "size"] >= spec["min_per_instrument"] for s in ("SPY", "QQQ")),
         "positive_SPY": bool("SPY" in inst.index and inst.at["SPY", "mean"] > 0),
         "positive_QQQ": bool("QQQ" in inst.index and inst.at["QQQ", "mean"] > 0),
         "positive_pooled": m["net_R_exact"] > 0,
         "profit_factor": (m["profit_factor"] or 0) >= spec["min_pf"],
         "positive_years": int((yearly > 0).sum()) >= spec["min_positive_years"],
         "lower_ci_positive": m["expectancy_ci95"][0] > spec["lower_week_block_ci95_expectancy_gt"],
         "realized_dd": m["realized"]["max_R"] <= spec["max_realized_drawdown"],
         "marked_dd": m["marked_RTH_close"]["max_R"] <= spec["max_marked_drawdown"]}
    return {k: bool(v) for k, v in g.items()}, {"per_instrument": inst.round(6).to_dict(orient="index"),
                                                  "positive_years": int((yearly > 0).sum()), "yearly": yearly.round(6).to_dict()}


def attribution(ctrl, cap, ctrl_orders, C):
    """Exact decomposition of the stressed net-R change by trade key (instrument|opp)."""
    a = ctrl.assign(key=ctrl.instrument + "|" + ctrl.opp, net=net(ctrl, C)).set_index("key")
    b = cap.assign(key=cap.instrument + "|" + cap.opp, net=net(cap, C)).set_index("key")
    canceled = set(zip(ctrl_orders.loc[ctrl_orders.state == "order_canceled", "instrument"],
                       ctrl_orders.loc[ctrl_orders.state == "order_canceled", "opp"],
                       ctrl_orders.loc[ctrl_orders.state == "order_canceled", "t"]))
    common = a.index.intersection(b.index)
    same = [k for k in common if a.at[k, "t"] == b.at[k, "t"]]
    moved = [k for k in common if a.at[k, "t"] != b.at[k, "t"]]
    new = b.index.difference(a.index)
    gone = a.index.difference(b.index)
    admitted = [k for k in new if (b.at[k, "instrument"], b.at[k, "opp"], b.at[k, "t"]) in canceled]
    other_new = [k for k in new if k not in set(admitted)]
    entry = float(((a.loc[same, "fill"] - b.loc[same, "fill"]) / a.loc[same, "risk"]).sum()) if same else 0.
    sd = float((b.loc[same, "net"] - a.loc[same, "net"]).sum()) if same else 0.
    res = {"common_same_signal": {"n": len(same), "delta_net_R": sd, "entry_price_R": entry, "exit_R": sd - entry,
                                   "identical_fill": int((a.loc[same, "fill"] == b.loc[same, "fill"]).sum())},
           "common_different_signal": {"n": len(moved), "delta_net_R": float((b.loc[moved, "net"] - a.loc[moved, "net"]).sum())},
           "new_admitted_by_cap": {"n": len(admitted), "net_R": float(b.loc[admitted, "net"].sum()),
                                   "wins": int((b.loc[admitted, "net"] > 0).sum())},
           "new_other_path": {"n": len(other_new), "net_R": float(b.loc[other_new, "net"].sum())},
           "displaced": {"n": len(gone), "net_R_removed": float(-a.loc[gone, "net"].sum()),
                         "control_net_R": float(a.loc[gone, "net"].sum())}}
    total = sd + res["common_different_signal"]["delta_net_R"] + res["new_admitted_by_cap"]["net_R"] \
        + res["new_other_path"]["net_R"] - res["displaced"]["control_net_R"]
    res["total_delta_net_R"] = total
    assert abs(total - (b.net.sum() - a.net.sum())) < 1e-9
    return res


def main(dev, out):
    out.mkdir(exist_ok=False)
    raw = (HERE / "freeze.json").read_bytes()
    spec = json.loads(raw)
    cpath = EF / "contract.json"
    C = F.Contract(**json.loads(cpath.read_text()))
    R, R3, P, reserved = prepare(dev)
    result = {"freeze_sha256": hashlib.sha256(raw).hexdigest(),
              "contract_sha256": hashlib.sha256(cpath.read_bytes()).hexdigest()}
    books = {}
    for name, fn in [("control", lambda pf: F.replay(R, R3, P, C, True, pf)),
                     ("capped_entry_025R", lambda pf: replay_capped(R, R3, P, C, pf))]:
        for mode, pf in [("setup", False), ("portfolio", True)]:
            tr, orders = fn(pf)
            checks(tr, C, reserved, pf, name != "control")
            books[name, mode] = (tr, orders)
            tr.to_csv(out / f"{name}_{mode}_trades.csv.gz", index=False)
            orders.to_csv(out / f"{name}_{mode}_orders.csv.gz", index=False)
            print(name, mode, len(tr), flush=True)
    # Benchmark reconciliation before anything is reported.
    ctrl, co = books["control", "portfolio"]
    ref = pd.read_csv(EF / "release_evidence/corrected_execution_foundation_portfolio_trades.csv.gz", float_precision="round_trip")
    pd.testing.assert_frame_equal(ctrl[COLS], ref[COLS])
    st = co.state.value_counts()
    assert len(ctrl) == 201 and st["order_filled"] == 201 and st["order_canceled"] == 204
    assert st["order_filled"] + st["order_canceled"] == 405 and st["qualification_rejected"] == 820
    assert abs(net(ctrl, C).sum() - CTRL_NET) < 1e-9
    result["benchmark_reconciled"] = {"trades": 201, "submitted": 405, "filled": 201, "canceled": 204,
                                      "rejections": 820, "stress_net_R": float(net(ctrl, C).sum())}
    print("Benchmark reconciled", flush=True)
    for (name, mode), (tr, orders) in books.items():
        scores = summarize(R, P, tr, C)
        s, x = slices(tr, C, P)
        d = diagnostics(tr)
        entry = {"n": len(tr), "metrics": scores, "slices": s,
                 "orders": {k: int(v) for k, v in orders.state.value_counts().items()},
                 "submitted": int(orders.state.isin(["order_filled", "order_canceled"]).sum()),
                 "cancel_reasons": {k: int(v) for k, v in orders.loc[orders.state == "order_canceled", "reason"].value_counts().items()},
                 "diagnostics": describe(d)}
        g, gd = gates(tr, scores["stress"], C, spec["promotion_gates_portfolio_stress"])
        entry["gates"], entry["gate_detail"] = g, gd
        result[f"{name}_{mode}"] = entry
        pd.concat([tr[["instrument", "opp", "t", "fam", "setup_note", "fill", "stop", "target", "risk", "R", "why"]],
                   d, x[["net", "gap_R"]]], axis=1).to_csv(out / f"{name}_{mode}_diagnostics.csv.gz", index=False)
    for mode in ("setup", "portfolio"):
        a, ao = books["control", mode]
        b, _ = books["capped_entry_025R", mode]
        matched = V4.match(R, a, b, "control", "capped")
        matched.to_csv(out / f"matched_{mode}.csv.gz", index=False)
        result[f"matched_{mode}"] = {k: int(v) for k, v in matched.category.value_counts().items()}
        result[f"attribution_{mode}"] = attribution(a, b, ao, C)
        # Diagnostics split by fills common to the control vs newly admitted fills.
        key = lambda f: f.instrument + "|" + f.opp + "|" + f.t.astype(str)
        new = ~key(b).isin(set(key(a)))
        result[f"diagnostics_{mode}_common"] = describe(diagnostics(b[~new]))
        result[f"diagnostics_{mode}_new"] = describe(diagnostics(b[new]))
    pm = result["capped_entry_025R_portfolio"]
    ctrl_exp = CTRL_NET / 201
    cap_exp = pm["metrics"]["stress"]["net_R_exact"] / pm["n"]
    if all(pm["gates"].values()):
        label = "credible_edge"
    elif cap_exp > ctrl_exp and pm["metrics"]["stress"]["net_R_exact"] > CTRL_NET:
        label = "research_foundation_improvement"
    else:
        label = "no_improvement"
    result["classification"] = {"label": label, "capped_expectancy": cap_exp, "control_expectancy": ctrl_exp}
    (out / "results.json").write_text(json.dumps(result, indent=1, default=str))
    print("Classification", label, cap_exp, flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
