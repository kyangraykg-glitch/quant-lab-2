"""Diagnostic analysis of ONE saved revised-breakout run (rev. 4 authorization, sections 7-11).

Reads only the saved ledgers of the run directory (written by run_rb.py) and the frozen capped benchmark evidence
(read-only; never rerun). Writes <run>/analysis.json and <run>/HISTORICAL_REPORT.md, then refreshes <run>/SHA256SUMS.
No strategy rule is executed here, no parameter is varied, and no new regime definition is created: every
breakdown uses fields recorded at decision time by the frozen code, with bins fixed in this file before the run.

Usage: analyze_hist.py RUN_DIR"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
BENCH_DIR = HERE.parent / "capped_entry/evidence/run"
BENCH_COMMIT = "5894182"
PRIMARY = ("SPY", "QQQ")
RR_BINS = [-np.inf, 0.75, 1.0, 1.25, np.inf]                   # fixed before the run
STOP_ATR_BINS = [0, 0.5, 1.0, 2.0, 3.0, np.inf]                # fixed before the run
HALF_SPLIT_YEAR = 2019                                          # 2016-2018 vs 2019-2021
CRITERIA = {"min_portfolio_fills": 150, "min_fills_per_primary": 30, "min_pf": 1.20, "max_dd_R": 15.0,
            "min_profitable_years": 4}


def spec():
    return json.loads((HERE / "spec.json").read_text())


def rd(run, name):
    p = Path(run) / f"{name}.csv.gz"
    return pd.read_csv(p, low_memory=False) if p.exists() and p.stat().st_size > 30 else pd.DataFrame()


def week_ci(x, t, reps, seed):
    if len(x) < 2:
        return None
    wk = pd.to_datetime(pd.Series(t), utc=True).dt.strftime("%G-%V").to_numpy()
    groups = [x[wk == w] for w in pd.unique(wk)]
    rng = np.random.default_rng(seed)
    m = [np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]).mean() for _ in range(reps)]
    return [float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))]


def _dd(x):
    if not len(x):
        return 0.0
    c = np.cumsum(x)
    return float(np.max(np.maximum.accumulate(np.r_[0.0, c])[1:] - c))


def _streak(x):
    b = c = 0
    for v in x:
        c = c + 1 if v <= 0 else 0
        b = max(b, c)
    return int(b)


def perf(df, net="net_R_stress", base="net_R_base", gross="gross_R", t="fill_ns", order="exit_ns", why="why",
         hold="hold_min", exposure="net_exposure_R", small=30):
    """Performance of one set of trades in planned R. Columns that a source lacks are reported as None."""
    if df is None or not len(df):
        return {"n": 0}
    df = df.sort_values(order) if order in df else df
    x = df[net].to_numpy(float)
    sp = spec()["reporting"]
    w, l = x[x > 0], x[x <= 0]
    g = lambda c: df[c] if c in df else None
    out = {"n": int(len(x)), "small_sample": bool(len(x) < small), "win_rate": float((x > 0).mean()),
           "gross_expectancy_R": float(g(gross).mean()) if g(gross) is not None else None,
           "net_expectancy_stress_R": float(x.mean()),
           "net_expectancy_base_R": float(g(base).mean()) if g(base) is not None else None,
           "profit_factor_stress": float(w.sum() / -l.sum()) if l.sum() < 0 else None,
           "total_net_R_stress": float(x.sum()),
           "total_net_R_base": float(g(base).sum()) if g(base) is not None else None,
           "avg_win_R": float(w.mean()) if len(w) else None, "avg_loss_R": float(l.mean()) if len(l) else None,
           "realized_drawdown_R": _dd(x), "max_consecutive_losses": _streak(x),
           "week_block_ci95_expectancy": week_ci(x, df[t].to_numpy(), sp["bootstrap_reps"], sp["seed"]),
           "max_entry_risk_normalized_mean": float(g(exposure).mean()) if g(exposure) is not None else None,
           "max_entry_risk_normalized_total": float(g(exposure).sum()) if g(exposure) is not None else None,
           "hold_min_median": float(g(hold).median()) if g(hold) is not None else None,
           "exit_reasons": g(why).value_counts().to_dict() if g(why) is not None else None}
    for c in ("mfe_R_lo", "mfe_R_hi", "mae_R_lo", "mae_R_hi"):
        if c in df:
            out[f"{c}_median"] = float(df[c].median())
    return out


def by(df, col, **kw):
    if df is None or not len(df) or col not in df:
        return {}
    k = df[col].astype(str)
    return {v: perf(df[k == v], **kw) for v in sorted(k.unique())}


def years(df, net="net_R_stress", t="fill_ns"):
    if df is None or not len(df):
        return {}
    y = pd.to_datetime(df[t], utc=True).dt.year
    return {int(k): {"n": int(len(g)), "total_R": float(g[net].sum()), "expectancy_R": float(g[net].mean())}
            for k, g in df.groupby(y)}


def prep(tr):
    if not len(tr):
        return tr
    tr = tr.copy()
    tr["year"] = pd.to_datetime(tr["fill_ns"], utc=True).dt.year
    tr["half"] = np.where(tr["year"] < HALF_SPLIT_YEAR, "2016-2018", "2019-2021")
    tr["direction"] = tr["d"].map({1: "long", -1: "short"})
    tr["rebreak"] = np.where(tr["predecessor"].notna(), "subsequent_breakout", "initial_breakout")
    tr["actual_RR_bin"] = pd.cut(tr["actual_RR"], RR_BINS).astype(str)
    tr["stop_dist_atr"] = (tr["plan_close"] - tr["stop"]) / tr["plan_atr"]
    tr["stop_dist_atr_bin"] = pd.cut(tr["stop_dist_atr"], STOP_ATR_BINS).astype(str)
    tr["stop_kind"] = tr["plan_stop_source"].astype(str) + "|" + tr["plan_stop_rule"].astype(str)
    tr["latest_failed_after_break"] = tr["plan_stop_latest_failed_after_break"].astype(str)
    tr["entry_extension_R"] = (tr["fill"] - tr["plan_close"]) / tr["planned_risk"]
    tr["bars_recognition_to_confirmation"] = tr["q"] - tr["k"]
    return tr


def funnel(opps, dec, cobs):
    cat = dec["category"] if len(dec) else pd.Series(dtype=str)
    st = dec["state"] if len(dec) else pd.Series(dtype=str)
    act = opps[opps["status"] == "active"] if len(opps) else opps
    decided = dec[~cat.isin(["recognition", "lifecycle_end", "lineage_closed"])] if len(dec) else dec
    qualified = decided[decided["category"].isin(["filled", "cancellation", "position_block", "capacity_block",
                                                  "submission_spacing", "no_horizon"])] if len(decided) else decided
    rej = decided[decided["category"].isin(["gate", "temporary_rejection"])] if len(decided) else decided
    rho = decided.get("plan_rho") if len(decided) else None
    out = {"opportunities_recognised": int(len(opps)),
           "opportunity_status": opps["status"].value_counts().to_dict() if len(opps) else {},
           "active_lineages": int(len(act)),
           "lifecycle_ends": act["end"].value_counts().to_dict() if len(act) else {},
           "lineages_with_decision_rows": int(decided["lineage"].nunique()) if len(decided) else 0,
           "decision_rows": int(len(decided)), "qualified_decisions": int(len(qualified)),
           "submitted_orders": int(decided["attempt"].notna().sum()) if "attempt" in decided else 0,
           "cancelled_orders": int((cat == "cancellation").sum()), "filled": int((cat == "filled").sum()),
           "capacity_blocks": int((cat == "capacity_block").sum()),
           "equivalent_position_blocks": int((cat == "position_block").sum()),
           "submission_spacing_blocks": int((cat == "submission_spacing").sum()),
           "rejections_by_reason": rej["state"].value_counts().to_dict() if len(rej) else {},
           "masked_or_unavailable_horizon": rej[rej["state"].isin(["horizon_unavailable", "masked_session"])]["state"]
           .value_counts().to_dict() if len(rej) else {},
           "horizon_issue_detail": decided["plan_horizon_issue"].value_counts().to_dict()
           if "plan_horizon_issue" in decided else {},
           "economics_cost_gt_0p10R": int((st == "economics_cost_gt_0p10R").sum()),
           "implied_min_planned_risk_usd": spec()["plan"]["est_cost_per_share"] / spec()["plan"]["max_est_cost_R"]
           if "plan" in spec() and "est_cost_per_share" in spec()["plan"] else 0.80,
           "decisions_with_planned_risk_below_0p80": int((pd.to_numeric(rho, errors="coerce") < 0.80).sum())
           if rho is not None else 0,
           "structural_obstacle_rejections": int((st == "significant_obstacle_inside_1R").sum()),
           "missing_or_invalid_stop": int((st == "stop_unassessable").sum()),
           "retest_transitions": int((act["end"] == "retest_transition").sum()) if len(act) else 0}
    if len(cobs):
        f = cobs[cobs["first"].astype(bool)]
        out["retest_candles_first"] = int(len(f))
        out["retest_candles_closing_beyond_breakout_extreme"] = int(f["closes_beyond_T"].astype(bool).sum())
    out["note"] = "an unexecuted opportunity is never labelled a missed winner: no counterfactual is computed"
    return out


def entry_timing(tr):
    if not len(tr):
        return {}
    rec_to_fill = (tr["fill_ns"] - tr["t_recognized"]) / 6e10 if "t_recognized" in tr else None
    q = lambda s: {str(p): float(s.quantile(p)) for p in (0.1, 0.25, 0.5, 0.75, 0.9)}
    return {"bars_recognition_to_confirmation": q(tr["bars_recognition_to_confirmation"]),
            "minutes_recognition_to_fill": q(rec_to_fill) if rec_to_fill is not None else None,
            "attempt_distribution": tr["attempt"].value_counts().sort_index().to_dict(),
            "entry_extension_R": q(tr["entry_extension_R"]),
            "actual_RR_below_1_share": float(tr["actual_RR_below_1"].astype(bool).mean()),
            "would_fail_former_cap_share": float((~tr["would_fill_under_former_c1"].astype(bool)).mean())}


def stop_quality(tr):
    if not len(tr):
        return {}
    q = lambda s: {str(p): float(s.quantile(p)) for p in (0.1, 0.5, 0.9)}
    out = {"stop_distance_usd": q(tr["planned_risk"]), "stop_distance_atr": q(tr["stop_dist_atr"]),
           "stop_kind": by(tr, "stop_kind"), "latest_failed_after_break": by(tr, "latest_failed_after_break"),
           "stop_distance_atr_bins": by(tr, "stop_dist_atr_bin"),
           "stop_outcomes": {w: int((tr["why"] == w).sum()) for w in ("stop", "stop_gap", "fill_beyond_stop_unwind")},
           "adverse_gap_net_R_sum": float(tr.loc[tr["why"] == "stop_gap", "net_R_stress"].sum())}
    for f in ("plan_flag_natural_gt_1atr", "plan_flag_floor", "plan_flag_cap"):
        if f in tr:
            out[f] = by(tr, f)
    return out


def management(tr, fx):
    out = {}
    if len(tr):
        lose = tr[tr["net_R_stress"] <= 0]
        out.update({"exit_reasons": tr["why"].value_counts().to_dict(),
                    "protected_1h_invalidation_exits": int((tr["why"] == "protected_1h_invalidation").sum()),
                    "deadline_exits": int((tr["why"] == "deadline").sum()),
                    "target_attainment_share": float(tr["why"].isin(["target", "target_gap_capped"]).mean()),
                    "giveback_mfe_lo_ge_0p5R_not_target": int(((tr["mfe_R_lo"] >= 0.5) &
                                                              ~tr["why"].isin(["target", "target_gap_capped"])).sum()),
                    "losing_trades_mfe_lo_quantiles": {str(p): float(lose["mfe_R_lo"].quantile(p))
                                                       for p in (0.5, 0.75, 0.9)} if len(lose) else None,
                    "deterioration_observed_trades": int((tr["deterioration_events"].astype(str).str.len() > 2).sum())})
    if len(fx):
        out["comparison_2_benchmark_management_identical_fills"] = perf(
            fx, net="benchmark_net_R", base="benchmark_net_R_base", gross="benchmark_gross_R", order="fill_ns",
            why="benchmark_why", hold="benchmark_hold_min", exposure="benchmark_net_exposure_R")
        out["comparison_3_structural_management_identical_fills"] = perf(
            fx, net="structural_net_R", base="structural_net_R_base", gross="structural_gross_R", order="fill_ns",
            why="structural_why", hold="structural_hold_min", exposure="structural_net_exposure_R")
    return out


def rebreak(opps, tr):
    act = opps[opps["status"] == "active"] if len(opps) else opps
    sub = act[act["predecessor"].notna()] if len(act) else act
    filled = set(tr["lineage"]) if len(tr) else set()
    out = {"new_breakouts_after_prior_lineage": int(len(sub)),
           "by_prior_end": sub["predecessor_end"].value_counts().to_dict() if len(sub) else {},
           "after_prior_filled_lineage": int(sub["predecessor"].isin(filled).sum()) if len(sub) else 0}
    if len(tr):
        out["by_attempt"] = by(tr, "attempt")
        out["by_rebreak_status"] = by(tr, "rebreak")
        pf = tr[tr["predecessor"].isin(filled)]
        out["fills_after_prior_position_closure"] = perf(pf)
    return out


def book_analysis(run, name, opps, cobs, fx=None):
    tr = prep(rd(run, f"trades_{name}"))
    dec = rd(run, f"decisions_{name}")
    ctx = ["diag6_st1h_with", "diag6_al1h_with", "diag6_broad1h_with", "diag6_broad4h_with"]
    return {"funnel": funnel(opps, dec, cobs), "performance": perf(tr),
            "by_instrument": by(tr, "sym"), "by_direction": by(tr, "direction"), "by_horizon": by(tr, "horizon"),
            "by_year": by(tr, "year"), "by_half": by(tr, "half"),
            "by_context": {c: by(tr, c) for c in ctx if c in tr},
            "by_grade_diagnostic_only": by(tr, "plan_apv1_grade"), "by_stop_source": by(tr, "stop_kind"),
            "by_attempt": by(tr, "attempt"), "by_initial_vs_subsequent": by(tr, "rebreak"),
            "by_actual_RR": by(tr, "actual_RR_bin"), "entry_timing": entry_timing(tr),
            "stop_quality": stop_quality(tr), "management": management(tr, fx if fx is not None else pd.DataFrame()),
            "rebreak_churn": rebreak(opps, tr), "_trades": tr}


def benchmark_comparison(books):
    """Comparison 1: frozen capped benchmark (saved trades, never rerun), immediate-breakout subgroup."""
    from run_rb import load_benchmark
    sb = spec()["benchmark"]
    load_benchmark(HERE / sb["results_path"], sb["sha256"], sb["required_keys"])
    out = {"source_commit": BENCH_COMMIT, "files": {}}
    for kind in ("portfolio", "setup"):
        p = BENCH_DIR / f"capped_entry_025R_{kind}_trades.csv.gz"
        out["files"][p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
        b = pd.read_csv(p, float_precision="round_trip")
        b["net_R_stress"] = b["R"] - 0.04 / b["risk"]
        b["net_R_base"] = b["R"] - 0.02 / b["risk"]
        b["gross_R"] = b["R"]
        b["exit_ns"] = pd.to_datetime(b["exit_t"], utc=True).astype("int64") if b["exit_t"].dtype == object else b["exit_t"]
        imm = b[(b["fam"] == "A") & (b["setup_note"] == "immediate")]
        out[f"benchmark_{kind}_all"] = perf(b, exposure="-", hold="-")
        out[f"benchmark_{kind}_immediate_breakout"] = perf(imm, exposure="-", hold="-")
        out[f"benchmark_{kind}_immediate_by_instrument"] = by(imm.assign(sym=imm["instrument"]), "sym",
                                                             exposure="-", hold="-")
        out[f"benchmark_{kind}_composition"] = b.groupby(["fam", "setup_note"]).size().rename("n").reset_index() \
            .assign(key=lambda z: z["fam"] + "|" + z["setup_note"]).set_index("key")["n"].to_dict()
    for name in ("portfolio", "setup_swing", "setup_intraday"):
        tr = books[name]["_trades"]
        if len(tr):
            m = tr[tr["sym"].isin(PRIMARY) & (tr["d"] == 1)]
            out[f"revised_{name}_matched_SPY_QQQ_long"] = perf(m)
            out[f"revised_{name}_matched_by_instrument"] = by(m, "sym")
            if name == "portfolio":
                out["revised_portfolio_matched_SPY_QQQ_long_swing"] = perf(m[m["horizon"] == "swing"])
    out["disclosures"] = [
        "The frozen benchmark is long-only on SPY and QQQ, swing mode (3-session horizon for every trade), with "
        "al15 EMA-exit management and a single plan (model.price_plan); revised books trade both directions, "
        "three instruments, horizon-specific deadlines and structural management.",
        "The benchmark's family A mixes immediate breakouts and retests and family B holds area setups; only "
        "fam A / setup_note 'immediate' is used as the immediate-breakout subgroup.",
        "Benchmark net R is recomputed from its saved gross R as R - cost/risk (stress $0.04, base $0.02), the "
        "convention of capped_entry/run_capped.py; its recorded metrics are in results.json and are not altered.",
        "Different recognition, stops, caps and capacity mean the samples differ in composition; no fill is "
        "paired between the benchmark and the revised strategy and no rule-level causality is implied."]
    return out


def criteria(pf_book, pf_equity):
    tr = pf_book["_trades"]
    p = pf_book["performance"]
    c = {}
    n_sym = tr["sym"].value_counts().to_dict() if len(tr) else {}
    c["portfolio_fills_ge_150"] = {"value": p.get("n", 0), "pass": p.get("n", 0) >= CRITERIA["min_portfolio_fills"]}
    for s in PRIMARY:
        c[f"{s}_fills_ge_30"] = {"value": int(n_sym.get(s, 0)), "pass": n_sym.get(s, 0) >= CRITERIA["min_fills_per_primary"]}
    e = p.get("net_expectancy_stress_R")
    c["positive_stressed_expectancy"] = {"value": e, "pass": e is not None and e > 0}
    ci = p.get("week_block_ci95_expectancy")
    c["ci95_lower_bound_above_zero"] = {"value": ci, "pass": bool(ci and ci[0] > 0)}
    pfv = p.get("profit_factor_stress")
    c["profit_factor_ge_1p20"] = {"value": pfv, "pass": pfv is not None and pfv >= CRITERIA["min_pf"]}
    dd_r = p.get("realized_drawdown_R", 0.0)
    dd_c = pf_equity["planned_R"]["chrono_minute_close_drawdown"]
    c["drawdown_le_15R"] = {"value": {"realized": dd_r, "chronological_minute_close": dd_c},
                            "pass": max(dd_r, dd_c) <= CRITERIA["max_dd_R"]}
    yr = years(tr)
    pos = sum(v["total_R"] > 0 for v in yr.values())
    c["profitable_years_ge_4_of_6"] = {"value": f"{pos}/6", "by_year": yr, "pass": pos >= CRITERIA["min_profitable_years"]}
    for s in PRIMARY:
        t = tr[tr["sym"] == s] if len(tr) else tr
        v = float(t["net_R_stress"].sum()) if len(t) else 0.0
        c[f"{s}_positive_individually"] = {"value": v, "pass": v > 0}
    c["all_pass"] = all(v["pass"] for v in c.values())
    c["objectives_reference"] = {"win_rate": p.get("win_rate"), "profit_factor": pfv, "net_expectancy": e,
                                 "targets": "65-75%+ win rate, PF 1.75-2.0+, +0.30R, DD < 15R (not optimised for)"}
    return c


def main(argv=None):
    run = Path((argv or sys.argv[1:])[0])
    s = json.loads((run / "summary.json").read_text())
    opps, cobs = rd(run, "opportunities"), rd(run, "c_retest_observations")
    books = {}
    for name in s["books"]:
        fx = rd(run, f"same_entry_comparison_{name}") if name.startswith("setup_") else None
        books[name] = book_analysis(run, name, opps, cobs, fx)
    res = {"source": s["source"], "spec_sha256": s["spec_sha256"],
           "books": {k: {kk: vv for kk, vv in v.items() if kk != "_trades"} for k, v in books.items()},
           "equity": {k: s["books"][k]["equity"] for k in s["books"]},
           "exposure": {k: s["books"][k]["exposure"] for k in s["books"]},
           "paired_management": s["same_entry_comparison"],
           "comparison_1_frozen_benchmark": benchmark_comparison(books),
           "portfolio_management_comparison": {
               "structural": books["portfolio"]["performance"],
               "benchmark_management": books.get("portfolio_benchmark_management", {}).get("performance"),
               "note": "different holding periods change later available capacity: fills are not identical"},
           "criteria": criteria(books["portfolio"], s["books"]["portfolio"]["equity"]),
           "ad_observations": int(len(rd(run, "ad_observations")))}
    (run / "analysis.json").write_text(json.dumps(res, indent=1, default=str))
    (run / "HISTORICAL_REPORT.md").write_text(render(res))
    sums = [f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(run).as_posix()}"
            for f in sorted(run.rglob("*")) if f.is_file() and f.name != "SHA256SUMS"]
    (run / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    return 0


def _row(name, p):
    if not p or not p.get("n"):
        return f"| {name} | 0 | | | | | | | | |"
    f = lambda v, d=3: "" if v is None else (f"{v:.{d}f}" if isinstance(v, float) else str(v))
    ci = p.get("week_block_ci95_expectancy")
    return (f"| {name} | {p['n']} | {f(p['win_rate'])} | {f(p.get('gross_expectancy_R'))} | "
            f"{f(p['net_expectancy_stress_R'])} | {f(p.get('net_expectancy_base_R'))} | {f(p.get('profit_factor_stress'))} | "
            f"{f(p['total_net_R_stress'], 1)} | {f(p['realized_drawdown_R'], 1)} | "
            f"{'' if not ci else f'[{ci[0]:.3f}, {ci[1]:.3f}]'} |")


def table(title, items):
    L = [f"### {title}", "", "| Group | n | Win | Gross E | Net E (stress) | Net E (base) | PF | Total R | Real. DD | "
         "Week-block 95% CI |", "|---|---|---|---|---|---|---|---|---|---|"]
    L += [_row(k, v) for k, v in items.items()]
    return L + [""]


def render(r):
    L = [f"# Revised breakout — historical evaluation report ({r['source']})", "",
         "Generated by `analyze_hist.py` from the saved ledgers of this run. Every figure is in planned R after "
         "costs unless stated; stressed costs are primary. Setup-book observations overlap in time and are not "
         "independent; intervals use week blocks. Groups below 30 trades are flagged small. Breakdowns are "
         "diagnostic; no rule was changed after the results.", ""]
    L += ["## Credibility criteria (portfolio)", "", "| Criterion | Value | Pass |", "|---|---|---|"]
    for k, v in r["criteria"].items():
        if isinstance(v, dict) and "pass" in v:
            L.append(f"| {k} | {v['value']} | {'yes' if v['pass'] else 'NO'} |")
    L += ["", f"All criteria pass: **{r['criteria']['all_pass']}**", ""]
    L += ["## Performance by book", ""] + table("Books", {k: v["performance"] for k, v in r["books"].items()})
    for k in r["books"]:
        L += [f"Equity ({k}): {json.dumps(r['equity'][k])}", "", f"Exposure ({k}): {json.dumps(r['exposure'][k])}", ""]
    for k, b in r["books"].items():
        L += [f"## {k}", "", f"Funnel: `{json.dumps(b['funnel'], default=str)}`", ""]
        for dim in ("by_instrument", "by_direction", "by_horizon", "by_year", "by_half", "by_stop_source",
                    "by_attempt", "by_initial_vs_subsequent", "by_actual_RR", "by_grade_diagnostic_only"):
            if b[dim]:
                L += table(dim, b[dim])
        for c, d in b["by_context"].items():
            L += table(f"context {c}", d)
        for sec in ("entry_timing", "stop_quality", "management", "rebreak_churn"):
            L += [f"### {sec}", "", "```", json.dumps(b[sec], indent=1, default=str)[:20000], "```", ""]
    L += ["## Comparison 1 — frozen capped benchmark (saved records, not rerun)", "", "```",
          json.dumps(r["comparison_1_frozen_benchmark"], indent=1, default=str), "```", "",
          "## Comparisons 2 and 3 — identical setup-book fills, paired management differences", "", "```",
          json.dumps(r["paired_management"], indent=1, default=str), "```", "",
          "## Portfolio under each management (fills NOT identical: capacity interactions differ)", "", "```",
          json.dumps(r["portfolio_management_comparison"], indent=1, default=str), "```", ""]
    return "\n".join(L)


if __name__ == "__main__":
    sys.exit(main())
