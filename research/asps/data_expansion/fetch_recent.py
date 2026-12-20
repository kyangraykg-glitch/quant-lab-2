"""Amendment 3: SPY/QQQ 2025-01-01..2026-12-18 for the consolidated evaluation. Every request passes
gate.check_recent_bars. 1Min split-adjusted SIP bars (all hours, UTC index named 'start', columns open/high/low/close/volume:
the lab5_ref format) per symbol and calendar year; 1Day raw and split SIP bars for the split check. Files go to
dev/data/cache/recent/ (gitignored) and are never overwritten. Credentials come from the environment and are never
printed; bars are never printed. Stops on the first error (logged, not retried)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd

import gate
from fetch import keys, log

CACHE = Path(__file__).resolve().parent.parent / "dev/data/cache/recent"
COLS = ["open", "high", "low", "close", "volume"]


def request(cl, sym, start, end, tf, adj, now):
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
    name = {"1Min": TimeFrame(1, TimeFrameUnit.Minute), "1Day": TimeFrame.Day}
    gate.check_recent_bars(sym, start, end, tf, adj, "sip", now)
    df = cl.get_stock_bars(StockBarsRequest(symbol_or_symbols=sym, timeframe=name[tf], start=start.to_pydatetime(),
                                            end=end.to_pydatetime(), adjustment=Adjustment(adj), feed=DataFeed.SIP)).df
    if df.empty:
        raise RuntimeError(f"no bars returned for {sym} {tf} {adj}")
    df = df.xs(sym, level="symbol") if isinstance(df.index, pd.MultiIndex) else df
    df = df[COLS].astype(float)
    df.index = pd.DatetimeIndex(df.index).tz_convert("UTC").as_unit("ns")
    df.index.name = "start"
    if df.index.min() < start.tz_convert("UTC") or df.index.max() > end.tz_convert("UTC"):
        raise gate.Refused("bars outside the requested window")
    return df


def save(df, p):
    if p.exists():
        raise RuntimeError(f"cache file exists; not overwritten: {p.name}")
    df.to_parquet(p)


def main():
    from alpaca.data.historical import StockHistoricalDataClient
    m = gate.amendment_3()["adds"]
    now = pd.Timestamp.now(tz=gate.TZ)
    lo, hi = pd.Timestamp(m["request_window_first_et"], tz=gate.TZ), pd.Timestamp(m["request_window_last_et"], tz=gate.TZ)
    cl = StockHistoricalDataClient(*keys())
    CACHE.mkdir(parents=True, exist_ok=True)
    try:
        for sym in m["symbols"]:
            for y in (2025, 2026):
                s = max(lo, pd.Timestamp(f"{y}-01-01", tz=gate.TZ))
                e = min(hi, pd.Timestamp(f"{y}-12-31 23:59:59", tz=gate.TZ))
                p = CACHE / f"{sym}_sip_split_1m_{y}.parquet"
                if p.exists():
                    continue
                df = request(cl, sym, s, e, "1Min", "split", now)
                save(df, p)
                log(kind="recent_1m", symbol=sym, year=y, rows=len(df), file=p.name)
                time.sleep(0.6)
            for adj in ("raw", "split"):
                p = CACHE / f"{sym}_sip_{adj}_1d_2025_2026.parquet"
                if p.exists():
                    continue
                df = request(cl, sym, lo, hi, "1Day", adj, now)
                save(df, p)
                log(kind="recent_1d", symbol=sym, adjustment=adj, rows=len(df), file=p.name)
                time.sleep(0.6)
    except Exception as ex:
        log(kind="recent_error", error=type(ex).__name__)
        sys.exit(f"stopped: {type(ex).__name__}")


if __name__ == "__main__":
    main()
