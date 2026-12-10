"""Prefix invariance: H2 recognition on a truncated development prefix equals the full run for every
label, range establishment and interaction decided before the cut (SPY 2016-2017)."""
import json
from pathlib import Path
import sys

import pandas as pd

import h2
from lab5 import config, data
from model import Contract
from scripts import strategy_v2 as S
from strategy import engine as G, engine_v2 as V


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
        labels, ranges, inter = h2.recognize(R, X, G.minute_arrays(bars, sessions, R), mask, "SPY", contract)
        L = pd.DataFrame(labels).query("t < @horizon").reset_index(drop=True)
        Rg = pd.DataFrame([{k: r[k] for k in ("id", "q", "t", "lo", "hi", "width", "atr")} | {"band": str(r["band"]), "sig": str(r["significant"]),
                            "end": r["end"] if r["end_t"] is not None and r["end_t"] < horizon else None} for r in ranges]).query("t < @horizon").reset_index(drop=True)
        I = pd.DataFrame(inter)
        I = I[I.get("reject_t", pd.Series(dtype=float)).fillna(0) < horizon]
        I = I[I.start_t < horizon][[c_ for c_ in ("id", "start_q", "probe", "end", "reject_q", "qualified", "plan_reason", "plan_stop", "plan_target") if c_ in I]]
        I.loc[I.end.isna(), "end"] = "open"
        out.append((L, Rg, I.reset_index(drop=True)))
    for a, b in zip(*out):
        pd.testing.assert_frame_equal(a, b)
    print(f"H2 prefix invariance: {len(out[0][0])} structure labels, {len(out[0][1])} ranges, {len(out[0][2])} interactions identical before the cut")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
