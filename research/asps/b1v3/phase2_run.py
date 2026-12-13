"""B1 V3 Phase 2 runner (rules frozen in PHASE2_SPEC.md / phase2_spec.json at 7a0868e).
Run from research/asps/source: python ../b1v3/phase2_run.py ../b1v3/evidence/phase2"""
import contextlib
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import phase1 as P1  # noqa: E402
import phase2 as P2  # noqa: E402

MIN = P2.MIN


def leg_name(why, mgmt):
    return None if why is None else str(why).replace("ema_open", "h1_invalidation" if mgmt == "h1" else "ema_open")


def extras(x, cfg):
    t1 = x.tp1_why.astype(str)
    run = x[x.has_runner]
    big = x[x.mfe_R >= 1]
    leg_whys = pd.concat([x.tp1_why, run.run_why]).astype(str)
    sig = "h1_invalidation" if cfg.mgmt == "h1" else "ema_open"
    return {"tp1_attainment": float(t1.str.startswith("target").mean()),
            "runner_trades": int(len(run)),
            "tp2_attainment": float(run.run_why.astype(str).str.startswith("target").mean()) if len(run) else None,
            "runner_contribution_R": float(x.runner_contrib_R.sum()),
            "runner_leg_exits": run.run_why.astype(str).value_counts().to_dict(),
            "tp1_leg_exits": t1.value_counts().to_dict(),
            "signal_exit_legs": int((leg_whys == sig).sum()),
            "scheduled_exit_legs": int((leg_whys == "scheduled_open").sum()),
            "premature_tp1_legs": int(x.premature_tp1_leg.sum()),
            "premature_runner_legs": int(x.premature_runner_leg.sum()),
            "premature_legs_R": float((x.tp1_R * x.premature_tp1_leg * np.where(x.has_runner, .5, 1)).sum()
                                      + (x.run_R.fillna(0) * x.premature_runner_leg * .5).sum()),
            "stop_then_tp1": int(x.stop_then_tp1.sum()),
            "giveback_mfe_ge_1R": {"n": int(len(big)), "median": float(big.giveback_R.median()) if len(big) else None,
                                   "sum": float(big.giveback_R.sum())},
            "avg_win_R": float(x.net_R[x.net_R > 0].mean()), "median_tp2_R": float(run.tp2_R.median()) if len(run) else None}


def transitions(g0, x):
    a, b = g0.set_index(["instrument", "opp"]), x.set_index(["instrument", "opp"])
    assert a.index.equals(b.index)
    cat = lambda s: s.astype(str).str.split("+").str[0].str.replace("_capped", "").str.replace("_gap", "")
    d = pd.DataFrame({"from": cat(a.why), "to": cat(b.why), "dR": b.net_R - a.net_R})
    d = d[(d["from"] != d["to"]) | (d.dR.abs() > 1e-12)]
    g = d.groupby(["from", "to"]).dR.agg(["size", "sum"]).reset_index()
    return [{"from": r["from"], "to": r["to"], "n": int(r["size"]), "dR": round(float(r["sum"]), 3)} for _, r in g.iterrows()]


def main(out):
    import b1v2 as B
    import model as F
    from lab5 import data
    from focused import no_room_rule
    from stage1 import tracker_1h, invalidation_times
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    store = []
    orig = data.build_bars
    data.build_bars = lambda *a, **k: (store.append(orig(*a, **k)) or store[-1])
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    data.build_bars = orig
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    ia, pre = B.intents_a(R, R3, P)
    assert {r["setup"] for r in ia} <= set(P2.ACTIVE_SETUPS)
    XH, prot = P2.h1_inputs(P, store)
    PH = {s: (XH[s],) + tuple(P[s][1:]) for s in P}
    sym_of = {id(P[s][1]): s for s in P}
    inv = {s: set(invalidation_times(prot[s][0]).tolist()) for s in P}
    chk = {}
    for s in P:
        T, tfb, b1h = prot[s]
        for frac in (.3, .6, .9):
            k = int(len(tfb.C) * frac)
            major = P[s][0]["raw"]["major"]
            Tk, _ = tracker_1h(b1h.iloc[:k], major[major.c <= tfb.end[k - 1]])
            chk[f"prefix_{s}_{frac}"] = bool(all(Tk.prot_id[1][i] == T.prot_id[1][i] for i in range(k)))
    books, leds = {}, {}

    def run(name, cfg, entries, modes):
        for mode in modes:
            legs = {}
            PP = PH if cfg.mgmt == "h1" else P
            with (no_room_rule() if entries == "A2" else contextlib.nullcontext()):
                with P2.managed(cfg, legs, sym_of):
                    tr, led = B.replay(R, PP, C, ia, pre, mode == "portfolio")
            x = P1.diagnostics(tr, P, C)
            x = P2.attach_legs(x, legs, P, C)
            x = P2.stop_then_target(P2.premature(x, P, R), P)
            for c in ("tp1_why", "run_why"):
                x[c] = [leg_name(w, cfg.mgmt) for w in x[c]]
            x["why"] = [str(w).replace("ema_open", "h1_invalidation") if cfg.mgmt == "h1" else w for w in x.why]
            assert not pd.DatetimeIndex(x.session).isin(reserved).any()
            assert not x.duplicated(["instrument", "opp"]).any()
            assert ((x.fill_ns - x.t) == MIN).all() and (x.fill <= x.limit + 1e-10).all()
            books[name, mode], leds[name, mode] = x, led
            x.to_csv(out / f"{name}_{mode}_trades.csv.gz", index=False)
            led.to_csv(out / f"{name}_{mode}_orders.csv.gz", index=False)
            print(name, mode, len(x), round(float(x.net_R.sum()), 2), flush=True)

    for name, cfg in P2.ARMS.items():
        run(name, cfg, "A0", ("setup", "portfolio") if name in ("G0", "MTH") else ("setup",))
    run("A2_G0", P2.ARMS["G0"], "A2", ("setup", "portfolio"))

    def struct_checks(code):
        ok_tp2, ok_sig, ok_dead = True, True, True
        for (name, mode), x in books.items():
            cfg = P2.ARMS.get(code if name in ("Cstar", "A2_Cstar") else name, P2.ARMS["G0"])
            for r in x.itertuples():
                X, m = P[r.instrument][0], P[r.instrument][1]
                if X["cx"]["t"].iloc[int(r.jd)] > r.t:
                    ok_tp2 = False
                want = P2.tp2_for(X["zones"][int(r.jd)], r.target, ss)
                if r.has_runner and not (want is not None and want == r.tp2 and r.tp2 > r.target):
                    ok_tp2 = False
                if cfg.partial and not r.has_runner and want is not None:
                    ok_tp2 = False
                s = int(m["sid"][r.e])
                dl = int(m["flat"][min(s + cfg.sessions - 1, len(m["flat"]) - 1)])
                if s + cfg.sessions - 1 > len(m["flat"]) - 1 or max(r.tp1_xi, r.run_xi if r.has_runner else 0) > dl:
                    ok_dead = False
                for w, xi in ((r.tp1_why, r.tp1_xi), (r.run_why, r.run_xi)):
                    if w == "h1_invalidation":
                        tc = int(m["t"][int(xi)]) - MIN
                        if tc not in inv[r.instrument] or tc <= r.fill_ns:
                            ok_sig = False
        return {"tp2_decision_time_and_rule": ok_tp2, "h1_exits_at_invalidation_closes": ok_sig, "deadlines_within_data_and_window": ok_dead}

    # ---------------- verification
    for mode in ("setup", "portfolio"):
        prev = pd.read_csv(HERE / f"evidence/phase1/A0_{mode}_trades.csv.gz", float_precision="round_trip")
        g = books["G0", mode]
        chk[f"G0_equals_A0_{mode}"] = bool(len(prev) == len(g) and all((prev[c].to_numpy() == g[c].to_numpy()).all() for c in P1.COLS))
        prev = pd.read_csv(HERE / f"evidence/focused/A2_{mode}_trades.csv.gz", float_precision="round_trip")
        g = books["A2_G0", mode]
        chk[f"A2_G0_equals_focused_A2_{mode}"] = bool(len(prev) == len(g) and all((prev[c].to_numpy() == g[c].to_numpy()).all() for c in P1.COLS))
    if not all(v for k, v in chk.items() if k.startswith(("G0_", "A2_G0"))):
        (out / "checks.json").write_text(json.dumps(chk, indent=1))
        raise SystemExit("baseline reproduction failed: stop")
    key = ["instrument", "opp", "e", "fill", "stop", "target", "risk"]
    g0 = books["G0", "setup"]
    chk["setup_entries_identical"] = bool(all(books[a, "setup"][key].equals(g0[key]) for a in P2.ARMS))
    ss = R["areas"]["significant_strength"]
    for a in P2.ARMS:
        x = books[a, "setup"]
        rr = np.where(x.has_runner, .5 * x.tp1_R + .5 * x.run_R.fillna(0), x.tp1_R)
        chk.setdefault("leg_accounting", True)
        chk["leg_accounting"] &= bool(np.allclose(rr, x.R, atol=1e-9))

    # ---------------- comparisons
    cmp = {}
    for a in P2.ARMS:
        if a != "G0":
            cmp[f"{a} vs G0 [setup]"] = P1.weekly_diff(g0, books[a, "setup"])
    ok = lambda k: cmp[k]["class"] in ("supported", "directionally supported")
    lv = {f: ok(f"{f} vs G0 [setup]") for f in P2.FACTORS}
    code = "".join(f for f in "MTH" if lv[f])
    res = {"spec_sha256": {l.split()[1]: l.split()[0] for l in (HERE / "phase2_spec.sha256").read_text().splitlines()},
           "checks": chk, "factor_supported": lv, "C_star": code or "G0 (no factor supported)"}
    if code:
        cfg = P2.ARMS[code]
        run("Cstar", cfg, "A0", ("setup", "portfolio"))
        run("A2_Cstar", cfg, "A2", ("setup", "portfolio"))
        cmp["Cstar vs A0 [portfolio]"] = P1.weekly_diff(books["G0", "portfolio"], books["Cstar", "portfolio"])
        cmp["A2_Cstar vs A2 [portfolio]"] = P1.weekly_diff(books["A2_G0", "portfolio"], books["A2_Cstar", "portfolio"])
        cmp["A2_Cstar vs Cstar [portfolio]"] = P1.weekly_diff(books["Cstar", "portfolio"], books["A2_Cstar", "portfolio"])
    cmp["MTH vs A0 [portfolio] (descriptive)"] = P1.weekly_diff(books["G0", "portfolio"], books["MTH", "portfolio"])
    res["comparisons"] = cmp
    res["arms"], res["transitions"] = {}, {}
    for (name, mode), x in books.items():
        cfg = P2.ARMS.get(code if name in ("Cstar", "A2_Cstar") else name, P2.ARMS["G0"])
        s = P1.arm_summary(R, P, C, x, leds[name, mode])
        s.update(extras(x, cfg))
        s["years_positive"] = int(sum(v > 0 for v in s["by_year"].values()))
        res["arms"].setdefault(name, {})[mode] = s
    for a in P2.ARMS:
        if a != "G0":
            res["transitions"][a] = transitions(g0, books[a, "setup"])
    if code:
        base = res["arms"]["G0"]["portfolio"]
        cs = res["arms"]["Cstar"]["portfolio"]
        res["Cstar_flags"] = {"dd_not_deeper_than_A0": cs["realized_dd"]["max_R"] <= base["realized_dd"]["max_R"],
                              "both_instruments_nonnegative": all(v["net_R"] >= 0 for v in cs["by_instrument"].values()),
                              "years_positive": cs["years_positive"], "A0_years_positive": base["years_positive"]}

    chk.update(struct_checks(code))

    # ---------------- area diagnostic (ex-post, descriptive)
    a2 = books["A2_G0", "setup"]
    only = a2[~a2.set_index(["instrument", "opp"]).index.isin(g0.set_index(["instrument", "opp"]).index)]
    rows = []
    for r in only.itertuples():
        X, m = P[r.instrument][0], P[r.instrument][1]
        edge = P2.inside_area_edge(X["zones"][int(r.jd)], r.trigger_close, r.anchor_limit, r.risk, ss)
        hi = m["high"][r.e:int(r.xi) + 1].max()
        rows.append({"edge_R": (edge - r.fill) / r.risk if edge is not None else np.nan,
                     "reached_edge": bool(edge is not None and hi >= edge), "reached_tp1": bool(str(r.why).startswith("target")),
                     "net_R": r.net_R})
    ad = pd.DataFrame(rows)
    th = books["TH", "setup"]
    res["area_diagnostic"] = {
        "A2_only_n": int(len(ad)), "edge_R_median": float(ad.edge_R.median()),
        "reached_inside_area_edge": int(ad.reached_edge.sum()), "reached_tp1": int(ad.reached_tp1.sum()),
        "reached_edge_not_tp1": int((ad.reached_edge & ~ad.reached_tp1).sum()),
        "reached_edge_not_tp1_net_R": float(ad.net_R[ad.reached_edge & ~ad.reached_tp1].sum()),
        "TP2_attainment_TH": res["arms"]["TH"]["setup"]["tp2_attainment"],
        "TP2_attainment_MTH": res["arms"]["MTH"]["setup"]["tp2_attainment"],
        "TP2_reached_by_distance_MTH": {k: float(v) for k, v in books["MTH", "setup"][books["MTH", "setup"].has_runner]
                                        .assign(hit=lambda d: d.run_why.astype(str).str.startswith("target"),
                                                band=lambda d: pd.cut(d.tp2_R, [1, 1.5, 2, 3, 100]).astype(str))
                                        .groupby("band").hit.mean().items()}}
    (out / "results.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    charts(out, books, code)
    print(json.dumps({k: (v["delta_net_R"], v["class"]) for k, v in cmp.items()}, indent=1))
    print(json.dumps(chk))


def charts(out, books, code):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    (out / "charts").mkdir(exist_ok=True)
    for mode, names in (("setup", list(P2.ARMS)), ("portfolio", ["G0", "MTH", "A2_G0"] + (["Cstar", "A2_Cstar"] if code else []))):
        fig, ax = plt.subplots(figsize=(10, 5))
        for n in names:
            x = books[n, mode].sort_values("exit_t")
            ax.plot(pd.to_datetime(x.exit_t, utc=True), x.net_R.cumsum(), label=f"{n} ({x.net_R.sum():+.1f}R)",
                    lw=2 if n in ("G0", "Cstar") else 1)
        ax.axhline(0, color="grey", lw=.5)
        ax.set_title(f"Phase 2 cumulative stressed net R, {mode} book")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(out / "charts" / f"equity_{mode}.png", dpi=110)
        plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    for n in ("T", "TH", "MTH"):
        x = books[n, "setup"]
        x = x[x.has_runner]
        ax.hist(.5 * (x.run_R - x.tp1_R), bins=30, histtype="step", label=f"{n}: sum {x.runner_contrib_R.sum():+.1f}R")
    ax.set_title("Runner contribution per trade: 0.5 x (runner R - TP1-half R)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "charts" / "runner_contribution.png", dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    main(sys.argv[1])
