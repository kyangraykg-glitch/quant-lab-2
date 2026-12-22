"""Amendment-7 data steps (UNIVERSE_SPEC.md). Credentials from the environment, never printed. Counts only.
  python fetch_stocks.py u0     pool + survivorship probe
  python fetch_stocks.py u1     January-2016 daily bars for the pool (only if u0 feasible)
  python fetch_stocks.py u2     development data for the committed universe (only if universe.json committed)
  python fetch_stocks.py u3     confirmation data (only if the development verdict allows it)
Stops on the first payment/subscription/permission error. Never overwrites a cached file."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
CACHE = ASPS / "dev/data/cache/stocks"
LOG = HERE / "evidence/fetch_log.jsonl"
AM = json.loads((ASPS / "data_expansion/allocation_amendment_7.json").read_text())
TZ = "America/New_York"
SEL0, SEL1 = "2016-01-04", "2016-01-29"
CA_TYPES = ["cash_merger", "stock_merger", "stock_and_cash_merger", "worthless_removal", "name_change"]


def keys():
    k, s = os.environ.get("ALPACA_API_KEY", ""), os.environ.get("ALPACA_API_SECRET", "")
    if not k or not s:
        raise RuntimeError("Alpaca keys missing from the environment")
    return k, s


def log(**kw):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    kw["utc"] = pd.Timestamp.utcnow().isoformat()
    with LOG.open("a") as f:
        f.write(json.dumps(kw, default=str) + "\n")


def fatal(e):
    m = str(e).lower()
    return any(w in m for w in ("subscription", "payment", "permission", "forbidden", "403", "401", "402", "unauthorized"))


def guard(e, step):
    log(kind="error", step=step, error=type(e).__name__, msg=str(e)[:200], fatal=fatal(e))
    raise SystemExit(f"stopped at {step}: {type(e).__name__}")


def write_new(p: Path, text: str):
    if p.exists():
        raise RuntimeError(f"cache file exists; not overwritten: {p.name}")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def daily(cl, syms, start, end, asof=None, adj="raw"):
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame
    kw = dict(symbol_or_symbols=list(syms), timeframe=TimeFrame.Day, start=pd.Timestamp(start, tz=TZ).to_pydatetime(),
              end=pd.Timestamp(end + " 23:59", tz=TZ).to_pydatetime(), adjustment=Adjustment(adj), feed=DataFeed.SIP)
    if asof:
        kw["asof"] = asof
    df = cl.get_stock_bars(StockBarsRequest(**kw)).df
    return df


def u0():
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.historical.corporate_actions import CorporateActionsClient
    from alpaca.data.requests import CorporateActionsRequest
    from alpaca.trading.client import TradingClient
    from alpaca.trading.enums import AssetClass, AssetStatus
    from alpaca.trading.requests import GetAssetsRequest
    k, s = keys()
    tc = TradingClient(k, s, paper=True, raw_data=True)
    assets = {}
    for st in (AssetStatus.ACTIVE, AssetStatus.INACTIVE):
        try:
            a = tc.get_all_assets(GetAssetsRequest(status=st, asset_class=AssetClass.US_EQUITY))
        except Exception as e:  # noqa: BLE001
            guard(e, f"assets_{st.value}")
        assets[st.value] = a
        log(kind="assets", status=st.value, n=len(a))
    write_new(CACHE / "assets.json", json.dumps(assets))
    cc = CorporateActionsClient(k, s, raw_data=True)
    try:
        ca = cc.get_corporate_actions(CorporateActionsRequest(types=CA_TYPES, start=pd.Timestamp("2016-02-01").date(),
                                                              end=pd.Timestamp("2026-12-18").date()))
    except Exception as e:  # noqa: BLE001
        guard(e, "corporate_actions_pool")
    write_new(CACHE / "corporate_actions_pool.json", json.dumps(ca, default=str))
    log(kind="corporate_actions_pool", counts={t: len(v) for t, v in ca.items()} if isinstance(ca, dict) else len(ca))
    pool = build_pool()
    probe = AM["steps"]["U0_pool_and_survivorship_probe"]["probe_symbols"]
    in_pool = [p for p in probe if p in pool["all"]]
    dc = StockHistoricalDataClient(k, s)
    try:
        df = daily(dc, probe, SEL0, SEL1, asof=SEL1)
    except Exception as e:  # noqa: BLE001
        guard(e, "probe_bars")
    have = set(df.index.get_level_values("symbol")) if len(df) else set()
    nb = {p: int((df.index.get_level_values("symbol") == p).sum()) if len(df) else 0 for p in probe}
    hits = [p for p in probe if p in in_pool and nb[p] >= 15]
    feasible = len(hits) >= 11
    res = {"pool_size": len(pool["all"]), "pool_parts": {k2: len(v) for k2, v in pool.items() if k2 != "all"},
           "probe_in_pool": in_pool, "probe_bars_count": nb, "probe_hits": hits, "probe_bars_any": sorted(have),
           "feasible": feasible}
    log(kind="u0_result", **res)
    (HERE / "evidence").mkdir(exist_ok=True)
    (HERE / "evidence/u0_result.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


def build_pool():
    assets = json.loads((CACHE / "assets.json").read_text())
    ca = json.loads((CACHE / "corporate_actions_pool.json").read_text())
    act = {a["symbol"] for a in assets["active"]}
    ina = {a["symbol"] for a in assets["inactive"]}
    cas = set()
    for t, v in (ca.items() if isinstance(ca, dict) else []):
        for r in v:
            for f in ("acquiree_symbol", "old_symbol", "symbol"):
                if r.get(f):
                    cas.add(r[f])
    return {"active": act, "inactive": ina, "corporate_actions": cas, "all": act | ina | cas}


def tickers():
    import itertools
    import string
    L = string.ascii_uppercase
    out = []
    for n in range(1, 5):
        out += ["".join(p) for p in itertools.product(L, repeat=n)]
    return out


def u1(batch=1000):
    """Amendment 7a: exhaustive 1-4-letter enumeration, January-2016 daily raw bars, asof 2016-01-29."""
    from alpaca.data.historical import StockHistoricalDataClient
    k, s = keys()
    dc = StockHistoricalDataClient(k, s)
    T = tickers()
    d = CACHE / "sel"
    d.mkdir(parents=True, exist_ok=True)
    i, nreq, found = 0, 0, 0
    while i < len(T):
        p = d / f"b{i:06d}.parquet"
        if p.exists():
            i += batch
            continue
        chunk = T[i:i + batch]
        try:
            df = daily(dc, chunk, SEL0, SEL1, asof=SEL1)
        except Exception as e:  # noqa: BLE001
            if fatal(e):
                guard(e, f"u1_batch_{i}")
            if batch > 500:
                log(kind="u1_batch_retry_smaller", start=i, error=type(e).__name__)
                batch = 500
                continue
            guard(e, f"u1_batch_{i}")
        nreq += 1
        if len(df):
            df = df.reset_index()[["symbol", "timestamp", "close", "volume", "vwap"]]
        else:
            df = pd.DataFrame(columns=["symbol", "timestamp", "close", "volume", "vwap"])
        df.to_parquet(p)
        found += df["symbol"].nunique() if len(df) else 0
        i += batch
        time.sleep(0.35)
    log(kind="u1_done", requests=nreq, batch=batch)
    print(json.dumps({"requests": nreq, "symbols_with_bars_this_run": int(found)}))


def universe():
    u = json.loads((HERE / "universe.json").read_text())
    return [x["symbol"] for x in u["universe"]]


def committed(p):
    import subprocess
    r = subprocess.run(["git", "status", "--porcelain", "--", str(p)], cwd=HERE, capture_output=True, text=True)
    t = subprocess.run(["git", "ls-files", "--error-unmatch", str(p)], cwd=HERE, capture_output=True, text=True)
    return r.stdout.strip() == "" and t.returncode == 0


def fetch_period(y0, y1, tag):
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.historical.corporate_actions import CorporateActionsClient
    from alpaca.data.requests import CorporateActionsRequest, StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
    if not committed(HERE / "universe.json"):
        raise SystemExit("universe.json not committed")
    syms = universe()
    k, s = keys()
    dc = StockHistoricalDataClient(k, s)
    d30 = CACHE / "bars30"
    d30.mkdir(parents=True, exist_ok=True)
    n = 0
    for sym in syms:
        for y in range(y0, y1 + 1):
            p = d30 / f"{sym}_raw_30m_{y}.parquet"
            if p.exists():
                continue
            a = pd.Timestamp(f"{y}-01-01", tz=TZ)
            b = pd.Timestamp(f"{y}-12-31 23:59", tz=TZ)
            try:
                df = dc.get_stock_bars(StockBarsRequest(symbol_or_symbols=sym, timeframe=TimeFrame(30, TimeFrameUnit.Minute),
                                                        start=a.to_pydatetime(), end=b.to_pydatetime(), adjustment=Adjustment.RAW,
                                                        feed=DataFeed.SIP, asof=SEL1)).df
            except Exception as e:  # noqa: BLE001
                guard(e, f"bars30_{sym}_{y}")
            n += 1
            if len(df):
                df = df.xs(sym, level="symbol")[["open", "high", "low", "close", "volume", "trade_count", "vwap"]].astype(float)
                df.index = pd.DatetimeIndex(df.index).tz_convert(TZ).as_unit("ns")
                df.index.name = "start"
            else:
                df = pd.DataFrame(columns=["open", "high", "low", "close", "volume", "trade_count", "vwap"])
            df.to_parquet(p)
            log(kind="bars30", symbol=sym, year=y, rows=len(df))
            time.sleep(0.3)
    for adj in ("raw", "split"):
        p = CACHE / f"daily_{adj}_{tag}.parquet"
        if not p.exists():
            try:
                df = daily(dc, syms, f"{y0}-01-01", f"{y1}-12-31", asof=SEL1, adj=adj)
            except Exception as e:  # noqa: BLE001
                guard(e, f"daily_{adj}")
            n += 1
            df.reset_index().to_parquet(p)
            log(kind="daily", adjustment=adj, rows=len(df))
    p = CACHE / f"corporate_actions_{tag}.json"
    if not p.exists():
        cc = CorporateActionsClient(k, s, raw_data=True)
        try:
            ca = cc.get_corporate_actions(CorporateActionsRequest(symbols=syms + ["META", "BKNG"], start=pd.Timestamp(f"{y0}-01-01").date(),
                                                                  end=pd.Timestamp(f"{y1}-12-31").date()))
        except Exception as e:  # noqa: BLE001
            guard(e, "corporate_actions")
        n += 1
        p.write_text(json.dumps(ca, default=str))
        log(kind="corporate_actions", tag=tag, counts={t: len(v) for t, v in ca.items()})
    log(kind=f"{tag}_done", requests=n)
    print(json.dumps({"requests": n}))


def u2():
    fetch_period(2016, 2021, "dev")


def u3():
    r = json.loads((HERE / "evidence/results.json").read_text())
    if r["development"]["tier"] not in ("PASS", "INCONCLUSIVE"):
        raise SystemExit("confirmation not allowed by the development verdict")
    fetch_period(2022, 2024, "conf")


def u7b():
    """Amendment 7b supplement."""
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.historical.corporate_actions import CorporateActionsClient
    from alpaca.data.requests import CorporateActionsRequest
    k, s = keys()
    dc = StockHistoricalDataClient(k, s)
    a = json.loads((CACHE / "assets.json").read_text())
    five = sorted({x["symbol"] for st in a for x in a[st] if len(x["symbol"]) == 5 and x["symbol"].isalpha()})
    d = CACHE / "sel5"
    d.mkdir(exist_ok=True)
    n = 0
    for i in range(0, len(five), 1000):
        p = d / f"b{i:06d}.parquet"
        if p.exists():
            continue
        try:
            df = daily(dc, five[i:i + 1000], SEL0, SEL1, asof=SEL1)
        except Exception as e:  # noqa: BLE001
            guard(e, f"u7b_five_{i}")
        n += 1
        (df.reset_index()[["symbol", "timestamp", "close", "volume", "vwap"]] if len(df)
         else pd.DataFrame(columns=["symbol", "timestamp", "close", "volume", "vwap"])).to_parquet(p)
        time.sleep(0.35)
    syms = universe()
    p = CACHE / "daily_dividend_dev.parquet"
    if not p.exists():
        try:
            df = daily(dc, syms, "2016-01-01", "2021-12-31", asof=SEL1, adj="dividend")
        except Exception as e:  # noqa: BLE001
            guard(e, "u7b_divadj")
        n += 1
        df.reset_index().to_parquet(p)
    for adj in ("raw", "split", "dividend"):
        p = CACHE / f"daily_{adj}_dev_BABA_noasof.parquet"
        if not p.exists():
            try:
                df = daily(dc, ["BABA"], "2016-01-01", "2021-12-31", adj=adj)
            except Exception as e:  # noqa: BLE001
                guard(e, f"u7b_baba_{adj}")
            n += 1
            df.reset_index().to_parquet(p)
    p = CACHE / "dividends_dev_ext.json"
    if not p.exists():
        cc = CorporateActionsClient(k, s, raw_data=True)
        try:
            ca = cc.get_corporate_actions(CorporateActionsRequest(symbols=syms + ["META", "BKNG"], types=["cash_dividend"],
                                                                  start=pd.Timestamp("2016-01-01").date(), end=pd.Timestamp("2022-02-28").date()))
        except Exception as e:  # noqa: BLE001
            guard(e, "u7b_dividends")
        n += 1
        p.write_text(json.dumps(ca, default=str))
    log(kind="u7b_done", requests=n, five_letter_symbols=len(five))
    print(json.dumps({"requests": n, "five_letter": len(five)}))


def u2add():
    """Amendment 7b: daily, dividend and corporate-action data for symbols added by the re-issued universe."""
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.historical.corporate_actions import CorporateActionsClient
    from alpaca.data.requests import CorporateActionsRequest
    old = set(pd.read_parquet(CACHE / "daily_raw_dev.parquet")["symbol"])
    new = [x for x in universe() if x not in old]
    fetch_period(2016, 2021, "dev")                      # 30m bars for new symbols (existing files skipped)
    k, s = keys()
    dc = StockHistoricalDataClient(k, s)
    n = 0
    for adj in ("raw", "split", "dividend"):
        p = CACHE / f"daily_{adj}_dev_add.parquet"
        if not p.exists():
            try:
                df = daily(dc, new, "2016-01-01", "2021-12-31", asof=SEL1, adj=adj)
            except Exception as e:  # noqa: BLE001
                guard(e, f"u2add_{adj}")
            n += 1
            df.reset_index().to_parquet(p)
    p = CACHE / "corporate_actions_dev_add.json"
    if not p.exists():
        cc = CorporateActionsClient(k, s, raw_data=True)
        try:
            ca = cc.get_corporate_actions(CorporateActionsRequest(symbols=new, start=pd.Timestamp("2016-01-01").date(),
                                                                  end=pd.Timestamp("2022-02-28").date()))
        except Exception as e:  # noqa: BLE001
            guard(e, "u2add_ca")
        n += 1
        p.write_text(json.dumps(ca, default=str))
    log(kind="u2add_done", symbols=new, requests=n)
    print(json.dumps({"added": new, "requests": n}))


if __name__ == "__main__":
    {"u0": u0, "u1": u1, "u2": u2, "u3": u3, "u7b": u7b, "u2add": u2add}[sys.argv[1]]()
