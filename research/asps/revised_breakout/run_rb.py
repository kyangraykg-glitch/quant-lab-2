"""Runner for the revised breakout (amendment §10). Historical execution is NOT authorized.

Modes
  --synthetic OUT        builds synthetic contexts (synthetic.py; no market data) and runs the complete
                         pipeline: this is how the runner and its reporting are verified.
  --historical OUT       builds the development-data contexts. Refused unless spec.json is re-frozen with
                         historical_testing_authorized = true AND --authorized-by is given.

Pipeline (run_pipeline): recognition; setup books (intraday, swing; every lineage, no capacity); the
capacity-aware portfolio; opportunity / decision / rejection / order / cancellation / trade ledgers;
C retest observations; A/D observations (observation-only recogniser); the unchanged capped benchmark from
its frozen saved evidence (included verbatim with its sha256, never recomputed); identical-fill benchmark-
vs structural-management comparisons on the fixed-entry setup books (kept apart from the portfolio);
machine-readable summary.json and a human-readable REPORT.md. main() returns 0 on success."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SYMS = ("SPY", "QQQ", "IWM")
BENCH_DIR = HERE.parent / "capped_entry/evidence/run"
BENCH_KEYS = ("capped_entry_025R_setup", "capped_entry_025R_portfolio", "control_setup", "control_portfolio")


class NotAuthorized(SystemExit):
    pass


def spec():
    return json.loads((HERE / "spec.json").read_text())


def guard_historical(authorized_by):
    if not spec().get("historical_testing_authorized") or not authorized_by:
        raise NotAuthorized("Historical testing is not authorized (spec.json and --authorized-by required).")


# ===================================================================== statistics
def _dd(x):
    cum = np.cumsum(x)
    peak = np.maximum.accumulate(np.r_[0.0, cum])[1:]
    return float(np.max(peak - cum)) if len(x) else 0.0


def _marked_dd(x, mae_hi):
    """Equity in exit order with each trade's conservative worst adverse excursion (upper MAE bound, planned R)
    applied before its exit. Overlapping trades are not netted: an approximation, stated as such."""
    eq, peak, dd = 0.0, 0.0, 0.0
    for r, m in zip(x, mae_hi):
        dd = max(dd, peak - (eq - m))
        eq += r
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
    return float(dd)


def _streak(x):
    best = cur = 0
    for v in x:
        cur = cur + 1 if v <= 0 else 0
        best = max(best, cur)
    return int(best)


def week_block_ci(df, key, reps, seed, alpha=0.05):
    if df.empty:
        return None
    wk = pd.to_datetime(df["fill_ns"], utc=True).dt.strftime("%G-%V")
    groups = [g[key].to_numpy() for _, g in df.groupby(wk)]
    rng = np.random.default_rng(seed)
    means = []
    for _ in range(reps):
        pick = rng.integers(0, len(groups), len(groups))
        v = np.concatenate([groups[i] for i in pick])
        means.append(v.mean())
    return [float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))]


def stats(df, key="net_R_stress"):
    if df is None or df.empty:
        return {"n": 0}
    df = df.sort_values("exit_ns")
    x = df[key].to_numpy(float)
    win, loss = x[x > 0], x[x <= 0]
    sp = spec()["reporting"]
    rho = df["planned_risk"].to_numpy(float)
    mkt_exit = ~df["why"].isin(["target", "target_gap_capped"]).to_numpy()
    out = {"n": int(len(x)), "win_rate": float((x > 0).mean()), "gross_expectancy_R": float(df["gross_R"].mean()),
           "net_expectancy_R": float(x.mean()), "net_expectancy_base_R": float(df["net_R_base"].mean()),
           "profit_factor": float(win.sum() / -loss.sum()) if loss.sum() < 0 else None,
           "avg_win_R": float(win.mean()) if len(win) else None, "avg_loss_R": float(loss.mean()) if len(loss) else None,
           "total_R": float(x.sum()), "realized_drawdown_R": _dd(x),
           "marked_drawdown_R": _marked_dd(x, df["mae_R_hi"].to_numpy(float)), "max_losing_streak": _streak(x),
           "hold_min_mean": float(df["hold_min"].mean()), "hold_min_median": float(df["hold_min"].median()),
           "cost_commission_R_mean": float((0.04 / rho).mean()),
           "cost_slippage_R_mean": float(((0.02 + 0.02 * mkt_exit) / rho).mean()),
           "exit_reasons": {k: {"n": int(len(g)), "net_R_mean": float(g[key].mean())} for k, g in df.groupby("why")},
           "actual_RR_quantiles": {str(qq): float(df["actual_RR"].quantile(qq)) for qq in (0.1, 0.25, 0.5, 0.75, 0.9)},
           "actual_RR_below_1_share": float(df["actual_RR_below_1"].mean()),
           "would_fill_under_former_c1_share": float(df["would_fill_under_former_c1"].mean()),
           "cap_binding": df["cap_binding"].value_counts().to_dict(),
           "excursion_R_medians": {c: float(df[c].median()) for c in ("mfe_R_lo", "mfe_R_hi", "mae_R_lo", "mae_R_hi")},
           "excursion_exact_share": float(df["excursion_exact"].mean()),
           "attempt_distribution": df["attempt"].value_counts().sort_index().to_dict(),
           "net_actual_risk_R_mean": float(df["net_actual_risk_R"].mean()),
           "net_exposure_R_mean": float(df["net_exposure_R"].mean()),
           "adverse_gaps": {"n": int((df["why"] == "stop_gap").sum()),
                            "net_R_min": float(df.loc[df["why"] == "stop_gap", key].min()) if (df["why"] == "stop_gap").any() else None},
           "week_block_ci95": week_block_ci(df, key, sp["bootstrap_reps"], sp["seed"])}
    year = pd.to_datetime(df["fill_ns"], utc=True).dt.year
    for name, col in (("by_instrument", df["sym"]), ("by_direction", df["d"].map({1: "long", -1: "short"})),
                      ("by_year", year), ("by_horizon", df["horizon"])):
        out[name] = {str(k): {"n": int(len(g)), "win_rate": float((g[key] > 0).mean()), "net_R_mean": float(g[key].mean()),
                              "total_R": float(g[key].sum())} for k, g in df.groupby(col.to_numpy())}
    return out


def exposure(df):
    """Simultaneous positions and summed planned-risk weight (1R per position, whatever the recorded quantity)."""
    if df is None or df.empty:
        return {"max_concurrent_positions": 0, "max_concurrent_risk_R": 0.0}
    ev = sorted([(t, 1, w) for t, w in zip(df["fill_ns"], df["risk_weight_R"])] +
                [(t, -1, w) for t, w in zip(df["exit_ns"], df["risk_weight_R"])], key=lambda z: (z[0], z[1]))
    n = r = mx_n = 0
    mx_r = 0.0
    for _, s, w in ev:
        n += s
        r += s * w
        mx_n, mx_r = max(mx_n, n), max(mx_r, r)
    return {"max_concurrent_positions": int(mx_n), "max_concurrent_risk_R": float(mx_r),
            "note": "risk weight is 1 planned R per position; the swing quantity of 2 is recorded only"}


# ===================================================================== pipeline
def _flat(rows):
    df = pd.DataFrame(rows)
    for c in df.columns:
        if df[c].map(lambda v: isinstance(v, (dict, list))).any():
            df[c] = df[c].map(lambda v: json.dumps(v, default=str) if isinstance(v, (dict, list)) else v)
    return df


def load_benchmark(bdir):
    bdir = Path(bdir)
    p = bdir / "results.json"
    raw = p.read_bytes()
    d = json.loads(raw)
    return {"source": str(p), "sha256": hashlib.sha256(raw).hexdigest(),
            "results": {k: d[k] for k in BENCH_KEYS if k in d},
            "conventions": "frozen capped immediate-breakout benchmark, reported verbatim: model.price_plan plan, "
                           "evaluate_exit management (3-session horizon for every trade, al15 EMA exit), its own R "
                           "and cost conventions; not recomputed"}


def run_pipeline(ctxs, Cn, out, benchmark_dir=BENCH_DIR, ad_obs=None, source="historical"):
    import rb
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    opps = {k: rb.recognize(X, k[0]) for k, X in ctxs.items()}
    opp_rows, c_rows = [], []
    for k, os_ in opps.items():
        for o in os_:
            opp_rows.append({key: o.get(key) for key in ("id", "sym", "d", "k", "edge", "kind", "strength", "bits", "T",
                                                         "status", "duplicate_of", "predecessor", "predecessor_end",
                                                         "end", "end_j", "b_last", "invalidated_at", "first_retest",
                                                         "break_body", "break_loc", "break_safeguard")})
            for j in o.get("retests", []):
                c_rows.append({"lineage": o["id"], "sym": o["sym"], "d": o["d"], "retest_bar": j,
                               "t": int(ctxs[k]["t15"][j]), "first": j == o["first_retest"]})
    books, fixed = {}, []
    for h in rb.HORIZONS:
        rows, trades = [], []
        for k, X in ctxs.items():
            r_, t_ = rb.setup_book(X, opps[k], h, Cn)
            rows += r_
            trades += t_
            fixed += rb.same_entry_comparison(X, t_, Cn)
        books[f"setup_{h}"] = (rows, trades)
    books["portfolio"] = rb.portfolio(ctxs, opps, Cn)
    _flat(opp_rows).to_csv(out / "opportunities.csv.gz", index=False)
    _flat(c_rows).to_csv(out / "c_retest_observations.csv.gz", index=False)
    _flat(ad_obs or []).to_csv(out / "ad_observations.csv.gz", index=False)
    summary = {"source": source, "spec_sha256": hashlib.sha256((HERE / "spec.json").read_bytes()).hexdigest(),
               "opportunities": pd.Series([o["status"] for v in opps.values() for o in v]).value_counts().to_dict(),
               "rebreaks": int(sum(o["predecessor"] is not None for v in opps.values() for o in v)),
               "c_retest_observations": len(c_rows), "ad_observations": len(ad_obs or []), "books": {}}
    for name, (rows, trades) in books.items():
        dr, tr = _flat(rows), _flat(trades)
        dr.to_csv(out / f"decisions_{name}.csv.gz", index=False)
        cat = dr["category"] if "category" in dr else pd.Series(dtype=str)
        dr[cat.isin(["gate", "temporary_rejection"])].to_csv(out / f"rejections_{name}.csv.gz", index=False)
        (dr[dr["attempt"].notna()] if "attempt" in dr else dr.iloc[:0]).to_csv(out / f"orders_{name}.csv.gz", index=False)
        dr[cat == "cancellation"].to_csv(out / f"cancellations_{name}.csv.gz", index=False)
        tr.to_csv(out / f"trades_{name}.csv.gz", index=False)
        tdf = pd.DataFrame(trades)
        summary["books"][name] = {"stats": stats(tdf), "exposure": exposure(tdf),
                                  "decision_categories": cat.value_counts().to_dict(),
                                  "decision_states": dr["state"].value_counts().to_dict() if "state" in dr else {},
                                  "repeated_submissions": int((dr.get("attempt", pd.Series(dtype=float)) > 1).sum())}
    _flat(fixed).to_csv(out / "same_entry_comparison.csv.gz", index=False)
    fx = pd.DataFrame(fixed)
    summary["same_entry_comparison"] = {"n": int(len(fx)), "note": "fixed entries from the setup books; separate from "
                                        "the capacity-aware portfolio; multiple entry rules differ from the benchmark, "
                                        "so no causal attribution is claimed"}
    if len(fx):
        summary["same_entry_comparison"].update(
            benchmark_mgmt_net_R_mean=float(fx["benchmark_net_R"].mean()),
            structural_mgmt_net_R_mean=float(fx["structural_net_R"].mean()),
            difference_mean=float((fx["structural_net_R"] - fx["benchmark_net_R"]).mean()))
    summary["benchmark"] = load_benchmark(benchmark_dir) if benchmark_dir else None
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    (out / "REPORT.md").write_text(report(summary))
    return summary


def report(s):
    L = [f"# Revised breakout run report ({s['source']})", "",
         "Definitions: net R = (exit − fill − $0.04)/planned risk; realized drawdown on the closed-trade equity in exit "
         "order; marked drawdown also applies each trade's conservative worst adverse excursion before its exit "
         "(overlaps not netted). Excursions are bounds (lo/hi). Every position carries 1 planned R; the swing quantity "
         "of 2 is recorded only. Comparisons in which several entry rules differ imply no causality.", "",
         f"Opportunities: {s['opportunities']}; re-breaks {s['rebreaks']}; C retest observations "
         f"{s['c_retest_observations']}; A/D observations {s['ad_observations']}.", ""]
    for name, b in s["books"].items():
        st = b["stats"]
        L += [f"## {name}", "", "| Measure | Value |", "|---|---|"]
        for k in ("n", "win_rate", "gross_expectancy_R", "net_expectancy_R", "profit_factor", "avg_win_R", "avg_loss_R",
                  "total_R", "realized_drawdown_R", "marked_drawdown_R", "max_losing_streak", "hold_min_median",
                  "actual_RR_below_1_share", "would_fill_under_former_c1_share", "net_exposure_R_mean",
                  "week_block_ci95"):
            if k in st:
                L.append(f"| {k} | {st[k]} |")
        L += ["", f"Exposure: {b['exposure']}", "", f"Decision categories: {b['decision_categories']}", "",
              f"Exit reasons: {st.get('exit_reasons')}", "", f"By instrument: {st.get('by_instrument')}", "",
              f"By direction: {st.get('by_direction')}", "", f"By year: {st.get('by_year')}", "",
              f"By horizon: {st.get('by_horizon')}", ""]
    L += ["## Identical-fill management comparison", "", str(s["same_entry_comparison"]), "",
          "## Frozen capped benchmark (verbatim)", "",
          "None supplied" if not s["benchmark"] else f"source {s['benchmark']['source']} sha256 {s['benchmark']['sha256']}",
          "" if not s["benchmark"] else s["benchmark"]["conventions"], ""]
    return "\n".join(L)


# ===================================================================== inputs
def synthetic_inputs(out):
    """Seeded synthetic worlds (synthetic.py) for three pseudo-instruments and both sides, plus a benchmark
    results fixture written beside the output (the frozen capped results are not used for synthetic runs)."""
    import synthetic as S
    worlds = []
    for i, sym in enumerate(("SYA", "SYB", "SYC")):
        for j, d in enumerate((1, -1)):
            worlds.append(S.random_world(100 + 10 * i + j, sym=sym, d=d))
    X = S.breakout_world(sym="SYD")                     # an arrival above the cap: cancellation, then rearm
    X["m"]["open"][int(np.searchsorted(X["m"]["t"], X["t15"][11] + S.MIN))] = 101.7
    worlds.append(X)
    bdir = Path(out) / "_synthetic_benchmark_fixture"
    bdir.mkdir(parents=True, exist_ok=True)
    (bdir / "results.json").write_text(json.dumps({k: {"n": 0, "fixture": True} for k in BENCH_KEYS}))
    ad = [{"pathway": "A", "id": "SYA|long|A|5", "note": "synthetic observation record"}]
    return {(X["sym"], X["d"]): X for X in worlds}, bdir, ad


def historical_inputs(dev, cache):  # pragma: no cover - requires authorization and market data
    from adapter import build_ctx, observe_A_D
    from lab5 import config, data
    from load import load
    c5 = config.load()
    c5._d["periods"]["dev_end"] = "2021-12-31"
    sess = data.dev_sessions(c5)
    ctxs, ad = {}, []
    for s in SYMS:
        D = load(Path(dev), s, cache)
        for d in (1, -1):
            ctxs[(s, d)] = build_ctx(D, sess, c5, d, s)
        ad += observe_A_D(D, sess, c5, s)
    return ctxs, ad


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--synthetic", metavar="OUT")
    g.add_argument("--historical", metavar="OUT")
    ap.add_argument("--authorized-by", default=None)
    ap.add_argument("--dev", default=None)
    ap.add_argument("--cache", default=None)
    a = ap.parse_args(argv)
    import model as F
    Cn = F.Contract(**json.loads((HERE.parent / "execution_foundation/contract.json").read_text()))
    if a.synthetic:
        ctxs, bdir, ad = synthetic_inputs(a.synthetic)
        run_pipeline(ctxs, Cn, a.synthetic, bdir, ad, source="synthetic")
        return 0
    guard_historical(a.authorized_by)
    ctxs, ad = historical_inputs(a.dev, a.cache)  # pragma: no cover
    run_pipeline(ctxs, Cn, a.historical, BENCH_DIR, ad, source="historical")  # pragma: no cover
    return 0  # pragma: no cover


if __name__ == "__main__":
    sys.exit(main())
