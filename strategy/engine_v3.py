"""Strategy V3 engine: the frozen V2 engine (strategy/engine_v2.py, unchanged) plus declared changes
(strategy/rules_v3.yaml). Each change replaces one V2 decision function while a configuration runs:

  entry qualification -> engine_v2._trigger   (a failed check is 'incomplete': monitoring continues)
  risk                -> engine_v2.qualify    (a failed check is a rejected attempt)
  management          -> engine_v2._deterioration

Every check uses only values of the 15m bar that has just closed (or earlier bars)."""
from __future__ import annotations

from contextlib import contextmanager

from strategy import engine_v2 as V
from strategy import pa

_ORIG = {"_trigger": V._trigger, "qualify": V.qualify, "_deterioration": V._deterioration}


# ------------------------------------------------------------------ entry-qualification checks: (R3, X, q, d) -> reason or None
def chk_displacement(R3, X, q, d, trig):
    cx = X["cx"]
    p = R3["changes"]["displacement"]
    dist = (cx["C"].iat[q] - cx["e20"].iat[q]) * d
    if not dist >= p["min_e20_atr"] * cx["A"].iat[q]:
        return "incomplete: no displacement (close near EMA20)"
    if cx["st15"].iat[q] == "consolidation":
        return "incomplete: no displacement (15m consolidation)"
    return None


ENTRY_CHECKS = {"displacement": chk_displacement}


def chk_structural_stop(R, ent, I, d):
    rk = R["risk"]
    a = ent["atr"]
    structural = (ent["fill"] - (I - d * rk["stop_buffer_atr"] * a)) * d
    if structural < max(rk["stop_floor_atr"] * a, rk["stop_floor_usd"]) - 1e-12:
        return "rejected: structural stop narrower than the floor"
    return None


RISK_CHECKS = {"structural_stop": chk_structural_stop}
QUAL_CHECKS: dict = {}                     # (R3, X, opp, ent) -> reason or None; cycle-2 price-action checks


# ------------------------------------------------------------------ management variants
def det_opposing_only(X, m, je, kmax, d):
    _, _, first_a = _ORIG["_deterioration"](X, m, je, kmax, d)
    return (first_a, "opposing alignment", first_a) if first_a is not None else (None, None, None)


EXITS = {"exit_opposing_only": det_opposing_only}


def register_pa():
    """Contextual price-action changes (cycle 2) live in strategy/pa.py; registered here by name."""
    ENTRY_CHECKS.update(pa.ENTRY_CHECKS)
    QUAL_CHECKS.update(pa.QUAL_CHECKS)
    EXITS.update(pa.EXITS)


register_pa()


@contextmanager
def applied(R3, changes):
    """Run engine_v2 with the named changes in place; always restores the frozen functions."""
    unknown = [c for c in changes if c not in ENTRY_CHECKS and c not in RISK_CHECKS and c not in EXITS and c not in QUAL_CHECKS]
    if unknown:
        raise ValueError(f"undeclared change(s): {unknown}")
    if any(c not in R3["changes"] and c not in R3.get("changes_cycle2", {}) for c in changes):
        raise ValueError("change not declared in rules_v3.yaml")
    ent_c = [ENTRY_CHECKS[c] for c in changes if c in ENTRY_CHECKS]
    risk_c = [RISK_CHECKS[c] for c in changes if c in RISK_CHECKS]
    qual_c = [QUAL_CHECKS[c] for c in changes if c in QUAL_CHECKS]
    ex = [EXITS[c] for c in changes if c in EXITS]
    if len(ex) > 1:
        raise ValueError("at most one management change per configuration")

    def trigger(R, X, j, T, d, method):
        trig, why = _ORIG["_trigger"](R, X, j, T, d, method)
        if trig is None:
            return trig, why
        for f in ent_c:
            r = f(R3, X, trig[4], d, trig)
            if r:
                return None, r
        return trig, why

    def qualify(R, X, m, opp, trig, I, mode, allowed):
        ent, why = _ORIG["qualify"](R, X, m, opp, trig, I, mode, allowed)
        if ent is None:
            return ent, why
        for f in risk_c:
            r = f(R, ent, I, opp["d"])
            if r:
                return None, r
        for f in qual_c:
            r = f(R3, X, opp, ent)
            if r:
                return None, r
        return ent, why

    V._trigger, V.qualify = trigger, qualify
    if ex:
        V._deterioration = ex[0]
    try:
        yield
    finally:
        for k, f in _ORIG.items():
            setattr(V, k, f)


def run(R, R3, X, m, opps, cfg, allowed, changes):
    with applied(R3, changes):
        return V.run(R, X, m, opps, cfg, allowed)

