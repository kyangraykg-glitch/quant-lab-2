"""Run H1 once on 2016-2021 development data: setup book, portfolio, gates, matched random-entry
benchmark, causal chart examples. Definitions are frozen in freeze.json (hash recorded)."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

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
    assert np.allclose(tr.limit, tr.trigger_close + h1.ALLOW * tr.target_dist, atol=1e-9, rtol=0)
    assert np.allclose(tr.stop, tr.zone_lo - R["risk"]["stop_buffer_atr"] * tr.atr, atol=1e-9, rtol=0)
    assert np.allclose(tr.risk, tr.trigger_close + 0.02 - tr.stop, atol=1e-9, rtol=0)
    assert np.allclose(tr.target_dist, tr.target - tr.trigger_close - 0.02, atol=1e-9, rtol=0)
    assert (tr.target <= tr.mid + 1e-12).all() and (tr.target_dist >= h1.MIN_TARGET_R * tr.risk - 1e-12).all()
    assert (C.stress_round_trip_per_share / tr.risk < h1.MAX_COST_SHARE).all()
    assert np.allclose(tr.R, (tr.exit - tr.fill) / tr.risk, atol=1e-12, rtol=0)
    tg = tr.why.str.startswith("target")
    assert (tr.loc[tg, "exit"] == tr.loc[tg, "target"]).all()
    assert (tr.context_reason.isna()).all() and (tr.market_state == "range").all()
    for r in tr.itertuples():
        _, m, _, _ = P[r.instrument]
        assert m["sid"][r.e] == m["sid"][r.xi], "exit outside entry session"
        assert r.xi <= m["flat"][m["sid"][r.e]]
        assert r.t + F.MIN <= m["t"][m["flat"][m["sid"][r.e]]] - h1.LAST_ENTRY_MIN * F.MIN
        p, why = h1.plan(R, P[r.instrument][0], r._asdict(), C)
        assert why is None and p["target"] == r.target and p["stop"] == r.stop
    if portfolio:
        for _, g in tr.groupby("instrument"):
            g = g.sort_values("fill_ns")
            assert (g.exit_t.to_numpy()[:-1] <= g.fill_ns.to_numpy()[1:]).all()
        ev = sorted([(t, 1) for t in tr.fill_ns] + [(t, -1) for t in tr.exit_t], key=lambda x: (x[0], x[1]))
        assert max(np.cumsum([d for _, d in ev])) <= 2


def report(R, P, tr, orders, C):
    s = summarize(R, P, tr, C)
    x = tr.assign(net=net(tr, C), gross=tr.R, year=pd.DatetimeIndex(tr.session).year)
    wins, losses, zero = x.net[x.net > 1e-12], x.net[x.net < -1e-12], x.net[x.net.abs() <= 1e-12]
    aw, al = float(wins.mean()) if len(wins) else np.nan, float(losses.mean()) if len(losses) else np.nan
    st = orders.state.value_counts()
    out = {"trades": len(x), "submitted": int(st.get("order_filled", 0) + st.get("order_canceled", 0)),
           "filled": int(st.get("order_filled", 0)), "canceled": int(st.get("order_canceled", 0)),
           "order_states": {k: int(v) for k, v in st.items()},
           "qualification_reasons": {k: int(v) for k, v in orders.loc[orders.state == "qualification_rejected", "reason"].value_counts().items()},
           "context_reasons": {k: int(v) for k, v in orders.loc[orders.state == "h1_context_rejected", "reason"].value_counts().items()},
           "wins": int(len(wins)), "losses": int(len(losses)), "breakeven": int(len(zero)),
           "win_rate_stressed": float((x.net > 1e-12).mean()), "win_rate_gross": float((x.gross > 0).mean()),
           "avg_net_win": aw, "avg_net_loss": al,
           "breakeven_win_rate": float(-al / (aw - al)) if np.isfinite(aw) and np.isfinite(al) else None,
           "gross_expectancy": float(x.gross.mean()), "stressed_expectancy": float(x.net.mean()),
           "base_expectancy": float((x.R - C.base_round_trip_per_share / x.risk).mean()),
           "gross_R": float(x.gross.sum()), "net_R_stressed": float(x.net.sum()), "cost_R_stressed": float((C.stress_round_trip_per_share / x.risk).sum()),
           "cost_R_per_trade": float((C.stress_round_trip_per_share / x.risk).mean()),
           "target_R": {"mean": float(x.target_R.mean()), "median": float(x.target_R.median())},
           "geometric_hit_rate_rho_over_rho_plus_D": float((1 / (1 + x.target_R)).mean()),
           "target_source": x.target_source.value_counts().to_dict(),
           "fill_risk_R": float(((x.fill - x.stop) / x.risk).mean()), "remaining_reward_R": float(((x.target - x.fill) / x.risk).mean()),
           "metrics": s,
           "by_year": x.groupby("year").net.agg(["size", "sum", "mean", lambda v: float((v > 0).mean())]).round(4).set_axis(["n", "net_R", "exp", "win"], axis=1).to_dict("index"),
           "by_instrument": x.groupby("instrument").net.agg(["size", "sum", "mean", lambda v: float((v > 0).mean())]).round(4).set_axis(["n", "net_R", "exp", "win"], axis=1).to_dict("index"),
           "by_exit": x.groupby("why").net.agg(["size", "sum", "mean"]).round(4).to_dict("index")}
    out["by_year"] = {str(k): v for k, v in out["by_year"].items()}
    return out, x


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


def eligible_bars(R, P, sym, reserved):
    """Random-entry candidate decision bars: same context filter, any location in the lower half."""
    X, m, _, mask = P[sym]
    cx = X["cx"]
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    hh, mm = map(int, R["session"]["decision_window"][1].split(":"))
    out = []
    for q in range(len(cx)):
        bar = cx.iloc[q]
        if not mask[q] or bar["last"] or not np.isfinite(bar.A):
            continue
        et = pd.Timestamp(int(bar.t), tz="UTC").tz_convert("America/New_York")
        tod = et.hour * 60 + et.minute
        if not h0 * 60 + m0 <= tod <= hh * 60 + mm or h1.late(m, bar.session, int(bar.t)):
            continue
        if G.condition(cx, q) != "range" or h1.strongly_bearish_4h(bar):
            continue
        lo, hi = bar.lo1h, bar.hi1h
        if not (np.isfinite(lo) and np.isfinite(hi) and lo < bar.C <= (lo + hi) / 2):
            continue
        out.append(q)
    return np.array(out)


def random_benchmark(R, P, tr, C, spec, reserved):
    rng = np.random.default_rng(spec["seed"])
    bars = {s: eligible_bars(R, P, s, reserved) for s in P}
    per_trade = []
    for r in tr.itertuples():
        X, m, _, _ = P[r.instrument]
        cx = X["cx"]
        su = pd.Index(m["su"])
        pos = su.get_loc(pd.Timestamp(r.session))
        lo, hi = su[max(0, pos - spec["window_sessions"])], su[min(len(su) - 1, pos + spec["window_sessions"])]
        qs = bars[r.instrument]
        sess = pd.DatetimeIndex(cx.session.iloc[qs]) if len(qs) else pd.DatetimeIndex([])
        qs = qs[(sess >= lo) & (sess <= hi) & (qs != r.jd)]
        outcomes = []
        for q in qs:
            c = cx.C.iat[q]
            t = int(cx.t.iat[q])
            anchor = c + 0.02
            plan = {"stop": anchor - r.risk, "target": anchor + r.target_dist, "limit": c + h1.ALLOW * r.target_dist}
            e, raw, why = F.arrival(m, t + F.MIN, cx.session.iat[q], plan["limit"], C.entry_slippage_per_share)
            if why:
                continue
            fill = raw + C.entry_slippage_per_share
            xi, px, _ = h1.exit_same_session(R, X, m, e, fill, plan, C)
            outcomes.append(((px - fill) - C.stress_round_trip_per_share) / r.risk)
        per_trade.append(np.array(outcomes))
    ok = np.array([len(o) > 0 for o in per_trade])
    actual = net(tr, C).to_numpy()[ok]
    pools = [o for o in per_trade if len(o)]
    reps = np.array([[o[rng.integers(len(o))] for o in pools] for _ in range(spec["replications"])])
    means, wins = reps.mean(axis=1), (reps > 0).mean(axis=1)
    p95 = float(np.quantile(means, 0.95))
    return {"trades_compared": int(ok.sum()), "trades_without_pool": int((~ok).sum()),
            "pool_size_median": float(np.median([len(o) for o in per_trade])) if per_trade else 0,
            "h1_stressed_expectancy": float(actual.mean()), "h1_win_rate": float((actual > 0).mean()),
            "random_mean_expectancy": float(means.mean()), "random_p95_expectancy": p95,
            "random_win_rate_mean": float(wins.mean()), "random_win_rate_p95": float(np.quantile(wins, .95)),
            "p_value_one_sided": float((means >= actual.mean()).mean()),
            "pass": bool(actual.mean() > p95)}


def chart(P, r, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    X, m, _, _ = P[r.instrument]
    cx = X["cx"]
    a, b = max(0, r.jd - 60), min(len(cx) - 1, r.jd + 30)
    w = cx.iloc[a:b + 1]
    fig, ax = plt.subplots(figsize=(11, 5))
    for i, bar in enumerate(w.itertuples()):
        col = "#2a7" if bar.C >= bar.O else "#c44"
        ax.plot([i, i], [bar.L, bar.H], color=col, lw=.8)
        ax.add_patch(plt.Rectangle((i - .3, min(bar.O, bar.C)), .6, max(abs(bar.C - bar.O), 1e-3), color=col))
    k = r.jd - a
    ax.axhspan(r.zone_lo, r.zone_hi, color="#46c", alpha=.15, label="support zone (strength %.0f)" % r.zone_strength)
    for y, lab, st in [(r.range_lo, "1H range low", "-"), (r.range_hi, "1H range high", "-"), (r.mid, "range midpoint", ":"),
                       (r.stop, "stop", "--"), (r.target, "target", "--"), (r.fill, "fill", "-.")]:
        ax.axhline(y, ls=st, lw=.9, label=f"{lab} {y:.2f}", color={"stop": "#c44", "target": "#2a7", "fill": "k"}.get(lab, "#777"))
    ax.axvline(k, color="k", lw=.6)
    ax.set_title(f"{r.instrument} {pd.Timestamp(r.t, tz='UTC').tz_convert('America/New_York'):%Y-%m-%d %H:%M} ET decision (15m bars); "
                 f"exit {r.why}, R={r.R:+.2f}; T={r.T:.2f}")
    ax.legend(fontsize=7, loc="upper left")
    ax.set_xlim(-1, len(w))
    ax.set_ylim(min(w.L.min(), r.stop) - .2, max(w.H.max(), r.target) + .2)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main(dev, out):
    out.mkdir(exist_ok=False)
    raw = (HERE / "freeze.json").read_bytes()
    spec = json.loads(raw)
    C = F.Contract(**json.loads((EF / "contract.json").read_text()))
    R, R3, P, reserved = prepare(dev)
    R_setup = deepcopy(R)
    R_setup["entry"]["duplicate_minutes"] = 0
    res = {"freeze_sha256": hashlib.sha256(raw).hexdigest(), "h1_source_sha256": hashlib.sha256((HERE / "h1.py").read_bytes()).hexdigest()}
    books = {}
    for mode, RR, pf in [("setup", R_setup, False), ("portfolio", R, True)]:
        tr, orders = h1.replay_h1(RR, R3, P, C, pf)
        checks(R, P, tr, C, reserved, pf)
        tr.to_csv(out / f"h1_{mode}_trades.csv.gz", index=False)
        orders.to_csv(out / f"h1_{mode}_orders.csv.gz", index=False)
        rep, x = report(R, P, tr, orders, C)
        res[mode] = rep
        books[mode] = tr
        print(mode, len(tr), rep["win_rate_stressed"], rep["stressed_expectancy"], flush=True)
    rb = random_benchmark(R, P, books["portfolio"], C, spec["random_benchmark"], reserved)
    res["random_benchmark"] = rb
    res["gates"] = gates(res["portfolio"], spec["gates"], rb["pass"])
    res["all_gates_pass"] = all(res["gates"].values())
    res["win_rate_and_expectancy_goal"] = res["gates"]["win_rate"] and res["gates"]["positive_pooled"]
    pt = books["portfolio"].assign(net=lambda d: net(d, C)).sort_values("t")
    picks = pd.concat([pt[pt.net > 0].head(2), pt[pt.net <= 0].head(2)])
    (out / "charts").mkdir()
    for i, r in enumerate(picks.itertuples()):
        chart(P, r, out / "charts" / f"example_{i + 1}_{r.instrument}_{'win' if r.net > 0 else 'loss'}.png")
    (out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({"gates": res["gates"], "random": rb}, indent=1), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
