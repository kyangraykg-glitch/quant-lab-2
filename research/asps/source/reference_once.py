"""Evaluate the frozen selected configuration once on the examined reference period."""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from continue_strategy import breakdown, integrated, pathway
from lab5 import config, data
from scripts import strategy_v2 as S, strategy_v3 as S3, strategy_v4 as F
from strategy import engine as G, engine_v2 as V


def main(dev, ref, selection, out):
    selected = json.loads(selection.read_text())
    freeze = selection.parent / "final_freeze.sha256"
    for line in freeze.read_text().splitlines():
        expected, path = line.split(maxsplit=1)
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Freeze mismatch: {path}")
    files = {p.name: p for p in ref.rglob("*.parquet")}
    calendar = config.load()
    calendar._d["periods"]["dev_end"] = "2024-12-31"
    sessions = data.dev_sessions(calendar)
    R, R3 = S.rules(), S3.rules3()
    dev_reserved = pd.read_csv(dev / "replay_reserved_sessions_2016_2021.csv").session
    ref_reserved = list(ref.rglob("*reserved_sessions*.csv"))
    if len(ref_reserved) != 1:
        raise ValueError("Reference reserved sessions list missing or ambiguous")
    reserved = pd.DatetimeIndex(pd.concat([dev_reserved, pd.read_csv(ref_reserved[0]).session]))
    P = {}
    out.mkdir(exist_ok=True)
    with (out / "reference_run_started.json").open("x") as lock:
        json.dump({"selected": selected, "period": [2022, 2024]}, lock, indent=2)
    for sym in R["instruments"]:
        chunks = [pd.read_csv(dev / "data/cache/lab5" / f"{sym}_sip_split_1m_{y}.csv.gz",
                              index_col="start", float_precision="round_trip") for y in range(2016, 2022)]
        chunks += [pd.read_parquet(files[f"{sym}_sip_split_1m_{y}.parquet"]) for y in range(2022, 2025)]
        raw = pd.concat(chunks)
        raw.index = pd.to_datetime(raw.index, utc=True)
        raw = raw.sort_index()
        bars = data.build_bars(calendar, raw[~raw.index.duplicated()], sessions)
        X = V.context(R, calendar, bars, sessions)
        mask = S.allowed_mask(R, X, [2022, 2024], sessions, reserved)
        P[sym] = (X, G.minute_arrays(bars, sessions, R), V.opportunities(R, X), mask)
    F.EXP = out
    report = {}
    for cost in (1, 2):
        parts = [pathway(R, R3, P, flags, d, mode, cost)[0] for flags, d, mode in selected["paths"]]
        tr = integrated(R, parts) if len(parts) > 1 else S.distinct(parts[0])
        assert not pd.DatetimeIndex(tr.session).isin(reserved).any()
        F.write(tr, f"reference_trades_{cost}x")
        report[str(cost)] = breakdown(R, tr, cost)
    (out / "reference_results.json").write_text(json.dumps(report, indent=2))

if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
