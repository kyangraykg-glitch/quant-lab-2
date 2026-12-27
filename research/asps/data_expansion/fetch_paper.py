"""Amendment 2: incremental SPY/QQQ 30Min raw SIP bars for the HTC-A paper observation. Every request passes
gate.check_paper_bars; each request is stored as its own file in dev/data/cache/paper/ (gitignored) and never
overwritten. Credentials come from the environment and are never printed; bars are never printed (warm-up bars lie
in the 2025-2026 final holdout and are restricted to initialising recognition state). Stops on the first error.

Recording-integrity correction (owner decision A-13, 2026-12-27): only bars of sessions that closed at least
paper_integrity.json's settle_minutes ago are saved, so an unfinished bar is never stored; it is requested again next time.
  python fetch_paper.py            fetch new final bars
  python fetch_paper.py --recheck  ask again for the latest observed sessions and log any difference; saved files unchanged"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd

import gate
from fetch import COLS, keys, log

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "htc"))
import paper_integrity as PI  # noqa: E402

CACHE = Path(__file__).resolve().parent.parent / "dev/data/cache/paper"


def last_start(sym):
    ps = sorted(CACHE.glob(f"{sym}_sip_raw_30m_*.parquet"))
    return max(pd.read_parquet(p).index.max() for p in ps) if ps else None


def client():
    from alpaca.data.historical import StockHistoricalDataClient
    return StockHistoricalDataClient(*keys())


def request(cl, sym, start, end, now):
    """One gated request. Bars indexed by start (New York time); may be empty."""
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

    gate.check_paper_bars(sym, start, end, "30Min", "raw", "sip", now)
    df = cl.get_stock_bars(StockBarsRequest(symbol_or_symbols=sym, timeframe=TimeFrame(30, TimeFrameUnit.Minute),
                                            start=start.to_pydatetime(), end=end.to_pydatetime(),
                                            adjustment=Adjustment.RAW, feed=DataFeed.SIP)).df
    if df.empty:
        return df
    df = df.xs(sym, level="symbol") if isinstance(df.index, pd.MultiIndex) else df
    df = df[[c for c in COLS if c in df.columns]].astype(float)
    df.index = pd.DatetimeIndex(df.index).tz_convert(gate.TZ).as_unit("ns")
    df.index.name = "start"
    if df.index.min() < start or df.index.max() > end:
        raise gate.Refused("paper bars outside the requested window")
    return df


def fetch(cl, now):
    m = gate.amendment_2()["adds"]
    end = now - pd.Timedelta(minutes=16)
    CACHE.mkdir(parents=True, exist_ok=True)
    for sym in m["symbols"]:
        ls = last_start(sym)
        start = pd.Timestamp(m["request_window_first_et"], tz=gate.TZ) if ls is None else ls + PI.BAR
        if start >= end:
            continue
        got = request(cl, sym, start, end, now)
        df = got if got.empty else PI.keep_final(got, now)
        if df.empty:
            log(kind="paper_bars", symbol=sym, rows=0, not_final=len(got))
            continue
        p = CACHE / f"{sym}_sip_raw_30m_{df.index.min():%Y%m%d%H%M}_{df.index.max():%Y%m%d%H%M}.parquet"
        if p.exists():
            raise RuntimeError("paper cache file exists; not overwritten")
        df.to_parquet(p)
        log(kind="paper_bars", symbol=sym, rows=len(df), not_final=len(got) - len(df), file=p.name)
        time.sleep(0.6)


def recheck(cl, now):
    """Request the latest settled observation sessions again (never the warm-up) and log differences from the saved bars."""
    want = (Path(gate.__file__).parent / "allocation_amendment_10.sha256").read_text().split()[0]
    raw = (Path(gate.__file__).parent / "allocation_amendment_10.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != want:
        raise gate.Refused("allocation_amendment_10.json does not match its checksum")
    m = gate.amendment_2()["adds"]
    first = max(pd.Timestamp(m["observation_start_et"]), pd.Timestamp(json.loads(raw)["limits"]["first_session"])).date()
    cut = PI.settled_cutoff(now)
    sess = PI.B.sessions(first, cut.date()).iloc[-PI.CFG["recheck_sessions"]:]
    found = []
    for sym in m["symbols"]:
        again = request(cl, sym, sess["open"].iloc[0], min(cut, now - pd.Timedelta(minutes=16)), now)
        if again.empty:
            raise RuntimeError("recheck returned no bars")
        found += PI.compare(sym, PI.load_saved(sym, CACHE), PI.keep_final(again, now), sess)
        log(kind="paper_recheck", symbol=sym, sessions=len(sess))
        time.sleep(0.6)
    PI.log_issues(found)
    print(f"recheck: {len(sess)} sessions, {len(found)} difference(s); saved bars unchanged")


def main():
    now = pd.Timestamp.now(tz=gate.TZ)
    try:
        (recheck if "--recheck" in sys.argv[1:] else fetch)(client(), now)
    except Exception as e:      # recorded, not retried
        log(kind="paper_error", error=type(e).__name__)
        sys.exit(f"stopped: {type(e).__name__}")


if __name__ == "__main__":
    main()
