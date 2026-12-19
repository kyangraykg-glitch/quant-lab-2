"""Consistent bar construction for the expanded dataset (no strategy logic).

Executable representation: raw (unadjusted) SIP prices, i.e. what actually traded.
Analytical representation: split-adjusted prices plus a dividend/distribution record, from which
total-return daily series are built. The two are never mixed silently: every frame states its basis.

Regular-session bars only. Sessions come from the XNYS exchange calendar (holidays, DST, early closes).
30-minute bars are kept when their start lies in [open, close); 1h and 4h bars are anchored at the
session open, never span two sessions, and the last bar of a session is short when needed (4h: 09:30-13:30,
13:30-16:00; early close 13:00: 09:30-13:00). Each bar carries `end`; a bar is usable only at or after `end`
and only if complete (all its 30-minute constituents present)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "dev/data/cache/dx"
TZ = "America/New_York"
FIRST, LAST = "2016-01-04", "2021-12-31"
STEP = pd.Timedelta(minutes=30)


def sessions(first=FIRST, last=LAST) -> pd.DataFrame:
    import exchange_calendars as xcals
    cal = xcals.get_calendar("XNYS")
    sch = cal.schedule.loc[first:last, ["open", "close"]]
    out = pd.DataFrame({"open": sch["open"].dt.tz_convert(TZ), "close": sch["close"].dt.tz_convert(TZ)})
    out.index = pd.DatetimeIndex(out.index.date, name="session")
    out["early_close"] = (out["close"] - out["open"]) < pd.Timedelta(hours=6, minutes=30)
    return out


def load30(sym, adj) -> pd.DataFrame:
    paths = sorted(CACHE.glob(f"{sym}_sip_{adj}_30m_*.parquet"))
    if not paths:
        raise FileNotFoundError(f"{sym} {adj}")
    x = pd.concat([pd.read_parquet(p) for p in paths]).sort_index()
    x.index = pd.DatetimeIndex(x.index).tz_convert(TZ)
    return x


def _ns(x):
    return pd.DatetimeIndex(x).as_unit("ns").asi8


def rth30(x: pd.DataFrame, sess: pd.DataFrame) -> pd.DataFrame:
    """30-minute bars whose start lies in [open, close), tagged with session, slot and end."""
    t, o, c = _ns(x.index), _ns(sess["open"]), _ns(sess["close"])
    pos = np.searchsorted(o, t, side="right") - 1
    ok = pos >= 0
    ok[ok] &= t[ok] < c[pos[ok]]
    out = x.loc[ok, ["open", "high", "low", "close", "volume"]].copy()
    p = pos[ok]
    out["session"] = sess.index[p]
    off = t[ok] - o[p]
    out["aligned"] = off % STEP.value == 0
    out["slot"] = off // STEP.value
    out["end"] = pd.DatetimeIndex(np.minimum(t[ok] + STEP.value, c[p]), tz="UTC").tz_convert(TZ)
    return out


def expected_slots(sess: pd.DataFrame) -> pd.Series:
    return np.ceil((sess["close"] - sess["open"]) / STEP).astype(int)


def aggregate(r30: pd.DataFrame, sess: pd.DataFrame, minutes: int | None) -> pd.DataFrame:
    """minutes=None -> one bar per session (daily). Anchored at the open; completeness flagged."""
    so = sess["open"].reindex(r30["session"]).to_numpy()
    sc = sess["close"].reindex(r30["session"]).to_numpy()
    off = (r30.index - pd.DatetimeIndex(so)).to_numpy()
    tf = pd.Timedelta(minutes=minutes) if minutes else pd.Timedelta(days=1)
    k = (off // tf.to_timedelta64()).astype(int)
    df = r30[["open", "high", "low", "close", "volume", "session"]].assign(k=k)
    g = df.groupby(["session", "k"], sort=True)
    out = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
                volume=("volume", "sum"), n30=("open", "size")).reset_index()
    o = sess["open"].reindex(out["session"]).reset_index(drop=True)
    c = sess["close"].reindex(out["session"]).reset_index(drop=True)
    start = o + out["k"] * tf
    end = pd.concat([start + tf, c], axis=1).min(axis=1)
    out["start"], out["end"] = start.to_numpy(), end.to_numpy()
    out["expected30"] = np.ceil((end - start) / STEP).astype(int).to_numpy()
    out["complete"] = out["n30"] == out["expected30"]
    out["short_bar"] = (end - start).to_numpy() < tf.to_timedelta64()
    return out.drop(columns="k").set_index("start")


def build(sym, adj, sess=None) -> dict:
    sess = sessions() if sess is None else sess
    r = rth30(load30(sym, adj), sess)
    return {"30m": r, "1h": aggregate(r, sess, 60), "4h": aggregate(r, sess, 240), "1d": aggregate(r, sess, None)}


def closed(bars: pd.DataFrame, cut) -> pd.DataFrame:
    """Bars usable at `cut`: ended at or before it."""
    return bars[bars["end"] <= pd.Timestamp(cut)]


# ---------------------------------------------------------------- corporate actions / analytical series
def corporate_actions() -> dict:
    import json
    raw = json.loads((CACHE / "corporate_actions_2016_2021.json").read_text())
    return raw.get("corporate_actions", raw)


def dividends(sym) -> pd.DataFrame:
    rows = [r for r in corporate_actions().get("cash_dividends", []) if r.get("symbol") == sym]
    d = pd.DataFrame(rows)
    if d.empty:
        return pd.DataFrame(columns=["ex_date", "rate"])
    d["ex_date"] = pd.to_datetime(d["ex_date"])
    d = d.drop_duplicates(["symbol", "ex_date", "rate"])          # exact duplicate records in the source
    return d[["ex_date", "rate"] + [c for c in ("special", "foreign", "payable_date") if c in d]].sort_values("ex_date")


def total_return_daily(d1: pd.DataFrame, divs: pd.DataFrame, extra: pd.Series | None = None) -> pd.Series:
    """Analytical close-to-close total return from split-adjusted daily bars plus cash dividends
    (and optional other distributions in $/share, indexed by ex-date). Raw prices are not changed."""
    dist = pd.Series(0.0, index=d1.index)
    for _, r in divs.iterrows():
        if r["ex_date"] in dist.index:
            dist[r["ex_date"]] += float(r["rate"])
    if extra is not None:
        for k, v in extra.items():
            if k in dist.index:
                dist[k] += float(v)
    return (d1["close"] + dist) / d1["close"].shift(1) - 1


def discontinuities() -> dict:
    import json
    items = json.loads((HERE / "discontinuities.json").read_text())["items"]
    out = {}
    for it in items:
        out.setdefault(it["symbol"], []).append(pd.Timestamp(it["session"]))
    return out


def dividends_reconciled(sym) -> pd.DataFrame:
    """Amendment-1 reconciled dividends (crosscheck.py): ex_date, rate, source, usage."""
    d = pd.read_csv(CACHE / "dividends_reconciled_2016_2021.csv", parse_dates=["ex_date"])
    return d[d["symbol"] == sym].sort_values("ex_date").reset_index(drop=True)
