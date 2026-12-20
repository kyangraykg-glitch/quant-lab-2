"""Period inputs for the consolidated evaluation (protocol.json). Run from research/asps/source with
PYTHONPATH=.:..:../execution_foundation:../capped_entry:../b1v2:../b1v3:../htc:../data_expansion:../consolidated

prepare(period) reproduces b1t.prepare_period (frozen) for 'development' and 'reference' and extends it, with the same
construction, to 'recent' (2025-01-02..2026-12-18, amendment 3): minutes = dev CSV 2016-2021 + lab5_ref 2022-2024
(+ recent cache 2025-2026); indicators continuous from 2016; entries only in the period; replay-reserved sessions
excluded (dev list + sealed-manifest sessions from 2022 on, by script, counts only).
htc_inst(sym, period) builds HTC instruments: development = htc.load (frozen dx raw 30m, reconciled dividends);
reference = htc2_eval.ref_inst (frozen); recent = the ref_inst construction with 2024 warm-up + 2025-2026."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
REPO = ASPS.parent.parent
DEV = ASPS / "dev"
REF = DEV / "data/cache/lab5_ref"
RECENT = DEV / "data/cache/recent"
SYMS = ("SPY", "QQQ")
PERIODS = {"development": (2016, 2021, "2021-12-31"), "reference": (2022, 2024, "2024-12-31"), "recent": (2025, 2026, "2026-12-18")}


def _minutes_file(sym, year):
    if sym not in SYMS:
        raise PermissionError(f"refused instrument {sym}")
    if 2022 <= year <= 2024:
        return pd.read_parquet(REF / f"{sym}_sip_split_1m_{year}.parquet")
    if year in (2025, 2026):
        return pd.read_parquet(RECENT / f"{sym}_sip_split_1m_{year}.parquet")
    raise PermissionError(f"refused year {year}")


def reserved_for(sess, period):
    dev_res = pd.DatetimeIndex(pd.read_csv(DEV / "replay_reserved_sessions_2016_2021.csv").session)
    if period == "development":
        return dev_res, 0
    from lab5 import config
    from lab5 import replay_exclusion as rx
    c = config.load()
    manifest = json.loads((REPO / c["replay.manifest"]).read_text())      # sealed: script only, dates never printed
    ref = rx.reserved_sessions(manifest, sess.index, c["replay_exclusion.buffer_sessions"])
    ref = ref[ref.year >= 2022]
    y0, y1, _ = PERIODS[period]
    return dev_res.union(ref), int(((ref.year >= y0) & (ref.year <= y1)).sum())


def prepare(period, v3_mask=False):
    """-> (R, R3, P, FIVE, reserved, sess, n_reserved_in_period). P[sym] = (X, minute arrays, opportunities, mask).
    v3_mask=True: the V3 runner's own mask (strategy_v2.allowed_mask only, no end-of-data cut) for reference/recent."""
    import b1v2 as B
    from lab5 import config, data
    from scripts import strategy_v2 as S, strategy_v3 as S3
    from strategy import engine as G
    from strategy import engine_v2 as V
    y0, y1, end = PERIODS[period]
    R, R3, c = S.rules(), S3.rules3(), config.load()
    c._d["periods"]["dev_end"] = end
    sess = data.dev_sessions(c)
    reserved, n_res = reserved_for(sess, period)
    P, FIVE = {}, {}
    for sym in R["instruments"]:
        if sym not in SYMS:
            raise PermissionError(f"refused instrument {sym}")
        paths = sorted((DEV / "data/cache/lab5").glob(f"{sym}_sip_split_1m_*.csv.gz"))
        if [p.name.rsplit("_", 1)[-1] for p in paths] != [f"{y}.csv.gz" for y in range(2016, 2022)]:
            raise ValueError("Development minute files must cover exactly 2016-2021")
        parts = [pd.read_csv(p, index_col="start", float_precision="round_trip") for p in paths]
        parts += [_minutes_file(sym, y) for y in range(2022, y1 + 1)]
        x = pd.concat(parts)
        x.index = pd.to_datetime(x.index, utc=True)
        x = x.sort_index()
        x = x[~x.index.duplicated()]
        x = x[x.index + pd.Timedelta(minutes=1) <= sess.close.iloc[-1]]
        if x.index.max().year > y1 or x.index.min().year != 2016:
            raise ValueError("minute data outside the authorized bounds")
        bars = data.build_bars(c, x, sess)
        X = V.context(R, c, bars, sess)
        mask = S.allowed_mask(R, X, [y0, y1], sess, reserved)
        if not (v3_mask and period != "development"):
            mask &= ~pd.DatetimeIndex(X["cx"]["session"]).isin(sess.index[-R["session"]["swing_sessions"]:])
        P[sym] = (X, G.minute_arrays(bars, sess, R), V.opportunities(R, X), mask)
        FIVE[sym] = B.five_arrays(X, bars)
    return R, R3, P, FIVE, reserved, sess, n_res


# ===================================================================== HTC
def htc_reserved(period):
    import htc
    dev_res = pd.DatetimeIndex(pd.read_csv(DEV / "replay_reserved_sessions_2016_2021.csv").session)
    if period == "development":
        return dev_res, 0
    from lab5 import config
    from lab5 import replay_exclusion as rx
    c = config.load()
    cal = htc.B.sessions(c["periods.dev_start"], PERIODS[period][2])
    manifest = json.loads((REPO / c["replay.manifest"]).read_text())      # sealed: script only, dates never printed
    ref = rx.reserved_sessions(manifest, cal.index, c["replay_exclusion.buffer_sessions"])
    ref = ref[ref.year >= 2022]
    y0, y1, _ = PERIODS[period]
    return dev_res.union(ref), int(((ref.year >= y0) & (ref.year <= y1)).sum())


def _x30(sym, years):
    m = pd.concat([_minutes_file(sym, y) for y in years]).sort_index()
    m.index = pd.DatetimeIndex(m.index).tz_convert("UTC")
    g = m.groupby(m.index.floor("30min"))
    x30 = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                        "close": g["close"].last(), "volume": g["volume"].sum()})
    import htc
    x30.index = x30.index.tz_convert(htc.B.TZ)
    return x30


def htc_inst(sym, period):
    import htc
    import htc2_eval as H2
    if period == "development":
        return htc.load(sym), {}
    reserved, n_res = htc_reserved(period)
    if period == "reference":
        I, integ = H2.ref_inst(sym, reserved)
        return I, {**integ, "reserved_sessions_in_period": n_res}
    sess = htc.B.sessions("2024-01-02", "2026-12-18")
    x = _x30(sym, [2024, 2025, 2026])
    r = htc.B.rth30(x, sess)
    sidx = pd.Series(np.arange(len(sess)), index=sess.index)
    b30 = pd.DataFrame({"start": r.index, "end": r["end"].to_numpy(), "open": r["open"].to_numpy(),
                        "high": r["high"].to_numpy(), "low": r["low"].to_numpy(), "close": r["close"].to_numpy(),
                        "s": sidx.reindex(r["session"]).to_numpy()})
    I = htc.make_inst(sym, sess, b30, reserved_dates=reserved, divs={}, disc=[])
    exp = htc.B.expected_slots(sess)
    got = b30.groupby("s").size().reindex(range(len(sess)), fill_value=0).to_numpy()
    ry = sess.index.year >= 2025
    return I, {"sessions_recent": int(ry.sum()), "sessions_complete_recent": int((got[ry] == exp.to_numpy()[ry]).sum()),
               "sessions_missing_recent": int((got[ry] == 0).sum()), "reserved_sessions_in_period": n_res}
