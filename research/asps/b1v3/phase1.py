"""B1 V3 Phase 1: Setup A entry (15m vs 5m) and stop (original vs breakout-candle) comparisons.
Frozen specification: PHASE1_SPEC.md / phase1_spec.json. Run from research/asps/source with
PYTHONPATH=.:..:../execution_foundation:../capped_entry:../b1v2:../b1v3:../sss_v1"""
import json
import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
V2 = ASPS / "b1v2/evidence/run/primary"
WEEK = 7 * 86400 * 10**9
MIN = 60 * 10**9
EXT_ATR = 0.5      # rules_v2 entry.max_extension_atr (inherited)
DISP_ATR = 0.5     # rules_v3 changes.displacement.min_e20_atr (inherited)
COLS = ["instrument", "opp", "t", "e", "xi", "fill", "exit", "why", "R"]


def k_of(opp):
    return int(str(opp).split(":")[1])


# ------------------------------------------------------------------ E5: revised 5m entry (pure on arrays)
def cx_arrays(cx):
    return {k: cx[k].to_numpy() for k in ("t", "O", "H", "L", "C", "A", "e5", "e9", "e20", "st15", "last", "session")}


def accepted_break(c, k):
    rng = c["H"][k] - c["L"][k]
    if not rng > 0:
        return False
    return (c["C"][k] - c["O"][k]) / rng >= .3 and (c["C"][k] - c["L"][k]) / rng > .5


def e5_decide(c, f, k, T, mask):
    """-> (b, cbar, None) for the decision 5m bar, or (None, None, reason)."""
    if k + 1 >= len(c["t"]):
        return None, None, "no next 15m bar"
    if not (mask[k] and mask[k + 1]):
        return None, None, "masked"
    if not accepted_break(c, k):
        return None, None, "breakout candle not accepted"
    lo = int(np.searchsorted(f["end5"], c["t"][k], "right"))
    hi = int(np.searchsorted(f["end5"], c["t"][k + 1], "right"))
    why = "no 5m close above the breakout high"
    for b in range(lo, min(hi, lo + 3)):
        cl = f["C5"][b]
        if not cl > T:
            continue
        q = int(np.searchsorted(c["t"], f["end5"][b], "right")) - 1      # last completed 15m bar
        a = c["A"][q]
        if not np.isfinite(a):
            why = "atr unavailable"
            continue
        if cl - T > EXT_ATR * a:
            why = "extended beyond the breakout high"
            continue
        if not c["e5"][q] > c["e9"][q]:
            why = "no 15m momentum"
            continue
        if not (cl - c["e20"][q] >= DISP_ATR * a) or c["st15"][q] == "consolidation":
            why = "no displacement"
            continue
        return b, q, None
    return None, None, why


def e5_intents(R, P, FIVE):
    intents, ledger = [], []
    for sym, (X, m, opps, mask) in P.items():
        c, f = cx_arrays(X["cx"]), FIVE[sym]
        for o in opps:
            if o["fam"] != "A" or o["d"] != 1 or not o["rows"] or o["rows"][0][3] != "immediate":
                continue
            k, T, I, _ = o["rows"][0]
            b, q, why = e5_decide(c, f, k, T, mask)
            ledger.append({"instrument": sym, "opp": o["id"], "k": k, "e5_state": "intent" if why is None else why,
                           "b": b, "c": q})
            if why:
                continue
            rng5 = f["H5"][b] - f["L5"][b]
            intents.append({"instrument": sym, "opp": o["id"], "fam": "A", "setup": "A", "setup_note": "immediate",
                            "j": k, "jd": q, "T": float(T), "I": float(I), "t": int(f["end5"][b]),
                            "session": c["session"][k + 1], "trigger_close": float(f["C5"][b]), "atr": float(c["A"][q]),
                            "arm_atr": float(c["A"][k]), "last_bar": bool(c["last"][k + 1]), "b5": int(b),
                            "five_close_loc": float((f["C5"][b] - f["L5"][b]) / rng5) if rng5 > 0 else .5})
    return intents, pd.DataFrame(ledger)


# ------------------------------------------------------------------ S1: breakout-candle structural stop
def s1(intents, P):
    out = []
    for r in intents:
        L = P[r["instrument"]][0]["cx"]["L"].to_numpy()
        k = k_of(r["opp"])
        out.append({**r, "I0": r["I"], "I": float(min(r["I"], L[k]))})
    return out


@contextmanager
def absolute_target():
    """S1·T0 diagnostic: S1 stop and checks, target = the original-stop target (anchor limit + original risk)."""
    import b1v2 as B
    orig = B.plan_for

    def plan(r, R, zones, contract):
        p, why = orig(r, R, zones, contract)
        if why:
            return p, why
        stop0 = r["I0"] - R["risk"]["stop_buffer_atr"] * r["atr"]
        a0 = r["trigger_close"] + contract.entry_limit_tolerance_per_share
        return {**p, "target": a0 + (a0 - stop0)}, None
    B.plan_for = plan
    try:
        yield
    finally:
        B.plan_for = orig


# ------------------------------------------------------------------ measurement
def diagnostics(tr, P, C):
    from run_b1v2 import trade_diagnostics
    if not len(tr):
        return tr
    x = trade_diagnostics(tr, P, C)
    k = x.opp.map(k_of)
    t15 = {s: P[s][0]["cx"]["t"].to_numpy() for s in P}
    x["k"] = k
    x["hold_min"] = (x.exit_t - x.fill_ns) / MIN
    x["entry_delay_min"] = [(r.fill_ns - t15[r.instrument][r.k]) / MIN for r in x.itertuples()]
    x["entry_above_T_atr"] = (x.fill - x["T"]) / x.atr
    x["entry_above_T_R"] = (x.fill - x["T"]) / x.risk
    x["stop_atr"] = (x.fill - x.stop) / x.atr
    x["target_hit"] = x.why.str.startswith("target")
    return x


def weekly_diff(a, b, seed=7, n=2000):
    wa = a.net_R.groupby(a.t // WEEK).sum()
    wb = b.net_R.groupby(b.t // WEEK).sum()
    idx = wa.index.union(wb.index)
    d = (wb.reindex(idx, fill_value=0) - wa.reindex(idx, fill_value=0)).to_numpy()
    rng = np.random.default_rng(seed)
    sims = np.array([d[rng.integers(0, len(d), len(d))].sum() for _ in range(n)])
    lo, hi = float(np.quantile(sims, .025)), float(np.quantile(sims, .975))
    delta = float(d.sum())
    ea, eb = float(a.net_R.mean()), float(b.net_R.mean())
    if delta > 0 and eb >= ea and lo > 0:
        cls = "supported"
    elif delta > 0 and eb >= ea:
        cls = "directionally supported"
    else:
        cls = "not supported"
    return {"delta_net_R": delta, "ci95": [lo, hi], "weeks": int(len(d)), "exp_base": ea, "exp_arm": eb, "class": cls}


def stopouts(R, P, x):
    from p1_evidence import classify, prebreak_swing
    import b1v2 as B
    rows = []
    arr = {s: B.arrays15(P[s][0], P[s][3]) for s in P}
    for r in x[x.why.isin(["stop", "stop_gap"])].itertuples():
        rows.append(classify(R, P, r, prebreak_swing(arr[r.instrument], int(r.k))))
    s = pd.DataFrame(rows)
    return s, (s["class"].value_counts().to_dict() if len(s) else {})


def counterfactuals(R, P, C, ledger):
    import b1v2 as B
    rows = []
    sel = ledger[(ledger.state == "qualification_rejected") | (ledger.state == "order_canceled")]
    for r in sel.to_dict("records"):
        cf = B.counterfactual(R, P, C, r)
        if cf is None:
            continue
        rows.append({"opp": r["opp"], "instrument": r["instrument"], "t": r["t"],
                     "reason": r.get("reason"), **cf})
    cf = pd.DataFrame(rows)
    if not len(cf):
        return cf, {}
    return cf, {k: {"n": int(len(g)), "cf_win_rate": round(float((g.cf_net_R > 0).mean()), 3),
                    "cf_net_R": round(float(g.cf_net_R.sum()), 2)} for k, g in cf.groupby("reason")}


def match(base, arm, arm_ledger, e5_ledger=None):
    a = base.set_index(["instrument", "opp"])
    b = arm.set_index(["instrument", "opp"])
    both = a.index.intersection(b.index)
    only_a = a.index.difference(b.index)
    only_b = b.index.difference(a.index)
    d = pd.DataFrame({"dR": b.loc[both, "net_R"] - a.loc[both, "net_R"],
                      "d_entry_atr": (b.loc[both, "fill"] - a.loc[both, "fill"]) / a.loc[both, "atr"],
                      "d_entry_min": (b.loc[both, "fill_ns"] - a.loc[both, "fill_ns"]) / MIN,
                      "base_win": a.loc[both, "net_R"] > 0, "arm_win": b.loc[both, "net_R"] > 0})
    reasons = {}
    for key in only_a:
        st = arm_ledger[(arm_ledger.instrument == key[0]) & (arm_ledger.opp == key[1])]
        if len(st):
            last = st.iloc[-1]
            r = last.get("reason") if isinstance(last.get("reason"), str) else last["state"]
        elif e5_ledger is not None:
            e = e5_ledger[(e5_ledger.instrument == key[0]) & (e5_ledger.opp == key[1])]
            r = e.e5_state.iat[0] if len(e) else "not an E5 opportunity"
        else:
            r = "no decision"
        reasons[key] = r
    oa = a.loc[only_a].assign(arm_reason=[reasons[k] for k in only_a])
    out = {"both": int(len(both)), "both_dR": round(float(d.dR.sum()), 2),
           "both_median_entry_diff_atr": round(float(d.d_entry_atr.median()), 3) if len(d) else None,
           "both_median_entry_diff_min": float(d.d_entry_min.median()) if len(d) else None,
           "both_win_to_loss": int((d.base_win & ~d.arm_win).sum()), "both_loss_to_win": int((~d.base_win & d.arm_win).sum()),
           "base_only": {"n": int(len(oa)), "winners": int((oa.net_R > 0).sum()), "net_R": round(float(oa.net_R.sum()), 2),
                         "reasons": oa.arm_reason.value_counts().to_dict(),
                         "winner_reasons": oa[oa.net_R > 0].arm_reason.value_counts().to_dict()},
           "arm_only": {"n": int(len(only_b)), "winners": int((b.loc[only_b, "net_R"] > 0).sum()),
                        "net_R": round(float(b.loc[only_b, "net_R"].sum()), 2)}}
    return out, d.reset_index(), oa.reset_index()


def arm_summary(R, P, C, x, ledger):
    import stage1
    s = stage1.summary(R, P, C, x)
    s.update({"target_attainment": float(x.target_hit.mean()),
              "friction_R_stress": float((C.stress_round_trip_per_share / x.risk).sum()),
              "median_entry_above_T_atr": float(x.entry_above_T_atr.median()),
              "median_entry_above_T_R": float(x.entry_above_T_R.median()),
              "median_entry_delay_min": float(x.entry_delay_min.median()),
              "median_stop_atr": float(x.stop_atr.median()),
              "funnel": ledger.state.value_counts().to_dict(),
              "reasons": ledger.reason.value_counts().to_dict() if "reason" in ledger else {}})
    return s


# ------------------------------------------------------------------ causality checks on real data
def perturbation_check(P, FIVE, e5_ledger, n=60, seed=3):
    """Future-data perturbation: corrupt every 5m and 15m value after the decision; the decision must not change."""
    rng = np.random.default_rng(seed)
    got = e5_ledger[e5_ledger.e5_state == "intent"]
    sample = got.iloc[rng.choice(len(got), min(n, len(got)), replace=False)]
    ok = 0
    for r in sample.itertuples():
        X, _, opps, mask = P[r.instrument]
        c, f = cx_arrays(X["cx"]), dict(FIVE[r.instrument])
        o = next(o for o in opps if o["id"] == r.opp)
        k, T = o["rows"][0][0], o["rows"][0][1]
        b = int(r.b)
        tb = f["end5"][b]
        for key in ("C5", "H5", "L5", "O5"):
            f[key] = f[key].copy()
            f[key][b + 1:] = -1.0
        fut = c["t"] > tb
        for key in ("C", "H", "L", "O", "A", "e5", "e9", "e20"):
            c[key] = c[key].astype(float).copy()
            c[key][fut] = np.nan
        st = c["st15"].copy()
        st[fut] = "consolidation"
        c["st15"] = st
        b2, q2, why = e5_decide(c, f, k, T, mask)
        ok += int(why is None and b2 == b and q2 == int(r.c) and f["end5"][b2] <= c["t"][k + 1] and f["end5"][b2] > c["t"][k]
                  and c["t"][q2] <= f["end5"][b2])
    return {"sampled": int(len(sample)), "unchanged": ok}


# ------------------------------------------------------------------ main
def run_arm(R, P, C, intents, pre, portfolio, t0=False):
    import b1v2 as B
    if t0:
        with absolute_target():
            tr, led = B.replay(R, P, C, intents, pre, portfolio)
    else:
        tr, led = B.replay(R, P, C, intents, pre, portfolio)
    return diagnostics(tr, P, C), led


def main(out):
    import b1v2 as B
    import model as F
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    ia, pre = B.intents_a(R, R3, P)
    ie5, e5led = e5_intents(R, P, FIVE)
    e5led.to_csv(out / "e5_decisions.csv.gz", index=False)
    arms = {"A0": (ia, pre, False), "A0f": ([r for r in ia if r["j"] == k_of(r["opp"])], pre, False),
            "E5": (ie5, [], False), "S1": (s1(ia, P), pre, False), "E5S1": (s1(ie5, P), [], False),
            "S1T0": (s1(ia, P), pre, True), "E5S1T0": (s1(ie5, P), [], True)}
    books, ledgers = {}, {}
    for name, (intents, pr, t0) in arms.items():
        for mode, pf in (("setup", False), ("portfolio", True)):
            x, led = run_arm(R, P, C, intents, pr, pf, t0)
            assert not pd.DatetimeIndex(x.session).isin(reserved).any()
            assert not x.duplicated(["instrument", "opp"]).any()
            assert ((x.fill_ns - x.t) == C.entry_latency_minutes * MIN).all() and (x.fill <= x.limit + 1e-10).all()
            books[name, mode], ledgers[name, mode] = x, led
            x.to_csv(out / f"{name}_{mode}_trades.csv.gz", index=False)
            led.to_csv(out / f"{name}_{mode}_orders.csv.gz", index=False)
        print(name, len(books[name, "setup"]), len(books[name, "portfolio"]), flush=True)
    checks = {}
    for mode in ("setup", "portfolio"):
        v2 = pd.read_csv(V2 / f"A_{mode}/trades.csv.gz", float_precision="round_trip")
        a0 = books["A0", mode]
        checks[f"A0_reproduces_V2_{mode}"] = bool(len(a0) == len(v2) and all(
            (a0[c].to_numpy() == v2[c].to_numpy()).all() for c in COLS))
    e = books["E5", "setup"]
    t15 = {s: P[s][0]["cx"]["t"].to_numpy() for s in P}
    checks["E5_decision_inside_next_15m_bar"] = bool(all(t15[r.instrument][r.k] < r.t <= t15[r.instrument][r.k + 1] for r in e.itertuples()))
    checks["E5_close_above_T"] = bool((e.trigger_close > e["T"]).all())
    checks["E5_future_perturbation"] = perturbation_check(P, FIVE, e5led)
    for name in ("S1", "E5S1"):
        base = books["A0" if name == "S1" else "E5", "setup"].set_index(["instrument", "opp"])
        x = books[name, "setup"].set_index(["instrument", "opp"])
        both = base.index.intersection(x.index)
        checks[f"{name}_stop_not_tighter"] = bool((x.loc[both, "I"] <= x.loc[both, "I0"] + 1e-12).all()
                                                  and (x.I <= x.I0 + 1e-12).all())
    if not checks["A0_reproduces_V2_setup"] or not checks["A0_reproduces_V2_portfolio"]:
        (out / "checks.json").write_text(json.dumps(checks, indent=1, default=str))
        raise SystemExit("A0 does not reproduce V2: stop")
    res = {"spec_sha256": __import__("hashlib").sha256((HERE / "phase1_spec.json").read_bytes()).hexdigest(),
           "checks": checks, "arms": {}, "comparisons": {}, "matching": {}, "stopouts": {}, "counterfactuals": {}}
    for (name, mode), x in books.items():
        res["arms"].setdefault(name, {})[mode] = arm_summary(R, P, C, x, ledgers[name, mode])
    pairs = [("A0", "E5"), ("A0", "S1"), ("E5", "E5S1"), ("S1", "E5S1"), ("A0", "E5S1"), ("A0", "A0f")]
    for a, b in pairs:
        for mode in ("portfolio", "setup"):
            res["comparisons"][f"{b} vs {a} [{mode}]"] = weekly_diff(books[a, mode], books[b, mode])
    for name in ("A0f", "E5", "S1", "E5S1"):
        mres, d, oa = match(books["A0", "setup"], books[name, "setup"], ledgers[name, "setup"],
                            e5led if name.startswith("E5") else None)
        res["matching"][name] = mres
        d.to_csv(out / f"match_{name}_both.csv.gz", index=False)
        oa.to_csv(out / f"match_{name}_A0_only.csv.gz", index=False)
    for name in ("A0", "E5", "S1", "E5S1"):
        s, cnt = stopouts(R, P, books[name, "setup"])
        s.to_csv(out / f"stopouts_{name}.csv", index=False)
        res["stopouts"][name] = cnt
        cf, summ = counterfactuals(R, P, C, ledgers[name, "setup"])
        cf.to_csv(out / f"counterfactual_{name}.csv.gz", index=False)
        res["counterfactuals"][name] = summ
    res["e5_decision_states"] = e5led.e5_state.value_counts().to_dict()
    (out / "results.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    charts(out, P, FIVE, books)
    return res


def charts(out, P, FIVE, books):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cd = out / "charts"
    cd.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 4.8))
    for name, col in (("A0", "#7f7f7f"), ("E5", "#1f77b4"), ("S1", "#ff7f0e"), ("E5S1", "#d62728")):
        x = books[name, "portfolio"].sort_values("exit_t")
        ax.plot(pd.to_datetime(x.exit_t, utc=True), x.net_R.cumsum(), color=col,
                label=f"{name}: n={len(x)}, {x.net_R.sum():+.2f} R")
    ax.axhline(0, color="#999", lw=.7)
    ax.set_title("Setup A portfolio book, stressed cumulative net R")
    ax.legend()
    fig.tight_layout()
    fig.savefig(cd / "equity_portfolio.png", dpi=110)
    plt.close(fig)
    a0 = books["A0", "setup"].set_index(["instrument", "opp"])
    e5 = books["E5", "setup"].set_index(["instrument", "opp"])
    both = a0.index.intersection(e5.index)
    gap = ((a0.loc[both, "fill_ns"] - e5.loc[both, "fill_ns"]) / MIN).sort_values()
    picks = list(gap.index[-3:]) + list(a0.index.difference(e5.index)[:0])
    missed = a0.loc[a0.index.difference(e5.index)]
    picks += list(missed[missed.net_R > 0].sort_values("t").index[:3])
    newe = e5.loc[e5.index.difference(a0.index)]
    picks += list(newe.sort_values("t").index[:2])
    for key in picks:
        rows = [(lab, bk.loc[key]) for lab, bk in (("A0", a0), ("E5", e5)) if key in bk.index]
        sym = key[0]
        f = FIVE[sym]
        t15 = P[sym][0]["cx"]["t"].to_numpy()
        k = k_of(key[1])
        s0 = int(np.searchsorted(f["end5"], t15[max(k - 8, 0)], "left"))
        last = max(int(r.exit_t) for _, r in rows)
        s1_ = min(int(np.searchsorted(f["end5"], last, "left")) + 4, len(f["end5"]) - 1, s0 + 160)
        idx = np.arange(s0, s1_ + 1)
        fig, ax = plt.subplots(figsize=(12, 5))
        for i, j in enumerate(idx):
            colr = "#2ca02c" if f["C5"][j] >= f["O5"][j] else "#d62728"
            ax.vlines(i, f["L5"][j], f["H5"][j], color=colr, lw=.7)
            ax.vlines(i, min(f["O5"][j], f["C5"][j]), max(f["O5"][j], f["C5"][j]), color=colr, lw=2.2)
        r0 = rows[0][1]
        ax.axhline(r0["T"], color="#000", ls=":", lw=.8, label=f"breakout high T {r0['T']:.2f}")
        ax.axvline(int(np.searchsorted(f["end5"], t15[k], "left")) - s0, color="#000", lw=.6)
        for (lab, r), colr in zip(rows, ("#7f7f7f", "#1f77b4")):
            i0 = int(np.searchsorted(f["end5"], r.fill_ns, "left")) - s0
            i1 = int(np.searchsorted(f["end5"], r.exit_t, "left")) - s0
            ax.plot([i0], [r.fill], marker="^", color=colr, ms=9, label=f"{lab} fill {r.fill:.2f} -> {r.why} {r.net_R:+.2f}R")
            ax.hlines([r.stop, r.target], i0, i1, colors=colr, linestyles=["--", "-."], lw=1)
        et = pd.Timestamp(int(t15[k]), tz="UTC").tz_convert("America/New_York")
        ax.set_title(f"{sym} breakout bar closing {et:%Y-%m-%d %H:%M} ET ({key[1]})")
        ax.set_xlabel("5m bars (dashed: stop, dash-dot: target)")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(cd / f"entry_{sym}_{et:%Y%m%d_%H%M}.png", dpi=90)
        plt.close(fig)


if __name__ == "__main__":
    r = main(sys.argv[1] if len(sys.argv) > 1 else HERE / "evidence/phase1")
    print(json.dumps(r["checks"], default=str))
