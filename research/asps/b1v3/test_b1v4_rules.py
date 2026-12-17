"""Synthetic tests for the B1 V4 rule functions (no market data). Run from research/asps/source with the usual
PYTHONPATH (.:..:../execution_foundation:../capped_entry:../b1v2:../b1v3)."""
import itertools
from dataclasses import fields

import numpy as np
import pytest

from capped import capped_plan
from model import Contract
from scripts.strategy_v2 import rules

import b1v4_rules as V
import rev

C = Contract(1, .02, .02, .02, .01, .02, .04)
SLIP, CS = .02, .04


# --------------------------------------------------------------------------------------------- correction 6
def test_a0_flags_disable_every_v4_rule():
    a = V.Flags.a0()
    assert all(not getattr(a, f) for f in V.V4_RULES)
    assert a.natural_clause and a.room_rule_1r and a.consolidation_gate
    v = V.Flags.v4()
    assert all(getattr(v, f) for f in V.V4_RULES)
    assert not (v.natural_clause or v.room_rule_1r or v.consolidation_gate)
    assert set(V.V4_RULES) | {"natural_clause", "room_rule_1r", "consolidation_gate"} == {f.name for f in fields(V.Flags)}


def a0_grid():
    zsets = [np.array([[110., 110.5, 2., 1.], [101.2, 101.3, 1., 1.], [100.9, 101.0, 2., 3.]]),
             np.array([[100.6, 100.8, 2., 1.], [102.5, 103.0, 3., 1.], [104.0, 104.2, 2., 1.]]),
             np.zeros((0, 4))]
    for z, close, atr, gap, k_scale in itertools.product(zsets, (50., 100., 400.), (.1, .3, .5, 1., 2.),
                                                          np.linspace(-.2, 3.2, 18), (.8, 1., 1.3)):
        atr_k = atr * k_scale
        edge = close - gap * atr + V.INVALIDATION_ATR * atr_k       # so that I = close - gap*atr
        yield z, close, atr, edge, atr_k


def test_a0_mode_reproduces_frozen_capped_plan_and_r3_targets_exactly():
    R = rules()
    n_ok = 0
    for z, close, atr, edge, atr_k in a0_grid():
        inv = edge - V.INVALIDATION_ATR * atr_k
        ref, rref = capped_plan(R, z, close, atr, inv, C)
        # controlling highs and a breakout-bar low far below must have no effect in A0 mode
        got, rgot = V.plan(R, z, close, atr, edge, atr_k, low_k=inv - 5 * atr, z_base=inv - 3 * atr,
                           controlling_highs=[close + .1 * atr, close + .3 * atr], contract=C, flags=V.Flags.a0(), I=inv)
        assert rgot == rref
        if ref is None:
            assert got is None
            continue
        n_ok += 1
        tps = got.pop("tps")
        assert got == ref
        assert tps == rev.targets_for(z, ref["target"], R["areas"]["significant_strength"], 3)
    assert n_ok > 50


# --------------------------------------------------------------------------------------------- correction 3
@pytest.mark.parametrize("low_k,z_base,expect", [
    (99.0, 98.0, (98.95, "breakout-bar low")),        # origin below S0, above area base
    (97.0, 98.0, (97.95, "area base")),               # bar from below the area: bounded by the base
    (99.9, 98.0, (99.65, "A0 (structure not lower)")),  # bar low above S0: never tighter than A0
    (99.0, 99.8, (99.65, "A0 (structure not lower)")),  # thin area whose base is above S0: A0 wins
    (99.0, None, (99.65, "A0")),                       # trendline: no area -> S0
])
def test_protective_stop_precedence(low_k, z_base, expect):
    # edge 100, ATR 1: S0 = 100 - .25 - .05 = 99.70 ... buffer 0.05 -> S0 = 99.70
    s, src = V.protective_stop(100., 1., 1., low_k, z_base, V.Flags.v4())
    s0 = V.a0_stop(100., 1., 1.)
    assert s0 == pytest.approx(99.70)
    exp_s = expect[0] if expect[0] != 99.65 else s0
    assert s == pytest.approx(exp_s) and src == expect[1]
    assert s <= s0 + V.EPS                                          # never tighter than A0
    if z_base is not None:
        assert s >= min(s0, z_base - .05) - V.EPS                   # never below the area base unless A0 requires


def test_protective_stop_randomised_invariants():
    rng = np.random.default_rng(1)
    for _ in range(5000):
        edge, atr_k, atr_q = 100., rng.uniform(.1, 2), rng.uniform(.1, 2)
        z_base = edge - rng.uniform(0, 3)
        low_k = edge - rng.uniform(-.5, 4)
        s, _ = V.protective_stop(edge, atr_k, atr_q, low_k, z_base, V.Flags.v4())
        s0 = V.a0_stop(edge, atr_k, atr_q)
        assert s <= s0 + V.EPS
        assert s >= min(s0, z_base - .05 * atr_q) - V.EPS
        assert s == pytest.approx(min(s0, max(low_k, z_base) - .05 * atr_q))


# --------------------------------------------------------------------------------------------- corrections 4, 5
def base_case(**kw):
    a = dict(zones=np.zeros((0, 4)), close=101.0, atr_q=1.0, edge=100.0, atr_k=1.0, low_k=99.2, z_base=99.0,
             controlling_highs=[], contract=C, flags=V.Flags.v4())
    a.update(kw)
    return V.plan(rules(), **a)


def test_geometry_quantities_are_distinct_and_ordered():
    p, r = base_case()
    assert r is None
    # S0 = 99.70, S = 99.15; anchor 101.02; risk 1.87; u = 1.32; cap = 101 + .25u = 101.33; TP1 = 102.34
    assert p["s0"] == pytest.approx(99.70) and p["stop"] == pytest.approx(99.15) and p["u"] == pytest.approx(1.32)
    assert p["limit"] == pytest.approx(101.33)                  # cap from the A0 unit, not from the wider risk
    assert p["tps"] == [pytest.approx(102.34)]
    for at, px in (("anchor", 101.02), ("limit", 101.33)):
        assert p[f"W_theoretical_gross_at_{at}"] == pytest.approx(102.34 - px)
        assert p[f"W_theoretical_net_at_{at}"] == pytest.approx(102.34 - px - CS)
        assert p[f"thesis_risk_net_at_{at}"] == pytest.approx(px - 99.85 + SLIP + CS)
        assert p[f"max_protective_risk_net_at_{at}"] == pytest.approx(px - 99.15 + SLIP + CS)
        assert p[f"thesis_risk_net_at_{at}"] < p[f"max_protective_risk_net_at_{at}"]
    assert p["W_theoretical_gross_at_anchor"] == pytest.approx(p["u"])   # uncapped: exactly A0's reward unit


def test_cap_never_looser_than_a0():
    rng = np.random.default_rng(2)
    for _ in range(3000):
        lk, zb = 100 - rng.uniform(-.3, 3), 100 - rng.uniform(0, 3)
        p, r = base_case(low_k=lk, z_base=zb)
        a0, ra = base_case(low_k=lk, z_base=zb, flags=V.Flags.a0())
        if p is not None and a0 is not None:
            assert p["limit"] <= a0["limit"] + V.EPS


def test_room_rejects_when_obstacles_cap_the_whole_position():
    z = np.array([[102.05, 102.3, 2., 1.]])               # caps TP1 at 102.04, nothing beyond
    p, r = base_case(zones=z)
    assert p is None and r == "whole-position structural reward below the A0 reward unit"
    z2 = np.array([[102.05, 102.3, 2., 1.], [103.5, 103.8, 2., 1.], [104.5, 104.8, 2., 1.]])
    p, r = base_case(zones=z2)                            # capped TP1 compensated by TP2 / TP3
    assert r is None and p["tps"] == [pytest.approx(102.04), pytest.approx(103.5), pytest.approx(104.5)]
    assert p["W_theoretical_gross_at_anchor"] >= p["u"]


def test_any_fill_at_or_below_the_limit_keeps_accepted_geometry():
    rng = np.random.default_rng(3)
    accepted = 0
    for _ in range(3000):
        z = np.array([[101 + rng.uniform(.3, 4), 0, 2., 1.]]); z[0, 1] = z[0, 0] + rng.uniform(0, .5)
        hi = [101 + rng.uniform(.2, 5)] if rng.random() < .5 else []
        p, r = base_case(zones=z, controlling_highs=hi, low_k=100 - rng.uniform(-.3, 2), z_base=100 - rng.uniform(0, 2))
        if p is None:
            continue
        accepted += 1
        for fill in np.linspace(p["anchor"] - .05, p["limit"], 7):
            g = V.geometry(fill, p["tps"], 100., 1., p["stop"], C)
            assert g["W_theoretical_gross"] > 0                          # every admissible fill has reward ahead
            assert p["tps"][0] > fill + C.target_trade_through_per_share  # TP1 above every admissible fill
            assert fill <= p["limit"] <= 101 + .25 * p["u"] + V.EPS     # fills bounded by the A0-unit cap
            assert fill - p["stop"] <= 2.5 * 1.0 + V.EPS                # swing cap holds at every admissible fill
    assert accepted > 100


def test_entry_inside_supply_uses_the_limit_and_counts_controlling_highs():
    p, r = base_case(controlling_highs=[101.5])          # 1H controlling high within .25 ATR of the capped limit
    assert r == "entry inside supply"
    p, r = base_case(zones=np.array([[101.4, 101.9, 1., 1.]]))   # strength 1: not significant, not an obstacle
    assert r is None
    no_ctrl = V.Flags(**{**V.Flags.v4().__dict__, "controlling_obstacles": False})
    p, r = base_case(controlling_highs=[101.5], flags=no_ctrl)
    assert r is None                                     # switch removes controlling highs from the obstacle set


def test_obstacles_merge_and_targets_follow_them():
    z = np.array([[103.0, 103.2, 2., 1.], [103.3, 103.5, 2., 1.], [105.0, 105.4, 2., 1.]])
    p, r = base_case(zones=z, controlling_highs=[104.2])
    assert r is None
    # 103.0-103.5 merge (gap .1 < .25); TP1 uncapped 102.34; TP2 103.0; TP3 = 1H high 104.2
    assert p["tps"] == [pytest.approx(102.34), pytest.approx(103.0), pytest.approx(104.2)]


# --------------------------------------------------------------------------------------------- thesis exit
def test_thesis_exit_needs_acceptance():
    e, a = 100., 1.
    assert not V.thesis_exit_due([100.5, 99.8], e, a, 1)          # first close not a test (> edge - .15)
    assert not V.thesis_exit_due([99.8, 100.1], e, a, 1)          # tested, reclaimed on the next close
    assert V.thesis_exit_due([99.8, 99.95], e, a, 1)              # tested, not reclaimed
    assert not V.thesis_exit_due([99.8], e, a, 0)


# --------------------------------------------------------------------------------------------- correction 2
def r3_like(**kw):
    a = dict(refs=[("15m", 101.0), ("5m", 101.5)], cur_stop=99.0, minute_low=103.9, buf=.05,
             realized=(104.0 - 102.0) / 2 / 3, rest_w=2 / 3, fill=102.0, risk=2.0, slip=SLIP, cost_R=CS / 2.0,
             need=0.0, flags=V.Flags.v4())
    a.update(kw)
    return V.runner_decision(**a), a


def test_runner_r3_behaviour_unchanged_when_full_runner_is_protected():
    d, a = r3_like(refs=[("15m", 103.0)])
    assert d["keep_w"] == a["rest_w"] and d["source"] == "15m" and d["stop"] == pytest.approx(102.95)
    d0, _ = r3_like(refs=[("15m", 103.0)], flags=V.Flags.a0())
    assert d0 == d


def test_runner_sizing_arithmetic():
    d, a = r3_like(refs=[("15m", 101.0), ("5m", None)])   # stop 100.95: full runner not protected
    s = 100.95
    full = a["realized"] + a["rest_w"] * (s - SLIP - a["fill"]) / a["risk"] - a["cost_R"]
    assert full < 0                      # R3 would close
    assert d["source"] == "15m sized" and d["stop"] == pytest.approx(s)
    k = d["keep_w"]
    assert 0 < k < a["rest_w"]
    v = V.protected_value(a["realized"], k, a["rest_w"] - k, s, a["minute_low"], a["fill"], a["risk"], SLIP, a["cost_R"])
    assert v == pytest.approx(0.0, abs=1e-6)                     # exactly protected at the stop (planned)
    assert V.protected_value(a["realized"], k * 1.01, a["rest_w"] - k * 1.01, s, a["minute_low"], a["fill"],
                             a["risk"], SLIP, a["cost_R"]) < 0  # any larger kept weight is not protected
    d0, _ = r3_like(refs=[("15m", 101.0), ("5m", None)], flags=V.Flags.a0())
    assert d0["source"] == "closed" and d0["keep_w"] == 0      # A0/R3 closes


def test_runner_sizing_randomised_invariants():
    rng = np.random.default_rng(11)
    sized = 0
    for _ in range(20000):
        fill, risk = 100., rng.uniform(.3, 3)
        tp = fill + rng.uniform(.2, 1.2) * risk
        minute_low = tp - rng.uniform(0, .3) * risk
        realized = (tp - fill) / risk / 3
        rest_w = 2 / 3
        cur = fill - risk
        refs = [("15m", minute_low - rng.uniform(-.2, 2.5) * risk), ("5m", minute_low - rng.uniform(-.2, 2) * risk)]
        need = 0.0 if rng.random() < .7 else rng.uniform(0, .2)
        d = V.runner_decision(refs, cur, minute_low, .05, realized, rest_w, fill, risk, SLIP, CS / risk, need, V.Flags.v4())
        assert 0 <= d["keep_w"] <= rest_w + V.EPS                 # never more exposure
        assert abs(d["keep_w"] + d["close_w"] - rest_w) < 1e-12
        if d["stop"] is not None:
            assert d["stop"] > cur                                 # never loosened
            assert d["stop"] < minute_low                          # below every executable price
            v = V.protected_value(realized, d["keep_w"], d["close_w"], d["stop"], minute_low, fill, risk, SLIP, CS / risk)
            assert v >= need - 1e-9                                # planned protection holds
            sized += d["source"].endswith("sized")
        r3 = V.runner_decision(refs, cur, minute_low, .05, realized, rest_w, fill, risk, SLIP, CS / risk, need, V.Flags.a0())
        if r3["stop"] is not None:                                 # wherever R3 keeps a runner, V4 is identical
            assert r3 == d
    assert sized > 100


def test_rev_select_stop_matches_runner_decision_in_r3_mode():
    class Refs:
        def __init__(s, a, b): s.a, s.b = a, b
        def ref15(s, kb, t0): return (s.a, None)
        def ref5(s, kb, t0): return (s.b, None)
    rng = np.random.default_rng(5)
    for _ in range(5000):
        fill, risk = 100., rng.uniform(.3, 3)
        ml = fill + rng.uniform(.1, 1.2) * risk
        a = None if rng.random() < .2 else ml - rng.uniform(-.2, 2.5) * risk
        b = None if rng.random() < .2 else ml - rng.uniform(-.2, 2) * risk
        realized, wr, cost_R, cur = (ml - fill) / risk / 3, 2 / 3, CS / risk, fill - risk
        prot = lambda s: (lambda v: v if v > 0 + V.EPS else None)(realized + wr * (s - SLIP - fill) / risk - cost_R)
        s, src, _ = rev.select_stop(Refs(a, b), 0, 0, ml, cur, .05, prot)
        d = V.runner_decision([("15m", a), ("5m", b)], cur, ml, .05, realized, wr, fill, risk, SLIP, cost_R, 0.0, V.Flags.a0())
        assert (d["stop"] is None) == (s is None)
        if s is not None:
            assert d["stop"] == pytest.approx(s) and d["source"] == src


def test_allocation_preserved_and_integer_shares_round_down():
    w = V.scale_portions([1 / 3, 1 / 3], 0.4)
    assert w == [pytest.approx(.2), pytest.approx(.2)]
    assert V.shares(0.4, 299) == 119 and V.shares(1 / 3, 300) == 100
