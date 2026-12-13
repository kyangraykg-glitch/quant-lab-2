"""B1 V3 profit-concentration audit and decomposition of the remaining trades (read-only, A0 x R3).
No configuration is evaluated: BASE (A0 x R3) is re-run only to recover portion legs, and must equal the committed
evidence/c1/BASE_* ledgers. Retrospective cohorts are descriptive; none is an entry filter.
Run from research/asps/source: python ../b1v3/conc_audit.py ../b1v3/evidence/concentration"""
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
import tradefeat as TF  # noqa: E402
from ea_audit import opp_index  # noqa: E402
from rev_run import attach  # noqa: E402


def lite(d):
    if not len(d):
        return {"n": 0}
    return {"n": int(len(d)), "gross_R": round(float(d.gross_R.sum()), 2), "net_R": round(float(d.net_R.sum()), 2),
            "exp_net": round(float(d.net_R.mean()), 3), "profitable_pct": round(float((d.net_R > 0).mean()), 3)}


def boot_diff(a, b, n=2000, seed=7):
    """Trade-level bootstrap of the expectancy difference mean(a) - mean(b)."""
    if len(a) < 2 or len(b) < 2:
        return None
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a), np.asarray(b)
    s = [a[rng.integers(0, len(a), len(a))].mean() - b[rng.integers(0, len(b), len(b))].mean() for _ in range(n)]
    return [round(float(np.quantile(s, .025)), 3), round(float(np.quantile(s, .975)), 3)]


def main(out):
    import b1v2 as B
    import model as F
    from cont import lows5
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    OI = opp_index(P)
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    sym_of = {id(P[s][1]): s for s in P}
    ia, pre = B.intents_a(R, R3, P)
    S = pd.read_csv(HERE / "evidence/ea_audit/structure_a0_r3.csv.gz")
    txt, res = [], {}
    say = lambda *a: (txt.append(" ".join(str(x) for x in a)), print(*a, flush=True))
    feats = {}
    for bk in ("setup", "portfolio"):
        ref = pd.read_csv(HERE / f"evidence/c1/BASE_{bk}_trades.csv.gz", float_precision="round_trip")
        legs = {}
        with rev.managed("R3", legs, sym_of, refs):
            tr, led = B.replay(R, P, C, ia, pre, bk == "portfolio")
        x = attach(P1.diagnostics(tr, P, C), legs, P, R)
        assert len(x) == len(ref) and all((x[c].to_numpy() == ref[c].to_numpy()).all() for c in P1.COLS), bk
        assert np.allclose(x.net_R, ref.net_R) and np.allclose(x.gross_R, ref.gross_R)
        d = TF.features(x, legs, P, OI, C)
        d["premature_runner"] = x.premature_runner.to_numpy()
        d = d.merge(S[["instrument", "opp", "polarity", "violated_prior_5_sessions", "edge_below_ctrl_high_atr", "st1h", "st4h", "kinds"]],
                    on=["instrument", "opp"], how="left", validate="1:1")
        assert d.st1h.notna().all()
        d["st15"] = [P[r.instrument][0]["cx"].st15.iat[int(j)] for r, j in zip(d.itertuples(), x.jd)]
        d["vol_atr_pct"] = (x.atr / x.trigger_close).to_numpy()
        feats[bk] = d
    # volatility terciles fixed on the setup book, applied to both
    q = feats["setup"].vol_atr_pct.quantile([1 / 3, 2 / 3]).to_numpy()
    for bk, d in feats.items():
        d["runner15"] = d.category == TF.CATS[5]
        d["cohort_bearish_1h"] = d.st1h == "bearish"
        d["cohort_internal"] = d.edge_below_ctrl_high_atr > 2
        d["cohort_fresh"] = ~d.violated_prior_5_sessions.astype(bool)
        d["cohort_violated"] = d.violated_prior_5_sessions.astype(bool)
        d["breakout_type"] = np.where(d.area == "trendline", "trendline", "horizontal")
        d["vol_tercile"] = pd.cut(d.vol_atr_pct, [-np.inf, q[0], q[1], np.inf], labels=["low ATR/price", "mid", "high ATR/price"]).astype(str)
        d.to_csv(out / f"trades_{bk}.csv.gz", index=False)

    # ============================================================ 1. profit concentration
    say("== 1. Profit concentration: post-TP1 overnight runners (A0 x R3)")
    for bk, d in feats.items():
        rn, rest = d[d.runner15], d[~d.runner15]
        say(f"[{bk}] runners: {lite(rn)} | rest: {lite(rest)} | total {d.net_R.sum():+.2f}R")
    d = feats["setup"]
    rn = d[d.runner15]
    cols = ["instrument", "opp", "year", "st1h", "st4h", "st15", "breakout_type", "polarity", "cohort_internal", "cohort_fresh", "vol_tercile",
            "gross_R", "net_R", "post_tp1_overnight_incremental_R", "tp2", "tp3", "hold_min"]
    rn[cols].to_csv(out / "runners15.csv", index=False)
    say("the 15 runners:\n" + rn[cols].round(2).to_string(index=False))
    say("runner incremental P&L after the TP1-session close (vs market exit there):", round(rn.post_tp1_overnight_incremental_R.sum(), 2),
        "R; their whole-trade net", round(rn.net_R.sum(), 2), "R")
    cohorts = {"bearish 1H structure": "cohort_bearish_1h", "internal breakout (>2 ATR below 30-session high)": "cohort_internal",
               "fresh area (no close above it in prior 5 sessions)": "cohort_fresh", "previously violated area": "cohort_violated"}
    dims = {"breakout type": "breakout_type", "instrument": "instrument", "year": "year", "1H structure": "st1h", "4H structure": "st4h",
            "15m EMA classifier": "st15", "volatility (ATR/price tercile)": "vol_tercile"}
    conc = {}
    for bk, d in feats.items():
        ex = d[~d.runner15]
        tab = {}
        for name, c in cohorts.items():
            inn, outc = d[d[c]], d[~d[c]]
            inx, outx = ex[ex[c]], ex[~ex[c]]
            tab[name] = {"incl": lite(inn), "excl_runners": lite(inx), "complement_incl": lite(outc), "complement_excl_runners": lite(outx),
                         "runners_in_cohort": int(inn.runner15.sum()),
                         "share_of_cohort_net_from_runners": round(float(inn[inn.runner15].net_R.sum() / inn.net_R.sum()), 2) if inn.net_R.sum() else None,
                         "exp_gap_vs_complement_incl": round(float(inn.net_R.mean() - outc.net_R.mean()), 3),
                         "exp_gap_vs_complement_excl": round(float(inx.net_R.mean() - outx.net_R.mean()), 3),
                         "exp_gap_excl_ci95": boot_diff(inx.net_R, outx.net_R)}
        for name, c in dims.items():
            tab[name] = {str(k): {"incl": lite(g), "excl_runners": lite(g[~g.runner15]), "runners": int(g.runner15.sum())} for k, g in d.groupby(c)}
        conc[bk] = tab
    res["concentration"] = conc
    for bk in feats:
        say(f"\n[{bk}] cohorts, including vs excluding the post-TP1 overnight runners")
        for name in cohorts:
            t = conc[bk][name]
            say(f"  {name}: incl {t['incl']} | excl {t['excl_runners']} | runners in cohort {t['runners_in_cohort']}, share of cohort net {t['share_of_cohort_net_from_runners']}"
                f" | exp gap vs complement: incl {t['exp_gap_vs_complement_incl']:+.3f}, excl {t['exp_gap_vs_complement_excl']:+.3f} CI {t['exp_gap_excl_ci95']}")
        for name in dims:
            say(f"  {name}: " + "; ".join(f"{k}: incl {v['incl'].get('n')}/{v['incl'].get('net_R')}R, excl {v['excl_runners'].get('n')}/{v['excl_runners'].get('net_R')}R, runners {v['runners']}"
                                          for k, v in conc[bk][name].items()))
    # independence: overlap among the three structural cohorts and with the runners
    d = feats["setup"]
    key3 = ["cohort_bearish_1h", "cohort_internal", "cohort_fresh"]
    cell = d.groupby(key3)[["runner15", "net_R"]].apply(lambda g: pd.Series({"n": len(g), "runners": int(g.runner15.sum()), "net_R": round(g.net_R.sum(), 2),
                                                      "net_excl_runners": round(g[~g.runner15].net_R.sum(), 2)}))
    cell.to_csv(out / "cohort_cells_setup.csv")
    say("\nsetup book: joint cells of bearish-1H x internal x fresh (n, runners, net, net excluding runners):\n" + cell.to_string())
    ov = {a: {b: int((d[a] & d[b]).sum()) for b in key3 + ["runner15"]} for a in key3 + ["runner15"]}
    say("pairwise overlap counts:", json.dumps(ov))
    res["independence"] = {"pairwise_overlap": ov, "phi": {f"{a}~{b}": round(float(np.corrcoef(d[a].astype(float), d[b].astype(float))[0, 1]), 3)
                                                           for i, a in enumerate(key3 + ["runner15"]) for b in (key3 + ["runner15"])[i + 1:]}}
    say("phi correlations:", res["independence"]["phi"])

    # ============================================================ 2. remaining trades: mutually exclusive categories
    say("\n== 2. Mutually exclusive outcome categories (every trade in exactly one)")
    cats = {}
    for bk, d in feats.items():
        assert d.category.isin(TF.CATS).all()
        cats[bk] = {c: TF.summarize(d[d.category == c]) for c in TF.CATS}
        rest = d[~d.runner15]
        cats[bk]["_reconciliation"] = {"total_net_R": round(float(d.net_R.sum()), 3), "runners_net_R": round(float(d[d.runner15].net_R.sum()), 3),
                                       "rest_net_R": round(float(rest.net_R.sum()), 3),
                                       "rest_by_category": {c: round(float(rest[rest.category == c].net_R.sum()), 3) for c in TF.CATS if c != TF.CATS[5]},
                                       "rest_check": bool(abs(sum(rest[rest.category == c].net_R.sum() for c in TF.CATS) - rest.net_R.sum()) < 1e-9)}
        say(f"[{bk}] reconciliation:", cats[bk]["_reconciliation"])
        for c in TF.CATS:
            s = cats[bk][c]
            if s["n"]:
                say(f"  {c}: n {s['n']}, gross {s['gross_R']:+.2f}, base {s['base_net_R']:+.2f}, stressed {s['net_R']:+.2f} (exp {s['exp_net']:+.3f}),"
                    f" win/loss {s['avg_win']}/{s['avg_loss']}, TP1 {s['tp1_pct']}, MFE/MAE {s['mfe_median']}/{s['mae_median']}, initial stops {s['initial_stops']}"
                    f" (structural {s['structural_failures']}, ordinary {s['ordinary_corrections']}), hold {s['hold_min_median']} min,"
                    f" overnight incr {s['overnight_incremental_R']:+.2f}, post-TP1 overnight incr {s['post_tp1_overnight_incremental_R']:+.2f},"
                    f" adverse gaps {s['adverse_gap_R']:.2f}, stressed friction {s['stress_cost_R']:.2f}R (base {s['base_cost_R']:.2f}R)")
        # overlapping management events (not mutually exclusive)
        ev = {"held overnight before TP1": d.overnight_pre_tp1, "held overnight at any point": d.overnight_any, "adverse stop gap": d.adverse_gap_R > 0,
              "scheduled (3-session) exit portion": d.scheduled_exit, "TP2 reached": d.tp2, "TP3 reached": d.tp3,
              "runner stopped, TP later traded (premature)": d.premature_runner > 0, "initial stop: structural failure": d.structural_failure.eq(True),
              "initial stop: ordinary correction": d.initial_stop & d.structural_failure.eq(False)}
        cats[bk]["_events"] = {k: {"n": int(v.sum()), "net_R": round(float(d.net_R[v].sum()), 2), "by_category": d[v].category.value_counts().to_dict()}
                               for k, v in ev.items()}
        say(f"  overlapping events [{bk}]:", json.dumps({k: (v["n"], v["net_R"]) for k, v in cats[bk]["_events"].items()}))
        say(f"  whole-trade net vs incremental overnight [{bk}]: trades held overnight {int(d.overnight_any.sum())}, whole-trade net {d.net_R[d.overnight_any].sum():+.2f}R,"
            f" incremental vs flattening at the entry-session close {d.overnight_incremental_R.sum():+.2f}R")
    res["categories"] = cats

    # ============================================================ 3. reserved-session exits (reported separately)
    rs = set(pd.DatetimeIndex(reserved).date)
    rx = {}
    for bk, d in feats.items():
        dd = d[[pd.Timestamp(t, tz="UTC").tz_convert("America/New_York").date() in rs for t in d.exit_t]]
        rx[bk] = dd[["instrument", "opp", "session", "category", "net_R"]].to_dict("records")
        say(f"exits on reserved sessions [{bk}]:", rx[bk], "| net excluding them:", round(d.net_R.sum() - dd.net_R.sum(), 2))
    res["reserved_session_exits"] = rx
    (out / "results.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    (out / "audit.txt").write_text("\n".join(txt) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
