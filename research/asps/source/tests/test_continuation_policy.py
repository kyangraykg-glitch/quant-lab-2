from copy import deepcopy

import numpy as np
import pandas as pd
import pytest

from strategy.continuation_policy import MINUTE, confirmed_pivot, entry_rows, protect
from scripts.strategy_v2 import rules
from strategy import engine_v2 as V


@pytest.mark.parametrize("d", [1, -1])
def test_retest_equality_and_episode_extreme(d):
    lows = d * np.array([96., 99., 99.5, 99.75, 99.95])
    highs = d * np.array([101., 101., 101., 101., 101.])
    cx = pd.DataFrame({"L": lows if d > 0 else highs,
                       "H": highs if d > 0 else lows,
                       "C": np.full(5, d * 100.25), "A": [2., 2., 2., 1., 4.]})
    opp = {"fam": "A", "d": d, "level": d * 100.,
           "rows": [(1, 101. * d, 99. * d, "retest"),
                    (2, 101. * d, 99.5 * d, "retest"),
                    (3, 101. * d, 99.75 * d, "retest")]}
    rows = list(entry_rows({"cx": cx}, opp, ("C1",)))
    assert [r[4] for r in rows] == [0.5, 1., 0.25]
    assert [bool(r[5]) for r in rows] == [False, True, False]


def test_pivot_not_visible_before_confirmation():
    X = {"frac": {1: (np.array([3, 5]), np.array([5, 7]), np.array([101., 102.]))}}
    assert confirmed_pivot(X, 1, 1, 4) is None
    assert confirmed_pivot(X, 1, 1, 5) == (3, 5, 101.)
    assert confirmed_pivot(X, 1, 3, 7) == (5, 7, 102.)


@pytest.mark.parametrize("d", [1, -1])
def test_d1_next_minute_gap_and_original_risk(monkeypatch, d):
    monkeypatch.setattr(V, "_deterioration", lambda *args: (None, None, None))
    R = rules()
    t = np.arange(4) * MINUTE
    favorable = d * np.array([100.5, 100.2, 100.2, 100.])
    adverse = d * np.array([99.5, 99.9, 99.9, 100.])
    m = {"t": t, "sid": np.zeros(4, int), "flat": [3],
         "open": d*np.array([100., 100., 100., 100.]),
         "high": favorable if d > 0 else adverse, "low": adverse if d > 0 else favorable}
    X = {"cx": pd.DataFrame({"t": t, "A": 1., "st15": "", "al15": 0}),
         "frac": {-d: (np.array([], int), np.array([], int), np.array([]))}}
    entry = {"e": 0, "mode": "intraday", "fill": 100.*d, "risk": 1.,
             "stop": 99.*d, "target_R": 2.}
    result = protect(R, X, m, entry, d, 99.*d, "D1", 2, {})
    assert result["why"] == "stop_gap" and result["xi"] == 1
    assert result["R"] == 0.
    assert result["management_events"][0]["active_ns"] == MINUTE
    assert result["management_events"][0]["original_risk"] == 1.
    assert result["management_events"][0]["revised_stop"] == pytest.approx(100.04*d)
    ambiguous = deepcopy(m)
    ambiguous["high"][0], ambiguous["low"][0] = max(101.*d, 99.*d), min(101.*d, 99.*d)
    stopped = protect(R, X, ambiguous, entry, d, 99.*d, "D1", 2, {})
    assert stopped["why"] == "stop" and stopped["xi"] == 0 and not stopped["management_events"]


@pytest.mark.parametrize("d", [1, -1])
def test_deep_retest_requires_reclaim_and_sequential_confirmations(d):
    c = d * np.array([101., 100.2, 100.1, 100.5, 100.4, 100.3, 100.8, 101.1, 101.4])
    low = d * np.array([99.9, 99.4, 100., 100.1, 100.1, 100.2, 100.3, 100.7, 101.])
    high = d * np.array([102., 100.6, 100.5, 101., 100.8, 100.7, 100.9, 101.2, 101.5])
    cx = pd.DataFrame({"C": c, "L": low if d > 0 else high,
                       "H": high if d > 0 else low, "A": 1.})
    X = {"cx": cx, "frac": {d: (np.array([3]), np.array([4]), np.array([d*101.])),
                            -d: (np.array([5]), np.array([6]), np.array([d*100.2]))}}
    opp = {"fam": "A", "d": d, "level": d*100.,
           "rows": [(j, d*100.6, d*99.4, "retest") for j in range(1, 8)]}
    rows = list(entry_rows(X, opp, ("C2",)))
    assert all(x[5] == "await confirmed recovery swings" for x in rows[:5])
    assert rows[5][1] == d*101. and rows[5][5] is None
    assert rows[6][5] == "await fresh recovery cross"


@pytest.mark.parametrize("d", [1, -1])
def test_structural_stop_requires_both_inputs(monkeypatch, d):
    monkeypatch.setattr(V, "_deterioration", lambda *args: (None, None, None))
    t = np.arange(5) * MINUTE
    favorable = d * np.array([100.5, 100.6, 100.7, 100.4, 100.])
    adverse = d * np.array([99.8, 100.2, 100.3, 100.1, 100.])
    m = {"t": t, "sid": np.zeros(5, int), "flat": [4],
         "open": d * np.array([100., 100.4, 100.5, 100.4, 100.]),
         "high": favorable if d > 0 else adverse,
         "low": adverse if d > 0 else favorable}
    X = {"cx": pd.DataFrame({"t": t, "A": 1., "st15": "", "al15": 0}),
         "frac": {-d: (np.array([1]), np.array([3]), np.array([d*100.25]))}}
    ent = {"e": 0, "mode": "intraday", "fill": 100.*d, "risk": 1.,
           "stop": 99.*d, "target_R": 2.}
    result = protect(rules(), X, m, ent, d, 99.05*d, "D2", 2, {})
    assert result["xi"] == 3 and result["why"] == "stop"
    assert result["exit"] == pytest.approx(d*100.20)
    assert result["management_events"][0]["active_ns"] == 3*MINUTE
