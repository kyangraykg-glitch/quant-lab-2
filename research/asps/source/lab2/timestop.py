"""Time stop of docs/rules.md section 7 (Q10), from the calendar only.

The latest possible exit: the open of the 15m bar on the second trading day after entry whose
start has the entry bar's time of day; on a shorter session, that session's last 15m close;
never past the last bar of the data. Used to bound one-trade-at-a-time without simulating exits.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import ns


class TimeStop:
    def __init__(self, b15: pd.DataFrame, sessions_ahead: int):
        self.start = ns(b15.index)
        self.end = ns(b15["end"])
        self.sess = pd.DatetimeIndex(b15["session"]).as_unit("ns").asi8
        self.days = np.unique(self.sess)
        self.k = sessions_ahead
        self.tz = b15.index.tz

    def exit_ns(self, entry_time: pd.Timestamp) -> int:
        e = int(ns([entry_time])[0])
        i = int(np.searchsorted(self.start, e))
        d = int(np.searchsorted(self.days, self.sess[i]))
        if d + self.k >= len(self.days):
            return int(self.end[-1])
        day = self.days[d + self.k]
        tod = pd.Timestamp(entry_time).tz_convert(self.tz)
        want = pd.Timestamp(day).tz_localize(self.tz) + pd.Timedelta(hours=tod.hour, minutes=tod.minute)
        lo, hi = np.searchsorted(self.sess, day, "left"), np.searchsorted(self.sess, day, "right")
        j = lo + int(np.searchsorted(self.start[lo:hi], int(ns([want])[0])))
        return int(self.start[j]) if j < hi else int(self.end[hi - 1])
