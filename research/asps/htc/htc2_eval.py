"""HTC2 focused continuation cycle (htc2_contract.json, HTC2_SPEC.md). One run:
  1. development 2016-2021, SPY and QQQ: management A (htc.simulate) and B (htc.simulate_full) on every executable
     V30 setup; setup book, SPY+QQQ portfolio book, matched control per management, criteria C1-C8, tier;
  2. frozen selection rule;
  3. reference 2022-2024: the selected management only, unmodified (2021 warm-up; sealed-manifest reserved sessions
     computed by script, no date printed).
Writes evidence/htc2/. Refuses a second run."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import htc
import htc_eval as E

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
REPO = ASPS.parent.parent
CON = json.loads((HERE / "htc2_contract.json").read_text())
OUT = HERE / "evidence/htc2"
REF = ASPS / "dev/data/cache/lab5_ref"
SYMS = ("SPY", "QQQ")
DEV_YEARS = list(range(2016, 2022))
REF_YEARS = [2022, 2023, 2024]
SIM = {"A": htc.simulate, "B": htc.simulate_full}


# ===================================================================== metrics
def stats(t, years, col="R"):
    if len(t) == 0:
        return {"n": 0}
    r = t[col].to_numpy()
    w, l = r[r > 0].sum(), -r[r <= 0].sum()
    eq = t.sort_values("exit_time")[col].cumsum().to_numpy()
    dd = float(np.max(np.maximum.accumulate(np.r_[0.0, eq]) - np.r_[0.0, eq]))
    yr = t.groupby("year")[col].sum().reindex(years, fill_value=0.0)
    srt = np.sort(r)[::-1]
    return {"n": int(len(r)), "win": float((r > 0).mean()), "exp": float(r.mean()),
            "pf": float(w / l) if l > 0 else float("inf"), "net": float(r.sum()), "max_dd": dd,
            "per_year": {int(k): round(float(v), 2) for k, v in yr.items()},
            "trades_by_year": {int(k): int(v) for k, v in t.groupby("year").size().reindex(years, fill_value=0).items()},
            "years_positive": int((yr > 0).sum()), "worst_year": float(yr.min()), "ex_top5": float(srt[5:].sum()),
            "trades_per_year": float(len(r) / len(years)),
            "avg_win": float(r[r > 0].mean()) if (r > 0).any() else 0.0,
            "avg_loss": float(r[r <= 0].mean()) if (r <= 0).any() else 0.0}


def control(insts, trades, mg, reps=20, seed=0):
    """Matched random-entry control (htc_eval.control logic), managed by management mg."""
    rng = np.random.default_rng(seed)
    out = []
    for sym, g in trades.groupby("sym"):
        I = insts[sym]
        ok = E.d1_simple(I, None)
        tb = I.tf["30m"]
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
                c = SIM[mg](I, sig, control=(tr["risk_fill_atr"], tr["room_fill"], t2r))
                if c["status"] == "trade":
                    out.append({"sym": sym, "year": tr["year"], "R": c["R"]})
    return pd.DataFrame(out)


def run_trades(insts, mg, years):
    rows, status = [], {}
    for sym, I in insts.items():
        sig = htc.scan(I, "30m")
        for st, n in sig["status"].value_counts().items():
            status[st] = status.get(st, 0) + int(n)
        for _, r in sig[sig["status"] == "signal"].iterrows():
            if int(I.sess.index[int(r["s"])].year) not in years:
                continue
            t = SIM[mg](I, r.to_dict())
            status[t["status"]] = status.get(t["status"], 0) + 1
            if t["status"] == "trade":
                t["year"] = int(I.sess.index[t["entry_s"]].year)
                rows.append(t)
    return pd.DataFrame(rows), status


def describe(T, P, years):
    return {"exit_reasons_setup": T["exit_reason"].value_counts().to_dict(),
            "by_instrument_portfolio": {s: stats(g, years) for s, g in P.groupby("sym")},
            "base_cost_portfolio": stats(P, years, "R_base"),
            "h_traded_through_rate": float(T["t1_hit"].mean()),
            "mfe_R_median": float(T["mfe_R"].median()), "mae_R_median": float(T["mae_R"].median()),
            "hold_sessions_median": float(T["hold_sessions"].median()),
            "overnight_R_mean": float(T["overnight_R"].mean()), "intraday_R_mean": float(T["intraday_R"].mean()),
            "ambiguous_share": float(T["ambiguous_exit"].mean()),
            "stop_raised_share": float(T["stops_hist"].map(len).gt(1).mean()),
            "dividend_R_total": float(T["div_R"].sum())}


def criteria(P, excess):
    a = CON["criteria_spy_qqq_portfolio_stressed"]
    C = {"C1": P["win"] >= a["C1_win_rate_min"], "C2": P["exp"] >= a["C2_expectancy_R_min"],
         "C3": P["pf"] >= a["C3_profit_factor_min"], "C4": P["max_dd"] <= a["C4_max_drawdown_R_max"],
         "C5": P["years_positive"] >= 5 and P["worst_year"] >= -3, "C6_ex_top5": P["ex_top5"] > 0,
         "C6_boot": P["boot_lb90"] > 0, "C7": excess >= 0.10, "C8": P["trades_per_year"] >= 6}
    C = {k: bool(v) for k, v in C.items()}
    if all(C.values()):
        v = "PASS"
    elif all(C[k] for k in ("C1", "C2", "C3", "C4", "C5", "C6_ex_top5", "C7")):
        v = "INCONCLUSIVE"
    elif (P["exp"] >= 0.15 and P["pf"] >= 1.35 and P["win"] >= 0.45 and excess >= 0.05 and P["ex_top5"] > 0
          and P["years_positive"] >= 4 and P["max_dd"] <= 20):
        v = "PROMISING"
    else:
        v = "UNSUCCESSFUL"
    return C, v


def select(dev):
    elig = [m for m in ("A", "B") if dev[m]["portfolio"]["win"] >= 0.50 and dev[m]["portfolio"]["max_dd"] <= 15]
    pool = elig or ["A", "B"]
    ea, eb = (dev[m]["portfolio"]["exp"] if m in pool else -np.inf for m in ("A", "B"))
    if abs(ea - eb) < 0.005:
        sel = "B" if dev["B"]["portfolio"]["win"] > dev["A"]["portfolio"]["win"] else "A"
    else:
        sel = "A" if ea > eb else "B"
    return sel, elig


# ===================================================================== reference data (local, guarded)
def ref_minutes(sym, year):
    if sym not in SYMS or year not in REF_YEARS:
        raise PermissionError("reference read guard: SPY/QQQ 2022-2024 only")
    return pd.read_parquet(REF / f"{sym}_sip_split_1m_{year}.parquet")


def ref_inst(sym, reserved):
    sess = htc.B.sessions("2021-01-04", "2024-12-31")
    m = pd.concat([ref_minutes(sym, y) for y in REF_YEARS]).sort_index()
    m.index = pd.DatetimeIndex(m.index).tz_convert("UTC")
    g = m.groupby(m.index.floor("30min"))
    x30 = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                        "close": g["close"].last(), "volume": g["volume"].sum()})
    x30.index = x30.index.tz_convert(htc.B.TZ)
    dx = htc.B.load30(sym, "raw")
    dx = dx[(dx.index >= pd.Timestamp("2021-01-01", tz=htc.B.TZ)) & (dx.index < pd.Timestamp("2022-01-01", tz=htc.B.TZ))]
    x = pd.concat([dx[["open", "high", "low", "close", "volume"]], x30]).sort_index()
    r = htc.B.rth30(x, sess)
    sidx = pd.Series(np.arange(len(sess)), index=sess.index)
    b30 = pd.DataFrame({"start": r.index, "end": r["end"].to_numpy(), "open": r["open"].to_numpy(),
                        "high": r["high"].to_numpy(), "low": r["low"].to_numpy(), "close": r["close"].to_numpy(),
                        "s": sidx.reindex(r["session"]).to_numpy()})
    I = htc.make_inst(sym, sess, b30, reserved_dates=reserved, divs={}, disc=[])
    exp = htc.B.expected_slots(sess)
    got = b30.groupby("s").size().reindex(range(len(sess)), fill_value=0).to_numpy()
    ry = sess.index.year >= 2022
    integrity = {"sessions_ref": int(ry.sum()), "sessions_complete_ref": int((got[ry] == exp.to_numpy()[ry]).sum()),
                 "sessions_missing_ref": int((got[ry] == 0).sum()), "unaligned_ref": int((~r["aligned"][r["session"].dt.year >= 2022]).sum())}
    return I, integrity


def ref_reserved():
    sys.path.insert(0, str(ASPS / "source"))
    from lab5 import config
    from lab5 import replay_exclusion as rx
    c = config.load()
    dev_res = pd.DatetimeIndex(pd.read_csv(ASPS / "dev/replay_reserved_sessions_2016_2021.csv").session)
    cal = htc.B.sessions(c["periods.dev_start"], c["periods.dev_end"])
    manifest = json.loads((REPO / c["replay.manifest"]).read_text())      # sealed: script only, dates never printed
    ref = rx.reserved_sessions(manifest, cal.index, c["replay_exclusion.buffer_sessions"])
    ref = ref[(ref.year >= 2022) & (ref.year <= 2024)]
    return dev_res.union(ref), int(len(ref))


def ref_class(P, n_exec):
    k = CON["reference"]
    if n_exec < k["minimum_executable_setups"] or P.get("n", 0) == 0:
        return "INSUFFICIENT"
    if P["exp"] >= 0.15 and P["pf"] >= 1.35 and P["max_dd"] <= 15:
        return "CONFIRMS"
    return "SUPPORTS WEAKLY" if P["exp"] > 0 else "CONTRADICTS"


# ===================================================================== run
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "results.json").exists():
        sys.exit("HTC2 already run; single run only")
    res = {"development": {}}
    insts = {s: htc.load(s) for s in SYMS}
    for mg in ("A", "B"):
        T, status = run_trades(insts, mg, DEV_YEARS)
        PB = htc.portfolio(T)
        ctl = control(insts, T, mg)
        S_setup, S_port = stats(T, DEV_YEARS), stats(PB, DEV_YEARS)
        S_port["boot_lb90"] = E.boot_lb(PB)
        cexp = float(ctl["R"].mean())
        excess = S_setup["exp"] - cexp
        C, v = criteria(S_port, excess)
        res["development"][mg] = {"setup": S_setup, "portfolio": S_port, "control_exp": cexp, "control_n": int(len(ctl)),
                                  "excess": excess, "criteria": C, "tier": v, "status_counts": status,
                                  "descriptive": describe(T, PB, DEV_YEARS)}
        T.drop(columns=["legs", "stops_hist"]).to_csv(OUT / f"dev_{mg}_trades.csv.gz", index=False)
        PB[["sym", "entry_time", "exit_time", "exit_reason", "R"]].to_csv(OUT / f"dev_{mg}_portfolio.csv.gz", index=False)
    sel, elig = select(res["development"])
    res["selection"] = {"selected": sel, "eligible": elig,
                        "label": "selected" if elig else "selected without meeting the eligibility floor"}

    reserved, n_ref_res = ref_reserved()
    rinsts, integ = {}, {}
    for s in SYMS:
        rinsts[s], integ[s] = ref_inst(s, reserved)
    T, status = run_trades(rinsts, sel, REF_YEARS)
    PB = htc.portfolio(T) if len(T) else T
    S_setup, S_port = stats(T, REF_YEARS), stats(PB, REF_YEARS)
    if len(PB):
        S_port["boot_lb90"] = E.boot_lb(PB)
        a = CON["criteria_spy_qqq_portfolio_stressed"]
        objectives = {"C1": S_port["win"] >= a["C1_win_rate_min"], "C2": S_port["exp"] >= a["C2_expectancy_R_min"],
                      "C3": S_port["pf"] >= a["C3_profit_factor_min"], "C4": S_port["max_dd"] <= a["C4_max_drawdown_R_max"]}
    else:
        objectives = {}
    res["reference"] = {"management": sel, "executable_setups": int(len(T)), "setup": S_setup, "portfolio": S_port,
                        "classification": ref_class(S_port, len(T)), "objectives_descriptive": {k: bool(v) for k, v in objectives.items()},
                        "status_counts": status, "reserved_sessions_2022_2024_count": n_ref_res, "data_integrity": integ,
                        "descriptive": describe(T, PB, REF_YEARS) if len(T) else {}}
    if len(T):
        T.drop(columns=["legs", "stops_hist"]).to_csv(OUT / f"ref_{sel}_trades.csv.gz", index=False)
        PB[["sym", "entry_time", "exit_time", "exit_reason", "R"]].to_csv(OUT / f"ref_{sel}_portfolio.csv.gz", index=False)
    (OUT / "results.json").write_text(json.dumps(res, indent=1, default=str))

    rnd = lambda d: {k: (round(v, 3) if isinstance(v, float) else v) for k, v in d.items()}
    for mg, r in res["development"].items():
        print("DEV", mg, r["tier"], "excess", round(r["excess"], 3), "control", round(r["control_exp"], 3))
        print("  portfolio", rnd(r["portfolio"]))
        print("  setup", rnd({k: v for k, v in r["setup"].items() if k not in ("per_year", "trades_by_year")}))
        print("  criteria", r["criteria"])
    print("SELECTION", res["selection"])
    rr = res["reference"]
    print("REF", rr["management"], rr["classification"], "executable", rr["executable_setups"], "reserved(count)", n_ref_res)
    print("  portfolio", rnd(rr["portfolio"]))
    print("  objectives", rr["objectives_descriptive"], "integrity", integ)


if __name__ == "__main__":
    main()
