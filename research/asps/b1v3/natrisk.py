"""B1 V3 Configuration N: the natural-risk "close - stop <= ATR15" clause removed for setup A immediate rows.
Frozen in N_SPEC.md / n_spec.json. model.price_plan, capped.capped_plan, b1v2 and rev are not modified.

Everything else in the plan is the frozen code path: the stop floor max(0.4 ATR, $0.20), the swing risk cap, the room
rule, the stop (I - 0.05 ATR), the limit, the target and the 0.25R cap. No replacement threshold is introduced."""
import contextlib

import model as F
from capped import CAP_R

FLOOR_REASON = "decision risk under stop floor"


def price_plan_n(R, zones, close, atr, invalidation, contract, drop_atr_clause=True):
    """model.price_plan line for line; with drop_atr_clause the `close - stop <= atr` term is the only change."""
    limit = close + contract.entry_limit_tolerance_per_share
    stop = invalidation - R["risk"]["stop_buffer_atr"] * atr
    risk = limit - stop
    minimum = max(R["risk"]["stop_floor_atr"] * atr, R["risk"]["stop_floor_usd"])
    if drop_atr_clause:
        if close - stop < minimum:
            return None, FLOOR_REASON
    elif close - stop <= atr or close - stop < minimum:
        return None, "decision risk at or under natural minimum"
    if risk > R["risk"]["stop_cap_atr"]["swing"] * atr:
        return None, "limit risk exceeds swing cap"
    significant = zones[(zones[:, 0] > close) & (zones[:, 2] >= R["areas"]["significant_strength"])]
    if len(significant) and ((significant[:, 0] - limit) < risk).any():
        return None, "significant opposing area inside planned 1R"
    return {"limit": limit, "stop": stop, "risk": risk, "target": limit + risk, "anchor": close}, None


def capped_plan_n(R, zones, close, atr, invalidation, contract, drop_atr_clause=True):
    """capped.capped_plan over price_plan_n."""
    plan, reason = price_plan_n(R, zones, close, atr, invalidation, contract, drop_atr_clause)
    if reason:
        return plan, reason
    cap = close + CAP_R * plan["risk"]
    return {**plan, "anchor_limit": plan["limit"], "cap": cap, "limit": cap}, None


def is_immediate_a(r):
    return r.get("setup") == "A" and r.get("fam") == "A" and r.get("setup_note") == "immediate"


@contextlib.contextmanager
def configuration_n(drop_atr_clause=True):
    """Replace b1v2.plan_for for setup A immediate rows only; any other row goes to the original plan_for.
    Enter BEFORE rev.managed (which wraps whatever b1v2.plan_for is at entry)."""
    import b1v2 as B
    orig = B.plan_for

    def plan(r, R, zones, contract):
        if not is_immediate_a(r):
            return orig(r, R, zones, contract)
        return capped_plan_n(R, zones, r["trigger_close"], r["atr"], r["I"], contract, drop_atr_clause)
    B.plan_for = plan
    try:
        yield
    finally:
        B.plan_for = orig


assert F.price_plan.__code__.co_varnames[:6] == ("R", "zones", "close", "atr", "invalidation", "contract")
