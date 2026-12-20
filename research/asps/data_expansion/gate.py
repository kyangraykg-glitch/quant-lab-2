"""Data gate for the authorized data expansion (allocation.json, committed before any download).

Every request of this package passes check_bars or check_corporate_actions. The gate refuses:
- any instrument not enabled in the allocation (sealed, previously examined, conditional large caps included);
- any time outside 2016-01-04 00:00 ET .. 2021-12-31 23:59:59 ET (2022-2026 never requested);
- any feed other than SIP, any timeframe other than 30Min, any adjustment other than raw/split;
- an allocation file whose SHA-256 does not match allocation.sha256.
The lab5 gate (source/lab5/safety.py) is not modified; this gate extends access only for the approved
instruments and period, and only for this package."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
TZ = "America/New_York"
NEVER = {"GLD", "TLT", "XLE", "DIA", "TSLA", "AAPL", "NVDA", "PLTR"}   # sealed or previously examined


class Refused(PermissionError):
    pass


def allocation() -> dict:
    raw = (HERE / "allocation.json").read_bytes()
    want = (HERE / "allocation.sha256").read_text().split()[0]
    if hashlib.sha256(raw).hexdigest() != want:
        raise Refused("allocation.json does not match its committed checksum")
    return json.loads(raw)


def window(a=None):
    a = a or allocation()
    s, e = a["enabled_downloads"]["request_window_et"]
    return pd.Timestamp(s, tz=TZ), pd.Timestamp(e, tz=TZ)


def _ts(x):
    x = pd.Timestamp(x)
    return x.tz_localize(TZ) if x.tzinfo is None else x.tz_convert(TZ)


def check_symbol(sym, a=None):
    a = a or allocation()
    if sym in NEVER or sym not in a["enabled_downloads"]["symbols"]:
        raise Refused(f"{sym} is not enabled by the allocation")


def check_bars(sym, start, end, timeframe, adjustment, feed, a=None):
    a = a or allocation()
    check_symbol(sym, a)
    lo, hi = window(a)
    s, e = _ts(start), _ts(end)
    if s < lo or e > hi or s > e:
        raise Refused(f"{sym} {s}..{e} is outside the allocated window")
    b = a["enabled_downloads"]["bars"]
    if timeframe != b["timeframe"] or adjustment not in b["adjustments"] or feed != a["provider"]["feed"]:
        raise Refused(f"{timeframe}/{adjustment}/{feed} not allocated")


def check_corporate_actions(symbols, start, end, types, a=None):
    a = a or allocation()
    for s in symbols:
        check_symbol(s, a)
    c = a["enabled_downloads"]["corporate_actions"]
    if str(start) < c["window"][0] or str(end) > c["window"][1] or not set(types) <= set(c["types"]):
        raise Refused("corporate-action request outside the allocation")


def check_frame(df, a=None):
    """Post-download check: no bar outside the allocated window."""
    lo, hi = window(a)
    if len(df) and (df.index.min() < lo or df.index.max() > hi):
        raise Refused("downloaded bars fall outside the allocated window")


def amendment_1() -> dict:
    raw = (HERE / "allocation_amendment_1.json").read_bytes()
    want = (HERE / "allocation_amendment_1.sha256").read_text().split()[0]
    if hashlib.sha256(raw).hexdigest() != want:
        raise Refused("allocation_amendment_1.json does not match its committed checksum")
    return json.loads(raw)


def check_dividend_daily(sym, start, end, timeframe, adjustment, feed):
    """Amendment 1: dividend-adjusted daily bars for the same instruments and period only."""
    a, m = allocation(), amendment_1()["adds"]
    check_symbol(sym, a)
    if sym not in m["symbols"]:
        raise Refused(f"{sym} not in amendment 1")
    lo, hi = (pd.Timestamp(x, tz=TZ) for x in m["request_window_et"])
    s, e = _ts(start), _ts(end)
    if s < lo or e > hi or s > e:
        raise Refused("outside the amendment window")
    if (timeframe, adjustment, feed) != (m["timeframe"], m["adjustment"], m["feed"]):
        raise Refused(f"{timeframe}/{adjustment}/{feed} not allowed by amendment 1")


def amendment_2() -> dict:
    raw = (HERE / "allocation_amendment_2.json").read_bytes()
    want = (HERE / "allocation_amendment_2.sha256").read_text().split()[0]
    if hashlib.sha256(raw).hexdigest() != want:
        raise Refused("allocation_amendment_2.json does not match its committed checksum")
    return json.loads(raw)


def check_paper_bars(sym, start, end, timeframe, adjustment, feed, now):
    """Amendment 2: HTC-A paper observation. SPY/QQQ 30Min raw SIP only, from 2026-07-01 (restricted warm-up),
    no request before the first observation session has closed, no end later than now - 16 minutes, not after expiry."""
    m = amendment_2()["adds"]
    if sym not in m["symbols"] or sym in NEVER:
        raise Refused(f"{sym} not in amendment 2")
    if (timeframe, adjustment, feed) != (m["timeframe"], m["adjustment"], m["feed"]):
        raise Refused(f"{timeframe}/{adjustment}/{feed} not allowed by amendment 2")
    s, e, n = _ts(start), _ts(end), _ts(now)
    if n < pd.Timestamp(m["no_request_before_et"], tz=TZ) or n > pd.Timestamp(m["expires_et"], tz=TZ):
        raise Refused("paper-observation requests are not allowed at this time")
    if s < pd.Timestamp(m["request_window_first_et"], tz=TZ) or s > e or e > n - pd.Timedelta(minutes=16):
        raise Refused(f"{sym} {s}..{e} outside the amendment-2 window")


def amendment_3() -> dict:
    raw = (HERE / "allocation_amendment_3.json").read_bytes()
    want = (HERE / "allocation_amendment_3.sha256").read_text().split()[0]
    if hashlib.sha256(raw).hexdigest() != want:
        raise Refused("allocation_amendment_3.json does not match its committed checksum")
    return json.loads(raw)


def check_recent_bars(sym, start, end, timeframe, adjustment, feed, now):
    """Amendment 3: consolidated evaluation. SPY/QQQ only; 1Min split or 1Day raw/split SIP; 2025-01-01 .. 2026-12-18
    (latest completed session at the amendment); no end later than now - 16 minutes."""
    m = amendment_3()["adds"]
    if sym not in m["symbols"] or sym in NEVER:
        raise Refused(f"{sym} not in amendment 3")
    if not any((timeframe, adjustment, feed) == (b["timeframe"], b["adjustment"], b["feed"]) for b in m["bars"]):
        raise Refused(f"{timeframe}/{adjustment}/{feed} not allowed by amendment 3")
    s, e, n = _ts(start), _ts(end), _ts(now)
    lo, hi = pd.Timestamp(m["request_window_first_et"], tz=TZ), pd.Timestamp(m["request_window_last_et"], tz=TZ)
    if s < lo or s > e or e > hi or e > n - pd.Timedelta(minutes=16):
        raise Refused(f"{sym} {s}..{e} outside the amendment-3 window")
