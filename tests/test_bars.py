import pandas as pd

from lab2.bars import aggregate, build_all, closed_bars, rth_minutes, truncate_minutes
from lab2.config import ns
from tests.helpers import cfg, minutes_for


def test_session_cuts_full_and_early_close():
    # 2019-11-29 is an early close (13:00); 2019-12-02 a full day.
    m, sess = minutes_for(["2019-11-29", "2019-12-02"])
    b = build_all(m, sess, cfg())
    d1 = pd.Timestamp("2019-11-29").date()
    h1 = b["1h"]
    early = h1[h1["session"].dt.date == d1]
    full = h1[h1["session"].dt.date != d1]
    assert [t.strftime("%H:%M") for t in early.index] == ["09:30", "10:30", "11:30", "12:30"]
    assert early["end"].iloc[-1].strftime("%H:%M") == "13:00"
    assert [t.strftime("%H:%M") for t in full.index] == ["09:30", "10:30", "11:30", "12:30", "13:30", "14:30", "15:30"]
    assert full["end"].iloc[-1].strftime("%H:%M") == "16:00" and full["short_bar"].iloc[-1]
    h4 = b["4h"]
    assert [(t.strftime("%H:%M"), e.strftime("%H:%M")) for t, e in zip(h4.index, h4["end"])] == [
        ("09:30", "13:00"), ("09:30", "13:30"), ("13:30", "16:00")]
    assert len(b["15m"]) == 14 + 26


def test_premarket_dropped_and_ohlc():
    m, sess = minutes_for(["2019-12-02"])
    extra = m.iloc[:5].copy()
    extra.index = extra.index - pd.Timedelta(hours=2)
    rth = rth_minutes(pd.concat([extra, m]).sort_index(), sess)
    assert len(rth) == 390
    b15 = aggregate(rth, sess, 15, 0.5)
    first = rth.iloc[:15]
    assert b15["open"].iloc[0] == first["open"].iloc[0]
    assert b15["high"].iloc[0] == first["high"].max()
    assert b15["close"].iloc[0] == first["close"].iloc[-1]


def test_partial_bar_not_closed_after_truncation():
    m, sess = minutes_for(["2019-12-02"])
    cut = ns([pd.Timestamp("2019-12-02 10:50", tz="America/New_York")])[0]
    b = build_all(truncate_minutes(m, cut), sess, cfg())
    assert len(closed_bars(b["1h"], cut)) == 1      # 09:30-10:30 only; 10:30 bar still forming
    assert len(closed_bars(b["15m"], cut)) == 5     # up to the 10:30-10:45 bar
    assert len(closed_bars(b["4h"], cut)) == 0
