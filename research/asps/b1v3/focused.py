"""B1 V3 focused entry evaluation: A1 (5m entry with confirmation candle), A2 (room rule removed),
B1 (continuation with a mandatory change in structure). Frozen spec: FOCUSED_SPEC.md / focused_spec.json.
Run from research/asps/source with PYTHONPATH=.:..:../execution_foundation:../capped_entry:../b1v2:../b1v3:../sss_v1"""
import hashlib
import json
import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd

import phase1 as P1

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
MIN = 60 * 10**9
WINDOWS = (30, 60, 120)


# ------------------------------------------------------------------ A1
def a1_decide(c, f, k, T, mask):
    """phase1.e5_decide plus the favourable-half confirmation candle (close_loc > 0.5)."""
    if k + 1 >= len(c["t"]):
        return None, None, "no next 15m bar"
    if not (mask[k] and mask[k + 1]):
        return None, None, "masked"
    if not P1.accepted_break(c, k):
        return None, None, "breakout candle not accepted"
    lo = int(np.searchsorted(f["end5"], c["t"][k], "right"))
    hi = int(np.searchsorted(f["end5"], c["t"][k + 1], "right"))
    why = "no 5m close above the breakout high"
    for b in range(lo, min(hi, lo + 3)):
        cl = f["C5"][b]
        if not cl > T:
            continue
        rng = f["H5"][b] - f["L5"][b]
        loc = (cl - f["L5"][b]) / rng if rng > 0 else .5
        if not loc > .5:
            why = "confirmation candle not in upper half"
            continue
        q = int(np.searchsorted(c["t"], f["end5"][b], "right")) - 1
        a = c["A"][q]
        if not np.isfinite(a):
            why = "atr unavailable"
            continue
        if cl - T > P1.EXT_ATR * a:
            why = "extended beyond the breakout high"
            continue
        if not c["e5"][q] > c["e9"][q]:
            why = "no 15m momentum"
            continue
        if not (cl - c["e20"][q] >= P1.DISP_ATR * a) or c["st15"][q] == "consolidation":
            why = "no displacement"
            continue
        return b, q, None
    return None, None, why


def a1_intents(P, FIVE):
    intents, ledger = [], []
    for sym, (X, m, opps, mask) in P.items():
        c, f = P1.cx_arrays(X["cx"]), FIVE[sym]
        for o in opps:
            if o["fam"] != "A" or o["d"] != 1 or not o["rows"] or o["rows"][0][3] != "immediate":
                continue
            k, T, I, _ = o["rows"][0]
            b, q, why = a1_decide(c, f, k, T, mask)
            ledger.append({"instrument": sym, "opp": o["id"], "k": k, "a1_state": "intent" if why is None else why,
                           "b": b, "c": q})
            if why:
                continue
            intents.append({"instrument": sym, "opp": o["id"], "fam": "A", "setup": "A", "setup_note": "immediate",
                            "j": k, "jd": q, "T": float(T), "I": float(I), "t": int(f["end5"][b]),
                            "session": c["session"][k + 1], "trigger_close": float(f["C5"][b]), "atr": float(c["A"][q]),
                            "arm_atr": float(c["A"][k]), "last_bar": bool(c["last"][k + 1]), "b5": int(b)})
    return intents, pd.DataFrame(ledger)


# ------------------------------------------------------------------ A2
@contextmanager
def no_room_rule():
    """Frozen capped plan with zones passed empty (their only use in price_plan is the room rejection)."""
    import b1v2 as B
    orig = B.plan_for
    empty = np.zeros((0, 4))

    def plan(r, R, zones, contract):
        return orig(r, R, empty if r.get("setup") == "A" else zones, contract)
    B.plan_for = plan
    try:
        yield
    finally:
        B.plan_for = orig


def room_inside(x, P, R):
    out = []
    for r in x.itertuples():
        Z = P[r.instrument][0]["zones"][int(r.jd)]
        sig = Z[(Z[:, 2] >= R["areas"]["significant_strength"]) & (Z[:, 0] > r.trigger_close)] if len(Z) else Z
        out.append(bool(len(sig) and ((sig[:, 0] - r.limit) < r.risk).any()))
    return out


# ------------------------------------------------------------------ B
def m1(P):
    import stage1
    return {s: (stage1.with_signal(X, np.zeros(len(X["cx"]), int)), m, o, mask) for s, (X, m, o, mask) in P.items()}


def b_intents(P, FIVE, revised):
    import b1v2 as B
    import cont
    out, opps = [], {}
    for sym, (X, _, _, mask) in P.items():
        a = B.arrays15(X, mask)
        ob = B.recognize_b(a)
        if revised:
            ib, _, _ = cont.decide_b1(a, FIVE[sym], ob, sym, cont.lows5(FIVE[sym]))
        else:
            ib, _, _ = B.decide_b(a, FIVE[sym], ob, sym)
        out += ib
        opps.update({(sym, f"B+1:{o['i0']}"): o for o in ob})
    return out, opps


# ------------------------------------------------------------------ measurement
def fixed_windows(x, P):
    cols = {f"{k}{w}": [] for w in WINDOWS for k in ("mfe", "mae")}
    for r in x.itertuples():
        m = P[r.instrument][1]
        for w in WINDOWS:
            hi = m["high"][r.e:r.e + w].max()
            lo = m["low"][r.e:r.e + w].min()
            cols[f"mfe{w}"].append((hi - r.fill) / r.risk)
            cols[f"mae{w}"].append((r.fill - lo) / r.risk)
    return x.assign(**cols)


def summary(R, P, C, x, led):
    s = P1.arm_summary(R, P, C, x, led)
    yrs = pd.DatetimeIndex(x.session).year
    s["trades_per_year"] = {str(k): int(v) for k, v in pd.Series(1, index=yrs).groupby(level=0).sum().items()}
    for w in WINDOWS:
        s[f"median_mfe{w}"] = float(x[f"mfe{w}"].median())
        s[f"median_mae{w}"] = float(x[f"mae{w}"].median())
        s[f"share_mfe{w}_ge_0.5R"] = float((x[f"mfe{w}"] >= .5).mean())
    s["share_lifetime_mfe_ge_0.5R"] = float((x.mfe_R >= .5).mean())
    return s


def b_stopouts(R, P, x):
    from p1_evidence import classify, zone_edge
    rows = []
    for r in x[x.why.isin(["stop", "stop_gap"])].itertuples():
        X = P[r.instrument][0]
        q = int(X["cx"]["t"].searchsorted(r.t, "right")) - 1
        rows.append(classify(R, P, r, zone_edge(X["zones"][q], r.I, R["areas"]["significant_strength"])))
    s = pd.DataFrame(rows)
    return s, (s["class"].value_counts().to_dict() if len(s) else {})


def b18(P, FIVE, b0, b1, opps, prior):
    """The B0 stop-outs one by one against B1."""
    import cont
    import b1v2 as B
    rows = []
    k1 = b1.set_index(["instrument", "opp"])
    for r in b0[b0.why.isin(["stop", "stop_gap"])].itertuples():
        sym = r.instrument
        X, _, _, mask = P[sym]
        o = opps[sym, r.opp]
        f = FIVE[sym]
        a = B.arrays15(X, mask)
        ph = cont.protected_high_at(f, cont.lows5(f), o, a, int(r.b))
        row = {"instrument": sym, "opp": r.opp,
               "decision_et": pd.Timestamp(int(r.t), tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M"),
               "B0_net_R": round(float(r.net_R), 3), "B0_T": r.T,
               "phase1_class": prior.get((sym, r.opp)),
               "controlling_lower_high_at_decision": None if ph is None else ph["price"],
               "lower_high_inside_correction": None if ph is None else bool(ph["v"] > o["p_bar"] and ph["price"] < o["P0"]),
               "close_above_it_at_decision": None if ph is None else bool(r.trigger_close > ph["price"])}
        if (sym, r.opp) in k1.index:
            y = k1.loc[(sym, r.opp)]
            row.update(B1_traded=True, B1_delay_5m_bars=int(y.b - r.b), B1_entry_minus_B0_R=round(float((y.fill - r.fill) / r.risk), 3),
                       B1_why=y.why, B1_net_R=round(float(y.net_R), 3))
        else:
            row.update(B1_traded=False)
        rows.append(row)
    return pd.DataFrame(rows)


def perturb_a1(P, FIVE, led, n=60, seed=3):
    rng = np.random.default_rng(seed)
    got = led[led.a1_state == "intent"]
    smp = got.iloc[rng.choice(len(got), min(n, len(got)), replace=False)]
    ok = 0
    for r in smp.itertuples():
        X, _, opps, mask = P[r.instrument]
        c, f = P1.cx_arrays(X["cx"]), dict(FIVE[r.instrument])
        o = next(o for o in opps if o["id"] == r.opp)
        k, T = o["rows"][0][0], o["rows"][0][1]
        b = int(r.b)
        for key in ("C5", "H5", "L5", "O5"):
            f[key] = f[key].copy()
            f[key][b + 1:] = -1.0
        fut = c["t"] > f["end5"][b]
        for key in ("C", "H", "L", "O", "A", "e5", "e9", "e20"):
            c[key] = c[key].astype(float).copy()
            c[key][fut] = np.nan
        b2, q2, why = a1_decide(c, f, k, T, mask)
        ok += int(why is None and b2 == b and q2 == int(r.c))
    return {"sampled": int(len(smp)), "unchanged": ok}


def perturb_b1(P, FIVE, intents, opps, n=40, seed=5):
    import b1v2 as B
    import cont
    from lab5.structure.common import fractal_idx
    rng = np.random.default_rng(seed)
    smp = [intents[i] for i in rng.choice(len(intents), min(n, len(intents)), replace=False)]
    ok = 0
    for r in smp:
        sym, b = r["instrument"], int(r["b"])
        X, _, _, mask = P[sym]
        a = B.arrays15(X, mask)
        f = dict(FIVE[sym])
        for key in ("C5", "H5", "L5", "O5"):
            f[key] = f[key].copy()
            f[key][b + 1:] = f[key][b + 1:] * 0 + 1e6 if key == "H5" else f[key][b + 1:] * 0 + 1.0
        hi, lo = fractal_idx(pd.DataFrame({"high": f["H5"], "low": f["L5"]}), 2)
        f["hi5"] = np.sort(hi)
        o = dict(opps[sym, r["opp"]])
        ib, _, _ = cont.decide_b1(a, f, [o], sym, np.sort(lo))
        ok += int(any(x["b"] == b and x["T"] == r["T"] and x["I"] == r["I"] for x in ib))
    return {"sampled": len(smp), "unchanged": ok}


# ------------------------------------------------------------------ main
def run(R, P, C, intents, pre, portfolio, ctx=None):
    import b1v2 as B
    if ctx:
        with ctx():
            tr, led = B.replay(R, P, C, intents, pre, portfolio)
    else:
        tr, led = B.replay(R, P, C, intents, pre, portfolio)
    return fixed_windows(P1.diagnostics(tr, P, C), P), led


def main(out):
    import b1v2 as B
    import model as F
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    PM1 = m1(P)
    ia, pre = B.intents_a(R, R3, P)
    ie5, _ = P1.e5_intents(R, P, FIVE)
    ia1, a1led = a1_intents(P, FIVE)
    a1led.to_csv(out / "a1_decisions.csv.gz", index=False)
    ib0, opps0 = b_intents(P, FIVE, False)
    ib1, opps1 = b_intents(P, FIVE, True)
    arms = {"A0": (P, ia, pre, None), "E5": (P, ie5, [], None), "A1": (P, ia1, [], None), "A2": (P, ia, pre, no_room_rule),
            "B0": (PM1, ib0, [], None), "B1": (PM1, ib1, [], None)}
    books, leds = {}, {}

    def go(name, PP, intents, pr, ctx):
        for mode, pf in (("setup", False), ("portfolio", True)):
            x, led = run(R, PP, C, intents, pr, pf, ctx)
            assert not pd.DatetimeIndex(x.session).isin(reserved).any()
            assert not x.duplicated(["instrument", "opp"]).any()
            assert ((x.fill_ns - x.t) == MIN).all() and (x.fill <= x.limit + 1e-10).all()
            books[name, mode], leds[name, mode] = x, led
            x.to_csv(out / f"{name}_{mode}_trades.csv.gz", index=False)
            led.to_csv(out / f"{name}_{mode}_orders.csv.gz", index=False)
        print(name, len(books[name, "setup"]), len(books[name, "portfolio"]), flush=True)
    for name, (PP, intents, pr, ctx) in arms.items():
        go(name, PP, intents, pr, ctx)
    chk = {}
    for mode in ("setup", "portfolio"):
        prev = pd.read_csv(HERE / f"evidence/phase1/A0_{mode}_trades.csv.gz", float_precision="round_trip")
        chk[f"A0_equals_phase1_{mode}"] = bool(len(prev) == len(books["A0", mode]) and all(
            (prev[c].to_numpy() == books["A0", mode][c].to_numpy()).all() for c in P1.COLS))
        prev = pd.read_csv(HERE / f"evidence/phase1/E5_{mode}_trades.csv.gz", float_precision="round_trip")
        chk[f"E5_equals_phase1_{mode}"] = bool(len(prev) == len(books["E5", mode]) and all(
            (prev[c].to_numpy() == books["E5", mode][c].to_numpy()).all() for c in P1.COLS))
    s1m = pd.read_csv(HERE / "evidence/stage1/trades_M1.csv.gz", float_precision="round_trip")
    b0 = books["B0", "setup"]
    chk["B0_equals_stage1_M1"] = bool(len(s1m) == len(b0) and all(
        np.array_equal(b0[c].to_numpy(), s1m[c].to_numpy()) for c in ("instrument", "opp", "e", "xi", "fill", "exit", "why"))
        and np.allclose(b0.net_R, s1m.net_R, rtol=0, atol=1e-12))
    a1 = books["A1", "setup"]
    loc = [(FIVE[r.instrument]["C5"][r.b5] - FIVE[r.instrument]["L5"][r.b5]) /
           (FIVE[r.instrument]["H5"][r.b5] - FIVE[r.instrument]["L5"][r.b5]) for r in a1.itertuples()]
    chk["A1_close_above_T_and_upper_half"] = bool((a1.trigger_close > a1["T"]).all() and (np.array(loc) > .5).all())
    chk["A1_future_perturbation"] = perturb_a1(P, FIVE, a1led)
    b1 = books["B1", "setup"]
    chk["B1_close_above_reference"] = bool((b1.trigger_close > b1["T"] + 1e-9).all())
    chk["B1_reference_known_before_bar"] = bool(all(FIVE[r.instrument]["end5"][int(r.v) + 2] < r.t for r in b1.itertuples()))
    chk["B1_future_perturbation"] = perturb_b1(P, FIVE, ib1, opps1)
    if not all(chk[k] for k in ("A0_equals_phase1_setup", "A0_equals_phase1_portfolio", "B0_equals_stage1_M1")):
        (out / "checks.json").write_text(json.dumps(chk, indent=1, default=str))
        raise SystemExit("baseline reproduction failed: stop")
    res = {"spec_sha256": hashlib.sha256((HERE / "focused_spec.json").read_bytes()).hexdigest(), "checks": chk,
           "arms": {}, "comparisons": {}, "matching": {}, "stopouts": {}}
    cmp = {}
    for a, b in (("A0", "A1"), ("E5", "A1"), ("A0", "A2"), ("B0", "B1")):
        for mode in ("portfolio", "setup"):
            cmp[f"{b} vs {a} [{mode}]"] = P1.weekly_diff(books[a, mode], books[b, mode])
    ok = lambda k: cmp[k]["class"] in ("supported", "directionally supported")
    res["A12_criterion_met"] = bool(ok("A1 vs A0 [portfolio]") and ok("A2 vs A0 [portfolio]"))
    if res["A12_criterion_met"]:
        go("A12", P, ia1, [], no_room_rule)
        for a in ("A0", "A1", "A2"):
            for mode in ("portfolio", "setup"):
                cmp[f"A12 vs {a} [{mode}]"] = P1.weekly_diff(books[a, mode], books["A12", mode])
    res["comparisons"] = cmp
    for (name, mode), x in books.items():
        res["arms"].setdefault(name, {})[mode] = summary(R, P, C, x, leds[name, mode])
    for name, base, el in (("A1", "A0", None), ("A2", "A0", None), ("A1", "E5", None), ("B1", "B0", None)):
        mres, d, oa = P1.match(books[base, "setup"], books[name, "setup"], leds[name, "setup"], el)
        if name == "A1" and base == "A0":
            idx = oa.set_index(["instrument", "opp"]).index
            st = a1led.set_index(["instrument", "opp"]).a1_state
            mres["base_only"]["a1_states"] = st.reindex(idx).fillna("not an A1 opportunity").value_counts().to_dict()
        res["matching"][f"{name} vs {base}"] = mres
        d.to_csv(out / f"match_{name}_vs_{base}_both.csv.gz", index=False)
        oa.to_csv(out / f"match_{name}_vs_{base}_base_only.csv.gz", index=False)
    a2 = books["A2", "portfolio"]
    a2["room_inside_1R"] = room_inside(a2, P, R)
    k0 = set(zip(books["A0", "portfolio"].instrument, books["A0", "portfolio"].opp))
    new = a2[[(i, o) not in k0 for i, o in zip(a2.instrument, a2.opp)]]
    res["A2_admitted_portfolio"] = {"n": int(len(new)), "win_rate": float((new.net_R > 0).mean()) if len(new) else None,
                                    "net_R": float(new.net_R.sum()), "with_room_area_inside_1R": int(new.room_inside_1R.sum()),
                                    "net_R_room_inside": float(new.net_R[new.room_inside_1R].sum())}
    a2.to_csv(out / "A2_portfolio_trades.csv.gz", index=False)
    for name in ("A0", "A1", "A2"):
        s, cnt = P1.stopouts(R, P, books[name, "setup"])
        s.to_csv(out / f"stopouts_{name}.csv", index=False)
        res["stopouts"][name] = cnt
    for name in ("B0", "B1"):
        s, cnt = b_stopouts(R, P, books[name, "setup"])
        s.to_csv(out / f"stopouts_{name}.csv", index=False)
        res["stopouts"][name] = cnt
    prior = pd.read_csv(HERE / "evidence/phase1_review/stopout_classification.csv")
    prior = prior[prior.setup == "B"]
    prior = dict(zip(zip(prior.instrument, prior.opp), prior["class"]))
    t18 = b18(P, FIVE, books["B0", "setup"], books["B1", "setup"], opps0, prior)
    t18.to_csv(out / "B0_stopouts_vs_B1.csv", index=False)
    res["B0_stopouts_vs_B1"] = {
        "n": int(len(t18)), "B1_traded": int(t18.B1_traded.sum()),
        "close_above_controlling_lower_high_at_decision": int((t18.close_above_it_at_decision == True).sum()),
        "by_phase1_class": t18.groupby("phase1_class").B1_traded.agg(["size", "sum"]).to_dict()}
    res["a1_decision_states"] = a1led.a1_state.value_counts().to_dict()
    (out / "results.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    charts(out, P, FIVE, books, t18)
    return res


def charts(out, P, FIVE, books, t18):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cd = out / "charts"
    cd.mkdir(exist_ok=True)
    for grp, names in (("A", ("A0", "E5", "A1", "A2", "A12")), ("B", ("B0", "B1"))):
        fig, ax = plt.subplots(figsize=(11, 4.6))
        for name, col in zip(names, ("#7f7f7f", "#9edae5", "#1f77b4", "#ff7f0e", "#d62728")):
            if (name, "portfolio") not in books:
                continue
            x = books[name, "portfolio"].sort_values("exit_t")
            ax.plot(pd.to_datetime(x.exit_t, utc=True), x.net_R.cumsum(), color=col, label=f"{name}: n={len(x)}, {x.net_R.sum():+.2f} R")
        ax.axhline(0, color="#999", lw=.7)
        ax.set_title(f"Setup {grp} portfolio book, stressed cumulative net R")
        ax.legend()
        fig.tight_layout()
        fig.savefig(cd / f"equity_{grp}.png", dpi=110)
        plt.close(fig)
    b0 = books["B0", "setup"].set_index(["instrument", "opp"])
    b1 = books["B1", "setup"].set_index(["instrument", "opp"])
    for r in t18.itertuples():
        key = (r.instrument, r.opp)
        x0 = b0.loc[key]
        f = FIVE[r.instrument]
        s0 = max(int(x0.ext_b) - 40, 0)
        ends = [int(x0.exit_t)] + ([int(b1.loc[key].exit_t)] if key in b1.index else [])
        s1_ = min(int(np.searchsorted(f["end5"], max(ends), "left")) + 4, len(f["end5"]) - 1, s0 + 200)
        idx = np.arange(s0, s1_ + 1)
        fig, ax = plt.subplots(figsize=(12, 5))
        for i, j in enumerate(idx):
            colr = "#2ca02c" if f["C5"][j] >= f["O5"][j] else "#d62728"
            ax.vlines(i, f["L5"][j], f["H5"][j], color=colr, lw=.7)
            ax.vlines(i, min(f["O5"][j], f["C5"][j]), max(f["O5"][j], f["C5"][j]), color=colr, lw=2.2)
        if r.controlling_lower_high_at_decision is not None and np.isfinite(r.controlling_lower_high_at_decision):
            ax.axhline(r.controlling_lower_high_at_decision, color="#9467bd", lw=1, label="controlling lower high at B0 decision")
        for lab, x, colr in (("B0", x0, "#7f7f7f"), ("B1", b1.loc[key] if key in b1.index else None, "#1f77b4")):
            if x is None:
                continue
            i0 = int(np.searchsorted(f["end5"], x.fill_ns, "left")) - s0
            i1 = int(np.searchsorted(f["end5"], x.exit_t, "left")) - s0
            ax.plot([i0], [x.fill], marker="^", color=colr, ms=9, label=f"{lab} ref {x['T']:.2f} fill {x.fill:.2f} -> {x.why} {x.net_R:+.2f}R")
            ax.hlines([x.stop, x.target], i0, i1, colors=colr, linestyles=["--", "-."], lw=1)
        ax.set_title(f"{r.instrument} {r.opp} B0 decision {r.decision_et} ET (Phase 1 class: {r.phase1_class})")
        ax.legend(fontsize=7)
        ax.set_xlabel("5m bars (dashed: stop, dash-dot: target)")
        fig.tight_layout()
        fig.savefig(cd / f"B_{r.instrument}_{r.decision_et[:10].replace('-', '')}.png", dpi=85)
        plt.close(fig)


if __name__ == "__main__":
    r = main(sys.argv[1] if len(sys.argv) > 1 else HERE / "evidence/focused")
    print(json.dumps(r["checks"], default=str))
