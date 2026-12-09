"""Regular-session bars from 1-minute bars (docs/rules.md section 1).

Bars are anchored at the session open and never span two sessions. Every bar carries
`end`, the moment it closes; a bar is usable only at or after `end`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import ns


def rth_minutes(minutes_utc: pd.DataFrame, sess: pd.DataFrame) -> pd.DataFrame:
    """Keep minutes whose start lies in [open, close) of a session; tag each with its session."""
    idx = pd.DatetimeIndex(minutes_utc.index).as_unit("ns")
    t = ns(idx)
    o = ns(sess["open"])
    c = ns(sess["close"])
    pos = np.searchsorted(o, t, side="right") - 1
    ok = pos >= 0
    ok[ok] &= t[ok] < c[pos[ok]]
    out = minutes_utc.loc[ok].copy()
    out.index = idx[ok].tz_convert(sess["open"].dt.tz)
    out["session"] = sess.index[pos[ok]]
    return out


def aggregate(rth: pd.DataFrame, sess: pd.DataFrame, minutes: int, min_coverage: float) -> pd.DataFrame:
    """Aggregate session-tagged 1-minute bars into `minutes`-long bars anchored at the open."""
    tf = pd.Timedelta(minutes=minutes).value
    open_ns = ns(sess["open"].reindex(rth["session"]))
    close_ns = ns(sess["close"].reindex(rth["session"]))
    k = (ns(rth.index) - open_ns) // tf
    df = pd.DataFrame(
        {
            "session": rth["session"].to_numpy(),
            "k": k,
            "open": rth["open"].to_numpy(),
            "high": rth["high"].to_numpy(),
            "low": rth["low"].to_numpy(),
            "close": rth["close"].to_numpy(),
            "volume": rth["volume"].to_numpy(),
            "o_ns": open_ns,
            "c_ns": close_ns,
        }
    )
    g = df.groupby(["session", "k"], sort=True)
    out = g.agg(
        open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
        volume=("volume", "sum"), n_minutes=("open", "size"), o_ns=("o_ns", "first"), c_ns=("c_ns", "first"),
    ).reset_index()
    start = out["o_ns"].to_numpy() + out["k"].to_numpy() * tf
    end = np.minimum(start + tf, out["c_ns"].to_numpy())
    tz = rth.index.tz
    out["start"] = pd.DatetimeIndex(start, tz="UTC").tz_convert(tz)
    out["end"] = pd.DatetimeIndex(end, tz="UTC").tz_convert(tz)
    expected = (end - start) // pd.Timedelta(minutes=1).value
    out["expected_minutes"] = expected
    out["short_bar"] = (end - start) < tf
    out["low_coverage"] = out["n_minutes"] < min_coverage * expected
    out["last_of_session"] = out.groupby("session")["k"].transform("max") == out["k"]
    out = out.drop(columns=["o_ns", "c_ns", "k"]).set_index("start")
    return out


def build_all(minutes_utc: pd.DataFrame, sess: pd.DataFrame, cfg) -> dict[str, pd.DataFrame]:
    rth = rth_minutes(minutes_utc, sess)
    cov = cfg["session.min_coverage_flag"]
    return {
        "1m": rth,
        "15m": aggregate(rth, sess, cfg["bars.tf_15m_min"], cov),
        "1h": aggregate(rth, sess, cfg["bars.tf_1h_min"], cov),
        "4h": aggregate(rth, sess, cfg["bars.tf_4h_min"], cov),
    }


def truncate_minutes(minutes: pd.DataFrame, cut_ns: int) -> pd.DataFrame:
    """Minutes that had fully closed by cut_ns (start + 1 minute <= cut)."""
    t = ns(minutes.index)
    return minutes.loc[t + pd.Timedelta(minutes=1).value <= cut_ns]


def closed_bars(bars: pd.DataFrame, cut_ns: int) -> pd.DataFrame:
    """Bars whose end is at or before cut_ns. A bar still forming at the cut is dropped."""
    return bars.loc[ns(bars["end"]) <= cut_ns]
