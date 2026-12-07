"""Lab 3b stage 3 on TRAIN only (plan sections 4 to 7, 10): exits A and B5 (5m runner), costs at
1 cent (labels, p-values, Holm over the 6 long tests) and 2 cents per side (sensitivity, the
cost-fragile flag), matched random benchmark on 5m bars, week-block bootstrap, MDE, labels.
Shorts and the 4h split are descriptive only.

Usage: python scripts/lab3b_stage3.py                (real TRAIN data, writes results/lab3b_*)
       python scripts/lab3b_stage3.py --random-walk  (synthetic check, results/lab3b_random_walk_excess.json)
Both rule hashes are checked. Nothing here is tuned; TEST is never requested.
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

from lab2 import stats
from lab2.calendar import sessions
from lab2.config import ROOT, ns
from lab2.data import load_minutes
from lab2.episodes import assign_clusters, assign_episodes, episode_table
from lab2.exits import simulate_many
from lab2.indicators import atr
from lab2.randomwalk import simulate, vol_profile
from lab3 import detector as d3
from lab3b import config as c3b
from lab3b import detector5m as d5
from lab3b.backtest import EXIT_KIND, make_book5, run_setup5, sim_signal
from lab3b.bars5 import build_all5

DIRS = ("long", "short")
EXITS = ("A", "B5")


def bucket(x, edges):
    if not np.isfinite(x):
        return "none"
    labels = [f"0-{edges[0]}"] + [f"{a}-{b}" for a, b in zip(edges[:-1], edges[1:])] + [f"{edges[-1]}-100"]
    return labels[int(np.searchsorted(edges, x, side="right"))]


def pool_keys5(book, state: pd.DataFrame, atr_len: int) -> pd.DataFrame:
    """Per 5m bar: matching keys (hour-of-session bucket, year, 1h trend in the book's direction at
    the 5m close) and atr15 of the last completed 15m bar (the stop unit, Q3). The 1h trend changes
    only at 15m closes, so the trend at a 5m close is the state row of the last completed 15m bar."""
    b5, b15 = book.b15, book.b15m
    end5, end15 = ns(b5["end"]), ns(b15["end"])
    par = np.searchsorted(end15, end5, side="left")
    shared = (par < len(end15)) & (end15[np.minimum(par, len(end15) - 1)] == end5)
    tl = np.where(shared, par, par - 1)
    a15 = atr(b15, atr_len)            # ATR is the same on mirrored bars
    a15_last = np.where(tl >= 0, a15[np.maximum(tl, 0)], np.nan)
    trend = np.where(tl >= 0, state["trend_1h"].to_numpy()[np.maximum(tl, 0)], False)
    so = b5["end"].dt.normalize() + pd.Timedelta(hours=9, minutes=30)
    hb = ((b5["end"] - pd.Timedelta(minutes=1) - so) // pd.Timedelta(hours=1)).astype(int).to_numpy()
    ok = np.isfinite(a15_last) & (np.arange(len(end5)) + 1 < len(end5)) & (tl >= 0)
    return pd.DataFrame({"bar": np.arange(len(end5)), "hour": hb, "year": b5["end"].dt.year.to_numpy(),
                         "trend": trend.astype(bool), "ok": ok, "atr15_last": a15_last})


def random_benchmark5(book, keys, trades, exit_kind, cost, draws, rng):
    """For each trade: `draws` random 5m entries matched on hour, year and 1h trend; same stop in
    atr15 units, same target in R, same exit, time stop and costs. Returns gross R and net R at
    `cost` (n_trades x draws)."""
    k = EXIT_KIND[exit_kind]
    kk = keys[keys["ok"]]
    groups = {key: g["bar"].to_numpy() for key, g in kk.groupby(["hour", "year", "trend"])}
    a15 = keys["atr15_last"].to_numpy()
    n = len(trades)
    G = np.full((n, draws), np.nan); N = np.full((n, draws), np.nan)
    for i, tr in enumerate(trades):
        t = tr["signal_bar5"]
        key = (int(keys["hour"].iloc[t]), int(keys["year"].iloc[t]), bool(tr["trend_state"]))
        pool = groups.get(key)
        if pool is None or len(pool) == 0:
            continue
        bars = rng.choice(pool, size=draws, replace=True)
        j = bars + 1
        E = book.b_open[j]
        Rr = tr["risk_usd"] / tr["atr15"] * a15[bars]
        pnl, *_ = simulate_many(book.mo, book.mh, book.ml, book.mc, book.m15, book.b_close, book.b_low,
                                book.b_m0, book.b_m1, book.b_m0[j], E, E - Rr, E + tr["target_r"] * Rr, k,
                                book.ts_m[j], book.ts_mode[j])
        G[i] = pnl / Rr
        N[i] = (pnl - 2 * cost) / Rr
    return G, N


def run_universe(bars, cfg, symbols):
    c1 = cfg["lab3b.stage3.cost_per_side"]
    c2 = cfg["lab3b.stage3.cost_per_side_sensitivity"]
    rng = np.random.default_rng(cfg["lab3b.stage3.random_seed"])
    q = d5.Params5.from_cfg(cfg)
    books = {(s, d): make_book5(bars[s], s, d, cfg["lab3b.trigger5m.time_stop_sessions"], cfg["atr.length"])
             for s in symbols for d in DIRS}
    trades, draws1, draws2, sbs = [], {}, {}, []
    for setup in ("B", "C"):
        p = d3.Params.from_cfg(cfg, setup)
        for ex in EXITS:
            for (s, d), bk in books.items():
                tr, r = run_setup5(bk, p, q, ex, c1)
                keys = pool_keys5(bk, r["state"], cfg["atr.length"])
                G, N = random_benchmark5(bk, keys, tr, ex, c1, cfg["lab3b.stage3.random_draws"], rng)
                for i, t in enumerate(tr):
                    fin = np.isfinite(N[i]).any()
                    tid = len(trades)
                    N2 = 2 * N[i] - G[i] if c2 == 2 * c1 else G[i] - (G[i] - N[i]) * c2 / c1
                    t.update({"trade_id": tid, "net_r_2c": t["gross_r"] - 2 * c2 / t["risk_usd"],
                              "rand_mean_net_r": float(np.nanmean(N[i])) if fin else np.nan,
                              "rand_mean_net_r_2c": float(np.nanmean(N2)) if fin else np.nan,
                              "rand_mean_gross_r": float(np.nanmean(G[i])) if fin else np.nan,
                              "rand_mean_inv_risk": float(np.nanmean((G[i] - N[i]) / (2 * c1))) if fin else np.nan,
                              "risk_cents": 100 * t["risk_usd"],
                              "rth_minutes_held": int(np.searchsorted(bk.m_start, ns([t["exit_time"]])[0])
                                                      - np.searchsorted(bk.m_start, ns([t["entry_time"]])[0]))})
                    draws1[tid], draws2[tid] = N[i], N2
                    trades.append(t)
                if ex == "A":                       # exits A and B5 on the same (exit-A) trades
                    for t in tr:
                        row = {"setup": setup, "symbol": s, "direction": d, "signal_time": t["signal_time"]}
                        for ek in EXITS:
                            pnl, lm, ac, reason, mfe, mae, fe, xn = sim_signal(bk, t, ek)
                            R = t["risk_usd"]
                            row.update({f"{ek}_net_r": (pnl - 2 * c1) / R, f"{ek}_mfe_r": mfe / R,
                                        f"{ek}_mae_r": mae / R, f"{ek}_giveback_r": (mfe - pnl) / R,
                                        f"{ek}_exit_reason": int(reason)})
                        sbs.append(row)
    df = pd.DataFrame(trades)
    df["excess_r"] = df["net_r"] - df["rand_mean_net_r"]
    df["excess_r_2c"] = df["net_r_2c"] - df["rand_mean_net_r_2c"]
    df["entry_position_bucket"] = [bucket(x, cfg["lab3b.tags.entry_position_buckets"]) for x in df["entry_position_pct"]]
    df["h4_aligned"] = np.where(df["trend_4h"], "aligned", "not aligned")
    df["timing_group"] = np.where(df["timing_vs_15m"].str.startswith("no 15m"), "no 15m trigger", df["timing_vs_15m"])
    return df, draws1, draws2, pd.DataFrame(sbs)


def config_frames(df):
    """Six long (primary) and six short (descriptive) configurations. Pooled = union of B and C;
    the same symbol, direction and entry 5m bar counted once, as B (Q10)."""
    out = {}
    for d in DIRS:
        for ex in EXITS:
            b = df[(df.setup == "B") & (df.exit_variant == ex) & (df.direction == d)]
            c = df[(df.setup == "C") & (df.exit_variant == ex) & (df.direction == d)]
            kb = set(zip(b.symbol, b.entry_time.astype(str)))
            out[f"B {d} {ex}"] = b
            out[f"C {d} {ex}"] = c
            out[f"B+C {d} {ex}"] = pd.concat([b, c[[k not in kb for k in zip(c.symbol, c.entry_time.astype(str))]]])
    return {f"{s} {d} {ex}": out[f"{s} {d} {ex}"] for d in DIRS for s in ("B", "C", "B+C") for ex in EXITS}


def group_stats(g, col):
    res = {}
    for k, x in g.groupby(col, sort=True, dropna=False):
        res[str(k)] = {"trades": int(len(x)), "win_rate": float((x.net_r > 0).mean()), "mean_net_r": float(x.net_r.mean()),
                       "mean_net_r_2c": float(x.net_r_2c.mean()), "total_net_r": float(x.net_r.sum()),
                       "mean_excess_r": float(x.excess_r.mean())}
    return res


def summarise(frames, draws1, sess, cfg):
    w = cfg["detector.episode_sessions"]
    s3 = "lab3b.stage3."
    reps, seed = cfg[s3 + "bootstrap_reps"], cfg[s3 + "bootstrap_seed"]
    n_lab, n_ci = cfg[s3 + "min_trades_label"], cfg[s3 + "min_trades_benchmark_ci"]
    c1 = cfg[s3 + "cost_per_side"]
    z = NormalDist().inv_cdf
    zs = z(1 - cfg[s3 + "family_alpha"] / cfg["lab3b.primary.family_size"]) + z(cfg[s3 + "power"])
    zl = z(1 - cfg[s3 + "family_alpha"]) + z(cfg[s3 + "power"])
    results, pvals = {}, {}
    for key, g in frames.items():
        primary = " long " in key
        g = g.sort_values("exit_time").reset_index(drop=True)
        n = len(g)
        res = {"name": key, "primary_test": primary}
        if n == 0:
            res.update({"overall": {"trades": 0}, "random": {}, "cost_2c": {},
                        "label": "inconclusive on sample size" if primary else "descriptive only (short)"})
            results[key] = res
            if primary:
                pvals[key] = np.nan
            continue
        wins = int((g.net_r > 0).sum())
        lo, hi = stats.clopper_pearson(wins, n)
        pos, neg = g.net_r[g.net_r > 0], g.net_r[g.net_r <= 0]
        ep = assign_clusters(episode_table(assign_episodes(g.assign(support=g.trigger_level.round(6)), sess, w)), w)
        inv = 1.0 / g.risk_usd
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
              "breakeven_cost_cents_per_side": 100 * float(g.gross_r.mean() / (2 * inv.mean())),
              "median_1r_cents": float(g.risk_cents.median()),
              "median_cost_share_1r_1c": float((2 * c1 / g.risk_usd).median()),
              "exit_reasons": g.exit_reason.value_counts().to_dict(),
              "per_symbol_trades": g.symbol.value_counts().to_dict(), "per_setup_trades": g.setup.value_counts().to_dict(),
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
        c2 = {"mean_net_r": float(g.net_r_2c.mean()), "mean_net_r_ci95": stats.boot_summary(float(g.net_r_2c.mean()), bd["net2"])["ci95"],
              "random_mean_net_r": float(g.rand_mean_net_r_2c.mean()), "mean_excess_r": float(g.excess_r_2c.mean())}
        if n >= n_ci:
            ex = stats.boot_summary(rnd["mean_excess_r"], bd["excess"])
            rnd.update({"excess_ci95": ex["ci95"], "excess_p_one_sided": ex["p_one_sided"]})
            c2["excess_ci95"] = stats.boot_summary(c2["mean_excess_r"], bd["excess2"])["ci95"]
            if primary:
                pvals[key] = ex["p_one_sided"]
        elif primary:
            pvals[key] = np.nan
        M = np.vstack([draws1[i] for i in g.trade_id])
        rnd["percentile_among_random_draw_sets"] = float((np.nanmean(M, axis=0) < ov["mean_net_r"]).mean() * 100)
        res.update({"overall": ov, "random": rnd, "cost_2c": c2})
        for col in ("h4_aligned", "timing_group", "year", "symbol", "setup", "entry_position_bucket", "gap_flag",
                    "line_touches", "hour_bucket", "consolidation", "shared_close", "exit_reason"):
            res[f"by_{col}"] = group_stats(g, col)
        if not primary:
            res["label"] = "descriptive only (short)"
        elif n < n_lab:
            res["label"] = "inconclusive on sample size"
        elif ov["mean_net_r"] <= 0 or rnd["mean_excess_r"] <= 0:
            res["label"] = "no edge found on TRAIN"
        else:
            res["label"] = "exploratory lead"
        res["cost_fragile"] = bool(res["label"] == "exploratory lead" and (c2["mean_net_r"] <= 0 or c2["mean_excess_r"] <= 0))
        results[key] = res
    adj = stats.holm(pvals)          # the 6 long tests only
    for k in results:
        results[k]["random"]["holm_adjusted_p_information_only"] = (
            adj[k] if k in adj and np.isfinite(pvals.get(k, np.nan)) else None)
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


def lab3_compare(results):
    """Descriptive: Lab 3 (15m trigger) beside Lab 3b (5m trigger), same setup, direction, exit A
    and runner (Lab 3 exit B = 15m runner; Lab 3b B5 = 5m runner)."""
    l3 = pd.read_csv(ROOT / "results" / "lab3_train_summary.csv").set_index("config")
    rows = []
    for k, r in results.items():
        s, d, ex = k.split(" ")
        k3 = f"{s} {d} exit {'A' if ex == 'A' else 'B'}"
        o, rd = r["overall"], r["random"]
        rows.append({"config": k, "lab3_config": k3, "lab3b_trades": o.get("trades"), "lab3_trades": int(l3.loc[k3, "trades"]),
                     "lab3b_mean_net_r": o.get("mean_net_r"), "lab3_mean_net_r": float(l3.loc[k3, "mean_net_r"]),
                     "lab3b_excess_r": rd.get("mean_excess_r"), "lab3_excess_r": float(l3.loc[k3, "mean_excess_r"]),
                     "lab3b_label": r["label"], "lab3_label": l3.loc[k3, "label"]})
    return pd.DataFrame(rows)


def main() -> None:
    t0 = time.time()
    c3b.check_rules_hash()
    cfg = c3b.load()
    rw = "--random-walk" in sys.argv
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    if rw:
        bars = {}
        for k, sym in enumerate(cfg["symbols"]):
            prof, gap = vol_profile(load_minutes(cfg, sym), sess)
            m = simulate(sess, prof, gap, cfg["random_walk.start_price"], cfg["random_walk.substeps_per_minute"],
                         cfg["random_walk.seed"] + k)
            bars[f"RW_{sym}"] = build_all5(m, sess, cfg)
    else:
        bars = {s: build_all5(load_minutes(cfg, s), sess, cfg) for s in cfg["symbols"]}   # TRAIN only (lock)
    symbols = list(bars)
    df, draws1, draws2, sbs = run_universe(bars, cfg, symbols)
    frames = config_frames(df)
    results = summarise(frames, draws1, sess, cfg)
    out = ROOT / "results"
    n_ci = cfg["lab3b.stage3.min_trades_benchmark_ci"]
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
        (out / "lab3b_random_walk_excess.json").write_text(json.dumps(res, indent=1, default=str))
        print(json.dumps(res, indent=1, default=str))
        return
    bh, strat = buy_and_hold(bars, frames, cfg, symbols)
    df.to_csv(out / "lab3b_trades_train.csv", index=False)
    sbs.to_csv(out / "lab3b_exits_side_by_side.csv", index=False)
    cmp3 = lab3_compare(results)
    cmp3.to_csv(out / "lab3b_vs_lab3.csv", index=False)
    summary = {"note": "TRAIN only (2016-01-04 to 2020-12-04), SPY, QQQ, IWM, DIA shares. Lab 3 rules v1.2 with the "
                       "Lab 3b 5m trigger (rules v1.1). Labels: plan section 6 at 1 cent; Holm over the 6 long tests "
                       "is information; 2 cents is a sensitivity run; shorts and the 4h split are descriptive. TEST not run.",
               "plan": "results/lab3b_plan.md revision 2", "rules": "docs/rules_lab3b.md v1.1 on docs/rules_lab3.md v1.2",
               "configurations_tried": {"selection": 6, "running_total_tests": 474},
               "results": results, "buy_and_hold": bh, "strategy_vs_buy_and_hold": strat,
               "labels": {k: r["label"] for k, r in results.items()}, "runtime_s": round(time.time() - t0)}
    (out / "lab3b_train.json").write_text(json.dumps(summary, indent=1, default=str))
    rows = []
    for k, r in results.items():
        o, rd, c2 = r["overall"], r["random"], r["cost_2c"]
        rows.append({"config": k, "label": r["label"], "cost_fragile": r["cost_fragile"], "trades": o["trades"],
                     "clusters": o.get("clusters"), "win_rate": o.get("win_rate"), "win_ci": o.get("win_rate_ci95_exact"),
                     "mean_net_r": o.get("mean_net_r"), "net_ci": o.get("mean_net_r_ci95"),
                     "random_mean_r": rd.get("random_mean_net_r"), "mean_excess_r": rd.get("mean_excess_r"),
                     "excess_ci": rd.get("excess_ci95"), "p": rd.get("excess_p_one_sided"),
                     "holm_p": rd.get("holm_adjusted_p_information_only"),
                     "pctile": rd.get("percentile_among_random_draw_sets"),
                     "mean_net_r_2c": c2.get("mean_net_r"), "net_ci_2c": c2.get("mean_net_r_ci95"),
                     "mean_excess_r_2c": c2.get("mean_excess_r"), "excess_ci_2c": c2.get("excess_ci95"),
                     "pf": o.get("profit_factor"), "max_dd_r": o.get("max_drawdown_r"), "sd_r": o.get("sd_net_r"),
                     "mde_clusters_strict": o.get("mde_r_strict_clusters"), "mde_clusters_loose": o.get("mde_r_loose_clusters"),
                     "be_cost_c": o.get("breakeven_cost_cents_per_side")})
    pd.DataFrame(rows).to_csv(out / "lab3b_train_summary.csv", index=False)
    pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
    print(pd.DataFrame(rows).to_string(index=False))
    print("runtime", summary["runtime_s"], "s")


if __name__ == "__main__":
    main()
