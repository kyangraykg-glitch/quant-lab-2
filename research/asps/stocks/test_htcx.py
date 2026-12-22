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
    dr = [0.99, 0.995, 0.995, 0.997, 0.997, 0.997]               # +0.5% step at d[1] (recorded) and +0.2% at d[3] (unrecorded)
    R = pd.DataFrame({"symbol": "X", "date": d, "ratio": ratio, "dratio": dr, "close_r": [100.0] * 6, "close_s": [50.0] * 6})
    disc, why, divs, un, inf = htcx.events("X", CA, R, sess)
    assert disc == [2, 4, 5] and why[2] == "forward_splits" and why[4] == "dividend_gt_5pct"
    assert un == [str(d[5].date())] and inf == [str(d[3].date())]
    assert divs[1] == 0.5 and np.isclose(divs[3], (1 - 0.995 / 0.997) * 100)


def test_eff_n():
    assert np.isclose(htcx.eff_n(np.eye(4)), 4.0) and np.isclose(htcx.eff_n(np.ones((4, 4))), 1.0)


def test_alias_and_reused_ticker_cutoff():
    raw = {"cash_dividends": [{"symbol": "META", "ex_date": "2021-03-01", "rate": 1.0},
                              {"symbol": "FB", "ex_date": "2023-03-01", "rate": 9.0},
                              {"symbol": "PCLN", "ex_date": "2019-01-02", "rate": 2.0}]}
    rows = htcx._ca_rows(raw)
    assert [(r["symbol"], r["rate"]) for r in rows] == [("FB", 1.0)]


def test_criteria_tiers_and_breadth():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import htcx_eval as X
    P = pd.DataFrame({"sym": ["A"] * 5 + ["B"] * 5 + ["C"] * 5, "R": [1.0] * 5 + [0.5] * 5 + [-0.2] * 5})
    br = X.breadth(P)
    assert np.isclose(br["share_positive"], 2 / 3) and np.isclose(br["top_instrument_share_of_net"], 5 / 7.5)
    good = {"win": .6, "exp": .4, "pf": 2.0, "max_dd": 10, "years_positive": 5, "worst_year": -1, "ex_top5": 3, "boot_lb90": .1}
    ok_br = {"share_positive": .7, "top_instrument_share_of_net": .2}
    assert X.criteria(good, .2, 2.5, ok_br, 5)[1] == "PASS"
    assert X.criteria(dict(good, boot_lb90=-.1), .2, 1.0, ok_br, 5)[1] == "INCONCLUSIVE"
    c, t = X.criteria(dict(good, pf=1.5, exp=.2), .06, 2.5, ok_br, 5)
    assert t == "PROMISING" and not c["C3"]
    assert X.criteria(dict(good, exp=.1), .2, 2.5, ok_br, 5)[1] == "UNSUCCESSFUL"
    assert X.criteria(good, .2, 2.5, {"share_positive": .5, "top_instrument_share_of_net": .2}, 5)[1] == "PROMISING"
