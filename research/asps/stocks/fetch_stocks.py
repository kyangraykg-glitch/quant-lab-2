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


if __name__ == "__main__":
    {"u0": u0, "u1": u1}[sys.argv[1]]()
