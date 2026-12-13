"""Per-trade descriptive features for executed R3 trades (read-only). Shared by conc_audit.py and n_run.py so the
concentration audit and the Configuration N diagnostics use one set of definitions (N_SPEC.md §6)."""
import numpy as np
import pandas as pd

MIN = 60 * 10**9
BANDS = ("<5%", "5-<10%", ">=10%")


def band(cost_frac):
    return BANDS[0] if cost_frac < .05 else (BANDS[1] if cost_frac < .10 else BANDS[2])


CATS = ("1 pre-TP1 failure, same session", "2 pre-TP1, held overnight, no TP1", "3 TP1 only (single target, no runner)",
        "4 TP1, remainder closed: no valid structural stop", "5 TP1, runner closed in the TP1 session",
        "6 TP1, runner held overnight after TP1", "7 other (fill beyond stop)")


def features(x, legs, P, OI, C):
    """x: trades (phase1.diagnostics + rev_run.attach); legs: {(sym, e): (portions, log)} from rev.managed."""
    rows = []
    slip = C.market_exit_slippage_per_share
    for r in x.itertuples():
        X, m = P[r.instrument][0], P[r.instrument][1]
        cx = X["cx"]
        o = OI[r.instrument, r.opp]
        k = int(o["j0"])
        Pp, log = legs[r.instrument, int(r.e)]
        s0 = int(m["sid"][int(r.e)])
        whys = [str(p["why"]) for p in Pp]
        tp1 = whys[0].startswith("target")
        tp1_x = Pp[0]["xi"] if tp1 else None
        last_x = max(p["xi"] for p in Pp)
        ovn_pre = bool(m["sid"][tp1_x if tp1 else last_x] != s0)
        ovn_post = bool(tp1 and m["sid"][last_x] != m["sid"][tp1_x])
        # incremental overnight P&L: portions still open at the entry session's scheduled-close bar, measured against a
        # market exit there (open - slippage). Positive = holding overnight beat flattening at the entry-session close.
        kf = int(m["flat"][s0])
        mark = float(m["open"][kf]) - slip
        inc = sum(p["w"] * (p["px"] - mark) / r.risk for p in Pp if p["xi"] > kf) if last_x > kf else 0.0
        # post-TP1 incremental: runner portions open at the close of the TP1 session, vs a market exit there
        inc_post = 0.0
        if tp1:
            kf1 = int(m["flat"][int(m["sid"][tp1_x])])
            mark1 = float(m["open"][kf1]) - slip
            inc_post = sum(p["w"] * (p["px"] - mark1) / r.risk for p in Pp if p["xi"] > kf1)
        gap = sum(p["w"] * max(0.0, (p["stop"] - p["px"]) - slip) / r.risk for p in Pp if p["why"] == "stop_gap")
        initial_stop = (not tp1) and all(w in ("stop", "stop_gap") for w in whys)
        structural = tp1_later = None
        if initial_stop:
            t15, C15 = cx.t.to_numpy(), cx.C.to_numpy()
            i0 = int(np.searchsorted(t15, r.fill_ns, "right"))
            i1 = int(np.searchsorted(t15, r.exit_t, "left"))
            structural = bool((C15[i0:i1 + 1] < o["level"]).any())
            end = int(m["flat"][min(s0 + 2, len(m["flat"]) - 1)])
            tp1_later = bool((m["high"][int(r.xi) + 1:end] >= r.target + .01).any())
        if whys[0] == "fill_beyond_stop_unwind":
            cat = CATS[6]
        elif not tp1:
            cat = CATS[1] if ovn_pre else CATS[0]
        elif len(Pp) == 1:
            cat = CATS[2]
        elif ovn_post:
            cat = CATS[5]
        elif all(w == "runner_closed_no_valid_stop" for w in whys[1:]):
            cat = CATS[3]
        else:
            cat = CATS[4]
        cf = C.stress_round_trip_per_share / r.risk
        act = r.fill - r.stop
        rows.append({"instrument": r.instrument, "opp": r.opp, "year": pd.Timestamp(r.session).year, "category": cat,
                     "gross_R": r.gross_R, "base_net_R": r.base_R, "net_R": r.net_R, "stress_cost_frac": cf, "friction_band": band(cf),
                     "mfe_R": r.mfe_R, "mae_R": r.mae_R, "tp1": tp1, "tp2": len(Pp) > 1 and whys[1].startswith("target"),
                     "tp3": len(Pp) > 2 and whys[2].startswith("target"), "n_targets": len(Pp),
                     "initial_stop": initial_stop, "structural_failure": structural, "tp1_price_later": tp1_later,
                     "hold_min": (r.exit_t - r.fill_ns) / MIN, "overnight_pre_tp1": ovn_pre, "overnight_post_tp1": ovn_post,
                     "overnight_any": bool(m["sid"][last_x] != s0), "overnight_incremental_R": inc, "post_tp1_overnight_incremental_R": inc_post,
                     "adverse_gap_R": gap, "scheduled_exit": "scheduled_open" in whys,
                     "breakout_close_above_edge_atr": (cx.C.iat[k] - o["level"]) / cx.A.iat[k],
                     "trigger_close_above_edge_atr": (r.trigger_close - o["level"]) / r.atr, "fill_above_edge_atr": (r.fill - o["level"]) / r.atr,
                     "planned_risk_atr": r.risk / r.atr, "actual_over_planned": act / r.risk,
                     "net_R_actual_risk": (r.exit - r.fill) / act - C.stress_round_trip_per_share / act,
                     "area": o["area"], "exit_t": int(r.exit_t), "session": r.session})
    return pd.DataFrame(rows)


def summarize(d):
    if not len(d):
        return {"n": 0}
    w, l = d.net_R[d.net_R > 0], d.net_R[d.net_R <= 0]
    ist = d[d.initial_stop]
    return {"n": int(len(d)), "gross_R": round(float(d.gross_R.sum()), 3), "base_net_R": round(float(d.base_net_R.sum()), 3),
            "net_R": round(float(d.net_R.sum()), 3), "exp_gross": round(float(d.gross_R.mean()), 4), "exp_base": round(float(d.base_net_R.mean()), 4),
            "exp_net": round(float(d.net_R.mean()), 4), "profitable_pct": round(float((d.net_R > 0).mean()), 3),
            "pf_net": round(float(w.sum() / -l.sum()), 3) if l.sum() < 0 else None,
            "avg_win": round(float(w.mean()), 3) if len(w) else None, "avg_loss": round(float(l.mean()), 3) if len(l) else None,
            "tp1_pct": round(float(d.tp1.mean()), 3), "mfe_median": round(float(d.mfe_R.median()), 3), "mae_median": round(float(d.mae_R.median()), 3),
            "never_025R_pct": round(float((d.mfe_R < .25).mean()), 3), "never_05R_pct": round(float((d.mfe_R < .5).mean()), 3),
            "initial_stops": int(len(ist)), "initial_stop_pct": round(float(len(ist) / len(d)), 3),
            "structural_failures": int(ist.structural_failure.sum()) if len(ist) else 0,
            "ordinary_corrections": int((~ist.structural_failure.astype(bool)).sum()) if len(ist) else 0,
            "ordinary_then_tp1_price": int((~ist.structural_failure.astype(bool) & ist.tp1_price_later.astype(bool)).sum()) if len(ist) else 0,
            "hold_min_median": round(float(d.hold_min.median()), 1), "overnight_incremental_R": round(float(d.overnight_incremental_R.sum()), 3),
            "post_tp1_overnight_incremental_R": round(float(d.post_tp1_overnight_incremental_R.sum()), 3),
            "adverse_gap_R": round(float(d.adverse_gap_R.sum()), 3), "stress_cost_R": round(float(d.gross_R.sum() - d.net_R.sum()), 3),
            "base_cost_R": round(float(d.gross_R.sum() - d.base_net_R.sum()), 3),
            "stress_cost_frac_median": round(float(d.stress_cost_frac.median()), 4),
            "trigger_close_above_edge_median": round(float(d.trigger_close_above_edge_atr.median()), 3),
            "fill_above_edge_median": round(float(d.fill_above_edge_atr.median()), 3),
            "breakout_close_above_edge_median": round(float(d.breakout_close_above_edge_atr.median()), 3),
            "planned_risk_atr_median": round(float(d.planned_risk_atr.median()), 3),
            "actual_over_planned_median": round(float(d.actual_over_planned.median()), 3),
            "net_R_actual_risk": round(float(d.net_R_actual_risk.sum()), 3)}


def by(d, col):
    return {str(k): summarize(g) for k, g in d.groupby(col, sort=True)}
