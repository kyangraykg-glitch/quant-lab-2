"""Download the allocated data (allocation.json): Alpaca SIP 30-minute bars, raw and split-adjusted,
2016-2021, per symbol and year; corporate actions 2016-2021. Every request passes gate.py first and
every frame is checked after download. Credentials come from the environment and are never printed.
Stops on the first error (a paid-plan or permission error included) and records it; nothing is retried
automatically. Files already cached are never re-downloaded or overwritten."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

import pandas as pd

import gate

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "dev/data/cache/dx"
LOG = HERE / "evidence/fetch_log.jsonl"
COLS = ["open", "high", "low", "close", "volume", "trade_count", "vwap"]


def keys():
    k, s = os.environ.get("ALPACA_API_KEY", ""), os.environ.get("ALPACA_API_SECRET", "")
    if not k or not s:
        raise RuntimeError("Alpaca keys missing from the environment")
    return k, s


def log(**kw):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    kw["utc"] = pd.Timestamp.utcnow().isoformat()
    with LOG.open("a") as f:
        f.write(json.dumps(kw) + "\n")


def bars_path(sym, adj, year):
    return CACHE / f"{sym}_sip_{adj}_30m_{year}.parquet"


def fetch_bars(client, a, pause):
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

    lo, hi = gate.window(a)
    for sym in a["enabled_downloads"]["symbols"]:
        for adj in a["enabled_downloads"]["bars"]["adjustments"]:
            for year in range(lo.year, hi.year + 1):
                p = bars_path(sym, adj, year)
                if p.exists():
                    continue
                s = max(lo, pd.Timestamp(f"{year}-01-01", tz=gate.TZ))
                e = min(hi, pd.Timestamp(f"{year}-12-31 23:59:59", tz=gate.TZ))
                gate.check_bars(sym, s, e, "30Min", adj, "sip", a)
                req = StockBarsRequest(symbol_or_symbols=sym, timeframe=TimeFrame(30, TimeFrameUnit.Minute),
                                       start=s.to_pydatetime(), end=e.to_pydatetime(),
                                       adjustment=Adjustment(adj), feed=DataFeed.SIP)
                df = client.get_stock_bars(req).df
                if df.empty:
                    raise RuntimeError(f"no bars for {sym} {adj} {year}")
                df = df.xs(sym, level="symbol") if isinstance(df.index, pd.MultiIndex) else df
                df = df[[c for c in COLS if c in df.columns]].astype(float)
                df.index = pd.DatetimeIndex(df.index).tz_convert(gate.TZ).as_unit("ns")
                df.index.name = "start"
                gate.check_frame(df, a)
                p.parent.mkdir(parents=True, exist_ok=True)
                df.to_parquet(p)
                log(kind="bars", symbol=sym, adjustment=adj, year=year, rows=len(df))
                time.sleep(pause)


def fetch_corporate_actions(key, secret, a):
    from alpaca.data.historical.corporate_actions import CorporateActionsClient
    from alpaca.data.requests import CorporateActionsRequest

    p = CACHE / "corporate_actions_2016_2021.json"
    if p.exists():
        return
    c = a["enabled_downloads"]["corporate_actions"]
    syms = a["enabled_downloads"]["symbols"]
    gate.check_corporate_actions(syms, c["window"][0], c["window"][1], c["types"], a)
    cl = CorporateActionsClient(key, secret, raw_data=True)
    req = CorporateActionsRequest(symbols=syms, types=c["types"], start=pd.Timestamp(c["window"][0]).date(),
                                  end=pd.Timestamp(c["window"][1]).date())
    raw = cl.get_corporate_actions(req)
    p.write_text(json.dumps(raw, indent=1, default=str))
    n = sum(len(v) for v in (raw.get("corporate_actions", raw) or {}).values() if isinstance(v, list))
    log(kind="corporate_actions", records=n)


def manifest():
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in sorted(CACHE.iterdir()) if p.is_file()]
    out = HERE / "manifest.sha256"
    if out.exists() and out.read_text() != "\n".join(lines) + "\n":
        raise RuntimeError("manifest.sha256 exists with different content; not overwritten")
    out.write_text("\n".join(lines) + "\n")
    return len(lines)


def main():
    from alpaca.data.historical import StockHistoricalDataClient

    a = gate.allocation()
    key, secret = keys()
    pause = 60.0 / a["provider"]["self_rate_limit_per_minute"]
    try:
        fetch_bars(StockHistoricalDataClient(key, secret), a, pause)
        fetch_corporate_actions(key, secret, a)
    except Exception as exc:  # record and stop; message only (no credentials in alpaca errors)
        log(kind="error", error=type(exc).__name__, message=str(exc)[:300])
        print("STOPPED:", type(exc).__name__, str(exc)[:300])
        sys.exit(1)
    print("files:", manifest())


if __name__ == "__main__":
    main()
