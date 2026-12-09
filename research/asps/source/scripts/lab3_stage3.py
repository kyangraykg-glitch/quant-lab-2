"""Lab 3 stage 3 on TRAIN only (plan sections 4, 5, 6, 9): exits A and B, costs, matched random
benchmark, week-block bootstrap, Holm over 12 (information beside the labels), MDE, labels.

Usage: python scripts/lab3_stage3.py                (real TRAIN data, writes results/lab3_*)
       python scripts/lab3_stage3.py --random-walk  (synthetic check, results/lab3_random_walk_excess.json)
Rules v1.2 hash-checked. Nothing here is tuned; TEST is never requested.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from statistics import NormalDist

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from lab2 import backtest as l2bt
from lab2 import stats
from lab2.bars import build_all
from lab2.calendar import sessions
from lab2.config import ROOT, ns
from lab2.data import load_minutes
from lab2.episodes import assign_clusters, assign_episodes, episode_table
from lab2.randomwalk import simulate, vol_profile
from lab3 import backtest, detector
from lab3 import config as l3config

DIRS = ("long", "short")


def bucket(x, edges):
    if not np.isfinite(x):
        return "none"
    labels = [f"0-{edges[0]}"] + [f"{a}-{b}" for a, b in zip(edges[:-1], edges[1:])] + [f"{edges[-1]}-100"]
    return labels[int(np.searchsorted(edges, x, side="right"))]


def run_universe(bars, cfg, symbols):
    """All B and C trades for exits A and B, with their matched random draws."""
    c = cfg["lab3.stage3.cost_per_side"]
    rng = np.random.default_rng(cfg["lab3.stage3.random_seed"])
    books = {(s, d): l2bt.make_book(bars[s], s, d, cfg["lab3.setups.time_stop_sessions"], cfg["atr.length"])
             for s in symbols for d in DIRS}
    trades, draws, sbs = [], {}, []
    for setup in ("B", "C"):
        p = detector.Params.from_cfg(cfg, setup)
        for ex in cfg["lab3.exits"]:
            for (s, d), bk in books.items():
                tr, r = backtest.run_setup(bk, p, ex, c)
                keys = backtest.pool_keys_1h(bk, r["state"])
                G, N = l2bt.random_benchmark(bk, keys, tr, ex, c, cfg["lab3.stage3.random_draws"], rng)
                for i, t in enumerate(tr):
                    fin = np.isfinite(N[i]).any()
                    tid = len(trades)
                    t.update({"trade_id": tid, "exit_variant": ex,
                              "rand_mean_net_r": float(np.nanmean(N[i])) if fin else np.nan,
                              "rand_mean_gross_r": float(np.nanmean(G[i])) if fin else np.nan,
                              "rand_mean_inv_risk": float(np.nanmean((G[i] - N[i]) / (2 * c))) if fin else np.nan,
                              "rth_minutes_held": int(np.searchsorted(bk.m_start, ns([t["exit_time"]])[0])
                                                      - np.searchsorted(bk.m_start, ns([t["entry_time"]])[0]))})
                    draws[tid] = N[i]
                    trades.append(t)
                if ex == "A":
                    sbs += backtest.side_by_side(bk, tr, c)
    df = pd.DataFrame(trades)
    df["excess_r"] = df["net_r"] - df["rand_mean_net_r"]
    df["entry_position_bucket"] = [bucket(x, cfg["lab3.tags.entry_position_buckets"]) for x in df["entry_position_pct"]]
    return df, draws, pd.DataFrame(sbs)


def config_frames(df):
    """The 12 configurations of plan section 3. Pooled = union of B and C, same symbol, direction
    and entry bar counted once, as B (Q12); each trade keeps its own draws."""
    out = {}
    for ex in ("A", "B"):
        for d in DIRS:
            b = df[(df.setup == "B") & (df.exit_variant == ex) & (df.direction == d)]
            c = df[(df.setup == "C") & (df.exit_variant == ex) & (df.direction == d)]
            out[f"B {d} exit {ex}"] = b
            out[f"C {d} exit {ex}"] = c
            kb = set(zip(b.symbol, b.entry_time.astype(str)))
            out[f"B+C {d} exit {ex}"] = pd.concat([b, c[[k not in kb for k in zip(c.symbol, c.entry_time.astype(str))]]])
    order = [f"{s} {d} exit {ex}" for s in ("B", "C", "B+C") for d in DIRS for ex in ("A", "B")]
    return {k: out[k] for k in order}


def group_stats(g, col):
    res = {}
    for k, x in g.groupby(col, sort=True, dropna=False):
        res[str(k)] = {"trades": int(len(x)), "win_rate": float((x.net_r > 0).mean()), "mean_net_r": float(x.net_r.mean()),
                       "total_net_r": float(x.net_r.sum()), "mean_excess_r": float(x.excess_r.mean())}
    return res


def summarise(frames, draws, sess, cfg):
    w = cfg["detector.episode_sessions"]
    s3 = "lab3.stage3."
    reps, seed = cfg[s3 + "bootstrap_reps"], cfg[s3 + "bootstrap_seed"]
    n_lab, n_ci = cfg[s3 + "min_trades_label"], cfg[s3 + "min_trades_benchmark_ci"]
    z = NormalDist().inv_cdf
    zs = z(1 - cfg[s3 + "family_alpha"] / cfg[s3 + "family_size"]) + z(cfg[s3 + "power"])
    zl = z(1 - cfg[s3 + "family_alpha"]) + z(cfg[s3 + "power"])
    results, pvals = {}, {}
    for key, g in frames.items():
        g = g.sort_values("exit_time").reset_index(drop=True)
        n = len(g)
        res = {"name": key}
        if n == 0:
            res.update({"overall": {"trades": 0}, "random": {}, "label": "inconclusive on sample size"})
            results[key], pvals[key] = res, np.nan
            continue
        wins = int((g.net_r > 0).sum())
        lo, hi = stats.clopper_pearson(wins, n)
        pos, neg = g.net_r[g.net_r > 0], g.net_r[g.net_r <= 0]
        ep = assign_clusters(episode_table(assign_episodes(g.assign(support=g.trigger_level.round(6)), sess, w)), w)
        inv = 1.0 / g.risk_usd
        B_ = float((inv - g.rand_mean_inv_risk).mean())
        ov = {"trades": n, "low_sample_under_100": n < 100, "episodes": int(len(ep)),
              "clusters": int(ep.cluster_id.nunique()), "wins": wins, "win_rate": wins / n,
              "win_rate_ci95_exact": [lo, hi], "mean_net_r": float(g.net_r.mean()),
              "mean_gross_r": float(g.gross_r.mean()), "median_net_r": float(g.net_r.median()),
              "total_net_r": float(g.net_r.sum()), "total_gross_r": float(g.gross_r.sum()),
              "avg_win_r": float(pos.mean()) if len(pos) else None, "avg_loss_r": float(neg.mean()) if len(neg) else None,
              "profit_factor": float(pos.sum() / -neg.sum()) if len(neg) and neg.sum() < 0 else None,
              "max_drawdown_r": stats.max_drawdown(g.net_r.to_numpy()),
              "longest_losing_streak": stats.longest_losing_streak(g.net_r.to_numpy()),
              "avg_hold_hours": float(g.hold_minutes.mean() / 60), "mean_mfe_r": float(g.mfe_r.mean()),
              "mean_mae_r": float(g.mae_r.mean()), "mean_giveback_r": float(g.giveback_r.mean()),
              "sd_net_r": float(g.net_r.std(ddof=1)) if n > 1 else None,
              "breakeven_slippage_cents_per_side": 100 * float(g.gross_r.mean() / (2 * inv.mean())),
              "breakeven_slippage_vs_random_cents_per_side":
                  100 * float((g.gross_r - g.rand_mean_gross_r).mean() / (2 * B_)) if abs(B_) > 1e-12 else None,
              "exit_reasons": g.exit_reason.value_counts().to_dict(),
              "per_symbol_trades": g.symbol.value_counts().to_dict(), "per_setup_trades": g.setup.value_counts().to_dict()}
        bd = stats.block_bootstrap_means({"net": g.net_r.to_numpy(), "excess": g.excess_r.fillna(0).to_numpy()},
                                         stats.week_ids(g.signal_time), reps, seed)
        nb = stats.boot_summary(ov["mean_net_r"], bd["net"])
        ov["mean_net_r_ci95"] = nb["ci95"]
        sc = np.sqrt(n / max(ov["clusters"], 1))
        ov.update({"mde_r_strict_trades": zs * nb["se"], "mde_r_loose_trades": zl * nb["se"],
                   "mde_r_strict_clusters": zs * nb["se"] * sc, "mde_r_loose_clusters": zl * nb["se"] * sc})
        rnd = {"random_mean_net_r": float(g.rand_mean_net_r.mean()), "mean_excess_r": float(g.excess_r.mean()),
               "trades_without_random_match": int(g.rand_mean_net_r.isna().sum())}
        if n >= n_ci:
            ex = stats.boot_summary(rnd["mean_excess_r"], bd["excess"])
            rnd.update({"excess_ci95": ex["ci95"], "excess_p_one_sided": ex["p_one_sided"]})
            pvals[key] = ex["p_one_sided"]
        else:
            pvals[key] = np.nan
        M = np.vstack([draws[i] for i in g.trade_id])
        set_means = np.nanmean(M, axis=0)
        rnd["percentile_among_random_draw_sets"] = float((set_means < ov["mean_net_r"]).mean() * 100)
        res.update({"overall": ov, "random": rnd})
        for col in ("year", "symbol", "setup", "entry_position_bucket", "gap_flag", "line_touches", "hour_bucket",
                    "consolidation", "trend_4h", "exit_reason"):
            res[f"by_{col}"] = group_stats(g, col)
        if n < n_lab:
            res["label"] = "inconclusive on sample size"
        elif ov["mean_net_r"] <= 0 or rnd["mean_excess_r"] <= 0:
            res["label"] = "no edge found on TRAIN"
        else:
            res["label"] = "exploratory lead"
        results[key] = res
    adj = stats.holm(pvals)
    for k in results:
        results[k]["random"]["holm_adjusted_p_information_only"] = adj[k] if np.isfinite(pvals.get(k, np.nan)) else None
        if results[k]["label"] == "exploratory lead" and (adj[k] or 1) < 0.05:
            results[k]["holm_below_0_05"] = True
    return results


def buy_and_hold(bars, frames, cfg, symbols):
    bh = {}
    for s in symbols:
        b15 = bars[s]["15m"]
        first, last = b15["open"].iloc[0], b15["close"].iloc[-1]
        daily = b15.groupby("session")["close"].last()
        yrs = (b15.index[-1] - b15.index[0]).days / 365.25
        bh[s] = {"total_return_pct": 100 * (last / first - 1), "annualised_pct": 100 * ((last / first) ** (1 / yrs) - 1),
                 "max_drawdown_pct": 100 * float((daily / daily.cummax() - 1).min()), "rth_minutes": int(len(bars[s]["1m"]))}
    risk = cfg["stage4.risk_per_trade"]
    strat = {k: {"total_return_pct_at_1pct_risk_no_compounding": float(g.net_r.sum() * risk * 100),
                 "time_in_market_pct_largest_symbol_book": max(
                     [float(g[g.symbol == s].rth_minutes_held.sum() / bh[s]["rth_minutes"] * 100) for s in symbols])}
             for k, g in frames.items() if len(g)}
    return bh, strat


def main() -> None:
    t0 = time.time()
    l3config.check_rules_hash()
    cfg = l3config.load()
    rw = "--random-walk" in sys.argv
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    if rw:
        bars = {}
        for k, sym in enumerate(cfg["symbols"]):
            prof, gap = vol_profile(load_minutes(cfg, sym), sess)
            m = simulate(sess, prof, gap, cfg["random_walk.start_price"], cfg["random_walk.substeps_per_minute"],
                         cfg["random_walk.seed"] + k)
            bars[f"RW_{sym}"] = build_all(m, sess, cfg)
    else:
        bars = {s: build_all(load_minutes(cfg, s), sess, cfg) for s in cfg["symbols"]}   # TRAIN only
    symbols = list(bars)
    df, draws, sbs = run_universe(bars, cfg, symbols)
    frames = config_frames(df)
    results = summarise(frames, draws, sess, cfg)
    out = ROOT / "results"
    n_ci = cfg["lab3.stage3.min_trades_benchmark_ci"]
    if rw:
        checks = {k: {"trades": r["overall"]["trades"], "mean_excess_r": r["random"].get("mean_excess_r"),
                      "excess_ci95": r["random"].get("excess_ci95"),
                      "zero_inside": None if r["overall"]["trades"] < n_ci else
                      bool(r["random"]["excess_ci95"][0] <= 0 <= r["random"]["excess_ci95"][1])}
                  for k, r in results.items()}
        judged = [v["zero_inside"] for v in checks.values() if v["zero_inside"] is not None]
        res = {"data": "SYNTHETIC random walk (no edge by construction), 4 series", "checks": checks,
               "configs_judged": len(judged), "pass": bool(all(judged)) if judged else None,
               "runtime_s": round(time.time() - t0)}
        (out / "lab3_random_walk_excess.json").write_text(json.dumps(res, indent=1, default=str))
        print(json.dumps(res, indent=1, default=str))
        return
    bh, strat = buy_and_hold(bars, frames, cfg, symbols)
    df.to_csv(out / "lab3_trades_train.csv", index=False)
    sbs.to_csv(out / "lab3_exits_side_by_side.csv", index=False)
    labels = {k: r["label"] for k, r in results.items()}
    summary = {"note": "TRAIN only (2016-01-04 to 2020-12-04), SPY, QQQ, IWM, DIA shares. Rules v1.2. "
                       "Exploratory: labels follow plan section 5; Holm-adjusted p-values are information. TEST not run.",
               "plan": "results/lab3_plan.md revision 3", "rules": "docs/rules_lab3.md v1.2",
               "configurations_tried": {"selection": 12, "running_total_tests": 468},
               "results": results, "buy_and_hold": bh, "strategy_vs_buy_and_hold": strat, "labels": labels,
               "runtime_s": round(time.time() - t0)}
    (out / "lab3_train.json").write_text(json.dumps(summary, indent=1, default=str))
    rows = []
    for k, r in results.items():
        o, rd = r["overall"], r["random"]
        rows.append({"config": k, "label": r["label"], "trades": o["trades"], "clusters": o.get("clusters"),
                     "win_rate": o.get("win_rate"), "win_ci": o.get("win_rate_ci95_exact"),
                     "mean_net_r": o.get("mean_net_r"), "net_ci": o.get("mean_net_r_ci95"),
                     "random_mean_r": rd.get("random_mean_net_r"), "mean_excess_r": rd.get("mean_excess_r"),
                     "excess_ci": rd.get("excess_ci95"), "p": rd.get("excess_p_one_sided"),
                     "holm_p": rd.get("holm_adjusted_p_information_only"),
                     "pctile": rd.get("percentile_among_random_draw_sets"), "pf": o.get("profit_factor"),
                     "max_dd_r": o.get("max_drawdown_r"), "sd_r": o.get("sd_net_r"),
                     "mde_clusters_strict": o.get("mde_r_strict_clusters"), "mde_clusters_loose": o.get("mde_r_loose_clusters"),
                     "be_slip_c": o.get("breakeven_slippage_cents_per_side")})
    pd.DataFrame(rows).to_csv(out / "lab3_train_summary.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(pd.DataFrame(rows).to_string(index=False))
    print("runtime", summary["runtime_s"], "s")


if __name__ == "__main__":
    main()
