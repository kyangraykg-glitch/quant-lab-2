import numpy as np
import pandas as pd

from lab2.pivots import break_times, find_pivots, trend_up


def bars(highs, lows=None, closes=None):
    n = len(highs)
    start = pd.date_range("2020-01-02 09:30", periods=n, freq="1h", tz="America/New_York")
    lows = np.asarray(highs) - 1 if lows is None else lows
    closes = (np.asarray(highs) + np.asarray(lows)) / 2 if closes is None else closes
    return pd.DataFrame({"open": closes, "high": highs, "low": lows, "close": closes,
                         "end": start + pd.Timedelta(hours=1)}, index=start)


def test_pivot_invisible_until_n_bars_close():
    b = bars([1, 2, 5, 3, 2, 1, 1])
    h, _ = find_pivots(b, 2)
    assert list(h.idx) == [2]
    conf = h.confirmed_ns[0]
    assert conf == b["end"].iloc[4].value          # end of bar i+N
    assert h.known(conf - 1) == 0 and h.known(conf) == 1


def test_tie_goes_to_first_bar():
    h, _ = find_pivots(bars([1, 2, 5, 5, 2, 1, 1]), 2)
    assert list(h.idx) == [2]


def test_trend_and_breaks():
    hs = [1, 3, 2, 4, 3, 5, 4, 6, 5, 7, 6]
    b = bars(hs, lows=np.asarray(hs) - 1.5)
    h, l = find_pivots(b, 1)
    end = b["end"].iloc[-1].value
    assert trend_up(h, l, end)
    brk = break_times(h, b)
    assert (brk[:-1] < np.iinfo(np.int64).max).all()
