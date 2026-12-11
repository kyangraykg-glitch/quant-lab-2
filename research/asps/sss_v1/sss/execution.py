"""Execution and management (spec sections 5.3, 6). Normalized prices.

Arrival reuses execution_foundation/model.py `arrival` unchanged (one modeled minute of latency, exactly one
arrival minute IOC, a missing minute cancels, no use of the arrival minute's high/low/close). Its price plan
and EMA exit policy are not used. Exits: stop first on an ambiguous minute; a stop gap fills at the open
minus exit slippage; a target needs a trade-through of $0.01 and fills at the target even on a favorable
gap; no favorable target credit on the entry minute; a fill at or beyond the stop unwinds at the next
observable open. Intraday flat 5 minutes before the actual close; swing at most three trading sessions
counting the entry session. A missing liquidation observation is recorded as unresolved, never fabricated.

Management: M0 fixed stop/target/deadline. M1 adds the applicable completed 1H protected invalidation
(intraday only when the thesis depends on 1H protection, i.e. continuation). M2 adds two profit-protection
branches evaluated only when estimated net liquidation profit is positive at the completed 15m bar.
Accounting: allocated R = (exit - E - fee) / D, actual-entry R = (exit - E - fee) / A, denominators fixed at
the fill, base and stress fees on the same exposure; gross before fees separately."""
from __future__ import annotations

import numpy as np

from . import inherited as INH  # noqa: F401
import model as F  # execution_foundation/model.py (frozen)

from .types import ge, gt, le, lt

MIN = 60 * 10**9


def minute_view(M, d):
    m = M.m1
    nsess = len(M.m1["sess_close"])
    flat_idx = np.searchsorted(m["t"], m["flat_ns"], "left")
    return {"t": m["t"], "open": d * m["open"], "high": d * (m["high"] if d == 1 else m["low"]),
            "low": d * (m["low"] if d == 1 else m["high"]), "close": d * m["close"], "sid": m["sid"],
            "su": np.arange(nsess), "flat": flat_idx}


def deadline_index(M, mv, e, horizon, cfg):
    """Minute index of the scheduled liquidation, or (None, reason)."""
    s0 = int(mv["sid"][e])
    last = s0 if horizon == "intraday" else s0 + cfg["execution"]["swing_sessions"] - 1
    if last >= len(M.m1["flat_ns"]):
        return None, "deadline_beyond_available_sessions"
    k = int(np.searchsorted(mv["t"], M.m1["flat_ns"][last], "left"))
    if k >= len(mv["t"]) or mv["sid"][k] != last or mv["t"][k] >= M.m1["sess_close"][last]:
        return None, "missing_liquidation_observation"
    return k, None


def m1_trigger(M, T1, d, fill_t, end_t, emerging_ref=None):
    """First completed 1H bar after the fill whose close invalidates the applicable own-direction protection.
    For a swing plan anchored on a stored emerging (not formally assigned) 1H reference, the applicable
    reference is that stored one (spec 5.3/6): a completed 1H close strictly through it."""
    if emerging_ref is not None:
        rid, px = emerging_ref
        b = M.tf["1h"]
        for i in range(len(b.C)):
            if fill_t < b.end[i] <= end_t and lt(d * b.C[i], d * px):
                return int(b.end[i]), f"emerging_1h_reference_invalidation:{rid}"
        return None
    for tr in T1.transitions:
        if tr["kind"] == "protection_invalidated" and tr["d"] == d and fill_t < tr["t"] <= end_t:
            return tr["t"], f"protected_1h_invalidation:{tr['ref']}"
    return None


def m2_trigger(E, plan, refs_ahead, fill_t, end_t, fill_E, cfg):
    """Profit-protection branches A (destination interaction) and B (stalled advancement). Returns the first
    (t, reason, detail) whose final condition occurs at a completed 15m bar with positive estimated net
    liquidation profit, else None."""
    b = E.b15
    C, H = E.C, E.H
    slip, fee = cfg["execution"]["market_exit_slippage"], cfg["execution"]["stress_round_trip"]
    ks = [k for k in range(len(C)) if fill_t < b.end[k] <= end_t]
    if not ks:
        return None
    area = plan.get("target_area")
    tA = {"touch": None, "reject": None}
    att = {r: [] for r, _ in refs_ahead}
    warn = {}
    for k in ks:
        profit = C[k] - slip - fill_E - fee
        # branch A
        if area is not None:
            lo = area[0]
            if tA["touch"] is None and ge(H[k], lo):
                tA["touch"] = k
            if tA["touch"] is not None and tA["reject"] is None and lt(C[k], lo):
                tA["reject"] = k
            elif tA["reject"] is not None and k > tA["reject"] and np.isfinite(E.sup_px[k]) \
                    and lt(C[k], E.sup_px[k]) and profit > 0:
                return int(b.end[k]), "M2A_destination_rejection_then_support_break", \
                    {"touch_j": tA["touch"], "reject_j": tA["reject"], "support": E.sup_ref[k].id,
                     "room": plan["target"] - C[k]}
        # branch B
        for rid, r in refs_ahead:
            w = warn.get(rid)
            if w is not None and gt(C[k], w["ext"]):
                warn.pop(rid)
                w = None
            if ge(H[k], r) and le(C[k], r):
                for a1 in reversed(att[rid]):
                    retreat = any(lt(C[q], C[q - 1]) for q in range(a1 + 1, k + 1))
                    if retreat and le(H[k], H[a1]) and (r - C[k]) > (r - C[a1]) + 1e-9:
                        warn[rid] = {"a1": a1, "a2": k, "ext": float(H[a1])}
                        break
                att[rid].append(k)
            w = warn.get(rid)
            if w is not None and k > w["a2"] and profit > 0 and E.ema_known[k] and E.fast[k] < -1e-12:
                sw = [s for s in E.M.swings["15m"] if s.side == -E.d and w["a1"] < s.ext_idx < w["a2"]
                      and s.avail_ns < b.end[k]]
                if sw:
                    s = max(sw, key=lambda s: (s.ext_idx, s.id))
                    if lt(C[k], E.d * s.price):
                        return int(b.end[k]), "M2B_stalled_advancement_support_break", \
                            {"ref": rid, "attempts": (w["a1"], w["a2"]), "support": s.id,
                             "room": plan["target"] - C[k]}
    return None


def simulate_exit(M, mv, e, fill_E, plan, horizon, mgmt, mgmt_t, cfg):
    """Minute loop. mgmt_t: completed-bar time of a management exit decision (submitted next modeled open)."""
    X = cfg["execution"]
    S, T = plan["stop"], plan["target"]
    end, why = deadline_index(M, mv, e, horizon, cfg)
    if end is None:
        return None, None, f"unresolved_{why}", None
    if end <= e:
        return None, None, "unresolved_deadline_not_after_entry", None
    if le(fill_E, S):
        k = e + 1
        if k >= len(mv["t"]) or mv["sid"][k] != mv["sid"][e]:
            return None, None, "unresolved_fill_beyond_stop_no_next_open", None
        return k, float(mv["open"][k]) - X["market_exit_slippage"], "fill_beyond_stop_unwind", None
    due_k = None
    if mgmt_t is not None:
        due_k = int(np.searchsorted(mv["t"], mgmt_t[0] + X["entry_latency_minutes"] * MIN, "left"))
    end_eff = min(end, due_k) if due_k is not None else end
    through = T + X["target_trade_through"]
    for k in range(e, end_eff + 1):
        op = float(mv["open"][k])
        if k > e and le(op, S):
            return k, op - X["market_exit_slippage"], "stop_gap", None
        if k > e and ge(op, through):
            return k, T, "target_gap_capped", None
        if k == end_eff:
            lab = mgmt_t[1] if (due_k is not None and end_eff == due_k and due_k < end) else "deadline"
            return k, op - X["market_exit_slippage"], lab, (mgmt_t[2] if lab != "deadline" and mgmt_t else None)
        if le(float(mv["low"][k]), S):
            return k, S - X["market_exit_slippage"], "stop", None
        if k > e and ge(float(mv["high"][k]), through):
            return k, T, "target", None
    raise AssertionError("unreachable")


def accounting(fill_E, exit_px, plan, cfg):
    X = cfg["execution"]
    cl = X["stress_round_trip"] + X["market_exit_slippage"]
    D = plan["worst_risk_D"]
    A = fill_E - plan["stop"] + cl
    out = {"D": D, "A": A, "gross_R_alloc": (exit_px - fill_E) / D}
    for lab, fee in (("stress", X["stress_round_trip"]), ("base", X["base_round_trip"])):
        out[f"R_alloc_{lab}"] = (exit_px - fill_E - fee) / D
        out[f"R_actual_{lab}"] = (exit_px - fill_E - fee) / A if A > 0 else None
    out["actual_R_undefined"] = A <= 0
    return out
