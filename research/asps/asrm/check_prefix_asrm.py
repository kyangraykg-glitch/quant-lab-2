"""Prefix invariance: ASRM recognition on a truncated development prefix equals the full run for every
interaction (both sides) started before the horizon, with every lifecycle field of interactions that
ended before the horizon (SPY 2016-2017)."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import asrm
from lab5 import config, data
from model import Contract
from scripts import strategy_v2 as S
from strategy import engine as G, engine_v2 as V

FIELDS = ["id", "start_q", "arm_q", "area_lo", "area_hi", "area_strength", "area_refs", "end", "end_q", "decision_q",
          "local_i", "lh_i", "context", "context_reason", "readiness", "qualification", "plan_stop", "plan_target", "plan_limit"]


def main(root):
    c = config.load()
    c._d["periods"]["dev_end"] = "2018-01-31"
    sessions = data.dev_sessions(c)
    R = S.rules()
    contract = Contract(**json.loads((Path(__file__).resolve().parent.parent / "execution_foundation" / "contract.json").read_text()))
    cut = pd.Timestamp("2017-11-15 18:00Z")
    horizon = int(pd.Timestamp("2017-11-14 00:00Z").value)
    reserved = pd.DatetimeIndex(pd.read_csv(root / "replay_reserved_sessions_2016_2021.csv").session)
    raw = pd.concat([pd.read_csv(root / "data/cache/lab5" / f"SPY_sip_split_1m_{y}.csv.gz", index_col="start",
                                 float_precision="round_trip") for y in range(2016, 2019)])
    raw.index = pd.to_datetime(raw.index, utc=True)
    raw = raw.sort_index()
    out = []
    for end in [sessions.close.iloc[-1], cut]:
        bars = data.build_bars(c, raw[raw.index < end], sessions)
        X = V.context(R, c, bars, sessions)
        mask = S.allowed_mask(R, X, [2016, 2021], sessions, reserved)
        m = G.minute_arrays(bars, sessions, R)
        t = X["cx"].t.to_numpy()
        rows = []
        for d in (1, -1):
            for e in asrm.recognize(R, X, m, mask, "SPY", d):
                if e.get("end") == "recovery":
                    asrm.decision(R, X, m, mask, e, contract)
                rows.append(e)
        df = pd.DataFrame(rows)
        df = df[df.start_t < horizon].copy()
        done = df.end_q.notna() & (df.end_q.fillna(0).astype(int).map(lambda k: t[k]) < horizon)
        for col in FIELDS:
            if col not in df:
                df[col] = None
        df = df[FIELDS].astype(object)
        df.loc[~done, FIELDS[7:]] = "open at horizon"
        out.append(df.sort_values("id").reset_index(drop=True))
    pd.testing.assert_frame_equal(out[0], out[1])
    n_dec = int((out[0].end == "recovery").sum())
    print(f"ASRM prefix invariance: {len(out[0])} interactions ({n_dec} decisions) identical before the cut")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
