"""0.25R capped marketable entry over the frozen corrected execution engine.

Only the cancel threshold changes. The frozen model.price_plan still decides
qualification at trigger_close + 0.02 and fixes stop, planned risk and target;
this wrapper then replaces the order limit by a decision-time cap. The frozen
model.replay is executed unchanged with only its price_plan global substituted,
so arrival(), fill=min(limit, open+slip), exits, rearm, arbitration and
capacity are the frozen code.
"""
from types import FunctionType

import model as F

CAP_R = 0.25


def capped_plan(R, zones, close, atr, invalidation, contract):
    plan, reason = F.price_plan(R, zones, close, atr, invalidation, contract)
    if reason:
        return plan, reason
    cap = close + CAP_R * plan["risk"]
    return {**plan, "anchor_limit": plan["limit"], "cap": cap, "limit": cap}, None


def replay_capped(R, R3, P, contract, portfolio=True):
    engine = FunctionType(F.replay.__code__, {**F.replay.__globals__, "price_plan": capped_plan},
                          "replay_capped", F.replay.__defaults__)
    return engine(R, R3, P, contract, True, portfolio)
