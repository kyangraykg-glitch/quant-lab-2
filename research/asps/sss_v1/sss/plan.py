"""Structural plan, destinations and economics (spec section 5). All prices normalized (long-form).

Stops (5.1): intraday from the pathway (breakout: latest intact causal supporting 15m swing of the breakout
leg, an older swing only if it is the actual leg origin; retest/continuation/reversal: the observed episode
extreme, labelled 'developing' when not a confirmed swing). Swing: the 1H protected reference of direction
d (established) or the stored emerging 1H supporting reference; if absent the swing horizon is unavailable.
Buffer 0.05 ATR15 at decision, adverse tick rounding. No floor, cap or fallback candle.

Destinations (5.2): full active inventory; primary-eligible if inherited strength >= 2, protected, or a
prior completed rejection from the approach side followed by opposing structural advancement. First
eligible barrier ahead of the anchor by near edge then id. Anchor inside an unaccepted primary barrier:
wait. None ahead: projection of the most recent completed favorable impulse from the setup origin; if not
ahead of the anchor or unavailable: wait.

Economics (5.3): Emax = (T + q S - cw - q cl) / (1 + q), q = 1, cw = stress round trip, cl = stress round
trip + stop exit slippage; rounded down in normalized tick space. Control cap = min(Emax, C + 0.25 (C + slip
- S)). Requires cap >= C + slip, S < C < T, positive worst-fill net reward/risk."""
from __future__ import annotations

import numpy as np

from .types import TradePlan, floor_tick, ge, gt, lt
from .references import rejection_then_advance


def costs(cfg):
    X = cfg["execution"]
    cw = X["stress_round_trip"]
    cl = X["stress_round_trip"] + X["market_exit_slippage"]
    return cw, cl, X["entry_slippage"]


def economics(cfg, policy, anchor, S, T):
    q = cfg["plan"]["q"]
    cw, cl, slip = costs(cfg)
    emax = (T + q * S - cw - q * cl) / (1 + q)
    cap = emax
    if policy == "emax_control_025R":
        cap = min(emax, anchor + cfg["plan"]["control_extension_R"] * (anchor + slip - S))
    cap = floor_tick(cap)
    if not (lt(S, anchor) and lt(anchor, T)):
        return None, "ordering_S_anchor_T"
    if not ge(cap, anchor + slip):
        return None, "economics_cap_below_close_plus_slippage"
    D = cap - S + cl
    rr = (T - cap - cw) / D if D > 0 else -np.inf
    if not (D > 0 and rr > 0):
        return None, "economics_nonpositive_net_rr"
    return {"emax": emax, "cap": cap, "D": D, "rr": rr}, None


class Destinations:
    def __init__(self, E):
        self.E = E            # engine (gives market, inventory, structure, direction)

    def barriers(self, j, horizon, own_ids=()):
        """All references ahead-or-around in normalized space with primary eligibility."""
        E = self.E
        d, M = E.d, E.M
        out = []
        prot = E.protected_refs(j, inclusive=True)
        prot_px = [p for _, p in prot]
        for z in E.inv.zones(j, "inclusive"):
            if z.id in own_ids:
                continue
            lo, hi = sorted((d * z.lo, d * z.hi))
            protected = any(lo - 1e-9 <= p <= hi + 1e-9 for p in prot_px)
            out.append({"id": z.id, "kind": "zone", "lo": lo, "hi": hi, "strength": z.strength,
                        "protected": protected, "since": E.avail_j(z.first_avail_ns), "kinds": z.kinds})
        for rid, p in prot:
            out.append({"id": rid, "kind": "protected", "lo": p, "hi": p, "strength": 0.0, "protected": True,
                        "since": 0, "kinds": ("protected",)})
        tf, kind = ("15m", "swing_15m") if horizon == "intraday" else ("1h", "swing_1h")
        # memo (performance only; same swings, same order): own-side swings of the static swing list with
        # their normalized price and availability index, filtered by publication time at each call.
        sc = self.__dict__.setdefault("_sw_cache", {})
        if tf not in sc:
            own = [s for s in M.swings[tf] if s.side == d]
            sc[tf] = (own, np.array([s.avail_ns for s in own], dtype=np.int64),
                      [(s.id, d * s.price, E.avail_j(s.avail_ns)) for s in own])
        own, av, rows = sc[tf]
        t = E.t(j)
        for i in np.nonzero(av <= t)[0]:
            sid, p, since = rows[i]
            out.append({"id": sid, "kind": kind, "lo": p, "hi": p, "strength": 0.0, "protected": False,
                        "since": since, "kinds": (kind,)})
        sig = E.cfg["zones"]["significant_strength"]
        for b in out:
            if b["strength"] >= sig:
                b["eligibility"] = "strength"
            elif b["protected"]:
                b["eligibility"] = "protected"
            else:
                b["eligibility"] = None
        return out

    def evidence(self, b, j):
        ok, det = rejection_then_advance(self.E.M, self.E.S15, self.E.d, b["lo"], b["since"], j)
        return ok, det

    def choose(self, j, horizon, anchor, origin, policy, own_ids=()):
        bars = self.barriers(j, horizon, own_ids)
        ahead, inside = [], []
        for b in bars:
            if b["eligibility"] is None and ge(b["hi"], anchor):
                ok, det = self.evidence(b, j)
                if ok:
                    b["eligibility"] = "rejection_then_advance"
                    b["evidence"] = det
            if gt(b["lo"], anchor):
                ahead.append(b)
            elif ge(b["hi"], anchor) and ge(anchor, b["lo"]):
                inside.append(b)
        log = {"inside": [(b["id"], b["eligibility"]) for b in inside],
               "intermediate_ahead": [(b["id"], round(b["lo"] - anchor, 4)) for b in ahead if b["eligibility"] is None]}
        if any(b["eligibility"] for b in inside):
            return None, "anchor_inside_primary_barrier", log
        ahead.sort(key=lambda b: (b["lo"], b["id"]))
        pick = [b for b in ahead if policy == "all_reference" or b["eligibility"]]
        if pick:
            b = pick[0]
            log["secondary"] = [x["id"] for x in pick[1:3]]
            return {"T": b["lo"], "ref": b["id"], "kind": "barrier", "area": (b["lo"], b["hi"]),
                    "eligibility": b["eligibility"] or "intermediate_all_reference"}, None, log
        proj = self.projection(j, horizon, origin)
        if proj is None:
            return None, "no_target_projection_unavailable", log
        if not gt(proj["T"], anchor):
            return None, "no_target_projection_not_ahead", log
        return proj, None, log

    def projection(self, j, horizon, origin):
        """Most recent completed favorable impulse: a confirmed normalized swing low followed by a later
        confirmed normalized swing high (both published by t); length projected from the setup origin."""
        E = self.E
        d = E.d
        tf = "15m" if horizon == "intraday" else "1h"
        t = E.t(j)
        sw = sorted([s for s in E.M.swings[tf] if s.avail_ns <= t], key=lambda s: (s.ext_ns, s.id))
        for k in range(len(sw) - 1, -1, -1):
            h = sw[k]
            if h.side != d:
                continue
            lows = [s for s in sw[:k] if s.side == -d and s.ext_ns < h.ext_ns]
            if not lows:
                continue
            lo = lows[-1]
            length = d * h.price - d * lo.price
            if length <= 0 or origin is None:
                return None
            return {"T": origin + length, "ref": f"projection:{lo.id}->{h.id}", "kind": "projection",
                    "area": None, "eligibility": "projection", "length": length}
        return None


def make_plan(E, j, pathway, horizon, stop_ref, stop_price, origin, policy_cap, policy_dest, own_ids, lineage,
              thesis_invalidation):
    """Returns (TradePlan|None, reason, log)."""
    b15 = E.M.tf["15m"]
    a = b15.A[j]
    anchor = E.C[j]
    log = {"horizon": horizon, "stop_ref": stop_ref}
    if stop_price is None or not np.isfinite(stop_price):
        return None, f"{horizon}_stop_unavailable", log
    S = floor_tick(stop_price - E.cfg["plan"]["stop_buffer_atr15"] * a)
    if not lt(S, anchor):
        return None, f"{horizon}_stop_not_below_anchor", log
    tgt, why, dlog = E.dest.choose(j, horizon, anchor, origin, policy_dest, own_ids)
    log["destination"] = dlog
    if tgt is None:
        return None, why, log
    eco, why = economics(E.cfg, policy_cap, anchor, S, tgt["T"])
    log["target"] = {k: v for k, v in tgt.items() if k != "area"}
    if eco is None:
        log["stop"], log["T"] = S, tgt["T"]
        q = E.cfg["plan"]["q"]
        cw, cl, _ = costs(E.cfg)
        cap_f = floor_tick((tgt["T"] + q * S - cw - q * cl) / (1 + q)) if policy_cap == "emax" else None
        log["failed_fingerprint"] = (pathway, horizon, round(S, 6), round(tgt["T"], 6),
                                     round(cap_f, 6) if cap_f is not None else None)
        return None, why, log
    fp = (pathway, horizon, round(S, 6), round(tgt["T"], 6), round(eco["cap"], 6))
    p = TradePlan(lineage, pathway, horizon, anchor, S, stop_ref, tgt["T"], tgt["ref"], tgt["kind"], eco["cap"],
                  policy_cap, eco["emax"], eco["D"], eco["rr"], thesis_invalidation, fp)
    log["target_area"] = tgt.get("area")
    return p, None, log
