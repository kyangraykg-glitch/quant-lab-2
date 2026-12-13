"""Phase 1 evidence review (descriptive, existing ledgers only; no new rule is simulated here).

1. Setup A entry timing in the V2 ledger (decision bar relative to the breakout bar).
2. Recognition-time redundancy of the inherited breakout filters (outcome-blind counts).
3. Structural classification of the existing stop-outs (V2 Setup A, Stage 1 M1 Setup B), ex-post:
     genuine_invalidation  target price not regained before the original deadline
     ordinary_penetration  regained, and no completed 15m close below the structural reference I before the regain
     stop_placement        regained after 15m close(s) below I, while an existing deeper structure held
                           (A: pre-break 15m swing low; B: lower edge of a significant zone containing I)
     premature_entry       regained only after price broke every known deeper reference (or none existed)
Run from research/asps/source with the Phase 1 PYTHONPATH."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
V2 = ASPS / "b1v2/evidence/run/primary"
SWING_LOOKBACK = 26     # APv1 FROZEN_SPEC §3 pre-break swing (the B1 Family A duplicate-level window)


def deadline(R, m, e):
    s = int(m["sid"][e])
    return int(m["flat"][min(s + R["session"]["swing_sessions"] - 1, len(m["flat"]) - 1)])


def prebreak_swing(a, k):
    """APv1 B swing: latest confirmed 15m fractal low formed before bar k (confirmed <= k, within 26 bars),
    not broken by any low since. None if absent."""
    le, lc, lp = a["le"], a["lc"], a["lp"]
    for idx in np.flatnonzero((lc <= k) & (le < k) & (le >= k - SWING_LOOKBACK))[::-1]:
        e, p = int(le[idx]), float(lp[idx])
        if a["L"][e + 1:k + 1].min() >= p if e + 1 <= k else True:
            return p
    return None


def zone_edge(Z, I, ss):
    """Lower edge of the significant zone(s) containing I (lowest such edge), None if I is not inside one."""
    if not len(Z):
        return None
    hit = (Z[:, 2] >= ss) & (Z[:, 0] <= I) & (I <= Z[:, 1])
    return float(Z[hit, 0].min()) if hit.any() else None


def classify(R, P, r, deeper):
    X, m, _, _ = P[r.instrument]
    t15, C15 = X["cx"]["t"].to_numpy(), X["cx"]["C"].to_numpy()
    dl = deadline(R, m, int(r.e))
    k0 = int(r.xi) + 1
    hit = np.flatnonzero(m["high"][k0:dl + 1] >= r.target + .01) if k0 <= dl else np.array([], int)
    regained = len(hit) > 0
    kt = k0 + int(hit[0]) if regained else dl
    low = float(m["low"][int(r.e):kt + 1].min())
    w = (t15 > r.fill_ns) & (t15 <= m["t"][kt])
    closes_below_I = int((C15[w] < r.I).sum())
    pre = float((m["high"][int(r.e):int(r.xi) + 1].max() - r.fill) / r.risk)
    if not regained:
        cls = "genuine_invalidation"
    elif closes_below_I == 0:
        cls = "ordinary_penetration"
    elif deeper is not None and low > deeper:
        cls = "stop_placement"
    else:
        cls = "premature_entry"
    return {"instrument": r.instrument, "opp": r.opp, "decision_et": pd.Timestamp(int(r.t), tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M"),
            "why": r.why, "net_R": round(float(r.net_R), 4), "class": cls, "regained_target": regained,
            "minutes_to_stop": int((m["t"][int(r.xi)] - r.fill_ns) // 60e9),
            "minutes_stop_to_regain": int((m["t"][kt] - m["t"][int(r.xi)]) // 60e9) if regained else None,
            "pre_stop_mfe_R": round(pre, 3), "low_before_regain_below_stop_atr": round(float((r.stop - low) / r.atr), 3),
            "closes15_below_I_before_regain": closes_below_I, "stop_minus_I_atr": round(float((r.I - r.stop) / r.atr), 3),
            "deeper_ref": deeper, "deeper_below_stop_atr": None if deeper is None else round(float((r.stop - deeper) / r.atr), 3),
            "stop_atr": round(float((r.fill - r.stop) / r.atr), 3)}


def main(out):
    import b1v2 as B
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    ss = R["areas"]["significant_strength"]
    res = {}
    # ---- 1. A entry timing
    A = pd.read_csv(V2 / "A_setup/trades.csv.gz")
    A["k"] = A.opp.str.split(":").str[1].astype(int)
    A["delay_15m_bars"] = A.jd - A.k
    g = A.groupby(np.where(A.delay_15m_bars == 1, "first bar after breakout", "later bars"))
    res["A_entry_timing"] = {k: {"n": int(len(x)), "win_rate": round(float((x.net_R > 0).mean()), 3),
                                 "net_R": round(float(x.net_R.sum()), 2), "net_per_trade": round(float(x.net_R.mean()), 3)}
                             for k, x in g}
    # ---- 2. inherited filters at recognition time (outcome-blind)
    rows = []
    for sym, (X, m, opps, mask) in P.items():
        cx = X["cx"]
        a = B.arrays15(X, mask)
        f = FIVE[sym]
        from strategy import pa
        for o in opps:
            if o["fam"] != "A" or o["d"] != 1 or not o["rows"] or o["rows"][0][3] != "immediate" or not mask[o["j0"]]:
                continue
            k = o["j0"]
            if k + 1 >= len(cx):
                continue
            c = pa.candle(cx, k, 1)
            T, I = o["rows"][0][1], o["rows"][0][2]
            lo, hi = np.searchsorted(f["end5"], a["t15"][k], "right"), np.searchsorted(f["end5"], a["t15"][k + 1], "right")
            c5 = f["C5"][lo:hi]
            above = np.flatnonzero(c5 > T)
            first = lo + int(above[0]) if len(above) else None
            stop = I - R["risk"]["stop_buffer_atr"] * a["A"][k]
            rows.append({"instrument": sym, "k": k, "accepted_break_candle": bool(c["body"] >= .3 and c["close_loc"] > .5),
                         "mom15_at_k": bool(cx["e5"].iat[k] > cx["e9"].iat[k]),
                         "disp_at_k": bool(cx["C"].iat[k] - cx["e20"].iat[k] >= .5 * cx["A"].iat[k]),
                         "consolidation_at_k": cx["st15"].iat[k] == "consolidation",
                         "five_close_above_T_in_3": first is not None,
                         "five_ext_ok": bool(first is not None and f["C5"][first] - T <= .5 * a["A"][int(f["q5"][first])]),
                         "five_risk_gt_1atr": bool(first is not None and f["C5"][first] - stop > a["A"][int(f["q5"][first])]),
                         "close_k_minus_stop_atr": float((a["C"][k] - stop) / a["A"][k]),
                         "prebreak_swing_exists": prebreak_swing(a, k) is not None,
                         "prebreak_swing_below_stop_atr": (stop - prebreak_swing(a, k)) / a["A"][k] if prebreak_swing(a, k) is not None else np.nan})
    rec = pd.DataFrame(rows)
    rec.to_csv(out / "A_recognition_features.csv.gz", index=False)
    acc = rec[rec.accepted_break_candle]
    res["A_recognition_outcome_blind"] = {
        "immediate_breakouts_unmasked": int(len(rec)), "accepted_break_candle": int(len(acc)),
        "among_accepted": {c: round(float(acc[c].mean()), 3) for c in ("mom15_at_k", "disp_at_k", "consolidation_at_k",
                                                                         "five_close_above_T_in_3", "five_ext_ok", "five_risk_gt_1atr",
                                                                         "prebreak_swing_exists")},
        "close_k_minus_stop_atr_quantiles": acc.close_k_minus_stop_atr.quantile([.1, .25, .5, .75, .9]).round(3).to_dict(),
        "prebreak_swing_below_stop_atr_quantiles": acc.prebreak_swing_below_stop_atr.quantile([.1, .25, .5, .75, .9]).round(3).to_dict()}
    # ---- 3. stop-out classification
    cls = []
    for r in A[A.why.isin(["stop", "stop_gap"])].itertuples():
        X, _, _, mask = P[r.instrument]
        a = B.arrays15(X, mask)
        cls.append({"setup": "A", **classify(R, P, r, prebreak_swing(a, int(r.k)))})
    Bm1 = pd.read_csv(HERE / "evidence/stage1/trades_M1.csv.gz")
    for r in Bm1[Bm1.why.isin(["stop", "stop_gap"])].itertuples():
        X = P[r.instrument][0]
        q = int(X["cx"]["t"].searchsorted(r.t, "right")) - 1
        cls.append({"setup": "B", **classify(R, P, r, zone_edge(X["zones"][q], r.I, ss))})
    cls = pd.DataFrame(cls)
    cls.to_csv(out / "stopout_classification.csv", index=False)
    res["stopouts"] = {s: {"n": int(len(x)), "classes": x["class"].value_counts().to_dict(),
                           "regained_target": int(x.regained_target.sum()),
                           "median_pre_stop_mfe_R": round(float(x.pre_stop_mfe_R.median()), 3),
                           "median_minutes_to_stop": float(x.minutes_to_stop.median()),
                           "median_stop_atr": float(x.stop_atr.median()),
                           "deeper_ref_exists": int(x.deeper_ref.notna().sum())} for s, x in cls.groupby("setup")}
    (out / "review.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE / "evidence/phase1_review")
