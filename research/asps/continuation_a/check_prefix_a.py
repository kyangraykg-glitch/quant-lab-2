"""Prefix invariance: Strategy A recognition, decisions and plans on a truncated development prefix equal
the full run for every interaction started and resolved before the horizon (SPY 2016-2017)."""
import json
from pathlib import Path
import sys

import pandas as pd

import strategy_a as A
from lab5 import config, data
from model import Contract
from scripts import strategy_v2 as S
from strategy import engine as G, engine_v2 as V

FIELDS = ["id", "k", "area_lo", "area_hi", "with_trend", "stage", "decision_q", "accepted_q", "extremeN", "pivotN",
          "stopN", "tp1N", "runnerN", "capN"]


def main(root):
    c = config.load()
    c._d["periods"]["dev_end"] = "2018-01-31"
    sessions = data.dev_sessions(c)
    R = S.rules()
    contract = Contract(**json.loads((Path(__file__).resolve().parent.parent / "execution_foundation" / "contract.json").read_text()))
    cut = pd.Timestamp("2017-11-15 18:00Z")
    horizon = int(pd.Timestamp("2017-11-10 00:00Z").value)     # > 2 sessions before the cut
    reserved = pd.DatetimeIndex(pd.read_csv(root / "replay_reserved_sessions_2016_2021.csv").session)
    raw = pd.concat([pd.read_csv(root / "data/cache/lab5" / f"SPY_sip_split_1m_{y}.csv.gz", index_col="start",
                                 float_precision="round_trip") for y in range(2016, 2019)])
    raw.index = pd.to_datetime(raw.index, utc=True)
    raw = raw.sort_index()
    out = []
    for end in [sessions.close.iloc[-1], cut]:
        bars = data.build_bars(c, raw[raw.index < end], sessions)
        X = V.context(R, c, bars, sessions)
        D = {"X": X, "m": G.minute_arrays(bars, sessions, R), "mask": S.allowed_mask(R, X, [2016, 2021], sessions, reserved)}
        df = pd.DataFrame(A.recognize(R, D, "SPY", contract))
        df = df[df.start_t < horizon]
        for col in FIELDS:
            if col not in df:
                df[col] = None
        out.append(df[FIELDS].astype(object).sort_values("id").reset_index(drop=True))
    pd.testing.assert_frame_equal(out[0], out[1])
    print(f"Strategy A prefix invariance: {len(out[0])} interactions identical before the horizon")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
