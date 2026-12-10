"""Unit tests for Adaptive Playbook V1 (grades, scoring arithmetic, exit precedence, cap, mirror)."""
import numpy as np
import pytest

import apv1 as Q
import model as F

C = F.Contract(1, 0.02, 0.02, 0.02, 0.01, 0.02, 0.04)


def test_category_points():
    assert Q._cat(False, False, True) == 0
    assert Q._cat(True, False, True) == 1          # strength needs both observations
    assert Q._cat(True, True, False) == 2
    assert Q._cat(True, True, True) == 3
    assert Q._cat(None, True, True) == 1           # unavailable = no point


def test_grades_and_no_observation_count_filter():
    assert Q.grade_of(15, True) == "A+" and Q.grade_of(14, True) == "A+"
    assert Q.grade_of(12, True) == "A" and Q.grade_of(10, True) == "B+"
    assert Q.grade_of(9, True) == "B" and Q.grade_of(6, True) == "C" and Q.grade_of(5, True) == "D"
    assert Q.grade_of(15, False) == "F"
    # thresholds only; there is no separate observation-count key in the frozen spec
    assert set(Q.P_SC["thresholds"]) == {"A", "B", "C", "D"}
    assert not any("count" in k for k in Q.P_SC)


def mins(o, h, l, c):
    n = len(o)
    return {"t": np.arange(n) * F.MIN, "open": np.array(o, float), "high": np.array(h, float),
            "low": np.array(l, float), "close": np.array(c, float), "sid": np.zeros(n, int)}


def test_stop_first_and_no_entry_minute_target():
    m = mins([10, 10, 10], [11, 11, 10], [9, 8, 10], [10, 10, 10])
    k, px, why = Q.run_exit(m, 0, 2, 10.0, 9.5, 10.5, 2, C)
    assert (k, why) == (0, "stop") and px == pytest.approx(9.48)        # stop active in entry minute
    m = mins([10, 10, 10], [11, 11, 10], [9.9, 9.0, 10], [10, 10, 10])
    k, px, why = Q.run_exit(m, 0, 2, 10.0, 9.5, 10.5, 2, C)
    assert why == "stop" and k == 1                                     # both touched in minute 1: stop first


def test_gap_precedence_and_target_cap():
    m = mins([10, 11, 11], [10.1, 12, 12], [9.9, 11, 11], [10, 11, 11])
    k, px, why = Q.run_exit(m, 0, 2, 10.0, 9.5, 10.5, 2, C)
    assert why == "target_gap_capped" and px == 10.5                    # no favourable gap credit
    m = mins([10, 9, 9], [10.1, 9.1, 9.1], [9.9, 8.9, 8.9], [10, 9, 9])
    k, px, why = Q.run_exit(m, 0, 2, 10.0, 9.5, 10.5, 2, C)
    assert why == "stop_gap" and px == pytest.approx(8.98)


def test_scheduled_market_exit_before_range():
    m = mins([10, 10, 10.2, 10], [10.1, 10.1, 10.6, 10], [9.9, 9.9, 9.0, 10], [10, 10, 10, 10])
    k, px, why = Q.run_exit(m, 0, 3, 10.0, 9.5, 10.55, 2, C)
    assert (k, why) == (2, "market") and px == pytest.approx(10.18)


def test_trade_through_required():
    m = mins([10, 10, 10], [10.1, 10.505, 10.51], [9.9, 9.9, 9.9], [10, 10, 10])
    k, px, why = Q.run_exit(m, 0, 2, 10.0, 9.0, 10.5, 9, C)
    assert (k, why) == (2, "target")


def test_short_mirror_minutes():
    m = mins([10, 10.6], [10.7, 10.7], [9.9, 10.5], [10, 10.6])
    mN = {**m, "open": -m["open"], "high": -m["low"], "low": -m["high"], "close": -m["close"]}
    # short entry at 10 (N=-10), stop 10.5 (N=-10.5): high 10.7 in minute 0 -> stop first
    k, px, why = Q.run_exit(mN, 0, 1, -10.0, -10.5, -9.0, 9, C)
    assert why == "stop" and -px == pytest.approx(10.52)


def test_ceiling_formula_preserves_rr():
    close, stop, tgt = 100.0, 99.0, 101.2
    rho = close + 0.02 - stop
    ceiling = min(close + 0.25 * rho, (tgt + stop) / 2)
    assert ceiling == pytest.approx(100.1)
    assert tgt - ceiling >= ceiling - stop - 1e-12
