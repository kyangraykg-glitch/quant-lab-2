"""Synthetic tests for acct.py."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acct  # noqa: E402

TZ = acct.TZ


def ns(s):
    return pd.Timestamp(s, tz=TZ).value


def book(rows):
    T = pd.DataFrame(rows, columns=["entry", "exit", "ret"])
    return pd.DataFrame({"entry_ns": [ns(x) for x in T.entry], "exit_ns": [ns(x) for x in T.exit], "ret": T.ret,
                         "win": T.ret > 0, "prio": 0})


def test_capital_ladder():
    assert acct.capital(0, 500) == 500 and acct.capital(2, 900) == 500 and acct.capital(2, 1500) == 1000
    assert acct.capital(8, 25000) == 20000 and acct.capital(0, 300) == 300 and acct.capital(11, 10**6) == 40000
    assert acct.capital(0, 0) == 0


def test_one_position_and_week_cap():
    T = book([("2020-01-06 09:30", "2020-01-06 15:00", .01), ("2020-01-06 10:00", "2020-01-06 11:00", .01),
              ("2020-01-07 09:30", "2020-01-07 15:00", .01), ("2020-01-08 09:30", "2020-01-08 15:00", .01),
              ("2020-01-09 09:30", "2020-01-09 15:00", .01)])
    R = acct.simulate(T, pd.Period("2020-01"), "U")
    assert R.trades == 3 and R.skips == {"skip_open": 1, "skip_week_cap": 1}
    assert np.isclose(R.end_equity, 500 + 3 * 5)


def test_two_consecutive_losses_stop_week():
    T = book([("2020-01-06 09:30", "2020-01-06 15:00", -.01), ("2020-01-07 09:30", "2020-01-07 15:00", -.01),
              ("2020-01-08 09:30", "2020-01-08 15:00", .01), ("2020-01-13 09:30", "2020-01-13 15:00", .01)])
    R = acct.simulate(T, pd.Period("2020-01"), "U")
    assert R.trades == 3 and R.skips == {"skip_week_stop": 1}


def test_weekly_goal_stop_and_hypothetical():
    T = book([("2020-01-06 09:30", "2020-01-06 15:00", .7), ("2020-01-07 09:30", "2020-01-07 15:00", .01)])
    R = acct.simulate(T, pd.Period("2020-01"), "U")
    assert R.trades == 1 and R.skips == {"skip_week_stop": 1}       # +350 >= weekly goal 300
    R = acct.simulate(T, pd.Period("2020-01"), "H")
    assert np.isclose(R.end_equity, 500 + 150 + 0.3 * 500)


def test_monthly_goal_stop():
    rows = [(f"2020-01-{d:02d} 09:30", f"2020-01-{d:02d} 15:00", .5) for d in (6, 13, 21, 27)]
    R = acct.simulate(book(rows), pd.Period("2020-01"), "U")
    # +250, +250 (cap 500 since equity 750 < 1000 ladder? month 1 cap 500), +250 ... monthly goal 1200 never reached in 4
    assert R.trades == 4
    rows = [(f"2020-01-{d:02d} 09:30", f"2020-01-{d:02d} 15:00", 1.3) for d in (6, 13, 21, 27)]
    R = acct.simulate(book(rows), pd.Period("2020-01"), "U")
    assert R.trades == 2 and R.skips == {"skip_month_goal": 2}       # 650 + 650 >= 1200


def test_option_exit_rules():
    t0 = ns("2024-03-01 09:30")
    m = 60 * 10**9
    idx = [t0 + i * m for i in range(5)]
    bars = pd.DataFrame({"open": [10, 10, 10, 10, 10], "high": [10.2, 13.5, 10, 10, 10], "low": [9.9, 9.9, 7, 10, 10],
                         "close": [10] * 5}, index=idx)
    E, X, why = acct.option_exit(bars, t0, t0 + 10 * m, t0 + 400 * m)
    assert np.isclose(E, 10.1) and why == "target" and np.isclose(X, 1.3 * 10.1)
    bars.loc[idx[1], "low"] = 7.0
    E, X, why = acct.option_exit(bars, t0, t0 + 10 * m, t0 + 400 * m)
    assert why == "stop" and np.isclose(X, 0.8 * 10.1)             # stop first within a bar
    E, X, why = acct.option_exit(bars, t0 + 100 * m, t0 + 200 * m, t0 + 400 * m)
    assert E is None and why == "no_option_fill"


def test_option_contract_sizing_unaffordable():
    T = book([("2024-03-04 09:30", "2024-03-04 15:00", .01)])
    T["opt_E"], T["opt_X"], T["opt_reason"] = 15.0, 16.0, "time"
    R = acct.simulate(T, pd.Period("2024-03"), "O")
    assert R.trades == 0 and R.skips == {"unaffordable": 1}
