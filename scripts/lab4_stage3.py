"""Lab 4 stage 3 on TRAIN only (plan sections 3 to 7, 10): Setups B and C, 15m trigger (Lab 3 code)
and 5m trigger (Lab 3b code), exit A, cost per real share (rules section 4) at 1 cent (labels,
p-values, Holm over the 6 primary tests) and 2 cents (sensitivity, cost-fragile flag), matched random
benchmark on the trigger's own bars (cost per real share on the random fills' own dates), week-block
bootstrap over all symbols of the line, MDE, labels. Primary line: TSLA, GLD, PLTR, AAPL, NVDA, long.
Nine-symbol and old-four lines, shorts and every split are descriptive.

Usage: python scripts/lab4_stage3.py --random-walk  (synthetic check first: results/lab4_random_walk_excess.json)
       python scripts/lab4_stage3.py                (real TRAIN data, writes results/lab4_*)
All rule hashes are checked. Nothing is tuned. The holdout (2025-01-01 on) is never requested.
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
from lab2.bars import rth_minutes
from lab2.calendar import sessions
from lab2.episodes import assign_clusters, assign_episodes, episode_table
from lab2.exits import KINDS, simulate_many
from lab2.config import ROOT, ns
from lab2.randomwalk import simulate, vol_profile
from lab3 import backtest as bt3
from lab3 import detector as d3
from lab3b import detector5m as d5
from lab3b.backtest import make_book5, run_setup5
from lab3b.bars5 import build_all5
from lab4 import config as c4
from lab4 import costs, gaps
from lab4.data import load_daily, load_minutes
from scripts.lab3b_stage3 import pool_keys5

DIRS = ("long", "short")
TRIGGERS = ("15m", "5m")
S3 = "lab4.stage3."


def bucket(x, edges):
    if not np.isfinite(x):
        return "none"
    labels = [f"0-{edges[0]}"] + [f"{a}-{b}" for a, b in zip(edges[:-1], edges[1:])] + [f"{edges[-1]}-100"]
    return labels[int(np.searchsorted(edges, x, side="right"))]


def random_draws(book, keys, unit, trades, bar_field, Fm, c1, c2, draws, rng):
    """Per trade: `draws` random entries on the trigger's own bars, matched on hour, year and the 1h
    trend (keys), same stop in atr15 units (unit = atr15 per bar), same target in R, exit A, same time
    stop, cost per real share on each random fill's own session (entry and exit). Returns gross R and
    net R at c1 and c2, each (n_trades x draws)."""
    k = KINDS["A"]
    kk = keys[keys["ok"]]
    groups = {key: g["bar"].to_numpy() for key, g in kk.groupby(["hour", "year", "trend"])}
    n = len(trades)
    G, N1, N2 = (np.full((n, draws), np.nan) for _ in range(3))
    for i, tr in enumerate(trades):
        t = tr[bar_field]
        key = (int(keys["hour"].iloc[t]), int(keys["year"].iloc[t]), bool(tr["trend_state"]))
        pool = groups.get(key)
        if pool is None or len(pool) == 0:
            continue
        bars = rng.choice(pool, size=draws, replace=True)
        j = bars + 1
        E = book.b_open[j]
        Rr = tr["risk_usd"] / tr["atr15"] * unit[bars]
        pnl, mfe, mae, reason, last = simulate_many(book.mo, book.mh, book.ml, book.mc, book.m15, book.b_close,
                                                    book.b_low, book.b_m0, book.b_m1, book.b_m0[j], E, E - Rr,
                                                    E + tr["target_r"] * Rr, k, book.ts_m[j], book.ts_mode[j])
        inv = 1.0 / Fm[book.b_m0[j]] + 1.0 / Fm[last.astype(int)]
        G[i] = pnl / Rr
        N1[i] = (pnl - c1 * inv) / Rr
        N2[i] = (pnl - c2 * inv) / Rr
    return G, N1, N2


def run_universe(bars, F, gt, cfg, symbols):
    c1, c2 = cfg[S3 + "cost_per_side"], cfg[S3 + "cost_per_side_sensitivity"]
    nd = cfg[S3 + "random_draws"]
    q = d5.Params5.from_cfg(cfg)
    trades, d1, d2 = [], {}, {}
    for trig in TRIGGERS:
        rng = np.random.default_rng(cfg[S3 + f"random_seed_{trig}"])
        for setup in ("B", "C"):
            p = d3.Params.from_cfg(cfg, setup)
            for s in symbols:
                Fm = costs.factor_at(F[s], bars[s]["1m"].index)
                for d in DIRS:
                    if trig == "15m":
                        bk = l2bt.make_book(bars[s], s, d, cfg["lab3.setups.time_stop_sessions"], cfg["atr.length"])
                        tr, r = bt3.run_setup(bk, p, "A", c1)
                        keys, unit, bf = bt3.pool_keys_1h(bk, r["state"]), bk.atr15, "signal_bar"
                    else:
                        bk = make_book5(bars[s], s, d, cfg["lab3b.trigger5m.time_stop_sessions"], cfg["atr.length"])
                        tr, r = run_setup5(bk, p, q, "A", c1)
                        keys = pool_keys5(bk, r["state"], cfg["atr.length"])
                        unit, bf = keys["atr15_last"].to_numpy(), "signal_bar5"
                    G, N1, N2 = random_draws(bk, keys, unit, tr, bf, Fm, c1, c2, nd, rng)
                    for i, t in enumerate(tr):
                        fe = float(costs.factor_at(F[s], [t["entry_time"]])[0])
                        fx = float(costs.factor_at(F[s], [t["exit_time"]])[0])
                        inv = (1 / fe + 1 / fx) / t["risk_usd"]
                        fin = np.isfinite(N1[i]).any()
                        tid = len(trades)
                        t = {k: v for k, v in t.items() if not k.startswith("line_")}
                        t.update({"trade_id": tid, "trigger": trig, "split_factor_entry": fe, "split_factor_exit": fx,
                                  "inv_cost_per_r": inv, "net_r": t["gross_r"] - c1 * inv,
                                  "net_r_2c": t["gross_r"] - c2 * inv, "risk_cents_real": 100 * t["risk_usd"] * fe,
                                  "rand_mean_net_r": float(np.nanmean(N1[i])) if fin else np.nan,
                                  "rand_mean_net_r_2c": float(np.nanmean(N2[i])) if fin else np.nan,
                                  "rand_mean_gross_r": float(np.nanmean(G[i])) if fin else np.nan,
                                  **gaps.tag(gt[s], t["entry_time"], t["exit_time"])})
                        d1[tid], d2[tid] = N1[i], N2[i]
                        trades.append(t)
    df = pd.DataFrame(trades)
    df["excess_r"] = df["net_r"] - df["rand_mean_net_r"]
    df["excess_r_2c"] = df["net_r_2c"] - df["rand_mean_net_r_2c"]
    df["entry_position_bucket"] = [bucket(x, cfg["lab3.tags.entry_position_buckets"]) for x in df["entry_position_pct"]]
    df["h4_aligned"] = np.where(df["trend_4h"], "aligned", "not aligned")
    df["instrument_type"] = np.where(df.symbol.isin(cfg["lab4.lab4.etf"]), "ETF", "single stock")
    df["earnings_gap_any"] = (df.gap_at_entry.astype(str) == "True") | (df.gap_in_hold.astype(str) == "True")
    if "timing_vs_15m" in df:
        df["timing_group"] = np.where(df["timing_vs_15m"].astype(str).str.startswith("no 15m"), "no 15m trigger",
                                      df["timing_vs_15m"])
    return df, d1, d2


def config_frames(df, lines):
    """Per line, trigger, direction: B, C and B+C (union; same symbol, direction and entry bar once, as B)."""
    out = {}
    for lname, syms in lines.items():
        for trig in TRIGGERS:
            for d in DIRS:
                x = df[(df.trigger == trig) & (df.direction == d) & df.symbol.isin(syms)]
                b, c = x[x.setup == "B"], x[x.setup == "C"]
                kb = set(zip(b.symbol, b.entry_time.astype(str)))
                bc = pd.concat([b, c[[k not in kb for k in zip(c.symbol, c.entry_time.astype(str))]]])
                for name, g in (("B", b), ("C", c), ("B+C", bc)):
                    out[(lname, trig, name, d)] = g
    return out


def group_stats(g, col):
    res = {}
    for k, x in g.groupby(col, sort=True, dropna=False):
        res[str(k)] = {"trades": int(len(x)), "win_rate": float((x.net_r > 0).mean()), "mean_net_r": float(x.net_r.mean()),
                       "mean_net_r_2c": float(x.net_r_2c.mean()), "total_net_r": float(x.net_r.sum()),
                       "mean_excess_r": float(x.excess_r.mean()),
                       "breakeven_cost_cents_per_side": 100 * float(x.gross_r.mean() / x.inv_cost_per_r.mean())}
    return res


def summarise(frames, draws1, sess, cfg):
    w = cfg["detector.episode_sessions"]
    reps, seed = cfg[S3 + "bootstrap_reps"], cfg[S3 + "bootstrap_seed"]
    n_lab, n_ci = cfg[S3 + "min_trades_label"], cfg[S3 + "min_trades_benchmark_ci"]
    z = NormalDist().inv_cdf
    zs = z(1 - cfg[S3 + "family_alpha"] / cfg["lab4.lab4.primary.family_size"]) + z(cfg[S3 + "power"])
    zl = z(1 - cfg[S3 + "family_alpha"]) + z(cfg[S3 + "power"])
    results, pvals = {}, {}
    for key, g in frames.items():
        lname, trig, name, d = key
        k = f"{name} {d} {trig} [{lname}]"
        primary = lname == "new" and d == "long"
        g = g.sort_values("exit_time").reset_index(drop=True)
        n = len(g)
        res = {"name": k, "line": lname, "trigger": trig, "config": name, "direction": d, "primary_test": primary}
        if n == 0:
            res.update({"overall": {"trades": 0}, "random": {}, "cost_2c": {},
                        "label": "inconclusive on sample size" if primary else "descriptive only", "cost_fragile": False})
            results[k] = res
            if primary:
                pvals[k] = np.nan
            continue
        wins = int((g.net_r > 0).sum())
        lo, hi = stats.clopper_pearson(wins, n)
        pos, neg = g.net_r[g.net_r > 0], g.net_r[g.net_r <= 0]
        ep = assign_clusters(episode_table(assign_episodes(g.assign(support=g.trigger_level.round(6)), sess, w)), w)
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
              "breakeven_cost_cents_per_side": 100 * float(g.gross_r.mean() / g.inv_cost_per_r.mean()),
              "median_1r_cents_real": float(g.risk_cents_real.median()),
              "median_cost_share_1r_1c": float((cfg[S3 + "cost_per_side"] * g.inv_cost_per_r).median()),
              "p90_cost_share_1r_1c": float((cfg[S3 + "cost_per_side"] * g.inv_cost_per_r).quantile(0.9)),
              "exit_reasons": g.exit_reason.value_counts().to_dict(),
              "without_two_largest_winners_mean_net_r": float(g.net_r.sort_values().iloc[:-2].mean()) if n > 2 else None}
        bd = stats.block_bootstrap_means({"net": g.net_r.to_numpy(), "excess": g.excess_r.fillna(0).to_numpy(),
                                          "net2": g.net_r_2c.to_numpy(), "excess2": g.excess_r_2c.fillna(0).to_numpy()},
                                         stats.week_ids(g.signal_time), reps, seed)
        nb = stats.boot_summary(ov["mean_net_r"], bd["net"])
        ov["mean_net_r_ci95"] = nb["ci95"]
        sc = np.sqrt(n / max(ov["clusters"], 1))
        ov.update({"mde_r_strict_trades": zs * nb["se"], "mde_r_loose_trades": zl * nb["se"],
                   "mde_r_strict_clusters": zs * nb["se"] * sc, "mde_r_loose_clusters": zl * nb["se"] * sc})
        rnd = {"random_mean_net_r": float(g.rand_mean_net_r.mean()), "mean_excess_r": float(g.excess_r.mean()),
               "trades_without_random_match": int(g.rand_mean_net_r.isna().sum())}
        c2 = {"mean_net_r": float(g.net_r_2c.mean()),
              "mean_net_r_ci95": stats.boot_summary(float(g.net_r_2c.mean()), bd["net2"])["ci95"],
              "random_mean_net_r": float(g.rand_mean_net_r_2c.mean()), "mean_excess_r": float(g.excess_r_2c.mean())}
        if n >= n_ci:
            ex = stats.boot_summary(rnd["mean_excess_r"], bd["excess"])
            rnd.update({"excess_ci95": ex["ci95"], "excess_p_one_sided": ex["p_one_sided"]})
            c2["excess_ci95"] = stats.boot_summary(c2["mean_excess_r"], bd["excess2"])["ci95"]
            if primary:
                pvals[k] = ex["p_one_sided"]
        elif primary:
            pvals[k] = np.nan
        M = np.vstack([draws1[i] for i in g.trade_id])
        rnd["percentile_among_random_draw_sets"] = float((np.nanmean(M, axis=0) < ov["mean_net_r"]).mean() * 100)
        res.update({"overall": ov, "random": rnd, "cost_2c": c2})
        for col in ("symbol", "instrument_type", "year", "setup", "h4_aligned", "gap_at_entry", "gap_in_hold",
                    "earnings_gap_any", "gap_flag", "entry_position_bucket", "hour_bucket", "consolidation",
                    "line_touches", "timing_group", "exit_reason"):
            if col in g:
                res[f"by_{col}"] = group_stats(g, col)
        if primary:
            res["leave_one_symbol_out"] = {s: {"trades": int((g.symbol != s).sum()),
                                               "mean_net_r": float(g[g.symbol != s].net_r.mean()),
                                               "mean_excess_r": float(g[g.symbol != s].excess_r.mean())}
                                           for s in sorted(g.symbol.unique())}
        if not primary:
            res["label"] = "descriptive only"
        elif n < n_lab:
            res["label"] = "inconclusive on sample size"
        elif ov["mean_net_r"] <= 0 or rnd["mean_excess_r"] <= 0:
            res["label"] = "no edge found on TRAIN"
        else:
            res["label"] = "exploratory lead"
        res["cost_fragile"] = bool(res["label"] == "exploratory lead" and (c2["mean_net_r"] <= 0 or c2["mean_excess_r"] <= 0))
        results[k] = res
    adj = stats.holm(pvals)
    for k in results:
        results[k]["random"]["holm_adjusted_p_over_6"] = adj[k] if k in adj and np.isfinite(pvals.get(k, np.nan)) else None
        results[k]["demonstrated_on_train"] = bool(results[k]["label"] == "exploratory lead"
                                                   and results[k]["random"]["holm_adjusted_p_over_6"] is not None
                                                   and results[k]["random"]["holm_adjusted_p_over_6"] < cfg[S3 + "family_alpha"])
    return results


def buy_and_hold(bars, symbols):
    bh = {}
    for s in symbols:
        b15 = bars[s]["15m"]
        first, last = b15["open"].iloc[0], b15["close"].iloc[-1]
        daily = b15.groupby("session")["close"].last()
        yrs = (b15.index[-1] - b15.index[0]).days / 365.25
        bh[s] = {"first_session": str(b15["session"].iloc[0].date()), "total_return_pct": 100 * (last / first - 1),
                 "annualised_pct": 100 * ((last / first) ** (1 / yrs) - 1),
                 "max_drawdown_pct": 100 * float((daily / daily.cummax() - 1).min())}
    return bh


def synthetic_bars(cfg, sess_all, symbols):
    """Stage 2's random-walk series: matched to each new symbol's volatility, its own sessions and start price."""
    out = {}
    for k, sym in enumerate(symbols):
        real = load_minutes(cfg, sym)
        rth = rth_minutes(real, sess_all)
        sess = sess_all.loc[rth["session"].iloc[0]:]
        prof, gap_sd = vol_profile(real, sess)
        m = simulate(sess, prof, gap_sd, float(rth["open"].iloc[0]), cfg["random_walk.substeps_per_minute"],
                     cfg["random_walk.seed"] + 50 + k)
        out[sym] = build_all5(m, sess, cfg)
    return out


def summary_rows(results):
    rows = []
    for k, r in results.items():
        o, rd, c2 = r["overall"], r["random"], r["cost_2c"]
        rows.append({"line": r["line"], "trigger": r["trigger"], "config": r["config"], "direction": r["direction"],
                     "primary": r["primary_test"], "label": r["label"], "cost_fragile": r["cost_fragile"],
                     "trades": o["trades"], "clusters": o.get("clusters"), "win_rate": o.get("win_rate"),
                     "win_ci": o.get("win_rate_ci95_exact"), "mean_net_r": o.get("mean_net_r"),
                     "net_ci": o.get("mean_net_r_ci95"), "random_mean_r": rd.get("random_mean_net_r"),
                     "mean_excess_r": rd.get("mean_excess_r"), "excess_ci": rd.get("excess_ci95"),
                     "p": rd.get("excess_p_one_sided"), "holm_p": rd.get("holm_adjusted_p_over_6"),
                     "pctile": rd.get("percentile_among_random_draw_sets"),
                     "mean_net_r_2c": c2.get("mean_net_r"), "net_ci_2c": c2.get("mean_net_r_ci95"),
                     "mean_excess_r_2c": c2.get("mean_excess_r"), "excess_ci_2c": c2.get("excess_ci95"),
                     "pf": o.get("profit_factor"), "max_dd_r": o.get("max_drawdown_r"), "sd_r": o.get("sd_net_r"),
                     "mde_clusters_strict": o.get("mde_r_strict_clusters"),
                     "mde_clusters_loose": o.get("mde_r_loose_clusters"),
                     "be_cost_c_real_share": o.get("breakeven_cost_cents_per_side")})
    return pd.DataFrame(rows)


def main() -> None:
    t0 = time.time()
    c4.check_rules_hash()
    cfg = c4.load()
    L4 = "lab4.lab4."
    new, old = cfg[L4 + "symbols_new"], cfg[L4 + "symbols_old"]
    rw = "--random-walk" in sys.argv
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    syms = new if rw else new + old
    F = {s: costs.split_factors(load_daily(cfg, s, "raw"), load_daily(cfg, s, "split")) for s in syms}
    bars = synthetic_bars(cfg, sess, new) if rw else {s: build_all5(load_minutes(cfg, s), sess, cfg) for s in syms}
    ge = cfg[L4 + "earnings_gap"]
    gt = {s: gaps.gap_table(bars[s]["1m"], ge["atr_daily_length"], ge["gap_atr_mult"]) for s in syms}
    df, d1, d2 = run_universe(bars, F, gt, cfg, syms)
    lines = {"new": new} if rw else {"new": new, "nine": new + old, "old": old}
    results = summarise(config_frames(df, lines), d1, sess, cfg)
    out = ROOT / "results"
    if rw:
        n_ci = cfg[S3 + "min_trades_benchmark_ci"]
        checks = {k: {"trades": r["overall"]["trades"], "mean_excess_r": r["random"].get("mean_excess_r"),
                      "excess_ci95": r["random"].get("excess_ci95"),
                      "zero_inside": None if r["overall"]["trades"] < n_ci else
                      bool(r["random"]["excess_ci95"][0] <= 0 <= r["random"]["excess_ci95"][1])}
                  for k, r in results.items()}
        judged = [v["zero_inside"] for v in checks.values() if v["zero_inside"] is not None]
        res = {"data": "SYNTHETIC random walk (no edge by construction), 5 series matched to the new symbols; "
                       "costs per real share with each real symbol's split factors",
               "checks": checks, "configs_judged": len(judged), "pass": bool(all(judged)) if judged else None,
               "runtime_s": round(time.time() - t0)}
        (out / "lab4_random_walk_excess.json").write_text(json.dumps(res, indent=1, default=str))
        print(json.dumps(res, indent=1, default=str))
        return
    df.to_csv(out / "lab4_trades_train.csv", index=False)
    summ = summary_rows(results)
    summ.to_csv(out / "lab4_train_summary.csv", index=False)
    per_sym = []
    for k, r in results.items():
        if r["line"] == "nine" and r["direction"] == "long":
            for s, v in r.get("by_symbol", {}).items():
                per_sym.append({"trigger": r["trigger"], "config": r["config"], "symbol": s,
                                "group": "new" if s in new else "old", **v})
    pd.DataFrame(per_sym).to_csv(out / "lab4_per_symbol_long.csv", index=False)
    summary = {"note": "TRAIN only (2016-01-04 to 2024-12-31). Rules v1.2 (B, C), Lab 3b v1.1 (5m trigger), Lab 4 rules "
                       "v1.1, plan revision 2. Exit A. Costs per real share. Labels at 1 cent on the primary line "
                       "(new five, long); Holm over 6; 2 cents a sensitivity run; nine-symbol and old-four lines, "
                       "shorts and splits descriptive. Holdout 2025-01-01 to 2026-12-04 not requested.",
               "configurations_tried": {"selection": 6, "running_total_tests": 480},
               "results": {k: r for k, r in results.items()}, "buy_and_hold": buy_and_hold(bars, syms),
               "labels_primary": {k: r["label"] for k, r in results.items() if r["primary_test"]},
               "runtime_s": round(time.time() - t0)}
    (out / "lab4_train.json").write_text(json.dumps(summary, indent=1, default=str))
    pd.set_option("display.width", 320); pd.set_option("display.max_columns", 40)
    print(summ.to_string(index=False))
    print("runtime", summary["runtime_s"], "s")


if __name__ == "__main__":
    main()
