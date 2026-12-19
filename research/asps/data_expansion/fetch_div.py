"""Amendment 1: dividend-adjusted SIP daily bars (same 10 instruments, 2016-2021), for the dividend
cross-check only. Gate first, post-download window check, no overwrite, stop on first error."""
from __future__ import annotations

import hashlib
import sys
import time

import pandas as pd

import gate
from fetch import CACHE, HERE, keys, log


def main():
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame

    m = gate.amendment_1()["adds"]
    lo, hi = (pd.Timestamp(x, tz=gate.TZ) for x in m["request_window_et"])
    cl = StockHistoricalDataClient(*keys())
    try:
        for sym in m["symbols"]:
            p = CACHE / f"{sym}_sip_dividend_1d_2016_2021.parquet"
            if p.exists():
                continue
            gate.check_dividend_daily(sym, lo, hi, "1Day", "dividend", "sip")
            df = cl.get_stock_bars(StockBarsRequest(symbol_or_symbols=sym, timeframe=TimeFrame.Day,
                                                    start=lo.to_pydatetime(), end=hi.to_pydatetime(),
                                                    adjustment=Adjustment.DIVIDEND, feed=DataFeed.SIP)).df
            df = df.xs(sym, level="symbol") if isinstance(df.index, pd.MultiIndex) else df
            df = df[["open", "high", "low", "close", "volume"]].astype(float)
            df.index = pd.DatetimeIndex(df.index).tz_convert(gate.TZ)
            if df.index.min() < lo or df.index.max() > hi:
                raise gate.Refused("dividend bars outside the amendment window")
            df.to_parquet(p)
            log(kind="bars_dividend_1d", symbol=sym, rows=len(df))
            time.sleep(0.6)
    except Exception as exc:
        log(kind="error", error=type(exc).__name__, message=str(exc)[:300])
        print("STOPPED:", type(exc).__name__, str(exc)[:300])
        sys.exit(1)
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in sorted(CACHE.glob("*_dividend_1d_*.parquet"))]
    out = HERE / "manifest_amendment_1.sha256"
    if not out.exists():
        out.write_text("\n".join(lines) + "\n")
    print("files:", len(lines))


if __name__ == "__main__":
    main()
