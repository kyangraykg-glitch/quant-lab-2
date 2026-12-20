"""Amendment 5: options affordability / liquidity / coverage review. Aggregates only; no bar printed.
Underlying close of each sample date comes from the cached daily SPY/QQQ bars (no underlying request)."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
from fetch import keys  # noqa: E402
from fetch_a4 import fatal, log  # noqa: E402

CACHE = ASPS / "dev/data/cache/options_review"
OUT = HERE / "evidence/options_review.json"
MAX_REQ = 150
WIN = {"E1": (1, 4, None), "F7": (7, 13, 4), "F14": (14, 20, 4), "F45": (45, 51, 4)}
STRK = {"ATM": 1.0, "OTM2": 1.02, "ITM2": 0.98}


def amendment():
    raw = (HERE / "allocation_amendment_5.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != (HERE / "allocation_amendment_5.sha256").read_text().split()[0]:
        raise PermissionError("amendment 5 checksum mismatch")


def sample_dates():
    import htc
    sess = htc.B.sessions("2024-01-02", "2026-12-18").index
    out = []
    for y in (2024, 2025, 2026):
        for m in (2, 5, 8, 11):
            s = sess[(sess.year == y) & (sess.month == m)]
            out.append(s[0])
    return out


def closes(sym):
    import pmr2
    I = pmr2.stage2_inst(sym)
    return pd.Series(I.d["close"].to_numpy(), index=I.sess.index)


def pick(cs, wd):
    if wd is not None:
        cs = [c for c in cs if c.expiration_date.weekday() == wd] or [c for c in cs if c.expiration_date.weekday() == 3]
    if not cs:
        return None, []
    e = min(c.expiration_date for c in cs)
    return e, [c for c in cs if c.expiration_date == e]


def main():
    amendment()
    from alpaca.data.historical.option import OptionHistoricalDataClient
    from alpaca.data.requests import OptionBarsRequest
    from alpaca.data.timeframe import TimeFrame
    from alpaca.trading.client import TradingClient
    from alpaca.trading.requests import GetOptionContractsRequest
    k, s = keys()
    tc, oc = TradingClient(k, s, paper=True), OptionHistoricalDataClient(k, s)
    CACHE.mkdir(parents=True, exist_ok=True)
    n, rows = 0, []
    for sym in ("SPY", "QQQ"):
        cl = closes(sym)
        for d in sample_dates():
            S = float(cl[d])
            chosen = {}
            for tag, (a, b, wd) in WIN.items():
                if n + 2 > MAX_REQ:
                    break
                cs = []
                for status in ("inactive", "active"):
                    r = tc.get_option_contracts(GetOptionContractsRequest(
                        underlying_symbols=[sym], type="call", status=status,
                        expiration_date_gte=(d + pd.Timedelta(days=a)).date(), expiration_date_lte=(d + pd.Timedelta(days=b)).date(),
                        strike_price_gte=str(round(S * 0.96, 2)), strike_price_lte=str(round(S * 1.04, 2)), limit=1000))
                    n += 1
                    cs += list(r.option_contracts or [])
                    if cs:
                        break
                e, cs = pick(cs, wd)
                for st, f in STRK.items():
                    if cs:
                        c = min(cs, key=lambda c: (abs(float(c.strike_price) - S * f), float(c.strike_price)))
                        chosen[(tag, st)] = (c.symbol, str(e), float(c.strike_price))
            syms = sorted({v[0] for v in chosen.values()})
            p = CACHE / f"{sym}_{d.date()}.parquet"
            df = pd.DataFrame()
            if syms and n < MAX_REQ:
                try:
                    df = oc.get_option_bars(OptionBarsRequest(symbol_or_symbols=syms, timeframe=TimeFrame.Day,
                                                              start=d.to_pydatetime(), end=(d + pd.Timedelta(days=6)).to_pydatetime())).df
                    n += 1
                    if len(df) and not p.exists():
                        df.to_parquet(p)
                except Exception as ex:  # noqa: BLE001
                    log(kind="review_error", error=type(ex).__name__, msg=str(ex)[:160], fatal=fatal(ex))
                    if fatal(ex):
                        raise
            for (tag, st), (osym, e, K) in chosen.items():
                row = {"sym": sym, "date": str(d.date()), "exp_tag": tag, "strike_tag": st, "expiration": e, "dte": (pd.Timestamp(e) - d).days,
                       "moneyness": K / S - 1, "has_bar_d": False}
                if len(df):
                    g = df.xs(osym, level="symbol") if osym in df.index.get_level_values("symbol") else pd.DataFrame()
                    if len(g):
                        g.index = pd.DatetimeIndex(g.index).tz_convert("America/New_York").normalize().tz_localize(None)
                        row["bar_days_d_to_d3"] = int(len(g))
                        if d in g.index:
                            b = g.loc[d]
                            row.update(has_bar_d=True, cost_per_contract=float(b["close"]) * 100, volume=float(b["volume"]),
                                       trades=float(b.get("trade_count", np.nan)), premium_pct_underlying=float(b["close"]) / S)
                rows.append(row)
    R = pd.DataFrame(rows)
    R.to_csv(CACHE / "review_rows.csv", index=False)
    agg = {}
    for (tag, st), g in R.groupby(["exp_tag", "strike_tag"]):
        h = g[g["has_bar_d"]]
        agg[f"{tag}_{st}"] = {"n": int(len(g)), "coverage_bar_on_d": round(float(g["has_bar_d"].mean()), 3),
                              "dte_median": float(g["dte"].median()),
                              "cost_per_contract_median": round(float(h["cost_per_contract"].median()), 0) if len(h) else None,
                              "cost_per_contract_min_max": [round(float(h["cost_per_contract"].min()), 0), round(float(h["cost_per_contract"].max()), 0)] if len(h) else None,
                              "affordable_500_share": round(float((h["cost_per_contract"] <= 500).mean()), 3) if len(h) else None,
                              "premium_pct_underlying_median": round(float(h["premium_pct_underlying"].median()), 4) if len(h) else None,
                              "volume_median": float(h["volume"].median()) if len(h) else None,
                              "trades_median": float(h["trades"].median()) if len(h) else None}
    sp = []
    for (sym, d, tag), g in R[R["has_bar_d"]].groupby(["sym", "date", "exp_tag"]):
        a, o = g[g.strike_tag == "ATM"], g[g.strike_tag == "OTM2"]
        if len(a) and len(o):
            sp.append({"exp_tag": tag, "debit": float(a.cost_per_contract.iloc[0] - o.cost_per_contract.iloc[0]),
                       "width": float((o.moneyness.iloc[0] - a.moneyness.iloc[0]) * 100)})
    SP = pd.DataFrame(sp)
    spreads = {t: {"n": int(len(g)), "debit_median": round(float(g.debit.median()), 0), "affordable_500_share": round(float((g.debit <= 500).mean()), 3)}
               for t, g in SP.groupby("exp_tag")} if len(SP) else {}
    OUT.write_text(json.dumps({"requests": n, "contracts": int(len(R)), "by_expiry_strike": agg, "atm_otm2_call_debit_spread": spreads}, indent=1))
    log(kind="options_review_done", requests=n, contracts=int(len(R)))


if __name__ == "__main__":
    main()
