"""B1 V3 Configuration N runner (rules, criteria, tiers and diagnostics frozen in N_SPEC.md / n_spec.json at ff4af97).
Run from research/asps/source: python ../b1v3/n_run.py ../b1v3/evidence/n"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import natrisk as N  # noqa: E402
import phase1 as P1  # noqa: E402
import rev  # noqa: E402
import tradefeat as TF  # noqa: E402
from c1_run import attr_summary, attribution  # noqa: E402
from ea_audit import opp_index  # noqa: E402
from rev_run import attach, extras  # noqa: E402

MIN = rev.MIN
KEY = ["instrument", "opp"]
NAT = "decision risk at or under natural minimum"


def main(out):
    import b1v2 as B
    import model as F
    from cont import lows5
    from lab5.structure.common import fractal_idx
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    OI = opp_index(P)
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    sym_of = {id(P[s][1]): s for s in P}
    ia, pre = B.intents_a(R, R3, P)
    chk = {"all_A0_intents_setup_A_immediate": all(N.is_immediate_a(r) for r in ia)}
    # plan-level check (no outcomes): N differs from BASE only where BASE gave the natural-minimum rejection
    bad, newly = 0, 0
    for r in ia:
        z = P[r["instrument"]][0]["zones"][r["jd"]]
        a = B.plan_for(r, R, z, C)
        with N.configuration_n(False):
            same = B.plan_for(r, R, z, C) == a
        with N.configuration_n(True):
            b = B.plan_for(r, R, z, C)
        bad += (not same) or (a != b and a[1] != NAT)
        newly += a[1] == NAT and b[1] is None
    chk["plans_differ_only_on_natural_rejections"] = bad == 0
    chk["decision_rows_newly_qualifying"] = newly
    books, leds, logs = {}, {}, {}

    def run(name, nplan):
        for bk in ("setup", "portfolio"):
            legs = {}
            with N.configuration_n(True) if nplan else _null():
                with rev.managed("R3", legs, sym_of, refs):
                    tr, led = B.replay(R, P, C, ia, pre, bk == "portfolio")
            x = attach(P1.diagnostics(tr, P, C), legs, P, R)
            assert not pd.DatetimeIndex(x.session).isin(reserved).any()
            assert not x.duplicated(KEY).any()
            assert ((x.fill_ns - x.t) == MIN).all() and (x.fill <= x.limit + 1e-10).all()
            books[name, bk], leds[name, bk], logs[name, bk] = x, led, legs
            x.to_csv(out / f"{name}_{bk}_trades.csv.gz", index=False)
            led.to_csv(out / f"{name}_{bk}_orders.csv.gz", index=False)
            print(name, bk, len(x), round(float(x.net_R.sum()), 2), flush=True)

    run("BASE", False)
    for bk in ("setup", "portfolio"):
        prev = pd.read_csv(HERE / f"evidence/c1/BASE_{bk}_trades.csv.gz", float_precision="round_trip")
        g = books["BASE", bk]
        chk[f"BASE_reproduces_committed_{bk}"] = bool(len(prev) == len(g) and all((prev[c].to_numpy() == g[c].to_numpy()).all() for c in P1.COLS))
    if not all(v for k, v in chk.items() if k != "decision_rows_newly_qualifying"):
        (out / "checks.json").write_text(json.dumps(chk, indent=1))
        raise SystemExit("verification failed: stop")
    run("N", True)

    # ---------------- stop-event integrity (N setup book) and perturbation with structure regeneration
    ok = {"stop_below_event_low": True, "stop_tighter": True, "protected_positive_tp1": True, "protected_increases_tp2": True,
          "portions_sum_to_one": True}
    events = []
    x = books["N", "setup"]
    kbo = {(r.instrument, r.e): int(str(r.opp).split(":")[1]) for r in x.itertuples()}
    for (sym, e), (Pp, log) in logs["N", "setup"].items():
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

    # ---------------- comparisons, frozen criteria and tiers
    def summ(name, bk):
        x = books[name, bk]
        s = P1.arm_summary(R, P, C, x, leds[name, bk])
        s.update(extras(x))
        s["years_positive"] = int(sum(v > 0 for v in s["by_year"].values()))
        return s
    S = {(n, bk): summ(n, bk) for n in ("BASE", "N") for bk in ("setup", "portfolio")}
    cmp = {bk: P1.weekly_diff(books["BASE", bk], books["N", bk]) for bk in ("setup", "portfolio")}
    att = {bk: attribution(books["BASE", bk], books["N", bk]) for bk in ("setup", "portfolio")}
    for bk, d in att.items():
        d.to_csv(out / f"attribution_{bk}.csv.gz", index=False)
    a, b = S["BASE", "setup"], S["N", "setup"]
    only = att["setup"][att["setup"]["class"].isin(["new", "moved"])]
    crit = {"1_class": cmp["setup"]["class"] in ("supported", "directionally supported"),
            "2_dd_not_deeper": b["realized_dd"]["max_R"] <= a["realized_dd"]["max_R"] + 1e-9,
            "3_pos_years_not_fewer": b["years_positive"] >= a["years_positive"],
            "4_profitable_pct_not_lower": b["profitable_pct"] >= a["profitable_pct"] - 1e-12,
            "5_expectancy_not_lower": b["exp_stress"] >= a["exp_stress"] - 1e-12,
            "6_n_only_net_positive": bool(only.net_R.sum() > 0)}
    a, b = S["BASE", "portfolio"], S["N", "portfolio"]
    crit.update({"7_portfolio_delta_nonnegative": cmp["portfolio"]["delta_net_R"] >= 0,
                 "8_portfolio_dd_within_1R": b["realized_dd"]["max_R"] <= a["realized_dd"]["max_R"] + 1.0,
                 "9_portfolio_pos_years_not_fewer": b["years_positive"] >= a["years_positive"],
                 "10_portfolio_profitable_pct_within_1pt": b["profitable_pct"] >= a["profitable_pct"] - 0.01})

    # ---------------- pre-registered diagnostics
    feats = {(n, bk): TF.features(books[n, bk], logs[n, bk], P, OI, C) for n in ("BASE", "N") for bk in ("setup", "portfolio")}
    for (n, bk), d in feats.items():
        d.to_csv(out / f"features_{n}_{bk}.csv.gz", index=False)
    diag = {}
    for bk in ("setup", "portfolio"):
        cls = att[bk].set_index(KEY)["class"]
        fn_ = feats["N", bk].assign(**{"class": [cls.get((r.instrument, r.opp)) for r in feats["N", bk].itertuples()]})
        nonly = fn_[fn_["class"].isin(["new", "moved"])]
        fb = feats["BASE", bk]
        diag[bk] = {"N_only": TF.summarize(nonly), "BASE_all": TF.summarize(fb), "N_all": TF.summarize(fn_),
                    "N_only_by_band": TF.by(nonly, "friction_band"), "BASE_by_band": TF.by(fb, "friction_band"),
                    "N_only_by_instrument": TF.by(nonly, "instrument"), "N_only_by_year": TF.by(nonly, "year"),
                    "N_only_by_category": TF.by(nonly, "category"), "BASE_by_category": TF.by(fb, "category"),
                    "lost": att[bk][att[bk]["class"] == "lost"].to_dict("records")}
    # (a) newly admitted decision rows (setup book ledger): BASE natural rejection, N produced a plan
    lb, ln = leds["BASE", "setup"], leds["N", "setup"]
    kk = ["instrument", "opp", "t"]
    m_ = lb[kk + ["state", "reason"]].merge(ln, on=kk, how="right", suffixes=("_base", ""))
    adm = m_[(m_.reason_base == NAT) & (m_.state != "qualification_rejected")].copy()
    adm["edge"] = [OI[r.instrument, r.opp]["level"] for r in adm.itertuples()]
    adm["trigger_close_above_edge_atr"] = (adm.trigger_close - adm.edge) / adm.atr
    adm["planned_risk_atr"] = adm.risk / adm.atr
    adm["stress_cost_frac"] = C.stress_round_trip_per_share / adm.risk
    adm["friction_band"] = adm.stress_cost_frac.map(TF.band)
    adm["year"] = pd.DatetimeIndex(adm.session).year
    adm.to_csv(out / "newly_admitted_rows.csv.gz", index=False)
    rej_n = m_[(m_.reason_base == NAT) & (m_.state == "qualification_rejected")]
    diag["newly_admitted_rows"] = {"n": int(len(adm)), "states": adm.state.value_counts().to_dict(),
                                   "still_rejected": rej_n.reason.value_counts().to_dict(),
                                   "friction_band": adm.friction_band.value_counts().to_dict(),
                                   "trigger_close_above_edge_median": round(float(adm.trigger_close_above_edge_atr.median()), 3),
                                   "planned_risk_atr_median": round(float(adm.planned_risk_atr.median()), 3),
                                   "planned_risk_usd_median": round(float(adm.risk.median()), 3),
                                   "by_instrument": adm.instrument.value_counts().to_dict(), "by_year": adm.year.value_counts().sort_index().to_dict()}
    # tiers (N_SPEC.md §5)
    s_only, s_base = diag["setup"]["N_only"], diag["setup"]["BASE_all"]
    only_net = float(only.net_R.sum())
    if cmp["setup"]["class"] in ("supported", "directionally supported") and only_net > 0:
        hyp = "directionally useful research finding"
    elif cmp["setup"]["delta_net_R"] <= 0 and only_net <= 0:
        hyp = "rejected"
    else:
        hyp = "inconclusive"
    e_only = s_only.get("exp_net", 0.0) if s_only["n"] else 0.0
    if e_only >= s_base["exp_net"]:
        qual = "comparable or better quality"
    elif e_only > 0:
        qual = "positive but lower quality"
    else:
        qual = "low-quality exposure" + (" (cost-dominated)" if s_only["n"] and s_only["exp_gross"] > 0 else "")
    tiers = {"A_qualifies_for_benchmark_promotion": all(crit.values()), "B_statistically_supported": cmp["setup"]["class"] == "supported",
             "C_hypothesis_status": hyp, "D_quality_of_added_exposure": qual}
    # reserved-session exits (reported separately)
    rs = set(pd.DatetimeIndex(reserved).date)
    rx = {f"{n}_{bk}": [{"instrument": r.instrument, "opp": r.opp, "session": str(r.session), "net_R": r.net_R}
                        for r in books[n, bk].itertuples() if pd.Timestamp(int(r.exit_t), tz="UTC").tz_convert("America/New_York").date() in rs]
          for n in ("BASE", "N") for bk in ("setup", "portfolio")}
    bench = {}
    for n in ("R0", "R1"):
        for bk in ("setup", "portfolio"):
            x = pd.read_csv(HERE / f"evidence/revisions/{n}_{bk}_trades.csv.gz")
            bench[f"A0x{n}_{bk}"] = {"n": int(len(x)), "net_R": round(float(x.net_R.sum()), 3), "profitable_pct": round(float((x.net_R > 0).mean()), 3)}
    res = {"spec_sha256": {l.split()[1]: l.split()[0] for l in (HERE / "n_spec.sha256").read_text().splitlines()},
           "checks": chk, "comparisons": cmp, "criteria": crit, "tiers": tiers,
           "decision": "N qualifies for benchmark promotion" if tiers["A_qualifies_for_benchmark_promotion"] else "N does not qualify for promotion (A0 x R3 stays the benchmark)",
           "attribution": {bk: attr_summary(d) for bk, d in att.items()}, "diagnostics": diag, "reserved_session_exits": rx,
           "arms": {f"{n}_{bk}": s for (n, bk), s in S.items()}, "benchmarks": bench}
    (out / "results.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(json.dumps({"checks": chk, "comparisons": {k: (round(v["delta_net_R"], 2), v["ci95"], v["class"]) for k, v in cmp.items()},
                      "criteria": crit, "tiers": tiers, "decision": res["decision"], "attribution": res["attribution"]}, indent=1, default=str))


class _null:
    def __enter__(self):
        return None

    def __exit__(self, *a):
        return False


if __name__ == "__main__":
    main(sys.argv[1])
