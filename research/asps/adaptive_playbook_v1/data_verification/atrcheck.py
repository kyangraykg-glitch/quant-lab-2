import pickle, sys
from pathlib import Path
import pandas as pd, numpy as np
from lab5 import config, data
c = config.load(); c._d["periods"]["dev_end"] = "2021-12-31"
sess = data.dev_sessions(c)
I = pd.read_csv("/home/user/quant-lab-2/research/asps/playbook_review/output/interactions.csv", usecols=["symbol","t","atr"])
for sym in ("SPY","QQQ","IWM"):
    paths = sorted(Path("../dev/data/cache/lab5").glob(f"{sym}_sip_split_1m_*.csv.gz"))
    x = pd.concat([pd.read_csv(p, index_col="start", float_precision="round_trip") for p in paths])
    x.index = pd.to_datetime(x.index, utc=True); x = x.sort_index(); x = x[~x.index.duplicated()]
    x = x[x.index + pd.Timedelta(minutes=1) <= sess.close.iloc[-1]]
    b = data.build_bars(c, x, sess)["15m"]
    g = I[I.symbol == sym]; ts = pd.to_datetime(g.t, utc=True)
    best = None
    for key in ("index", "end"):
        ser = b["atr"] if key == "index" else b.set_index(pd.DatetimeIndex(b["end"]))["atr"]
        got = ser.reindex(ts).to_numpy(); ok = np.isclose(got, g.atr.to_numpy(), rtol=0, atol=1e-12)
        print(sym, key, "n", len(g), "exact", ok.sum(), "maxabs", np.nanmax(np.abs(got - g.atr.to_numpy())))
