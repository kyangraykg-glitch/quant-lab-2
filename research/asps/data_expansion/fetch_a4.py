"""Amendment 4 requests: (1) options availability probe, (2) SPY/QQQ cash dividends 2022-01-01..2026-12-18.
Checks the amendment checksum first; at most 6 probe requests and 1 dividend request; stops on the first
payment/subscription/permission error. Credentials come from the environment and are never printed; prices are never
printed (probe output is counts and dates only)."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fetch import keys  # noqa: E402

CACHE = HERE.parent / "dev/data/cache"
LOG = HERE / "evidence/amendment_4_log.jsonl"


def amendment():
    raw = (HERE / "allocation_amendment_4.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != (HERE / "allocation_amendment_4.sha256").read_text().split()[0]:
        raise PermissionError("amendment 4 checksum mismatch")
    return json.loads(raw)


def log(**kw):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    kw["utc"] = pd.Timestamp.now(tz="UTC").isoformat()
    LOG.open("a").write(json.dumps(kw) + "\n")
    print(json.dumps(kw))


def fatal(e):
    s = str(e).lower()
    return any(w in s for w in ("subscription", "payment", "forbidden", "not authorized", "unauthorized", "permission", "402", "403"))


def bars(cl, sym, a, b):
    from alpaca.data.requests import OptionBarsRequest
    from alpaca.data.timeframe import TimeFrame
    df = cl.get_option_bars(OptionBarsRequest(symbol_or_symbols=sym, timeframe=TimeFrame.Day,
                                              start=pd.Timestamp(a).to_pydatetime(), end=pd.Timestamp(b).to_pydatetime())).df
    return df


def probe():
    from alpaca.data.historical.option import OptionHistoricalDataClient
    from alpaca.trading.client import TradingClient
    from alpaca.trading.requests import GetOptionContractsRequest
    k, s = keys()
    n = 0
    out = CACHE / "options"
    out.mkdir(parents=True, exist_ok=True)
    tc = TradingClient(k, s, paper=True)

    def listing(exp_lte, exp_gte):
        r = tc.get_option_contracts(GetOptionContractsRequest(underlying_symbols=["SPY"], type="call", status="inactive",
                                                              expiration_date_gte=exp_gte, expiration_date_lte=exp_lte, limit=1000))
        return r.option_contracts or []

    try:
        c = listing("2024-03-15", "2024-03-15"); n += 1
        log(kind="probe_listing", expiration="2024-03-15", contracts=len(c))
    except Exception as e:  # noqa: BLE001
        n += 1
        log(kind="probe_listing", expiration="2024-03-15", error=type(e).__name__, fatal=fatal(e))
        if fatal(e):
            return
    oc = OptionHistoricalDataClient(k, s)
    for sym, a, b in (("SPY240315C00510000", "2024-01-02", "2024-03-15"), ("SPY230317C00400000", "2023-01-03", "2023-03-17"),
                      ("QQQ250117C00510000", "2024-11-01", "2025-01-17")):
        try:
            df = bars(oc, sym, a, b); n += 1
            d = pd.DatetimeIndex(df.index.get_level_values(-1)) if len(df) else []
            log(kind="probe_bars", contract=sym, bars=int(len(df)), first=str(d.min().date()) if len(df) else None,
                last=str(d.max().date()) if len(df) else None)
        except Exception as e:  # noqa: BLE001
            n += 1
            log(kind="probe_bars", contract=sym, error=type(e).__name__, msg=str(e)[:160], fatal=fatal(e))
            if fatal(e):
                return
    try:
        c = listing("2026-12-18", "2026-11-01"); n += 1
        if c:
            sym = sorted(c, key=lambda x: (x.expiration_date, x.strike_price))[len(c) // 2].symbol
            df = bars(oc, sym, "2026-09-01", "2026-12-18"); n += 1
            d = pd.DatetimeIndex(df.index.get_level_values(-1)) if len(df) else []
            log(kind="probe_bars_recent", contracts_listed=len(c), bars=int(len(df)),
                first=str(d.min().date()) if len(df) else None, last=str(d.max().date()) if len(df) else None)
        else:
            log(kind="probe_listing_recent", contracts=0)
    except Exception as e:  # noqa: BLE001
        log(kind="probe_recent", error=type(e).__name__, msg=str(e)[:160], fatal=fatal(e))
    log(kind="probe_done", requests=n)


def dividends():
    from alpaca.data.historical.corporate_actions import CorporateActionsClient
    from alpaca.data.requests import CorporateActionsRequest
    p = CACHE / "recent/corporate_actions_2022_2026.json"
    if p.exists():
        raise RuntimeError("cache file exists; not overwritten")
    k, s = keys()
    cl = CorporateActionsClient(k, s, raw_data=True)
    raw = cl.get_corporate_actions(CorporateActionsRequest(symbols=["SPY", "QQQ"], types=["cash_dividend"],
                                                           start=pd.Timestamp("2022-01-01").date(), end=pd.Timestamp("2026-12-18").date()))
    p.write_text(json.dumps(raw, default=str))
    recs = (raw.get("corporate_actions", raw) or {}).get("cash_dividends", [])
    log(kind="dividends", records=len(recs), by_symbol={x: sum(r.get("symbol") == x for r in recs) for x in ("SPY", "QQQ")})


if __name__ == "__main__":
    amendment()
    {"probe": probe, "dividends": dividends}[sys.argv[1]]()
