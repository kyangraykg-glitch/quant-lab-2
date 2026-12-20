"""HCR focused diagnostic (diag_protocol.json, frozen 93deef2). Single run; writes diagnostic/results.json and per-opportunity
records. Path statistics only: nothing here is a trade or a strategy return. HCR rules are imported unchanged (hcr.py frozen).
Holdout 2025+ never read (hcr.minutes guards SPY/QQQ 2016-2024)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import hcr  # noqa: E402
import hcr_eval as HE  # noqa: E402  (frozen: control_pool, PERIODS)

FE = HE.FE
NS = hcr.NS_MIN
OUT = HERE / "results.json"
PROTO = json.loads((HERE / "diag_protocol.json").read_text())
HZ = (15, 30, 60, 120)
KS = (0.5, 1.0, 2.0)
TT = hcr.P["trade_through"]
CROSS_ATR = 0.10
PRIMARY = ("fwd60", "fwd_exit", "fp1")


# ===================================================================== path statistics (long form)
def path(m, t_exit_s, e, ref, Rp, A, levels):
    """m: minute arrays (t0, s, o, h, l); e: entry minute; levels: {name: price}. Returns a dict of path statistics."""
    s = m["s"][e]
    kx = int(np.searchsorted(m["t0"], t_exit_s, side="left"))
    kx = min(kx, len(m["t0"]) - 1)
    if m["s"][kx] != s:                      # no time-exit minute in the data: last minute of the session
        kx = int(np.searchsorted(m["s"], s, side="right")) - 1
    o, h, l = m["o"][e:kx], m["h"][e:kx], m["l"][e:kx]
    n = len(o)
    if n == 0:
        return None
    o0, x_exit = o[0], m["o"][kx]
    r = {}
    for hz in HZ:
        k = min(int(np.searchsorted(m["t0"], m["t0"][e] + hz * NS, side="left")), kx)
        r[f"fwd{hz}"] = (m["o"][k] - o0) / A
    r["fwd_exit"] = (x_exit - o0) / A
    n60 = max(1, min(n, int(np.searchsorted(m["t0"][e:kx], m["t0"][e] + 60 * NS, side="left"))))
    r["mfe60"], r["mae60"] = (h[:n60].max() - o0) / A, (o0 - l[:n60].min()) / A
    r["mfe_exit"], r["mae_exit"] = (h.max() - o0) / A, (o0 - l.min()) / A
    stop = ref - Rp
    hit = np.flatnonzero(l <= stop)
    sidx = int(hit[0]) if len(hit) else n
    r["stopped"] = sidx < n
    r["mfe_bs_R"] = ((h[:sidx].max() if sidx > 0 else o0) - ref) / Rp
    for k in KS:
        T = ref + k * Rp
        th = np.flatnonzero(h >= T + TT)
        t = int(th[0]) if len(th) else n
        tgt = t < sidx or (t == sidx < n and t > 0 and o[t] >= T + TT)
        r[f"fp{k:g}"] = 1.0 if tgt else 0.0
    r["fp1"] = r.pop("fp1")
    for name, L in levels.items():
        th = np.flatnonzero(h >= L + TT)
        t = int(th[0]) if len(th) else n
        reached = t < sidx or (t == sidx < n and t > 0 and o[t] >= L + TT)
        r[f"{name}_reached"] = float(reached)
        if reached:
            ext = h[t:sidx].max() - L if sidx > t else (o[t] - L)
            r[f"{name}_crossed"] = float(ext >= CROSS_ATR * A)
            r[f"{name}_ext_atr"] = ext / A
            r[f"{name}_stopped_after"] = float(sidx < n)
        else:
            r[f"{name}_crossed"] = r[f"{name}_ext_atr"] = r[f"{name}_stopped_after"] = np.nan
    return r


# ===================================================================== opportunities and controls
def geometry(J, g):
    """Outcome-blind room decomposition (long form)."""
    A, ref, Lc, Pv = g["atr_d"], g["ref"], g["Lc"], g["P"]
    D, x, b = Pv - Lc, ref - Lc, hcr.P["stop_buf_atr"] * A
    jl = g["Pj"] + 1 + int(np.argmin(J.b5["l"][g["Pj"] + 1:g["j"] + 1]))
    roomP = (D - x) / (x + b)
    cls = None
    if g["status"] == "room_fail":
        cls = "TARGET_INTERPRETATION" if roomP >= 1.0 else ("LATE_CONFIRMATION" if x >= D / 2 else "RISK_GEOMETRY")
    return dict(depth_atr=D / A, retrace=x / D, k_pos=(g["K"] - Lc) / D, buffer_share_of_risk=b / (x + b),
                min_low_to_trigger=float((J.b5["t1"][g["j"]] - J.b5["t1"][jl]) / NS), roomP_R=roomP, room_class=cls)


def run():
    if OUT.exists():
        sys.exit("HCR diagnostic already recorded")
    insts, _ = hcr.load_all()
    ctxs = {s: hcr.contexts(I) for s, I in insts.items()}
    sigs = hcr.all_signals(insts, "nocontext", ctxs=ctxs)
    ref_csv = pd.read_csv(HE.EVF / "triggers_all.csv.gz")
    mine = pd.DataFrame([{k: g[k] for k in ("sym", "direction", "s", "j", "status")} for g in sigs])
    key = ["sym", "direction", "s", "j", "status"]
    repro = bool(len(mine) == len(ref_csv) and mine[key].sort_values(key).reset_index(drop=True)
                 .equals(ref_csv[key].sort_values(key).reset_index(drop=True)))
    if not repro:
        sys.exit("reproduction of the feasibility triggers failed")
    J_of = {(s, d): (I if d == "bull" else hcr.fbr.mirror(I)) for s, I in insts.items() for d in ("bull", "bear")}
    pools = {}
    for sym in insts:
        bull, bear, both = ctxs[sym]
        for d, c in (("bull", bull), ("bear", bear)):
            J = J_of[(sym, d)]
            al = c["ok"] & ~both
            for aligned, mask in ((True, al), (False, ~al)):
                pools[(sym, d, aligned)] = HE.control_pool(J, mask)
    rng = np.random.default_rng(0)
    rows, crow = [], []
    for i, g in enumerate(sigs):
        J = J_of[(g["sym"], g["direction"])]
        m = J.m
        s, A = g["s"], g["atr_d"]
        e = int(np.searchsorted(m["t0"], g["trig_end"], side="left"))
        if e >= len(m["t0"]) or m["s"][e] != s:
            continue
        lv = {"P": g["P"]}
        rT1 = (g["T1"] - g["ref"]) / g["Rp"] if g.get("T1") is not None else None
        if rT1 is not None:
            lv["T1"] = g["T1"]
        p = path(m, J.t_exit[s], e, g["ref"], g["Rp"], A, lv)
        if p is None:
            continue
        rec = dict(i=i, sym=g["sym"], direction=g["direction"], year=g["year"], aligned=g["ctx_aligned"], status=g["status"],
                   entry_time=int(m["t0"][e]), risk_atr=g["Rp"] / A, room1_R=rT1, t1_kind=g.get("t1_kind"), **geometry(J, g), **p)
        for k in [c for c in p if c.startswith(("fwd", "mfe", "mae"))]:
            rec[k + "_R"] = p[k] * A / g["Rp"] if k != "mfe_bs_R" else None
        rows.append(rec)
        ok, hour, yr = pools[(g["sym"], g["direction"], g["ctx_aligned"])]
        h = pd.Timestamp(g["trig_end"], tz="UTC").tz_convert(hcr.B.TZ).hour
        pool = np.flatnonzero(ok & (yr == g["year"]) & (hour == h))
        for q in (rng.choice(pool, 20, replace=True) if len(pool) else []):
            sc = int(J.b5["s"][q])
            ec = int(np.searchsorted(m["t0"], J.b5["t1"][q], side="left"))
            if ec >= len(m["t0"]) or m["s"][ec] != sc:
                continue
            Ac = float(J.atr_d[sc - 1])
            refc = float(J.b5["c"][q] + hcr.P["entry_slip"])
            Rpc = g["Rp"] / A * Ac
            lvc = {"P": refc + (g["P"] - g["ref"]) / g["Rp"] * Rpc}
            if rT1 is not None:
                lvc["T1"] = refc + rT1 * Rpc
            pc = path(m, J.t_exit[sc], ec, refc, Rpc, Ac, lvc)
            if pc is not None:
                crow.append(dict(i=i, entry_time=int(m["t0"][ec]), **pc))
    O, C = pd.DataFrame(rows), pd.DataFrame(crow)
    cm = C.groupby("i").mean(numeric_only=True)
    for k in ("fwd15", "fwd30", "fwd60", "fwd120", "fwd_exit", "mfe60", "mae60", "mfe_exit", "mae_exit", "mfe_bs_R",
              "fp0.5", "fp1", "fp2"):
        O["ctl_" + k] = O["i"].map(cm[k])
        O["ex_" + k] = O[k] - O["ctl_" + k]
    O["n_ctl"] = O["i"].map(C.groupby("i").size()).fillna(0).astype(int)
    res = summarise(O, C)
    res["reproduction_of_feasibility_triggers"] = repro
    res["counts"] = {"opportunities_aligned": int(O["aligned"].sum()), "non_aligned": int((~O["aligned"]).sum()),
                     "controls": int(len(C)), "opportunities_without_controls": int((O["n_ctl"] == 0).sum())}
    O.to_csv(HERE / "opportunities.csv.gz", index=False)
    C.to_csv(HERE / "controls.csv.gz", index=False)
    OUT.write_text(json.dumps(res, indent=1, default=lambda v: None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)))
    print(json.dumps(res["decision"], indent=1))


# ===================================================================== summaries
def bstat(df, col):
    d = df.dropna(subset=[col])
    if len(d) < 5:
        return {"n": int(len(d))}
    b = FE.boot(d[col], FE.months(d))
    return {"n": int(len(d)), "mean": float(d[col].mean()), "q05": b.get("q05"), "q95": b.get("q95")}


def group_summary(O, C):
    out = {"n": int(len(O))}
    for k in ("fwd15", "fwd30", "fwd60", "fwd120", "fwd_exit", "mfe60", "mae60", "mfe_exit", "mae_exit", "mfe_bs_R",
              "fp0.5", "fp1", "fp2"):
        out[k] = {"value": float(O[k].mean()), "control": float(O["ctl_" + k].mean()), "excess": bstat(O, "ex_" + k)}
    out["fwd_R"] = {k: float(O[k + "_R"].mean()) for k in ("fwd60", "fwd_exit")}
    out["median"] = {k: float(O[k].median()) for k in ("mfe_exit", "mae_exit", "mfe_bs_R", "risk_atr", "depth_atr")}
    out["stopped_rate"] = float(O["stopped"].mean())
    Ci = C[C["i"].isin(O["i"])]
    for L in ("T1", "P"):
        if f"{L}_reached" not in O:
            continue
        o, c = O.dropna(subset=[f"{L}_reached"]), Ci.dropna(subset=[f"{L}_reached"])
        orr, crr = o[o[f"{L}_reached"] == 1], c[c[f"{L}_reached"] == 1]
        out[f"level_{L}"] = {"n": int(len(o)), "reached": float(o[f"{L}_reached"].mean()) if len(o) else None,
                             "reached_control": float(c[f"{L}_reached"].mean()) if len(c) else None,
                             "crossed_given_reached": float(orr[f"{L}_crossed"].mean()) if len(orr) else None,
                             "crossed_given_reached_control": float(crr[f"{L}_crossed"].mean()) if len(crr) else None,
                             "stopped_after_reached": float(orr[f"{L}_stopped_after"].mean()) if len(orr) else None,
                             "median_extension_atr": float(orr[f"{L}_ext_atr"].median()) if len(orr) else None,
                             "crossed_diff_boot": FE.boot_diff(orr, crr, col=f"{L}_crossed") if len(orr) >= 5 else {}}
    return out


def room_summary(O):
    R = O[O["status"] == "room_fail"]
    if len(R) == 0:
        return {"n": 0}
    out = {"n": int(len(R)), "class_counts": R["room_class"].value_counts().to_dict(),
           "median": {k: float(R[k].median()) for k in ("retrace", "k_pos", "buffer_share_of_risk", "min_low_to_trigger",
                                                         "roomP_R", "room1_R", "risk_atr", "depth_atr")},
           "blocking_level_kind": R["t1_kind"].value_counts().to_dict(),
           "fp1": {"value": float(R["fp1"].mean()), "control": float(R["ctl_fp1"].mean()), "excess": bstat(R, "ex_fp1")},
           "mfe_bs_ge_1R": float((R["mfe_bs_R"] >= 1).mean()),
           "mfe_bs_R": {"value": float(R["mfe_bs_R"].mean()), "control": float(R["ctl_mfe_bs_R"].mean()), "excess": bstat(R, "ex_mfe_bs_R")},
           "blocking_level_crossed_given_reached": float(R.loc[R["T1_reached"] == 1, "T1_crossed"].mean()) if (R["T1_reached"] == 1).any() else None,
           "blocking_level_reached": float(R["T1_reached"].mean())}
    out["by_class"] = {c: {"n": int(len(g)), "fp1": float(g["fp1"].mean()), "ctl_fp1": float(g["ctl_fp1"].mean()),
                           "mfe_bs_ge_1R": float((g["mfe_bs_R"] >= 1).mean())} for c, g in R.groupby("room_class")}
    return out


def summarise(O, C):
    res = {"protocol": "diag_protocol.json (frozen 93deef2)", "periods": {}}
    dec = {}
    for name, years in HE.PERIODS.items():
        Op = O[O["year"].isin(years)]
        P = res["periods"][name] = {}
        for d in ("bull", "bear", "all"):
            Od = Op if d == "all" else Op[Op["direction"] == d]
            A, N = Od[Od["aligned"]], Od[~Od["aligned"]]
            P[d] = {"aligned": group_summary(A, C), "non_aligned": group_summary(N, C),
                    "by_status": {st: group_summary(g, C) for st, g in
                                  A.assign(st=np.where(A["status"] == "entry_ok", "executable",
                                                       np.where(A["status"] == "room_fail", "room_fail", "other"))).groupby("st")},
                    "room": room_summary(A),
                    "context_incremental": {k: FE.boot_diff(A.dropna(subset=["ex_" + k]), N.dropna(subset=["ex_" + k]), col="ex_" + k)
                                            for k in PRIMARY}}
    for d in ("bull", "bear"):
        full = res["periods"]["2016-2024"][d]["aligned"]
        q = {}
        for k in PRIMARY:
            ex = full[k]["excess"]
            sub = [res["periods"][p][d]["aligned"][k]["excess"].get("mean") for p in ("2016-2021", "2022-2024")]
            q[k] = bool(ex.get("mean") is not None and ex["mean"] >= 0.05 and (ex.get("q05") or -1) > 0
                        and all(v is not None and v > 0 for v in sub))
        ci = res["periods"]["2016-2024"][d]["context_incremental"]
        dec[d] = {"meaningful_directional_advantage": any(q.values()), "qualifying_measures": [k for k, v in q.items() if v],
                  "context_incremental_meaningful": {k: bool(ci[k] and ci[k]["diff"] >= 0.05 and ci[k]["q05"] > 0) for k in PRIMARY}}
    dec["close_hcr"] = not any(dec[d]["meaningful_directional_advantage"] for d in ("bull", "bear"))
    res["decision"] = dec
    return res


if __name__ == "__main__":
    run()
