"""B1 V3 external-audit amendment: read-only entry-geometry, structural-recognition, trade-decomposition and accounting
audit. No new configuration is evaluated: decision rows are outcome-blind; outcomes come only from existing executed
ledgers (A0 x R3 = BASE, committed in evidence/c1), re-run only to recover portion exit minutes (checked identical).
Run from research/asps/source: python ../b1v3/ea_audit.py ../b1v3/evidence/ea_audit"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import phase1 as P1  # noqa: E402
import rev  # noqa: E402

MIN = rev.MIN
EPS = 1e-9
BIT = {"swing_1h": 1, "swing_4h": 2, "PD": 4, "PW": 8}


def kinds(b):
    return "+".join(k for k, v in BIT.items() if int(b) & v) or "none"


def opp_index(P):
    return {(s, o["id"]): o for s in P for o in P[s][2]}


def natural(R, close, atr, I):
    stop = I - R["risk"]["stop_buffer_atr"] * atr
    minimum = max(R["risk"]["stop_floor_atr"] * atr, R["risk"]["stop_floor_usd"])
    return {"nat_fail": bool(close - stop <= atr or close - stop < minimum), "nat_fail_floor_only": bool(close - stop < minimum),
            "nat_atr": (close - stop) / atr}


def other_checks(R, zones, close, atr, I, contract):
    """The plan's other two rejections evaluated independently of the natural minimum (same formulas as price_plan)."""
    limit = close + contract.entry_limit_tolerance_per_share
    stop = I - R["risk"]["stop_buffer_atr"] * atr
    risk = limit - stop
    cap = bool(risk > R["risk"]["stop_cap_atr"]["swing"] * atr)
    sig = zones[(zones[:, 0] > close) & (zones[:, 2] >= R["areas"]["significant_strength"])] if len(zones) else zones
    zone = bool(len(sig) and ((sig[:, 0] - limit) < risk).any())
    return {"cap_fail": cap, "zone_fail": zone, "risk_atr": risk / atr, "risk_usd": risk, "cost_R": 0.04 / risk}


def polarity(X, jd, lo, hi, tol):
    """Source polarity of a zone at decision bar jd: which alive raw swings (1h major, 4h context) lie in [lo, hi]."""
    t = X["cx"]["t"].to_numpy()
    out = set()
    for role in ("major", "context"):
        r = X["raw"][role]
        alive = r[(np.searchsorted(t, r["c"].to_numpy(), "left") <= jd)]
        hit = alive[(alive.price >= lo - tol) & (alive.price <= hi + tol)]
        out |= {("H" if v > 0 else "L") for v in hit.type}
    cx = X["cx"]
    for k, tag in (("PDH", "H"), ("PWH", "H"), ("PDL", "L"), ("PWL", "L")):
        v = cx[k].iat[jd]
        if np.isfinite(v) and lo - tol <= v <= hi + tol:
            out.add(tag)
    return "".join(sorted(out)) or "none"


def main(out):
    import b1v2 as B
    import model as F
    from cont import lows5
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    OI = opp_index(P)
    txt = []
    say = lambda *a: (txt.append(" ".join(str(x) for x in a)), print(*a, flush=True))
    ords = pd.read_csv(HERE / "evidence/c1/BASE_setup_orders.csv.gz", float_precision="round_trip")
    base = pd.read_csv(HERE / "evidence/c1/BASE_setup_trades.csv.gz", float_precision="round_trip")
    basep = pd.read_csv(HERE / "evidence/c1/BASE_portfolio_trades.csv.gz", float_precision="round_trip")

    # ============================================================ 1. entry geometry (natural-risk minimum)
    say("== 1. Entry geometry: natural-risk minimum (close - (I - 0.05 ATR_q) > ATR_q) on immediate breakouts")
    say("risk params:", R["risk"], "| break buffer", R["structure"]["break_buffer_atr"], "| max extension", R["entry"]["max_extension_atr"])
    planned = ords[ords.state.isin(["qualification_rejected", "order_filled", "order_canceled"])].copy()
    rows = []
    for r in planned.itertuples():
        X = P[r.instrument][0]
        cx = X["cx"]
        o = OI[r.instrument, r.opp]
        k, q = int(o["j0"]), int(r.jd)
        Ak, Aq = float(cx.A.iat[k]), float(r.atr)
        edge = float(o["level"])
        nat = natural(R, r.trigger_close, Aq, r.I)
        oc = other_checks(R, X["zones"][q], r.trigger_close, Aq, r.I, C)
        rows.append({"instrument": r.instrument, "opp": r.opp, "t": r.t, "state": r.state, "reason": r.reason, "area": o["area"],
                     "k": k, "jd": q, "bars_after_breakout": q - k, "edge": edge, "T": r.T, "I": r.I,
                     "I_eq_edge_minus_025Ak": bool(abs(r.I - (edge - 0.25 * Ak)) < 1e-6),
                     "breakout_close_above_edge_atr": (cx.C.iat[k] - edge) / Ak, "T_above_edge_atr": (r.T - edge) / Aq,
                     "trigger_close_above_edge_atr": (r.trigger_close - edge) / Aq, "ext_atr": (r.trigger_close - r.T) / Aq,
                     "required_close_above_edge_atr": 0.95 - 0.25 * Ak / Aq, "Ak_over_Aq": Ak / Aq,
                     "close_minus_e20_atr": (r.trigger_close - cx.e20.iat[q]) / Aq, "year": pd.Timestamp(r.session).year, **nat, **oc})
    G = pd.DataFrame(rows)
    G.to_csv(out / "geometry_rows.csv.gz", index=False)
    say("planned A0 decision rows:", len(G), "| all immediate rows have I = edge - 0.25*ATR_k:", bool(G.I_eq_edge_minus_025Ak.all()))
    say("recomputed natural-minimum flag agrees with the engine reason on every row:",
        bool((G.nat_fail == (G.reason == "decision risk at or under natural minimum")).all()),
        "| engine natural rejections:", int((G.reason == "decision risk at or under natural minimum").sum()), "| recomputed:", int(G.nat_fail.sum()))
    say("required trigger close above the broken edge (ATR_q) = 0.95 - 0.25*ATR_k/ATR_q: median",
        round(G.required_close_above_edge_atr.median(), 3), "IQR", G.required_close_above_edge_atr.quantile([.25, .75]).round(3).tolist(),
        "| floor-only failures:", int((G.nat_fail_floor_only & ~((G.trigger_close_above_edge_atr) <= G.required_close_above_edge_atr)).sum()))
    say("trigger close above edge, passing vs failing natural (median ATR):", G.groupby("nat_fail").trigger_close_above_edge_atr.median().round(3).to_dict())
    say("by area kind (rows, natural failures):", G.groupby("area").nat_fail.agg(["size", "sum"]).to_dict("index"))
    feas = G.assign(T_room=G.T_above_edge_atr + 0.5)
    say("rows where the breakout-bar high T + max extension cannot reach the required close (structurally impossible on that row):",
        int((feas.T_room <= feas.required_close_above_edge_atr).sum()), "of", len(feas))
    nf = G[G.nat_fail]
    say("natural-rejected rows that would ALSO fail cap or zone (independent formulas):", int((nf.cap_fail | nf.zone_fail).sum()), "of", len(nf),
        "| cap:", int(nf.cap_fail.sum()), "zone:", int(nf.zone_fail.sum()))
    clean = nf[~nf.cap_fail & ~nf.zone_fail]
    say("natural-only rejections (no other plan failure):", len(clean), "rows,", clean.opp.nunique(), "opportunities; by year",
        dict(Counter(clean.year)), "| by area", dict(Counter(clean.area)))
    say("  their planned risk: median", round(clean.risk_atr.median(), 3), "ATR, $", round(clean.risk_usd.median(), 3),
        "| min", round(clean.risk_atr.min(), 3), "ATR | cost >= 10% of risk:", int((clean.cost_R >= .10).sum()),
        "| below the $0.20/0.4 ATR floor:", int(clean.nat_fail_floor_only.sum()))
    say("  their trigger close above edge: median", round(clean.trigger_close_above_edge_atr.median(), 3), "ATR; EMA20 distance median",
        round(clean.close_minus_e20_atr.median(), 3), "ATR (displacement requires >= 0.5)")
    # opportunity paths: first planned row natural-rejected, then filled later?
    filled = base.set_index(["instrument", "opp"])
    paths = []
    for (s, o_), g in G.sort_values("t").groupby(["instrument", "opp"]):
        first = g.iloc[0]
        f = (s, o_) in filled.index
        rej_before = g[(g.t < (filled.loc[(s, o_), "t"] if f else np.inf)) & g.nat_fail]
        paths.append({"instrument": s, "opp": o_, "first_nat_fail": bool(first.nat_fail), "filled": f, "nat_rejections_before_fill": len(rej_before),
                      "delay_min": (filled.loc[(s, o_), "t"] - rej_before.t.min()) / MIN if f and len(rej_before) else None,
                      "close_above_edge_first": first.trigger_close_above_edge_atr,
                      "close_above_edge_at_fill_row": g[g.t == filled.loc[(s, o_), "t"]].trigger_close_above_edge_atr.iat[0] if f and (g.t == filled.loc[(s, o_), "t"]).any() else None,
                      "net_R": filled.loc[(s, o_), "net_R"] if f else None, "year": int(first.year)})
    PA = pd.DataFrame(paths)
    PA.to_csv(out / "opportunity_paths.csv.gz", index=False)
    d = PA[PA.filled & (PA.nat_rejections_before_fill > 0)]
    nd = PA[PA.filled & (PA.nat_rejections_before_fill == 0)]
    say("opportunities reaching the plan:", len(PA), "| first row natural-rejected:", int(PA.first_nat_fail.sum()),
        "| of those never filled:", int((PA.first_nat_fail & ~PA.filled).sum()))
    say("filled trades delayed by >= 1 earlier natural rejection:", len(d), "| median delay", d.delay_min.median(), "min",
        "| close above edge first vs at fill row (median ATR):", round(d.close_above_edge_first.median(), 3), "->", round(d.close_above_edge_at_fill_row.median(), 3))
    say("  executed outcomes (A0 x R3, descriptive): delayed n", len(d), "net", round(d.net_R.sum(), 2), "profitable", round((d.net_R > 0).mean(), 3),
        "| not delayed n", len(nd), "net", round(nd.net_R.sum(), 2), "profitable", round((nd.net_R > 0).mean(), 3))
    # overlap with displacement / momentum on all candle-accepted EMA-free rows
    allr, _ = rev.intents(R, R3, P, False)
    ov = []
    for r in allr:
        X = P[r["instrument"]][0]
        o = OI.get((r["instrument"], r["opp"]))
        if o is None:
            continue
        ov.append({"nat_fail": natural(R, r["trigger_close"], r["atr"], r["I"])["nat_fail"], "disp_fail": not r["ema_disp"],
                   "mom_fail": (not r["ema_mom"]) or r["ema_warm"], "above_edge": (r["trigger_close"] - o["level"]) / r["atr"]})
    OV = pd.DataFrame(ov)
    say("overlap on", len(OV), "candle-accepted rows (EMA-free intents): natural x displacement crosstab\n" + pd.crosstab(OV.nat_fail, OV.disp_fail).to_string())
    say("natural x momentum crosstab\n" + pd.crosstab(OV.nat_fail, OV.mom_fail).to_string())

    # ============================================================ 2. structural recognition (A0 x R3 executed trades)
    say("\n== 2. Structural recognition (A0 x R3 setup book, 153 trades; descriptive)")
    ss = R["areas"]["significant_strength"]
    st = []
    for r in base.itertuples():
        X = P[r.instrument][0]
        o = OI[r.instrument, r.opp]
        k = int(o["j0"])
        A = float(X["cx"].A.iat[k])
        z = X["zones"][k - 1]
        zrow = z[(np.abs(z[:, 1] - o["level"]) < 1e-9)] if o["area"] == "zone" else np.zeros((0, 4))
        lo, hi = (zrow[0, 0], zrow[0, 1]) if len(zrow) else (o["level"], o["level"])
        pol = polarity(X, k - 1, lo, hi, 1e-6) if o["area"] == "zone" else "trendline"
        cx = X["cx"]
        # previously violated: a 15m close above the edge within the prior 5 sessions before the breakout bar
        sess = cx.session.to_numpy()
        us = np.unique(sess[:k])
        us = us[us < sess[k]]
        prior = np.flatnonzero((sess < sess[k]) & (sess >= us[-5])) if len(us) >= 5 else np.flatnonzero(sess < sess[k])
        violated = bool((cx.C.to_numpy()[prior] > o["level"]).any()) if len(prior) else False
        # range-boundary vs internal: is there any significant zone above the edge within 1 ATR? (overhead resistance)
        above = z[(z[:, 0] > hi) & (z[:, 2] >= ss)]
        gap_next = (above[:, 0].min() - hi) / A if len(above) else np.inf
        # controlling high: distance of the edge below the highest 1h swing high alive in the last 30 sessions
        mj = X["raw"]["major"]
        alive = mj[(mj.type > 0) & (np.searchsorted(cx.t.to_numpy(), mj.c.to_numpy(), "left") <= k - 1)]
        alive = alive[alive.c >= cx.t.iat[max(0, k - 26 * 30)]]
        ctrl = alive.price.max() if len(alive) else np.nan
        # 1h/4h swing confirmation delay (extreme to confirmation, minutes) for the latest confirmed major swing
        last = mj[np.searchsorted(cx.t.to_numpy(), mj.c.to_numpy(), "left") <= k - 1].tail(1)
        delay = float(((last.c - last.e) / MIN).iat[0]) if len(last) and "e" in last else np.nan
        st.append({"instrument": r.instrument, "opp": r.opp, "area": o["area"], "kinds": kinds(o["kinds"]), "strength": o["strength"],
                   "polarity": pol, "violated_prior_5_sessions": violated, "next_sig_zone_above_atr": gap_next,
                   "edge_below_ctrl_high_atr": (ctrl - o["level"]) / A if np.isfinite(ctrl) else np.nan,
                   "st1h": cx.st1h.iat[int(r.jd)], "st4h": cx.st4h.iat[int(r.jd)], "major_swing_confirm_delay_min": delay,
                   "net_R": r.net_R, "tp1": bool(r.target_hit) if hasattr(r, "target_hit") else None, "mfe_R": r.mfe_R, "year": pd.Timestamp(r.session).year})
    S = pd.DataFrame(st)
    S.to_csv(out / "structure_a0_r3.csv.gz", index=False)
    agg = lambda g: pd.Series({"n": len(g), "net_R": round(g.net_R.sum(), 2), "profitable": round((g.net_R > 0).mean(), 3), "mfe_lt_025": int((g.mfe_R < .25).sum())})
    for c in ("area", "kinds", "polarity", "violated_prior_5_sessions"):
        say(f"by {c}:\n" + S.groupby(c).apply(agg).to_string())
    S["overhead"] = pd.cut(S.next_sig_zone_above_atr, [-1, 1, 2, np.inf], labels=["<1 ATR", "1-2 ATR", ">2 ATR/none"])
    S["ctrl"] = pd.cut(S.edge_below_ctrl_high_atr, [-np.inf, 0.01, 2, np.inf], labels=["at/above 30-session high", "within 2 ATR below", ">2 ATR below (internal)"])
    say("by next significant area above the broken edge:\n" + S.groupby("overhead", observed=True).apply(agg).to_string())
    say("by position vs the 30-session 1h controlling swing high:\n" + S.groupby("ctrl", observed=True).apply(agg).to_string())
    say("1h major swing confirmation delay (extreme -> confirmation, minutes): median", S.major_swing_confirm_delay_min.median())
    for bk, x in (("setup", base), ("portfolio", basep)):
        x = x.assign(st1h=[P[r.instrument][0]["cx"].st1h.iat[int(r.jd)] for r in x.itertuples()])
        say(f"st1h cohort [{bk}]:", x.groupby("st1h").net_R.agg(["size", "sum"]).round(2).to_dict("index"))

    # ============================================================ 3. trade decomposition (A0 x R3)
    say("\n== 3. Trade decomposition (A0 x R3)")
    from rev_run import attach  # noqa: F401
    import b1v2 as B2
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    sym_of = {id(P[s][1]): s for s in P}
    ia, pre = B2.intents_a(R, R3, P)
    dec = {}
    for bk, ref in (("setup", base), ("portfolio", basep)):
        legs = {}
        with rev.managed("R3", legs, sym_of, refs):
            tr, led = B2.replay(R, P, C, ia, pre, bk == "portfolio")
        x = P1.diagnostics(tr, P, C)
        assert len(x) == len(ref) and all((x[c].to_numpy() == ref[c].to_numpy()).all() for c in P1.COLS)
        rows = []
        for r in x.itertuples():
            X, m = P[r.instrument][0], P[r.instrument][1]
            cx = X["cx"]
            o = OI[r.instrument, r.opp]
            k = int(o["j0"])
            Pp, log = legs[r.instrument, r.e]
            s0 = int(m["sid"][r.e])
            tp1_x = Pp[0]["xi"] if str(Pp[0]["why"]).startswith("target") else None
            last_x = max(p["xi"] for p in Pp)
            pre_end = tp1_x if tp1_x is not None else last_x
            ovn_pre = bool(m["sid"][pre_end] != s0)
            ovn_post = bool(tp1_x is not None and m["sid"][last_x] != m["sid"][tp1_x])
            gapl = sum(p["w"] * max(0.0, (p["stop"] - p["px"]) - C.market_exit_slippage_per_share) / r.risk for p in Pp if p["why"] == "stop_gap")
            act_risk = r.fill - r.stop
            act_R = (r.exit - r.fill) / act_risk
            rows.append({"instrument": r.instrument, "opp": r.opp, "year": pd.Timestamp(r.session).year,
                         "breakout_close_above_edge_atr": (cx.C.iat[k] - o["level"]) / cx.A.iat[k],
                         "trigger_close_above_edge_atr": (r.trigger_close - o["level"]) / r.atr, "fill_above_edge_atr": (r.fill - o["level"]) / r.atr,
                         "trigger_minus_e20_atr": (r.trigger_close - cx.e20.iat[int(r.jd)]) / r.atr,
                         "min_breakout_close_to_fill": (r.fill_ns - int(cx.t.iat[k])) / MIN,
                         "planned_risk_atr": r.risk / r.atr, "actual_risk_atr": act_risk / r.atr, "actual_over_planned": act_risk / r.risk,
                         "rr_fill_to_tp1": (r.target - r.fill) / act_risk, "gross_R": r.R, "base_cost_R": C.base_round_trip_per_share / r.risk,
                         "stress_cost_R": C.stress_round_trip_per_share / r.risk, "net_R": r.net_R,
                         "net_R_actual_risk": act_R - C.stress_round_trip_per_share / act_risk,
                         "overnight_pre_tp1": ovn_pre, "overnight_post_tp1": ovn_post, "adverse_gap_R": gapl, "mfe_R": r.mfe_R, "mae_R": r.mae_R,
                         "tp1": tp1_x is not None, "why": r.why})
        D = pd.DataFrame(rows)
        D.to_csv(out / f"decomposition_{bk}.csv.gz", index=False)
        dec[bk] = D
        say(f"[{bk}] n={len(D)} gross {D.gross_R.sum():+.2f}R, base costs {D.base_cost_R.sum():.2f}R, stressed costs {D.stress_cost_R.sum():.2f}R, net {D.net_R.sum():+.2f}R"
            f" | net on actual fill risk {D.net_R_actual_risk.sum():+.2f}R")
        say(f"  medians: breakout close above edge {D.breakout_close_above_edge_atr.median():.3f} ATR, trigger {D.trigger_close_above_edge_atr.median():.3f}, "
            f"fill {D.fill_above_edge_atr.median():.3f}; trigger-EMA20 {D.trigger_minus_e20_atr.median():.3f} ATR; breakout close -> fill {D.min_breakout_close_to_fill.median():.0f} min")
        say(f"  planned risk {D.planned_risk_atr.median():.3f} ATR, actual {D.actual_risk_atr.median():.3f} ATR (actual/planned median {D.actual_over_planned.median():.3f}, min {D.actual_over_planned.min():.3f}); "
            f"fill->TP1 reward:risk median {D.rr_fill_to_tp1.median():.3f}")
        for c in ("overnight_pre_tp1", "overnight_post_tp1"):
            say(f"  {c}:", D.groupby(c).net_R.agg(["size", "sum"]).round(2).to_dict("index"))
        say(f"  adverse gap loss beyond the stop: {D.adverse_gap_R.sum():.2f}R over {int((D.adverse_gap_R > 0).sum())} trades")
        say(f"  stressed cost as % of planned risk by year x instrument (mean):\n" + (100 * D.pivot_table(index="year", columns="instrument", values="stress_cost_R", aggfunc="mean")).round(2).to_string())
    D = dec["setup"]
    D["fast_fail"] = D.mfe_R < .25
    cols = ["breakout_close_above_edge_atr", "trigger_close_above_edge_atr", "fill_above_edge_atr", "trigger_minus_e20_atr",
            "min_breakout_close_to_fill", "planned_risk_atr"]
    say("fast-failing (MFE < 0.25R) vs others, decision-time medians:\n" + D.groupby("fast_fail")[cols].median().round(3).T.to_string())
    # initial stop vs genuine invalidation: original-stop exits before TP1
    so = []
    for r in base.itertuples():
        if not str(r.why).startswith(("stop", "stop_gap")):
            continue
        X, m = P[r.instrument][0], P[r.instrument][1]
        cx = X["cx"]
        o = OI[r.instrument, r.opp]
        t15, C15 = cx.t.to_numpy(), cx.C.to_numpy()
        i0 = int(np.searchsorted(t15, r.fill_ns, "right"))
        i1 = int(np.searchsorted(t15, r.exit_t, "left"))
        lost_edge = bool((C15[i0:i1 + 1] < o["level"]).any())
        s0 = int(m["sid"][r.e])
        end = int(m["flat"][min(s0 + 2, len(m["flat"]) - 1)])
        later = bool((m["high"][int(r.xi) + 1:end] >= r.target + .01).any())
        so.append({"opp": r.opp, "boundary_lost_on_15m_close_before_stop": lost_edge, "tp1_reached_later_in_window": later})
    SO = pd.DataFrame(so)
    say("initial-stop exits:", len(SO), "| broken boundary lost on a 15m close before the stop:", int(SO.boundary_lost_on_15m_close_before_stop.sum()),
        "| stop hit while the boundary held on closes:", int((~SO.boundary_lost_on_15m_close_before_stop).sum()),
        "| of those, TP1 price reached later in the window:", int((~SO.boundary_lost_on_15m_close_before_stop & SO.tp1_reached_later_in_window).sum()))
    # portfolio capacity exclusions
    ks = base.set_index(["instrument", "opp"]).index
    kp = basep.set_index(["instrument", "opp"]).index
    ex = base[~ks.isin(kp)]
    say("setup trades excluded from the portfolio by capacity:", len(ex), "net", round(ex.net_R.sum(), 2), "by year",
        ex.net_R.groupby(pd.DatetimeIndex(ex.session).year).sum().round(2).to_dict(), "| portfolio-only trades:", int((~kp.isin(ks)).sum()))

    # ============================================================ 4. accounting and initialization
    say("\n== 4. Accounting and initialization")
    for s in P:
        cx = P[s][0]["cx"]
        stv = cx.st15
        firstc = cx.session[~stv.isin(["warmup", "unavailable"])].iat[0]
        say(f"{s}: data starts {cx.session.iat[0].date()}; 15m EMA warm-up ends {cx.session[~cx.warm.astype(bool)].iat[0].date()}; "
            f"EMA-classifier first classified state {pd.Timestamp(firstc).date()} (250-session trailing window, spec rule 10)")
        nz = pd.Series([int((z[:, 2] >= ss).sum()) if len(z) else 0 for z in P[s][0]["zones"]], index=pd.DatetimeIndex(cx.session))
        say(f"  significant zones per 15m bar, mean by quarter (2016 vs later):", nz.groupby(nz.index.to_period("Q")).mean().round(2).head(6).to_dict(),
            "... 2017+ mean", round(nz[nz.index.year >= 2017].mean(), 2))
    rs = set(pd.DatetimeIndex(reserved).date)
    xs = []
    for bk, x in (("setup", base), ("portfolio", basep)):
        ex_sess = {pd.Timestamp(int(t), tz="UTC").tz_convert("America/New_York").date() for t in x.exit_t}
        xs.append((bk, len(ex_sess & rs)))
    say("exits on reserved sessions (setup, portfolio):", xs, "| fills on reserved sessions: 0 (asserted in every run)")
    say("planned-R vs actual-fill-R totals (setup):", round(dec["setup"].net_R.sum(), 2), "vs", round(dec["setup"].net_R_actual_risk.sum(), 2),
        "| sizing: one planned-risk unit per trade, planned risk = anchor limit (close + $0.02) - stop; actual risk = fill - stop (fill can be up to the cap close + 0.25 planned risk)")
    say("decision-time snapshots: plan_for receives X['zones'][jd] (b1v2.replay line 280); targets_for uses the same zones[jd]")
    (out / "audit.txt").write_text("\n".join(txt) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
