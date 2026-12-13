"""B1 V3 Configuration 1 runner (rules frozen in C1_SPEC.md / c1_spec.json at ba71f3f).
Run from research/asps/source: python ../b1v3/c1_run.py ../b1v3/evidence/c1"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import phase1 as P1  # noqa: E402
import rev  # noqa: E402
import rev2  # noqa: E402
from rev_run import attach, extras  # noqa: E402

MIN = rev.MIN
KEY = ["instrument", "opp"]


def attribution(base, arm):
    b = base.set_index(KEY)
    a = arm.set_index(KEY)
    rows = []
    for k, r in a.iterrows():
        if k not in b.index:
            cls, dmin = "new", None
        elif int(b.loc[k, "e"]) == int(r["e"]):
            cls, dmin = "unchanged", 0
        else:
            cls, dmin = "moved", (int(r["fill_ns"]) - int(b.loc[k, "fill_ns"])) / MIN
        rows.append({"instrument": k[0], "opp": k[1], "class": cls, "entry_shift_min": dmin, "net_R": r["net_R"],
                     "base_net_R": b.loc[k, "net_R"] if k in b.index else None, "year": pd.Timestamp(r["session"]).year,
                     "mfe_R": r["mfe_R"], "mae_R": r["mae_R"]})
    for k, r in b.iterrows():
        if k not in a.index:
            rows.append({"instrument": k[0], "opp": k[1], "class": "lost", "entry_shift_min": None, "net_R": None,
                         "base_net_R": r["net_R"], "year": pd.Timestamp(r["session"]).year, "mfe_R": r["mfe_R"], "mae_R": r["mae_R"]})
    return pd.DataFrame(rows)


def attr_summary(d):
    out = {}
    for c, g in d.groupby("class"):
        v = g.net_R if c != "lost" else g.base_net_R
        out[c] = {"n": int(len(g)), "net_R": round(float(v.sum()), 3), "profitable_pct": round(float((v > 0).mean()), 3),
                  "base_net_R_same_opps": round(float(g.base_net_R.fillna(0).sum()), 3),
                  "by_year": {str(y): round(float(x), 2) for y, x in v.groupby(g.year).sum().items()},
                  "by_instrument": {i: round(float(x), 2) for i, x in v.groupby(g.instrument).sum().items()},
                  "mfe_median": round(float(g.mfe_R.median()), 3), "mae_median": round(float(g.mae_R.median()), 3),
                  "entry_shift_min": g.entry_shift_min.dropna().tolist() if c == "moved" else None}
    return out


def main(out):
    import b1v2 as B
    import model as F
    from cont import lows5
    from lab5.structure.common import fractal_idx
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    sym_of = {id(P[s][1]): s for s in P}
    ia, pre = B.intents_a(R, R3, P)
    keep, ev_keep = rev2.intents(R, R3, P, True)
    c1, ev_c1 = rev2.intents(R, R3, P, False)
    chk = {"gate_kept_reproduces_A0_intents": rev2.key(keep) == rev2.key(ia) and len(ev_keep) == len(pre),
           "C1_events_equal_A0_events": len(ev_c1) == len(pre)}
    books, leds, logs = {}, {}, {}

    def run(name, ints):
        for bk in ("setup", "portfolio"):
            legs = {}
            with rev.managed("R3", legs, sym_of, refs):
                tr, led = B.replay(R, P, C, ints, pre, bk == "portfolio")
            x = attach(P1.diagnostics(tr, P, C), legs, P, R)
            assert not pd.DatetimeIndex(x.session).isin(reserved).any()
            assert not x.duplicated(KEY).any()
            assert ((x.fill_ns - x.t) == MIN).all() and (x.fill <= x.limit + 1e-10).all()
            books[name, bk], leds[name, bk], logs[name, bk] = x, led, legs
            x.to_csv(out / f"{name}_{bk}_trades.csv.gz", index=False)
            led.to_csv(out / f"{name}_{bk}_orders.csv.gz", index=False)
            print(name, bk, len(x), round(float(x.net_R.sum()), 2), flush=True)

    run("BASE", ia)
    for bk in ("setup", "portfolio"):
        prev = pd.read_csv(HERE / f"evidence/revisions/R3_{bk}_trades.csv.gz", float_precision="round_trip")
        g = books["BASE", bk]
        chk[f"BASE_reproduces_R3_{bk}"] = bool(len(prev) == len(g) and all((prev[c].to_numpy() == g[c].to_numpy()).all() for c in P1.COLS))
    if not all(chk.values()):
        (out / "checks.json").write_text(json.dumps(chk, indent=1))
        raise SystemExit("reproduction failed: stop")
    run("C1", c1)

    # ---------------- stop-event integrity (C1 setup book) and perturbation with structure regeneration
    ok = {"stop_below_event_low": True, "stop_tighter": True, "protected_positive_tp1": True, "protected_increases_tp2": True,
          "portions_sum_to_one": True}
    events = []
    x = books["C1", "setup"]
    kbo = {(r.instrument, r.e): int(str(r.opp).split(":")[1]) for r in x.itertuples()}
    for (sym, e), (Pp, log) in logs["C1", "setup"].items():
        m = P[sym][1]
        ok["portions_sum_to_one"] &= abs(sum(p["w"] for p in Pp) - 1) < 1e-12
        prevp = None
        for l in log:
            if l["stop"] is None:
                continue
            ok["stop_below_event_low"] &= bool(l["stop"] < m["low"][l["k"]])
            ok["stop_tighter"] &= bool(l["stop"] > l["prev_stop"])
            if l["after"] == "TP1":
                ok["protected_positive_tp1"] &= bool(l["protected_R"] > 0)
                prevp = l["protected_R"]
            elif prevp is not None:
                ok["protected_increases_tp2"] &= bool(l["protected_R"] > prevp)
            events.append((sym, l["k"], kbo[sym, e]))
    chk.update(ok)
    rng = np.random.default_rng(17)
    samp = [events[i] for i in rng.choice(len(events), min(40, len(events)), replace=False)]
    same = 0
    fn = R["internal"]["fractal_n"]
    for sym, k, kb in samp:
        X, m = P[sym][0], P[sym][1]
        t0 = int(m["t"][k])
        cx = X["cx"].copy()
        cut = cx["t"].to_numpy() > t0
        H, L, Cc = (cx[c].to_numpy(float).copy() for c in ("H", "L", "C"))
        H[cut], L[cut], Cc[cut] = 1e6, 1.0, 1.0
        cx["H"], cx["L"], cx["C"] = H, L, Cc
        hi, lo = fractal_idx(pd.DataFrame({"high": H, "low": L}), fn)
        frac = {1: (hi, hi + fn, H[hi]), -1: (lo, lo + fn, L[lo])}
        f = dict(FIVE[sym])
        c5 = f["end5"] > t0
        for c in ("H5", "L5", "C5", "O5"):
            f[c] = np.where(c5, 1.0, f[c])
        rf = rev.Refs({**X, "cx": cx, "frac": frac}, f, lows5(f))
        same += int((refs[sym].ref15(kb, t0)[0], refs[sym].ref5(kb, t0)[0]) == (rf.ref15(kb, t0)[0], rf.ref5(kb, t0)[0]))
    chk["perturbation_with_regeneration"] = {"sampled": len(samp), "unchanged": same}

    # ---------------- comparisons and frozen criteria
    def summ(name, bk):
        x = books[name, bk]
        s = P1.arm_summary(R, P, C, x, leds[name, bk])
        s.update(extras(x))
        s["years_positive"] = int(sum(v > 0 for v in s["by_year"].values()))
        return s
    S = {(n, bk): summ(n, bk) for n in ("BASE", "C1") for bk in ("setup", "portfolio")}
    cmp = {bk: P1.weekly_diff(books["BASE", bk], books["C1", bk]) for bk in ("setup", "portfolio")}
    att = {bk: attribution(books["BASE", bk], books["C1", bk]) for bk in ("setup", "portfolio")}
    for bk, d in att.items():
        d.to_csv(out / f"attribution_{bk}.csv.gz", index=False)
    a, b = S["BASE", "setup"], S["C1", "setup"]
    only = att["setup"][att["setup"]["class"].isin(["new", "moved"])]
    crit = {"1_class": cmp["setup"]["class"] in ("supported", "directionally supported"),
            "2_dd_not_deeper": b["realized_dd"]["max_R"] <= a["realized_dd"]["max_R"] + 1e-9,
            "3_pos_years_not_fewer": b["years_positive"] >= a["years_positive"],
            "4_profitable_pct_not_lower": b["profitable_pct"] >= a["profitable_pct"] - 1e-12,
            "5_c1_only_net_positive": bool(only.net_R.sum() > 0)}
    a, b = S["BASE", "portfolio"], S["C1", "portfolio"]
    crit.update({"6_portfolio_delta_nonnegative": cmp["portfolio"]["delta_net_R"] >= 0,
                 "7_portfolio_dd_within_1R": b["realized_dd"]["max_R"] <= a["realized_dd"]["max_R"] + 1.0,
                 "8_portfolio_pos_years_not_fewer": b["years_positive"] >= a["years_positive"],
                 "9_portfolio_profitable_pct_within_1pt": b["profitable_pct"] >= a["profitable_pct"] - 0.01})
    bench = {}
    for n in ("R0", "R1"):
        for bk in ("setup", "portfolio"):
            x = pd.read_csv(HERE / f"evidence/revisions/{n}_{bk}_trades.csv.gz")
            bench[f"A0x{n}_{bk}"] = {"n": int(len(x)), "net_R": round(float(x.net_R.sum()), 3), "profitable_pct": round(float((x.net_R > 0).mean()), 3)}
    res = {"spec_sha256": {l.split()[1]: l.split()[0] for l in (HERE / "c1_spec.sha256").read_text().splitlines()},
           "checks": chk, "comparisons": cmp, "criteria": crit, "decision": "retain C1" if all(crit.values()) else "reject C1 (keep A0 entries)",
           "attribution": {bk: attr_summary(d) for bk, d in att.items()},
           "arms": {f"{n}_{bk}": s for (n, bk), s in S.items()}, "benchmarks": bench}
    (out / "results.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(json.dumps({"checks": chk, "comparisons": {k: (round(v["delta_net_R"], 2), v["ci95"], v["class"]) for k, v in cmp.items()},
                      "criteria": crit, "decision": res["decision"], "attribution": res["attribution"]}, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1])
