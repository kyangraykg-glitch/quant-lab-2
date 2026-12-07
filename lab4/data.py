"""Lab 4 data: Lab 2's 1-minute loader and cache, tolerant of years before a listing (PLTR), and
TRAIN daily bars with adjustment `raw` and `split` for the split factor (rules_lab4 section 4).
TRAIN only: every request goes through Lab 2's TEST lock."""
from __future__ import annotations

import pandas as pd

from lab2.config import ROOT, Config
from lab2.data import _download, cache_path, request_end
from lab2.safety import alpaca_keys, check_period, train_end_close

COLS = ["open", "high", "low", "close", "volume"]


def load_minutes(cfg: Config, symbol: str) -> pd.DataFrame:
    """All TRAIN minutes (UTC). A calendar year with no bars at all (before a listing) is cached
    empty; the coverage report shows it."""
    tz = cfg["session.tz"]
    first = pd.Timestamp(cfg["alpaca.request_start"]).tz_localize(tz).tz_convert("UTC")
    last = train_end_close(cfg)
    check_period(cfg, last)
    parts = []
    for year in range(first.year, last.year + 1):
        path = cache_path(cfg, symbol, year)
        if path.exists():
            parts.append(pd.read_parquet(path))
            continue
        s = max(first, pd.Timestamp(f"{year}-01-01", tz=tz).tz_convert("UTC"))
        e = min(last, pd.Timestamp(f"{year + 1}-01-01", tz=tz).tz_convert("UTC"))
        try:
            df = _download(cfg, symbol, s, e)
        except RuntimeError as exc:
            if "returned no bars" not in str(exc):
                raise
            df = pd.DataFrame(columns=COLS, dtype=float,
                              index=pd.DatetimeIndex([], tz="UTC", name="start").as_unit("ns"))
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(path)
        parts.append(df)
    out = pd.concat([p for p in parts if len(p)]).sort_index()
    out.index = pd.DatetimeIndex(out.index).as_unit("ns")
    out = out[~out.index.duplicated(keep="first")]
    return out[out.index < last]


def load_daily(cfg: Config, symbol: str, adjustment: str) -> pd.DataFrame:
    """Alpaca daily bars over the TRAIN window of cfg with the given adjustment ('raw' or 'split'), cached."""
    path = ROOT / cfg["project.cache_dir"] / f"{symbol}_{cfg['alpaca.feed']}_{adjustment}_1d_to_{cfg['periods.train_end']}.parquet"
    if path.exists():
        return pd.read_parquet(path)
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame

    tz = cfg["session.tz"]
    start = pd.Timestamp(cfg["alpaca.request_start"]).tz_localize(tz).tz_convert("UTC")
    end = train_end_close(cfg)
    check_period(cfg, end)
    key, secret = alpaca_keys()
    req = StockBarsRequest(symbol_or_symbols=symbol, timeframe=TimeFrame.Day, start=start.to_pydatetime(),
                           end=request_end(cfg, end).to_pydatetime(), adjustment=Adjustment(adjustment),
                           feed=DataFeed(cfg["alpaca.feed"]))
    df = StockHistoricalDataClient(key, secret).get_stock_bars(req).df
    df = df.xs(symbol, level="symbol") if isinstance(df.index, pd.MultiIndex) else df
    df = df[COLS].astype(float)
    df.index = pd.DatetimeIndex(df.index).tz_convert(tz).normalize().tz_localize(None).as_unit("ns")
    df.index.name = "session"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path)
    return df
