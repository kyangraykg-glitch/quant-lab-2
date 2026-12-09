"""Run strategy tests through authorized development-only fixtures."""
import os
from pathlib import Path

import pandas as pd
import pytest

from lab5 import data

root = Path(os.environ["STRATEGY_DEV_ROOT"]).resolve()
original_sessions = data.dev_sessions

def dev_sessions(cfg):
    cfg._d["periods"]["dev_end"] = "2021-12-31"
    return original_sessions(cfg)

def load_minutes(cfg, symbol, *args, **kwargs):
    frames = [pd.read_csv(root / "data/cache/lab5" / f"{symbol}_sip_split_1m_{y}.csv.gz",
                          index_col="start", float_precision="round_trip") for y in range(2016, 2022)]
    out = pd.concat(frames)
    out.index = pd.to_datetime(out.index, utc=True)
    return out.sort_index()

data.dev_sessions = dev_sessions
data.load_minutes = load_minutes
raise SystemExit(pytest.main(["-q", "tests/test_strategy_v2.py", "tests/test_strategy_v3.py",
                              "tests/test_strategy_v4.py", "tests/test_continuation_policy.py"]))
