"""Amendment 2: incremental SPY/QQQ 30Min raw SIP bars for the HTC-A paper observation. Every request passes
gate.check_paper_bars; each request is stored as its own file in dev/data/cache/paper/ (gitignored) and never
overwritten. Credentials come from the environment and are never printed; bars are never printed (warm-up bars lie
in the 2025-2026 final holdout and are restricted to initialising recognition state). Stops on the first error."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd

import gate
from fetch import COLS, keys, log

CACHE = Path(__file__).resolve().parent.parent / "dev/data/cache/paper"


def last_start(sym):
    ps = sorted(CACHE.glob(f"{sym}_sip_raw_30m_*.parquet"))
    return max(pd.read_parquet(p).index.max() for p in ps) if ps else None


def main():
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

    m = gate.amendment_2()["adds"]
    now = pd.Timestamp.now(tz=gate.TZ)
    end = now - pd.Timedelta(minutes=16)
    cl = StockHistoricalDataClient(*keys())
    CACHE.mkdir(parents=True, exist_ok=True)
    try:
        for sym in m["symbols"]:
            ls = last_start(sym)
            start = pd.Timestamp(m["request_window_first_et"], tz=gate.TZ) if ls is None else ls + pd.Timedelta(minutes=30)
            if start >= end:
                continue
            gate.check_paper_bars(sym, start, end, "30Min", "raw", "sip", now)
            df = cl.get_stock_bars(StockBarsRequest(symbol_or_symbols=sym, timeframe=TimeFrame(30, TimeFrameUnit.Minute),
                                                    start=start.to_pydatetime(), end=end.to_pydatetime(),
                                                    adjustment=Adjustment.RAW, feed=DataFeed.SIP)).df
            if df.empty:
                log(kind="paper_bars", symbol=sym, rows=0)
                continue
            df = df.xs(sym, level="symbol") if isinstance(df.index, pd.MultiIndex) else df
            df = df[[c for c in COLS if c in df.columns]].astype(float)
            df.index = pd.DatetimeIndex(df.index).tz_convert(gate.TZ).as_unit("ns")
            df.index.name = "start"
            if df.index.min() < start or df.index.max() > end:
                raise gate.Refused("paper bars outside the requested window")
            p = CACHE / f"{sym}_sip_raw_30m_{df.index.min():%Y%m%d%H%M}_{df.index.max():%Y%m%d%H%M}.parquet"
            if p.exists():
                raise RuntimeError("paper cache file exists; not overwritten")
            df.to_parquet(p)
            log(kind="paper_bars", symbol=sym, rows=len(df), file=p.name)
            time.sleep(0.6)
    except Exception as e:      # recorded, not retried
        log(kind="paper_error", error=type(e).__name__)
        sys.exit(f"stopped: {type(e).__name__}")


if __name__ == "__main__":
    main()
