"""B1 T: B1 V3 (A0 x R3) restricted to the existing structural-transition classification (TRANSITION_REFERENCE_SPEC.md).

Candidate = the frozen A0 intents (b1v2.intents_a, unchanged) whose opportunity's breakout bar k has
1H structure "bearish" and 1H EMA alignment != -1 (engine_v2 cx st1h/al1h; the classification of
b1d5.context_type, used in TRANSITION_ASSESSMENT.md). Nothing else changes: recognition, trigger, EMA gates,
plan (capped_plan with the natural minimum), R3 management, execution and portfolio rules are the frozen code.
Note: A0 already rejects bearish structure with al1h == -1 at opportunity creation, so for A0 opportunities the
filter is equivalent to st1h[k] == "bearish"; the explicit al1h test is kept to state the classification exactly.

prepare_period() builds the same inputs as b1v2.prepare for a period: development (2016-2021, CSV archive) or the
2022-2024 reference period (2016-2021 CSV + 2022-2024 SIP minute bars fetched once through the lab5 data gate into
the gitignored cache; indicators run on continuous 2016-2024 history; entries only in the period; reserved sessions
excluded). Run from research/asps/source."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
REPO = ASPS.parent.parent
DEV = ASPS / "dev"
REF_CACHE = DEV / "data/cache/lab5_ref"                    # gitignored (research/asps/.gitignore: dev/data/)
SYMS = ("SPY", "QQQ")
PERIODS = {"development": (2016, 2021), "reference": (2022, 2024)}
AUTH = HERE / "b1t_reference_authorization.json"           # written only on the owner's run approval


def is_transition(cx, k):
    return cx["st1h"].iat[k] == "bearish" and int(cx["al1h"].iat[k]) != -1


def k_of(opp):
    return int(str(opp).split(":")[1])


def filter_transition(rows, P):
    return [r for r in rows if is_transition(P[r["instrument"]][0]["cx"], k_of(r["opp"]))]


def intents_t(R, R3, P):
    import b1v2 as B
    ia, pre = B.intents_a(R, R3, P)
    keep = filter_transition(ia, P)
    ids = {(r["instrument"], r["opp"]) for r in keep}
    pre_t = [e for e in pre if (e.get("instrument"), e.get("opp")) in ids]
    return keep, pre_t, ia, pre


# ===================================================================== data
def _ref_minutes(c, sym, year):
    """One reference year from the gitignored cache, fetched once through the lab5 data gate if missing."""
    from lab5 import data
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
    if sym not in SYMS or year not in (2022, 2023, 2024):
        raise PermissionError(f"refused: {sym} {year} is not in the authorized reference scope")
    p = REF_CACHE / f"{sym}_sip_split_1m_{year}.parquet"
    if not p.exists():
        tz = c["lock.tz"]
        s = pd.Timestamp(f"{year}-01-01", tz=tz).tz_convert("UTC")
        e = min(pd.Timestamp(f"{year + 1}-01-01", tz=tz).tz_convert("UTC"),
                pd.Timestamp("2024-12-31 16:00", tz=tz).tz_convert("UTC"))
        df = data._request(c, sym, s, e, TimeFrame(1, TimeFrameUnit.Minute), "split")   # keys from env, never printed
        p.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(p)
    return pd.read_parquet(p)


def reserved_for(sess, period):
    dev_res = pd.DatetimeIndex(pd.read_csv(DEV / "replay_reserved_sessions_2016_2021.csv").session)
    if period == "development":
        return dev_res
    from lab5 import replay_exclusion as rx
    from lab5 import config
    c = config.load()
    manifest = json.loads((REPO / c["replay.manifest"]).read_text())      # sealed: script only, dates never printed
    ref = rx.reserved_sessions(manifest, sess.index, c["replay_exclusion.buffer_sessions"])
    ref = ref[(ref.year >= 2022) & (ref.year <= 2024)]
    return dev_res.union(ref)


def prepare_period(period):
    """-> (R, R3, P, FIVE, reserved, sess) exactly as b1v2.prepare, for the given period."""
    import b1v2 as B
    from lab5 import config, data
    from scripts import strategy_v2 as S, strategy_v3 as S3
    from strategy import engine as G
    from strategy import engine_v2 as V
    y0, y1 = PERIODS[period]
    if period == "reference" and not AUTH.exists():
        raise PermissionError("reference period not authorized: b1t_reference_authorization.json is absent")
    R, R3, c = S.rules(), S3.rules3(), config.load()
    c._d["periods"]["dev_end"] = f"{y1}-12-31"
    sess = data.dev_sessions(c)
    reserved = reserved_for(sess, period)
    P, FIVE = {}, {}
    for sym in R["instruments"]:
        if sym not in SYMS:
            raise PermissionError(f"refused instrument {sym}")
        paths = sorted((DEV / "data/cache/lab5").glob(f"{sym}_sip_split_1m_*.csv.gz"))
        if [p.name.rsplit("_", 1)[-1] for p in paths] != [f"{y}.csv.gz" for y in range(2016, 2022)]:
            raise ValueError("Development minute files must cover exactly 2016-2021")
        parts = [pd.read_csv(p, index_col="start", float_precision="round_trip") for p in paths]
        if period == "reference":
            parts += [_ref_minutes(c, sym, y) for y in (2022, 2023, 2024)]
        x = pd.concat(parts)
        x.index = pd.to_datetime(x.index, utc=True)
        x = x.sort_index()
        x = x[~x.index.duplicated()]
        x = x[x.index + pd.Timedelta(minutes=1) <= sess.close.iloc[-1]]
        if x.index.max().year > y1 or (x.index.min().year != 2016):
            raise ValueError("minute data outside the authorized bounds")
        bars = data.build_bars(c, x, sess)
        X = V.context(R, c, bars, sess)
        mask = S.allowed_mask(R, X, [y0, y1], sess, reserved)
        mask &= ~pd.DatetimeIndex(X["cx"]["session"]).isin(sess.index[-R["session"]["swing_sessions"]:])
        P[sym] = (X, G.minute_arrays(bars, sess, R), V.opportunities(R, X), mask)
        FIVE[sym] = B.five_arrays(X, bars)
    return R, R3, P, FIVE, reserved, sess
