"""Run ASRM once on 2016-2021 development data (only if feasibility and causal verification passed):
setup book, chronological portfolio, gates, matched random-entry benchmark. Frozen in freeze.json."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import asrm
import h1
import model as F
from reconcile import prepare
from run import summarize
from strategy import engine as G

HERE = Path(__file__).resolve().parent
EF = HERE.parent / "execution_foundation"


def net(tr, C):
    return tr.R - C.stress_round_trip_per_share / tr.risk


def checks(R, P, tr, C, reserved, portfolio):
    assert not pd.DatetimeIndex(tr.session).isin(reserved).any()
    assert not tr.duplicated(["instrument", "opp"]).any()
    assert ((tr.fill_ns - tr.t) == C.entry_latency_minutes * F.MIN).all()
    assert (tr.fill <= tr.limit + 1e-10).all()
    assert np.allclose(tr.limit, tr.trigger_close + asrm.CAP_R * tr.risk, atol=1e-9, rtol=0)
    assert np.allclose(tr.stop, tr.local_extreme - R["risk"]["stop_buffer_atr"] * tr.atr, atol=1e-9, rtol=0)
    assert np.allclose(tr.risk, tr.trigger_close + 0.02 - tr.stop, atol=1e-9, rtol=0)
    assert np.allclose(tr.target_dist, tr.target - tr.trigger_close - 0.02, atol=1e-9, rtol=0)
    assert (tr.target_dist > 0).all() and (tr.target_dist >= asrm.MIN_TARGET_R * tr.risk - 1e-12).all()
    assert (tr.trigger_close - tr.stop >= np.maximum(R["risk"]["stop_floor_atr"] * tr.atr, R["risk"]["stop_floor_usd"]) - 1e-12).all()
    assert (tr.risk <= R["risk"]["stop_cap_atr"]["swing"] * tr.atr + 1e-12).all()
    assert (C.stress_round_trip_per_share / tr.risk < asrm.MAX_COST_SHARE).all()
    assert np.allclose(tr.R, (tr.exit - tr.fill) / tr.risk, atol=1e-12, rtol=0)
    tg = tr.why.str.startswith("target")
    assert (tr.loc[tg, "exit"] == tr.loc[tg, "target"]).all()
    assert tr.context_reason.isna().all() and tr.readiness.isna().all() and (tr.d == 1).all()
    for r in tr.itertuples():
        _, m, _, _ = P[r.instrument]
        assert m["sid"][r.e] == m["sid"][r.xi], "exit outside entry session"
        assert r.xi <= m["flat"][m["sid"][r.e]]
        assert r.t + F.MIN <= m["t"][m["flat"][m["sid"][r.e]]] - asrm.LAST_ENTRY_MIN * F.MIN
        p, why = asrm.plan(R, P[r.instrument][0], r._asdict(), C)
        assert why is None and p["target"] == r.target and p["stop"] == r.stop
    if portfolio:
        for _, g in tr.groupby("instrument"):
            g = g.sort_values("fill_ns")
            assert (g.exit_t.to_numpy()[:-1] <= g.fill_ns.to_numpy()[1:]).all()
        ev = sorted([(t, 1) for t in tr.fill_ns] + [(t, -1) for t in tr.exit_t], key=lambda x: (x[0], x[1]))
        assert max(np.cumsum([d for _, d in ev])) <= 2


def breakdown(x, col):
    g = x.groupby(col).net.agg(["size", "sum", "mean", lambda v: float((v > 0).mean())]).round(4)
    return {str(k): v for k, v in g.set_axis(["n", "net_R", "exp", "win"], axis=1).to_dict("index").items()}


def report(R, P, tr, orders, C):
    s = summarize(R, P, tr, C)
    x = tr.assign(net=net(tr, C), gross=tr.R, year=pd.DatetimeIndex(tr.session).year)
    wins, losses = x.net[x.net > 1e-12], x.net[x.net < -1e-12]
    aw, al = float(wins.mean()) if len(wins) else np.nan, float(losses.mean()) if len(losses) else np.nan
    st = orders.state.value_counts()
    return {"trades": len(x), "filled": int(st.get("order_filled", 0)), "canceled": int(st.get("order_canceled", 0)),
            "order_states": {k: int(v) for k, v in st.items()},
            "qualification_reasons": {k: int(v) for k, v in orders.loc[orders.state == "qualification_rejected", "reason"].value_counts().items()},
            "wins": int(len(wins)), "losses": int(len(losses)), "breakeven": int(len(x) - len(wins) - len(losses)),
            "win_rate_stressed": float((x.net > 1e-12).mean()), "win_rate_gross": float((x.gross > 0).mean()),
            "avg_net_win": aw, "avg_net_loss": al,
            "breakeven_win_rate": float(-al / (aw - al)) if np.isfinite(aw) and np.isfinite(al) else None,
            "gross_expectancy": float(x.gross.mean()), "stressed_expectancy": float(x.net.mean()),
            "base_expectancy": float((x.R - C.base_round_trip_per_share / x.risk).mean()),
            "gross_R": float(x.gross.sum()), "net_R_stressed": float(x.net.sum()),
            "cost_R_stressed": float((C.stress_round_trip_per_share / x.risk).sum()),
            "cost_R_per_trade": float((C.stress_round_trip_per_share / x.risk).mean()),
            "target_R": {"mean": float(x.target_R.mean()), "median": float(x.target_R.median())},
            "geometric_hit_rate_rho_over_rho_plus_D": float((1 / (1 + x.target_R)).mean()),
            "target_source": x.target_source.value_counts().to_dict(),
            "fill_risk_R": float(((x.fill - x.stop) / x.risk).mean()), "remaining_reward_R": float(((x.target - x.fill) / x.risk).mean()),
            "metrics": s, "by_year": breakdown(x, "year"), "by_instrument": breakdown(x, "instrument"),
            "by_context_descriptive_only": breakdown(x, "context"), "by_exit": breakdown(x, "why")}, x


def gates(rep, spec, random_pass):
    s = rep["metrics"]["stress"]
    inst = rep["by_instrument"]
    g = {"min_trades": rep["trades"] >= spec["min_trades"],
         "min_per_etf": all(inst.get(k, {}).get("n", 0) >= spec["min_per_etf"] for k in ("SPY", "QQQ")),
         "win_rate": rep["win_rate_stressed"] >= spec["min_win_rate"],
         "positive_SPY": inst.get("SPY", {}).get("exp", -1) > 0, "positive_QQQ": inst.get("QQQ", {}).get("exp", -1) > 0,
         "positive_pooled": rep["stressed_expectancy"] > 0,
         "lower_ci_positive": bool(s.get("expectancy_ci95", [-1])[0] > 0),
         "profit_factor": (s.get("profit_factor") or 0) >= spec["min_pf"],
         "positive_years": sum(v["net_R"] > 0 for v in rep["by_year"].values()) >= spec["min_positive_years"],
         "realized_dd": s["realized"]["max_R"] <= spec["max_realized_drawdown"],
         "marked_dd": s["marked_RTH_close"]["max_R"] <= spec["max_marked_drawdown"],
         "beats_random": bool(random_pass)}
    return {k: bool(v) for k, v in g.items()}


def context_label(cx, q):
    """Context without an area (random benchmark): label or None if excluded/ineligible."""
    bar = cx.iloc[q]
    state = G.condition(cx, q)
    if (state == "trend" and bar.st1h == "bearish") or (bar.st1h == "bearish" and bar.st4h == "bearish") or h1.strongly_bearish_4h(bar):
        return None
    if state == "trend":
        return "trend"
    if state == "range":
        lo, hi = bar.lo1h, bar.hi1h
        ok = np.isfinite(lo) and np.isfinite(hi) and hi > lo and bar.C <= lo + (hi - lo) * asrm.RANGE_FRAC
        return "range" if ok else None
    return "transition"


def eligible_bars(R, P, sym):
    X, m, _, mask = P[sym]
    cx = X["cx"]
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    hh, mm = map(int, R["session"]["decision_window"][1].split(":"))
    out = {"trend": [], "range": [], "transition": []}
    for q in range(len(cx)):
        bar = cx.iloc[q]
        if not mask[q] or bar["last"] or not np.isfinite(bar.A):
            continue
        et = pd.Timestamp(int(bar.t), tz="UTC").tz_convert("America/New_York")
        tod = et.hour * 60 + et.minute
        if not h0 * 60 + m0 <= tod <= hh * 60 + mm or h1.late(m, bar.session, int(bar.t)):
            continue
        lab = context_label(cx, q)
        if lab:
            out[lab].append(q)
    return {k: np.array(v, int) for k, v in out.items()}


def random_benchmark(R, P, tr, C, spec):
    rng = np.random.default_rng(spec["seed"])
    bars = {s: eligible_bars(R, P, s) for s in P}
    per_trade = []
    for r in tr.itertuples():
        X, m, _, _ = P[r.instrument]
        cx = X["cx"]
        su = pd.Index(m["su"])
        pos = su.get_loc(pd.Timestamp(r.session))
        lo, hi = su[max(0, pos - spec["window_sessions"])], su[min(len(su) - 1, pos + spec["window_sessions"])]
        qs = bars[r.instrument][r.context]
        sess = pd.DatetimeIndex(cx.session.iloc[qs]) if len(qs) else pd.DatetimeIndex([])
        qs = qs[(sess >= lo) & (sess <= hi) & (qs != r.jd)]
        outcomes = []
        for q in qs:
            c = cx.C.iat[q]
            t = int(cx.t.iat[q])
            anchor = c + 0.02
            plan = {"stop": anchor - r.risk, "target": anchor + r.target_dist, "limit": c + asrm.CAP_R * r.risk}
            e, raw, why = F.arrival(m, t + F.MIN, cx.session.iat[q], plan["limit"], C.entry_slippage_per_share)
            if why:
                continue
            fill = raw + C.entry_slippage_per_share
            xi, px, _ = h1.exit_same_session(R, X, m, e, fill, plan, C)
            outcomes.append(((px - fill) - C.stress_round_trip_per_share) / r.risk)
        per_trade.append(np.array(outcomes))
    ok = np.array([len(o) > 0 for o in per_trade], bool)
    actual = net(tr, C).to_numpy()[ok]
    pools = [o for o in per_trade if len(o)]
    reps = np.array([[o[rng.integers(len(o))] for o in pools] for _ in range(spec["replications"])])
    means, wins = reps.mean(axis=1), (reps > 0).mean(axis=1)
    p95 = float(np.quantile(means, 0.95))
    return {"trades_compared": int(ok.sum()), "trades_without_pool": int((~ok).sum()),
            "pool_size_median": float(np.median([len(o) for o in per_trade])),
            "asrm_stressed_expectancy": float(actual.mean()), "asrm_win_rate": float((actual > 0).mean()),
            "random_mean_expectancy": float(means.mean()), "random_p95_expectancy": p95,
            "random_win_rate_mean": float(wins.mean()), "random_win_rate_p95": float(np.quantile(wins, .95)),
            "p_value_one_sided": float((means >= actual.mean()).mean()), "pass": bool(actual.mean() > p95)}


def main(dev, out):
    out.mkdir(exist_ok=False)
    raw = (HERE / "freeze.json").read_bytes()
    spec = json.loads(raw)
    C = F.Contract(**json.loads((EF / "contract.json").read_text()))
    R, R3, P, reserved = prepare(dev)
    R_setup = deepcopy(R)
    R_setup["entry"]["duplicate_minutes"] = 0
    res = {"freeze_sha256": hashlib.sha256(raw).hexdigest(), "asrm_source_sha256": hashlib.sha256((HERE / "asrm.py").read_bytes()).hexdigest()}
    books = {}
    for mode, RR, pf in [("setup", R_setup, False), ("portfolio", R, True)]:
        tr, orders = asrm.replay_asrm(RR, R3, P, C, pf)
        checks(R, P, tr, C, reserved, pf)
        tr.to_csv(out / f"asrm_{mode}_trades.csv.gz", index=False)
        orders.to_csv(out / f"asrm_{mode}_orders.csv.gz", index=False)
        rep, _ = report(R, P, tr, orders, C)
        res[mode] = rep
        books[mode] = tr
        print(mode, len(tr), rep["win_rate_stressed"], rep["stressed_expectancy"], flush=True)
    rb = random_benchmark(R, P, books["portfolio"], C, spec["random_benchmark"])
    res["random_benchmark"] = rb
    res["gates"] = gates(res["portfolio"], spec["gates"], rb["pass"])
    res["all_gates_pass"] = all(res["gates"].values())
    (out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({"gates": res["gates"], "random": rb}, indent=1), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
