"""NYSE sessions in America/New_York: holidays, DST and early closes."""
from __future__ import annotations

import pandas as pd


def sessions(start, end, calendar: str, tz: str) -> pd.DataFrame:
    """One row per session: open/close as tz-aware ET, early_close flag. Index = session date."""
    import exchange_calendars as xcals

    cal = xcals.get_calendar(calendar)
    start = max(pd.Timestamp(start), cal.first_session)
    end = min(pd.Timestamp(end), cal.last_session)
    sch = cal.schedule.loc[start.normalize():end.normalize(), ["open", "close"]]
    out = pd.DataFrame({"open": sch["open"].dt.tz_convert(tz), "close": sch["close"].dt.tz_convert(tz)})
    out.index = pd.DatetimeIndex(out.index.date, name="session")
    out["early_close"] = (out["close"] - out["open"]) < pd.Timedelta(hours=6, minutes=30)
    return out
