"""Alpaca 1-minute SIP bars with a parquet cache. TRAIN only unless the TEST lock is opened."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import ROOT, Config
from .safety import alpaca_keys, check_period, train_end_close


def request_end(cfg: Config, wanted_end: pd.Timestamp, now: pd.Timestamp | None = None) -> pd.Timestamp:
    """Never later than now minus the free-plan delay."""
    now = pd.Timestamp.now(tz="UTC") if now is None else now
    cap = now - pd.Timedelta(minutes=cfg["alpaca.request_end_min_delay_min"])
    return min(pd.Timestamp(wanted_end), cap)


def cache_path(cfg: Config, symbol: str, year: int) -> Path:
    return ROOT / cfg["project.cache_dir"] / (
        f"{symbol}_{cfg['alpaca.feed']}_{cfg['alpaca.adjustment']}_1m_{year}.parquet"
    )


def _download(cfg: Config, symbol: str, start: pd.Timestamp, end: pd.Timestamp,
              unlock_test: bool = False) -> pd.DataFrame:
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

    check_period(cfg, end, unlock_test)
    key, secret = alpaca_keys()
    client = StockHistoricalDataClient(key, secret)
    req = StockBarsRequest(
        symbol_or_symbols=symbol,
        timeframe=TimeFrame(cfg["alpaca.timeframe_min"], TimeFrameUnit.Minute),
        start=start.to_pydatetime(),
        end=request_end(cfg, end).to_pydatetime(),
        adjustment=Adjustment(cfg["alpaca.adjustment"]),
        feed=DataFeed(cfg["alpaca.feed"]),
    )
    df = client.get_stock_bars(req).df
    if df.empty:
        raise RuntimeError(f"Alpaca returned no bars for {symbol} {start}..{end}")
    df = df.xs(symbol, level="symbol") if isinstance(df.index, pd.MultiIndex) else df
    df = df[["open", "high", "low", "close", "volume"]].astype(float)
    df.index = pd.DatetimeIndex(df.index).tz_convert("UTC").as_unit("ns")
    df.index.name = "start"
    return df


def load_minutes(cfg: Config, symbol: str, refresh: bool = False) -> pd.DataFrame:
    """All TRAIN minutes (all hours, UTC index). Downloads by calendar year into the cache."""
    tz = cfg["session.tz"]
    first = pd.Timestamp(cfg["alpaca.request_start"]).tz_localize(tz).tz_convert("UTC")
    last = train_end_close(cfg)
    check_period(cfg, last)
    parts = []
    for year in range(first.year, last.year + 1):
        path = cache_path(cfg, symbol, year)
        if path.exists() and not refresh:
            parts.append(pd.read_parquet(path))
            continue
        s = max(first, pd.Timestamp(f"{year}-01-01", tz=tz).tz_convert("UTC"))
        e = min(last, pd.Timestamp(f"{year + 1}-01-01", tz=tz).tz_convert("UTC"))
        df = _download(cfg, symbol, s, e)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(path)
        parts.append(df)
    out = pd.concat(parts).sort_index()
    out.index = pd.DatetimeIndex(out.index).as_unit("ns")
    out = out[~out.index.duplicated(keep="first")]
    return out[out.index < last]


def test_end_close(cfg: Config) -> pd.Timestamp:
    """16:00 ET on the last TEST day, as UTC."""
    d = pd.Timestamp(cfg["periods.test_end"])
    return (d + pd.Timedelta(hours=16)).tz_localize(cfg["session.tz"]).tz_convert("UTC")


def load_minutes_with_test(cfg: Config, symbol: str, unlock_test: bool = False) -> pd.DataFrame:
    """TRAIN minutes (warm-up history) plus TEST minutes. Refused by the TEST lock unless
    unlock_test is set AND the frozen spec hash matches AND the ledger has no run for it."""
    tz = cfg["session.tz"]
    last = test_end_close(cfg)
    check_period(cfg, last, unlock_test)
    train = load_minutes(cfg, symbol)
    first = train_end_close(cfg)
    parts = [train]
    for year in range(first.year, last.year + 1):
        path = cache_path(cfg, symbol, year).with_name(cache_path(cfg, symbol, year).stem + "_test.parquet")
        if path.exists():
            parts.append(pd.read_parquet(path))
            continue
        s = max(first, pd.Timestamp(f"{year}-01-01", tz=tz).tz_convert("UTC"))
        e = min(last, pd.Timestamp(f"{year + 1}-01-01", tz=tz).tz_convert("UTC"))
        df = _download(cfg, symbol, s, e, unlock_test)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(path)
        parts.append(df)
    out = pd.concat(parts).sort_index()
    out.index = pd.DatetimeIndex(out.index).as_unit("ns")
    out = out[~out.index.duplicated(keep="first")]
    return out[out.index < last]
