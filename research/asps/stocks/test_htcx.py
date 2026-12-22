"""Synthetic tests for htcx.py (no market data)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import htcx  # noqa: E402

TZ = htcx.TZ


def ns(s):
    return pd.Timestamp(s, tz=TZ).value


def tr(rows):
    return pd.DataFrame([{"sym": s, "entry_time": ns(a), "exit_time": ns(b), "R": r, "risk": 1.0, "fill": 100.0}
                         for s, a, b, r in rows])


def test_overlay_one_position_cap_and_two_losses():
    T = tr([("A", "2020-01-06 10:00", "2020-01-06 15:00", -1.0),
            ("B", "2020-01-06 11:00", "2020-01-06 12:00", 5.0),      # overlaps A -> position open
            ("C", "2020-01-07 10:00", "2020-01-07 15:00", -1.0),
            ("D", "2020-01-08 10:00", "2020-01-08 15:00", 2.0),      # after two losses -> skip
            ("E", "2020-01-13 10:00", "2020-01-13 15:00", 1.0)])
    W = htcx.overlay(T, pd.Period("2020-01"))
    assert W["skips"] == {"skip_position_open": 1, "skip_two_losses": 1}
    assert np.isclose(W["net_pnl"], 500 * 0.01 * (-1 - 1 + 1)) and W["trades"] == 3


def test_overlay_week_goal_and_cap():
    # +60R*1% = 60% of capital -> weekly goal met, later entries that week skipped
    T = tr([("A", "2020-01-06 10:00", "2020-01-06 11:00", 60.0), ("B", "2020-01-07 10:00", "2020-01-07 11:00", 1.0),
            ("C", "2020-01-13 10:00", "2020-01-13 11:00", 1.0), ("D", "2020-01-14 10:00", "2020-01-14 11:00", 1.0),
            ("E", "2020-01-15 10:00", "2020-01-15 11:00", 1.0), ("F", "2020-01-16 10:00", "2020-01-16 11:00", 1.0)])
    W = htcx.overlay(T, pd.Period("2020-01"))
    assert W["skips"] == {"skip_week_goal": 1, "skip_week_cap": 1}
    assert W["weeks_goal_met"] == 1


def test_overlay_month_goal_and_constant_capital():
    T = tr([("A", "2020-01-06 10:00", "2020-01-06 11:00", 240.0), ("B", "2020-01-13 10:00", "2020-01-13 11:00", 1.0)])
    W = htcx.overlay(T, pd.Period("2020-01"), capital=10_000.0)
    assert W["skips"] == {"skip_month_goal": 1} and W["months_goal_met"] == 1 and W["max_exposure"] == 10_000.0


def test_events_split_special_and_ratio_jump():
    sess = pd.DataFrame(index=pd.DatetimeIndex(pd.bdate_range("2020-01-06", periods=6)))
    d = sess.index
    CA = pd.DataFrame([{"type": "forward_splits", "symbol": "X", "ex_date": d[2], "rate": np.nan, "special": False, "foreign": False},
                       {"type": "cash_dividends", "symbol": "X", "ex_date": d[4], "rate": 10.0, "special": True, "foreign": False},
                       {"type": "cash_dividends", "symbol": "X", "ex_date": d[1], "rate": 0.5, "special": False, "foreign": False}])
    ratio = [2, 2, 1, 1, 1, 1.5]                                   # split explained at d[2]; unexplained jump at d[5]
    R = pd.DataFrame({"symbol": "X", "date": d, "ratio": ratio, "close_r": [100.0] * 6})
    disc, why, divs, un = htcx.events("X", CA, R, sess)
    assert disc == [2, 4, 5] and why[2] == "forward_splits" and why[4] == "special_dividend_gt_5pct"
    assert divs == {1: 0.5} and un == [str(d[5].date())]


def test_eff_n():
    assert np.isclose(htcx.eff_n(np.eye(4)), 4.0) and np.isclose(htcx.eff_n(np.ones((4, 4))), 1.0)
