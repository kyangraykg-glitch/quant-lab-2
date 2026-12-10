"""MPO single development evaluation (SPY/QQQ/IWM 2016-2021), run once after feasibility passed:
shared entries -> three exit policies; setup book (matched entries) and capacity-aware portfolio per policy;
matched-entry management differences; matched random-entry benchmark per policy; frozen gates; selection rule."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import model as F
import mpo as M
import strategy_a as SA
from lab5 import stats_a2 as sa
from load import load, SYMBOLS
from scripts import strategy_v2 as S

HERE = Path(__file__).resolve().parent
CACHE = "/tmp/claude-0/s/735424374163/scratchpad/pbr/cache"
WEEK = 7 * 24 * 60 * F.MIN


def checks(tr, C, data, portfolio, R):
    assert not tr.duplicated("id").any()
    assert ((tr.fill_ns - tr.t) == C.entry_latency_minutes * F.MIN).all()
    assert (tr.fillN <= tr.capN + 1e-9).all() and (tr.fillN > tr.floorN).all()
    assert (tr.TN - tr.fillN >= tr.fillN - tr.stopN - 1e-9).all()               # realised room >= 1R
    assert (.04 / (tr.fillN - tr.stopN) < .10).all() and (.04 / tr.rho < .10).all()
    assert np.allclose(tr.stopN, tr.extremeN - M.STOP_BUFFER_ATR * tr.atr, atol=1e-9, rtol=0)
    assert np.allclose(tr.rho, tr.anchorN - tr.stopN, atol=1e-9, rtol=0)
    assert (tr.closeN > tr.nearN).all() and (tr.TN - tr.closeN >= tr.risk0 - 1e-12).all()
    assert np.allclose(tr.R, .5 * tr.R1 + .5 * tr.R2, atol=1e-12, rtol=0)
    for x in tr.itertuples():
        m = data[x.instrument]["m"]
        assert m["sid"][x.x1] == m["sid"][x.e] and m["sid"][x.x2] == m["sid"][x.e]       # same-session liquidation
        assert x.x1 <= x.end and x.x2 <= x.end
        tgt = {"A": (x.TN, x.TN), "B": (x.p1N, x.runnerN), "C": (x.TN, x.TN)}[x.policy]
        if x.why1.startswith("target"):
            assert x.exit1N == tgt[0]
        if x.why2.startswith("target"):
            assert x.exit2N == tgt[1]
    if portfolio:
        for _, g in tr.groupby("instrument"):
            g = g.sort_values("fill_ns")
            assert (g.exit_t.to_numpy()[:-1] <= g.fill_ns.to_numpy()[1:]).all()
        ev = sorted([(t, 1) for t in tr.fill_ns] + [(t, -1) for t in tr.exit_t], key=lambda z: (z[0], z[1]))
        assert max(np.cumsum([d for _, d in ev])) <= R["portfolio"]["max_total"]


def ci(v, t, alpha, seed):
    v = np.asarray(v, float)
    return [round(x, 4) for x in sa.block_bootstrap_t(v, np.asarray(t) // WEEK, 2000, seed, alpha)["ci"]]


def table(x, col):
    g = x.groupby(col)
    t = pd.DataFrame({"n": g.size(), "net_R": g.net.sum(), "exp": g.net.mean(), "win": g.net.apply(lambda v: (v > 0).mean()),
                      "pf": g.net.apply(lambda v: v[v > 0].sum() / -v[v < 0].sum() if (v < 0).any() else np.nan)}).round(4)
    return {str(k): v for k, v in t.to_dict("index").items()}


def report(R, data, tr, ev, C, alpha_adj):
    cost, base = C.stress_round_trip_per_share, C.base_round_trip_per_share
    x = tr.assign(net=tr.R - cost / tr.rho, year=pd.DatetimeIndex(tr.session).year)
    wins, losses = x.net[x.net > 1e-12], x.net[x.net < -1e-12]
    aw, al = float(wins.mean()), float(losses.mean())
    met = S.metrics(R, tr, cost / (2 * R["costs"]["per_share_side"]), boot=True)
    eq = SA.equity(data, tr, cost)
    W, L = (x.TN - x.fillN - cost), (x.fillN - x.stopN + C.market_exit_slippage_per_share + cost)
    geo_be = L / (W + L)
    combos = (x.why1 + " | " + x.why2).value_counts().to_dict()
    out = {"trades": int(len(x)), "order_states": ev.state.value_counts().to_dict(),
           "win_rate": float((x.net > 1e-12).mean()), "wins": int(len(wins)), "losses": int(len(losses)),
           "avg_net_win_R": aw, "avg_net_loss_R": al,
           "observed_breakeven_win_rate_policy": float(-al / (aw - al)),
           "geometric_breakeven_win_rate_per_trade_full_T": {"mean": float(geo_be.mean()), "median": float(geo_be.median())},
           "gross_expectancy_R": float(x.R.mean()), "base_expectancy_R": float((x.R - base / x.rho).mean()),
           "stressed_expectancy_R": float(x.net.mean()), "profit_factor": float(wins.sum() / -losses.sum()),
           "gross_R": float(x.R.sum()), "net_R": float(x.net.sum()),
           "base_cost_R": float((base / x.rho).sum()), "stressed_cost_R": float((cost / x.rho).sum()),
           "expectancy_ci95_week_block": ci(x.net, x.t, .05, 2), f"expectancy_ci_adjusted_{1 - alpha_adj:.4f}": ci(x.net, x.t, alpha_adj, 2),
           "win_rate_ci95": met.get("win_rate_ci95"), "weeks": met.get("weeks"), "ess_weeks": met.get("ess_weeks"),
           "longest_losing_streak": met.get("longest_losing_streak"),
           "realized_dd_R": eq["realized"]["max_R"], "marked_dd_R": eq["marked_RTH_close"]["max_R"], "drawdown_detail": eq,
           "exit_reasons": {"leg1": x.why1.value_counts().to_dict(), "leg2": x.why2.value_counts().to_dict(), "sequence": combos},
           "mfe_session_R_median": float(x.mfe_session_R.median()), "mae_session_R_median": float(x.mae_session_R.median()),
           "holding_minutes_median": float(((x.exit_t - x.fill_ns) / F.MIN).median()),
           "by_symbol": table(x, "instrument"), "by_year": table(x, "year"), "by_side": table(x, "side"),
           "by_symbol_year": table(x.assign(sy=x.instrument + "|" + x.year.astype(str)), "sy"),
           "by_symbol_side": table(x.assign(ss=x.instrument + "|" + x.side), "ss")}
    return out, x


def entry_geometry(tr, ev):
    f = tr.drop_duplicates("id")
    cancels = ev.state.value_counts().to_dict()
    return {"planned": {"risk0_usd_median": float(f.risk0.median()), "rho_usd_median": float(f.rho.median()),
                        "room_to_T_R_median": float(f.T_R.median()), "risk0_atr_median": float((f.risk0 / f.atr).median())},
            "realized": {"risk_usd_median": float(f.realized_risk.median()),
                         "reward_to_risk_median": float((f.realized_reward / f.realized_risk).median()),
                         "reward_to_risk_min": float((f.realized_reward / f.realized_risk).min())},
            "price_sacrifice": {"usd_mean": float(f.price_sacrifice_usd.mean()), "usd_median": float(f.price_sacrifice_usd.median()),
                                "R_mean": float((f.price_sacrifice_usd / f.rho).mean()),
                                "vs_anchor_R_mean": float(((f.fillN - f.anchorN) / f.rho).mean())},
            "order_states": cancels}


def descriptive(x):
    """Pressure and context, descriptive only (not filters)."""
    out = {}
    for col in ("close_loc", "approach_speed_atr_per_bar"):
        b = pd.qcut(x[col], 3, labels=["low", "mid", "high"], duplicates="drop")
        out[col + "_tercile"] = table(x.assign(b=b.astype(str)), "b")
    for col in ("ctx_router", "ctx_1h_with_side", "ctx_4h_with_side", "ema15_alignment", "ema5m_alignment"):
        if col in x:
            out[col] = table(x, col)
    return out


def random_benchmark(R, data, x, C, policy, spec, alpha):
    """For every setup: other readiness-passing 15m bar closes of the same symbol and session, same side, within
    +-pool_bars bars of the interaction bar (excluding it); the setup's own risk distance, target/+1R/runner offsets,
    cap and floor offsets; identical execution, policy, same-session liquidation and costs."""
    rng = np.random.default_rng(spec["seed"])
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    h1, m1 = map(int, R["session"]["decision_window"][1].split(":"))
    cost = C.stress_round_trip_per_share
    cache = {}
    pools = []
    for r in x.itertuples():
        D = data[r.instrument]
        cx, mask, scode = D["X"]["cx"], D["mask"], D["X"]["scode"]
        key = (r.instrument, r.d)
        if key not in cache:
            cache[key] = (SA.normalised_minutes(D["m"], r.d), M.pressure_bars(D["X"], r.d))
        m, det = cache[key]
        CN = cx.C.to_numpy() * r.d
        res = []
        for q in range(int(r.k) - spec["pool_bars"], int(r.k) + spec["pool_bars"] + 1):
            if q == r.k or q < 5 or q >= len(cx) or scode[q] != scode[r.k] or not mask[q] or cx["last"].iat[q]:
                continue
            et = pd.Timestamp(int(cx.t.iat[q]), tz="UTC").tz_convert("America/New_York")
            if not h0 * 60 + m0 <= et.hour * 60 + et.minute <= h1 * 60 + m1:
                continue
            c = CN[q]
            rr = {"k": q, "t": int(cx.t.iat[q]), "session": cx.session.iat[q], "closeN": c, "rho": r.rho,
                  "stopN": c - r.risk0, "anchorN": c + .02, "TN": c + (r.TN - r.closeN), "p1N": c + (r.p1N - r.closeN),
                  "runnerN": c + (r.runnerN - r.closeN), "capN": c + (r.capN - r.closeN), "floorN": c + (r.floorN - r.closeN)}
            o, why, _ = M.execute(m, D["X"], det, rr, C)
            if o is not None:
                res.append(o[policy]["R"] - cost / r.rho)
        pools.append(np.array(res))
    ok = np.array([len(p) > 0 for p in pools])
    actual = x.net.to_numpy()[ok]
    P_ = [p for p in pools if len(p)]
    reps = np.array([[p[rng.integers(len(p))] for p in P_] for _ in range(spec["replications"])])
    means, wins = reps.mean(1), (reps > 0).mean(1)
    thr = float(np.quantile(means, 1 - alpha))
    return {"setups_compared": int(ok.sum()), "setups_without_pool": int((~ok).sum()),
            "pool_size_median": float(np.median([len(p) for p in pools])),
            "strategy_expectancy": float(actual.mean()), "strategy_win_rate": float((actual > 0).mean()),
            "random_mean_expectancy": float(means.mean()), "random_p95_expectancy": float(np.quantile(means, .95)),
            f"random_p{100 * (1 - alpha):.2f}_expectancy": thr, "random_win_rate_mean": float(wins.mean()),
            "p_value_one_sided": float((means >= actual.mean()).mean()), "pass_adjusted": bool(actual.mean() > thr)}


def gates(spec, port, setup, rb, adj_key):
    s = port["by_symbol"]
    g = {"portfolio_min_trades": port["trades"] >= spec["min_trades"],
         "portfolio_min_per_symbol": all(s.get(k, {}).get("n", 0) >= spec["min_per_symbol"] for k in SYMBOLS),
         "portfolio_positive_pooled": port["stressed_expectancy_R"] > 0,
         "portfolio_positive_2_of_3_symbols": sum(s.get(k, {}).get("exp", -1) > 0 for k in SYMBOLS) >= 2,
         "setup_positive_pooled": setup["stressed_expectancy_R"] > 0,
         "portfolio_lower_ci_adjusted_positive": port[adj_key][0] > 0,
         "setup_lower_ci_adjusted_positive": setup[adj_key][0] > 0,
         "setup_beats_random_adjusted": rb["pass_adjusted"],
         "portfolio_realized_dd": port["realized_dd_R"] <= spec["max_realized_dd"],
         "portfolio_marked_dd": port["marked_dd_R"] <= spec["max_marked_dd"],
         "portfolio_positive_years": sum(v["net_R"] > 0 for v in port["by_year"].values()) >= spec["min_positive_years"]}
    return {k: bool(v) for k, v in g.items()}


def main(dev, out):
    out.mkdir(parents=True, exist_ok=False)
    raw = (HERE / "freeze.json").read_bytes()
    spec = json.loads(raw)
    alpha = spec["gates"]["family_alpha"] / len(M.POLICIES)
    adj_key = f"expectancy_ci_adjusted_{1 - alpha:.4f}"
    C = F.Contract(**json.loads((HERE.parent / "execution_foundation" / "contract.json").read_text()))
    data = {s: load(dev, s, CACHE) for s in SYMBOLS}
    R = data["SPY"]["R"]
    decisions = []
    for s in SYMBOLS:
        decisions += M.recognize(R, data[s], s, C)
    ctxcols = ["interaction_id", "ctx_1h_with_side", "ctx_4h_with_side", "ema15_alignment", "ema5m_alignment"]
    ctx = pd.read_csv(HERE.parent / "playbook_review" / "output" / "interactions.csv", usecols=ctxcols).set_index("interaction_id")
    executed = M.run_all(R, data, decisions, C)
    res = {"freeze_sha256": hashlib.sha256(raw).hexdigest(), "source_sha256": hashlib.sha256((HERE / "mpo.py").read_bytes()).hexdigest(),
           "alpha_per_policy": alpha, "policies": {}}
    setup_x = {}
    for pol in M.POLICIES:
        res["policies"][pol] = {}
        for mode, pf in (("setup", False), ("portfolio", True)):
            tr, ev = M.book(R, decisions, executed, pol, pf)
            checks(tr, C, data, pf, R)
            tr = tr.join(ctx, on="id")
            tr.drop(columns=["session"]).assign(session=tr.session.astype(str)).to_csv(out / f"{pol}_{mode}_trades.csv.gz", index=False)
            ev.to_csv(out / f"{pol}_{mode}_orders.csv.gz", index=False)
            rep, x = report(R, data, tr, ev, C, alpha)
            if mode == "setup":
                rep["descriptive_pressure_context"] = descriptive(x)
                setup_x[pol] = x
                if pol == "A":
                    res["entry_geometry"] = entry_geometry(tr, ev)
            res["policies"][pol][mode] = rep
            print(pol, mode, rep["trades"], round(rep["win_rate"], 3), round(rep["stressed_expectancy_R"], 4), rep[adj_key], flush=True)
    # matched-entry management differences on identical setup-book fills
    a = setup_x["A"].set_index("id")
    md = {}
    for pol in ("B", "C"):
        b = setup_x[pol].set_index("id").loc[a.index]
        diff = b.net - a.net
        md[f"{pol}_minus_A"] = {"n": int(len(diff)), "mean": float(diff.mean()), "ci95": ci(diff, a.t, .05, 3),
                                "ci_adjusted": ci(diff, a.t, alpha, 3), "share_better": float((diff > 1e-12).mean()),
                                "share_worse": float((diff < -1e-12).mean())}
    b, c = setup_x["B"].set_index("id").loc[a.index], setup_x["C"].set_index("id").loc[a.index]
    dcb = c.net - b.net
    md["C_minus_B"] = {"mean": float(dcb.mean()), "ci_adjusted": ci(dcb, a.t, alpha, 3)}
    pe = c[c.why1 == "pressure_exit"]
    md["C_pressure_exits"] = {"n": int(len(pe)), "C_net_mean": float(pe.net.mean()) if len(pe) else None,
                              "A_net_mean_same_setups": float(a.loc[pe.index].net.mean()) if len(pe) else None}
    res["matched_entry_management"] = md
    # matched random benchmark per policy (setup book)
    for pol in M.POLICIES:
        rb = random_benchmark(R, data, setup_x[pol], C, pol, spec["random_benchmark"], alpha)
        res["policies"][pol]["random_benchmark"] = rb
        res["policies"][pol]["gates"] = gates(spec["gates"], res["policies"][pol]["portfolio"], res["policies"][pol]["setup"], rb, adj_key)
        res["policies"][pol]["all_gates_pass"] = all(res["policies"][pol]["gates"].values())
        print(pol, "random", json.dumps(rb), flush=True)
    # frozen selection: simplest passing policy in the order A, B, C; a later passing policy replaces it only if its
    # paired setup-book difference against the current choice has an adjusted lower bound > 0
    choice = None
    for pol in M.POLICIES:
        if not res["policies"][pol]["all_gates_pass"]:
            continue
        if choice is None:
            choice = pol
            continue
        d = setup_x[pol].set_index("id").net - setup_x[choice].set_index("id").net.reindex(setup_x[pol].id)
        if ci(d, setup_x[pol].t, alpha, 4)[0] > 0:
            choice = pol
    res["selected_policy"] = choice
    res["mpo_promoted"] = choice is not None
    res["aspirational"] = {p: {"win_rate": res["policies"][p]["portfolio"]["win_rate"], "expectancy": res["policies"][p]["portfolio"]["stressed_expectancy_R"],
                               "pf": res["policies"][p]["portfolio"]["profit_factor"]} for p in M.POLICIES}
    (out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({p: res["policies"][p]["gates"] for p in M.POLICIES}, indent=1), "selected", choice, flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
