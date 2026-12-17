"""Direct-5m breakout (D5) pre-specification feasibility: activation and geometry counts ONLY.

Outcome-blind: no exit, no P&L, no MFE/MAE, no trade ledger is read. It counts how often a completed 5m
candle would qualify as a direct breakout of a significant level under the draft D5 rules, and what
planned risk the preserved 15m structural stop would give. Purpose: show before any evaluation whether
the draft rules can activate at all (lesson of V4's inert mechanisms). Development data SPY/QQQ 2016-2021
only, through b1v2.prepare (reserved-session mask preserved). Run from research/asps/source."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import b1v2 as B

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
COST_STRESS = 0.04


def scan(R, X, f, mask, sym):
    cx = X["cx"]
    C, A = cx["C"].to_numpy(float), cx["A"].to_numpy(float)
    e5, e9, e20 = (cx[k].to_numpy(float) for k in ("e5", "e9", "e20"))
    warm, st15 = cx["warm"].to_numpy(bool), cx["st15"].to_numpy()
    st1h, al1h = cx["st1h"].to_numpy(), cx["al1h"].to_numpy(int)
    t15 = cx["t"].to_numpy()
    Z, TL = X["zones"], X["tl"][1]
    buf, ss = R["structure"]["break_buffer_atr"], R["areas"]["significant_strength"]
    dup = R["families"]["A"]["duplicate_level_bars"]
    O5, H5, L5, C5, end5 = f["O5"], f["H5"], f["L5"], f["C5"], f["end5"]
    kk = np.searchsorted(t15, end5, "left")           # 15m bar containing the 5m candle
    rows, recent = [], []
    W0, W1 = (int(x.split(":")[0]) * 60 + int(x.split(":")[1]) for x in R["session"]["decision_window"])
    for b in range(1, len(C5)):
        k = int(kk[b])
        q = k - 1
        if q < 1 or k >= len(t15) or not mask[k]:
            continue
        a = A[q]
        if not np.isfinite(a):
            continue
        lv = [(z[1], "zone", z[2]) for z in Z[q] if z[2] >= ss]
        if np.isfinite(TL[q]):
            lv.append((TL[q], "trendline", 0.0))
        for edge, kind, s in lv:
            thr = edge + buf * a
            if not (C5[b] >= thr and C5[b - 1] < thr and C[q] < thr):
                continue
            recent = [r for r in recent if q - r[1] < dup]
            if any(abs(edge - r[0]) <= 0.25 * a for r in recent):
                continue                                   # one opportunity per level (duplicate prevention)
            recent.append((edge, q))
            rng = H5[b] - L5[b]
            body = (C5[b] - O5[b]) / rng if rng > 0 else 0.0
            loc = (C5[b] - L5[b]) / rng if rng > 0 else 0.0
            stop = edge - 0.25 * a - R["risk"]["stop_buffer_atr"] * a
            close = C5[b]
            risk = close + 0.02 - stop
            et = pd.Timestamp(int(end5[b]), tz="UTC").tz_convert("America/New_York")
            rows.append({
                "instrument": sym, "b": b, "q": q, "year": et.year, "tod": et.hour * 60 + et.minute,
                "kind": kind, "edge": edge, "atr": a,
                "candle_ok": bool(rng > 0 and body >= .3 and loc > .5),
                "mom_ok": bool(not warm[q] and e5[q] > e9[q]),
                "disp_ok": bool(close - e20[q] >= 0.5 * a),
                "consol": bool(st15[q] == "consolidation"),
                "h1_reject": bool(st1h[q] == "bearish" and al1h[q] == -1),
                "close_above_edge_atr": (close - edge) / a,
                "range_atr": rng / a,
                "risk_atr": risk / a, "risk_usd": risk,
                "natural_ok": bool(close - stop > a and close - stop >= max(R["risk"]["stop_floor_atr"] * a,
                                                                           R["risk"]["stop_floor_usd"])),
                "floor_ok": bool(close - stop >= max(R["risk"]["stop_floor_atr"] * a, R["risk"]["stop_floor_usd"])),
                "cost_share": COST_STRESS / risk,
                "a0_same_bar": bool(C[k] >= thr),
                "cap_ok": bool(risk <= R["risk"]["stop_cap_atr"]["swing"] * a),
                "room_ok": bool(not any(z[0] > close and z[2] >= ss and z[0] - (close + 0.02) < risk for z in Z[q])),
                "window_ok": bool(W0 <= et.hour * 60 + et.minute <= W1),          # the containing 15m bar also closes beyond (A0 breakout bar)
            })
    return rows


def main():
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    print("TREND labels", sorted(set(P["SPY"][0]["cx"]["st1h"])))
    out = []
    for sym, (X, m, opps, mask) in P.items():
        out += scan(R, X, FIVE[sym], mask, sym)
    d = pd.DataFrame(out)
    d.to_csv(HERE / "evidence/d5_feasibility/candidates.csv.gz", index=False)
    g = d.candle_ok & d.mom_ok & d.disp_ok & ~d.consol & ~d.h1_reject
    s = {"raw_level_crossings": len(d), "pass_candle": int(d.candle_ok.sum()), "pass_all_entry_gates": int(g.sum())}
    e = d[g & d.window_ok & d.cap_ok & d.room_ok]
    s["pass_entry_gates_window_cap_room"] = len(e)
    s["ext_terciles_gated"] = e.close_above_edge_atr.quantile([1/3, 2/3]).round(3).to_dict()
    for nm, sub in (("all_gated", e), ("natural_ok", e[e.natural_ok]), ("floor_ok_only", e[e.floor_ok & ~e.natural_ok])):
        s[nm] = {"n": len(sub), "by_year": sub.year.value_counts().sort_index().to_dict(),
                 "close_above_edge_atr_q": sub.close_above_edge_atr.quantile([.1, .25, .5, .75, .9]).round(3).to_dict(),
                 "risk_atr_med": round(float(sub.risk_atr.median()), 3) if len(sub) else None,
                 "risk_usd_med": round(float(sub.risk_usd.median()), 3) if len(sub) else None,
                 "cost_share_ge10": int((sub.cost_share >= .10).sum()),
                 "a0_same_bar": int(sub.a0_same_bar.sum())}
    s["natural_ok_and_ext_le_0.5"] = int((e.natural_ok & (e.close_above_edge_atr <= .5)).sum())
    s["gated_ext_le_0.5"] = int((e.close_above_edge_atr <= .5).sum())
    s["cost_share_by_year_median_floor_ok"] = e[e.floor_ok].groupby("year").cost_share.median().round(3).to_dict()
    (HERE / "evidence/d5_feasibility/summary.json").write_text(json.dumps(s, indent=1, default=str))
    print(json.dumps(s, indent=1, default=str))


if __name__ == "__main__":
    sys.exit(main())
