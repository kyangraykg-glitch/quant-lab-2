"""Restore the SPY/QQQ 2016-2021 raw 30m cache (same free Alpaca request as data_expansion/fetch.py). Never overwrites;
counts and manifest agreement only."""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(ASPS / "stocks"))
import fetch_stocks as F  # noqa: E402

D = ASPS / "dev/data/cache/dx"


def main():
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
    D.mkdir(parents=True, exist_ok=True)
    dc = StockHistoricalDataClient(*F.keys())
    man = dict(reversed(x.split(None, 1)) for x in (ASPS / "data_expansion/manifest.sha256").read_text().splitlines())
    out = {}
    for s in ("SPY", "QQQ"):
        for y in range(2016, 2022):
            p = D / f"{s}_sip_raw_30m_{y}.parquet"
            if not p.exists():
                df = dc.get_stock_bars(StockBarsRequest(
                    symbol_or_symbols=s, timeframe=TimeFrame(30, TimeFrameUnit.Minute), start=pd.Timestamp(f"{y}-01-01", tz=F.TZ).to_pydatetime(),
                    end=pd.Timestamp(f"{y}-12-31 23:59", tz=F.TZ).to_pydatetime(), adjustment=Adjustment.RAW, feed=DataFeed.SIP)).df
                df = df.xs(s, level="symbol")[["open", "high", "low", "close", "volume", "trade_count", "vwap"]].astype(float)
                df.index = pd.DatetimeIndex(df.index).tz_convert(F.TZ).as_unit("ns")
                df.to_parquet(p)
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            out[p.name] = {"rows": len(pd.read_parquet(p)), "sha256": h, "matches_original_manifest": man.get(p.name) == h}
    (HERE / "evidence/etf_restore.json").write_text(json.dumps(out, indent=1))
    print(len(out), "files; matching original:", sum(v["matches_original_manifest"] for v in out.values()))


if __name__ == "__main__":
    main()
