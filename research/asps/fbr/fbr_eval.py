"""FBR evaluation (fbr_contract.json). Modes:
  feasibility  outcome-blind: executable setups by direction, level, instrument and year; status funnel; gate.
  evaluate     single run, only if the gate passed: setup and portfolio books (gross, base, stressed), bullish/bearish,
               prior-day/opening-range, annual and instrument consistency, concentration, MFE/MAE, exits, matched
               controls (R geometry and directional forward returns), complementary-information diagnostics.
Development data only: SPY/QQQ 2016-2021. Refuses a second evaluation."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import fbr

HERE = Path(__file__).resolve().parent
CON = json.loads((HERE / "fbr_contract.json").read_text())
EVF = HERE / "evidence/feasibility"
EVE = HERE / "evidence/evaluation"
YEARS = list(range(2016, 2022))
NS = fbr.NS_MIN


def load_all():
    return {s: fbr.load(s) for s in fbr.SYMS}


def all_signals(insts):
    S = []
    for sym, I in insts.items():
        for J in (I, fbr.mirror(I)):
            S += [dict(sg, _m=J.mirrored) for sg in fbr.scan(J)]
    for sg in S:
        sg["year"] = int(insts[sg["sym"]].sess.index[sg["s"]].year)
    return S


def feasibility():
    insts = load_all()
    g = CON["feasibility_gate"]
    S = pd.DataFrame([fbr.realize({k: v for k, v in x.items() if k != "_m"}, x["_m"]) for x in all_signals(insts)])
    ex = S[S["status"] == "entry_ok"]
    per_year = {y: int((ex["year"] == y).sum()) for y in YEARS}
    gate = len(ex) >= g["min_total"] and min(per_year.values()) >= g["min_per_year"]
    out = {"triggers": int(len(S)), "executable_setups": int(len(ex)), "per_year": per_year,
           "per_direction": ex["direction"].value_counts().to_dict(), "per_level": ex["level"].value_counts().to_dict(),
           "per_instrument": ex["sym"].value_counts().to_dict(),
           "status_counts": S["status"].value_counts().to_dict(),
           "status_by_direction": {d: x["status"].value_counts().to_dict() for d, x in S.groupby("direction")},
           "nearest_obstacle_on_room_fail": S.loc[S["status"] == "room_fail", "obstacle"].value_counts().to_dict(),
           "target_kind": ex["target_kind"].value_counts().to_dict(),
           "risk_atr_q": ex["risk_atr"].quantile([.1, .5, .9]).round(3).tolist(),
           "room_R_q": ex["room_R"].quantile([.1, .5, .9]).round(2).tolist(),
           "bars_from_break_q": ex["bars_from_break"].quantile([.1, .5, .9]).tolist(),
           "gate_requirements": g, "gate": "PASS" if gate else "INFEASIBLE"}
    EVF.mkdir(parents=True, exist_ok=True)
    (EVF / "feasibility.json").write_text(json.dumps(out, indent=1, default=str))
    S.to_csv(EVF / "triggers.csv.gz", index=False)
    print(json.dumps(out, indent=1, default=str))
    return out


# ===================================================================== metrics
def stats(t, col="R"):
    if len(t) == 0:
        return {"n": 0}
    r = t[col].to_numpy()
    w, l = r[r > 0].sum(), -r[r <= 0].sum()
    eq = t.sort_values("exit_time")[col].cumsum().to_numpy()
    dd = float(np.max(np.maximum.accumulate(np.r_[0.0, eq]) - np.r_[0.0, eq]))
    yr = t.groupby("year")[col].sum().reindex(YEARS, fill_value=0.0)
    srt = np.sort(r)[::-1]
    return {"n": int(len(r)), "win": float((r > 0).mean()), "exp": float(r.mean()),
            "pf": float(w / l) if l > 0 else float("inf"), "net": float(r.sum()), "max_dd": dd,
            "per_year": {int(k): round(float(v), 2) for k, v in yr.items()}, "years_positive": int((yr > 0).sum()),
            "worst_year": float(yr.min()), "ex_top5": float(srt[5:].sum()), "top5_share_of_net": float(srt[:5].sum() / r.sum()) if r.sum() > 0 else None,
            "trades_per_year": float(len(r) / len(YEARS))}


def months(t):
    return pd.to_datetime(t["entry_time"], utc=True).dt.tz_convert(fbr.B.TZ).dt.strftime("%Y-%m")


def boot(values: pd.Series, groups: pd.Series, reps=5000, seed=0, q=(0.05, 0.10, 0.95)):
    """Month-block bootstrap of a mean."""
    if len(values) < 2:
        return {}
    gs = [v.to_numpy() for _, v in values.groupby(groups.to_numpy())]
    rng = np.random.default_rng(seed)
    res = np.array([np.concatenate([gs[p] for p in rng.integers(0, len(gs), len(gs))]).mean() for _ in range(reps)])
    return {f"q{int(x * 100):02d}": float(np.quantile(res, x)) for x in q}


def boot_diff(a: pd.DataFrame, b: pd.DataFrame, col="R", reps=5000, seed=0):
    """Month-block bootstrap of mean(a) - mean(b) (months resampled jointly)."""
    if len(a) < 5 or len(b) < 5:
        return {}
    ma, mb = months(a), months(b)
    keys = sorted(set(ma) | set(mb))
    ga = {k: a[col].to_numpy()[ma.to_numpy() == k] for k in keys}
    gb = {k: b[col].to_numpy()[mb.to_numpy() == k] for k in keys}
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(reps):
        pick = [keys[i] for i in rng.integers(0, len(keys), len(keys))]
        va = np.concatenate([ga[k] for k in pick])
        vb = np.concatenate([gb[k] for k in pick])
        if len(va) and len(vb):
            out.append(va.mean() - vb.mean())
    out = np.array(out)
    return {"diff": float(a[col].mean() - b[col].mean()), "q05": float(np.quantile(out, .05)), "q95": float(np.quantile(out, .95))}


# ===================================================================== diagnostics (recorded only)
def ema(x, n):
    a = 2 / (n + 1)
    out = np.empty(len(x))
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def diag_context(insts):
    ctx = {}
    for sym, I in insts.items():
        so = I.t_open
        m = I.m
        off = ((m["t0"] - so[m["s"]]) // NS).astype(int)
        nS = len(I.sess)
        cum = np.full((nS, 391), np.nan)
        # cumulative session volume by minute offset
        brk = np.r_[0, np.flatnonzero(np.diff(m["s"])) + 1]
        cvol = np.empty(len(m["v"]))
        for a, z in zip(brk, np.r_[brk[1:], len(m["v"])]):
            cvol[a:z] = np.cumsum(m["v"][a:z])
            cum[m["s"][a], off[a:z]] = cvol[a:z]
        cum = pd.DataFrame(cum).ffill(axis=1).to_numpy()
        e5 = ema(I.b5["c"], 9) - ema(I.b5["c"], 20)
        dema = ema(pd.Series(I.d["c"]).ffill().to_numpy(), 20)
        bull = fbr.D.daily_context(I)
        bear = fbr.D.daily_context(fbr.mirror(I))
        ctx[sym] = dict(I=I, off=off, cum=cum, e5=e5, dema=dema, bull=bull, bear=bear)
    return ctx


def diagnostics(ctx, sg):
    """Complementary information at the trigger (real prices; direction-adjusted where relevant)."""
    c = ctx[sg["sym"]]
    I = c["I"]
    sgn = 1 if sg["direction"] == "bull" else -1
    s, j = sg["s"], sg["j"]
    k = int((sg["trig_end"] - I.t_open[s]) // NS) - 1               # last minute offset inside the trigger bar
    prior = list(range(max(0, s - fbr.P["rvol_lookback"]), s))
    base = np.nanmean(c["cum"][prior, k]) if prior else np.nan
    rvol = float(c["cum"][s, k] / base) if base and np.isfinite(base) and base > 0 else np.nan
    o_s = I.d["o"][s]
    px = I.b5["c"][j]
    other = [x for x in ctx if x != sg["sym"]][0]
    Io = ctx[other]["I"]
    jo = int(np.searchsorted(Io.b5["t1"], sg["trig_end"], side="right")) - 1
    rs = np.nan
    if jo >= 0 and Io.b5["t1"][jo] == sg["trig_end"] and Io.b5["s"][jo] == s:
        rs = float(sgn * ((px / o_s - 1) - (Io.b5["c"][jo] / Io.d["o"][s] - 1)))
    aligned = c["bull"][s] if sgn > 0 else c["bear"][s]
    opposed = c["bear"][s] if sgn > 0 else c["bull"][s]
    return {"rvol": rvol, "rs": rs, "daily_structure": "aligned" if aligned and not opposed else ("opposed" if opposed and not aligned else "neutral"),
            "ema5_aligned": bool(sgn * c["e5"][j] > 0), "daily_ema20_aligned": bool(sgn * (I.d["c"][s - 1] - c["dema"][s - 1]) > 0)}


# ===================================================================== controls
def eligible_bars(J):
    b = J.b5
    start = (b["t0"] - J.t_open[b["s"]]) // NS
    hour = pd.to_datetime(b["t1"], utc=True).tz_convert(fbr.B.TZ).hour.to_numpy()
    yr = J.sess.index.year.to_numpy()[b["s"]]
    end_min = (b["t1"] - J.t_open[b["s"]]) // NS
    ok = J.eligible[b["s"]] & (end_min >= fbr.P["pd_trigger_first_end_min"]) & (end_min <= fbr.P["trigger_last_end_min"]) & (b["t1"] < J.t_exit[b["s"]])
    return ok, hour, yr, start


def control_R(insts, T, reps=20, seed=0):
    rng = np.random.default_rng(seed)
    out = []
    for (sym, d), g in T.groupby(["sym", "direction"]):
        J = fbr.mirror(insts[sym]) if d == "bear" else insts[sym]
        ok, hour, yr, _ = eligible_bars(J)
        trig_hour = pd.to_datetime(g["trig_end"], utc=True).dt.tz_convert(fbr.B.TZ).dt.hour.to_numpy()
        for (_, tr), h in zip(g.iterrows(), trig_hour):
            pool = np.flatnonzero(ok & (yr == tr["year"]) & (hour == h))
            for q in rng.choice(pool, reps, replace=True) if len(pool) else []:
                s = int(J.b5["s"][q])
                e = int(np.searchsorted(J.m["t0"], J.b5["t1"][q]))
                if e >= len(J.m["t0"]) or J.m["s"][e] != s:
                    continue
                c = fbr.simulate(J, None, control=dict(e=e, atr_d=float(J.atr_d[s - 1]), risk_atr=tr["risk_atr"], target_R=tr["room_R"]))
                out.append({"sym": sym, "direction": d, "year": tr["year"], "entry_time": c["entry_time"], "R": c["R"],
                            "R_gross": c["R_gross"]})
    return pd.DataFrame(out)


def fwd(J, e, horizons=(30, 60)):
    """Direction-adjusted forward move (long form) from the entry minute's raw open, in ATR_d."""
    m = J.m
    s = int(m["s"][e])
    A = J.atr_d[s - 1]
    o = m["o"][e]
    res = {}
    for hzn in horizons:
        k = int(np.searchsorted(m["t0"], m["t0"][e] + hzn * NS, side="left"))
        k = min(k, int(np.searchsorted(m["t0"], J.t_exit[s], side="left")))
        k = min(k, len(m["t0"]) - 1)
        res[f"fwd{hzn}"] = float((m["o"][k] - o) / A) if m["s"][k] == s else np.nan
    k = min(int(np.searchsorted(m["t0"], J.t_exit[s], side="left")), len(m["t0"]) - 1)
    res["fwd_close"] = float((m["o"][k] - o) / A) if m["s"][k] == s else np.nan
    return res


def directional(insts, sigs, reps=20, seed=0):
    """Directional advantage after the failure is observable and the entry executable (management-free)."""
    rng = np.random.default_rng(seed)
    rows, ctl = [], []
    for sg in sigs:
        if "e" not in sg:
            continue
        J = fbr.mirror(insts[sg["sym"]]) if sg["_m"] else insts[sg["sym"]]
        rows.append(dict(sym=sg["sym"], direction=sg["direction"], level=sg["level"], executable=sg["status"] == "entry_ok",
                         entry_time=sg["entry_time"], **fwd(J, sg["e"])))
    R = pd.DataFrame(rows)
    for (sym, d), g in R.groupby(["sym", "direction"]):
        J = fbr.mirror(insts[sym]) if d == "bear" else insts[sym]
        ok, hour, yr, _ = eligible_bars(J)
        et = pd.to_datetime(g["entry_time"], utc=True).dt.tz_convert(fbr.B.TZ)
        for y, h in zip(et.dt.year, et.dt.hour):
            pool = np.flatnonzero(ok & (yr == y) & (hour == h))
            for q in rng.choice(pool, reps, replace=True) if len(pool) else []:
                e = int(np.searchsorted(J.m["t0"], J.b5["t1"][q]))
                if e < len(J.m["t0"]) and J.m["s"][e] == J.b5["s"][q]:
                    ctl.append(dict(sym=sym, direction=d, entry_time=int(J.m["t0"][e]), **fwd(J, e)))
    C = pd.DataFrame(ctl)
    out = {}
    for name, sub in (("all_triggers", R), ("executable", R[R["executable"]])):
        out[name] = {}
        for h in ("fwd30", "fwd60", "fwd_close"):
            out[name][h] = {"n": int(sub[h].notna().sum()), "mean": float(sub[h].mean()), "control_mean": float(C[h].mean()),
                            "excess": boot_diff(sub.dropna(subset=[h]), C.dropna(subset=[h]), col=h)}
        out[name]["by_direction"] = {d: {h: float(x[h].mean() - C[C["direction"] == d][h].mean()) for h in ("fwd30", "fwd60", "fwd_close")}
                                     for d, x in sub.groupby("direction")}
        out[name]["by_level"] = {lv: {h: float(x[h].mean()) for h in ("fwd30", "fwd60", "fwd_close")} for lv, x in sub.groupby("level")}
    return out


# ===================================================================== verdict
def criteria(P, excess):
    a = CON["acceptance_portfolio_stressed"]
    C = {"C1_win": P["win"] >= a["win_rate_min"], "C2_exp": P["exp"] >= a["expectancy_R_min"],
         "C3_pf": P["pf"] >= a["profit_factor_min"], "C4_dd": P["max_dd"] <= a["max_drawdown_R_max"],
         "C5_years": P["years_positive"] >= 5 and P["worst_year"] >= -3, "C6_ex_top5": P["ex_top5"] > 0,
         "C6_boot": P.get("boot", {}).get("q10", -1) > 0, "C7_control": excess >= 0.10, "C8_frequency": P["trades_per_year"] >= 15}
    C = {k: bool(v) for k, v in C.items()}
    if all(C.values()):
        v = "PASS"
    elif all(x for k, x in C.items() if k not in ("C6_boot", "C8_frequency")):
        v = "INCONCLUSIVE"
    elif (P["exp"] >= 0.15 and P["pf"] >= 1.35 and P["win"] >= 0.45 and excess >= 0.05 and P["ex_top5"] > 0
          and P["years_positive"] >= 4 and P["max_dd"] <= 20):
        v = "PROMISING"
    else:
        v = "UNSUCCESSFUL"
    return C, v


def book_set(T):
    PB = fbr.portfolio(T)
    res = {"setup": {c: stats(T, c) for c in ("R_gross", "R_base", "R")}, "portfolio": {c: stats(PB, c) for c in ("R_gross", "R_base", "R")}}
    for key, col in (("direction", "direction"), ("level", "level"), ("instrument", "sym")):
        res[f"portfolio_by_{key}"] = {k: stats(g) for k, g in PB.groupby(col)}
        res[f"setup_by_{key}"] = {k: stats(g) for k, g in T.groupby(col)}
    return res, PB


def evaluate():
    EVE.mkdir(parents=True, exist_ok=True)
    if (EVE / "results.json").exists():
        sys.exit("FBR evaluation already run; single run only")
    if json.loads((EVF / "feasibility.json").read_text())["gate"] != "PASS":
        sys.exit("feasibility gate not passed; evaluation not authorised")
    insts = load_all()
    sigs = all_signals(insts)
    ctx = diag_context(insts)
    trades = []
    for sg in sigs:
        if sg["status"] != "entry_ok":
            continue
        J = fbr.mirror(insts[sg["sym"]]) if sg["_m"] else insts[sg["sym"]]
        t = fbr.realize(fbr.simulate(J, {k: v for k, v in sg.items() if k != "_m"}), sg["_m"])
        t.update(diagnostics(ctx, sg))
        trades.append(t)
    T = pd.DataFrame(trades)
    res, PB = book_set(T)
    P = res["portfolio"]["R"]
    P["boot"] = boot(PB["R"], months(PB))
    ctl = control_R(insts, T)
    cexp = float(ctl["R"].mean())
    excess = res["setup"]["R"]["exp"] - cexp
    C, v = criteria(P, excess)
    res.update(control_R={"n": int(len(ctl)), "exp": cexp, "gross_exp": float(ctl["R_gross"].mean()),
                          "by_direction": ctl.groupby("direction")["R"].mean().round(4).to_dict(),
                          "excess_bootstrap": boot_diff(T, ctl)},
               excess_setup_vs_control=excess, criteria=C, tier=v)
    res["direction_flags"] = {d: bool(res["portfolio_by_direction"].get(d, {}).get("exp", 0) <= 0) for d in ("bull", "bear")}
    res["directional_advantage"] = directional(insts, sigs)
    tc = T.copy()
    diag = {}
    for col in ("rvol", "rs"):
        x = tc.dropna(subset=[col])
        if len(x) >= 30:
            x = x.assign(_t=pd.qcut(x[col], 3, labels=["low", "mid", "high"]))
            diag[col] = {"terciles": {str(k): stats(g) for k, g in x.groupby("_t", observed=True)},
                         "high_minus_low": boot_diff(x[x["_t"] == "high"], x[x["_t"] == "low"])}
    for col in ("daily_structure", "ema5_aligned", "daily_ema20_aligned"):
        diag[col] = {"groups": {str(k): stats(g) for k, g in tc.groupby(col)}}
        vals = sorted(tc[col].astype(str).unique())
        if col == "daily_structure" and {"aligned", "opposed"} <= set(vals):
            diag[col]["aligned_minus_opposed"] = boot_diff(tc[tc[col] == "aligned"], tc[tc[col] == "opposed"])
        elif col != "daily_structure":
            diag[col]["true_minus_false"] = boot_diff(tc[tc[col]], tc[~tc[col]])
    res["complementary_information"] = diag
    res["descriptive"] = {
        "exit_reasons": T["exit_reason"].value_counts().to_dict(),
        "exit_reasons_by_direction": {d: g["exit_reason"].value_counts().to_dict() for d, g in T.groupby("direction")},
        "target_hit_rate": float(T["exit_reason"].isin(["target", "target_gap"]).mean()),
        "target_kind": T["target_kind"].value_counts().to_dict(),
        "target_hit_by_kind": T.groupby("target_kind")["exit_reason"].apply(lambda x: float(x.isin(["target", "target_gap"]).mean())).to_dict(),
        "mfe_R_q": T["mfe_R"].quantile([.25, .5, .75]).round(3).tolist(), "mae_R_q": T["mae_R"].quantile([.25, .5, .75]).round(3).tolist(),
        "mfe_ge_room_share": float((T["mfe_R"] >= T["room_R"]).mean()),
        "losers_with_mfe_ge_1R": float(((T["R"] <= 0) & (T["mfe_R"] >= 1)).mean()),
        "time_exit_R_mean": float(T.loc[T["exit_reason"] == "time", "R"].mean()) if (T["exit_reason"] == "time").any() else None,
        "stop_adjustments": T["n_stop_adj"].value_counts().sort_index().to_dict(),
        "structural_stop_R_mean": float(T.loc[T["exit_reason"] == "structural_stop", "R"].mean()) if (T["exit_reason"] == "structural_stop").any() else None,
        "ambiguous_share": float(T["ambiguous"].mean()), "cost_R_median": float(T["cost_R"].median()),
        "hold_min_median": float(T["hold_min"].median()), "bars_from_break_q": T["bars_from_break"].quantile([.25, .5, .75]).tolist(),
        "by_entry_hour": {int(h): stats(g) for h, g in T.groupby(pd.to_datetime(T["entry_time"], utc=True).dt.tz_convert(fbr.B.TZ).dt.hour)}}
    T.to_csv(EVE / "trades.csv.gz", index=False)
    PB[["sym", "direction", "level", "entry_time", "exit_time", "exit_reason", "R_gross", "R_base", "R"]].to_csv(EVE / "portfolio.csv.gz", index=False)
    ctl.to_csv(EVE / "control_R.csv.gz", index=False)
    (EVE / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({"portfolio": res["portfolio"], "tier": v, "criteria": C, "excess": excess,
                      "by_direction": res["portfolio_by_direction"], "by_level": res["portfolio_by_level"]}, indent=1, default=str))
    return res


if __name__ == "__main__":
    {"feasibility": feasibility, "evaluate": evaluate}[sys.argv[1]]()
