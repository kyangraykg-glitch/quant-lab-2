"""Stage 4 on TRAIN only: exits A-D, costs, matched random benchmark, intervals, labels.

Rules v1.2 frozen (hash test). Plan sections 16 and 17. Holm p-values are information only.
Usage: python scripts/run_stage4.py            (real TRAIN data, writes results/)
       python scripts/run_stage4.py --random-walk   (synthetic check, writes results/lab2_random_walk_excess.json)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from lab2 import backtest, detector, stats
from lab2.bars import build_all
from lab2.calendar import sessions
from lab2.config import ROOT, Config, ns
from lab2.data import load_minutes
from lab2.episodes import assign_clusters, assign_episodes, episode_table
from lab2.exits import KINDS, REASONS
from lab2.randomwalk import simulate, vol_profile

Z_STRICT, Z_LOOSE = 3.576, 2.486


def pos_bucket(x, edges):
    labels = [f"0-{edges[0]}"] + [f"{a}-{b}" for a, b in zip(edges[:-1], edges[1:])] + [f"{edges[-1]}-100"]
    return labels[int(np.searchsorted(edges, x, side="right"))]


def group_stats(df: pd.DataFrame, col: str) -> dict:
    out = {}
    for k, g in df.groupby(col, sort=True):
        out[str(k)] = {"trades": int(len(g)), "win_rate": float((g.net_r > 0).mean()),
                       "mean_net_r": float(g.net_r.mean()), "total_net_r": float(g.net_r.sum()),
                       "mean_mfe_r": float(g.mfe_r.mean()), "mean_mae_r": float(g.mae_r.mean()),
                       "mean_giveback_r": float(g.giveback_r.mean())}
        if "excess_r" in g:
            out[str(k)]["mean_excess_r"] = float(g.excess_r.mean())
    return out


def run_universe(bars: dict, sess: pd.DataFrame, cfg: Config, symbols: list[str]):
    c = cfg["stage4.cost_per_side"]
    rng = np.random.default_rng(cfg["stage4.random_seed"])
    depth_d = cfg["detector.arm_depth_atr"]
    books = {(s, d): backtest.make_book(bars[s], s, d, cfg["detector.time_stop_sessions"], cfg["atr.length"])
             for s in symbols for d in ("long", "short")}
    all_trades, side_by_side, rand_store = [], [], {}
    for name, spec in cfg["stage4.configs"].items():
        p = detector.Params.from_cfg(cfg, spec["entry"])
        for (s, d), bk in books.items():
            tr, r = backtest.run_config(bk, p, spec["exit"], c, depth_d)
            keys = backtest.pool_keys(bk, r["state"])
            G, N = backtest.random_benchmark(bk, keys, tr, spec["exit"], c, cfg["stage4.random_draws"], rng)
            for i, t in enumerate(tr):
                t.update({"config": name, "exit_variant": spec["exit"], "entry_variant": spec["entry"],
                          "rand_mean_net_r": float(np.nanmean(N[i])) if np.isfinite(N[i]).any() else np.nan,
                          "rand_mean_gross_r": float(np.nanmean(G[i])) if np.isfinite(G[i]).any() else np.nan,
                          "rand_mean_inv_risk": float(np.nanmean((G[i] - N[i]) / (2 * c))) if np.isfinite(N[i]).any() else np.nan,
                          "rth_minutes_held": int(np.searchsorted(bk.m_start, ns([t["exit_time"]])[0])
                                                  - np.searchsorted(bk.m_start, ns([t["entry_time"]])[0]))})
            rand_store[(name, s, d)] = N
            all_trades += tr
            if name == "E4":   # same E4 trades under all four exits, side by side
                for t in tr:
                    j = t["signal_bar"] + 1
                    sg = bk.sign
                    E, st, T = sg * t["entry"], sg * t["stop"], sg * t["target"]
                    R = E - st
                    row = {"symbol": s, "direction": d, "signal_time": t["signal_time"]}
                    for ek, kk in KINDS.items():
                        pnl, lm, ac, reason, mfe, mae, fe = backtest._sim(bk, j, E, st, T, kk)
                        row.update({f"{ek}_net_r": (pnl - 2 * c) / R, f"{ek}_mfe_r": mfe / R, f"{ek}_mae_r": mae / R,
                                    f"{ek}_giveback_r": (mfe - pnl) / R, f"{ek}_exit_reason": REASONS[int(reason)]})
                    side_by_side.append(row)
    df = pd.DataFrame(all_trades)
    df["excess_r"] = df["net_r"] - df["rand_mean_net_r"]
    df["entry_position_bucket"] = [pos_bucket(x, cfg["stage4.entry_position_buckets"]) for x in df["entry_position_pct"]]
    return df, pd.DataFrame(side_by_side), rand_store, books


def summarise(df, rand_store, books, sess, cfg, symbols, bars):
    w = cfg["detector.episode_sessions"]
    reps, seed = cfg["stage4.bootstrap_reps"], cfg["stage4.bootstrap_seed"]
    n_lab, n_ci = cfg["stage4.min_trades_label"], cfg["stage4.min_trades_benchmark_ci"]
    c = cfg["stage4.cost_per_side"]
    results, pvals = {}, {}
    for name in cfg["stage4.configs"]:
        for d in ("long", "short"):
            key = f"{name} {d}"
            g = df[(df.config == name) & (df.direction == d)].sort_values("exit_time").reset_index(drop=True)
            n = len(g)
            res = {"name": key, "config": name, "direction": d, "entry_variant": cfg[f"stage4.configs.{name}.entry"],
                   "exit_variant": cfg[f"stage4.configs.{name}.exit"]}
            if n == 0:
                res["overall"] = {"trades": 0}
                res["label"] = "inconclusive on sample size"
                results[key] = res
                pvals[key] = np.nan
                continue
            wins = int((g.net_r > 0).sum())
            lo, hi = stats.clopper_pearson(wins, n)
            pos, neg = g.net_r[g.net_r > 0], g.net_r[g.net_r <= 0]
            ep = assign_clusters(episode_table(assign_episodes(g, sess, w)), w)
            inv = 1.0 / g.risk_usd
            be_net = float(g.gross_r.mean() / (2 * inv.mean()))
            A_ = float((g.gross_r - g.rand_mean_gross_r).mean())
            B_ = float((inv - g.rand_mean_inv_risk).mean())
            be_exc = float(A_ / (2 * B_)) if abs(B_) > 1e-12 else None
            ov = {
                "trades": n, "low_sample": n < 100, "episodes": int(len(ep)), "clusters": int(ep.cluster_id.nunique()),
                "wins": wins, "win_rate": wins / n, "win_rate_ci95_exact": [lo, hi],
                "expectancy_r": float(g.net_r.mean()), "expectancy_gross_r": float(g.gross_r.mean()),
                "median_net_r": float(g.net_r.median()), "total_r": float(g.net_r.sum()),
                "avg_win_r": float(pos.mean()) if len(pos) else None, "avg_loss_r": float(neg.mean()) if len(neg) else None,
                "profit_factor": float(pos.sum() / -neg.sum()) if len(neg) and neg.sum() < 0 else None,
                "max_drawdown_r": stats.max_drawdown(g.net_r.to_numpy()),
                "longest_losing_streak": stats.longest_losing_streak(g.net_r.to_numpy()),
                "avg_hold_minutes": float(g.hold_minutes.mean()), "median_hold_minutes": float(g.hold_minutes.median()),
                "mean_mfe_r": float(g.mfe_r.mean()), "mean_mae_r": float(g.mae_r.mean()),
                "mean_giveback_r": float(g.giveback_r.mean()), "cost_r_per_trade": float(g.cost_r.mean()),
                "breakeven_slippage_cents_per_side": 100 * be_net,
                "breakeven_slippage_vs_random_cents_per_side": None if be_exc is None else 100 * be_exc,
                "exit_reasons": g.exit_reason.value_counts().to_dict(),
                "per_symbol_trades": g.symbol.value_counts().to_dict(),
            }
            blocks = stats.week_ids(g.signal_time)
            vals = {"net": g.net_r.to_numpy(), "excess": g.excess_r.fillna(0).to_numpy()}
            bd = stats.block_bootstrap_means(vals, blocks, reps, seed)
            net_b = stats.boot_summary(ov["expectancy_r"], bd["net"])
            ov["mde_r_strict_trades"] = Z_STRICT * net_b["se"]
            ov["mde_r_loose_trades"] = Z_LOOSE * net_b["se"]
            scale = np.sqrt(n / max(ov["clusters"], 1))
            ov["mde_r_strict_clusters"] = Z_STRICT * net_b["se"] * scale
            ov["mde_r_loose_clusters"] = Z_LOOSE * net_b["se"] * scale
            ov["sd_net_r"] = float(g.net_r.std(ddof=1)) if n > 1 else None
            rnd = {"runs": cfg["stage4.random_draws"], "random_mean_net_r": float(g.rand_mean_net_r.mean()),
                   "mean_excess_r": float(g.excess_r.mean())}
            if n >= n_ci:
                ov["expectancy_r_ci95"] = net_b["ci95"]
                exc = stats.boot_summary(float(g.excess_r.mean()), bd["excess"])
                rnd.update({"excess_ci95": exc["ci95"], "excess_p_one_sided": exc["p_one_sided"]})
                pvals[key] = exc["p_one_sided"]
            else:
                pvals[key] = np.nan
            res["overall"] = ov
            res["random"] = rnd
            res["by_year"] = group_stats(g, "year")
            res["by_symbol"] = group_stats(g, "symbol")
            res["by_depth"] = group_stats(g, "depth_bucket")
            res["by_entry_position"] = group_stats(g, "entry_position_bucket")
            res["by_gap_flag"] = group_stats(g, "gap_flag")
            res["by_gap_part"] = {"armed_through_gap": int(g.gap_arm.sum()), "triggered_through_gap": int(g.gap_trigger.sum())}
            res["by_weekday"] = group_stats(g, "weekday")
            res["by_hour"] = group_stats(g, "hour_bucket")
            # label (plan 16.5)
            if n < n_lab:
                lab = "inconclusive on sample size"
            elif ov["expectancy_r"] <= 0 or rnd["mean_excess_r"] <= 0:
                lab = "no edge found on TRAIN"
            else:
                lab = "exploratory lead"
            res["label"] = lab
            results[key] = res
    adj = stats.holm(pvals)
    for k in results:
        results[k].setdefault("random", {})["holm_adjusted_p_information_only"] = (
            adj[k] if np.isfinite(pvals.get(k, np.nan)) else None)
    # percentile of the strategy mean among random draw-sets
    for name in cfg["stage4.configs"]:
        for d in ("long", "short"):
            key = f"{name} {d}"
            g = df[(df.config == name) & (df.direction == d)]
            mats = [rand_store[(name, s, d)] for s in symbols if (name, s, d) in rand_store and rand_store[(name, s, d)].size]
            if not mats:
                continue
            M = np.vstack(mats)
            set_means = np.nanmean(M, axis=0)
            obs = g.net_r.mean()
            results[key]["random"]["strategy_percentile_among_draw_sets"] = float((set_means < obs).mean() * 100)
            results[key]["random"]["random_set_mean_r_pct"] = {str(q): float(np.percentile(set_means, q)) for q in (5, 25, 50, 75, 95)}
    # buy and hold and time in market
    bh = {}
    for s in symbols:
        b15 = bars[s]["15m"]
        first, last = b15["open"].iloc[0], b15["close"].iloc[-1]
        daily = b15.groupby("session")["close"].last()
        dd = float((daily / daily.cummax() - 1).min())
        yrs = (b15.index[-1] - b15.index[0]).days / 365.25
        bh[s] = {"total_return_pct": 100 * (last / first - 1), "annualised_pct": 100 * ((last / first) ** (1 / yrs) - 1),
                 "max_drawdown_pct": 100 * dd, "rth_minutes": int(len(bars[s]["1m"]))}
    risk = cfg["stage4.risk_per_trade"]
    for k, res in results.items():
        g = df[(df.config == res["config"]) & (df.direction == res["direction"])]
        if len(g) == 0:
            continue
        tim = {s: float(g[g.symbol == s].rth_minutes_held.sum() / bh[s]["rth_minutes"] * 100) for s in symbols}
        res["vs_buy_and_hold"] = {"strategy_total_return_pct_at_1pct_risk_no_compounding": float(g.net_r.sum() * risk * 100),
                                  "time_in_market_pct_per_symbol_book": tim}
    return results, bh


def load_real(cfg):
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    return sess, {s: build_all(load_minutes(cfg, s), sess, cfg) for s in cfg["symbols"]}


def load_random_walk(cfg):
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    out = {}
    for k, sym in enumerate(["SPY", "QQQ"]):
        prof, gap = vol_profile(load_minutes(cfg, sym), sess)
        m = simulate(sess, prof, gap, cfg["random_walk.start_price"], cfg["random_walk.substeps_per_minute"],
                     cfg["random_walk.seed"] + k)
        out[f"RW_{sym}"] = build_all(m, sess, cfg)
    return sess, out


def main() -> None:
    t0 = time.time()
    cfg = Config.load()
    rw = "--random-walk" in sys.argv
    sess, bars = load_random_walk(cfg) if rw else load_real(cfg)
    symbols = list(bars)
    df, sbs, rand_store, books = run_universe(bars, sess, cfg, symbols)
    results, bh = summarise(df, rand_store, books, sess, cfg, symbols, bars)
    out_dir = ROOT / "results"
    if rw:
        n_ci = cfg["stage4.min_trades_benchmark_ci"]
        checks = {k: {"trades": r["overall"].get("trades", 0),
                      "mean_excess_r": r.get("random", {}).get("mean_excess_r"),
                      "excess_ci95": r.get("random", {}).get("excess_ci95"),
                      "zero_inside": (None if r["overall"].get("trades", 0) < n_ci else
                                      bool(r["random"]["excess_ci95"][0] <= 0 <= r["random"]["excess_ci95"][1]))}
                  for k, r in results.items()}
        judged = [v["zero_inside"] for v in checks.values() if v["zero_inside"] is not None]
        out = {"data": "SYNTHETIC random walk (no edge by construction)", "symbols": symbols, "checks": checks,
               "configs_judged": len(judged), "pass": bool(all(judged)) if judged else None,
               "runtime_s": round(time.time() - t0)}
        (out_dir / "lab2_random_walk_excess.json").write_text(json.dumps(out, indent=1, default=str))
        print(json.dumps(out, indent=1, default=str)[:3000])
        return
    df.to_csv(out_dir / "lab2_trades_train.csv", index=False)
    sbs.to_csv(out_dir / "lab2_exits_side_by_side_E4.csv", index=False)
    labels = {k: r["label"] for k, r in results.items()}
    summary = {
        "note": "TRAIN only (2016-01-04 to 2020-12-04). Underlying only (SPY, QQQ, IWM, DIA shares). "
                "Exploratory design (plan revision 4): no test can prove an edge at this sample size. TEST not run.",
        "header": ["Rules v1.2 frozen (results/rules_v1_2.sha256). Cost 1 cent per share per side.",
                   "Holm-adjusted p-values are information only; labels follow plan section 16.5.",
                   "One trade at a time per symbol and direction, with the real exits."],
        "plan": "results/lab2_plan.md revision 4 with section 17",
        "profile": "one position per symbol and direction, 1 cent per share per side",
        "bar": {"min_trades_label": cfg["stage4.min_trades_label"],
                "min_trades_benchmark_ci": cfg["stage4.min_trades_benchmark_ci"],
                "labels": ["inconclusive on sample size", "no edge found on TRAIN", "exploratory lead"]},
        "configurations_tried": {"selection": 16, "running_total_tests": 456,
                                 "note": "Side-by-side exits, tags, by-year and random-walk runs choose nothing."},
        "results": results,
        "buy_and_hold": bh,
        "labels": labels,
        "verdict": None,
        "runtime_s": round(time.time() - t0),
    }
    leads = [k for k, v in labels.items() if v == "exploratory lead"]
    noedge = [k for k, v in labels.items() if v == "no edge found on TRAIN"]
    if leads:
        summary["verdict"] = "exploratory lead(s) on TRAIN: " + ", ".join(leads) + ". Proves nothing; owner decides on TEST."
    elif noedge:
        summary["verdict"] = ("no edge found on TRAIN for " + ", ".join(noedge)
                              + "; inconclusive on sample size for the rest.")
    else:
        summary["verdict"] = "inconclusive on sample size"
    (out_dir / "lab2_train.json").write_text(json.dumps(summary, indent=1, default=str))
    rows = []
    for k, r in results.items():
        o, rd = r["overall"], r.get("random", {})
        rows.append({"config": k, "label": r["label"], "trades": o.get("trades", 0), "clusters": o.get("clusters"),
                     "win_rate": o.get("win_rate"), "win_ci_lo": (o.get("win_rate_ci95_exact") or [None, None])[0],
                     "win_ci_hi": (o.get("win_rate_ci95_exact") or [None, None])[1],
                     "mean_net_r": o.get("expectancy_r"), "net_r_ci95": o.get("expectancy_r_ci95"),
                     "mean_gross_r": o.get("expectancy_gross_r"), "random_mean_net_r": rd.get("random_mean_net_r"),
                     "mean_excess_r": rd.get("mean_excess_r"), "excess_ci95": rd.get("excess_ci95"),
                     "p_one_sided": rd.get("excess_p_one_sided"), "holm_p_info": rd.get("holm_adjusted_p_information_only"),
                     "pctile_vs_random": rd.get("strategy_percentile_among_draw_sets"),
                     "profit_factor": o.get("profit_factor"), "max_dd_r": o.get("max_drawdown_r"),
                     "mfe_r": o.get("mean_mfe_r"), "mae_r": o.get("mean_mae_r"), "giveback_r": o.get("mean_giveback_r"),
                     "avg_hold_min": o.get("avg_hold_minutes"), "be_slip_cents": o.get("breakeven_slippage_cents_per_side"),
                     "mde_strict_clusters": o.get("mde_r_strict_clusters"), "mde_loose_clusters": o.get("mde_r_loose_clusters")})
    pd.DataFrame(rows).to_csv(out_dir / "lab2_train_summary.csv", index=False)
    pd.set_option("display.width", 250)
    print(pd.DataFrame(rows)[["config", "label", "trades", "clusters", "win_rate", "mean_net_r", "random_mean_net_r",
                              "mean_excess_r", "holm_p_info"]].to_string(index=False))
    print("verdict:", summary["verdict"], "runtime", summary["runtime_s"], "s")


if __name__ == "__main__":
    main()
