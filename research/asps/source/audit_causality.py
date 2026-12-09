"""Compare continuation output before the same cut on full and truncated inputs."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from continue_strategy import pathway
from lab5 import config, data
from scripts import strategy_v2 as S, strategy_v3 as S3
from strategy import engine as G, engine_v2 as V


def main(root):
    c = config.load()
    c._d["periods"]["dev_end"] = "2018-01-31"
    sess = data.dev_sessions(c)
    R, R3 = S.rules(), S3.rules3()
    reserved = pd.DatetimeIndex(pd.read_csv(root / "replay_reserved_sessions_2016_2021.csv").session)
    frames = [pd.read_csv(root / "data/cache/lab5" / f"SPY_sip_split_1m_{y}.csv.gz",
                          index_col="start", float_precision="round_trip") for y in range(2016, 2019)]
    raw = pd.concat(frames)
    raw.index = pd.to_datetime(raw.index, utc=True)
    raw = raw.sort_index()
    cut = pd.Timestamp("2017-11-15 18:00Z")

    def prep(x):
        bars = data.build_bars(c, x, sess)
        X = V.context(R, c, bars, sess)
        mask = S.allowed_mask(R, X, [2016, 2021], sess, reserved)
        return {"SPY": (X, G.minute_arrays(bars, sess, R), V.opportunities(R, X), mask)}

    full = prep(raw[raw.index < sess.close.iloc[-1]])
    truncated = prep(raw[raw.index < cut])
    release = cut.value - 7 * 24 * 60 * 60 * 10**9
    columns = ["opp", "t", "fill", "stop", "exit_t", "R", "why", "duplicate"]
    for rule, d, mode in [("C1", 1, "swing"), ("C2", 1, "swing"), ("D1", 1, "swing"),
                          ("D2", 1, "swing"), ("E1", 1, "swing"), ("F2", -1, "swing"),
                          ("G1", 1, "intraday")]:
        flags = ("A1", "A2", "B1", rule)
        a, b = [pathway(R, R3, P, flags, d, mode)[0] for P in (full, truncated)]
        aa, bb = [tr.loc[tr.t < release, columns].reset_index(drop=True) for tr in (a, b)]
        assert len(aa) > 0
        pd.testing.assert_frame_equal(aa, bb)
        print(rule, len(aa), "prefix decisions and outcomes agree", flush=True)
    f, p = full["SPY"][0], truncated["SPY"][0]
    n = int(np.searchsorted(f["cx"]["t"], cut.value, "left"))
    cols = ["t", "A", "e5", "e9", "e20", "fh_i", "fl_i", "st15", "st1h", "st4h"]
    pd.testing.assert_frame_equal(f["cx"][cols].iloc[:n].reset_index(drop=True),
                                  p["cx"][cols].iloc[:n].reset_index(drop=True))
    print(n, "completed feature bars agree", flush=True)

if __name__ == "__main__":
    main(Path(sys.argv[1]))
