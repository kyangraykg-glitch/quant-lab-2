"""Development data loader for the playbook review (SPY, QQQ, IWM 2016-2021; reserved sessions masked)."""
from pathlib import Path
import pickle

import pandas as pd

from lab5 import config, data
from scripts import strategy_v2 as S
from strategy import engine as G, engine_v2 as V

SYMBOLS = ("SPY", "QQQ", "IWM")


def load(dev, sym, cache=None):
    if cache and (Path(cache) / f"{sym}.pkl").exists():
        return pickle.loads((Path(cache) / f"{sym}.pkl").read_bytes())
    R, c = S.rules(), config.load()
    c._d["periods"]["dev_end"] = "2021-12-31"
    sess = data.dev_sessions(c)
    reserved = pd.DatetimeIndex(pd.read_csv(dev / "replay_reserved_sessions_2016_2021.csv").session)
    paths = sorted((dev / "data/cache/lab5").glob(f"{sym}_sip_split_1m_*.csv.gz"))
    if [p.name.rsplit("_", 1)[-1] for p in paths] != [f"{y}.csv.gz" for y in range(2016, 2022)]:
        raise ValueError("Development minute files must cover exactly 2016-2021")
    x = pd.concat([pd.read_csv(p, index_col="start", float_precision="round_trip") for p in paths])
    x.index = pd.to_datetime(x.index, utc=True)
    x = x.sort_index()
    x = x[~x.index.duplicated()]
    x = x[x.index + pd.Timedelta(minutes=1) <= sess.close.iloc[-1]]
    bars = data.build_bars(c, x, sess)
    X = V.context(R, c, bars, sess)
    mask = S.allowed_mask(R, X, [2016, 2021], sess, reserved)
    out = {"R": R, "X": X, "m": G.minute_arrays(bars, sess, R), "mask": mask,
           "bars": {k: bars[k] for k in ("5m", "15m", "1h", "4h")}}
    if cache:
        Path(cache).mkdir(parents=True, exist_ok=True)
        (Path(cache) / f"{sym}.pkl").write_bytes(pickle.dumps(out))
    return out
