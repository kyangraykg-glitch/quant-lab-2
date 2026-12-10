"""Strategy A standalone test, run once on SPY/QQQ/IWM 2016-2021 development data (only if feasibility passed):
setup book, chronological portfolio, gates, matched random entries, management controls, tables, charts."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import model as F
import strategy_a as A
from load import load, SYMBOLS
from scripts import strategy_v2 as S

HERE = Path(__file__).resolve().parent
CACHE = "/tmp/claude-0/s/735424374163/scratchpad/pbr/cache"


def checks(tr, C, data, portfolio, R):
    assert not tr.duplicated("id").any()
    assert ((tr.fill_ns - tr.t) == C.entry_latency_minutes * F.MIN).all()
    assert (tr.fillN <= tr.capN + 1e-9).all()
    assert np.allclose(tr.capN, tr.trigger_closeN + np.minimum(.25 * tr.rho, .25 * (tr.tp1N - tr.anchorN)), atol=1e-9, rtol=0)
    assert np.allclose(tr.stopN, tr.extremeN - R["risk"]["stop_buffer_atr"] * tr.atr, atol=1e-9, rtol=0)
    assert np.allclose(tr.rho, tr.anchorN - tr.stopN, atol=1e-9, rtol=0)
    assert (tr.tp1N > tr.anchorN).all() and (.04 / tr.rho < .10).all() and tr.with_trend.all()
    assert np.allclose(tr.R, .5 * tr.R1 + .5 * tr.R2, atol=1e-12, rtol=0)
    for x in tr.itertuples():
        m = data[x.instrument]["m"]
        assert m["sid"][x.x1] <= m["sid"][x.e] + 1 and m["sid"][x.x2] <= m["sid"][x.e] + 1
        assert x.x1 <= x.end and x.x2 <= x.end
        if x.why1.startswith("target"):
            assert x.exit1N == x.tp1N
        if x.why2.startswith("target"):
            assert x.exit2N == x.runnerN
    if portfolio:
        for _, g in tr.groupby("instrument"):
            g = g.sort_values("fill_ns")
            assert (g.exit_t.to_numpy()[:-1] <= g.fill_ns.to_numpy()[1:]).all()
        ev = sorted([(t, 1) for t in tr.fill_ns] + [(t, -1) for t in tr.exit_t], key=lambda z: (z[0], z[1]))
        assert max(np.cumsum([d for _, d in ev])) <= R["portfolio"]["max_total"]


def table(x, col):
    g = x.groupby(col)
    t = pd.DataFrame({"n": g.size(), "net_R": g.net.sum(), "exp": g.net.mean(), "win": g.net.apply(lambda v: (v > 0).mean()),
                      "partial_R": g.part.sum(), "runner_R": g.run.sum()}).round(4)
    return {str(k): v for k, v in t.to_dict("index").items()}


def report(R, data, tr, ev, C):
    cost = C.stress_round_trip_per_share
    x = tr.assign(net=tr.R - cost / tr.rho, year=pd.DatetimeIndex(tr.session).year,
                  part=.5 * tr.R1 - .5 * cost / tr.rho, run=.5 * tr.R2 - .5 * cost / tr.rho)
    wins, losses = x.net[x.net > 1e-12], x.net[x.net < -1e-12]
    aw, al = float(wins.mean()), float(losses.mean())
    met = S.metrics(R, tr, cost / (2 * R["costs"]["per_share_side"]), boot=True)
    eq = A.equity(data, tr, cost)
    out = {"trades": int(len(x)), "order_states": ev.state.value_counts().to_dict(),
           "win_rate": float((x.net > 1e-12).mean()), "wins": int(len(wins)), "losses": int(len(losses)),
           "avg_net_win_R": aw, "avg_net_loss_R": al, "breakeven_win_rate": float(-al / (aw - al)),
           "gross_expectancy_R": float(x.R.mean()), "stressed_expectancy_R": float(x.net.mean()),
           "base_expectancy_R": float((x.R - C.base_round_trip_per_share / x.rho).mean()),
           "profit_factor": float(wins.sum() / -losses.sum()), "net_R": float(x.net.sum()), "gross_R": float(x.R.sum()),
           "cost_R": float((cost / x.rho).sum()), "expectancy_ci95_week_block": met.get("expectancy_ci95"),
           "win_rate_ci95": met.get("win_rate_ci95"), "weeks": met.get("weeks"), "ess_weeks": met.get("ess_weeks"),
           "realized_dd_R": eq["realized"]["max_R"] if "max_R" in eq["realized"] else eq["realized"],
           "marked_dd_R": eq["marked_RTH_close"]["max_R"] if "max_R" in eq["marked_RTH_close"] else eq["marked_RTH_close"],
           "drawdown_detail": eq,
           "partial_contribution_net_R": float(x.part.sum()), "runner_contribution_net_R": float(x.run.sum()),
           "leg_exits": {"tp1_leg": x.why1.value_counts().to_dict(), "runner_leg": x.why2.value_counts().to_dict()},
           "planned": {"rho_atr_median": float((x.rho / x.atr).median()), "tp1_R_median": float(x.tp1_R.median()),
                       "runner_R_median": float(x.runner_R.median()), "runner_missing_share": float(x.runnerN.isna().mean())},
           "management_controls_same_fills": {
               "50_50 (frozen)": float(x.net.mean()),
               "all_at_TP1": float((x.R1 - cost / x.rho).mean()),
               "all_runner": float((x.R2 - cost / x.rho).mean())},
           "by_symbol": table(x, "instrument"), "by_year": table(x, "year"), "by_side": table(x, "side"),
           "by_symbol_year": table(x.assign(sy=x.instrument + "|" + x.year.astype(str)), "sy")}
    return out, x


def random_benchmark(R, data, tr, decisions, C, spec):
    """Same interaction (area, context), random readiness-passing bar within the trigger search span,
    the trade's own rho, TP1 and runner offsets and cap offset, same execution and costs."""
    rng = np.random.default_rng(spec["seed"])
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    h1, m1 = map(int, R["session"]["decision_window"][1].split(":"))
    pools = []
    for r in tr.itertuples():
        D = data[r.instrument]
        cx, mask = D["X"]["cx"], D["mask"]
        scode = D["X"]["scode"]
        w = int(np.searchsorted(scode, scode[r.k] + 2, "left")) - 1
        CN = cx.C.to_numpy() * r.d
        far = (r.area_lo if r.d > 0 else -r.area_hi)          # side-normalised far edge
        end = w
        for j in range(int(r.k) + 1, w + 1):                   # acceptance (two closes beyond the far edge) ends the span
            if CN[j] < far and CN[j - 1] < far:
                end = j
                break
        m = A.normalised_minutes(D["m"], r.d)
        res = []
        for q in range(int(r.k), end + 1):
            if q == r.decision_q or not mask[q] or cx["last"].iat[q]:
                continue
            et = pd.Timestamp(int(cx.t.iat[q]), tz="UTC").tz_convert("America/New_York")
            if not h0 * 60 + m0 <= et.hour * 60 + et.minute <= h1 * 60 + m1:
                continue
            anchor = CN[q] + .02
            rr = {"t": int(cx.t.iat[q]), "session": cx.session.iat[q], "rho": r.rho, "stopN": anchor - r.rho,
                  "tp1N": anchor + (r.tp1N - r.anchorN),
                  "runnerN": anchor + (r.runnerN - r.anchorN) if np.isfinite(r.runnerN) else None,
                  "capN": CN[q] + (r.capN - r.trigger_closeN)}
            x, why, _ = A.execute(m, rr, C)
            if x is not None:
                res.append(x["R"] - C.stress_round_trip_per_share / r.rho)
        pools.append(np.array(res))
    ok = np.array([len(p) > 0 for p in pools])
    actual = (tr.R - C.stress_round_trip_per_share / tr.rho).to_numpy()[ok]
    P_ = [p for p in pools if len(p)]
    reps = np.array([[p[rng.integers(len(p))] for p in P_] for _ in range(spec["replications"])])
    means, wins = reps.mean(1), (reps > 0).mean(1)
    p95 = float(np.quantile(means, .95))
    return {"trades_compared": int(ok.sum()), "trades_without_pool": int((~ok).sum()),
            "pool_size_median": float(np.median([len(p) for p in pools])),
            "strategy_expectancy": float(actual.mean()), "strategy_win_rate": float((actual > 0).mean()),
            "random_mean_expectancy": float(means.mean()), "random_p95_expectancy": p95,
            "random_win_rate_mean": float(wins.mean()), "p_value_one_sided": float((means >= actual.mean()).mean()),
            "pass": bool(actual.mean() > p95)}


def gates(rep, spec, rb):
    s = rep["by_symbol"]
    pos_sym = sum(s.get(k, {}).get("exp", -1) > 0 for k in SYMBOLS)
    g = {"min_trades": rep["trades"] >= spec["min_trades"],
         "min_per_symbol": all(s.get(k, {}).get("n", 0) >= spec["min_per_symbol"] for k in SYMBOLS),
         "positive_pooled": rep["stressed_expectancy_R"] > 0,
         "positive_2_of_3_symbols": pos_sym >= 2,
         "lower_ci_positive": bool(rep["expectancy_ci95_week_block"] and rep["expectancy_ci95_week_block"][0] > 0),
         "beats_random_p95": rb["pass"],
         "realized_dd": rep["realized_dd_R"] <= spec["max_realized_dd"],
         "marked_dd": rep["marked_dd_R"] <= spec["max_marked_dd"],
         "positive_years": sum(v["net_R"] > 0 for v in rep["by_year"].values()) >= spec["min_positive_years"]}
    return {k: bool(v) for k, v in g.items()}


def main(dev, out):
    out.mkdir(parents=True, exist_ok=False)
    raw = (HERE / "freeze.json").read_bytes()
    spec = json.loads(raw)
    C = F.Contract(**json.loads((HERE.parent / "execution_foundation" / "contract.json").read_text()))
    data = {s: load(dev, s, CACHE) for s in SYMBOLS}
    R = data["SPY"]["R"]
    decisions = []
    for s in SYMBOLS:
        decisions += A.recognize(R, data[s], s, C)
    res = {"freeze_sha256": hashlib.sha256(raw).hexdigest(), "source_sha256": hashlib.sha256((HERE / "strategy_a.py").read_bytes()).hexdigest()}
    books = {}
    for mode, pf in (("setup", False), ("portfolio", True)):
        tr, ev = A.replay(R, data, decisions, C, pf)
        checks(tr, C, data, pf, R)
        tr.to_csv(out / f"{mode}_trades.csv.gz", index=False)
        ev.to_csv(out / f"{mode}_orders.csv.gz", index=False)
        rep, x = report(R, data, tr, ev, C)
        res[mode] = rep
        books[mode] = x
        print(mode, rep["trades"], round(rep["win_rate"], 3), round(rep["stressed_expectancy_R"], 4), flush=True)
    rb = random_benchmark(R, data, books["portfolio"], decisions, C, spec["random_benchmark"])
    res["random_benchmark"] = rb
    res["gates"] = gates(res["portfolio"], spec["gates"], rb)
    res["all_gates_pass"] = all(res["gates"].values())
    p = res["portfolio"]
    res["aspirational"] = {"win_rate_65_75": p["win_rate"], "expectancy_0.30R": p["stressed_expectancy_R"], "pf_1.75_2.00": p["profit_factor"]}
    (out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({"gates": res["gates"], "random": rb}, indent=1), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
