"""HCR evaluation (hcr_contract.json). Modes:
  feasibility  outcome-blind: funnel (daily trend, daily context, intraday corrections, triggers, statuses), executable setups
               per period/year/direction/instrument, the same rules without daily context, frozen per-period gate.
  evaluate     single run, only if the frozen feasibility protocol authorises it: 2016-2021, 2022-2024, 2016-2024; combined
               and per-direction books (gross, base, stressed), criteria and tiers, matched random controls, the comparison
               without daily context, directional forward moves, environment, MFE/MAE, exits, diagnostics.
Holdout 2025-present is never read."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import hcr

sys.path.insert(0, str(hcr.ASPS / "fbr"))
import fbr_eval as FE  # noqa: E402  (frozen metrics helpers: stats, boot, boot_diff, months, fwd, diag_context, diagnostics)

HERE = Path(__file__).resolve().parent
CON = json.loads((HERE / "hcr_contract.json").read_text())
EVF = HERE / "evidence/feasibility"
EVE = HERE / "evidence/evaluation"
PERIODS = {"2016-2021": list(range(2016, 2022)), "2022-2024": [2022, 2023, 2024], "2016-2024": list(range(2016, 2025))}
NS = hcr.NS_MIN


def strip(g):
    return {k: v for k, v in g.items() if k != "_m"}


def frame(sigs):
    return pd.DataFrame([hcr.realize(strip(g), g["_m"]) for g in sigs])


def intraday_correction_sessions(J):
    """Per session: a genuine intraday correction (P - Lc >= 0.40 ATR_d) is present at some bar ending inside the window."""
    b = J.b5
    out = np.zeros(len(J.sess), bool)
    for s in np.flatnonzero(J.eligible):
        A = J.atr_d[s - 1]
        if not np.isfinite(A):
            continue
        early = (J.t_close[s] - J.t_open[s]) < 390 * NS
        w_hi = J.t_open[s] + (hcr.P["win_last_end_min_early"] if early else hcr.P["win_last_end_min"]) * NS
        Pv, Lc = -np.inf, np.inf
        for j in range(J.f5[s], J.l5[s] + 1):
            if b["t1"][j] > w_hi:
                break
            if b["h"][j] > Pv:
                Pv, Lc = b["h"][j], np.inf
                continue
            Lc = min(Lc, b["l"][j])
            if Pv - Lc >= hcr.P["intraday_depth_atr"] * A:
                out[s] = True
                break
    return out


def gate(ex, name, years):
    per_year = {int(y): int((ex["year"] == y).sum()) for y in years}
    need = {"2016-2021": 150, "2022-2024": 75, "2016-2024": 225}[name]
    ok = len(ex) >= need and min(per_year.values()) >= 15
    return per_year, need, ("PASS" if ok else "INFEASIBLE")


# ===================================================================== feasibility
def feasibility():
    if (EVF / "feasibility.json").exists():
        sys.exit("HCR feasibility already recorded")
    insts, n_ref = hcr.load_all()
    ctxs = {s: hcr.contexts(I) for s, I in insts.items()}
    S = frame(hcr.all_signals(insts, "nocontext", ctxs=ctxs))
    yrs = {s: I.sess.index.year.to_numpy() for s, I in insts.items()}
    funnel_sessions = {}
    for sym, I in insts.items():
        bull, bear, both = ctxs[sym]
        ic = {"bull": intraday_correction_sessions(I), "bear": intraday_correction_sessions(hcr.fbr.mirror(I))}
        for d, c in (("bull", bull), ("bear", bear)):
            for name, years in PERIODS.items():
                k = I.eligible & np.isin(yrs[sym], years)
                ctx_ok = c["ok"] & ~both
                f = funnel_sessions.setdefault(name, {}).setdefault(d, {"eligible": 0, "daily_trend_D1": 0, "daily_context": 0,
                                                                         "intraday_correction_all": 0, "intraday_correction_in_context": 0})
                f["eligible"] += int(k.sum())
                f["daily_trend_D1"] += int((k & c["d1"]).sum())
                f["daily_context"] += int((k & ctx_ok).sum())
                f["intraday_correction_all"] += int((k & ic[d]).sum())
                f["intraday_correction_in_context"] += int((k & ctx_ok & ic[d]).sum())
    out = {"reserved_sessions_2022_2024_count": n_ref, "periods": {}}
    for name, years in PERIODS.items():
        Sp = S[S["year"].isin(years)]
        H = Sp[Sp["ctx_aligned"]]
        ex = H[H["status"] == "entry_ok"]
        per_year, need, cls = gate(ex, name, years)
        nc_ex = Sp[Sp["status"] == "entry_ok"]
        out["periods"][name] = {
            "classification": cls + (" (descriptive)" if name == "2016-2024" else ""),
            "required_total": need, "required_per_year": 15, "executable": int(len(ex)), "per_year": per_year,
            "per_direction": ex["direction"].value_counts().to_dict(), "per_instrument": ex["sym"].value_counts().to_dict(),
            "per_direction_year": {d: g["year"].value_counts().sort_index().to_dict() for d, g in ex.groupby("direction")},
            "triggers": int(len(H)), "status_counts": H["status"].value_counts().to_dict(),
            "status_by_direction": {d: g["status"].value_counts().to_dict() for d, g in H.groupby("direction")},
            "t1_kind": ex["t1_kind"].value_counts().to_dict(), "runner_share": float(ex["T2"].notna().mean()) if len(ex) else None,
            "t2_kind": ex["t2_kind"].value_counts().to_dict(),
            "risk_atr_q": ex["risk_atr"].quantile([.1, .5, .9]).round(3).tolist() if len(ex) else None,
            "room1_R_q": ex["room1_R"].quantile([.1, .5, .9]).round(2).tolist() if len(ex) else None,
            "session_funnel": funnel_sessions[name],
            "without_daily_context": {"triggers": int(len(Sp)), "executable": int(len(nc_ex)),
                                      "executable_aligned": int(nc_ex["ctx_aligned"].sum()),
                                      "executable_non_aligned": int((~nc_ex["ctx_aligned"]).sum()),
                                      "executable_per_year": nc_ex["year"].value_counts().sort_index().to_dict()}}
    auth = any(out["periods"][n]["classification"] == "PASS" for n in ("2016-2021", "2022-2024"))
    out["evaluation_authorised"] = auth
    out["historical_frequency_limitation"] = out["periods"]["2016-2021"]["classification"] != "PASS"
    out["contemporary_practical_viability"] = out["periods"]["2022-2024"]["classification"] == "PASS"
    EVF.mkdir(parents=True, exist_ok=True)
    (EVF / "feasibility.json").write_text(json.dumps(out, indent=1, default=str))
    S.drop(columns=["levels"]).to_csv(EVF / "triggers_all.csv.gz", index=False)
    print(json.dumps(out, indent=1, default=str))


# ===================================================================== evaluation helpers
def criteria(P, excess, n, with_freq=True):
    a = CON["acceptance_stressed"]
    y5, y4 = int(np.ceil(5 * n / 6)), int(np.ceil(4 * n / 6))
    C = {"C1_win": P["win"] >= a["C1_win_rate_min"], "C2_exp": P["exp"] >= a["C2_expectancy_R_min"],
         "C3_pf": P["pf"] >= a["C3_profit_factor_min"], "C4_dd": P["max_dd"] <= a["C4_max_drawdown_R_max"],
         "C5_years": P["years_positive"] >= y5 and P["worst_year"] >= -3, "C6_ex_top5": P["ex_top5"] > 0,
         "C6_boot": P.get("boot", {}).get("q10", -1) > 0, "C7_control": excess is not None and excess >= a["C7_control_excess_R"]}
    if with_freq:
        C["C8_frequency"] = P["trades_per_year"] >= 15
    C = {k: bool(v) for k, v in C.items()}
    soft = ("C6_boot", "C8_frequency")
    if all(C.values()):
        v = "PASS"
    elif all(x for k, x in C.items() if k not in soft):
        v = "INCONCLUSIVE"
    elif (P["exp"] >= 0.15 and P["pf"] >= 1.35 and P["win"] >= 0.45 and excess is not None and excess >= 0.05
          and P["ex_top5"] > 0 and P["years_positive"] >= y4 and P["max_dd"] <= 20):
        v = "PROMISING"
    else:
        v = "UNSUCCESSFUL"
    return C, v


def breakeven(t):
    w, l = t.loc[t["R"] > 0, "R"], -t.loc[t["R"] <= 0, "R"]
    if len(w) == 0 or len(l) == 0:
        return None
    return float(l.mean() / (w.mean() + l.mean()))


def control_pool(J, ctx_ok):
    b = J.b5
    end_min = (b["t1"] - J.t_open[b["s"]]) // NS
    early = (J.t_close[b["s"]] - J.t_open[b["s"]]) < 390 * NS
    last = np.where(early, hcr.P["win_last_end_min_early"], hcr.P["win_last_end_min"])
    ok = J.eligible[b["s"]] & ctx_ok[b["s"]] & (end_min >= hcr.P["win_first_end_min"]) & (end_min <= last) & (b["t1"] < J.t_exit[b["s"]])
    hour = pd.to_datetime(b["t1"], utc=True).tz_convert(hcr.B.TZ).hour.to_numpy()
    yr = J.sess.index.year.to_numpy()[b["s"]]
    return ok, hour, yr


def controls(insts, ctxs, T, reps=20, seed=0):
    rng = np.random.default_rng(seed)
    out = []
    for (sym, d), g in T.groupby(["sym", "direction"]):
        I = insts[sym]
        bull, bear, both = ctxs[sym]
        J, c = (hcr.fbr.mirror(I), bear) if d == "bear" else (I, bull)
        ok, hour, yr = control_pool(J, c["ok"] & ~both)
        th = pd.to_datetime(g["trig_end"], utc=True).dt.tz_convert(hcr.B.TZ).dt.hour.to_numpy()
        for (_, tr), h in zip(g.iterrows(), th):
            pool = np.flatnonzero(ok & (yr == tr["year"]) & (hour == h))
            for q in (rng.choice(pool, reps, replace=True) if len(pool) else []):
                s = int(J.b5["s"][q])
                e = int(np.searchsorted(J.m["t0"], J.b5["t1"][q]))
                if e >= len(J.m["t0"]) or J.m["s"][e] != s:
                    continue
                cc = hcr.simulate(J, None, control=dict(e=e, atr_d=float(J.atr_d[s - 1]), ref=float(J.b5["c"][q] + hcr.P["entry_slip"]),
                                                        risk_atr=tr["risk_atr"], room1_R=tr["room1_R"],
                                                        room2_R=None if pd.isna(tr["room2_R"]) else tr["room2_R"]))
                out.append({"sym": sym, "direction": d, "year": int(tr["year"]), "entry_time": cc["entry_time"],
                            "R": cc["R"], "R_gross": cc["R_gross"]})
    return pd.DataFrame(out, columns=["sym", "direction", "year", "entry_time", "R", "R_gross"])


def directional(insts, ctxs, T, reps=20, seed=0):
    """Management-free direction-adjusted forward moves from the entry open vs random context-session entries."""
    rng = np.random.default_rng(seed)
    rows, ctl = [], []
    for (sym, d), g in T.groupby(["sym", "direction"]):
        I = insts[sym]
        bull, bear, both = ctxs[sym]
        J, c = (hcr.fbr.mirror(I), bear) if d == "bear" else (I, bull)
        ok, hour, yr = control_pool(J, c["ok"] & ~both)
        for _, tr in g.iterrows():
            rows.append(dict(sym=sym, direction=d, year=int(tr["year"]), entry_time=tr["entry_time"], **FE.fwd(J, int(tr["e"]))))
            h = pd.Timestamp(tr["trig_end"], tz="UTC").tz_convert(hcr.B.TZ).hour
            pool = np.flatnonzero(ok & (yr == tr["year"]) & (hour == h))
            for q in (rng.choice(pool, reps, replace=True) if len(pool) else []):
                e = int(np.searchsorted(J.m["t0"], J.b5["t1"][q]))
                if e < len(J.m["t0"]) and J.m["s"][e] == J.b5["s"][q]:
                    ctl.append(dict(sym=sym, direction=d, year=int(tr["year"]), entry_time=int(J.m["t0"][e]), **FE.fwd(J, e)))
    cols = ["sym", "direction", "year", "entry_time", "fwd30", "fwd60", "fwd_close"]
    return pd.DataFrame(rows, columns=cols), pd.DataFrame(ctl, columns=cols)


def dir_summary(R, C):
    out = {}
    for name, sub, cs in [("all", R, C)] + [(d, R[R["direction"] == d], C[C["direction"] == d]) for d in ("bull", "bear")]:
        out[name] = {h: {"n": int(sub[h].notna().sum()), "mean": float(sub[h].mean()) if len(sub) else None,
                         "control_mean": float(cs[h].mean()) if len(cs) else None,
                         "excess": FE.boot_diff(sub.dropna(subset=[h]), cs.dropna(subset=[h]), col=h)} for h in ("fwd30", "fwd60", "fwd_close")}
    return out


def diag_extra(insts, T):
    """EMA and area context at the trigger (direction-adjusted; recorded only)."""
    rows = []
    for _, t in T.iterrows():
        I = insts[t["sym"]]
        J = hcr.fbr.mirror(I) if t["direction"] == "bear" else I
        s, j, A = int(t["s"]), int(t["j"]), t["atr_d"]
        c5 = J.b5["c"][max(0, j - 300):j + 1]
        e5, e9, e20 = (FE.ema(c5, n)[-1] for n in (5, 9, 20))
        dc = pd.Series(J.d["c"][:s]).ffill().to_numpy()
        d5, d9, d20 = (FE.ema(dc, n)[-1] for n in (5, 9, 20))
        lc = t["Lc"] if t["direction"] == "bull" else -t["Lc"]          # long-form Lc
        lv = t["levels"]
        lv = {k: (v if t["direction"] == "bull" else -v) for k, v in lv.items()}
        refs = [lv.get("PDL"), lv.get("ORL"), d20]
        rows.append({"ema5_stack": bool(e5 > e9 > e20), "daily_above_ema20": bool(dc[-1] > d20), "daily_ema_stack": bool(d5 > d9 > d20),
                     "area_at_Lc": bool(any(x is not None and abs(lc - x) <= 0.10 * A for x in refs))})
    return pd.DataFrame(rows, index=T.index)


def descriptive(T):
    win = T["R"] > 0
    return {
        "exit_reasons": T["exit_reason"].value_counts().to_dict(), "first_exit_reasons": T["first_exit_reason"].value_counts().to_dict(),
        "exit_reason_mean_R": T.groupby("exit_reason")["R"].mean().round(3).to_dict(),
        "t1_hit_rate": float(T["t1_hit"].mean()), "runner_share": float(T["runner"].mean()),
        "t1_hit_by_kind": T.groupby("t1_kind")["t1_hit"].mean().round(3).to_dict(), "t1_kind": T["t1_kind"].value_counts().to_dict(),
        "runner_leg_R_mean_when_t1": float(T.loc[T["runner"] & T["t1_hit"], "runner_leg_R"].mean()) if (T["runner"] & T["t1_hit"]).any() else None,
        "room1_R_median": float(T["room1_R"].median()), "breakeven_win_rate": breakeven(T),
        "mfe_R_q": T["mfe_R"].quantile([.25, .5, .75]).round(3).tolist(), "mae_R_q": T["mae_R"].quantile([.25, .5, .75]).round(3).tolist(),
        "losers_with_mfe_ge_1R_share_of_losers": float((T.loc[~win, "mfe_R"] >= 1).mean()) if (~win).any() else None,
        "entry_quality": {"stopped_within_15min_share": float((T["exit_reason"].isin(["stop", "stop_gap"]) & (T["hold_min"] <= 15)).mean()),
                          "never_above_0.25R_share": float((T["mfe_R"] <= 0.25).mean()),
                          "fill_slip_R_median": float(T["fill_slip_R"].median())},
        "stop_adjustments": T["n_stop_adj"].value_counts().sort_index().to_dict(),
        "cost_R_median": float(T["cost_R"].median()), "gross_minus_stressed_mean_R": float((T["R_gross"] - T["R"]).mean()),
        "hold_min_median": float(T["hold_min"].median()),
        "by_entry_hour": {int(h): FE.stats(g) for h, g in T.groupby(pd.to_datetime(T["entry_time"], utc=True).dt.tz_convert(hcr.B.TZ).dt.hour)}}


def complementary(T):
    diag = {}
    for col in ("rvol", "rs", "depth_atr", "d_depth_atr"):
        x = T.dropna(subset=[col])
        if len(x) >= 30:
            x = x.assign(_t=pd.qcut(x[col].rank(method="first"), 3, labels=["low", "mid", "high"]))
            diag[col] = {"terciles": {str(k): FE.stats(g) for k, g in x.groupby("_t", observed=True)},
                         "high_minus_low": FE.boot_diff(x[x["_t"] == "high"], x[x["_t"] == "low"])}
    for col in ("ema5_stack", "daily_above_ema20", "daily_ema_stack", "area_at_Lc"):
        diag[col] = {"groups": {str(k): FE.stats(g) for k, g in T.groupby(col)},
                     "true_minus_false": FE.boot_diff(T[T[col]], T[~T[col]])}
    return diag


def environment(insts, S, T):
    rows = []
    for sym, I in insts.items():
        yrs = I.sess.index.year.to_numpy()
        for y in range(2016, 2025):
            k = (yrs == y) & I.eligible
            sp = np.flatnonzero(k) - 1
            st = S[(S["sym"] == sym) & (S["year"] == y) & S["ctx_aligned"]]
            tt = T[(T["sym"] == sym) & (T["year"] == y)]
            rows.append({"sym": sym, "year": y, "median_close": float(np.nanmedian(I.d["c"][k])), "median_atr_d": float(np.nanmedian(I.atr_d[sp])),
                         "median_atr_pct": float(np.nanmedian(I.atr_d[sp] / I.d["c"][sp]) * 100),
                         "triggers": int(len(st)), "executable": int((st["status"] == "entry_ok").sum()),
                         "risk_floor_fail_share": float((st["status"] == "risk_floor_fail").mean()) if len(st) else None,
                         "median_Rp_usd": float(tt["Rp"].median()) if len(tt) else None,
                         "median_cost_R": float(tt["cost_R"].median()) if len(tt) else None,
                         "trades": int(len(tt)), "stressed_net_R": float(tt["R"].sum()) if len(tt) else 0.0})
    return rows


def assess(T, ctl, years, with_freq):
    FE.YEARS = years
    PB = hcr.portfolio(T)
    res = {"setup": {c: FE.stats(T, c) for c in ("R_gross", "R_base", "R")}, "portfolio": {c: FE.stats(PB, c) for c in ("R_gross", "R_base", "R")}}
    P = res["portfolio"]["R"]
    if P.get("n", 0) == 0:
        res["tier"] = "NO TRADES"
        return res, PB
    P["boot"] = FE.boot(PB["R"], FE.months(PB))
    cexp = float(ctl["R"].mean()) if len(ctl) else None
    excess = None if cexp is None else res["setup"]["R"]["exp"] - cexp
    res["control"] = {"n": int(len(ctl)), "exp": cexp, "gross_exp": float(ctl["R_gross"].mean()) if len(ctl) else None,
                      "excess": excess, "excess_bootstrap": FE.boot_diff(T, ctl) if len(ctl) else {}}
    res["breakeven_win_rate"] = breakeven(PB)
    res["preferred_win_rate_met"] = bool(0.65 <= P["win"] <= 0.75)
    if not with_freq and P["n"] < 30:
        res["tier"] = "INSUFFICIENT SAMPLE"
        return res, PB
    res["criteria"], res["tier"] = criteria(P, excess, len(years), with_freq)
    return res, PB


# ===================================================================== evaluation
def evaluate():
    EVE.mkdir(parents=True, exist_ok=True)
    if (EVE / "results.json").exists():
        sys.exit("HCR evaluation already run; single run only")
    f = json.loads((EVF / "feasibility.json").read_text())
    if not f["evaluation_authorised"]:
        sys.exit("feasibility protocol does not authorise the evaluation")
    for line in (HERE / "hcr_freeze.sha256").read_text().splitlines():
        h, fn = line.split()
        if hashlib.sha256((HERE / fn).read_bytes()).hexdigest() != h:
            sys.exit(f"frozen file changed: {fn}")
    insts, _ = hcr.load_all()
    ctxs = {s: hcr.contexts(I) for s, I in insts.items()}
    sigs_nc = hcr.all_signals(insts, "nocontext", ctxs=ctxs)
    sigs_h = hcr.all_signals(insts, "hcr", ctxs=ctxs)
    key = lambda g: (g["sym"], g["direction"], g["trig_end"], g["status"])
    consistent = sorted(map(key, sigs_h)) == sorted(key(g) for g in sigs_nc if g["ctx_aligned"])
    if not consistent:
        sys.exit("HCR signals differ from the context-aligned subset of the no-context scan")
    dctx = FE.diag_context(insts)
    trades = []
    for g in sigs_nc:
        if g["status"] != "entry_ok":
            continue
        J = hcr.fbr.mirror(insts[g["sym"]]) if g["_m"] else insts[g["sym"]]
        t = hcr.realize(hcr.simulate(J, strip(g)), g["_m"])
        dg = FE.diagnostics(dctx, g)
        t.update(rvol=dg["rvol"], rs=dg["rs"])
        trades.append(t)
    TA = pd.DataFrame(trades)
    TA = TA.join(diag_extra(insts, TA))
    T = TA[TA["ctx_aligned"]].copy()
    ctl = controls(insts, ctxs, T)
    Rf, Cf = directional(insts, ctxs, T)
    S = frame(sigs_nc)
    res = {"signals_consistent_with_no_context_scan": consistent, "feasibility": {n: f["periods"][n]["classification"] for n in PERIODS},
           "periods": {}}
    for name, years in PERIODS.items():
        Tp, Cp = T[T["year"].isin(years)], ctl[ctl["year"].isin(years)]
        r = {}
        r["combined"], PB = assess(Tp, Cp, years, True)
        r["portfolio_trades_by_year"] = PB.groupby("year").size().reindex(years, fill_value=0).astype(int).to_dict() if len(PB) else {}
        for d in ("bull", "bear"):
            r[d], _ = assess(Tp[Tp["direction"] == d], Cp[Cp["direction"] == d], years, False)
        r["by_instrument"] = {s: FE.stats(g) for s, g in PB.groupby("sym")} if len(PB) else {}
        nc = TA[TA["year"].isin(years)]
        FE.YEARS = years
        r["without_daily_context"] = {}
        for d in ("all", "bull", "bear"):
            x = nc if d == "all" else nc[nc["direction"] == d]
            al, na = x[x["ctx_aligned"]], x[~x["ctx_aligned"]]
            diff = FE.boot_diff(al, na) if len(al) >= 5 and len(na) >= 5 else {}
            r["without_daily_context"][d] = {"aligned": FE.stats(al), "non_aligned": FE.stats(na), "all_sessions": FE.stats(x),
                                             "aligned_minus_non_aligned": diff,
                                             "meaningful": bool(diff and diff["diff"] >= 0.10 and diff["q05"] > 0)}
        r["directional_advantage"] = dir_summary(Rf[Rf["year"].isin(years)], Cf[Cf["year"].isin(years)])
        if len(Tp):
            r["descriptive"] = descriptive(Tp)
            r["descriptive_by_direction"] = {d: descriptive(g) for d, g in Tp.groupby("direction")}
            r["complementary_information"] = complementary(Tp)
        res["periods"][name] = r
    res["environment"] = environment(insts, S, T)
    TA.drop(columns=["levels"]).to_csv(EVE / "trades_all_sessions.csv.gz", index=False)
    ctl.to_csv(EVE / "control_R.csv.gz", index=False)
    (EVE / "results.json").write_text(json.dumps(res, indent=1, default=str))
    for name, r in res["periods"].items():
        p = r["combined"]["portfolio"]["R"]
        print(name, "tier", r["combined"].get("tier"), {k: (round(p[k], 3) if isinstance(p.get(k), float) else p.get(k)) for k in ("n", "win", "exp", "pf", "max_dd")},
              "bull", r["bull"].get("tier"), "bear", r["bear"].get("tier"))


if __name__ == "__main__":
    {"feasibility": feasibility, "evaluate": evaluate}[sys.argv[1]]()
