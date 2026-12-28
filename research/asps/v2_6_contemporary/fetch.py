"""Amendment 11 download: SPY/QQQ 1-minute split-adjusted SIP bars, one file per symbol and calendar year, 2016-01-04 ..
2026-12-18, into the git-ignored paths and formats that consolidated/periods.py reads. Existing files are never
overwritten; bars and credentials are never printed; stops on the first error.
  python fetch.py --approved-amendment-11"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
CACHE = ASPS / "dev/data/cache"
TZ = "America/New_York"
COLS = ["open", "high", "low", "close", "volume"]


class Refused(PermissionError):
    pass


def amendment():
    p = ASPS / "data_expansion/allocation_amendment_11.json"
    if hashlib.sha256(p.read_bytes()).hexdigest() != p.with_suffix(".sha256").read_text().split()[0]:
        raise Refused("amendment 11 does not match its checksum")
    return json.loads(p.read_text())["adds"]


def check(sym, start, end, now):
    a = amendment()
    lo, hi = pd.Timestamp(a["first_et"], tz=TZ), pd.Timestamp(a["last_et"], tz=TZ)
    if sym not in a["symbols"]:
        raise Refused(f"{sym} not allowed")
    if start < lo or end > hi or start > end or end > now - pd.Timedelta(minutes=16):
        raise Refused(f"{start}..{end} outside amendment 11")


def window(year):
    a = amendment()
    s = max(pd.Timestamp(a["first_et"], tz=TZ), pd.Timestamp(f"{year}-01-01", tz=TZ))
    return s, min(pd.Timestamp(a["last_et"], tz=TZ), pd.Timestamp(f"{year}-12-31 23:59:59", tz=TZ))


def path(sym, y):
    if y <= 2021:
        return CACHE / "lab5" / f"{sym}_sip_split_1m_{y}.csv.gz"
    return CACHE / ("lab5_ref" if y <= 2024 else "recent") / f"{sym}_sip_split_1m_{y}.parquet"


def save(df, p):
    if p.exists():
        raise RuntimeError(f"exists: {p.name}")
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.suffix == ".parquet":
        df.to_parquet(p)
    else:
        df.to_csv(p, date_format="%Y-%m-%dT%H:%M:%S.%f%z", compression={"method": "gzip", "mtime": 0})


def one(job):
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
    sym, y = job
    p = path(sym, y)
    if p.exists():
        return None
    s, e = window(y)
    check(sym, s, e, pd.Timestamp.now(tz=TZ))
    k, sec = os.environ.get("ALPACA_API_KEY", ""), os.environ.get("ALPACA_API_SECRET", "")
    if not k or not sec:
        raise RuntimeError("keys missing")
    df = StockHistoricalDataClient(k, sec).get_stock_bars(StockBarsRequest(
        symbol_or_symbols=sym, timeframe=TimeFrame(1, TimeFrameUnit.Minute), start=s.to_pydatetime(), end=e.to_pydatetime(),
        adjustment=Adjustment.SPLIT, feed=DataFeed.SIP)).df
    df = df.xs(sym, level="symbol")[COLS].astype(float)
    df.index = pd.DatetimeIndex(df.index).tz_convert("UTC").as_unit("ns")
    df.index.name = "start"
    if df.empty or df.index.min() < s or df.index.max() > e:
        raise Refused("empty or outside the window")
    save(df, p)
    return {"symbol": sym, "year": y, "rows": len(df), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            "utc": pd.Timestamp.now(tz="UTC").isoformat()}


def main():
    if sys.argv[1:] != ["--approved-amendment-11"]:
        sys.exit("refused: contacts the data provider; needs the owner's approval under amendment 11")
    jobs = [(s, y) for s in amendment()["symbols"] for y in range(2016, 2027)]
    (HERE / "evidence").mkdir(exist_ok=True)
    t0 = time.time()
    try:
        with ThreadPoolExecutor(3) as ex, (HERE / "evidence/fetch_log.jsonl").open("a") as f:
            for r in ex.map(one, jobs):
                if r:
                    f.write(json.dumps(r) + "\n")
                    print(r["symbol"], r["year"], r["rows"], flush=True)
    except Exception as x:
        sys.exit(f"stopped: {type(x).__name__}")
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
