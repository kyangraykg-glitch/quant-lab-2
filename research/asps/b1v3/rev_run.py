"""B1 V3 breakout revisions: evaluation runner (rules frozen at 560a421, REVISIONS_SPEC.md).
Run from research/asps/source: python ../b1v3/rev_run.py ../b1v3/evidence/revisions"""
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
import rev  # noqa: E402

MIN = rev.MIN


def attach(x, legs, P, R):
    if not len(x):
        return x
    cols = {k: [] for k in ("n_targets", "tps", "portion_why", "portion_R", "tp1_hit", "tp2_hit", "tp3_hit", "after_tp1", "after_tp2",
                            "protected_tp1_R", "protected_tp2_R", "remaining_risk_tp1_R", "remaining_risk_tp2_R",
                            "premature_runner", "missed_target_runner")}
    for r in x.itertuples():
        Pp, log = legs[r.instrument, r.e]
        m = P[r.instrument][1]
        n = len(Pp)
        hit = [str(p["why"]).startswith("target") for p in Pp]
        lg = {l["after"]: l for l in log}
        s = int(m["sid"][r.e])
        end = int(m["flat"][min(s + R["session"]["swing_sessions"] - 1, len(m["flat"]) - 1)])
        prem, miss = 0, 0
        for p, h_ in zip(Pp[1:], hit[1:]):
            if h_ or p["xi"] >= end:
                continue
            later = (m["high"][p["xi"] + 1:end] >= p["tp"] + .01).any()
            prem += bool(later and p["why"] in ("stop", "stop_gap"))
            miss += bool(later and p["why"] == "runner_closed_no_valid_stop")
        g = lambda a, k: lg[a][k] if a in lg else None
        cols["n_targets"].append(n); cols["tps"].append(json.dumps([round(p["tp"], 4) for p in Pp]))
        cols["portion_why"].append("|".join(p["why"] for p in Pp))
        cols["portion_R"].append(json.dumps([round((p["px"] - r.fill) / r.risk, 5) for p in Pp]))
        cols["tp1_hit"].append(hit[0]); cols["tp2_hit"].append(hit[1] if n > 1 else None); cols["tp3_hit"].append(hit[2] if n > 2 else None)
        cols["after_tp1"].append(g("TP1", "source")); cols["after_tp2"].append(g("TP2", "source"))
        cols["protected_tp1_R"].append(g("TP1", "protected_R")); cols["protected_tp2_R"].append(g("TP2", "protected_R"))
        cols["remaining_risk_tp1_R"].append(g("TP1", "remaining_risk_R")); cols["remaining_risk_tp2_R"].append(g("TP2", "remaining_risk_R"))
        cols["premature_runner"].append(prem); cols["missed_target_runner"].append(miss)
    x = x.assign(**cols)
    x["tp1_then_loss"] = x.tp1_hit & (x.net_R <= 0)
    x["giveback_R"] = x.mfe_R - x.R
    return x


def extras(x):
    def src(c):
        v = x[c].dropna().astype(str)
        return {"15m": int((v == "15m").sum()), "5m": int((v == "5m").sum()), "closed": int((~v.isin(["15m", "5m"])).sum())}
    t1 = x[x.tp1_hit.astype(bool)]
    two = x[x.n_targets >= 2]
    three = x[x.n_targets >= 3]
    return {"profitable_pct": float((x.net_R > 0).mean()), "tp1_attainment": float(x.tp1_hit.mean()),
            "tp2_attainment_of_tp2_trades": float(two.tp2_hit.astype(bool).mean()) if len(two) else None,
            "tp3_attainment_of_tp3_trades": float(three.tp3_hit.astype(bool).mean()) if len(three) else None,
            "targets_available": x.n_targets.value_counts().sort_index().to_dict(),
            "after_tp1": src("after_tp1"), "after_tp2": src("after_tp2"),
            "protected_tp1_R": {"n": int(x.protected_tp1_R.notna().sum()), "median": float(x.protected_tp1_R.median()) if x.protected_tp1_R.notna().any() else None,
                                "sum": float(x.protected_tp1_R.fillna(0).sum())},
            "protected_tp2_R": {"n": int(x.protected_tp2_R.notna().sum()), "median": float(x.protected_tp2_R.median()) if x.protected_tp2_R.notna().any() else None},
            "remaining_risk_after_tp1_median_R": float(x.remaining_risk_tp1_R.median()) if x.remaining_risk_tp1_R.notna().any() else None,
            "tp1_then_net_loss": int(x.tp1_then_loss.sum()), "tp1_then_net_loss_R": float(x.net_R[x.tp1_then_loss].sum()),
            "premature_runner_stops": int(x.premature_runner.sum()), "missed_targets_after_closure": int(x.missed_target_runner.sum()),
            "giveback_tp1_trades_R": {"median": float(t1.giveback_R.median()) if len(t1) else None, "sum": float(t1.giveback_R.sum())},
            "avg_win_R": float(x.net_R[x.net_R > 0].mean()), "avg_loss_R": float(x.net_R[x.net_R <= 0].mean()),
            "portion_exits": pd.Series("|".join(x.portion_why).split("|")).value_counts().to_dict()}


def guards(a, b):
    """b vs comparator a (summaries)."""
    return {"dd_not_deeper": b["realized_dd"]["max_R"] <= a["realized_dd"]["max_R"] + 1e-9,
            "pos_years_not_fewer": b["years_positive"] >= a["years_positive"],
            "profitable_pct_not_lower": b["profitable_pct"] >= a["profitable_pct"] - 1e-12}


def main(out):
    import b1v2 as B
    import model as F
    from cont import lows5
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "charts").mkdir(exist_ok=True)
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    sym_of = {id(P[s][1]): s for s in P}
    ia, pre = B.intents_a(R, R3, P)
    mine, ev = rev.intents(R, R3, P, True)
    key = lambda L: sorted((r["t"], r["instrument"], r["opp"], r["j"], r["jd"], r["T"], r["I"], r["trigger_close"]) for r in L)
    chk = {"ema_gated_intents_reproduce_A0": key(ia) == key(mine) and len(pre) == len(ev)}
    opps_ne = {s: rev.opportunities_no_e1(R, P[s][0]) for s in P}
    ne, pre_ne = rev.intents(R, R3, P, False, opps_ne)
    rej1h = {(s, o["id"]) for s in P for o in P[s][2] if str(o["end"]).startswith("rejected: 1h")}
    assert {r["setup"] for r in ne} <= set(rev.ACTIVE_SETUPS)
    books, leds, logs = {}, {}, {}

    def run(name, mode, ints, pr, modes=("setup", "portfolio")):
        for bk in modes:
            legs = {}
            with rev.managed(mode, legs, sym_of, refs):
                tr, led = B.replay(R, P, C, ints, pr, bk == "portfolio")
            x = attach(P1.diagnostics(tr, P, C), legs, P, R)
            x["e1_removed"] = [(r.instrument, r.opp) in rej1h for r in x.itertuples()]
            assert not pd.DatetimeIndex(x.session).isin(reserved).any()
            assert not x.duplicated(["instrument", "opp"]).any()
            assert ((x.fill_ns - x.t) == MIN).all() and (x.fill <= x.limit + 1e-10).all()
            books[name, bk], leds[name, bk], logs[name, bk] = x, led, legs
            x.to_csv(out / f"{name}_{bk}_trades.csv.gz", index=False)
            led.to_csv(out / f"{name}_{bk}_orders.csv.gz", index=False)
            print(name, bk, len(x), round(float(x.net_R.sum()), 2), flush=True)

    for nm in ("R0", "R1", "R2", "R3"):
        run(nm, nm, ia, pre)
    run("N0", "R0", ne, pre_ne)
    run("N1", "R1", ne, pre_ne)

    # ---------------- reproduction
    for nm, ph in (("R0", "T"), ("R1", "MT")):
        prev = pd.read_csv(HERE / f"evidence/phase2/{ph}_setup_trades.csv.gz", float_precision="round_trip")
        prev["why"] = prev.why.astype(str).str.replace("h1_invalidation", "ema_open")
        g = books[nm, "setup"]
        chk[f"{nm}_reproduces_phase2_{ph}"] = bool(len(prev) == len(g) and all((prev[c].to_numpy() == g[c].to_numpy()).all() for c in P1.COLS))
    prev = pd.read_csv(HERE / "evidence/phase2/Cstar_portfolio_trades.csv.gz", float_precision="round_trip")
    g = books["R0", "portfolio"]
    chk["R0_portfolio_reproduces_phase2_Cstar"] = bool(len(prev) == len(g) and all((prev[c].to_numpy() == g[c].to_numpy()).all() for c in P1.COLS))
    if not all(chk.values()):
        (out / "checks.json").write_text(json.dumps(chk, indent=1))
        raise SystemExit("reproduction failed: stop")
    kk = ["instrument", "opp", "e", "fill", "stop", "target", "risk"]
    chk["ladder_entries_identical"] = bool(all(books[a, "setup"][kk].equals(books["R0", "setup"][kk]) for a in ("R1", "R2", "R3")))

    # ---------------- selection (frozen)
    res = {"spec_sha256": {l.split()[1]: l.split()[0] for l in (HERE / "revisions_spec.sha256").read_text().splitlines()},
           "checks": chk, "arms": {}, "comparisons": {}, "guards": {}}

    cache = {}

    def summ(name, bk):
        if (name, bk) in cache:
            return cache[name, bk]
        x = books[name, bk]
        s = P1.arm_summary(R, P, C, x, leds[name, bk])
        s.update(extras(x))
        s["years_positive"] = int(sum(v > 0 for v in s["by_year"].values()))
        s["trades_per_year"] = {str(k): int(v) for k, v in pd.Series(1, index=pd.DatetimeIndex(x.session).year).groupby(level=0).sum().items()}
        cache[name, bk] = s
        return s

    def cmp(a, b, bk):
        k = f"{b} vs {a} [{bk}]"
        res["comparisons"][k] = P1.weekly_diff(books[a, bk], books[b, bk])
        res["guards"][k] = guards(summ(a, bk), summ(b, bk))
        return res["comparisons"][k]["class"] in ("supported", "directionally supported") and all(res["guards"][k].values())
    cmp("R0", "R1", "setup")
    keep2 = cmp("R1", "R2", "setup")
    keep3 = cmp("R2", "R3", "setup")
    cmp("R1", "R3", "setup")
    cmp("R0", "R3", "setup")
    Mstar = "R3" if (keep2 and keep3) else ("R2" if keep2 else "R1")
    # A0 under R0/R1 vs EMA-free under the same management (setup and portfolio)
    cmp("R0", "N0", "setup"); cmp("R0", "N0", "portfolio")
    keepE = cmp("R1", "N1", "setup")
    cmp("R1", "N1", "portfolio")
    Estar = "EMA-free" if keepE else "A0"
    if Mstar != "R1":
        run("NM", Mstar, ne, pre_ne)
        cmp(Mstar, "NM", "setup"); cmp(Mstar, "NM", "portfolio")
    combo = {("A0", "R1"): "R1", ("A0", "R2"): "R2", ("A0", "R3"): "R3", ("EMA-free", "R1"): "N1"}.get((Estar, Mstar), "NM")
    res["selection"] = {"R2_retained": keep2, "R3_retained": bool(keep2 and keep3), "M_star": Mstar, "E_star": Estar, "COMBO": combo}
    cmp("R0", combo, "portfolio")
    if combo not in ("R1", "R2", "R3"):
        cmp(Mstar, combo, "portfolio")
    for (name, bk) in list(books):
        res["arms"].setdefault(name, {})[bk] = summ(name, bk)

    # ---------------- entry matching and admitted subgroups
    res["matching"] = {}
    for base, arm in (("R1", "N1"), ("R0", "N0")):
        mres, d, oa = P1.match(books[base, "setup"], books[arm, "setup"], leds[arm, "setup"], None)
        res["matching"][f"{arm} vs {base}"] = mres
        d.to_csv(out / f"match_{arm}_vs_{base}_both.csv.gz", index=False)
        oa.to_csv(out / f"match_{arm}_vs_{base}_base_only.csv.gz", index=False)
    n1 = books["N1", "setup"]
    new = n1[~n1.set_index(["instrument", "opp"]).index.isin(books["R1", "setup"].set_index(["instrument", "opp"]).index)]
    grp = {"E1_1h_rejection_removed": new.e1_removed,
           "EMA_momentum_or_warmup": (~new.ema_mom.astype(bool)) | new.ema_warm.astype(bool),
           "EMA_displacement": ~new.ema_disp.astype(bool), "EMA_consolidation_state": new.ema_st15_cons.astype(bool),
           "no_EMA_flag_failed": new.ema_mom.astype(bool) & ~new.ema_warm.astype(bool) & new.ema_disp.astype(bool) & ~new.ema_st15_cons.astype(bool) & ~new.e1_removed}
    res["admitted_subgroups_setup"] = {k: {"n": int(v.sum()), "net_R": round(float(new.net_R[v].sum()), 3),
                                          "profitable_pct": round(float((new.net_R[v] > 0).mean()), 3) if v.any() else None,
                                          "tp1_attainment": round(float(new.tp1_hit[v].mean()), 3) if v.any() else None,
                                          "by_year": {str(y): round(float(g.sum()), 2) for y, g in new.net_R[v].groupby(pd.DatetimeIndex(new.session[v]).year)}}
                                       for k, v in grp.items()}

    # ---------------- real-run stop integrity and perturbation
    ok = {"stop_below_event_low": True, "stop_tighter": True, "protected_positive_tp1": True, "protected_increases_tp2": True,
          "portions_sum_to_one": True}
    events = []
    for (name, bk), legs in logs.items():
        if name not in ("R2", "R3", "NM") or bk != "setup":
            continue
        kbo = {(r.instrument, r.e): int(str(r.opp).split(":")[1]) for r in books[name, bk].itertuples()}
        for (sym, e), (Pp, log) in legs.items():
            m = P[sym][1]
            if abs(sum(p["w"] for p in Pp) - 1) > 1e-12:
                ok["portions_sum_to_one"] = False
            prevp = None
            for l in log:
                if l["stop"] is not None:
                    ok["stop_below_event_low"] &= bool(l["stop"] < m["low"][l["k"]])
                    ok["stop_tighter"] &= bool(l["stop"] > l["prev_stop"])
                    if l["after"] == "TP1":
                        ok["protected_positive_tp1"] &= bool(l["protected_R"] > 0)
                        prevp = l["protected_R"]
                    elif prevp is not None:
                        ok["protected_increases_tp2"] &= bool(l["protected_R"] > prevp)
                    events.append((sym, l["k"], l["source"], l["stop"], e, kbo[sym, e]))
    chk.update(ok)
    rng = np.random.default_rng(11)
    samp = [events[i] for i in rng.choice(len(events), min(40, len(events)), replace=False)] if events else []
    same = 0
    for sym, k, srcx, stop, e, kb in samp:
        X, m = P[sym][0], P[sym][1]
        t0 = int(m["t"][k])
        f = dict(FIVE[sym])
        cut = f["end5"] > t0
        for c in ("H5", "L5", "C5", "O5"):
            f[c] = np.where(cut, 1.0, f[c])
        rf = rev.Refs(X, f, lows5(f))
        rf.C15 = np.where(rf.t15 > t0, 1.0, rf.C15)
        a = refs[sym].ref15 if srcx == "15m" else refs[sym].ref5
        b = rf.ref15 if srcx == "15m" else rf.ref5
        same += int(a(kb, t0)[0] == b(kb, t0)[0])
    chk["reference_future_perturbation"] = {"sampled": len(samp), "unchanged": same}
    res["checks"] = chk
    (out / "results.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    charts(out, books, combo)
    print(json.dumps({k: (round(v["delta_net_R"], 2), v["class"], res["guards"][k]) for k, v in res["comparisons"].items()}, indent=1))
    print(json.dumps(res["selection"]), json.dumps(chk))


def charts(out, books, combo):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for bk, names in (("setup", ["R0", "R1", "R2", "R3", "N1"]), ("portfolio", ["R0", "R1", "R2", "R3", "N1"] + ([combo] if combo not in ("R0", "R1", "R2", "R3", "N1") else []))):
        fig, ax = plt.subplots(figsize=(10, 5))
        for n in names:
            if (n, bk) not in books:
                continue
            x = books[n, bk].sort_values("exit_t")
            ax.plot(pd.to_datetime(x.exit_t, utc=True), x.net_R.cumsum(), label=f"{n} ({x.net_R.sum():+.1f}R, n={len(x)})",
                    lw=2 if n == combo else 1)
        ax.axhline(0, color="grey", lw=.5)
        ax.set_title(f"Breakout revisions: cumulative stressed net R, {bk} book")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(out / "charts" / f"equity_{bk}.png", dpi=110)
        plt.close(fig)


if __name__ == "__main__":
    main(sys.argv[1])
