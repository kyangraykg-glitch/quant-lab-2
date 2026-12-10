"""Guarded re-download of ASPS development minutes. SPY/QQQ/IWM, 2016-2021 ONLY.
Mirrors lab5.data._request/load_minutes: SIP feed, split adjustment, 1-minute, all hours,
per-year window [max(2016-01-04 00:00 ET, Jan 1 ET), Jan 1 next year ET). Keys from env, never printed.
Raw frames are pickled to the scratch dir (no pyarrow here); serialization to csv.gz is a separate step."""
import os, sys, pickle
from pathlib import Path
import pandas as pd
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

ALLOWED_SYM = {"SPY", "QQQ", "IWM"}; ALLOWED_YEARS = range(2016, 2022); TZ = "America/New_York"
DEV_START = pd.Timestamp("2016-01-04").tz_localize(TZ).tz_convert("UTC")
HARD_END = pd.Timestamp("2022-01-01").tz_localize(TZ).tz_convert("UTC")
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
client = StockHistoricalDataClient(os.environ["ALPACA_API_KEY"], os.environ["ALPACA_API_SECRET"])
for sym in sys.argv[2].split(","):
    for year in map(int, sys.argv[3].split(",")):
        assert sym in ALLOWED_SYM and year in ALLOWED_YEARS, "refused"
        p = out / f"{sym}_{year}.pkl"
        if p.exists(): continue
        s = max(DEV_START, pd.Timestamp(f"{year}-01-01", tz=TZ).tz_convert("UTC"))
        e = pd.Timestamp(f"{year+1}-01-01", tz=TZ).tz_convert("UTC")
        assert s >= DEV_START and e <= HARD_END, "refused"
        req = StockBarsRequest(symbol_or_symbols=sym, timeframe=TimeFrame(1, TimeFrameUnit.Minute),
              start=s.to_pydatetime(), end=e.to_pydatetime(), adjustment=Adjustment("split"), feed=DataFeed("sip"))
        df = client.get_stock_bars(req).df
        df = df.xs(sym, level="symbol") if isinstance(df.index, pd.MultiIndex) else df
        df = df[["open", "high", "low", "close", "volume"]].astype(float)
        df.index = pd.DatetimeIndex(df.index).tz_convert("UTC").as_unit("ns"); df.index.name = "start"
        assert df.index.max() < HARD_END
        p.write_bytes(pickle.dumps(df)); print(sym, year, len(df), df.index.min(), df.index.max(), flush=True)
