"""SSS C2 historical evaluation runner (protocol hist/protocol.json, PROTOCOL.md). NOT EXECUTED on market data.

    python -m sss.hist_eval --synthetic OUT                 # verification on synthetic fixtures (no market data)
    python -m sss.hist_eval --historical OUT --dev DIR --authorized-by NAME [--workers 4]

--historical is refused (hist_data.guard) while hist/protocol.json carries historical_evaluation_authorized
false, and every safeguard of hist_data.preflight runs before any market data file is opened.

Pipeline (identical for both modes; only the input markets differ):
  runs      per group (primary SPY+QQQ, secondary IWM) and interpretation (contextual, structural_baseline):
            the setup book (identical fills for M0/M1/M2) and the capacity-aware portfolio for M0, M1, M2.
  ledgers   decisions, orders, trades (enriched with causal diagnostics), events, lineages (opportunities),
            rejections (non-entry decisions), cancellations, authorization history, reach.
  stats     gross / base / stress in allocated-risk units and base / stress in actual-entry-risk units, kept
            apart; week-block bootstrap; realized and chronological marked drawdown; by year, instrument,
            direction, horizon, pathway and every predeclared diagnostic grouping.
  criteria  the ten predeclared credibility criteria, each separately; aspirational objectives separately.
  compare   contextual vs baseline (paired fills), M0/M1/M2 on identical setup-book fills, portfolios per
            management, displaced opportunities, saved benchmarks verbatim (checksum verified).
  charts    deterministic predeclared chart-review sample (hash order), reserved-session windows excluded.
  outputs   summary.json, criteria.json, REPORT.md, schemas check, SHA256SUMS."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import book as B, execution as X, hist_data as HD, inherited as I
from .structure import at_time

MIN = 60 * 10**9
INTERPS = {"contextual": {"interpretation": "contextual", "cap_policy": "emax", "destination_policy": "primary"},
           "structural_baseline": {"interpretation": "structural_baseline", "cap_policy": "emax",
                                   "destination_policy": "primary"}}
MGMTS = ("M0", "M1", "M2")
ALLOC = ("gross_R_alloc", "R_alloc_base", "R_alloc_stress")
ACTUAL = ("R_actual_base", "R_actual_stress")


# ====================================================================== jobs
def jobs(groups):
    out = []
    for g in groups:
        for interp in INTERPS:
            out.append((g, interp, "setup", None))
            for mg in MGMTS:
                out.append((g, interp, "portfolio", mg))
    return out


def run_name(g, interp, book, mg):
    return f"{g}/{interp}/{book}" + (f"_{mg}" if mg else "")


_CTX = {}


def _job(job):
    g, interp, book, mg = job
    C = _CTX
    mk = {k: C["markets"][k] for k in C["groups"][g]}
    al = {k: C["allowed"][k] for k in mk}
    r = B.run(mk, C["cfg"], INTERPS[interp], book, management=mg, allowed=al)
    trades = enrich(r, mk, C["cfg"], C["protocol"], C["reserved_sid"])
    r.pop("shared", None)
    r["trades"] = trades
    return job, r


def execute(markets, allowed, reserved_sid, cfg, protocol, groups, workers=1):
    _CTX.update(markets=markets, allowed=allowed, reserved_sid=reserved_sid, cfg=cfg, protocol=protocol,
                groups=groups)
    js = jobs(groups)
    if workers <= 1:
        res = [_job(j) for j in js]
    else:  # pragma: no cover - exercised on long runs only
        import multiprocessing as mp
        with mp.get_context("fork").Pool(workers) as pool:
            res = pool.map(_job, js, chunksize=1)
    return {run_name(*j): r for j, r in res}


# ====================================================================== enrichment (diagnostics)
def session_conditions(M, protocol):
    """Causal per-session market condition from sessions strictly before it (protocol market_conditions)."""
    mc = protocol["market_conditions"]
    n = len(M.m1["sess_close"])
    sid, c, h, l = M.m1["sid"], M.m1["close"], M.m1["high"], M.m1["low"]
    close = np.full(n, np.nan)
    rng = np.full(n, np.nan)
    if len(sid):
        last = np.r_[np.nonzero(np.diff(sid))[0], len(sid) - 1]
        close[sid[last]] = c[last]
        hi = pd.Series(h).groupby(sid).max()
        lo = pd.Series(l).groupby(sid).min()
        rng[hi.index.to_numpy()] = (hi - lo).to_numpy()
    k = mc["trend_lookback_sessions"]
    cs, rs = pd.Series(close), pd.Series(rng)
    mean_prev = cs.shift(1).rolling(k, min_periods=k).mean().to_numpy()
    med_prev = rs.shift(1).rolling(k, min_periods=k).median().to_numpy()
    prev_c, prev_r = cs.shift(1).to_numpy(), rs.shift(1).to_numpy()
    trend = np.where(np.isfinite(mean_prev) & np.isfinite(prev_c), np.where(prev_c > mean_prev, "up", "down"),
                     "unknown")
    ratio = prev_r / med_prev
    vol = np.where(np.isfinite(ratio), np.where(ratio > mc["vol_high"], "high",
                                                np.where(ratio < mc["vol_low"], "low", "normal")), "unknown")
    return trend, vol


def _ema_ctx(M, tf, i, d):
    e = M.ema.get(tf)
    if e is None or i < 0 or i >= len(e["known"]) or not e["known"][i]:
        return "unknown"
    x = d * (e["e5"][i] - e["e20"][i])
    return "aligned" if x > 0 else ("opposed" if x < 0 else "flat")


def enrich(r, markets, cfg, protocol, reserved_sid):
    lin = {x["lineage"]: x for x in r["lineages"]}
    cond = {k: session_conditions(M, protocol) for k, M in markets.items()}
    views = {}
    out = []
    for t in r["trades"]:
        k, d = t["instrument"], t["d"]
        M = markets[k]
        mv = views.setdefault((k, d), X.minute_view(M, d))
        b15 = M.tf["15m"]
        j = int(t["decision_j"])
        s_dec = int(b15.session[j])
        row = dict(t)
        row["trade_id"] = f"{k}|{d}|{t['lineage']}|{t['fill_ns']}"
        row["direction"] = "long" if d == 1 else "short"
        row["year"] = int(pd.Timestamp(t["fill_ns"], tz="UTC").tz_convert("America/New_York").year)
        row["decision_session"] = str(M.sess.index[s_dec].date())
        row["trend"], row["volatility"] = str(cond[k][0][s_dec]), str(cond[k][1][s_dec])
        L = lin.get(t["lineage"], {})
        row["origin_j"] = L.get("origin_j")
        row["boundary_significance"] = L.get("significance")
        row["entry_bars_from_origin"] = (j - int(L["origin_j"])) if L.get("origin_j") is not None else None
        D = float(t["plan_worst_risk_D"])
        Cn = d * b15.C
        for h in (1, 4, 13):
            row[f"progression_R_{h}"] = float((Cn[j + h] - t["fill_norm"]) / D) if j + h < len(Cn) else None
        A15 = b15.A[j]
        row["stop_atr15"] = float((t["fill_norm"] - t["plan_stop"]) / A15) if np.isfinite(A15) and A15 > 0 else None
        row["stop_ref_kind"] = str(t["plan_stop_ref"]).split("|")[0] if t.get("plan_stop_ref") else None
        row["planned_rr"] = float((t["plan_target"] - t["fill_norm"]) / D) if t.get("plan_target") is not None else None
        row["ema15_context"] = _ema_ctx(M, "15m", j, d)
        row["ema1h_context"] = _ema_ctx(M, "1h", at_time(M.tf["1h"], int(t["decision_t"])), d)
        T1 = r["shared"][k]["T1h"]
        i1 = at_time(M.tf["1h"], int(t["decision_t"]))
        row["htf_1h_protection"] = (T1.protection(d, i1) is not None) if i1 >= 0 else None
        lb = int(T1.last_break[i1]) if i1 >= 0 else 0
        row["htf_1h_last_break"] = {d: "with", -d: "against"}.get(lb, "none")
        if t.get("unresolved") or t.get("exit_ns") is None:
            row.update(overnight=None, overnight_gap_R=None, exit_efficiency=None, giveback_R=None,
                       actual_risk_over_allocated=None, holds_reserved_session=None, premature_target_after_stop=None,
                       hold_minutes=None)
            out.append(row)
            continue
        e = int(np.searchsorted(mv["t"], t["fill_ns"]))
        xi = int(np.searchsorted(mv["t"], t["exit_ns"]))
        sids = mv["sid"][e:xi + 1]
        row["hold_minutes"] = int((t["exit_ns"] - t["fill_ns"]) // MIN)
        row["overnight"] = bool(sids[-1] != sids[0])
        ch = np.nonzero(np.diff(sids))[0] + e + 1
        row["overnight_gap_R"] = float(np.sum(mv["open"][ch] - mv["close"][ch - 1]) / D) if len(ch) else 0.0
        row["holds_reserved_session"] = bool(np.isin(np.unique(sids), reserved_sid[k]).any())
        g = t["gross_R_alloc"]
        mfe = t.get("mfe_close_R")
        row["exit_efficiency"] = float(g / mfe) if mfe is not None and mfe > 0 else None
        row["giveback_R"] = float(mfe - g) if mfe is not None else None
        row["actual_risk_over_allocated"] = float(t["A"] / D) if D > 0 else None
        prem = None
        if t["exit_reason"] in ("stop", "stop_gap"):
            end, _ = X.deadline_index(M, mv, e, t["horizon"], cfg)
            if end is not None and end > xi:
                thr = t["plan_target"] + cfg["execution"]["target_trade_through"]
                prem = bool(np.any(mv["high"][xi + 1:end + 1] >= thr - 1e-9))
        row["premature_target_after_stop"] = prem
        out.append(row)
    return out


# ====================================================================== statistics
def week_block_ci(x, t_ns, reps, seed, alpha=0.05):
    """Mean with whole ISO weeks (of fill) resampled with replacement; percentile interval (as run_rb)."""
    x = np.asarray(x, float)
    if len(x) == 0:
        return None
    wk = pd.to_datetime(pd.Series(t_ns), utc=True).dt.strftime("%G-%V").to_numpy()
    groups = [x[wk == w] for w in pd.unique(wk)]
    rng = np.random.default_rng(seed)
    means = np.empty(reps)
    for i in range(reps):
        pick = rng.integers(0, len(groups), len(groups))
        means[i] = np.concatenate([groups[p] for p in pick]).mean()
    return [float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))]


def realized_dd(x):
    cum = np.cumsum(x)
    peak = np.maximum.accumulate(np.r_[0.0, cum])[1:]
    return float(np.max(peak - cum)) if len(x) else 0.0


def losing_streak(x):
    best = cur = 0
    for v in x:
        cur = cur + 1 if v <= 0 else 0
        best = max(best, cur)
    return int(best)


def basic(df, key, boot=None):
    """One metric of one book. Rows with a missing value (unresolved, or undefined actual risk) are excluded
    and counted."""
    if df is None or df.empty or key not in df:
        return {"n": 0}
    d = df[df[key].notna()].sort_values("exit_ns")
    x = d[key].to_numpy(float)
    if len(x) == 0:
        return {"n": 0, "excluded": int(len(df))}
    win, loss = x[x > 0], x[x <= 0]
    out = {"n": int(len(x)), "excluded_missing": int(len(df) - len(d)), "win_rate": float((x > 0).mean()),
           "expectancy_R": float(x.mean()), "total_R": float(x.sum()),
           "profit_factor": float(win.sum() / -loss.sum()) if loss.sum() < 0 else None,
           "avg_win_R": float(win.mean()) if len(win) else None, "avg_loss_R": float(loss.mean()) if len(loss) else None,
           "realized_drawdown_R": realized_dd(x), "max_losing_streak": losing_streak(x)}
    if boot:
        out["week_block_ci95"] = week_block_ci(x, d["fill_ns"].to_numpy(), boot["reps"], boot["seed"], boot["alpha"])
    return out


def _flag(s):
    return s.map(lambda v: bool(v) if v is not None and v == v else False).astype(bool)


def resolved(df):
    if df is None or df.empty:
        return df
    return df[~df["unresolved"].astype(bool)]


def book_stats(df, boot):
    """Allocated (gross/base/stress) and actual (base/stress) normalizations, never mixed."""
    rd = resolved(df)
    out = {"n_trades": 0 if df is None else int(len(df)),
           "unresolved": 0 if df is None or df.empty else int(df["unresolved"].astype(bool).sum()),
           "allocated": {k: basic(rd, k, boot if k == "R_alloc_stress" else None) for k in ALLOC},
           "actual": {k: basic(rd, k, boot if k == "R_actual_stress" else None) for k in ACTUAL}}
    if rd is not None and not rd.empty:
        out["actual"]["undefined_actual_risk"] = int(rd["actual_R_undefined"].astype(bool).sum())
    return out


def grouped(df, col, key="R_alloc_stress"):
    if df is None or df.empty or col not in df:
        return {}
    rd = resolved(df)
    out = {}
    for v, g in rd.groupby(rd[col].astype(str)):
        x = g[key].dropna().to_numpy(float)
        out[str(v)] = {"n": int(len(x)), "win_rate": float((x > 0).mean()) if len(x) else None,
                       "expectancy_R": float(x.mean()) if len(x) else None, "total_R": float(x.sum())}
    return out


def measures(df):
    rd = resolved(df)
    if rd is None or rd.empty:
        return {}
    cols = ["entry_bars_from_origin", "progression_R_1", "progression_R_4", "progression_R_13", "stop_atr15",
            "actual_risk_over_allocated", "planned_rr", "gross_R_alloc", "mfe_close_R", "mae_close_R",
            "exit_efficiency", "giveback_R", "overnight_gap_R", "hold_minutes"]
    out = {}
    for c in cols:
        if c in rd:
            s = pd.to_numeric(rd[c], errors="coerce").dropna()
            out[c] = ({"n": int(len(s)), "mean": float(s.mean()), **{f"q{int(q * 100)}": float(s.quantile(q))
                                                                     for q in (0.1, 0.25, 0.5, 0.75, 0.9)}}
                      if len(s) else {"n": 0})
    out["premature_target_after_stop"] = int(_flag(rd["premature_target_after_stop"]).sum()) \
        if "premature_target_after_stop" in rd else None
    out["holds_reserved_session"] = int(_flag(rd["holds_reserved_session"]).sum()) \
        if "holds_reserved_session" in rd else None
    out["giveback_ge_0p5R_not_target"] = int(((pd.to_numeric(rd["mfe_close_R"], errors="coerce") >= 0.5)
                                              & ~rd["exit_reason"].isin(["target", "target_gap_capped"])).sum())
    gap = rd[rd["exit_reason"].isin(["stop_gap", "target_gap_capped"])]
    out["gap_exits"] = {"n": int(len(gap)), "R_alloc_stress_sum": float(gap["R_alloc_stress"].sum()) if len(gap) else 0.0}
    out["overnight_gap_R_sum"] = float(pd.to_numeric(rd["overnight_gap_R"], errors="coerce").fillna(0).sum())
    return out


def equity(df, markets, cfg):
    """Chronological account of one book (run_rb.portfolio_equity method): every open position marked at the
    close of each minute it is held (stress round trip charged from the fill), realised at its exit. Returns
    the equity curve (allocated stressed R) and drawdowns in allocated and actual units."""
    rd = resolved(df)
    cost = cfg["execution"]["stress_round_trip"]
    if rd is None or rd.empty:
        z = {"realized_drawdown": 0.0, "chrono_minute_close_drawdown": 0.0, "final": 0.0}
        return {"allocated": z, "actual": z}, pd.DataFrame(columns=["t", "equity_R", "drawdown_R"])
    res, curve = {}, None
    views = {}
    for unit, den_col in (("allocated", "D"), ("actual", "A")):
        ev = []
        for n_, t in enumerate(rd.itertuples(index=False)):
            den = getattr(t, den_col)
            if not den or den <= 0:
                continue
            mv = views.setdefault((t.instrument, t.d), X.minute_view(markets[t.instrument], t.d))
            e = int(np.searchsorted(mv["t"], t.fill_ns))
            xi = int(np.searchsorted(mv["t"], t.exit_ns))
            ev.append((int(t.fill_ns), 0, n_, -cost / den))
            ts = mv["t"][e:xi] + MIN
            vals = (mv["close"][e:xi] - t.fill_norm - cost) / den
            ev.extend((int(a), 0, n_, float(b)) for a, b in zip(ts, vals))
            ev.append((int(t.exit_ns) + MIN, 1, n_, float((t.exit_norm - t.fill_norm - cost) / den)))
        ev.sort(key=lambda z: (z[0], z[1]))
        realized, mark = 0.0, {}
        peak = peak_r = dd = dd_r = 0.0
        pts = []
        i = 0
        while i < len(ev):
            t0 = ev[i][0]
            while i < len(ev) and ev[i][0] == t0:
                _, kind, n_, v = ev[i]
                if kind == 1:
                    realized += v
                    mark.pop(n_, None)
                else:
                    mark[n_] = v
                i += 1
            eq = realized + sum(mark.values())
            peak = max(peak, eq)
            dd = max(dd, peak - eq)
            peak_r = max(peak_r, realized)
            dd_r = max(dd_r, peak_r - realized)
            if unit == "allocated":
                pts.append((t0, eq, peak - eq))
        res[unit] = {"realized_drawdown": float(dd_r), "chrono_minute_close_drawdown": float(dd),
                     "final": float(realized)}
        if unit == "allocated":
            curve = pd.DataFrame(pts, columns=["t", "equity_R", "drawdown_R"])
    return res, curve


def exposure(df):
    rd = resolved(df)
    if rd is None or rd.empty:
        return {"max_concurrent_positions": 0}
    ev = sorted([(t, 1) for t in rd["fill_ns"]] + [(t, -1) for t in rd["exit_ns"]], key=lambda z: (z[0], z[1]))
    n = mx = 0
    for _, s in ev:
        n += s
        mx = max(mx, n)
    return {"max_concurrent_positions": int(mx), "overnight_positions": int(_flag(rd["overnight"]).sum())}


# ====================================================================== comparisons
def _key(df):
    return df["instrument"].astype(str) + "|" + df["d"].astype(str) + "|" + df["lineage"].astype(str) + "|" + \
        df["fill_ns"].astype(str)


def paired(a, b, key, boot, label_a, label_b):
    """Pairs identical fills; difference (a - b) per fill with a week-block interval."""
    if a is None or b is None or a.empty or b.empty:
        return {"n_pairs": 0}
    a, b = resolved(a).copy(), resolved(b).copy()
    a["_k"], b["_k"] = _key(a), _key(b)
    m = a[["_k", key, "fill_ns"]].merge(b[["_k", key]], on="_k", suffixes=("_a", "_b"))
    diff = (m[f"{key}_a"] - m[f"{key}_b"]).to_numpy(float)
    only_a = a[~a["_k"].isin(b["_k"])]
    only_b = b[~b["_k"].isin(a["_k"])]
    return {"n_pairs": int(len(m)), f"{label_a}_mean": float(m[f"{key}_a"].mean()) if len(m) else None,
            f"{label_b}_mean": float(m[f"{key}_b"].mean()) if len(m) else None,
            "diff_mean": float(diff.mean()) if len(diff) else None,
            "diff_ci95_week_block": week_block_ci(diff, m["fill_ns"].to_numpy(), boot["reps"], boot["seed"],
                                                  boot["alpha"]) if len(diff) else None,
            f"only_{label_a}": basic(only_a, key), f"only_{label_b}": basic(only_b, key),
            "note": "association on identical fills; bundled rule differences imply no individual-rule causality"}


def displaced(port_orders, port_trades, setup_trades, mg):
    """Portfolio decisions not executed for capacity / one-order-per-instrument, matched to the same
    decision's setup-book outcome under the same management."""
    if port_orders is None or port_orders.empty:
        return {}
    o = port_orders[port_orders["state"].isin(["capacity_blocked", "not_selected_one_order_per_instrument"])]
    s = setup_trades[setup_trades["management"] == mg] if setup_trades is not None and not setup_trades.empty else None
    out = {}
    for st, g in o.groupby("state"):
        rec = {"n": int(len(g))}
        if s is not None:
            m = g.merge(resolved(s), left_on=["instrument", "d", "lineage", "t"],
                        right_on=["instrument", "d", "lineage", "decision_t"])
            rec.update(matched_setup_trades=int(len(m)), **{f"setup_{k}": v for k, v in basic(m, "R_alloc_stress").items()})
        out[st] = rec
    return out


# ====================================================================== criteria
def criteria(protocol, prim_df, eq):
    rd = resolved(prim_df)
    x = rd["R_alloc_stress"].dropna() if rd is not None and not rd.empty else pd.Series(dtype=float)
    boot = protocol["reporting"]["bootstrap"]
    ci = week_block_ci(x.to_numpy(), rd.loc[x.index, "fill_ns"].to_numpy(), boot["reps"], boot["seed"],
                       boot["alpha"]) if len(x) else None
    by_sym = {s: rd.loc[rd["instrument"] == s, "R_alloc_stress"].dropna() if len(x) else pd.Series(dtype=float)
              for s in HD.PRIMARY}
    win, loss = x[x > 0].sum(), x[x <= 0].sum()
    pf = float(win / -loss) if loss < 0 else None
    years = rd.groupby("year")["R_alloc_stress"].sum() if len(x) else pd.Series(dtype=float)
    yrs = {int(y): float(years.get(y, 0.0)) for y in protocol["data"]["years"]}
    dd = eq["allocated"]["chrono_minute_close_drawdown"]
    vals = {"C1_min_trades": int(len(x)), "C2_min_trades_SPY": int(len(by_sym["SPY"])),
            "C3_min_trades_QQQ": int(len(by_sym["QQQ"])),
            "C4_stressed_expectancy_positive": float(x.mean()) if len(x) else None,
            "C5_bootstrap_lower_bound_positive": ci[0] if ci else None, "C6_profit_factor": pf,
            "C7_max_drawdown": float(dd), "C8_profitable_years": int(sum(v > 0 for v in yrs.values())),
            "C9_SPY_positive": float(by_sym["SPY"].mean()) if len(by_sym["SPY"]) else None,
            "C10_QQQ_positive": float(by_sym["QQQ"].mean()) if len(by_sym["QQQ"]) else None}
    out = []
    for c in protocol["credibility_criteria"]["criteria"]:
        v, th = vals[c["id"]], c["threshold"]
        if v is None:
            ok = False
        elif c["id"] == "C7_max_drawdown":
            ok = v <= th
        elif c["id"] in ("C1_min_trades", "C2_min_trades_SPY", "C3_min_trades_QQQ", "C6_profit_factor",
                         "C8_profitable_years"):
            ok = v >= th
        else:
            ok = v > th
        out.append({**c, "value": v, "pass": bool(ok)})
    asp = protocol["aspirational_objectives"]
    wr = float((x > 0).mean()) if len(x) else None
    aspir = {"win_rate": {"value": wr, "target": asp["win_rate"], "met": wr is not None and wr >= asp["win_rate"]},
             "expectancy_R": {"value": vals["C4_stressed_expectancy_positive"], "target": asp["expectancy_R"],
                              "met": vals["C4_stressed_expectancy_positive"] is not None
                              and vals["C4_stressed_expectancy_positive"] >= asp["expectancy_R"]},
             "profit_factor": {"value": pf, "target": asp["profit_factor"], "met": pf is not None and pf >= asp["profit_factor"]},
             "max_drawdown_R": {"value": dd, "target_below": asp["max_drawdown_R_preferred_below"],
                                "met": dd < asp["max_drawdown_R_preferred_below"]},
             "consistency": {"profitable_years": yrs, "SPY": vals["C9_SPY_positive"], "QQQ": vals["C10_QQQ_positive"]}}
    return {"stage": protocol["credibility_criteria"]["stage"], "applies_to": protocol["primary_result"],
            "criteria": out, "all_pass": bool(all(c["pass"] for c in out)), "aspirational": aspir,
            "note": "each criterion reported separately; thresholds frozen in protocol.json before results"}


# ====================================================================== chart sampling
def _rank(seed, cat, tid):
    return hashlib.sha256(f"{seed}|{cat}|{tid}".encode()).hexdigest()


def sample_charts(protocol, runs_df, markets, reserved_sid):
    """Predeclared categories, deterministic hash order, reserved-session windows excluded (counted)."""
    cs = protocol["chart_sampling"]
    seed, n = cs["seed"], cs["n_per_category"]
    sw = 3
    P = runs_df.get("primary/contextual/portfolio_M1")
    S = runs_df.get("primary/contextual/setup")
    Bs = runs_df.get("primary/structural_baseline/setup")
    Po = runs_df.get("orders:primary/contextual/portfolio_M1")
    cands = {}
    if P is not None and not P.empty:
        rp = resolved(P)
        cands["winners"] = rp[rp["R_alloc_stress"] > 0]
        cands["losers"] = rp[rp["R_alloc_stress"] <= 0]
        cands["stop_outs"] = rp[rp["exit_reason"].isin(["stop", "stop_gap"])]
        cands["late_entries"] = rp[pd.to_numeric(rp["entry_bars_from_origin"], errors="coerce") >= 8]
        cands["premature_entries"] = rp[_flag(rp["premature_target_after_stop"])]
    if S is not None and not S.empty:
        rs = resolved(S)
        m0 = rs[rs["management"] == "M0"].set_index("trade_id")
        m1 = rs[rs["management"] == "M1"].set_index("trade_id")
        both = m1.index.intersection(m0.index)
        diff = both[(m1.loc[both, "exit_ns"] != m0.loc[both, "exit_ns"]).to_numpy()]
        cands["management_decisions"] = m1.loc[diff].reset_index()
        taken = set(_key(P)) if P is not None and not P.empty else set()
        miss = rs[(rs["management"] == "M1") & (rs["R_alloc_stress"] > 0) & ~_key(rs).isin(taken)]
        if Bs is not None and not Bs.empty:
            rb = resolved(Bs)
            bonly = rb[(rb["management"] == "M1") & (rb["R_alloc_stress"] > 0) & ~_key(rb).isin(set(_key(rs)))]
            miss = pd.concat([miss.assign(missed_source="setup_not_in_portfolio"),
                              bonly.assign(missed_source="baseline_only_fill")], ignore_index=True)
        cands["missed_opportunities"] = miss
    rows, excl = [], {}
    for cat in cs["categories"]:
        df = cands.get(cat)
        excl[cat] = 0
        if df is None or df.empty:
            continue
        df = df.assign(rank_hash=[_rank(seed, cat, t) for t in df["trade_id"]]).sort_values("rank_hash")
        k = 0
        for t in df.itertuples(index=False):
            M = markets[t.instrument]
            s0 = int(M.tf["15m"].session[int(t.decision_j)])
            if cat == "missed_opportunities":
                s1 = s0 + (sw - 1 if t.horizon == "swing" else 0)
            else:
                s1 = int(M.m1["sid"][min(int(np.searchsorted(M.m1["t"], t.exit_ns)), len(M.m1["t"]) - 1)])
            win = np.arange(max(s0 - 1, 0), s1 + 1)
            if np.isin(win, reserved_sid[t.instrument]).any():
                excl[cat] += 1
                continue
            rows.append({"category": cat, "rank": k + 1, "hash": t.rank_hash, "trade_id": t.trade_id,
                         "instrument": t.instrument, "direction": "long" if t.d == 1 else "short",
                         "pathway": t.pathway, "horizon": t.horizon, "window_first_session": str(M.sess.index[win[0]].date()),
                         "window_last_session": str(M.sess.index[min(win[-1], len(M.sess) - 1)].date()),
                         "decision_t": t.decision_t, "fill_ns": t.fill_ns, "exit_ns": t.exit_ns,
                         "exit_reason": t.exit_reason, "R_alloc_stress": t.R_alloc_stress,
                         "source": getattr(t, "missed_source", None) or ("setup_book" if cat == "management_decisions" else "portfolio_M1")})
            k += 1
            if k >= n:
                break
    return pd.DataFrame(rows), excl


def draw_charts(manifest, markets, out):  # pragma: no cover - plotting
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out.mkdir(parents=True, exist_ok=True)
    for r in manifest.itertuples(index=False):
        M = markets[r.instrument]
        b = M.tf["15m"]
        sd = pd.DatetimeIndex(M.sess.index)
        s0, s1 = sd.get_loc(pd.Timestamp(r.window_first_session)), sd.get_loc(pd.Timestamp(r.window_last_session))
        k = np.nonzero((b.session >= s0) & (b.session <= s1))[0]
        if not len(k):
            continue
        fig, ax = plt.subplots(figsize=(11, 4.5))
        x = np.arange(len(k))
        ax.vlines(x, b.L[k], b.H[k], color="0.4", lw=0.8)
        ax.plot(x, b.C[k], color="0.1", lw=0.9)
        tt = b.end[k]
        for ns_, lab, c in ((r.decision_t, "decision", "tab:blue"), (r.fill_ns, "fill", "tab:green"),
                            (r.exit_ns, "exit", "tab:red")):
            if ns_ is not None and np.isfinite(ns_):
                ax.axvline(int(np.searchsorted(tt, int(ns_))), color=c, lw=0.8, ls="--", label=lab)
        ax.set_title(f"{r.category} #{r.rank}: {r.trade_id} {r.pathway}/{r.horizon} {r.exit_reason} "
                     f"R={r.R_alloc_stress:.2f}", fontsize=8)
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(out / f"{r.category}_{r.rank:02d}_{r.instrument}.png", dpi=90)
        plt.close(fig)


# ====================================================================== pipeline
def _write(rows, path):
    df = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    for c in df.columns:
        if df[c].map(lambda v: isinstance(v, (dict, list, tuple))).any():
            df[c] = df[c].map(lambda v: json.dumps(v, default=str) if isinstance(v, (dict, list, tuple)) else v)
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(path, "wb", mtime=0) as f:
        f.write(df.to_csv(index=False).encode())


def _json(x):
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.floating):
        return float(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return str(x)


AUTH_EVENTS = ("authorization", "window", "renew", "execution_not_filled", "warning_episode")


def run_pipeline(markets, allowed, reserved_sid, cfg, protocol, out, source, provenance=None, benchmarks=None,
                 workers=1, groups=None, charts=True):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    groups = groups or {g: [s for s in syms if s in markets] for g, syms in protocol["runs"]["groups"].items()}
    groups = {g: v for g, v in groups.items() if v}
    (out / "protocol.json").write_text(json.dumps(protocol, indent=1))
    if provenance is not None:
        (out / "provenance.json").write_text(json.dumps(provenance, indent=1, default=_json))
    runs = execute(markets, allowed, reserved_sid, cfg, protocol, groups, workers)
    boot = protocol["reporting"]["bootstrap"]
    summary = {"source": source, "protocol_sha256": hashlib.sha256((out / "protocol.json").read_bytes()).hexdigest(),
               "frozen_candidate": protocol["frozen_candidate"]["commit"], "groups": groups, "runs": {}}
    tdf, curves = {}, {}
    for name, r in runs.items():
        d = out / "runs" / name
        dec = pd.DataFrame(r["decisions"])
        orders = pd.DataFrame(r["orders"])
        ev = pd.DataFrame(r["events"])
        trades = pd.DataFrame(r["trades"])
        tdf[name] = trades
        tdf["orders:" + name] = orders
        _write(dec, d / "decisions.csv.gz")
        _write(orders, d / "orders.csv.gz")
        _write(trades, d / "trades.csv.gz")
        _write(ev, d / "events.csv.gz")
        _write(r["lineages"], d / "opportunities.csv.gz")
        _write(dec[dec["action"] != "enter"] if len(dec) else dec, d / "rejections.csv.gz")
        _write(orders[orders["state"].astype(str).str.startswith("cancelled")] if len(orders) else orders,
               d / "cancellations.csv.gz")
        _write(ev[ev["kind"].astype(str).str.contains("|".join(AUTH_EVENTS))] if len(ev) else ev,
               d / "authorization_history.csv.gz")
        (d / "reach.json").write_text(json.dumps(r["reach"], indent=1, default=_json))
        g, interp, bk = name.split("/")
        mg_list = MGMTS if bk == "setup" else (bk.split("_")[1],)
        rec = {"decision_actions": dec["action"].value_counts().to_dict() if len(dec) else {},
               "wait_branches": dec.loc[dec["action"] == "wait", "branch"].value_counts().to_dict() if len(dec) else {},
               "wait_reasons_top": dec.loc[dec["action"] == "wait", "reason"].value_counts().head(25).to_dict() if len(dec) else {},
               "order_states": orders["state"].value_counts().to_dict() if len(orders) else {},
               "authorization_events": ev.loc[ev["kind"].astype(str).str.contains("|".join(AUTH_EVENTS)), "kind"]
               .value_counts().to_dict() if len(ev) else {},
               "lineage_states": pd.DataFrame(r["lineages"])["state"].value_counts().to_dict() if r["lineages"] else {},
               "duplicates_equivalent_open_position": int((orders["state"] == "equivalent_open_position").sum()) if len(orders) else 0,
               "by_management": {}}
        for mg in mg_list:
            t = trades[trades["management"] == mg] if len(trades) else trades
            eqv, curve = equity(t, markets, cfg)
            if bk != "setup":
                curves[name] = curve
                _write(curve, out / "equity" / f"{name.replace('/', '__')}.csv.gz")
            rec["by_management"][mg] = {
                "stats": book_stats(t, boot), "equity": eqv, "exposure": exposure(t),
                "by": {c: grouped(t, c) for c in protocol["diagnostics"]["groupings"] + ["year"]},
                "measures": measures(t)}
        summary["runs"][name] = rec
    # ---- comparisons
    comp = {}
    for g in groups:
        sc, sb = tdf.get(f"{g}/contextual/setup"), tdf.get(f"{g}/structural_baseline/setup")
        comp[g] = {"contextual_vs_baseline_setup": {
            mg: paired(sc[sc["management"] == mg], sb[sb["management"] == mg], "R_alloc_stress", boot,
                       "contextual", "baseline") for mg in MGMTS} if sc is not None else {}}
        comp[g]["contextual_vs_baseline_portfolio"] = {
            mg: paired(tdf[f"{g}/contextual/portfolio_{mg}"], tdf[f"{g}/structural_baseline/portfolio_{mg}"],
                       "R_alloc_stress", boot, "contextual", "baseline") for mg in MGMTS}
        for interp in INTERPS:
            s = tdf[f"{g}/{interp}/setup"]
            comp[g][f"management_identical_entries_{interp}"] = {
                f"{a}-{b}": paired(s[s["management"] == a] if len(s) else s, s[s["management"] == b] if len(s) else s,
                                   "R_alloc_stress", boot, a, b) for a, b in (("M1", "M0"), ("M2", "M0"), ("M2", "M1"))}
            comp[g][f"portfolio_by_management_{interp}"] = {
                mg: summary["runs"][f"{g}/{interp}/portfolio_{mg}"]["by_management"][mg]["stats"]["allocated"]["R_alloc_stress"]
                for mg in MGMTS}
            comp[g][f"displaced_opportunities_{interp}"] = {
                mg: displaced(tdf[f"orders:{g}/{interp}/portfolio_{mg}"], tdf[f"{g}/{interp}/portfolio_{mg}"], s, mg)
                for mg in MGMTS}
    summary["comparisons"] = comp
    summary["benchmarks"] = {k: {"source": v["source"], "sha256": v["sha256"], "sha256_verified": v["sha256_verified"],
                                 "differences": v["differences"],
                                 "verbatim": {kk: v["data"].get(kk) for kk in protocol["benchmarks"][k]["report_keys"]}}
                             for k, v in (benchmarks or {}).items()}
    # ---- criteria (primary result)
    pr = protocol["primary_result"]
    pname = f"{pr['group']}/{pr['interpretation']}/portfolio_{pr['management']}"
    if pname in tdf:
        prim = tdf[pname]
        eqp = summary["runs"][pname]["by_management"][pr["management"]]["equity"]
        crit = criteria(protocol, prim, eqp)
    else:
        crit = {"criteria": [], "note": "primary group not present in this run"}
    (out / "criteria.json").write_text(json.dumps(crit, indent=1, default=_json))
    summary["criteria"] = crit
    # ---- chart sampling
    man, excl = sample_charts(protocol, tdf, markets, reserved_sid)
    _write(man, out / "chart_review" / "manifest.csv.gz")
    summary["chart_review"] = {"n": int(len(man)), "by_category": man["category"].value_counts().to_dict() if len(man) else {},
                               "excluded_reserved_window": excl, "plan": protocol["chart_sampling"]}
    if charts and len(man):
        draw_charts(man, markets, out / "chart_review" / "charts")
    summary["schema_check"] = check_schemas(out)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=_json))
    (out / "REPORT.md").write_text(report(summary))
    sums = [f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out).as_posix()}"
            for f in sorted(out.rglob("*")) if f.is_file() and f.name != "SHA256SUMS"]
    (out / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    return summary


def check_schemas(out):
    """Every ledger carries the required columns of hist/SCHEMAS.json (empty ledgers excepted)."""
    sch = json.loads((HD.HIST / "SCHEMAS.json").read_text())["ledgers"]
    bad = {}
    for f in sorted(Path(out).rglob("*.csv.gz")):
        name = f.name.replace(".csv.gz", "")
        if name not in sch:
            continue
        try:
            cols = set(pd.read_csv(f, nrows=0).columns)
        except pd.errors.EmptyDataError:
            continue
        if not cols:
            continue
        miss = [c for c in sch[name]["required"] if c not in cols]
        if miss:
            bad[f.relative_to(out).as_posix()] = miss
    return {"ok": not bad, "missing": bad}


def _fmt(v):
    if isinstance(v, float):
        return f"{v:.4f}"
    return str(v)


def report(s):
    L = [f"# SSS C2 historical evaluation report ({s['source']})", "",
         f"Frozen candidate {s['frozen_candidate']}; protocol sha256 {s['protocol_sha256']}.", "",
         "Units: allocated R = P&L / D (worst_risk_D planned at decision); actual R = P&L / A (fill - stop + stress "
         "round trip + market-exit slippage). The two are never mixed. Gross / base / stress cost levels. Underlying-"
         "price R multiples only, not options-premium returns. Diagnostics are associations, not causal evidence.", ""]
    if s["source"] != "historical":
        L += ["**SYNTHETIC FIXTURE RUN: verifies mechanics only; these numbers say nothing about trading "
              "performance.**", ""]
    c = s["criteria"]
    L += ["## Development-stage credibility criteria (primary result; each separately)", "",
          "| Criterion | Rule | Value | Pass |", "|---|---|---|---|"]
    for x in c.get("criteria", []):
        L.append(f"| {x['id']} | {x['rule']} | {_fmt(x['value'])} | {'PASS' if x['pass'] else 'FAIL'} |")
    L += ["", f"Aspirational objectives (not gates): {json.dumps(c.get('aspirational'), default=str)}", ""]
    for name, r in s["runs"].items():
        L += [f"## {name}", "", f"Decision actions {r['decision_actions']}; order states {r['order_states']}; "
              f"duplicates (equivalent open position) {r['duplicates_equivalent_open_position']}.", ""]
        for mg, b in r["by_management"].items():
            st = b["stats"]
            L += [f"### {mg}", "", "| Normalization | Metric | n | win | exp R | PF | total | realized DD | CI95 |",
                  "|---|---|---|---|---|---|---|---|---|"]
            for unit in ("allocated", "actual"):
                for k, v in st[unit].items():
                    if isinstance(v, dict) and v.get("n"):
                        L.append(f"| {unit} | {k} | {v['n']} | {_fmt(v['win_rate'])} | {_fmt(v['expectancy_R'])} | "
                                 f"{_fmt(v['profit_factor'])} | {_fmt(v['total_R'])} | {_fmt(v['realized_drawdown_R'])} | "
                                 f"{v.get('week_block_ci95')} |")
            L += ["", f"Chronological equity: {b['equity']}; exposure {b['exposure']}", ""]
    L += ["## Comparisons", "", "```", json.dumps(s["comparisons"], indent=1, default=str)[:60000], "```", "",
          "## Saved benchmarks (verbatim, checksum verified; different strategies and normalizations)", ""]
    for k, v in s["benchmarks"].items():
        L += [f"- {k}: {v['source']} sha256 {v['sha256']} (verified). Differences: {v['differences']}"]
    L += ["", f"## Chart review sample: {s['chart_review']['by_category']}; excluded (reserved window) "
          f"{s['chart_review']['excluded_reserved_window']}", "", f"Schema check: {s['schema_check']}", ""]
    return "\n".join(L)


# ====================================================================== inputs
def synthetic_markets(n_sessions=60, seeds=(3, 7, 11), reserved_every=9):
    """Long synthetic worlds named SPY, QQQ, IWM on one session table (no market data)."""
    from . import perception as P, synthetic as SY
    cfg = I.load_config()
    sess = SY.session_table("2016-01-04", n_sessions)
    per = SY.bars_per_session(sess)
    markets = {}
    for sym, sd in zip(HD.SYMS, seeds):
        bg = SY.background(int(per.sum()), seed=sd, step=0.18)
        markets[sym] = P.build(sym, SY.expand(bg, sess), sess, cfg)
    reserved = pd.DatetimeIndex(sess.index[reserved_every::reserved_every])
    return markets, sess, reserved, cfg


def prepare(markets, sess, reserved, cfg):
    sw = cfg["execution"]["swing_sessions"]
    allowed = {k: HD.allowed_sessions(sess, reserved, sw) for k in markets}
    rs = np.nonzero(pd.DatetimeIndex(sess.index).isin(reserved))[0]
    return allowed, {k: rs for k in markets}


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--synthetic", metavar="OUT")
    g.add_argument("--historical", metavar="OUT")
    ap.add_argument("--dev", default=None)
    ap.add_argument("--authorized-by", default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--sessions", type=int, default=60, help="synthetic mode only")
    ap.add_argument("--no-charts", action="store_true")
    a = ap.parse_args(argv)
    protocol = HD.load_protocol()
    if a.synthetic:
        if Path(a.synthetic).exists():
            raise HD.SafeguardError(f"output directory {a.synthetic} already exists")
        markets, sess, reserved, cfg = synthetic_markets(a.sessions)
        allowed, rsid = prepare(markets, sess, reserved, cfg)
        bench = HD.load_benchmarks(protocol)
        run_pipeline(markets, allowed, rsid, cfg, protocol, a.synthetic, "synthetic",
                     provenance={"source": "synthetic fixtures (sss.synthetic), no market data",
                                 "sessions": len(sess), "reserved_fixture_sessions": [str(x.date()) for x in reserved]},
                     benchmarks=bench, workers=min(a.workers, 1), charts=not a.no_charts)
        return 0
    prov = HD.preflight(a.dev, a.historical, a.authorized_by)          # pragma: no cover - authorized runs only
    cfg = I.load_config()                                              # pragma: no cover
    sess = HD.sessions()                                               # pragma: no cover
    reserved = HD.reserved_sessions(a.dev)                             # pragma: no cover
    markets, dprov = HD.build_markets(a.dev, HD.SYMS, sess, cfg)       # pragma: no cover
    prov["data"] = dprov                                               # pragma: no cover
    prov["reserved_sessions_in_period"] = int(pd.DatetimeIndex(sess.index).isin(reserved).sum())  # pragma: no cover
    allowed, rsid = prepare(markets, sess, reserved, cfg)              # pragma: no cover
    prov["entry_sessions_allowed"] = {k: int(v.sum()) for k, v in allowed.items()}   # pragma: no cover
    run_pipeline(markets, allowed, rsid, cfg, protocol, a.historical, "historical", provenance=prov,
                 benchmarks=HD.load_benchmarks(protocol), workers=a.workers, charts=not a.no_charts)  # pragma: no cover
    return 0


if __name__ == "__main__":
    sys.exit(main())
