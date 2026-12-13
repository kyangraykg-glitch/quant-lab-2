"""Synthetic tests for Phase 2 TP2 selection and leg accounting."""
import numpy as np

import phase2 as P2


def test_tp2_nearest_significant_above_tp1():
    Z = np.array([[100.5, 100.8, 3, 1],    # significant but below TP1 (101)
                  [101.0, 101.2, 2, 1],    # near edge == TP1: not above
                  [101.6, 101.9, 1, 1],    # above TP1 but not significant
                  [102.4, 102.6, 2, 1],    # nearest significant above TP1 -> TP2
                  [103.0, 103.1, 4, 1]])
    assert P2.tp2_for(Z, 101.0, 2) == 102.4
    assert P2.tp2_for(Z[:3], 101.0, 2) is None
    assert P2.tp2_for(np.zeros((0, 4)), 101.0, 2) is None


def test_room_area_edge_uses_anchor():
    Z = np.array([[100.9, 101.0, 2, 1]])
    assert P2.inside_area_edge(Z, 100.0, 100.02, 1.0, 2) == 100.9      # 0.88 above the anchor < rho
    assert P2.inside_area_edge(Z, 100.0, 100.02, 0.8, 2) is None


def test_partial_legs_blend_and_share_stop():
    import b1v2 as B
    import model as F
    seen = []

    def fake_exit(R, X, m, e, fill, plan, contract):
        seen.append((R["session"]["swing_sessions"], plan["stop"], plan["target"]))
        return (e + 5, plan["target"], "target") if plan["target"] < 103 else (e + 9, plan["stop"] - .02, "stop")

    def fake_plan(r, R, zones, contract):
        return {"stop": 99.0, "target": 101.0, "risk": 1.0, "limit": 100.0}, None
    oe, op = F.evaluate_exit, B.plan_for
    F.evaluate_exit, B.plan_for = fake_exit, fake_plan
    try:
        m = {"t": None}
        legs = {}
        R = {"session": {"swing_sessions": 3}, "areas": {"significant_strength": 2}}
        with P2.managed(P2.Cfg("ema", True, 4), legs, {id(m): "SPY"}):
            p, _ = B.plan_for({}, R, np.array([[102.0, 102.1, 2, 1]]), None)
            assert p["tp2"] == 102.0
            xi, px, why = F.evaluate_exit(R, None, m, 10, 100.0, p, None)
        assert (xi, why) == (15, "target+target") and px == .5 * 101.0 + .5 * 102.0
        assert seen == [(4, 99.0, 101.0), (4, 99.0, 102.0)]
        with P2.managed(P2.Cfg("ema", True, 3), legs, {id(m): "SPY"}):
            xi, px, why = F.evaluate_exit(R, None, m, 10, 100.0, {**p, "tp2": 104.0}, None)
        assert (xi, why) == (19, "target+stop") and px == .5 * 101.0 + .5 * 98.98
        with P2.managed(P2.Cfg("ema", True, 3), legs, {id(m): "SPY"}):
            assert F.evaluate_exit(R, None, m, 10, 100.0, {**p, "tp2": None}, None) == (15, 101.0, "target")
        assert R["session"]["swing_sessions"] == 3
    finally:
        F.evaluate_exit, B.plan_for = oe, op
    assert F.evaluate_exit is oe and B.plan_for is op
