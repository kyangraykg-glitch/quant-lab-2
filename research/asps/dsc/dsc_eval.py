"""DSC evaluation (dsc_contract.json). Modes:
  feasibility  outcome-blind: executable setups (every trigger passing the fill checks) by direction, instrument and
               year; session funnel; gate. Writes evidence/feasibility/feasibility.json.
  evaluate     single run, only if the feasibility gate passed: setup and portfolio books, bullish and bearish
               separately, matched control, criteria and tier, hypothesis (layer-off) diagnostics and descriptives.
               Writes evidence/evaluation/. Refuses to run twice.
Development data only: SPY/QQQ 2016-2021."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import dsc

HERE = Path(__file__).resolve().parent
CON = json.loads((HERE / "dsc_contract.json").read_text())
EVF = HERE / "evidence/feasibility"
EVE = HERE / "evidence/evaluation"
YEARS = list(range(2016, 2022))


def load_all():
    return {s: dsc.load(s) for s in dsc.SYMS}


def funnel(I):
    out = {}
    for J in (I, dsc.mirror(I)):
        ctx, opp = dsc.daily_context(J), dsc.daily_context(dsc.mirror(J))
        mo, orh, orl = dsc.session_momentum(J)
        el = J.eligible
        held = 0
        for s in np.flatnonzero(el & ctx & ~opp & mo):
            j0, j1 = J.first_bar[s], J.last_bar[s]
            held += int(not (J.b["l"][j0 + 2:j1 + 1] < orl[s]).any())
        out["bear" if J.mirrored else "bull"] = {"eligible_sessions": int(el.sum()), "daily_context": int((el & ctx).sum()),
                                                 "conflicting_context": int((el & ctx & opp).sum()),
                                                 "with_session_momentum": int((el & ctx & ~opp & mo).sum()),
                                                 "opening_range_held_all_day": held}
    return out


def feasibility():
    insts = load_all()
    g = CON["feasibility_gate"]
    S = []
    fun = {}
    for sym, I in insts.items():
        fun[sym] = funnel(I)
        for J in (I, dsc.mirror(I)):
            S += [dsc.realize(x, J.mirrored) for x in dsc.scan(J)]
    S = pd.DataFrame(S)
    S["year"] = [int(dsc.B.sessions().index[s].year) for s in S["s"]] if len(S) else []
    ex = S[S["status"] == "entry_ok"] if len(S) else S
    per_year = {y: int((ex["year"] == y).sum()) if len(ex) else 0 for y in YEARS}
    gate = len(ex) >= g["min_total"] and min(per_year.values()) >= g["min_per_year"]
    out = {"triggers": int(len(S)), "executable_setups": int(len(ex)), "per_year": per_year,
           "per_direction": ex["direction"].value_counts().to_dict() if len(ex) else {},
           "per_instrument": ex["sym"].value_counts().to_dict() if len(ex) else {},
           "status_counts": S["status"].value_counts().to_dict() if len(S) else {},
           "status_by_direction": {d: g_["status"].value_counts().to_dict() for d, g_ in S.groupby("direction")} if len(S) else {},
           "session_funnel": fun,
           "risk_atr_q": ex["risk_atr"].quantile([.1, .5, .9]).round(3).tolist() if len(ex) else [],
           "room_R_q": ex["room_R"].quantile([.1, .5, .9]).round(2).tolist() if len(ex) else [],
           "gate_requirements": g, "gate": "PASS" if gate else "INFEASIBLE"}
    EVF.mkdir(parents=True, exist_ok=True)
    (EVF / "feasibility.json").write_text(json.dumps(out, indent=1, default=str))
    S.to_csv(EVF / "triggers.csv.gz", index=False)
    print(json.dumps(out, indent=1, default=str))
    return out


# ===================================================================== evaluation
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
            "per_year": {int(k): round(float(v), 2) for k, v in yr.items()},
            "years_positive": int((yr > 0).sum()), "worst_year": float(yr.min()), "ex_top5": float(srt[5:].sum()),
            "trades_per_year": float(len(r) / len(YEARS))}


def boot_lb(t, reps=5000, seed=0, q=0.10):
    if len(t) < 2:
        return float("nan")
    m = pd.to_datetime(t["entry_time"], utc=True).dt.tz_convert(dsc.B.TZ).dt.strftime("%Y-%m")
    groups = [g["R"].to_numpy() for _, g in t.groupby(m)]
    rng = np.random.default_rng(seed)
    res = [np.concatenate([groups[p] for p in rng.integers(0, len(groups), len(groups))]).mean() for _ in range(reps)]
    return float(np.quantile(res, q))


def control(insts, T, reps=20, seed=0):
    rng = np.random.default_rng(seed)
    out = []
    for (sym, direction), g in T.groupby(["sym", "direction"]):
        I = insts[sym]
        J = dsc.mirror(I) if direction == "bear" else I
        b = J.b
        so = J.t_open[b["s"]]
        start_min = (b["t0"] - so) // dsc.NS_MIN
        hour = pd.to_datetime(b["t0"], utc=True).tz_convert(dsc.B.TZ).hour.to_numpy()
        yr = J.sess.index.year.to_numpy()[b["s"]]
        first = np.r_[True, b["s"][1:] != b["s"][:-1]]
        elig = J.eligible[b["s"]] & (start_min >= 45) & (start_min <= 300) & ~first
        for _, tr in g.iterrows():
            pool = np.flatnonzero(elig & (yr == tr["year"]) & (hour == tr["entry_hour"]))
            if len(pool) == 0:
                continue
            for q in rng.choice(pool, reps, replace=True):
                s = int(b["s"][q])
                A = J.atr_d[s - 1]
                if not np.isfinite(A):
                    continue
                c = dsc.simulate(J, None, control=dict(e=int(b["mi0"][q]), j=int(q - 1), atr_d=float(A),
                                                        atr15=float(J.atr15[q - 1]), risk_atr=tr["risk_atr"],
                                                        target_R=tr["room_R"]))
                out.append({"sym": sym, "direction": direction, "year": tr["year"], "R": c["R"]})
    return pd.DataFrame(out)


def criteria(P, excess):
    a = CON["acceptance_portfolio_stressed"]
    C = {"C1_win": P["win"] >= a["win_rate_min"], "C2_exp": P["exp"] >= a["expectancy_R_min"],
         "C3_pf": P["pf"] >= a["profit_factor_min"], "C4_dd": P["max_dd"] <= a["max_drawdown_R_max"],
         "C5_years": P["years_positive"] >= 5 and P["worst_year"] >= -3, "C6_ex_top5": P["ex_top5"] > 0,
         "C6_boot": P["boot_lb90"] > 0, "C7_control": excess >= 0.10, "C8_frequency": P["trades_per_year"] >= 15}
    C = {k: bool(v) for k, v in C.items()}
    if all(C.values()):
        v = "PASS"
    elif all(v_ for k, v_ in C.items() if k not in ("C6_boot", "C8_frequency")):
        v = "INCONCLUSIVE"
    elif (P["exp"] >= 0.15 and P["pf"] >= 1.35 and P["win"] >= 0.45 and excess >= 0.05 and P["ex_top5"] > 0
          and P["years_positive"] >= 4 and P["max_dd"] <= 20):
        v = "PROMISING"
    else:
        v = "UNSUCCESSFUL"
    return C, v


def books(T):
    PB = dsc.portfolio(T)
    res = {"setup": stats(T), "portfolio": stats(PB)}
    for d in ("bull", "bear"):
        res[f"setup_{d}"] = stats(T[T["direction"] == d]) if len(T) else {"n": 0}
        res[f"portfolio_{d}"] = stats(PB[PB["direction"] == d]) if len(PB) else {"n": 0}
    return res, PB


def evaluate():
    EVE.mkdir(parents=True, exist_ok=True)
    if (EVE / "results.json").exists():
        sys.exit("DSC evaluation already run; single run only")
    if json.loads((EVF / "feasibility.json").read_text())["gate"] != "PASS":
        sys.exit("feasibility gate not passed; evaluation not authorised")
    insts = load_all()
    S, T = dsc.run_all(insts)
    res, PB = books(T)
    res["portfolio"]["boot_lb90"] = boot_lb(PB)
    ctl = control(insts, T)
    cexp = float(ctl["R"].mean())
    excess = res["setup"]["exp"] - cexp
    C, v = criteria(res["portfolio"], excess)
    res.update(control={"n": int(len(ctl)), "exp": cexp,
                        "by_direction": ctl.groupby("direction")["R"].mean().round(4).to_dict()},
               excess_setup_vs_control=excess, criteria=C, tier=v)
    for d in ("bull", "bear"):
        sub = T[T["direction"] == d]
        cd = ctl[ctl["direction"] == d]
        res[f"excess_{d}"] = float(sub["R"].mean() - cd["R"].mean()) if len(sub) and len(cd) else float("nan")
        res[f"flag_{d}_nonpositive"] = bool(res[f"portfolio_{d}"].get("exp", 0) <= 0)
    diag = {}
    for name, kw in (("daily_context_off", dict(use_daily=False)), ("session_momentum_off", dict(use_session=False))):
        _, Td = dsc.run_all(insts, **kw)
        diag[name], _ = books(Td)
    T["move_tercile"] = pd.qcut(T["move_atr"], 3, labels=["low", "mid", "high"]) if len(T) >= 3 else "all"
    desc = {"exit_reasons": T["exit_reason"].value_counts().to_dict(),
            "exit_reasons_by_direction": {d: g["exit_reason"].value_counts().to_dict() for d, g in T.groupby("direction")},
            "target_hit_rate": float(T["exit_reason"].isin(["target", "target_gap"]).mean()),
            "target_hit_by_move_tercile": T.groupby("move_tercile", observed=True)["exit_reason"].apply(lambda x: float(x.isin(["target", "target_gap"]).mean())).to_dict(),
            "time_exit_share": float((T["exit_reason"] == "time").mean()),
            "mfe_R_q": T["mfe_R"].quantile([.25, .5, .75]).round(3).tolist(), "mae_R_q": T["mae_R"].quantile([.25, .5, .75]).round(3).tolist(),
            "stop_adjustments": T["n_stop_adj"].value_counts().sort_index().to_dict(),
            "by_entry_hour": {int(h): stats(g) for h, g in T.groupby("entry_hour")},
            "by_instrument_portfolio": {s: stats(g) for s, g in PB.groupby("sym")},
            "base_cost_portfolio": stats(PB, "R_base"), "ambiguous_share": float(T["ambiguous"].mean()),
            "hold_min_median": float(T["hold_min"].median()), "cost_R_median": float(T["cost_R"].median())}
    res.update(hypothesis_diagnostics=diag, descriptive=desc)
    T.drop(columns=["stops_hist"]).to_csv(EVE / "trades.csv.gz", index=False)
    PB[["sym", "direction", "entry_time", "exit_time", "exit_reason", "R"]].to_csv(EVE / "portfolio.csv.gz", index=False)
    (EVE / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("portfolio", "portfolio_bull", "portfolio_bear", "tier", "criteria", "excess_setup_vs_control")}, indent=1, default=str))
    return res


if __name__ == "__main__":
    {"feasibility": feasibility, "evaluate": evaluate}[sys.argv[1]]()
