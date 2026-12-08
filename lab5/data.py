"""Lab 5 data: Alpaca SIP 1-minute bars, adjustment `split` (rules Q31), development period only,
cached per symbol and year under config data.cache_dir (gitignored, separate from Labs 2 to 4,
whose caches hold adjustment `all`). Every request passes lab5.safety.check_request, the only data
gate. Bars of every timeframe are built from the minutes by Lab 2's session-anchored aggregator
(imported read-only); ATR(14, Wilder) per timeframe, continuous across sessions (Q45).
Nothing here looks at prices after a decision time: this module only loads and aggregates."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from lab2.bars import aggregate, rth_minutes
from lab2.calendar import sessions as xsessions
from lab2.indicators import atr as wilder_atr

from . import safety
from .config import ROOT

COLS = ["open", "high", "low", "close", "volume"]


def base_cfg(cfg) -> dict:
    """Lab 2's config (read-only): calendar name and the coverage flag."""
    return yaml.safe_load((ROOT / cfg["base_config"]).read_text(encoding="utf-8"))


def dev_sessions(cfg) -> pd.DataFrame:
    b = base_cfg(cfg)
    return xsessions(cfg["periods.dev_start"], cfg["periods.dev_end"], b["session"]["calendar"], cfg["lock.tz"])


def cache_path(cfg, symbol: str, year: int) -> Path:
    return ROOT / cfg["data.cache_dir"] / (
        f"{symbol}_{cfg['data.feed']}_{cfg['data.adjustment']}_{cfg['data.timeframe_min']}m_{year}.parquet")


def _client():
    from alpaca.data.historical import StockHistoricalDataClient
    key, secret = safety.alpaca_keys()
    return StockHistoricalDataClient(key, secret)


def _request(cfg, symbol, start, end, timeframe, adjustment) -> pd.DataFrame:
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.requests import StockBarsRequest

    safety.check_request(cfg, symbol, start, end)           # the only data gate
    req = StockBarsRequest(symbol_or_symbols=symbol, timeframe=timeframe,
                           start=pd.Timestamp(start).to_pydatetime(), end=pd.Timestamp(end).to_pydatetime(),
                           adjustment=Adjustment(adjustment), feed=DataFeed(cfg["data.feed"]))
    df = _client().get_stock_bars(req).df
    if df.empty:
        raise RuntimeError(f"Alpaca returned no bars for {symbol} {start}..{end}")
    df = df.xs(symbol, level="symbol") if isinstance(df.index, pd.MultiIndex) else df
    df = df[COLS].astype(float)
    df.index = pd.DatetimeIndex(df.index).tz_convert("UTC").as_unit("ns")
    df.index.name = "start"
    return df


def load_minutes(cfg, symbol: str) -> pd.DataFrame:
    """All development-period minutes (all hours, UTC index), ending at or before the lock."""
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

    tz = cfg["lock.tz"]
    first = safety.dev_start_open(cfg)
    last = safety.dev_end_close(cfg)
    safety.check_request(cfg, symbol, first, last)
    parts = []
    for year in range(first.tz_convert(tz).year, last.tz_convert(tz).year + 1):
        path = cache_path(cfg, symbol, year)
        if not path.exists():
            s = max(first, pd.Timestamp(f"{year}-01-01", tz=tz).tz_convert("UTC"))
            e = min(last, pd.Timestamp(f"{year + 1}-01-01", tz=tz).tz_convert("UTC"))
            df = _request(cfg, symbol, s, e, TimeFrame(cfg["data.timeframe_min"], TimeFrameUnit.Minute),
                          cfg["data.adjustment"])
            path.parent.mkdir(parents=True, exist_ok=True)
            df.to_parquet(path)
        parts.append(pd.read_parquet(path))
    out = pd.concat(parts).sort_index()
    out.index = pd.DatetimeIndex(out.index).as_unit("ns")
    out = out[~out.index.duplicated(keep="first")]
    return out[out.index + pd.Timedelta(minutes=cfg["data.timeframe_min"]) <= last]


def load_daily(cfg, symbol: str, adjustment: str) -> pd.DataFrame:
    """Daily bars over the development period, for the split check only (Q31)."""
    from alpaca.data.timeframe import TimeFrame

    path = ROOT / cfg["data.cache_dir"] / f"{symbol}_{cfg['data.feed']}_{adjustment}_1d.parquet"
    if not path.exists():
        df = _request(cfg, symbol, safety.dev_start_open(cfg), safety.dev_end_close(cfg), TimeFrame.Day, adjustment)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(path)
    df = pd.read_parquet(path)
    df.index = pd.DatetimeIndex(df.index).tz_convert(cfg["lock.tz"]).normalize().tz_localize(None)
    df.index.name = "session"
    return df


def split_check(cfg, symbol: str) -> dict:
    """Raw over split-adjusted daily close (Lab 4's split factor). Any ratio away from 1 is a split."""
    raw, spl = (load_daily(cfg, symbol, a) for a in cfg["data.daily_adjustments"])
    j = raw[["close"]].join(spl[["close"]], lsuffix="_raw", rsuffix="_split", how="inner")
    ratio = j["close_raw"] / j["close_split"]
    off = ratio[(ratio - 1).abs() > cfg["data.split_ratio_tolerance"]]
    return {"symbol": symbol, "sessions_compared": int(len(j)),
            "splits_found": [{"session": str(d.date()), "factor": float(v)} for d, v in off.items()]}


def build_bars(cfg, minutes_utc: pd.DataFrame, sess: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """1m (regular session, session-tagged) and the 5m, 15m, 1h, 4h bars, each with its ATR(14).
    Bars carry `end`; a bar is usable only at or after its end."""
    cov = base_cfg(cfg)["session"]["min_coverage_flag"]
    rth = rth_minutes(minutes_utc, sess)
    out = {"1m": rth}
    for tf, mins in cfg["bars.tf_min"].items():
        b = aggregate(rth, sess, mins, cov)
        b["atr"] = wilder_atr(b, cfg["atr.threshold.length"])
        out[tf] = b
    return out


def coverage(cfg, bars: dict, sess: pd.DataFrame) -> dict:
    rth = bars["1m"]
    have = pd.Index(pd.unique(rth["session"]))
    missing = [str(pd.Timestamp(d).date()) for d in sess.index if d not in have]
    rows = {tf: int(len(b)) for tf, b in bars.items()}
    first, last = rth.index.min(), rth.index.max()
    low = {tf: int(b["low_coverage"].sum()) for tf, b in bars.items() if tf != "1m"}
    return {"rows": rows, "first_minute": str(first), "last_minute": str(last),
            "sessions_expected": int(len(sess)), "sessions_present": int(len(have)),
            "missing_sessions": missing, "low_coverage_bars": low,
            "early_close_sessions": int(sess["early_close"].sum())}
