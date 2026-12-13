"""Revised B1 V2 aggregation and charts over sealed job outputs (written before any outcome was computed).

  python report_b1v2.py summary OUTROOT     -> OUTROOT/summary.json   (no market data needed)
  python report_b1v2.py charts OUTROOT      -> OUTROOT/charts/*.png    (re-prepares 5m bars; credential-free)
Every quantity is one listed in the authorization (sections 7 and 8) or in spec.json `assessment`."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
for p in (ASPS / "source", ASPS, ASPS / "execution_foundation", ASPS / "capped_entry", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import numpy as np
import pandas as pd

SPEC = json.loads((HERE / "spec.json").read_text())
WEEK = 7 * 86400 * 10**9
STOP_EXITS = ("stop", "stop_gap", "fill_beyond_stop_unwind")


def load(root, cfg, book):
    d = Path(root) / "primary" / f"{cfg}_{book}"
    rd = lambda n: pd.read_csv(d / n, float_precision="round_trip", low_memory=False) if (d / n).exists() and (d / n).stat().st_size > 1 else pd.DataFrame()
    return {"trades": rd("trades.csv.gz"), "orders": rd("orders.csv.gz"), "cf": rd("counterfactual.csv.gz"),
            "opps": rd("b_opportunities.csv.gz"), "cross": rd("b_crossings.csv.gz"),
            "metrics": json.loads((d / "metrics.json").read_text()), "job": json.loads((d / "job.json").read_text())}


def r6(x):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 6)


def dist(s):
    s = pd.Series(s).dropna().astype(float)
    if not len(s):
        return {}
    return {"n": int(len(s)), "mean": r6(s.mean()), "median": r6(s.median()), "p10": r6(s.quantile(.1)), "p90": r6(s.quantile(.9))}


def outcome(g):
    if not len(g):
        return {"n": 0}
    return {"n": int(len(g)), "net_R": r6(g.net_R.sum()), "expectancy": r6(g.net_R.mean()), "win_rate": r6((g.net_R > 0).mean()),
            "gross_exp": r6(g.gross_R.mean())}


def week_ci(net, t, seed, n=2000):
    wk = pd.Series(net).groupby(np.asarray(t) // WEEK).sum()
    rng = np.random.default_rng(seed)
    v = wk.to_numpy()
    sims = np.array([v[rng.integers(0, len(v), len(v))].sum() for _ in range(n)])
    return [r6(np.quantile(sims, .025)), r6(np.quantile(sims, .975))]


def book_summary(x):
    tr, od, m = x["trades"], x["orders"], x["metrics"]
    s = {"trades": int(len(tr))}
    if not len(tr):
        return s
    for k in ("base", "stress"):
        mk = m[k]
        s[k] = {key: mk.get(key) for key in ("n", "win_rate", "expectancy_R", "profit_factor", "avg_win_R", "avg_loss_R",
                                              "win_loss_ratio", "longest_losing_streak", "total_R", "net_R_exact", "gross_R",
                                              "expectancy_ci95", "win_rate_ci95", "weeks", "trades_per_month")}
        s[k]["realized_dd"] = mk["realized"]
        s[k]["marked_dd"] = mk["marked_RTH_close"]
    s["expectancy"] = {"gross": r6(tr.gross_R.mean()), "base": r6(tr.base_R.mean()), "stressed": r6(tr.net_R.mean())}
    s["mfe_R"], s["mae_R"] = dist(tr.mfe_R), dist(tr.mae_R)
    s["avg_win_loss_stressed"] = {"avg_win": r6(tr.net_R[tr.net_R > 0].mean()), "avg_loss": r6(tr.net_R[tr.net_R <= 0].mean())}
    s["entry_sacrifice_usd"], s["entry_sacrifice_R"] = dist(tr.sacrifice_usd), dist(tr.sacrifice_vs_anchor_R)
    s["realized_rr"] = dist(tr.realized_rr)
    s["exits"] = tr.why.value_counts().to_dict()
    s["by_year"] = {str(k): outcome(g) for k, g in tr.groupby("year")}
    s["by_instrument"] = {k: outcome(g) for k, g in tr.groupby("instrument")}
    s["by_setup"] = {k: outcome(g) for k, g in tr.groupby("setup")}
    s["intraday_vs_overnight"] = {("overnight" if k else "intraday"): outcome(g) for k, g in tr.groupby("overnight")}
    s["overnight_gap_R_total"] = r6(tr.gap_R.sum())
    s["unique_trading_days"] = int(tr.session.nunique())
    s["trades_per_year"] = {str(k): int(v) for k, v in tr.groupby("year").size().items()}
    s["never_moved_share"] = r6((tr.mfe_R < 0.25).mean())
    s["losers_mfe_ge_0.5R_share"] = r6((tr.loc[tr.net_R <= 0, "mfe_R"] >= .5).mean()) if (tr.net_R <= 0).any() else None
    st = od[od.state.notna()] if len(od) else od
    s["order_states"] = {str(k): {str(a): int(b) for a, b in g.state.value_counts().items()} for k, g in st.groupby(st.setup.fillna("pre"))}
    rej = st[st.state == "qualification_rejected"]
    s["rejection_reasons"] = {str(k): {str(a): int(b) for a, b in g.reason.value_counts().items()} for k, g in rej.groupby("setup")}
    canc = st[st.state == "order_canceled"]
    s["cancel_reasons"] = {str(k): {str(a): int(b) for a, b in g.reason.value_counts().items()} for k, g in canc.groupby("setup")}
    return s


def gates(tr, m):
    g = SPEC["assessment"]["per_configuration_gates_portfolio_stress"]
    if not len(tr):
        return {"all_pass": False, "trades": 0}
    inst = tr.groupby("instrument").net_R.agg(["size", "mean"])
    yearly = tr.groupby("year").net_R.sum()
    res = {"min_trades": len(tr) >= g["min_trades"],
           "min_per_instrument": all(s in inst.index and inst.at[s, "size"] >= g["min_per_instrument"] for s in ("SPY", "QQQ")),
           "positive_SPY": bool("SPY" in inst.index and inst.at["SPY", "mean"] > 0),
           "positive_QQQ": bool("QQQ" in inst.index and inst.at["QQQ", "mean"] > 0),
           "positive_pooled": bool(tr.net_R.mean() > 0),
           "profit_factor": (m["stress"]["profit_factor"] or 0) >= g["min_pf"],
           "positive_years": int((yearly > 0).sum()) >= g["min_positive_years"],
           "lower_ci_positive": m["stress"]["expectancy_ci95"][0] > g["lower_week_block_ci95_expectancy_gt"]}
    res = {k: bool(v) for k, v in res.items()}
    res["all_pass"] = all(res.values())
    res["positive_years_n"] = int((yearly > 0).sum())
    return res


def incremental(A, Cc):
    ta, tc = A["trades"], Cc["trades"]
    delta = float(tc.net_R.sum() - ta.net_R.sum())
    wa = ta.net_R.groupby(ta.t // WEEK).sum()
    wc = tc.net_R.groupby(tc.t // WEEK).sum()
    diff = wc.reindex(wa.index.union(wc.index), fill_value=0.) - wa.reindex(wa.index.union(wc.index), fill_value=0.)
    rng = np.random.default_rng(SPEC["statistics"]["seed_incremental"])
    v = diff.to_numpy()
    sims = np.array([v[rng.integers(0, len(v), len(v))].sum() for _ in range(2000)])
    ci = [float(np.quantile(sims, .025)), float(np.quantile(sims, .975))]
    cls = "not_positive" if delta <= 0 else ("demonstrated" if ci[0] > 0 else "positive_not_demonstrated")
    # breakout degradation
    ca = tc[tc.setup == "A"]
    a_net, c_a_net = float(ta.net_R.sum()), float(ca.net_R.sum())
    thr = max(2.0, .25 * abs(a_net))
    material = (a_net - c_a_net > thr) or (len(ca) < .9 * len(ta))
    # displaced breakouts
    key = ["instrument", "opp", "t"]
    ka = ta.set_index(key)
    kc = ca.set_index(key)
    gone = ka.index.difference(kc.index)
    new_a = kc.index.difference(ka.index)
    co = Cc["orders"].set_index(key)
    states = {}
    for k in gone:
        st = co.loc[[k]].iloc[0]["state"] if k in co.index else "absent"
        states[st] = states.get(st, 0) + 1
    tb = tc[tc.setup == "B"]
    return {"delta_net_R": r6(delta), "delta_ci95": [r6(c) for c in ci], "weeks": int(len(v)), "class": cls,
            "A_portfolio": {"trades": int(len(ta)), "net_R": r6(a_net)},
            "C_portfolio": {"trades": int(len(tc)), "net_R": r6(tc.net_R.sum()),
                            "A_pathway": {"trades": int(len(ca)), "net_R": r6(c_a_net)},
                            "B_pathway": {"trades": int(len(tb)), "net_R": r6(tb.net_R.sum())}},
            "breakout_degradation": {"A_net_minus_C_A_net": r6(a_net - c_a_net), "threshold_R": r6(thr),
                                     "fills_ratio": r6(len(ca) / len(ta)) if len(ta) else None, "material": bool(material)},
            "displaced_breakouts": {"n": int(len(gone)), "net_R_in_A": r6(ka.loc[gone, "net_R"].sum()) if len(gone) else 0.,
                                    "wins_in_A": int((ka.loc[gone, "net_R"] > 0).sum()) if len(gone) else 0,
                                    "blocking_state_in_C": states},
            "new_breakouts_in_C": {"n": int(len(new_a)), "net_R": r6(kc.loc[new_a, "net_R"].sum()) if len(new_a) else 0.}}


def bucket(tr, col, edges=None, q=3):
    x = tr[[col, "net_R", "gross_R", "mfe_R"]].dropna()
    if not len(x):
        return {}
    if x[col].dtype == bool or x[col].dtype == object or x[col].nunique() <= 4:
        groups = x.groupby(x[col].astype(str))
    else:
        cut = pd.qcut(x[col], q, duplicates="drop") if edges is None else pd.cut(x[col], edges)
        groups = x.groupby(cut.astype(str), observed=True)
    return {str(k): {**outcome(g), "median_mfe": r6(g.mfe_R.median())} for k, g in groups}


def continuation(Bs, Bp):
    tr, od, opps, cross, cf = Bs["trades"], Bs["orders"], Bs["opps"], Bs["cross"], Bs["cf"]
    out = {"funnel": {"identified": int(len(opps)), "with_crossing": int((opps.crossings > 0).sum()),
                      "with_intent": int((opps.intents > 0).sum()), "filled_setup_book": int(tr.opp.nunique() if len(tr) else 0),
                      "filled_portfolio_book": int(len(Bp["trades"]))},
           "opportunity_end": opps.end.value_counts().to_dict(),
           "crossing_blocks": cross.blocked.fillna("decision").value_counts().to_dict() if len(cross) else {},
           "minor_breaks_suppressed": int(opps.minor_breaks_suppressed.sum()),
           "opps_with_minor_breaks": int((opps.minor_breaks_suppressed > 0).sum())}
    if not len(tr):
        return out
    for col in ("correction_weakening", "impulse_atr", "depth_atr", "retrace_frac", "correction_5m_bars", "ref_height_atr",
                "ref_age_5m_bars", "ref_candidates", "ext_to_trigger_5m_bars", "entry_from_extreme_atr",
                "entry_position_in_correction", "room_to_P0_R", "rho_atr", "support_area", "support_ema20_15m",
                "support_trendline_1h", "ema5m_stacked", "close_above_ema20_5m", "ema15m_aligned", "close15_above_ema20",
                "trigger_bullish", "trigger_close_loc", "st15_at_decision"):
        if col in tr:
            out[f"by_{col}"] = bucket(tr, col)
    out["feature_dist"] = {c: dist(tr[c]) for c in ("impulse_atr", "depth_atr", "retrace_frac", "correction_5m_bars", "ref_height_atr",
                                                     "entry_position_in_correction", "room_to_P0_R", "rho_atr") if c in tr}
    stopped = tr[tr.why.isin(STOP_EXITS)]
    end = opps.set_index(["instrument", "opp"]).end
    later = od[od.state == "opportunity_already_filled"].groupby(["instrument", "opp"]).t.max() if len(od) else pd.Series(dtype=float)
    prem = []
    for r in stopped.itertuples():
        k = (r.instrument, r.opp)
        prem.append({"thesis_completed": end.get(k) == "completed",
                     "rebreak_after_exit": bool(k in later.index and later[k] > r.exit_t)})
    pm = pd.DataFrame(prem)
    out["premature"] = {"stopped": int(len(stopped)),
                        "stopped_then_P0_exceeded_in_lifecycle": int(pm.thesis_completed.sum()) if len(pm) else 0,
                        "stopped_then_reference_rebroken": int(pm.rebreak_after_exit.sum()) if len(pm) else 0}
    out["never_moved"] = {"n": int((tr.mfe_R < .25).sum()), "share": r6((tr.mfe_R < .25).mean())}
    out["stop_distance_atr"] = dist(tr.rho_atr)
    out["obstacle_P0"] = {"room_to_P0_R": dist(tr.room_to_P0_R),
                          "target_exits": int(tr.why.str.startswith("target").sum())}
    if len(cf):
        c = cf[cf.setup == "B"].dropna(subset=["cf_R"])
        out["missed_rejected"] = {str(k): {"n": int(len(g)), "cf_win_rate": r6((g.cf_net_R > 0).mean()),
                                           "cf_expectancy": r6(g.cf_net_R.mean())}
                                  for k, g in c.groupby(c.state + "|" + c.reason.fillna(""))}
    return out


def summary(root):
    root = Path(root)
    X = {(c, b): load(root, c, b) for c in "ABC" for b in ("setup", "portfolio")}
    res = {"jobs": {f"{c}_{b}": {"head": x["job"]["head"], "intents": x["job"]["intents"], "trades": x["job"]["trades"],
                                 "integrity": x["job"]["integrity"]} for (c, b), x in X.items()}}
    res["books"] = {f"{c}_{b}": book_summary(x) for (c, b), x in X.items()}
    res["gates_portfolio_stress"] = {c: gates(X[(c, "portfolio")]["trades"], X[(c, "portfolio")]["metrics"]) for c in "ABC"}
    res["gates_setup_stress_reported"] = {c: gates(X[(c, "setup")]["trades"], X[(c, "setup")]["metrics"]) for c in "ABC"}
    res["incremental_portfolio"] = incremental(X[("A", "portfolio")], X[("C", "portfolio")])
    res["incremental_setup_book_reported"] = incremental(X[("A", "setup")], X[("C", "setup")])
    res["continuation"] = continuation(X[("B", "setup")], X[("B", "portfolio")])
    (root / "summary.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    return res


# ===================================================================== charts
def charts(root):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import b1v2 as B
    root = Path(root)
    out = root / "charts"
    out.mkdir(exist_ok=True)
    X = {(c, b): load(root, c, b) for c in "ABC" for b in ("setup", "portfolio")}
    # equity curves (stressed net R, realized at exit)
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5), sharey=False)
    for ax, book in zip(axes, ("setup", "portfolio")):
        for c, col in zip("ABC", ("#1f77b4", "#d62728", "#2ca02c")):
            tr = X[(c, book)]["trades"]
            if len(tr):
                s = tr.sort_values("exit_t")
                ax.plot(pd.to_datetime(s.exit_t, utc=True), s.net_R.cumsum(), label=f"{c} ({len(tr)})", color=col)
        ax.axhline(0, color="#888", lw=.8)
        ax.set_title(f"{book} book: cumulative stressed net R")
        ax.legend()
    fig.tight_layout()
    fig.savefig(out / "equity.png", dpi=110)
    plt.close(fig)
    R, R3, P, FIVE, reserved = B.prepare(B.HERE.parent / "dev")
    tb = X[("B", "setup")]["trades"]
    ta = X[("A", "setup")]["trades"]
    cats = {}
    if len(tb):
        cats["B_target"] = tb[tb.why.str.startswith("target")]
        cats["B_stopped"] = tb[tb.why.isin(STOP_EXITS)]
        cats["B_never_moved"] = tb[tb.mfe_R < .25]
        cats["B_time_or_ema_exit"] = tb[tb.why.isin(["ema_open", "scheduled_open"])]
    if len(ta):
        cats["A_breakout"] = ta
    ka, kc = X[("A", "portfolio")]["trades"], X[("C", "portfolio")]["trades"]
    if len(ka) and len(kc):
        key = ["instrument", "opp", "t"]
        gone = ka.set_index(key).index.difference(kc[kc.setup == "A"].set_index(key).index)
        cats["A_displaced_in_C"] = ka.set_index(key).loc[gone].reset_index()
    index = []
    for name, g in cats.items():
        g = g.sort_values("t")
        pick = g.iloc[np.unique(np.linspace(0, len(g) - 1, min(6, len(g))).astype(int))] if len(g) else g
        for r in pick.itertuples():
            f = FIVE[r.instrument]
            e5 = int(np.searchsorted(f["end5"], r.fill_ns, "left"))
            x5 = int(np.searchsorted(f["end5"], r.exit_t, "left"))
            lo = max(0, (int(B.p_bar_of(f, B.arrays15(P[r.instrument][0], P[r.instrument][3]), int(r.i0), r.P0)[0]) - 12)
                     if r.setup == "B" else e5 - 60)
            hi = min(len(f["end5"]) - 1, x5 + 12)
            idx = np.arange(lo, hi + 1)
            fig, ax = plt.subplots(figsize=(12, 5))
            for k, i in enumerate(idx):
                col = "#2ca02c" if f["C5"][i] >= f["O5"][i] else "#d62728"
                ax.vlines(k, f["L5"][i], f["H5"][i], color=col, lw=.8)
                ax.vlines(k, min(f["O5"][i], f["C5"][i]), max(f["O5"][i], f["C5"][i]), color=col, lw=3)
            lines = {"stop": (r.stop, "#d62728"), "target": (r.target, "#2ca02c"), "fill": (r.fill, "#000")}
            if r.setup == "B":
                lines.update({"P0 (prev impulse high)": (r.P0, "#9467bd"), "T (5m reference)": (r.T, "#ff7f0e"),
                              "correction extreme": (r.I, "#8c564b")})
            for lab, (y, c) in lines.items():
                ax.axhline(y, color=c, lw=.9, ls="--", label=f"{lab} {y:.2f}")
            ax.axvline(e5 - lo, color="#000", lw=.6)
            ax.axvline(x5 - lo, color="#555", lw=.6, ls=":")
            et = pd.Timestamp(r.t, tz="UTC").tz_convert("America/New_York")
            ax.set_title(f"{name}: {r.instrument} {r.opp} decision {et:%Y-%m-%d %H:%M} ET  exit {r.why}  net {r.net_R:+.2f}R")
            ax.legend(fontsize=7, loc="upper left")
            ax.set_xlabel("5m bars (solid line: entry bar, dotted: exit bar)")
            fn = f"{name}_{r.instrument}_{et:%Y%m%d_%H%M}.png"
            fig.tight_layout()
            fig.savefig(out / fn, dpi=90)
            plt.close(fig)
            index.append({"category": name, "file": fn, "instrument": r.instrument, "opp": r.opp, "t": int(r.t),
                          "why": r.why, "net_R": r6(r.net_R)})
    pd.DataFrame(index).to_csv(out / "index.csv", index=False)
    return len(index)


if __name__ == "__main__":
    if sys.argv[1] == "summary":
        summary(sys.argv[2])
        print("summary written")
    elif sys.argv[1] == "charts":
        print("charts:", charts(sys.argv[2]))
