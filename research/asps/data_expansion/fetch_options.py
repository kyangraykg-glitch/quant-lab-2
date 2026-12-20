"""Amendment 4, conditional option-bar download for HTC-A and Candidate B trades with entry on/after 2024-01-01.
Contract rule frozen in allocation_amendment_4.json: call; expiration >= entry + 45 days (HTC-A) or + 14 days (B);
strike nearest the underlying entry fill, tie -> lower. One listing request and one 1Min bar request per trade;
at most 400 requests; stops on the first payment/subscription/permission error. Credentials and prices never printed.
Writes dev/data/cache/options/<candidate>_<instrument>_<entry_ns>.parquet and evidence/options_selection.csv."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
from fetch import keys  # noqa: E402
from fetch_a4 import amendment, fatal, log  # noqa: E402

CACHE = ASPS / "dev/data/cache/options"
TZ = "America/New_York"
FIRST = pd.Timestamp("2024-01-01", tz=TZ)
DAYS = {"HTC-A": 45, "B": 14}
MAX_REQ = 400


def trade_list():
    a = pd.concat([pd.read_csv(ASPS / f"consolidated/evidence/trades_HTC-A_frozen_portfolio_{p}.csv.gz") for p in ("P1", "P2", "P3")])
    a = a[["instrument", "entry_ns", "exit_ns", "fill"]].assign(candidate="HTC-A")
    parts = [a]
    pb = ASPS / "pmr/evidence2/trades_B.csv"
    if pb.exists():
        parts.append(pd.read_csv(pb)[["instrument", "entry_ns", "exit_ns", "fill"]].assign(candidate="B"))
    t = pd.concat(parts, ignore_index=True)
    return t[pd.to_datetime(t["entry_ns"], utc=True) >= FIRST].reset_index(drop=True)


def friday(cs):
    """Amendment 4a: in the earliest week with a listed Friday or Thursday expiration, the Friday;
    the Thursday only when that week's Friday is not listed (exchange holiday)."""
    weeks = {}
    for c in cs:
        if c.expiration_date.weekday() in (3, 4):
            weeks.setdefault(tuple(c.expiration_date.isocalendar()[:2]), []).append(c)
    for w in sorted(weeks):
        fri = [c for c in weeks[w] if c.expiration_date.weekday() == 4]
        return fri if fri else weeks[w]
    return []


def main():
    a4 = amendment()
    fix = "--a4a" in sys.argv
    if fix:
        import hashlib
        raw = (HERE / "allocation_amendment_4a.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != (HERE / "allocation_amendment_4a.sha256").read_text().split()[0]:
            raise PermissionError("amendment 4a checksum mismatch")
        prev = pd.read_csv(HERE / "evidence/options_selection.csv")
        redo = set(prev.loc[prev["status"] != "ok", "entry_ns"].astype("int64"))
    assert a4["adds"]["options_contract_bars_conditional"]["max_requests"] == MAX_REQ
    from alpaca.data.historical.option import OptionHistoricalDataClient
    from alpaca.data.requests import OptionBarsRequest
    from alpaca.data.timeframe import TimeFrame
    from alpaca.trading.client import TradingClient
    from alpaca.trading.requests import GetOptionContractsRequest
    k, s = keys()
    tc, oc = TradingClient(k, s, paper=True), OptionHistoricalDataClient(k, s)
    CACHE.mkdir(parents=True, exist_ok=True)
    T = trade_list()
    n_req, rows = (33, []) if fix else (0, [])
    if fix:
        T = T[T["entry_ns"].astype("int64").isin(redo)].reset_index(drop=True)
    for _, t in T.iterrows():
        if n_req + 3 > MAX_REQ:
            log(kind="options_budget_stop", requests=n_req)
            break
        ent = pd.Timestamp(int(t.entry_ns), tz="UTC").tz_convert(TZ)
        ex = pd.Timestamp(int(t.exit_ns), tz="UTC").tz_convert(TZ)
        lo = (ent + pd.Timedelta(days=DAYS[t.candidate])).date()
        hi = (ent + pd.Timedelta(days=DAYS[t.candidate] + 35)).date()
        p = CACHE / f"{t.candidate}_{t.instrument}_{int(t.entry_ns)}.parquet"
        row = {"candidate": t.candidate, "instrument": t.instrument, "entry_ns": int(t.entry_ns)}
        try:
            cs = []
            for status in ("inactive", "active"):
                r = tc.get_option_contracts(GetOptionContractsRequest(
                    underlying_symbols=[t.instrument], type="call", status=status, expiration_date_gte=lo,
                    expiration_date_lte=hi, strike_price_gte=str(round(t.fill * 0.95, 2)),
                    strike_price_lte=str(round(t.fill * 1.05, 2)), limit=1000))
                n_req += 1
                cs += list(r.option_contracts or [])
                if cs and not fix:
                    break
            if not cs:
                rows.append({**row, "status": "no_contract"})
                continue
            if fix:
                cs = friday(cs)
                if not cs:
                    rows.append({**row, "status": "no_contract"})
                    continue
            e = min(c.expiration_date for c in cs)
            cand = [c for c in cs if c.expiration_date == e]
            c = min(cand, key=lambda c: (abs(float(c.strike_price) - t.fill), float(c.strike_price)))
            row.update(contract=c.symbol, expiration=str(e), strike=float(c.strike_price))
            if not p.exists():
                end = pd.Timestamp(f"{ex.date()} 16:00", tz=TZ)
                df = oc.get_option_bars(OptionBarsRequest(symbol_or_symbols=c.symbol, timeframe=TimeFrame.Minute,
                                                          start=ent.to_pydatetime(), end=end.to_pydatetime())).df
                n_req += 1
                if len(df):
                    df = df.xs(c.symbol, level="symbol") if isinstance(df.index, pd.MultiIndex) else df
                    df = df[["open", "high", "low", "close", "volume"]].astype(float)
                    df.index = pd.DatetimeIndex(df.index).tz_convert("UTC").as_unit("ns")
                    df.to_parquet(p)
                row["bars"] = int(len(df))
            else:
                row["bars"] = int(len(pd.read_parquet(p)))
            row["status"] = "ok" if row["bars"] else "no_bars"
        except Exception as ex_:  # noqa: BLE001
            log(kind="options_error", candidate=t.candidate, error=type(ex_).__name__, msg=str(ex_)[:160], fatal=fatal(ex_))
            row["status"] = "error"
            if fatal(ex_):
                rows.append(row)
                break
        rows.append(row)
    sel = pd.DataFrame(rows)
    sel.to_csv(HERE / ("evidence/options_selection_a4a.csv" if fix else "evidence/options_selection.csv"), index=False)
    log(kind="options_done", requests=n_req, trades=len(T), status=sel["status"].value_counts().to_dict() if len(sel) else {})


if __name__ == "__main__":
    main()
