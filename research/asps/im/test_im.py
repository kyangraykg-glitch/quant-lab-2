"""Synthetic tests for im.py."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import im  # noqa: E402


def fake(n_sess=3, bars=13, close0=100.0, last_move=(0.5, -0.5, 0.3), first_move=(1.0, -1.0, 0.0)):
    days = pd.bdate_range("2020-01-06", periods=n_sess)
    rows = []
    c = close0
    for s, d in enumerate(days):
        for k in range(bars if s != 1 or bars == 13 else 7):
            st = pd.Timestamp(f"{d.date()} 09:30", tz=im.TZ) + pd.Timedelta(minutes=30 * k)
            o = c
            if k == 0:
                c = o + first_move[s]
            elif k == 12:
                c = o + last_move[s]
            rows.append({"start": st, "open": o, "high": max(o, c) + 0.1, "low": min(o, c) - 0.1, "close": c, "s": s})
    b = pd.DataFrame(rows)
    return SimpleNamespace(sym="X", b30=b, sess=pd.DataFrame(index=days), reserved=np.zeros(n_sess, bool), atr=np.ones(n_sess))


def test_signal_outcome_and_cost():
    I = fake()
    T = im.sessions(I, {}, np.array(["mixed"] * 3, object))
    assert list(T.s) == [1, 2]                    # session 0 has no prior close
    t = T.set_index("s").loc[1]
    assert t.d == -1 and np.isclose(t.r_last, -0.5 / t.o12) and np.isclose(t.g, 0.5 / t.o12)
    assert np.isclose(t.n, t.g - 0.04 / t.o12)
    t2 = T.set_index("s").loc[2]
    assert t2.d == 0 and not t2.qualifies          # r1 = 0 -> no trade


def test_dividend_added_to_signal():
    I = fake(first_move=(1.0, -0.4, 0.0))
    T = im.sessions(I, {I.sess.index[1]: 0.5}, np.array(["mixed"] * 3, object))
    assert T.set_index("s").loc[1].d == 1          # -0.4 move + 0.5 dividend = +0.1


def test_half_day_excluded():
    I = fake()
    I.b30 = I.b30[~((I.b30.s == 1) & (I.b30.index % 13 > 6))]
    T = im.sessions(I, {}, np.array(["mixed"] * 3, object))
    assert 1 not in set(T.s)


def tr(dates, n, r1=None):
    return pd.DataFrame({"entry_ns": [pd.Timestamp(f"{d} 15:30", tz=im.TZ).value for d in dates], "n": n,
                         "r1": r1 if r1 is not None else [0.01] * len(dates)})


def test_account_rules_and_goals():
    T = tr(["2020-01-06", "2020-01-06", "2020-01-07", "2020-01-08", "2020-01-09", "2020-01-13", "2020-01-14", "2020-01-15"],
           [0.01, 0.02, -0.01, -0.01, 0.01, 0.7, 0.01, 0.01], r1=[0.01, 0.02, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01])
    W = im.account(T, pd.Period("2020-01"))
    # same-session pair: larger |r1| taken (+0.02); Tue, Wed losses fill the 3-entry cap -> Thu skip_week_cap;
    # next week Mon +350 >= weekly goal 300 -> Tue, Wed skip_week_stop
    assert W["skips"] == {"skip_open": 1, "skip_week_cap": 1, "skip_week_stop": 2}
    assert np.isclose(W["net_pnl"], 500 * (0.02 - 0.01 - 0.01 + 0.7))
    assert W["weeks_goal_met"] == 1 and W["max_exposure"] == 500


def test_metrics_pf_dd():
    m = im.metrics([0.01, -0.02, 0.03, -0.01])
    assert m["profit_factor"] == round(0.04 / 0.03, 3) and m["max_drawdown_pct_unit_notional"] == 2.0
