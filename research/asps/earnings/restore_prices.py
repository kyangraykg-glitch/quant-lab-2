"""Restore the HTCX 2016-2021 price cache (amendments 7/7b data, same requests; the git-ignored cache does not survive a
container). Free Alpaca requests only; nothing after 2021 except dividend process dates to 2022-02-28 as in amendment 7b.
Prints counts and manifest agreement only. Never overwrites."""
from __future__ import annotations

import hashlib
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(ASPS / "stocks"))
import fetch_stocks as F  # noqa: E402

C = F.CACHE
lock, last = threading.Lock(), [0.0]


def pace(gap=1.8):                                   # one request spans several pages, each counted against the free 200 a minute
    with lock:
        w = last[0] + gap - time.time()
        if w > 0:
            time.sleep(w)
        last[0] = time.time()


def save(df, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(p)


def main():
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.historical.corporate_actions import CorporateActionsClient
    from alpaca.data.requests import CorporateActionsRequest, StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
    k, s = F.keys()
    dc, cc = StockHistoricalDataClient(k, s), CorporateActionsClient(k, s, raw_data=True)
    syms = F.universe()

    def bars30(job):
        sym, y, asof, p = job
        if p.exists():
            return 0
        pace()
        kw = {"asof": asof} if asof else {}
        df = dc.get_stock_bars(StockBarsRequest(
            symbol_or_symbols=sym, timeframe=TimeFrame(30, TimeFrameUnit.Minute), start=pd.Timestamp(f"{y}-01-01", tz=F.TZ).to_pydatetime(),
            end=pd.Timestamp(f"{y}-12-31 23:59", tz=F.TZ).to_pydatetime(), adjustment=Adjustment.RAW, feed=DataFeed.SIP, **kw)).df
        cols = ["open", "high", "low", "close", "volume", "trade_count", "vwap"]
        if len(df):
            df = df.xs(sym, level="symbol")[cols].astype(float)
            df.index = pd.DatetimeIndex(df.index).tz_convert(F.TZ).as_unit("ns")
            df.index.name = "start"
        else:
            df = pd.DataFrame(columns=cols)
        save(df, p)
        return 1

    def retry(job, tries=5):                         # dropped connections only; any other error stops the restore
        import requests
        for i in range(tries):
            try:
                return bars30(job)
            except requests.exceptions.ConnectionError:
                if i == tries - 1:
                    raise
                time.sleep(5 * 2 ** i)

    jobs = [(x, y, F.SEL1, C / f"bars30/{x}_raw_30m_{y}.parquet") for x in syms for y in range(2016, 2022)]
    jobs.append(("BABA", 2017, None, C / "bars30_fix/BABA_raw_30m_2017.parquet"))
    with ThreadPoolExecutor(3) as ex:
        n = sum(ex.map(retry, jobs))
    for adj in ("raw", "split", "dividend"):
        for names, asof, p in ((syms, F.SEL1, C / f"daily_{adj}_dev.parquet"), (["BABA"], None, C / f"daily_{adj}_dev_BABA_noasof.parquet")):
            if not p.exists():
                pace()
                save(F.daily(dc, names, "2016-01-01", "2021-12-31", asof=asof, adj=adj).reset_index(), p)
                n += 1
    for name, end, kw in (("corporate_actions_dev", "2021-12-31", {}), ("dividends_dev_ext", "2022-02-28", {"types": ["cash_dividend"]})):
        p = C / f"{name}.json"
        if not p.exists():
            pace()
            ca = cc.get_corporate_actions(CorporateActionsRequest(symbols=syms + ["META", "BKNG"], start=pd.Timestamp("2016-01-01").date(),
                                                                  end=pd.Timestamp(end).date(), **kw))
            p.write_text(json.dumps(ca, default=str))
            n += 1
    man = dict(reversed(x.split(None, 1)) for x in (ASPS / "stocks/data_manifest.sha256").read_text().splitlines())
    b = [p for d in ("bars30", "bars30_fix") for p in sorted((C / d).glob("*.parquet"))]
    same = sum(man.get(str(p.relative_to(C))) == hashlib.sha256(p.read_bytes()).hexdigest() for p in b)
    out = {"requests": n, "bars30_files": len(b), "bars30_identical_to_htcx_manifest": same,
           "bars30_not_identical": [str(p.relative_to(C)) for p in b if man.get(str(p.relative_to(C))) != hashlib.sha256(p.read_bytes()).hexdigest()][:20]}
    (HERE / "evidence/price_restore.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == "__main__":
    main()
