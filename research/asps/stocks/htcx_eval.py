"""HTCX runner (HTCX_SPEC.md). Run from research/asps/source with
PYTHONPATH=.:..:../execution_foundation:../capped_entry:../b1v2:../b1v3:../sss_v1:../htc:../data_expansion:../consolidated:../pmr:../im:../stocks
  python htcx_eval.py integrity   data-integrity report (counts only)
  python htcx_eval.py count       outcome-blind executable-setup counts (no R)
  python htcx_eval.py evaluate    single development run
  python htcx_eval.py confirm     single confirmation run (only if development PASS/INCONCLUSIVE and U3 data present)"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import htcx  # noqa: E402

OUT = HERE / "evidence"
DEV_YEARS = list(range(2016, 2022))
CONF_YEARS = [2022, 2023, 2024]
DEV_START = pd.Timestamp("2016-02-01", tz=htcx.TZ).value
CONF_START = pd.Timestamp("2022-01-03", tz=htcx.TZ).value
CONF_END = pd.Timestamp("2025-01-01", tz=htcx.TZ).value


def universe():
    return [x["symbol"] for x in json.loads((HERE / "universe.json").read_text())["universe"]]


def build(stage):
    import periods as PD
    if stage == "dev":
        CA, R = htcx.corp_actions("dev"), htcx.daily_ratio("dev")
        win, reserved = (2016, 2021, None, None), None
    else:
        CA = pd.concat([htcx.corp_actions("dev"), htcx.corp_actions("conf")], ignore_index=True)
        R = pd.concat([htcx.daily_ratio("dev"), htcx.daily_ratio("conf")], ignore_index=True)
        win, (reserved, _) = (2021, 2024, "2021-01-04", "2024-12-31"), PD.htc_reserved("reference")
    res, dropped = {}, []
    for s in universe():
        I, integ = htcx.make(s, win[0], win[1], stage, CA, R, first=win[2], last=win[3])
        if len(I.b30) == 0:                      # delisted before the window (AGN, CELG in confirmation): recorded, not evaluated
            dropped.append(s)
            continue
        if reserved is not None:
            I.reserved[:] = I.sess.index.isin(reserved)
        res[s] = (I, integ)
    integ = {s: v[1] for s, v in res.items()}
    integ["_delisted_before_window"] = dropped
    return {s: v[0] for s, v in res.items()}, integ, R


def trades(insts, years, t0, t1=None):
    import htc2_eval as H2
    T, status = H2.run_trades(insts, "A", years)
    if len(T):
        T = T[(T["trig_end"] >= t0) & ((T["trig_end"] < t1) if t1 else True)].reset_index(drop=True)
    return T, status


def stats(t, years):
    import htc2_eval as H2
    import htc_eval as E
    s = H2.stats(t, years)
    if not len(t):
        return s
    r = t.sort_values("exit_time")["R"].to_numpy()
    streak = mx = 0
    for v in r:
        streak = streak + 1 if v <= 0 else 0
        mx = max(mx, streak)
    weeks = len(years) * 52.18 - (4.4 if years[0] == 2016 else 0.0)
    s.update(boot_lb90=E.boot_lb(t), median=float(np.median(r)),
             payoff=float(s["avg_win"] / abs(s["avg_loss"])) if s["avg_loss"] < 0 else None,
             longest_losing_streak=int(mx), trades_per_week=float(len(r) / weeks),
             exp_base=float(t["R_base"].mean()), cost_R_mean=float(t["cost_R"].mean()))
    return s


def pf(r):
    r = np.asarray(r, float)
    l = -r[r <= 0].sum()
    return float(r[r > 0].sum() / l) if l > 0 else float("inf")


def breadth(P):
    g = P.groupby("sym")["R"].agg(["size", "sum"])
    elig = g[g["size"] >= 5]
    pos_share = float((elig["sum"] > 0).mean()) if len(elig) else 0.0
    tot_pos = g["sum"].clip(lower=0).sum()
    # C9 share (clarified before freeze): top instrument's net / sum of positive instrument nets
    top = float(g["sum"].max() / tot_pos) if tot_pos > 0 else float("inf")
    return {"instruments_ge5": int(len(elig)), "share_positive": pos_share, "top_instrument_share_of_net": top,
            "top_instrument": str(g["sum"].idxmax()), "positive_sum_R": float(tot_pos)}


def criteria(Pst, excess, setup_wk, br, years_needed):
    C = {"C1": Pst["win"] >= 0.50, "C2": Pst["exp"] >= 0.30, "C3": Pst["pf"] >= 1.75, "C4": Pst["max_dd"] <= 15,
         "C5": Pst["years_positive"] >= years_needed and Pst["worst_year"] >= -3, "C6_ex_top5": Pst["ex_top5"] > 0,
         "C6_boot": Pst["boot_lb90"] > 0, "C7": excess >= 0.10, "C8": setup_wk >= 2.0,
         "C9": br["share_positive"] >= 0.60 and br["top_instrument_share_of_net"] <= 0.30}
    C = {k: bool(v) for k, v in C.items()}
    if all(C.values()):
        tier = "PASS"
    elif all(v for k, v in C.items() if k not in ("C6_boot", "C8")):
        tier = "INCONCLUSIVE"
    elif (Pst["exp"] >= 0.15 and Pst["pf"] >= 1.35 and Pst["win"] >= 0.45 and excess >= 0.05 and Pst["ex_top5"] > 0
          and Pst["years_positive"] >= years_needed - 1 and Pst["max_dd"] <= 20):
        tier = "PROMISING"
    else:
        tier = "UNSUCCESSFUL"
    return C, tier


def gaps(P):
    L = -P.loc[P["R"] < 0, "R"].sum()
    sg = P[P["exit_reason"] == "stop_gap"]
    return {"stop_gap_share": float(len(sg) / len(P)), "stop_gap_mean_R": float(sg["R"].mean()) if len(sg) else None,
            "stop_gap_share_of_losses": float(-sg.loc[sg["R"] < 0, "R"].sum() / L) if L > 0 else None,
            "trades_R_below_minus_1_10": int((P["R"] < -1.10).sum()), "overnight_R_total": float(P["overnight_R"].sum()),
            "intraday_R_total": float(P["intraday_R"].sum()), "discontinuity_exits": int((P["exit_reason"] == "discontinuity_exit").sum()),
            "data_end_exits": int(P["exit_reason"].astype(str).str.contains("data_end").sum())}


def account(T, first, last_start):
    import im
    wins = list(pd.period_range(first, last_start, freq="M"))
    Ws = [htcx.overlay(T, w) for w in wins]
    Wk = [htcx.overlay(T, w, capital=10_000.0) for w in wins]
    sch, k10 = im.summarize(Ws), im.summarize(Wk, capital=10_000.0)
    wk = np.concatenate([w["week_pnl"] for w in Wk]) / 10_000.0
    mo = np.concatenate([w["month_pnl"] for w in Wk]) / 10_000.0
    dd_unit = max(w["max_dd"] for w in Wk) / 10_000.0
    req = {}
    for label, m in (("mean_week", wk.mean()), ("median_week", np.median(wk)), ("mean_month", mo.mean() / 4)):
        if m > 0:
            mult = 0.6 / m
            req[label] = {"notional_per_1_designated": round(float(mult), 2),
                          "by_month_capital": {str(c): round(float(c * mult)) for c in sorted(set(htcx.CAPITAL))},
                          "implied_worst_dd_pct_of_notional": round(float(dd_unit * 100), 2),
                          "implied_worst_dd_usd_at_40000_designated": round(float(40000 * mult * dd_unit)),
                          "mean_dollar_risk_per_trade_at_40000_designated": round(float(np.mean([w["mean_dollar_risk"] for w in Wk]) * 4 * mult))}
        else:
            req[label] = "not attainable: non-positive net per week"
    return {"schedule": sch, "constant_10k": k10, "weekly_return_on_notional_mean_median_pct": [round(float(wk.mean() * 100), 4), round(float(np.median(wk) * 100), 4)],
            "capital_required_for_goals": req,
            "overlay_trades_per_week_median": round(float(np.median([w["trades"] for w in Wk]) / 52.18), 3)}


def per_inst(T, P, years):
    out = {}
    for s in sorted(set(T["sym"])):
        a, b = T[T["sym"] == s], P[P["sym"] == s]
        out[s] = {"setup_n": int(len(a)), "setup_exp": round(float(a["R"].mean()), 3), "setup_net": round(float(a["R"].sum()), 2),
                  "port_n": int(len(b)), "port_win": round(float((b["R"] > 0).mean()), 3) if len(b) else None,
                  "port_exp": round(float(b["R"].mean()), 3) if len(b) else None, "port_net": round(float(b["R"].sum()), 2)}
    return out


def run_stage(stage):
    import htc
    import htc2_eval as H2
    years = DEV_YEARS if stage == "dev" else CONF_YEARS
    t0, t1 = (DEV_START, None) if stage == "dev" else (CONF_START, CONF_END)
    insts, integ, R = build(stage)
    T, status = trades(insts, years, t0, t1)
    P = htc.portfolio(T)
    Pst, Tst = stats(P, years), stats(T, years)
    C = H2.control(insts, T, "A")
    excess = float(T["R"].mean() - C["R"].mean())
    br = breadth(P)
    crit, tier = criteria(Pst, excess, Tst["trades_per_week"], br, 5 if stage == "dev" else 2)
    if stage == "dev":
        bi = {s: htc.load(s) for s in ("SPY", "QQQ")}
        TB, _ = trades(bi, years, t0)
    else:
        import periods as PD
        bi = {s: PD.htc_inst(s, "reference")[0] for s in ("SPY", "QQQ")}
        TB, _ = trades(bi, years, t0, t1)
    PB = htc.portfolio(TB)
    comb = htc.portfolio(pd.concat([T, TB], ignore_index=True))
    out = {"tier": tier, "criteria": crit, "portfolio": Pst, "setup": Tst, "control_mean_R": float(C["R"].mean()),
           "control_n": int(len(C)), "excess_R": excess, "breadth": br, "scan_status": status,
           "per_instrument": per_inst(T, P, years), "distinct_daily": htcx.daily_corr(insts, R, "2016-02-01" if stage == "dev" else "2022-01-03"),
           "instruments_positive_net_portfolio": int((P.groupby("sym")["R"].sum() > 0).sum()),
           "cost_sensitivity_extra_10bp_round_trip": {"portfolio_exp": float((P["R"] - 0.001 * P["fill"] / P["risk"]).mean()),
                                                      "portfolio_pf": pf(P["R"] - 0.001 * P["fill"] / P["risk"])},
           "distinct_trades": htcx.clustering(P, insts, ref=PB), "gaps": gaps(P),
           "exit_mix": P["exit_reason"].value_counts().to_dict(), "t1_rate": float(P["t1_hit"].mean()),
           "hold_sessions_median": float(P["hold_sessions"].median()), "mfe_R_median": float(P["mfe_R"].median()),
           "mae_R_median": float(P["mae_R"].median()), "benchmark_spy_qqq": {"portfolio": stats(PB, years), "setup_n": int(len(TB))},
           "combined_descriptive": stats(comb, years), "integrity": integ}
    first, last = ("2016-02", "2021-01") if stage == "dev" else ("2022-01", "2024-01")
    out["account"] = account(T, first, last)
    OUT.mkdir(exist_ok=True)
    T.drop(columns=[c for c in ("legs", "stops_hist") if c in T], errors="ignore").to_csv(OUT / f"trades_setup_{stage}.csv.gz", index=False)
    P.drop(columns=[c for c in ("legs", "stops_hist") if c in P], errors="ignore").to_csv(OUT / f"trades_portfolio_{stage}.csv.gz", index=False)
    return out


def git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True)


def integrity_check():
    chk = {}
    for line in (HERE / "htcx_freeze.sha256").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            h, p = line.split()
            chk[p] = hashlib.sha256((ASPS / p).read_bytes()).hexdigest() == h
    for line in (HERE / "data_manifest.sha256").read_text().splitlines():
        h, p = line.split()
        if not hashlib.sha256((htcx.CACHE / p).read_bytes()).hexdigest() == h:
            chk["data_manifest"] = False
    chk.setdefault("data_manifest", True)
    chk["committed_unmodified"] = git("status", "--porcelain", "--", str(ASPS)).stdout.strip() == ""
    return chk


def started(mode):
    p = OUT / "execution_record.jsonl"
    recs = [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
    return any(r.get("mode") == mode for r in recs)


def main(mode):
    OUT.mkdir(exist_ok=True)
    if mode == "integrity":
        _, integ, _ = build("dev")
        (OUT / "integrity_dev.json").write_text(json.dumps(integ, indent=1))
        integ = {k: v for k, v in integ.items() if not k.startswith("_")}
        low = {s: {y: c for y, c in v["coverage"].items() if c["slots_share"] < 0.95} for s, v in integ.items()}
        print(json.dumps({"low_coverage": {s: v for s, v in low.items() if v},
                          "discontinuities": {s: v["discontinuities"] for s, v in integ.items() if v["discontinuities"]},
                          "unexplained": {s: v["unexplained_ratio_jumps"] for s, v in integ.items() if v["unexplained_ratio_jumps"]},
                          "inferred": {s: v["inferred_distributions"] for s, v in integ.items() if v["inferred_distributions"]},
                          "dividends": {s: v["dividends"] for s, v in integ.items()},
                          "insane_rows": sum(v["rows_insane_dropped"] for v in integ.values()),
                          "last_bar_before_2021_12": {s: v["last_bar"] for s, v in integ.items() if v["last_bar"] and v["last_bar"] < "2021-12-01"}}))
        return
    if mode == "count":
        import htc_eval as E
        insts, _, _ = build("dev")
        X, st = E.executable(insts, "30m")
        X = X[X["trig_end"] >= DEV_START] if len(X) else X
        c = X.groupby(["sym", "year"]).size().unstack(fill_value=0) if len(X) else pd.DataFrame()
        res = {"executable_total": int(len(X)), "per_week": round(len(X) / (6 * 52.18 - 4.4), 3),
               "per_year": {int(k): int(v) for k, v in X.groupby("year").size().items()},
               "per_instrument_min_median_max": [int(c.sum(1).min()), float(c.sum(1).median()), int(c.sum(1).max())], "statuses": st}
        (OUT / "counts_dev.json").write_text(json.dumps(res, indent=1))
        print(json.dumps(res))
        return
    res_p = OUT / "results.json"
    head, chk = git("rev-parse", "HEAD").stdout.strip(), integrity_check()
    if not all(chk.values()):
        sys.exit("integrity failed: " + json.dumps(chk))
    start = dt.datetime.now(dt.timezone.utc).isoformat()
    if started(mode):
        sys.exit(f"refused: {mode} already started once (a crashed run is not repeated silently)")
    (OUT / "execution_record.jsonl").open("a").write(json.dumps({"mode": mode, "event": "started", "start_utc": start, "head": head}) + "\n")
    if mode == "evaluate":
        if res_p.exists():
            sys.exit("refused: development already run")
        out = {"head": head, "integrity": chk, "development": run_stage("dev")}
        out["confirmation"] = ("PENDING (U3 data)" if out["development"]["tier"] in ("PASS", "INCONCLUSIVE")
                               else "NOT RUN (development not PASS/INCONCLUSIVE)")
        res_p.write_text(json.dumps(out, indent=1, default=str))
        verdict = out["development"]["tier"]
    elif mode == "confirm":
        out = json.loads(res_p.read_text())
        if out["confirmation"] != "PENDING (U3 data)":
            sys.exit("refused: confirmation not allowed or already run")
        c = run_stage("conf")
        c["verdict"] = "CONFIRMED" if c["tier"] == "PASS" else "NOT CONFIRMED"
        out["confirmation"] = c
        out["confirm_head"] = head
        res_p.write_text(json.dumps(out, indent=1, default=str))
        verdict = c["verdict"]
    (OUT / "execution_record.jsonl").open("a").write(json.dumps({"mode": mode + "_completed", "start_utc": start, "head": head, "verdict": verdict}) + "\n")
    d = out["development"]
    print(json.dumps({"dev_tier": d["tier"], "criteria": d["criteria"], "confirmation": out["confirmation"] if isinstance(out["confirmation"], str) else out["confirmation"]["verdict"]}))


if __name__ == "__main__":
    main(sys.argv[1])
