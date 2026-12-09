"""Contextual price action for Strategy V3 (definitions: strategy/rules_v3.yaml, section pa).

All measures are direction-normalised (d = +1 long, -1 short) and use only 15m bars closed at or before
bar q. They describe price behaviour *inside an active opportunity*, not standalone patterns:

  candle(cx, q, d)          body strength, close location, range expansion, adverse wick
  acceptance(cx, o, q)      structural breakout (family A): did price hold beyond the broken edge?
  correction(cx, o, q)      trend continuation (family B): correction size vs the impulse, and the recovery
Rules built on them are registered in ENTRY_CHECKS / EXITS (strategy/engine_v3.py applies them)."""
from __future__ import annotations

import numpy as np


def _arr(cx):
    return cx["O"].to_numpy(), cx["H"].to_numpy(), cx["L"].to_numpy(), cx["C"].to_numpy(), cx["A"].to_numpy()


def candle(cx, q, d):
    O, H, L, C, A = _arr(cx)
    rng = H[q] - L[q]
    if not rng > 0:
        return {"body": 0.0, "close_loc": 0.5, "range_atr": 0.0, "adverse_wick": 0.0}
    top, bot = max(O[q], C[q]), min(O[q], C[q])
    return {"body": float((C[q] - O[q]) * d / rng),                                   # +1 full body with the trade
            "close_loc": float((C[q] - L[q]) / rng if d > 0 else (H[q] - C[q]) / rng),   # 1 = close at the favourable extreme
            "range_atr": float(rng / A[q]),
            "adverse_wick": float((H[q] - top) / rng if d > 0 else (bot - L[q]) / rng)}


def acceptance(cx, o, q):
    """Family A: closes from the break bar to q relative to the broken edge."""
    _, _, _, C, A = _arr(cx)
    k, edge, d = int(o["j0"]), float(o["level"]), o["d"]
    rel = (C[k:q + 1] - edge) * d / A[q]
    return {"bars_since_break": int(q - k), "closes_back_inside": int((rel < 0).sum()),
            "min_close_beyond_atr": float(rel.min()), "break_bar": candle(cx, k, d)}


def correction(cx, o, q, lookback=26):
    """Family B: impulse = leg start (extreme of the 26 bars before the leg extreme) to the leg extreme;
    correction = leg extreme to the correction extreme so far; recovery = share of the correction regained by C[q]."""
    _, H, L, C, A = _arr(cx)
    d, i0, P0 = o["d"], int(o["leg_i"]), float(o["leg_px"])
    pre = L[max(0, i0 - lookback):i0 + 1] if d > 0 else H[max(0, i0 - lookback):i0 + 1]
    start = pre.min() if d > 0 else pre.max()
    imp = (P0 - start) * d
    seg = L[i0 + 1:q + 1] if d > 0 else H[i0 + 1:q + 1]
    if not len(seg) or not imp > 0:
        return None
    ic = int(np.argmin(seg) if d > 0 else np.argmax(seg))
    cl = seg[ic]
    depth = (P0 - cl) * d
    return {"impulse_atr": float(imp / A[q]), "depth_atr": float(depth / A[q]), "retrace": float(depth / imp),
            "corr_bars": ic + 1, "recovery": float((C[q] - cl) * d / depth) if depth > 0 else 1.0}


def _p(R3):
    return R3["changes_cycle2"]["acceptance"]


def chk_trigger_close(R3, X, q, d, trig):
    """Temporary: a trigger close in the adverse half of its bar is not yet accepted."""
    if candle(X["cx"], q, d)["close_loc"] <= _p(R3)["min_close_loc"]:
        return "incomplete: trigger bar closed in the adverse half"
    return None


def chk_break_bar(R3, X, opp, ent):
    """Family A: the break bar must show commitment (body and close location)."""
    if opp["fam"] != "A":
        return None
    c = candle(X["cx"], int(opp["j0"]), opp["d"])
    if c["body"] < _p(R3)["min_body"] or c["close_loc"] <= _p(R3)["min_close_loc"]:
        return "rejected: breakout not accepted (weak break bar)"
    return None


ENTRY_CHECKS: dict = {"acceptance": chk_trigger_close}
QUAL_CHECKS: dict = {"acceptance": chk_break_bar}
EXITS: dict = {}
