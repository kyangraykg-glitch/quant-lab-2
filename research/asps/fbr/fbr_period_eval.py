"""FBR consolidated period evaluation (fbr_period_contract.json; owner authorization 2026-12-20).
The frozen configuration (freeze c483324: fbr.py, fbr_eval.py, fbr_contract.json) is used unchanged on
2016-2021 (historical diagnostic; the original INFEASIBLE classification is retained), 2022-2024 (contemporary reference)
and 2016-2024 (combined). Holdout 2025-present is never read. Writes evidence/period/. Refuses a second run."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import fbr
import fbr_eval as E

HERE = Path(__file__).resolve().parent
ASPS = fbr.ASPS
REPO = ASPS.parent.parent
OUT = HERE / "evidence/period"
REF = ASPS / "dev/data/cache/lab5_ref"
PERIODS = {"2016-2021": list(range(2016, 2022)), "2022-2024": [2022, 2023, 2024], "2016-2024": list(range(2016, 2025))}
GATE = E.CON["feasibility_gate"]


# ===================================================================== data (guarded)
def minutes(sym):
    if sym not in fbr.SYMS:
        raise PermissionError("SPY/QQQ only")
    dev = fbr.read_minutes(sym)                                   # frozen guard: 2016-2021
    ref = pd.concat([pd.read_parquet(REF / f"{sym}_sip_split_1m_{y}.parquet") for y in (2022, 2023, 2024)])
    ref.index = pd.DatetimeIndex(ref.index).tz_convert("UTC")
    x = pd.concat([dev, ref[["open", "high", "low", "close", "volume"]]]).sort_index()
    if x.index.max() >= pd.Timestamp("2025-01-01", tz="UTC"):
        raise PermissionError("holdout guard")
    return x[~x.index.duplicated(keep="first")]


def reserved():
    sys.path.insert(0, str(ASPS / "source"))
    from lab5 import config
    from lab5 import replay_exclusion as rx
    c = config.load()
    dev_res = pd.DatetimeIndex(pd.read_csv(ASPS / "dev/replay_reserved_sessions_2016_2021.csv").session)
    cal = fbr.B.sessions(c["periods.dev_start"], c["periods.dev_end"])
    manifest = json.loads((REPO / c["replay.manifest"]).read_text())      # sealed: script only, dates never printed
    ref = rx.reserved_sessions(manifest, cal.index, c["replay_exclusion.buffer_sessions"])
    ref = ref[(ref.year >= 2022) & (ref.year <= 2024)]
    return dev_res.union(ref), int(len(ref))


def load_all():
    res, n_ref = reserved()
    sess = fbr.B.sessions("2016-01-04", "2024-12-31")
    insts = {s: fbr.make_inst(s, sess, minutes(s), res) for s in fbr.SYMS}
    integ = {s: {"sessions_2022_2024": int((I.sess.index.year >= 2022).sum()),
                 "eligible_2022_2024": int(I.eligible[I.sess.index.year >= 2022].sum())} for s, I in insts.items()}
    return insts, n_ref, integ


# ===================================================================== helpers
def in_years(df, years):
    return df[df["year"].isin(years)]


def feas(S, years, name):
    ex = S[S["status"] == "entry_ok"]
    per_year = {int(y): int((ex["year"] == y).sum()) for y in years}
    need = GATE["min_total"] * len(years) / 6
    ok = len(ex) >= need and min(per_year.values()) >= GATE["min_per_year"]
    cls = ("INFEASIBLE (original classification, retained)" if name == "2016-2021"
           else ("PASS" if ok else "INFEASIBLE") + (" (descriptive)" if name == "2016-2024" else ""))
    return {"triggers": int(len(S)), "executable": int(len(ex)), "per_year": per_year, "required_total": need,
            "required_per_year": GATE["min_per_year"], "classification": cls,
            "per_direction": ex["direction"].value_counts().to_dict(), "per_level": ex["level"].value_counts().to_dict(),
            "per_instrument": ex["sym"].value_counts().to_dict(), "status_counts": S["status"].value_counts().to_dict()}


def descriptive(T):
    stop_like = T["exit_reason"].isin(["stop", "stop_gap"])
    win = T["R"] > 0
    return {
        "exit_reasons": T["exit_reason"].value_counts().to_dict(),
        "exit_reason_mean_R": T.groupby("exit_reason")["R"].mean().round(3).to_dict(),
        "target_hit_rate": float(T["exit_reason"].isin(["target", "target_gap"]).mean()),
        "target_hit_by_kind": T.groupby("target_kind")["exit_reason"].apply(lambda x: float(x.isin(["target", "target_gap"]).mean())).round(3).to_dict(),
        "target_kind": T["target_kind"].value_counts().to_dict(),
        "room_R_median": float(T["room_R"].median()),
        "mfe_R_q": T["mfe_R"].quantile([.25, .5, .75]).round(3).tolist(), "mae_R_q": T["mae_R"].quantile([.25, .5, .75]).round(3).tolist(),
        "mfe_ge_1R_share": float((T["mfe_R"] >= 1).mean()), "mfe_ge_room_share": float((T["mfe_R"] >= T["room_R"]).mean()),
        "losers_with_mfe_ge_1R_share_of_losers": float((T.loc[~win, "mfe_R"] >= 1).mean()) if (~win).any() else None,
        "capture_ratio_winners": float((T.loc[win, "R_gross"] / T.loc[win, "mfe_R"]).median()) if win.any() else None,
        "entry_quality": {"stopped_within_15min_share": float((stop_like & (T["hold_min"] <= 15)).mean()),
                          "never_positive_share": float((T["mfe_R"] <= 0.25).mean()),
                          "mae_le_minus_0.5R_share": float((T["mae_R"] <= -0.5).mean())},
        "stop_adjustments": T["n_stop_adj"].value_counts().sort_index().to_dict(),
        "structural_stop_mean_R": float(T.loc[T["exit_reason"] == "structural_stop", "R"].mean()) if (T["exit_reason"] == "structural_stop").any() else None,
        "time_exit_mean_R": float(T.loc[T["exit_reason"] == "time", "R"].mean()) if (T["exit_reason"] == "time").any() else None,
        "ambiguous_share": float(T["ambiguous"].mean()),
        "cost_R_median": float(T["cost_R"].median()), "cost_R_mean": float(T["cost_R"].mean()),
        "gross_minus_stressed_mean_R": float((T["R_gross"] - T["R"]).mean()),
        "hold_min_median": float(T["hold_min"].median()),
        "by_entry_hour": {int(h): E.stats(g) for h, g in T.groupby(pd.to_datetime(T["entry_time"], utc=True).dt.tz_convert(fbr.B.TZ).dt.hour)}}


def complementary(T):
    diag = {}
    for col in ("rvol", "rs"):
        x = T.dropna(subset=[col])
        if len(x) >= 30:
            x = x.assign(_t=pd.qcut(x[col], 3, labels=["low", "mid", "high"]))
            diag[col] = {"terciles": {str(k): E.stats(g) for k, g in x.groupby("_t", observed=True)},
                         "high_minus_low": E.boot_diff(x[x["_t"] == "high"], x[x["_t"] == "low"])}
    for col in ("daily_structure", "ema5_aligned", "daily_ema20_aligned"):
        diag[col] = {"groups": {str(k): E.stats(g) for k, g in T.groupby(col)}}
        if col == "daily_structure":
            if {"aligned", "opposed"} <= set(T[col]):
                diag[col]["aligned_minus_opposed"] = E.boot_diff(T[T[col] == "aligned"], T[T[col] == "opposed"])
        else:
            diag[col]["true_minus_false"] = E.boot_diff(T[T[col]], T[~T[col]])
    return diag


def environment(insts, S, T):
    """Per year and instrument: market environment, natural risk and cost share (outcome-blind except trade costs)."""
    rows = []
    for sym, I in insts.items():
        yrs = I.sess.index.year.to_numpy()
        b = I.b5
        rng5 = pd.Series(b["h"] - b["l"]).groupby(yrs[b["s"]]).median()
        for y in range(2016, 2025):
            k = (yrs == y) & I.eligible
            s_prev = np.flatnonzero(k) - 1
            st = S[(S["sym"] == sym) & (S["year"] == y)]
            wf = st.dropna(subset=["risk"])
            tt = T[(T["sym"] == sym) & (T["year"] == y)]
            rows.append({"sym": sym, "year": y, "median_close": float(np.nanmedian(I.d["c"][k])),
                         "median_atr_d": float(np.nanmedian(I.atr_d[s_prev])),
                         "median_atr_pct": float(np.nanmedian(I.atr_d[s_prev] / I.d["c"][s_prev]) * 100),
                         "median_day_range": float(np.nanmedian(I.d["h"][k] - I.d["l"][k])),
                         "median_5m_range": float(rng5.get(y, np.nan)),
                         "triggers": int(len(st)), "executable": int((st["status"] == "entry_ok").sum()),
                         "risk_floor_fail_share": float((st["status"] == "risk_floor_fail").mean()) if len(st) else None,
                         "room_fail_share": float((st["status"] == "room_fail").mean()) if len(st) else None,
                         "median_natural_risk_usd": float(wf["risk"].median()) if len(wf) else None,
                         "median_natural_risk_atr": float(wf["risk_atr"].median()) if len(wf) else None,
                         "median_cost_share_of_risk_triggers": float((fbr.P["cost_stress"] / wf["risk"]).median()) if len(wf) else None,
                         "median_cost_R_trades": float(tt["cost_R"].median()) if len(tt) else None,
                         "trades_setup_book": int(len(tt)), "stressed_net_R_setup_book": float(tt["R"].sum()) if len(tt) else 0.0})
    env = pd.DataFrame(rows)
    yr = env.groupby("year")[["median_atr_d", "risk_floor_fail_share"]].mean()
    return env, {"spearman_atr_vs_risk_floor_fail_share_by_year": float(yr.corr(method="spearman").iloc[0, 1])}


def criteria(P, excess, n):
    """fbr_eval.criteria with the year-count rules pro rata (fbr_period_contract.json year_count_rules)."""
    a = E.CON["acceptance_portfolio_stressed"]
    y5, y4 = int(np.ceil(5 * n / 6)), int(np.ceil(4 * n / 6))
    C = {"C1_win": P["win"] >= a["win_rate_min"], "C2_exp": P["exp"] >= a["expectancy_R_min"],
         "C3_pf": P["pf"] >= a["profit_factor_min"], "C4_dd": P["max_dd"] <= a["max_drawdown_R_max"],
         "C5_years": P["years_positive"] >= y5 and P["worst_year"] >= -3, "C6_ex_top5": P["ex_top5"] > 0,
         "C6_boot": P.get("boot", {}).get("q10", -1) > 0, "C7_control": excess >= 0.10, "C8_frequency": P["trades_per_year"] >= 15}
    C = {k: bool(v) for k, v in C.items()}
    if all(C.values()):
        v = "PASS"
    elif all(x for k, x in C.items() if k not in ("C6_boot", "C8_frequency")):
        v = "INCONCLUSIVE"
    elif (P["exp"] >= 0.15 and P["pf"] >= 1.35 and P["win"] >= 0.45 and excess >= 0.05 and P["ex_top5"] > 0
          and P["years_positive"] >= y4 and P["max_dd"] <= 20):
        v = "PROMISING"
    else:
        v = "UNSUCCESSFUL"
    return C, v


def period(name, years, insts, S, sigs, T, ctl_all):
    E.YEARS = years
    Tp = in_years(T, years)
    out = {"feasibility": feas(in_years(S, years), years, name)}
    if len(Tp) == 0:
        return out, Tp
    res, PB = E.book_set(Tp)
    P = res["portfolio"]["R"]
    P["boot"] = E.boot(PB["R"], E.months(PB))
    ctl = in_years(ctl_all, years)
    cexp = float(ctl["R"].mean())
    excess = res["setup"]["R"]["exp"] - cexp
    C, v = criteria(P, excess, len(years))
    res.update(control_R={"n": int(len(ctl)), "exp": cexp, "gross_exp": float(ctl["R_gross"].mean()),
                          "by_direction": ctl.groupby("direction")["R"].mean().round(4).to_dict(),
                          "excess_bootstrap": E.boot_diff(Tp, ctl)},
               excess_setup_vs_control=excess, criteria=C, tier=v,
               direction_flags={d: bool(res["portfolio_by_direction"].get(d, {}).get("exp", 0) <= 0) for d in ("bull", "bear")},
               portfolio_by_year_trades=PB.groupby("year").size().reindex(years, fill_value=0).astype(int).to_dict(),
               directional_advantage=E.directional(insts, [g for g in sigs if g["year"] in years]),
               complementary_information=complementary(Tp), descriptive=descriptive(Tp))
    out.update(res)
    return out, PB


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "results.json").exists():
        sys.exit("FBR period evaluation already run; single run only")
    for line in (HERE / "fbr_freeze.sha256").read_text().splitlines():
        h, f = line.split()
        if hashlib.sha256((HERE / f).read_bytes()).hexdigest() != h:
            sys.exit(f"frozen file changed: {f}")
    insts, n_ref_res, integ = load_all()
    sigs = E.all_signals(insts)
    S = pd.DataFrame([fbr.realize({k: v for k, v in x.items() if k != "_m"}, x["_m"]) for x in sigs])
    # reproduction of the frozen 2016-2021 feasibility triggers
    F = pd.read_csv(HERE / "evidence/feasibility/triggers.csv.gz")
    key = ["sym", "direction", "trig_end", "status"]
    a = in_years(S, PERIODS["2016-2021"])[key].sort_values(key).reset_index(drop=True)
    b = F[key].sort_values(key).reset_index(drop=True)
    repro = bool(len(a) == len(b) and (a.values == b.values).all())
    if not repro:
        sys.exit("2016-2021 triggers do not reproduce the frozen feasibility run")
    ctx = E.diag_context(insts)
    trades = []
    for sg in sigs:
        if sg["status"] != "entry_ok":
            continue
        J = fbr.mirror(insts[sg["sym"]]) if sg["_m"] else insts[sg["sym"]]
        t = fbr.realize(fbr.simulate(J, {k: v for k, v in sg.items() if k != "_m"}), sg["_m"])
        t.update(E.diagnostics(ctx, sg))
        trades.append(t)
    T = pd.DataFrame(trades)
    ctl = E.control_R(insts, T)
    ctl["year"] = ctl["year"].astype(int)
    env, env_corr = environment(insts, S, T)
    res = {"frozen_checksums_verified": True, "reproduces_frozen_2016_2021_triggers": repro,
           "reserved_sessions_2022_2024_count": n_ref_res, "data_integrity": integ, "periods": {}}
    pbs = []
    for name, years in PERIODS.items():
        r, PB = period(name, years, insts, S, sigs, T, ctl)
        res["periods"][name] = r
        if name != "2016-2024":
            pbs.append(PB)
    res["environment_by_year_instrument"] = env.round(4).to_dict(orient="records")
    res["environment_correlation"] = env_corr
    S.to_csv(OUT / "triggers.csv.gz", index=False)
    T.to_csv(OUT / "trades.csv.gz", index=False)
    pd.concat(pbs)[["sym", "direction", "level", "year", "entry_time", "exit_time", "exit_reason", "R_gross", "R_base", "R"]].to_csv(OUT / "portfolio.csv.gz", index=False)
    ctl.to_csv(OUT / "control_R.csv.gz", index=False)
    (OUT / "results.json").write_text(json.dumps(res, indent=1, default=str))
    for name, r in res["periods"].items():
        p = r.get("portfolio", {}).get("R", {})
        print(name, r["feasibility"]["classification"], "exec", r["feasibility"]["executable"], "tier", r.get("tier"),
              {k: round(p.get(k), 3) if isinstance(p.get(k), float) else p.get(k) for k in ("n", "win", "exp", "pf", "max_dd")})


if __name__ == "__main__":
    main()
