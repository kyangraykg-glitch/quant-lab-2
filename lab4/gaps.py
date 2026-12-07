"""Earnings-gap proxy (rules_lab4 section 5, Q2 and Q6). Daily bars from the regular-session
minutes; ATRd = ATR(14, Wilder) on them; the gap of session d = |open(d) - close(d-1)| compared with
ATRd known at the close of session d-1. No earnings calendar is used."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab2.indicators import atr


def daily_from_rth(rth: pd.DataFrame) -> pd.DataFrame:
    g = rth.groupby("session", sort=True)
    return pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                         "close": g["close"].last()})


def gap_table(rth: pd.DataFrame, atr_len: int, mult: float) -> pd.DataFrame:
    """Per session: gap, ATRd at the previous close, gap in ATRd units, flag. The first session and
    sessions without ATRd at the previous close get NaN and no flag (`n/a`)."""
    d = daily_from_rth(rth)
    a = atr(d, atr_len)
    prev_close = d["close"].shift()
    atr_prev = pd.Series(a, index=d.index).shift()
    gap = (d["open"] - prev_close).abs()
    ratio = gap / atr_prev
    return pd.DataFrame({"gap": gap, "atr_d_prev": atr_prev, "gap_atr": ratio,
                         "known": ratio.notna(), "big": (ratio > mult).fillna(False)})


def tag(gt: pd.DataFrame, entry_time, exit_time) -> dict:
    """Gap at entry (the entry session's own opening gap) and gap in hold (a later session's opening
    gap up to and including the exit session). exit_time may be an upper bound (time stop)."""
    tz_free = lambda t: pd.Timestamp(t).tz_localize(None).normalize()
    e, x = tz_free(entry_time), tz_free(exit_time)
    at = gt.loc[e] if e in gt.index else None
    hold = gt[(gt.index > e) & (gt.index <= x)]
    known_at = bool(at is not None and at["known"])
    return {"gap_at_entry": ("n/a" if not known_at else bool(at["big"])),
            "gap_at_entry_atr": float(at["gap_atr"]) if known_at else np.nan,
            "gap_in_hold": ("n/a" if len(hold) and not hold["known"].all() and not hold["big"].any()
                            else bool(hold["big"].any())),
            "gap_in_hold_max_atr": float(hold["gap_atr"].max()) if len(hold) else np.nan}
