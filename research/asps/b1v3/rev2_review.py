"""B1 V3 selective EMA restoration: corrective review over existing evidence (no new configuration outcomes).
Part A re-runs the already-evaluated R3 setup book (A0 entries) only to recover per-portion stops and stop-event logs
(checked equal to the committed ledger) and classifies runner paths. Part B uses outcome-blind decision counts and
existing ledgers. Run from research/asps/source: python ../b1v3/rev2_review.py ../b1v3/evidence/restoration_review"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import phase1 as P1  # noqa: E402
import rev  # noqa: E402

MIN = rev.MIN
EPS = 1e-9


def intents_drop(R, R3, P, drop):
    """A0 intents with only the named EMA gates removed ('cons' = 15m EMA-classifier consolidation state).
    Outcome-blind: decision rows only, no fills. Implemented by filtering rev.intents(ema_gates=False) flags,
    which records every flag at each candidate row; the first qualifying row per opportunity is kept, as in A0."""
    rows, _ = rev.intents(R, R3, P, False)
    out = []
    for r in rows:
        ok = (not r["ema_warm"]) and r["ema_mom"] and r["ema_disp"] and ("cons" in drop or not r["ema_st15_cons"])
        if ok:
            out.append(r)
    return out


def classify_runner(m, cx, r, p, k_set, ref, end):
    """Ex-post path class of a runner portion that exited by stop/stop_gap after a raised stop."""
    t15, C15 = cx["t"].to_numpy(), cx["C"].to_numpy(float)
    xi = p["xi"]
    hit = np.flatnonzero(m["high"][xi + 1:end] >= p["tp"] + .01)
    t_hit = int(m["t"][xi + 1 + hit[0]]) if len(hit) else int(m["t"][end])
    lo_i = int(np.searchsorted(t15, int(m["t"][xi]), "left"))
    hi_i = int(np.searchsorted(t15, t_hit, "right"))
    broke = bool((C15[lo_i:hi_i] < ref - EPS).any())
    j_stop = int(np.searchsorted(t15, int(m["t"][xi]), "left"))          # 15m bar containing the stop minute
    in_bar = bool(j_stop < len(C15) and C15[j_stop] < ref - EPS)
    base = "genuine_structural_failure" if broke else ("ordinary_correction_then_target" if len(hit) else "no_close_break_no_target")
    return base, in_bar, bool(len(hit))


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
    txt = []
    say = lambda *a: (txt.append(" ".join(str(x) for x in a)), print(*a, flush=True))

    # ================================================================ Part A: R3 runner paths (existing config)
    legs = {}
    with rev.managed("R3", legs, sym_of, refs):
        tr, led = B.replay(R, P, C, ia, pre, False)
    x = P1.diagnostics(tr, P, C)
    saved = pd.read_csv(HERE / "evidence/revisions/R3_setup_trades.csv.gz", float_precision="round_trip")
    same = len(saved) == len(x) and all((saved[c].to_numpy() == x[c].to_numpy()).all() for c in P1.COLS)
    say("R3 setup re-run equals committed ledger:", same)
    assert same
    slip, cost = C.market_exit_slippage_per_share, C.stress_round_trip_per_share
    rows, prows = [], []
    for r in x.itertuples():
        Pp, log = legs[r.instrument, r.e]
        X, m = P[r.instrument][0], P[r.instrument][1]
        cx = X["cx"]
        s = int(m["sid"][r.e])
        end = int(m["flat"][min(s + R["session"]["swing_sessions"] - 1, len(m["flat"]) - 1)])
        kb = int(str(r.opp).split(":")[1])
        buf = R["risk"]["stop_buffer_atr"] * r.atr
        n = len(Pp)
        hit = [str(p["why"]).startswith("target") for p in Pp]
        # quantity-weighted giveback: sum_i w_i * (max high from entry to portion exit - portion exit price) / rho
        gb = sum(p["w"] * max(0.0, m["high"][r.e:p["xi"] + 1].max() - p["px"]) / r.risk for p in Pp)
        rec = {"instrument": r.instrument, "opp": r.opp, "year": pd.Timestamp(r.session).year, "n": n, "net_R": r.net_R,
               "tp1": hit[0], "tp2": hit[1] if n > 1 else None, "tp3": hit[2] if n > 2 else None, "giveback_w_R": gb,
               "same_min_tp1_tp2": bool(n > 1 and hit[0] and hit[1] and Pp[0]["xi"] == Pp[1]["xi"])}
        for l in log:
            a = l["after"]
            k = l["k"]
            t0 = int(m["t"][k])
            r15, r5 = refs[r.instrument].ref15(kb, t0)[0], refs[r.instrument].ref5(kb, t0)[0]
            wr, realized = l["remaining_w"], l["realized_R"]
            need = 0.0 if a == "TP1" else None
            # minimum stop meeting the protection requirement (TP1: protected > 0)
            s_min = r.fill + slip + (cost / r.risk - realized) * r.risk / wr if a == "TP1" else None
            rec.update({f"{a}_k": k, f"{a}_source": l["source"], f"{a}_stop": l["stop"], f"{a}_protected_R": l["protected_R"],
                        f"{a}_realized_R": realized, f"{a}_remaining_w": wr, f"{a}_remaining_risk_R": l["remaining_risk_R"],
                        f"{a}_ref15_atr_below_low": (m["low"][k] - (r15 - buf)) / r.atr if r15 is not None else None,
                        f"{a}_ref5_atr_below_low": (m["low"][k] - (r5 - buf)) / r.atr if r5 is not None else None,
                        f"{a}_smin_atr_below_low": (m["low"][k] - s_min) / r.atr if s_min is not None else None,
                        f"{a}_smin_R_vs_fill": (s_min - r.fill) / r.risk if s_min is not None else None,
                        f"{a}_bars15_since_breakout": int(np.searchsorted(cx["t"].to_numpy(), t0, "right")) - 1 - kb})
        # runner portions
        for i, p in enumerate(Pp[1:], 1):
            why = p["why"]
            d = {"instrument": r.instrument, "opp": r.opp, "portion": f"TP{i + 1}", "why": why, "w": p["w"],
                 "R": (p["px"] - r.fill) / r.risk, "after_tp1": rec.get("TP1_source")}
            if why in ("stop", "stop_gap") and p["stop"] > r.stop + EPS:
                ref = p["stop"] + buf
                d["class"], d["close_below_in_stop_bar"], d["target_later"] = classify_runner(m, cx, r, p, None, ref, end)
                d["stop_room_atr"] = None
                src_k = rec.get("TP2_k") if (i == 2 and rec.get("TP2_stop") == p["stop"]) else rec.get("TP1_k")
                d["room_atr_at_activation"] = (m["low"][src_k] - p["stop"]) / r.atr if src_k is not None else None
                d["minutes_after_activation"] = int(p["xi"] - src_k) if src_k is not None else None
            elif why in ("stop", "stop_gap"):
                d["class"] = "original_stop (before TP1)"
            elif why == "runner_closed_no_valid_stop":
                h = np.flatnonzero(m["high"][p["xi"]:end] >= p["tp"] + .01)
                stop_hit = np.flatnonzero(m["low"][p["xi"]:end] <= r.stop)
                later = len(h) and (not len(stop_hit) or h[0] < stop_hit[0])
                d["class"] = "closed_then_target" if later else ("closed_then_original_stop" if len(stop_hit) else "closed_neither")
                # path facts before the later target (or window end): lowest low vs the protection floor
                k1 = rec["TP1_k"]
                floor = r.fill + slip + (cost / r.risk - rec["TP1_realized_R"]) * r.risk / rec["TP1_remaining_w"]
                upto = p["xi"] + (h[0] if len(h) else end - p["xi"])
                d["low_before_target_vs_floor_atr"] = (m["low"][k1 + 1:upto + 1].min() - floor) / r.atr
                d["floor_atr_below_tp1_low"] = (m["low"][k1] - floor) / r.atr
                d["closure_reason"] = rec["TP1_source"]
            else:
                d["class"] = why
            prows.append(d)
        rows.append(rec)
    T = pd.DataFrame(rows)
    PR = pd.DataFrame(prows)
    T.to_csv(out / "r3_trade_events.csv.gz", index=False)
    PR.to_csv(out / "r3_runner_portions.csv.gz", index=False)

    say("\n== A. R3 runner review (setup book, A0 entries, 153 trades)")
    t1 = T[T.tp1 & (T.n >= 2)]
    say("trades with TP1 and >=2 targets:", len(t1), "| same-minute TP1+TP2:", int(T.same_min_tp1_tp2.sum()))
    src = t1.TP1_source.fillna("none(same minute)")
    cls = src.where(src.isin(["15m", "5m", "none(same minute)"]), "closed")
    say("after TP1:", cls.value_counts().to_dict())
    clo = t1[cls == "closed"]
    reasons = Counter()
    for s_ in clo.TP1_source:
        parts = dict(p.split(":") for p in s_.split("|"))
        key = "both_none" if set(parts.values()) == {"none"} else "+".join(f"{k}:{v}" for k, v in parts.items())
        reasons[key] += 1
    say("closure reasons at TP1:", dict(reasons))
    for nn in (2, 3):
        g = t1[t1.n == nn]
        if len(g):
            say(f"n_targets={nn}: protection floor (min stop) vs fill, median R: {g.TP1_smin_R_vs_fill.median():+.3f}; "
                f"floor ATR below TP1-minute low, median: {g.TP1_smin_atr_below_low.median():.2f}")
    for lab, g in (("kept", t1[cls.isin(["15m", "5m"])]), ("closed", clo)):
        say(f"{lab}: 15m ref ATR below TP1-min low median {g.TP1_ref15_atr_below_low.median():.2f} (n={g.TP1_ref15_atr_below_low.notna().sum()}), "
            f"5m ref {g.TP1_ref5_atr_below_low.median():.2f} (n={g.TP1_ref5_atr_below_low.notna().sum()}), "
            f"15m bars since breakout median {g.TP1_bars15_since_breakout.median()}")
    say("runner portions by class:\n" + PR.groupby(["portion", "class"]).agg(n=("R", "size"), wR=("R", lambda v: 0)).n.to_string())
    st = PR[PR["class"].isin(["genuine_structural_failure", "ordinary_correction_then_target", "no_close_break_no_target"])]
    if len(st):
        say("raised-stop exits: room at activation (ATR) median by class:",
            st.groupby("class").room_atr_at_activation.median().round(2).to_dict(),
            "| minutes from activation to exit median:", st.groupby("class").minutes_after_activation.median().to_dict())
    say("quantity-weighted giveback (R): all trades median", round(T.giveback_w_R.median(), 3), "sum", round(T.giveback_w_R.sum(), 2),
        "| TP1 trades median", round(T[T.tp1].giveback_w_R.median(), 3), "sum", round(T[T.tp1].giveback_w_R.sum(), 2))
    say("realized R at TP1 (median by n):", T[T.tp1].groupby("n").TP1_realized_R.median().round(3).to_dict(),
        "| remaining risk after TP1 median:", round(T.TP1_remaining_risk_R.median(), 3),
        "| after TP2:", round(T.TP2_remaining_risk_R.median(), 3) if "TP2_remaining_risk_R" in T else None)

    # perturbation with structural feature regeneration (15m fractals recomputed from perturbed 15m bars)
    ev = [(r.instrument, int(r.TP1_k), str(r.opp)) for r in T.itertuples() if isinstance(r.TP1_source, str)]
    rng = np.random.default_rng(13)
    samp = [ev[i] for i in rng.choice(len(ev), min(40, len(ev)), replace=False)]
    unchanged = 0
    for sym, k, opp in samp:
        X, m = P[sym][0], P[sym][1]
        t0 = int(m["t"][k])
        kb = int(opp.split(":")[1])
        cx = X["cx"].copy()
        cut = cx["t"].to_numpy() > t0
        for c in ("H", "L", "C"):
            v = cx[c].to_numpy(float).copy()
            v[cut] = np.where(c == "H", 1e6, 1.0) if c != "C" else 1.0
            cx[c] = v
        fn = R["internal"]["fractal_n"]
        hi, lo = fractal_idx(pd.DataFrame({"high": cx["H"].to_numpy(), "low": cx["L"].to_numpy()}), fn)
        frac = {1: (hi, hi + fn, cx["H"].to_numpy()[hi]), -1: (lo, lo + fn, cx["L"].to_numpy()[lo])}
        f = dict(FIVE[sym])
        c5 = f["end5"] > t0
        for c in ("H5", "L5", "C5", "O5"):
            f[c] = np.where(c5, 1.0, f[c])
        rf = rev.Refs({**X, "cx": cx, "frac": frac}, f, lows5(f))
        a = (refs[sym].ref15(kb, t0)[0], refs[sym].ref5(kb, t0)[0])
        b = (rf.ref15(kb, t0)[0], rf.ref5(kb, t0)[0])
        unchanged += int(a == b)
    say(f"perturbation with 15m fractal and 5m swing regeneration: {unchanged}/{len(samp)} TP1 stop events unchanged (both tiers)")

    # ================================================================ Part B: entries (outcome-blind counts + existing ledgers)
    say("\n== B. Entries")
    c1 = intents_drop(R, R3, P, {"cons"})
    key = lambda r: (r["instrument"], r["opp"])
    a0k = {key(r) for r in ia}
    first = {}
    for r in c1:
        first.setdefault(key(r), r)
    new = [r for k_, r in first.items() if k_ not in a0k]
    moved = [r for k_, r in first.items() if k_ in a0k]
    a0first = {}
    for r in ia:
        a0first.setdefault(key(r), r)
    moved_earlier = sum(1 for r in moved if r["t"] < a0first[key(r)]["t"])
    say("Config 1 (A0 minus EMA-classifier consolidation gate), outcome-blind decision counts:")
    say("  opportunities with an intent: A0", len(a0first), "| Config 1", len(first), "| new opportunities", len(new),
        "| A0 opportunities whose first intent moves earlier", moved_earlier)
    say("  new opportunities by year:", dict(Counter(pd.Timestamp(r["session"]).year for r in new)),
        "by instrument:", dict(Counter(r["instrument"] for r in new)))
    # the 21 N1 trades flagged st15_cons (previously observed outcomes, NOT independent)
    n1 = pd.read_csv(HERE / "evidence/revisions/N1_setup_trades.csv.gz")
    r1 = pd.read_csv(HERE / "evidence/revisions/R1_setup_trades.csv.gz")
    add = n1[~n1.set_index(["instrument", "opp"]).index.isin(r1.set_index(["instrument", "opp"]).index)]
    only_cons = add[add.ema_st15_cons.astype(bool) & add.ema_mom.astype(bool) & ~add.ema_warm.astype(bool) & add.ema_disp.astype(bool) & ~add.e1_removed.astype(bool)]
    say("  previously observed (N1, R1 management) trades admitted ONLY by removing the consolidation gate:", len(only_cons),
        "net", round(only_cons.net_R.sum(), 2), "profitable", int((only_cons.net_R > 0).sum()), "-> not independent evidence")

    # redundancy: among A0-recognized rows that close beyond T within extension, gate cross-tabs (outcome-blind)
    allr, _ = rev.intents(R, R3, P, False)
    df = pd.DataFrame(allr)
    df["ema_all"] = (~df.ema_warm) & df.ema_mom & df.ema_disp & (~df.ema_st15_cons)
    say("  candle-accepted rows (EMA-free, A rows):", len(df), "| failing momentum/warm-up:", int(((~df.ema_mom) | df.ema_warm).sum()),
        "| failing displacement:", int((~df.ema_disp).sum()), "| consolidation state:", int(df.ema_st15_cons.sum()),
        "| failing displacement but passing momentum:", int((df.ema_mom & ~df.ema_warm & ~df.ema_disp).sum()),
        "| failing momentum but passing displacement:", int(((~df.ema_mom) & df.ema_disp).sum()))
    # existing ledgers: A0 entries under R3 (same entries in R0-R3)
    a = saved.copy()
    a["year"] = pd.DatetimeIndex(a.session).year
    a["mfe_bucket"] = pd.cut(a.mfe_R, [-1, .25, .5, 1, 100], right=False, labels=["<0.25", "0.25-0.5", "0.5-1", ">=1"])
    say("  A0 (R3 path) MFE buckets (MFE capped at TP1 when the first exit is a target):", a.mfe_bucket.value_counts().sort_index().to_dict())
    say("  never reached +0.25R by year:", a[a.mfe_R < .25].groupby("year").size().to_dict(), "of", a.groupby("year").size().to_dict())
    say("  never reached +0.25R by instrument:", a[a.mfe_R < .25].groupby("instrument").size().to_dict())
    jd = {s: P[s][0]["cx"] for s in P}
    for col in ("st1h", "st4h", "st15"):
        a[col] = [jd[r.instrument][col].iat[int(r.jd)] for r in a.itertuples()]
        g = a.groupby(col).agg(n=("net_R", "size"), net=("net_R", "sum"), tp1=("target_hit", "mean"), lt025=("mfe_R", lambda v: (v < .25).mean()))
        say(f"  A0 by {col} at the trigger bar:\n" + g.round(3).to_string())
    a["minute_of_day"] = [(pd.Timestamp(int(r.fill_ns), tz="UTC").tz_convert("America/New_York").hour * 60 +
                           pd.Timestamp(int(r.fill_ns), tz="UTC").tz_convert("America/New_York").minute) for r in a.itertuples()]
    a["tod"] = pd.cut(a.minute_of_day, [0, 600, 720, 840, 960], labels=["<10:00", "10-12", "12-14", "14-16"])
    say("  A0 by fill time of day:\n" + a.groupby("tod", observed=True).agg(n=("net_R", "size"), net=("net_R", "sum"), tp1=("target_hit", "mean")).round(3).to_string())
    say("  A0 by year x instrument net R:\n" + a.pivot_table(index="year", columns="instrument", values="net_R", aggfunc="sum").round(2).to_string())
    a["ext_q"] = pd.qcut(a.entry_above_T_atr, 3, labels=["low", "mid", "high"])
    say("  A0 by entry extension tercile (premature vs delayed):\n" + a.groupby("ext_q", observed=True).agg(n=("net_R", "size"), net=("net_R", "sum"), tp1=("target_hit", "mean"), med=("entry_above_T_atr", "median")).round(3).to_string())
    same_sess = a.groupby("session").instrument.nunique()
    both = a[a.session.isin(same_sess[same_sess > 1].index)]
    say("  sessions with A0 trades on both SPY and QQQ:", int((same_sess > 1).sum()), "trades", len(both), "net", round(both.net_R.sum(), 2))
    st = PR[PR["class"].isin(["genuine_structural_failure", "ordinary_correction_then_target", "no_close_break_no_target"])]
    say("\nraised-stop exits:", len(st), "| 15m close below the reference in the stop's own bar:", int(st.close_below_in_stop_bar.sum()),
        "| target reached later anyway:", int(st.target_later.sum()),
        "| wick-only stop (no 15m close below in that bar) then target:", int((~st.close_below_in_stop_bar & st.target_later).sum()))
    cl = PR[PR.why == "runner_closed_no_valid_stop"].copy()
    cl["stays_above_floor"] = cl.low_before_target_vs_floor_atr > 0
    say("closed runner portions:", len(cl), "| target later (before original stop):", int((cl["class"] == "closed_then_target").sum()),
        "| of those, path stayed above the protection floor until the target:", int((cl.stays_above_floor & (cl["class"] == "closed_then_target")).sum()),
        "| non-target closures whose path breached the floor:", int((~cl.stays_above_floor & (cl["class"] != "closed_then_target")).sum()))
    cl["reason"] = ["closed_at_TP2_event" if ":" not in s_ else ("both_none" if set(v.split(":")[1] for v in s_.split("|")) == {"none"} else "structure_present")
                    for s_ in cl.closure_reason]
    say("closed portions by reason x path:\n" + cl.groupby(["reason", "class"]).agg(n=("R", "size"), above_floor=("stays_above_floor", "sum")).to_string())
    PR.to_csv(out / "r3_runner_portions.csv.gz", index=False)
    (out / "review.txt").write_text("\n".join(txt) + "\n")
    a.drop(columns=["minute_of_day"]).to_csv(out / "a0_r3_context.csv.gz", index=False)


if __name__ == "__main__":
    main(sys.argv[1])
