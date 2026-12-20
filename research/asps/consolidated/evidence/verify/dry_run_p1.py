import json, sys, numpy as np, pandas as pd
sys.path.insert(0, "../consolidated")
import run_all as A, periods as PD, runners as RN, v3x
per, P_ = "development", "P1"; years = RN.YEARS[per]
R, R3, P, FIVE, reserved, sess, n_res = PD.prepare(per)
mu, mctx = A.market_context(P, sess, years)
ctx = {"mu": mu, "sess": sess.index.values}
out = {"market_ok": all(v["sessions"] > 1000 for v in mctx.values())}
for name, which in (("B1 R3", "R3"), ("B1 T", "T")):
    books, c = RN.b1_books(R, R3, P, FIVE, reserved, years, which)
    m = A.metrics(RN.b1_std(books["portfolio"], name, "portfolio"), P_, ctx)
    out[name] = {"n": m["n"], "total_stress": m["total_stress"], "keys": len(m), "checks": all(c.values())}
for name in ("V3_D",):
    b = RN.v3_books(R, R3, P, name, v3x.HIST)
    m = A.metrics(RN.v3_std(R, b["portfolio"], name, "portfolio", P), P_, ctx)
    out[name + "_hist"] = {"n": m["n"], "total_stress": m["total_stress"], "drift_adj_total_is_num": m["drift_adj_total"] is not None}
    try:
        b = RN.v3_books(R, R3, P, name, v3x.CORR)
        t = RN.v3_std(R, b["portfolio"], name, "portfolio", P)
        m = A.metrics(t, P_, ctx)
        out[name + "_corr_ran"] = bool(len(m) > 30 and t[["entry_ns", "exit_ns", "stress_R", "fill"]].notna().all().all())
    except Exception as e:
        out[name + "_corr_ran"] = "ERROR " + repr(e)[:300]
minute = {s: (P[s][1]["t"], P[s][1]["open"]) for s in P}
def mopen(sym, ns):
    t, o = minute[sym]; i = int(np.searchsorted(t, ns)); return float(o[i]) if i < len(t) and t[i] == ns else np.nan
insts = {s: PD.htc_inst(s, per)[0] for s in PD.SYMS}
books, st = RN.htc_books(insts, "A", years)
t = RN.htc_std(books["portfolio"], "HTC-A", "portfolio")
m = A.metrics(t, P_, ctx)
L = RN.htc_latency(books["portfolio"], mopen)
out["HTC-A"] = {"n": m["n"], "total_stress": m["total_stress"], "ex_div": m.get("exp_stress_ex_div"), "lat_finite": int(np.isfinite(L["R_lat"]).sum())}
print(json.dumps(out, indent=1, default=str))
