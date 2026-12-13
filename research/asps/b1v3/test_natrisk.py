"""Configuration N plan wrapper. Run from research/asps/source.
Synthetic tests always run; the data test (plans only, no outcomes) needs NATRISK_DATA=1."""
import itertools
import os
from pathlib import Path

import numpy as np
import pytest

import model as F
from capped import capped_plan
from model import Contract
from scripts.strategy_v2 import rules

import natrisk as N

ASPS = Path(__file__).resolve().parent.parent
C = Contract(1, .02, .02, .02, .01, .02, .04)


def grid():
    z = np.array([[110., 110.5, 2., 1.], [101.2, 101.3, 1., 1.], [100.9, 101.0, 2., 3.]])
    for close, atr, gap in itertools.product((50., 100., 400.), (.1, .3, .5, 1., 2.), np.linspace(-.2, 3.2, 35)):
        yield z, close, atr, close - gap * atr


def test_atr_clause_kept_reproduces_frozen_plans_exactly():
    R = rules()
    for z, close, atr, inv in grid():
        assert N.price_plan_n(R, z, close, atr, inv, C, False) == F.price_plan(R, z, close, atr, inv, C)
        assert N.capped_plan_n(R, z, close, atr, inv, C, False) == capped_plan(R, z, close, atr, inv, C)


def test_only_the_atr_clause_changes():
    R = rules()
    changed = 0
    for z, close, atr, inv in grid():
        a, ra = capped_plan(R, z, close, atr, inv, C)
        b, rb = N.capped_plan_n(R, z, close, atr, inv, C)
        stop = inv - R["risk"]["stop_buffer_atr"] * atr
        floor = max(R["risk"]["stop_floor_atr"] * atr, R["risk"]["stop_floor_usd"])
        if close - stop < floor:                     # still rejected by the unchanged floor (only the label differs)
            assert a is None and ra == "decision risk at or under natural minimum" and b is None and rb == N.FLOOR_REASON
        elif close - stop > atr:                     # the ATR clause is not binding: identical
            assert (a, ra) == (b, rb)
        else:                                        # only the ATR clause rejected it: now the remaining plan rules decide
            assert ra == "decision risk at or under natural minimum"
            # the remaining plan rules, re-evaluated by hand
            limit = close + .02
            risk = limit - stop
            sig = z[(z[:, 0] > close) & (z[:, 2] >= R["areas"]["significant_strength"])]
            if risk > R["risk"]["stop_cap_atr"]["swing"] * atr:
                assert rb == "limit risk exceeds swing cap"
            elif len(sig) and ((sig[:, 0] - limit) < risk).any():
                assert rb == "significant opposing area inside planned 1R"
            else:
                changed += 1
                assert rb is None and b["stop"] == stop and b["risk"] == risk and b["target"] == limit + risk
                assert b["cap"] == b["limit"] == close + .25 * risk and b["anchor_limit"] == limit
    assert changed > 0


def test_context_manager_restores_and_routes_only_immediate_a():
    import b1v2 as B
    orig = B.plan_for
    with N.configuration_n():
        assert B.plan_for is not orig
        assert N.is_immediate_a({"setup": "A", "fam": "A", "setup_note": "immediate"})
        assert not N.is_immediate_a({"setup": "B", "fam": "B", "setup_note": "x"})
    assert B.plan_for is orig


@pytest.mark.skipif(not (ASPS / "dev").exists() or os.environ.get("NATRISK_DATA") != "1", reason="needs dev data (NATRISK_DATA=1)")
def test_on_a0_rows_plans_match_except_atr_clause_rows():
    import b1v2 as B
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    ia, _ = B.intents_a(R, R3, P)
    assert all(N.is_immediate_a(r) for r in ia)
    newly = 0
    for r in ia:
        z = P[r["instrument"]][0]["zones"][r["jd"]]
        a = B.plan_for(r, R, z, C)
        with N.configuration_n(False):
            assert B.plan_for(r, R, z, C) == a
        with N.configuration_n(True):
            b = B.plan_for(r, R, z, C)
        if a != b:
            assert a[1] == "decision risk at or under natural minimum"
            newly += b[1] is None
    assert newly > 0
