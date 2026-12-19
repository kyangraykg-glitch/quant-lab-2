"""HTC v1 evaluation (htc_contract.json). Modes:
  feasibility  outcome-blind: executable setups per configuration (signals passing every rule and the recheck at the
               fill), by instrument and year, clusters, distributions; writes evidence/feasibility/feasibility.json.
  evaluate     single run, only for configurations whose feasibility gate passed: setup book, portfolio book,
               SPY+QQQ book, matched random-entry control, acceptance A1-A9, verdict tier, pre-registered descriptives;
               writes evidence/evaluation/. Refuses to run twice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import htc

HERE = Path(__file__).resolve().parent
CON = json.loads((HERE / "htc_contract.json").read_text())
EVF = HERE / "evidence/feasibility"
EVE = HERE / "evidence/evaluation"
CFG = {"primary": "1h", "V30": "30m"}
YEARS = list(range(2016, 2022))


def entry_session(I, t):
    st = I.b30["t0"].to_numpy()
    return int(I.b30["s"].iloc[int(np.searchsorted(st, t))])


def load_all():
    return {s: htc.load(s) for s in htc.SYMS}


def executable(insts, tf):
    rows, statuses = [], {}
    for sym, I in insts.items():
        sig = htc.scan(I, tf)
        for st, n in sig["status"].value_counts().items() if len(sig) else []:
            statuses[st] = statuses.get(st, 0) + int(n)
        for _, r in sig[sig["status"] == "signal"].iterrows() if len(sig) else []:
            e = htc.simulate(I, r.to_dict(), entry_only=True)
            statuses[e["status"]] = statuses.get(e["status"], 0) + 1
            if e["status"] == "entry_ok":
                e["entry_s"] = entry_session(I, e["entry_time"])
                e["year"] = int(I.sess.index[e["entry_s"]].year)
                rows.append(e)
    return pd.DataFrame(rows), statuses


# ===================================================================== feasibility
def feasibility():
    insts = load_all()
    g = CON["feasibility_gate"]
    out = {}
    for name, tf in CFG.items():
        ex, statuses = executable(insts, tf)
        n = len(ex)
        spyqqq = int(ex["sym"].isin(htc.PRIMARY).sum()) if n else 0
        ncl = int(htc.clusters(ex["entry_s"].to_numpy()).max() + 1) if n else 0
        per_year = {y: int((ex["year"] == y).sum()) if n else 0 for y in YEARS}
        gate = n >= g["min_total"] and spyqqq >= g["min_spy_qqq"] and ncl >= g["min_clusters"] and min(per_year.values()) >= g["min_per_year"]
        out[name] = {"trigger_tf": tf, "executable_setups": n, "spy_qqq": spyqqq, "clusters": ncl, "per_year": per_year,
                     "per_instrument": ex["sym"].value_counts().to_dict() if n else {},
                     "status_counts": statuses,
                     "risk_atr_quantiles": ex["risk_fill_atr"].quantile([.1, .5, .9]).round(2).tolist() if n else [],
                     "room_R_quantiles": ex["room_fill"].quantile([.1, .5, .9]).round(2).tolist() if n else [],
                     "age_quantiles": ex["age"].quantile([.1, .5, .9]).tolist() if n else [],
                     "gate": "PASS" if gate else "INFEASIBLE"}
    EVF.mkdir(parents=True, exist_ok=True)
    (EVF / "feasibility.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: {kk: v[kk] for kk in ("executable_setups", "spy_qqq", "clusters", "per_year", "gate")} for k, v in out.items()}, indent=1))
    return out


# ===================================================================== metrics
def stats(t: pd.DataFrame, col="R"):
    if len(t) == 0:
        return {"n": 0}
    r = t[col].to_numpy()
    w, l = r[r > 0].sum(), -r[r <= 0].sum()
    eq = t.sort_values("exit_time")[col].cumsum().to_numpy()
    dd = float(np.max(np.maximum.accumulate(np.r_[0.0, eq]) - np.r_[0.0, eq]))
    yr = t.groupby("year")[col].sum().reindex(YEARS, fill_value=0.0)
    srt = np.sort(r)[::-1]
    return {"n": int(len(r)), "win": float((r > 0).mean()), "exp": float(r.mean()), "pf": float(w / l) if l > 0 else float("inf"),
            "net": float(r.sum()), "max_dd": dd, "per_year": {int(k): round(float(v), 2) for k, v in yr.items()},
            "years_positive": int((yr > 0).sum()), "worst_year": float(yr.min()), "ex_top5": float(srt[5:].sum()),
            "trades_per_year": float(len(r) / len(YEARS)), "avg_win": float(r[r > 0].mean()) if (r > 0).any() else 0.0,
            "avg_loss": float(r[r <= 0].mean()) if (r <= 0).any() else 0.0}


def boot_lb(t, col="R", reps=5000, seed=0, q=0.10):
    if len(t) < 2:
        return float("nan")
    m = pd.to_datetime(t["entry_time"], utc=True).dt.tz_convert("America/New_York").dt.to_period("M")
    groups = [g[col].to_numpy() for _, g in t.groupby(m)]
    rng = np.random.default_rng(seed)
    k = len(groups)
    res = np.empty(reps)
    for i in range(reps):
        pick = rng.integers(0, k, k)
        v = np.concatenate([groups[p] for p in pick])
        res[i] = v.mean()
    return float(np.quantile(res, q))


def d1_simple(I, dd):
    d = I.d
    sh, sl = htc.fractals(np.nan_to_num(d["high"].to_numpy(), nan=-np.inf), np.nan_to_num(d["low"].to_numpy(), nan=np.inf), 2)
    ok = np.zeros(len(d), bool)
    H, L = d["high"].to_numpy(), d["low"].to_numpy()
    for x in range(len(d)):
        a = np.flatnonzero(sh[:max(x - 1, 0)])
        b = np.flatnonzero(sl[:max(x - 1, 0)])
        ok[x] = len(a) >= 2 and len(b) >= 2 and H[a[-1]] > H[a[-2]] and L[b[-1]] > L[b[-2]]
    return ok


def control(insts, trades, tf, reps=20, seed=0):
    rng = np.random.default_rng(seed)
    out = []
    for sym, g in trades.groupby("sym"):
        I = insts[sym]
        ok = d1_simple(I, None)
        tb = I.tf[tf]
        s = tb["s"].to_numpy()
        yrs = I.sess.index.year.to_numpy()[s]
        dprev = s - 1
        elig = tb["complete"].to_numpy() & (dprev >= 20) & ok[np.clip(dprev, 0, None)] & ~I.reserved[s]
        for _, tr in g.iterrows():
            pool = np.flatnonzero(elig & (yrs == tr["year"]))
            if len(pool) == 0:
                continue
            t2r = (tr["T2"] - tr["fill"]) / tr["risk"]
            for j in rng.choice(pool, reps, replace=True):
                A = I.atr[s[j] - 1]
                if not np.isfinite(A):
                    continue
                sig = dict(sym=sym, trig_end=int(tb["t1"].iloc[j]), atr=float(A), H=np.nan, stop=np.nan, L=np.nan, s=int(s[j]))
                c = htc.simulate(I, sig, control=(tr["risk_fill_atr"], tr["room_fill"], t2r))
                if c["status"] == "trade":
                    out.append({"sym": sym, "year": tr["year"], "R": c["R"]})
    return pd.DataFrame(out)


def tags(I, tr, tf):
    """Pre-registered descriptive tags (not rules): area confluence and EMA momentum."""
    d = I.d
    dd = tr["s"] - 1
    A = tr["atr"]
    sh, _ = htc.fractals(np.nan_to_num(d["high"].to_numpy(), nan=-np.inf), np.nan_to_num(d["low"].to_numpy(), nan=np.inf), 2)
    shs = [i for i in np.flatnonzero(sh) if i + 2 <= dd and i >= dd - 120 and d["high"].iloc[i] < tr["H"]]
    ema20 = d["close"].ewm(span=20, adjust=False).mean().to_numpy()
    area = any(abs(tr["L"] - d["high"].iloc[i]) <= 0.5 * A for i in shs) or abs(tr["L"] - tr["PL"]) <= 0.5 * A or \
        abs(tr["L"] - ema20[dd]) <= 0.5 * A
    tb = I.tf[tf]
    c = tb["close"].iloc[:tr["trig_j"] + 1]
    e5, e9, e20 = (c.ewm(span=n, adjust=False).mean().iloc[-1] for n in (5, 9, 20))
    return {"area": bool(area), "ema_ltf_aligned": bool(e5 > e9 > e20), "daily_above_ema20": bool(d["close"].iloc[dd] > ema20[dd]),
            "daily_ema20_rising": bool(ema20[dd] > ema20[dd - 5])}


def verdict(P, SQ, excess):
    a = CON["acceptance_primary_portfolio_stressed"]
    A = {"A1": P["win"] >= a["A1_win_rate"], "A2": P["exp"] >= a["A2_expectancy_R"], "A3": P["pf"] >= a["A3_profit_factor"],
         "A4": P["max_dd"] <= a["A4_max_drawdown_R"], "A5": P["years_positive"] >= 5 and P["worst_year"] >= -3,
         "A6_ex_top5": P["ex_top5"] > 0, "A6_boot": P["boot_lb90"] > 0, "A7": excess >= 0.10,
         "A8": P["trades_per_year"] >= 20 and SQ.get("trades_per_year", 0) >= 6,
         "A9": SQ.get("n", 0) > 0 and SQ["exp"] >= 0.15 and SQ["pf"] >= 1.40 and SQ["win"] >= 0.60}
    A = {k: bool(v) for k, v in A.items()}
    if all(A.values()):
        v = "PASS"
    elif all(A[k] for k in ("A1", "A2", "A3", "A4", "A5", "A7", "A9", "A6_ex_top5")):
        v = "INCONCLUSIVE"
    elif (P["exp"] >= 0.15 and P["pf"] >= 1.35 and P["win"] >= 0.55 and excess >= 0.05 and P["ex_top5"] > 0
          and P["years_positive"] >= 4 and P["max_dd"] <= 20 and SQ.get("n", 0) > 0 and SQ["exp"] > 0):
        v = "PROMISING"
    else:
        v = "UNSUCCESSFUL"
    return A, v


def evaluate():
    EVE.mkdir(parents=True, exist_ok=True)
    if (EVE / "results.json").exists():
        sys.exit("evaluation already run; single run only")
    feas = json.loads((EVF / "feasibility.json").read_text())
    insts = load_all()
    res = {}
    for name, tf in CFG.items():
        if feas[name]["gate"] != "PASS":
            res[name] = {"verdict": "INFEASIBLE (not evaluated)"}
            continue
        rows = []
        for sym, I in insts.items():
            sig = htc.scan(I, tf)
            for _, r in sig[sig["status"] == "signal"].iterrows():
                t = htc.simulate(I, r.to_dict())
                if t["status"] == "trade":
                    t["year"] = int(I.sess.index[t["entry_s"]].year)
                    t.update(tags(I, t, tf))
                    rows.append(t)
        T = pd.DataFrame(rows)
        T["cluster"] = htc.clusters(T["entry_s"].to_numpy())
        PB = htc.portfolio(T)
        SQB = htc.portfolio(T, syms=htc.PRIMARY)
        ctl = control(insts, T, tf)
        S_setup, S_port, S_sq = stats(T), stats(PB), stats(SQB)
        S_port["boot_lb90"] = boot_lb(PB)
        S_setup["boot_lb90"] = boot_lb(T)
        cexp = float(ctl["R"].mean()) if len(ctl) else float("nan")
        excess = S_setup["exp"] - cexp
        A, v = verdict(S_port, S_sq, excess)
        desc = {
            "base_cost_portfolio": stats(PB, "R_base"),
            "by_instrument_setup": {s: stats(g) for s, g in T.groupby("sym")},
            "exit_reasons_setup": T["exit_reason"].value_counts().to_dict(),
            "t1_hit_rate_setup": float(T["t1_hit"].mean()),
            "t1_leg_R_mean": float(T["t1_leg_R"].mean()), "runner_leg_R_mean_when_t1": float(T["runner_leg_R"].mean()),
            "full_exit_at_T1_equivalent_exp": float(np.where(T["t1_hit"], 2 * T["t1_leg_R"] - T["cost_R"], T["R"]).mean()),
            "overnight_R_mean": float(T["overnight_R"].mean()), "intraday_R_mean": float(T["intraday_R"].mean()),
            "mfe_R_median": float(T["mfe_R"].median()), "mae_R_median": float(T["mae_R"].median()),
            "hold_sessions_median": float(T["hold_sessions"].median()),
            "cost_R_by_instrument": T.groupby("sym")["cost_R"].mean().round(3).to_dict(),
            "ambiguous_share": float(T["ambiguous_exit"].mean()),
            "gap_through_stops": int((T["exit_reason"] == "stop_gap").sum()),
            "dividend_R_total": float(T["div_R"].sum()),
            "data_end_or_discontinuity_exits": int(T["exit_reason"].isin(["data_end", "discontinuity_exit"]).sum()),
            "tags_setup": {k: {str(b): stats(g) for b, g in T.groupby(k)} for k in ("area", "ema_ltf_aligned", "daily_above_ema20", "daily_ema20_rising")},
            "clusters": {"n": int(T["cluster"].nunique()), "per_cluster_mean_R": float(T.groupby("cluster")["R"].mean().mean())},
            "portfolio_max_concurrent": int(max(sum(1 for _, x in PB.iterrows() if x["entry_time"] <= t < x["exit_time"]) for t in PB["entry_time"])) if len(PB) else 0,
            "control": {"n": int(len(ctl)), "exp": cexp, "win": float((ctl["R"] > 0).mean()) if len(ctl) else float("nan")},
            "portfolio_minus_control": S_port["exp"] - cexp,
        }
        res[name] = {"setup_book": S_setup, "portfolio_book": S_port, "spy_qqq_book": S_sq, "control_exp": cexp,
                     "excess_setup_vs_control": excess, "criteria": A, "verdict": v, "descriptive": desc}
        T.drop(columns=["legs", "stops_hist"]).to_csv(EVE / f"{name}_trades.csv.gz", index=False)
        PB[["sym", "entry_time", "exit_time", "R"]].to_csv(EVE / f"{name}_portfolio.csv.gz", index=False)
    (EVE / "results.json").write_text(json.dumps(res, indent=1, default=str))
    for name, r in res.items():
        print(name, r.get("verdict"))
        if "portfolio_book" in r:
            print(" portfolio", {k: round(v, 3) if isinstance(v, float) else v for k, v in r["portfolio_book"].items() if k != "per_year"})
            print(" spy_qqq", {k: round(v, 3) if isinstance(v, float) else v for k, v in r["spy_qqq_book"].items() if k != "per_year"})
            print(" setup", {k: round(v, 3) if isinstance(v, float) else v for k, v in r["setup_book"].items() if k != "per_year"})
            print(" control", round(r["control_exp"], 3), "excess", round(r["excess_setup_vs_control"], 3), r["criteria"])
    return res


if __name__ == "__main__":
    {"feasibility": feasibility, "evaluate": evaluate}[sys.argv[1]]()
