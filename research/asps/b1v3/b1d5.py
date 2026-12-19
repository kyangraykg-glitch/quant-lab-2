"""B1 D5: direct 5m breakout entry (B1_D5_SPEC.md, Option B approved by the owner 2026-12-19).

A completed 5m candle that is the first close beyond a significant level (break buffer on the last completed 15m ATR)
is its own confirmation. Everything else is the frozen B1 V3 A0 x R3 path:
  - levels: zones Z[q] (strength >= significant) and the 1H falling trendline TL[q], q = last completed 15m bar;
  - candle quality, EMA momentum, displacement, consolidation and the 1H-against rejection: A0's rules on bar q;
  - extension: A0's max_extension_atr, measured from the level (D5 has no prior breakout bar T);
  - plan: capped.capped_plan with ONLY the natural-minimum clause "close - stop <= ATR" removed (natrisk.capped_plan_n):
    structural stop I - 0.05 ATR with I = edge - 0.25 ATR, the $0.20 / 0.4 ATR floor, the swing cap, the room rule,
    the 0.25R entry cap and the anchor are unchanged;
  - execution, R3 management, overnight rules, portfolio constraints: b1v2.replay under rev.managed("R3"), unchanged.

decide() is a pure function of arrays: at 5m candle b it reads 5m bars <= b and 15m quantities at q = k - 1 only,
where k is the 15m bar containing b. Run from research/asps/source with the b1v3 PYTHONPATH."""
from __future__ import annotations

import contextlib

import numpy as np

import natrisk as N

SETUP = "D5"
OPP_PREFIX = "D5+1"


def arrays(X, mask, R):
    cx = X["cx"]
    return {"t15": cx["t"].to_numpy(), "C": cx["C"].to_numpy(float), "A": cx["A"].to_numpy(float),
            "e5": cx["e5"].to_numpy(float), "e9": cx["e9"].to_numpy(float), "e20": cx["e20"].to_numpy(float),
            "warm": cx["warm"].to_numpy(bool), "st15": cx["st15"].to_numpy(), "st1h": cx["st1h"].to_numpy(),
            "al1h": cx["al1h"].to_numpy(int), "session": cx["session"].to_numpy(), "last": cx["last"].to_numpy(bool),
            "mask": np.asarray(mask, bool), "Z": X["zones"], "TL": np.asarray(X["tl"][1], float)}


def context_type(st1h, al1h):
    """V4 spec 3.2 breakout types from the 1H state at q (recorded, never a filter)."""
    if st1h == "bearish":
        return "transition" if al1h != -1 else "rejected (1h against)"
    return "trend expansion" if st1h == "bullish" else "range expansion"


def decide(a, f, R, sym):
    """-> (candidate ledger rows, intents). One row per recognised opportunity (first 5m close beyond the threshold of a
    level that is not a duplicate); an intent only if every candle, momentum, context and extension rule passes."""
    buf = R["structure"]["break_buffer_atr"]
    ss = R["areas"]["significant_strength"]
    dup = R["families"]["A"]["duplicate_level_bars"]
    ext = R["entry"]["max_extension_atr"]
    disp = 0.5                                               # rules_v3 displacement.min_e20_atr (A0, inherited)
    t15, C, A = a["t15"], a["C"], a["A"]
    O5, H5, L5, C5, end5 = f["O5"], f["H5"], f["L5"], f["C5"], f["end5"]
    kk = np.searchsorted(t15, end5, "left")                  # 15m bar containing the 5m candle (its end >= end5)
    rows, intents, recent = [], [], []
    for b in range(1, len(C5)):
        k = int(kk[b])
        q = k - 1
        if q < 1 or k >= len(t15) or not a["mask"][k]:
            continue
        atr = A[q]
        if not np.isfinite(atr):
            continue
        lv = [(float(z[1]), "zone", float(z[2])) for z in a["Z"][q] if z[2] >= ss]
        if np.isfinite(a["TL"][q]):
            lv.append((float(a["TL"][q]), "trendline", 0.0))
        for edge, kind, strength in lv:
            thr = edge + buf * atr
            if not (C5[b] >= thr and C5[b - 1] < thr and C[q] < thr):
                continue
            recent = [r for r in recent if q - r[1] < dup]
            if any(abs(edge - r[0]) <= 0.25 * atr for r in recent):
                continue                                     # duplicate: the level is consumed for dup 15m bars
            recent.append((edge, q))
            rng = H5[b] - L5[b]
            close = float(C5[b])
            why = None
            if not (rng > 0 and (close - O5[b]) / rng >= .3 and (close - L5[b]) / rng > .5):
                why = "breakout candle not accepted"
            elif a["st1h"][q] == "bearish" and a["al1h"][q] == -1:
                why = "rejected: 1h structure and EMA against"
            elif a["warm"][q] or not a["e5"][q] > a["e9"][q]:
                why = "no momentum"
            elif not close - a["e20"][q] >= disp * atr:
                why = "no displacement"
            elif a["st15"][q] == "consolidation":
                why = "consolidation"
            elif close - edge > ext * atr:
                why = "extended beyond the level"
            oid = f"{OPP_PREFIX}:{k}:{edge:.2f}"
            row = {"instrument": sym, "opp": oid, "b": b, "k": k, "q": q, "t": int(end5[b]), "edge": edge, "area": kind,
                   "strength": strength, "atr": float(atr), "close": close, "close_above_edge_atr": (close - edge) / atr,
                   "body": (close - O5[b]) / rng if rng > 0 else None, "close_loc": (close - L5[b]) / rng if rng > 0 else None,
                   "range_atr": rng / atr, "e20_dist_atr": (close - a["e20"][q]) / atr,
                   "type": context_type(a["st1h"][q], a["al1h"][q]), "gate": why or "intent"}
            rows.append(row)
            if why:
                continue
            intents.append({"instrument": sym, "opp": oid, "fam": "A", "setup": SETUP, "setup_note": "d5",
                            "j": q, "jd": q, "T": float(H5[b]), "I": edge - 0.25 * atr, "t": int(end5[b]),
                            "session": a["session"][k], "trigger_close": close, "atr": float(atr), "arm_atr": float(atr),
                            "last_bar": bool(a["last"][k]), "edge": edge, "b5": b, "k": k, "type": row["type"],
                            "area": kind})
    return rows, intents


def intents_d5(R, P, FIVE):
    rows, intents = [], []
    for sym, (X, _, _, mask) in P.items():
        r, i = decide(arrays(X, mask, R), FIVE[sym], R, sym)
        rows += r
        intents += i
    intents.sort(key=lambda r: (r["t"], r["instrument"], r["opp"]))
    return rows, intents


def plan_d5(r, R, zones, contract):
    """capped.capped_plan without the natural clause (natrisk.capped_plan_n)."""
    return N.capped_plan_n(R, zones, r["trigger_close"], r["atr"], r["I"], contract, True)


@contextlib.contextmanager
def configuration_d5():
    """b1v2.plan_for -> plan_d5 for D5 rows (any other row: the original). Enter BEFORE rev.managed."""
    import b1v2 as B
    orig = B.plan_for

    def plan(r, R, zones, contract):
        return plan_d5(r, R, zones, contract) if r.get("setup") == SETUP else orig(r, R, zones, contract)
    B.plan_for = plan
    try:
        yield
    finally:
        B.plan_for = orig
