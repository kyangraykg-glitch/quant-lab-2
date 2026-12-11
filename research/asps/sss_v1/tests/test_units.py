"""Pure predicates, economics, inherited configuration, structure-tracker invariants."""
import json

import numpy as np
import pytest

from sss import inherited as I, plan as PL, structure as ST, synthetic as SY, perception as P
from sss.types import ceil_tick, floor_tick, ge, gt, le, lt
from helpers import cfg


# ---------------------------------------------------------------- tick-exact comparisons
def test_equality_is_not_a_break():
    assert not gt(100.00, 100.00) and not lt(100.00, 100.00)
    assert ge(100.00, 100.00) and le(100.00, 100.00)
    assert gt(100.01, 100.00) and lt(99.99, 100.00)
    # float noise below half a tick is equality
    assert not gt(0.1 + 0.2, 0.3) and ge(0.1 + 0.2, 0.3)


def test_tick_rounding_is_adverse():
    assert floor_tick(100.019) == pytest.approx(100.01)
    assert ceil_tick(100.011) == pytest.approx(100.02)
    assert floor_tick(100.02) == pytest.approx(100.02) and ceil_tick(100.02) == pytest.approx(100.02)


# ---------------------------------------------------------------- economics (spec 5.3)
def test_emax_formula_and_rr_at_emax_equals_q():
    S, T, anchor = 99.00, 101.00, 99.80
    e, why = PL.economics(cfg, "emax", anchor, S, T)
    cw, cl, slip = PL.costs(cfg)
    assert (cw, cl, slip) == (0.04, 0.06, 0.02)
    emax = (T + S - cw - cl) / 2
    assert e["emax"] == pytest.approx(emax)
    assert e["cap"] == pytest.approx(floor_tick(emax))
    # worst-fill net reward/risk at the unrounded Emax is exactly q = 1; rounding down only improves it
    assert (T - emax - cw) / (emax - S + cl) == pytest.approx(1.0)
    assert e["rr"] >= 1.0 - 1e-12


def test_control_cap():
    S, T, anchor = 99.00, 103.00, 99.80
    e, _ = PL.economics(cfg, "emax_control_025R", anchor, S, T)
    ctrl = anchor + 0.25 * (anchor + 0.02 - S)
    assert e["cap"] == pytest.approx(floor_tick(min(e["emax"], ctrl)))
    assert e["cap"] < e["emax"]


@pytest.mark.parametrize("anchor,S,T,reason", [
    (99.0, 99.0, 101.0, "ordering_S_anchor_T"),           # stop at the anchor
    (101.0, 99.0, 101.0, "ordering_S_anchor_T"),          # target at the anchor
    (100.95, 99.0, 101.0, "economics_cap_below_close_plus_slippage"),
])
def test_economics_rejections(anchor, S, T, reason):
    e, why = PL.economics(cfg, "emax", anchor, S, T)
    assert e is None and why == reason


# ---------------------------------------------------------------- inherited configuration
def test_inherited_values_resolve_and_agree():
    man = I.check(cfg)
    assert man["resolved"]["atr_length"] == 14
    assert set(man["deliberate_changes"]) >= {"break_buffer_atr", "ema_bear_alignment", "reference_availability"}
    for f, h in man["source_sha256"].items():
        assert len(h) == 64


def test_config_refuses_historical_evaluation():
    assert cfg["historical_evaluation_authorized"] is False


# ---------------------------------------------------------------- tracker invariants on a random world
@pytest.fixture(scope="module")
def rand_market():
    bg = SY.background(26 * 10, seed=11, step=0.18)
    m, s, _ = SY.world(bg, warm_sessions=4)
    return P.build("SYN", m, s, cfg)


@pytest.mark.parametrize("tf", ["15m", "1h"])
def test_tracker_invariants(rand_market, tf):
    M = rand_market
    b = M.tf[tf]
    T = ST.track(b, M.swings[tf])
    by_id = {s.id: s for s in M.swings[tf]}
    for tr in T.transitions:
        i, d = tr["i"], tr["d"]
        if tr["kind"] in ("BOS", "CHoCH"):
            br = by_id[tr["broken"]]
            assert br.avail_ns < b.end[i], "a swing is never broken by its own confirming candle"
            assert gt(d * b.C[i], d * br.price), "break needs a strict close beyond"
        if tr["kind"] == "protection_invalidated":
            assert lt(d * b.C[i], d * tr["price"]), "invalidation needs a strict close through"
        if tr["kind"] == "protection_assigned":
            s = by_id[tr["ref"]]
            assert s.avail_ns <= b.end[i] and s.side == -d
    # every broken swing is broken once
    brk = [tr["broken"] for tr in T.transitions if tr["kind"] in ("BOS", "CHoCH")]
    assert len(brk) == len(set(brk))
    # protection held at bar i is never closed through at bar i
    for d in (1, -1):
        for i in range(len(b.C)):
            if T.prot_id[d][i] is not None:
                assert ge(d * b.C[i], d * T.prot_px[d][i])


def test_invalidation_precedes_replacement_on_same_bar(rand_market):
    M = rand_market
    T = ST.track(M.tf["15m"], M.swings["15m"])
    seen = {}
    for k, tr in enumerate(T.transitions):
        if tr["kind"] == "protection_invalidated":
            seen.setdefault((tr["i"], tr["d"]), k)
    for k, tr in enumerate(T.transitions):
        if tr["kind"] == "protection_assigned" and (tr["i"], tr["d"]) in seen:
            assert seen[(tr["i"], tr["d"])] < k
