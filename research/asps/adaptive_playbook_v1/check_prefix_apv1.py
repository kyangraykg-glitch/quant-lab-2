"""Prefix invariance: SPY decisions computed on data truncated at a cutoff equal the full-data decisions
for every decision time before the cutoff (both sides, all pathways, both plans, scores and observations)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import apv1 as Q
from lab5 import config, data
from scripts import strategy_v2 as S
from strategy import engine as G, engine_v2 as V
from run_apv1 import decision_ledger

CUT = pd.Timestamp("2018-06-29 16:00", tz="America/New_York").tz_convert("UTC")


def build(dev, cutoff=None):
    R, c = S.rules(), config.load()
    c._d["periods"]["dev_end"] = "2021-12-31"
    sess = data.dev_sessions(c)
    reserved = pd.DatetimeIndex(pd.read_csv(dev / "replay_reserved_sessions_2016_2021.csv").session)
    paths = sorted((dev / "data/cache/lab5").glob("SPY_sip_split_1m_*.csv.gz"))
    x = pd.concat([pd.read_csv(p, index_col="start", float_precision="round_trip") for p in paths])
    x.index = pd.to_datetime(x.index, utc=True)
    x = x.sort_index()
    x = x[~x.index.duplicated()]
    x = x[x.index + pd.Timedelta(minutes=1) <= sess.close.iloc[-1]]
    if cutoff is not None:
        x = x[x.index + pd.Timedelta(minutes=1) <= cutoff]
        sess = sess[sess.close <= cutoff]
    bars = data.build_bars(c, x, sess)
    X = V.context(R, c, bars, sess)
    mask = S.allowed_mask(R, X, [2016, 2021], sess, reserved)
    D = {"R": R, "X": X, "m": G.minute_arrays(bars, sess, R), "mask": mask, "bars": {k: bars[k] for k in ("5m", "15m", "1h", "4h")}}
    P = Q.prepare(D, sess, c)
    rows = []
    for d in (1, -1):
        Sd = Q.side(P, d)
        o, _ = Q.recognize(P, Sd, "SPY")
        rows += Q.decisions(P, Sd, o)
    return decision_ledger(rows)


def main(dev):
    full = build(dev)
    part = build(dev, CUT)
    lim = int(CUT.value) - 24 * 3600 * 10**9
    a = full[full.tau < lim].sort_values(["id", "tau"]).reset_index(drop=True)
    b = part[part.tau < lim].sort_values(["id", "tau"]).reset_index(drop=True)
    assert len(a) == len(b), (len(a), len(b))
    cols = [c for c in a.columns]
    pd.testing.assert_frame_equal(a[cols], b[cols], check_exact=False, rtol=0, atol=1e-9)
    print(f"prefix invariance OK: {len(a)} decision rows before {CUT} identical (all columns)")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
