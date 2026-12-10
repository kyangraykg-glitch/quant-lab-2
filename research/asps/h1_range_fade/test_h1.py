import numpy as np
import pandas as pd

import h1
from model import Contract, MIN
from scripts.strategy_v2 import rules

C = Contract(1, .02, .02, .02, .01, .02, .04)


def row(**k):
    base = dict(atr=1.0, trigger_close=100.0, zone_lo=99.0, zone_hi=99.4, mid=101.5, jd=0)
    return {**base, **k}


def X(zones):
    return {"zones": [np.array(zones, dtype=float).reshape(-1, 4)]}


def test_plan_geometry_and_allowance():
    R = rules()
    p, why = h1.plan(R, X([]), row(), C)
    assert why is None
    assert p["stop"] == 99.0 - .05 * 1.0
    assert abs(p["risk"] - (100.02 - p["stop"])) < 1e-12
    assert p["target"] == 101.5 and p["target_source"] == "midpoint"
    assert abs(p["target_dist"] - (101.5 - 100.02)) < 1e-12
    assert abs(p["limit"] - (100 + .25 * p["target_dist"])) < 1e-12


def test_target_is_nearer_of_zone_and_midpoint_and_never_extended():
    R = rules()
    p, _ = h1.plan(R, X([[100.9, 101.0, 2, 1], [100.5, 100.6, 1, 1]]), row(), C)
    assert p["target"] == 100.9 and p["target_source"] == "zone"   # weak zone ignored
    p, why = h1.plan(R, X([[100.3, 100.4, 3, 1]]), row(), C)
    assert p is None and why == "target under 0.5R"


def test_cost_share_and_floor():
    R = rules()
    p, why = h1.plan(R, X([]), row(atr=.5, trigger_close=100, zone_lo=99.75, zone_hi=99.8, mid=101), C)
    assert why == "stressed cost >= 10% of planned risk"  # rho = 0.295
    p, why = h1.plan(R, X([]), row(zone_lo=99.9, zone_hi=99.95), C)
    assert why == "stop under existing floor"


def test_strongly_bearish_4h():
    b = lambda st, c: pd.Series(dict(st4h=st, C=c, hi4h=110., lo4h=100.))
    assert h1.strongly_bearish_4h(b("bearish", 104))
    assert not h1.strongly_bearish_4h(b("bearish", 106))
    assert not h1.strongly_bearish_4h(b("neutral", 101))


def test_same_session_exit_and_no_ema():
    n = 6
    m = dict(t=np.arange(n, dtype=np.int64) * MIN, open=np.array([100, 100.1, 100.2, 100.1, 100.3, 100.2]),
             high=np.array([100.1, 100.2, 100.3, 100.2, 100.35, 100.3]), low=np.array([99.9] * n),
             close=np.array([100.] * n), sid=np.zeros(n, dtype=int), flat=np.array([4]))
    p = {"stop": 99.0, "target": 101.0}
    k, px, why = h1.exit_same_session(None, None, m, 0, 100.02, p, C)
    assert (k, why) == (4, "session_exit") and abs(px - 100.28) < 1e-12
    m["high"][2] = 101.01
    k, px, why = h1.exit_same_session(None, None, m, 0, 100.02, p, C)
    assert (k, px, why) == (2, 101.0, "target")
    m["high"][2] = 101.0  # touch without trade-through does not fill
    assert h1.exit_same_session(None, None, m, 0, 100.02, p, C)[2] == "session_exit"
