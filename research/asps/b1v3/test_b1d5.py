"""Synthetic tests for b1d5 (recognition, gates, lifecycle, causality, plan). Run from research/asps/source."""
import copy
import json
from pathlib import Path

import numpy as np
import pytest

import b1d5 as D

MIN = 60 * 10**9
R = {"structure": {"break_buffer_atr": .15}, "areas": {"significant_strength": 2},
     "families": {"A": {"duplicate_level_bars": 26}}, "entry": {"max_extension_atr": .5},
     "risk": {"stop_buffer_atr": .05, "stop_floor_atr": .4, "stop_floor_usd": .2, "stop_cap_atr": {"swing": 2.5}}}
N15, B = 60, 12                       # 5m candle 12 ends at minute 65 -> 15m bar k = 4 (ends 75), q = 3


def world():
    n5 = 3 * N15
    t15 = (np.arange(1, N15 + 1) * 15 * MIN).astype(np.int64)
    end5 = (np.arange(1, n5 + 1) * 5 * MIN).astype(np.int64)
    zone = np.array([[99.8, 100.0, 2.0, 0.0]])
    a = {"t15": t15, "C": np.full(N15, 99.9), "A": np.ones(N15), "e5": np.full(N15, 2.0), "e9": np.ones(N15),
         "e20": np.full(N15, 99.5), "warm": np.zeros(N15, bool), "st15": np.array(["aligned"] * N15, object),
         "st1h": np.array(["neutral"] * N15, object), "al1h": np.zeros(N15, int), "session": np.zeros(N15),
         "last": np.zeros(N15, bool), "mask": np.ones(N15, bool), "Z": [zone] * N15, "TL": np.full(N15, np.nan)}
    f = {"end5": end5, "O5": np.full(n5, 99.0), "H5": np.full(n5, 99.1), "L5": np.full(n5, 98.9), "C5": np.full(n5, 99.0)}
    f["C5"][B - 1] = 100.0
    f["O5"][B], f["H5"][B], f["L5"][B], f["C5"][B] = 100.05, 100.35, 100.0, 100.3
    return a, f


def run(a, f):
    return D.decide(a, f, R, "X")


def test_basic_intent():
    rows, it = run(*world())
    assert len(rows) == 1 and len(it) == 1
    r = it[0]
    assert (r["k"], r["jd"], r["b5"]) == (4, 3, B) and r["t"] == 65 * MIN
    assert r["opp"] == "D5+1:4:100.00" and int(r["opp"].split(":")[1]) == 4     # kb for R3 = containing 15m bar
    assert r["I"] == pytest.approx(99.75) and r["trigger_close"] == 100.3 and r["fam"] == "A" and r["setup"] == "D5"


@pytest.mark.parametrize("mut,gate", [
    (lambda a, f: f["C5"].__setitem__(B - 1, 100.2), None),                    # previous 5m close already beyond
    (lambda a, f: a["C"].__setitem__(3, 100.2), None),                         # already broken on 15m
    (lambda a, f: a["mask"].__setitem__(4, False), None),                      # reserved / out of period
    (lambda a, f: a.__setitem__("Z", [np.array([[99.8, 100.0, 1.0, 0.0]])] * N15), None),   # not significant
    (lambda a, f: f["C5"].__setitem__(B, 100.1), None),                        # below the break buffer
    (lambda a, f: f["O5"].__setitem__(B, 100.25), "breakout candle not accepted"),   # body < 0.3
    (lambda a, f: f["H5"].__setitem__(B, 100.7), "breakout candle not accepted"),    # lower-half close
    (lambda a, f: (a["st1h"].__setitem__(3, "bearish"), a["al1h"].__setitem__(3, -1)), "rejected: 1h structure and EMA against"),
    (lambda a, f: a["e5"].__setitem__(3, 0.5), "no momentum"),
    (lambda a, f: a["warm"].__setitem__(3, True), "no momentum"),
    (lambda a, f: a["e20"].__setitem__(3, 100.0), "no displacement"),
    (lambda a, f: a["st15"].__setitem__(3, "consolidation"), "consolidation"),
    (lambda a, f: (f["C5"].__setitem__(B, 100.6), f["H5"].__setitem__(B, 100.65)), "extended beyond the level"),
])
def test_gates(mut, gate):
    a, f = world()
    mut(a, f)
    rows, it = run(a, f)
    if gate is None:
        assert not [r for r in rows if r["b"] == B] and not [r for r in it if r["b5"] == B]
    else:
        assert len(rows) == 1 and rows[0]["gate"] == gate and it == []


def test_extension_boundary_inclusive():
    a, f = world()
    f["C5"][B], f["H5"][B] = 100.5, 100.55
    assert len(run(a, f)[1]) == 1


def test_gates_use_bar_q_not_k():
    a, f = world()
    a["e5"][4], a["e20"][4], a["st15"][4], a["C"][4] = 0.0, 200.0, "consolidation", 50.0   # bar k is not complete
    assert len(run(a, f)[1]) == 1


def test_failed_candle_ends_opportunity_and_duplicates():
    a, f = world()
    f["O5"][B] = 100.25                                     # first crossing fails the candle rule
    b2 = B + 6                                              # later fresh crossing of the same level (same 26-bar window)
    f["C5"][b2 - 1], f["O5"][b2], f["H5"][b2], f["L5"][b2], f["C5"][b2] = 100.0, 100.05, 100.35, 100.0, 100.3
    rows, it = run(a, f)
    assert len(rows) == 1 and it == []
    b3 = B + 3 * 27                                         # q advances 27 bars: outside the duplicate window
    f["C5"][b3 - 1], f["O5"][b3], f["H5"][b3], f["L5"][b3], f["C5"][b3] = 100.0, 100.05, 100.35, 100.0, 100.3
    rows, it = run(a, f)
    assert len(rows) == 2 and len(it) == 1 and it[0]["b5"] == b3


def test_trendline_level():
    a, f = world()
    a["Z"] = [np.zeros((0, 4))] * N15
    a["TL"][:] = 100.0
    rows, it = run(a, f)
    assert len(it) == 1 and it[0]["area"] == "trendline"


def test_prefix_causality():
    a, f = world()
    base = run(a, f)[1]
    a2, f2 = copy.deepcopy(a), copy.deepcopy(f)
    for k in ("C", "A", "e5", "e9", "e20"):
        a2[k][4:] = -7.0
    a2["st15"][4:] = "consolidation"
    for k in ("O5", "H5", "L5", "C5"):
        f2[k][B + 1:] = 1e6
    got = [r for r in run(a2, f2)[1] if r["t"] <= base[0]["t"]]
    assert got == base


def test_context_type():
    assert D.context_type("bearish", 0) == "transition"
    assert D.context_type("bearish", 1) == "transition"
    assert D.context_type("bullish", 1) == "trend expansion"
    assert D.context_type("neutral", 0) == "range expansion"


def contract():
    import model as F
    return F.Contract(**json.loads((Path(D.__file__).resolve().parents[1] / "execution_foundation/contract.json").read_text()))


def test_plan_only_natural_clause_removed():
    from capped import capped_plan
    C = contract()
    z = np.zeros((0, 4))
    r = {"trigger_close": 100.3, "atr": 1.0, "I": 99.75}
    p, why = D.plan_d5(r, R, z, C)
    assert why is None and p["stop"] == pytest.approx(99.70) and p["anchor_limit"] == pytest.approx(100.32)
    assert p["limit"] == pytest.approx(100.3 + .25 * p["risk"]) and p["risk"] == pytest.approx(0.62)
    assert capped_plan(R, z, 100.3, 1.0, 99.75, C)[1] == "decision risk at or under natural minimum"
    # floor kept: risk below max(0.4 ATR, $0.20)
    assert D.plan_d5({"trigger_close": 100.0, "atr": 1.0, "I": 99.75}, R, z, C)[0] is None
    # room rule kept
    zr = np.array([[100.5, 100.6, 2.0, 0.0]])
    assert D.plan_d5(r, R, zr, C)[1] == "significant opposing area inside planned 1R"
    # identical to capped_plan wherever capped_plan accepts
    p0, w0 = capped_plan(R, z, 102.0, 1.0, 99.75, C)
    assert w0 is None and D.plan_d5({"trigger_close": 102.0, "atr": 1.0, "I": 99.75}, R, z, C) == (p0, None)
