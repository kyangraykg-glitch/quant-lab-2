"""Runner for the revised breakout. Historical execution: one frozen development evaluation (rev. 4 authorization).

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
MIN_NS = 60 * 10**9


class NotAuthorized(SystemExit):
    pass


def spec():
    return json.loads((HERE / "spec.json").read_text())


def guard_historical(authorized_by):
    if not spec().get("historical_testing_authorized") or not authorized_by:
        raise NotAuthorized("Historical testing is not authorized (spec.json and --authorized-by required).")


class SafeguardError(SystemExit):
    pass


def git_state():
    """(HEAD commit, porcelain status lines of the whole repository)."""
    import subprocess
    head = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(HERE), "status", "--porcelain"], capture_output=True, text=True,
                        check=True).stdout
    return head, [ln for ln in st.splitlines() if ln.strip()]


def verify_spec_record(here=None):
    """The frozen specification must match the checksum record named by spec.json revision.record."""
    here = Path(here or HERE)
    sp = json.loads((here / "spec.json").read_text())
    rec = sp["revision"]["record"]
    want = (here / rec).read_text().split()[0]
    got = hashlib.sha256((here / "spec.json").read_bytes()).hexdigest()
    if got != want:
        raise SafeguardError(f"spec.json sha256 {got} does not match {rec} ({want})")
    return {"spec_sha256": got, "record": rec, "revision": sp["revision"]["n"]}


def historical_preflight(dev, cache, out, authorized_by):
    """Every safeguard of the final authorization (section 2), before any market data is opened. Aborts
    (SystemExit subclass) on the first failure. Returns the provenance record."""
    import assembly_check as AC
    guard_historical(authorized_by)
    if not dev or not cache or not out:
        raise SafeguardError("--historical OUT, --dev and --cache are all required")
    out = Path(out)
    if out.exists():
        raise SafeguardError(f"output directory {out} already exists: a new directory is required")
    rec = verify_spec_record()
    sb = spec()["benchmark"]
    try:
        bench = load_benchmark(HERE / sb["results_path"], sb["sha256"], sb["required_keys"])
    except BenchmarkError as ex:
        raise SafeguardError(str(ex))
    head, dirty = git_state()
    if dirty:
        raise SafeguardError(f"working tree not clean: {dirty[:5]}")
    pre = AC.preflight(dev, cache, SYMS)          # scope, exact 18 files, pinned checksums, fresh cache, masks
    sums = dict(line.split()[::-1] for line in (HERE.parent / "adaptive_playbook_v1/data_verification/"
                                                 "REDOWNLOAD_GZ_SHA256SUMS").read_text().splitlines() if line.strip())
    return {"authorized_by": authorized_by, "authorization": spec().get("historical_authorization"),
            "implementation_commit": head, "spec": rec, "benchmark_sha256": bench["sha256"],
            "benchmark_keys_verified": len(bench["results"]), "preflight": pre,
            "input_sha256": {f: sums[f] for f in sorted(sums) if f.split("_")[0] in SYMS},
            "date_bounds_utc": ["2016-01-01", "2022-01-01"], "cache": str(cache), "output": str(out)}


def verify_contexts(ctxs):
    """Assembly invariants (assembly_check.ctx_checks, incl. authorized date bounds) on every historical context."""
    import assembly_check as AC
    res = {f"{k[0]}_{k[1]:+d}": AC.ctx_checks(X, AC.DEV_LO, AC.DEV_HI) for k, X in ctxs.items()}
    bad = {k: c["failures"] for k, c in res.items() if c["failures"]}
    if bad:
        raise SafeguardError(f"context invariants failed: {bad}")
    return {k: {"failures": c["failures"], "n15": c["n15"]} for k, c in res.items()}


# ===================================================================== statistics
def _dd(x):
    cum = np.cumsum(x)
    peak = np.maximum.accumulate(np.r_[0.0, cum])[1:]
    return float(np.max(peak - cum)) if len(x) else 0.0


def _marked_dd(x, mae_hi):
    """APPROXIMATION ONLY (kept, labelled): equity in exit order with each trade's upper MAE bound applied before
    its exit, trade by trade. Simultaneous positions are NOT combined; see portfolio_equity for the chronological
    account."""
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


def week_block_ci(df, key, reps, seed, alpha=0.05, time_col="fill_ns"):
    """Week-block bootstrap of the mean of `key`: observations are grouped by the ISO week of `time_col`; whole weeks
    are resampled with replacement (as many weeks as observed) and the pooled mean recomputed; percentile interval.
    Overlapping trades within a week stay together, so they are not treated as independent."""
    if df is None or df.empty:
        return None
    wk = pd.to_datetime(df[time_col], utc=True).dt.strftime("%G-%V")
    groups = [g[key].to_numpy(float) for _, g in df.groupby(wk)]
    rng = np.random.default_rng(seed)
    means = []
    for _ in range(reps):
        pick = rng.integers(0, len(groups), len(groups))
        means.append(np.concatenate([groups[i] for i in pick]).mean())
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
           "approx_exit_order_mae_drawdown_R": _marked_dd(x, df["mae_R_hi"].to_numpy(float)),
           "max_losing_streak": _streak(x),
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
           "giveback_before_target": {"n_mfe_lo_ge_0p5R_not_target": int(((df["mfe_R_lo"] >= 0.5) &
                                       ~df["why"].isin(["target", "target_gap_capped"])).sum())},
           "attempt_distribution": df["attempt"].value_counts().sort_index().to_dict(),
           "net_R_by_attempt": {str(k): float(g[key].mean()) for k, g in df.groupby("attempt")},
           "stop_source": df["plan_stop_source"].value_counts().to_dict() if "plan_stop_source" in df else {},
           "net_actual_risk_R_mean": float(df["net_actual_risk_R"].mean()),
           "max_entry_risk_normalized": {"net_R_mean": float(df["net_exposure_R"].mean()),
                                         "total": float(df["net_exposure_R"].sum()),
                                         "entry_risk_weight_mean": float(df["entry_risk_weight"].mean())},
           "adverse_gaps": {"n": int((df["why"] == "stop_gap").sum()),
                            "net_R_sum": float(df.loc[df["why"] == "stop_gap", key].sum()),
                            "net_R_min": float(df.loc[df["why"] == "stop_gap", key].min()) if (df["why"] == "stop_gap").any() else None},
           "week_block_ci95": week_block_ci(df, key, sp["bootstrap_reps"], sp["seed"])}
    year = pd.to_datetime(df["fill_ns"], utc=True).dt.year
    for name, col in (("by_instrument", df["sym"]), ("by_direction", df["d"].map({1: "long", -1: "short"})),
                      ("by_year", year), ("by_horizon", df["horizon"])):
        out[name] = {str(k): {"n": int(len(g)), "win_rate": float((g[key] > 0).mean()), "net_R_mean": float(g[key].mean()),
                              "total_R": float(g[key].sum())} for k, g in df.groupby(col.to_numpy())}
    return out


def portfolio_equity(trades, ctxs, Cn):
    """Chronological account over all positions (rev. 3 section 8).
    Each position is marked at the close of every minute it is held (known at minute end), starting at the fill
    (mark = -round-trip commission), and realised at its exit (exit price already includes slippage; the same
    round-trip commission). Equity at a time = realised P&L of closed positions + latest marks of every open
    position (a position without a mark at that minute carries its previous mark: no synthetic prices).
    Two unit systems: planned R (P&L / planned risk) and max-entry-risk units (P&L / (cap - stop)).
    `chrono_minute_close_drawdown` is minute-close marked, NOT an exact intraminute maximum.
    `approx_adverse_intraminute_drawdown` applies, at each minute end, the own minute low of every position marked in
    that minute at once. It is an APPROXIMATE adverse intraminute exposure, NOT a guaranteed worst case: exit-minute
    excursions and positions without a print in a minute are not covered, and lows are not assumed synchronised."""
    out = {}
    if not trades:
        return {u: {"realized_drawdown": 0.0, "chrono_minute_close_drawdown": 0.0,
                    "approx_adverse_intraminute_drawdown": 0.0} for u in ("planned_R", "max_entry_R")}
    cost = Cn.stress_round_trip_per_share
    for unit in ("planned_R", "max_entry_R"):
        ev = []
        for n_, t in enumerate(trades):
            m = ctxs[(t["sym"], t["d"])]["m"]
            den = t["planned_risk"] if unit == "planned_R" else t["max_entry_risk"]
            e, x = int(t["e"]), int(t["x"])
            ev.append((int(m["t"][e]), 0, n_, -cost / den, -cost / den))
            for i in range(e, x):
                ev.append((int(m["t"][i]) + MIN_NS, 0, n_, (m["close"][i] - t["fill"] - cost) / den,
                           (m["low"][i] - t["fill"] - cost) / den))
            intrabar = t["why"] in ("stop", "target")
            tx = int(m["t"][x]) + (MIN_NS if intrabar else 0)
            ev.append((tx, 1, n_, (t["exit"] - t["fill"] - cost) / den, None))
        ev.sort(key=lambda z: (z[0], z[1]))
        realized, mark, low = 0.0, {}, {}
        peak = peak_r = peak_l = 0.0
        dd = dd_r = dd_l = 0.0
        i = 0
        while i < len(ev):
            t0 = ev[i][0]
            low_now = {}
            while i < len(ev) and ev[i][0] == t0:
                _, kind, n_, v, lo = ev[i]
                if kind == 1:
                    realized += v
                    mark.pop(n_, None)
                    low.pop(n_, None)
                else:
                    mark[n_] = v
                    low_now[n_] = lo
                i += 1
            eq = realized + sum(mark.values())
            eq_low = realized + sum(min(low_now.get(k, v), v) for k, v in mark.items())
            peak = max(peak, eq)
            dd = max(dd, peak - eq)
            dd_l = max(dd_l, peak - eq_low)
            peak_r = max(peak_r, realized)
            dd_r = max(dd_r, peak_r - realized)
        out[unit] = {"realized_drawdown": float(dd_r), "chrono_minute_close_drawdown": float(dd),
                     "approx_adverse_intraminute_drawdown": float(dd_l), "final": float(realized)}
    return out


def exposure(df):
    """Simultaneous positions and risk: count, planned R (1 per position), actual initial risk in planned R
    ((fill - stop)/rho) and in max-entry units ((fill - stop)/(cap - stop) = entry_risk_weight)."""
    if df is None or df.empty:
        return {"max_concurrent_positions": 0, "max_concurrent_planned_R": 0.0,
                "max_concurrent_actual_risk_planned_R": 0.0, "max_concurrent_entry_risk_weight": 0.0}
    a_r = (df["actual_risk"] / df["planned_risk"]).to_numpy(float)
    w = df["entry_risk_weight"].to_numpy(float)
    ev = sorted([(t, 1, i) for i, t in enumerate(df["fill_ns"])] + [(t, -1, i) for i, t in enumerate(df["exit_ns"])],
                key=lambda z: (z[0], z[1]))
    n = 0
    s_ar = s_w = 0.0
    mx = [0, 0.0, 0.0]
    for _, s, i in ev:
        n += s
        s_ar += s * a_r[i]
        s_w += s * w[i]
        mx = [max(mx[0], n), max(mx[1], s_ar), max(mx[2], s_w)]
    return {"max_concurrent_positions": int(mx[0]), "max_concurrent_planned_R": float(mx[0]),
            "max_concurrent_actual_risk_planned_R": float(mx[1]), "max_concurrent_entry_risk_weight": float(mx[2]),
            "note": "1 planned R per position; the swing quantity of 2 is descriptive only (no options sizing)"}


def paired_comparison(fx):
    """Identical-fill management comparison for ONE setup book (structural - benchmark net R per fill), overall and
    by instrument, direction and horizon, each with a week-block bootstrap interval (fill week)."""
    if fx is None or fx.empty:
        return {"n": 0}
    fx = fx.copy()
    fx["diff"] = fx["structural_net_R"] - fx["benchmark_net_R"]
    sp = spec()["reporting"]

    def one(g):
        return {"n": int(len(g)), "benchmark_net_R_mean": float(g["benchmark_net_R"].mean()),
                "structural_net_R_mean": float(g["structural_net_R"].mean()), "diff_mean": float(g["diff"].mean()),
                "diff_ci95_week_block": week_block_ci(g, "diff", sp["bootstrap_reps"], sp["seed"])}
    out = {"overall": one(fx)}
    for name, col in (("by_instrument", "sym"), ("by_direction", "d"), ("by_horizon", "horizon")):
        out[name] = {str(k): one(g) for k, g in fx.groupby(col)}
    out["note"] = ("paired on identical fills of one setup book; setup-book entries may overlap in time and are "
                   "resampled in week blocks; bundled management differences imply no individual-rule causality")
    return out


# ===================================================================== pipeline
def _flat(rows):
    df = pd.DataFrame(rows)
    for c in df.columns:
        if df[c].map(lambda v: isinstance(v, (dict, list))).any():
            df[c] = df[c].map(lambda v: json.dumps(v, default=str) if isinstance(v, (dict, list)) else v)
    return df


class BenchmarkError(Exception):
    pass


def load_benchmark(path, expected_sha256, required_keys):
    """The frozen capped benchmark results, verified against the expected checksum (spec.json) and complete in
    every required key; reported verbatim, never recomputed. Any mismatch or missing key raises."""
    path = Path(path)
    raw = path.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != expected_sha256:
        raise BenchmarkError(f"benchmark checksum mismatch: {path} sha256 {got} != expected {expected_sha256}")
    d = json.loads(raw)
    missing = [k for k in required_keys if k not in d]
    if missing:
        raise BenchmarkError(f"benchmark results missing required keys: {missing}")
    return {"source": str(path), "sha256": got, "sha256_verified": True, "results": {k: d[k] for k in required_keys},
            "conventions": "frozen capped immediate-breakout benchmark, reported verbatim: model.price_plan plan "
                           "(0.25R capped entry), evaluate_exit management (3-session horizon for every trade, al15 "
                           "EMA exit), planned-R units, stress costs; not recomputed. Differences from the revised "
                           "accounting: the revised books use horizon-specific deadlines, structural management, "
                           "flexible caps, rearming and setup/portfolio separation, so the figures are not paired"}


def run_pipeline(ctxs, Cn, out, bench=None, ad_obs=None, source="historical", provenance=None):
    """bench: (path, expected_sha256, required_keys) or None. provenance: the historical preflight record."""
    import rb
    out = Path(out)
    benchmark = load_benchmark(*bench) if bench else None          # verified before anything is written
    out.mkdir(parents=True, exist_ok=True)
    if provenance is not None:
        (out / "provenance.json").write_text(json.dumps(provenance, indent=1, default=str))
    opps = {k: rb.recognize(X, k[0]) for k, X in ctxs.items()}
    opp_rows, c_rows = [], []
    for k, os_ in opps.items():
        for o in os_:
            opp_rows.append({key: o.get(key) for key in ("id", "sym", "d", "k", "t_recognized", "edge", "kind",
                                                         "strength", "bits", "T", "status", "duplicate_of",
                                                         "predecessor", "predecessor_end", "end", "end_j", "b_last",
                                                         "invalidated_at", "first_retest", "break_body", "break_loc",
                                                         "break_safeguard")})
            for r in o.get("retest_obs", []):
                c_rows.append({"lineage": o["id"], "sym": o["sym"], "d": o["d"], **r,
                               "first": r["bar"] == o["first_retest"]})
    books, fixed = {}, {}
    for h in rb.HORIZONS:
        rows, trades, fx = [], [], []
        for k, X in ctxs.items():
            r_, t_ = rb.setup_book(X, opps[k], h, Cn)
            rows += r_
            trades += t_
            fx += rb.same_entry_comparison(X, t_, Cn)
        books[f"setup_{h}"] = (rows, trades)
        fixed[f"setup_{h}"] = fx
    books["portfolio"] = rb.portfolio(ctxs, opps, Cn)
    # comparison 2 at portfolio level: the same revised entries under benchmark management. Different holding
    # periods change later capacity, so its fills are NOT identical to the structural portfolio's.
    books["portfolio_benchmark_management"] = rb.portfolio(ctxs, opps, Cn, mode="benchmark")
    _flat(opp_rows).to_csv(out / "opportunities.csv.gz", index=False)
    _flat(c_rows).to_csv(out / "c_retest_observations.csv.gz", index=False)
    _flat(ad_obs or []).to_csv(out / "ad_observations.csv.gz", index=False)
    summary = {"source": source, "spec_sha256": hashlib.sha256((HERE / "spec.json").read_bytes()).hexdigest(),
               "opportunities": pd.Series([o["status"] for v in opps.values() for o in v]).value_counts().to_dict(),
               "lifecycle_ends": pd.Series([o.get("end") for v in opps.values() for o in v]).value_counts().to_dict(),
               "rebreaks": int(sum(o["predecessor"] is not None for v in opps.values() for o in v)),
               "c_retest_observations": len(c_rows),
               "c_retest_closing_beyond_T": int(sum(r["closes_beyond_T"] for r in c_rows)),
               "ad_observations": len(ad_obs or []), "books": {}}
    for name, (rows, trades) in books.items():
        dr, tr = _flat(rows), _flat(trades)
        dr.to_csv(out / f"decisions_{name}.csv.gz", index=False)
        cat = dr["category"] if "category" in dr else pd.Series(dtype=str)
        dr[cat.isin(["gate", "temporary_rejection"])].to_csv(out / f"rejections_{name}.csv.gz", index=False)
        (dr[dr["attempt"].notna()] if "attempt" in dr else dr.iloc[:0]).to_csv(out / f"orders_{name}.csv.gz", index=False)
        dr[cat == "cancellation"].to_csv(out / f"cancellations_{name}.csv.gz", index=False)
        dr[~cat.isin(["filled", "lifecycle_end"])].to_csv(out / f"unsuccessful_{name}.csv.gz", index=False)
        tr.to_csv(out / f"trades_{name}.csv.gz", index=False)
        tdf = pd.DataFrame(trades)
        hz = dr[dr.get("plan_horizon_issue", pd.Series(dtype=object)).notna()] if "plan_horizon_issue" in dr else dr.iloc[:0]
        summary["books"][name] = {"stats": stats(tdf), "exposure": exposure(tdf),
                                  "equity": portfolio_equity(trades, ctxs, Cn),
                                  "decision_categories": cat.value_counts().to_dict(),
                                  "decision_states": dr["state"].value_counts().to_dict() if "state" in dr else {},
                                  "horizon_exclusions": hz["plan_horizon_issue"].value_counts().to_dict() if len(hz) else {},
                                  "repeated_submissions": int((dr.get("attempt", pd.Series(dtype=float)) > 1).sum())}
    summary["same_entry_comparison"] = {}
    for name, fx in fixed.items():
        _flat(fx).to_csv(out / f"same_entry_comparison_{name}.csv.gz", index=False)
        summary["same_entry_comparison"][name] = paired_comparison(pd.DataFrame(fx))
    summary["benchmark"] = benchmark
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    (out / "REPORT.md").write_text(report(summary))
    sums = [f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}"
            for f in sorted(out.rglob("*")) if f.is_file() and f.name != "SHA256SUMS"]
    (out / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    return summary


def report(s):
    L = [f"# Revised breakout run report ({s['source']})", "",
         "Definitions: net R = (exit − fill − $0.04)/planned risk. Realized drawdown: closed-trade equity in exit "
         "order. Chronological drawdown: all simultaneously open positions marked at minute closes (not an exact "
         "intraminute maximum). Approximate adverse intraminute exposure applies every marked position's own minute "
         "low at once; it is not a guaranteed worst case (exit-minute excursions are not covered). "
         "`approx_exit_order_mae_drawdown_R` is a per-trade approximation that does not combine simultaneous "
         "positions. Excursions are bounds (lo/hi). Every position carries 1 planned R; max-entry-risk units divide by "
         "cap − stop. The swing quantity 2 is descriptive. Comparisons in which several rules differ imply no "
         "causality.", "",
         f"Opportunities: {s['opportunities']}; lifecycle ends {s['lifecycle_ends']}; re-breaks {s['rebreaks']}; "
         f"C retest observations {s['c_retest_observations']} ({s['c_retest_closing_beyond_T']} closing beyond H[k]); "
         f"A/D observations {s['ad_observations']}.", ""]
    for name, b in s["books"].items():
        st = b["stats"]
        L += [f"## {name}", "", "| Measure | Value |", "|---|---|"]
        for k in ("n", "win_rate", "gross_expectancy_R", "net_expectancy_R", "profit_factor", "avg_win_R", "avg_loss_R",
                  "total_R", "realized_drawdown_R", "approx_exit_order_mae_drawdown_R", "max_losing_streak",
                  "hold_min_median", "actual_RR_below_1_share", "would_fill_under_former_c1_share",
                  "max_entry_risk_normalized", "adverse_gaps", "giveback_before_target", "week_block_ci95"):
            if k in st:
                L.append(f"| {k} | {st[k]} |")
        L += ["", f"Chronological equity: {b['equity']}", "", f"Exposure: {b['exposure']}", "",
              f"Decision categories: {b['decision_categories']}", "", f"Horizon exclusions: {b['horizon_exclusions']}",
              "", f"Exit reasons: {st.get('exit_reasons')}", "", f"By instrument: {st.get('by_instrument')}", "",
              f"By direction: {st.get('by_direction')}", "", f"By year: {st.get('by_year')}", "",
              f"By horizon: {st.get('by_horizon')}", ""]
    L += ["Note: `portfolio_benchmark_management` uses the same revised entries under benchmark management; its "
          "holding periods differ, which changes later available capacity, so its fills are not identical to the "
          "structural portfolio's.", ""]
    L += ["## Identical-fill management comparison (per setup book, separate from the portfolio)", ""]
    for name, c in s["same_entry_comparison"].items():
        L += [f"### {name}", "", json.dumps(c, indent=1, default=str), ""]
    b = s["benchmark"]
    L += ["## Frozen capped benchmark (verbatim, checksum verified)", "",
          "None supplied" if not b else f"source {b['source']} sha256 {b['sha256']} (verified against spec.json)",
          "" if not b else b["conventions"], ""]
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
    keys = spec()["benchmark"]["required_keys"]
    (bdir / "results.json").write_text(json.dumps({k: {"n": 0, "fixture": True} for k in keys}))
    fixture = (bdir / "results.json", hashlib.sha256((bdir / "results.json").read_bytes()).hexdigest(), keys)
    ad = [{"pathway": "A", "id": "SYA|long|A|5", "note": "synthetic observation record"}]
    return {(X["sym"], X["d"]): X for X in worlds}, fixture, ad


def historical_inputs(dev, cache):  # pragma: no cover - requires market data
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
        ctxs, bench, ad = synthetic_inputs(a.synthetic)
        run_pipeline(ctxs, Cn, a.synthetic, bench, ad, source="synthetic")
        return 0
    prov = historical_preflight(a.dev, a.cache, a.historical, a.authorized_by)
    sb = spec()["benchmark"]
    bench = (HERE / sb["results_path"], sb["sha256"], sb["required_keys"])
    import shutil
    try:
        ctxs, ad = historical_inputs(a.dev, a.cache)
        prov["context_invariants"] = verify_contexts(ctxs)
        run_pipeline(ctxs, Cn, a.historical, bench, ad, source="historical", provenance=prov)
    finally:
        shutil.rmtree(a.cache, ignore_errors=True)        # temporary cache of market-derived data
    return 0


if __name__ == "__main__":
    sys.exit(main())
