import pickle, sys
from pathlib import Path
import pandas as pd, numpy as np
A = Path("/home/user/quant-lab-2/research/asps")
bars = {}
for p in Path("raw").glob("*.pkl"):
    s, y = p.stem.split("_"); bars.setdefault(s, []).append(pickle.loads(p.read_bytes()))
bars = {s: pd.concat(v).sort_index() for s, v in bars.items()}
def look(sym, ns, col):
    b = bars[sym]; idx = pd.to_datetime(pd.Series(ns, dtype="int64"), utc=True)
    return b[col].reindex(idx).to_numpy()
def report(name, df, sym, ns, col, val):
    df = df.dropna(subset=[val, ns]).copy()
    got = np.concatenate([look(s, g[ns].astype("int64"), col) for s, g in df.groupby(sym)])
    exp = np.concatenate([g[val].to_numpy(float) for s, g in df.groupby(sym)])
    syms = np.concatenate([g[sym].to_numpy() for s, g in df.groupby(sym)])
    ok = np.isclose(got, exp, atol=1e-9, rtol=0)
    for s in np.unique(syms):
        m = syms == s
        print(f"{name:55s} {s} n={m.sum():5d} match={ok[m].sum():5d} missing_bar={np.isnan(got[m]).sum()}")
    return df[~ok]
# corrected execution foundation (SPY/QQQ): arrival_open at arrival_ns
o = pd.read_csv(A/"execution_foundation/release_evidence/corrected_execution_foundation_portfolio_orders.csv.gz")
bad = report("exec_foundation arrival_open @arrival_ns", o, "instrument", "arrival_ns", "open", "arrival_open")
o["prev"] = o["t"] - 60_000_000_000
report("exec_foundation trigger_close @close of minute t-1m", o.dropna(subset=["trigger_close"]), "instrument", "prev", "close", "trigger_close")
# Strategy A and MPO orders: |arrival_openN| at t+1m (also try t)
for f in ["continuation_a/evidence/standalone/portfolio_orders.csv.gz","continuation_a/evidence/standalone/setup_orders.csv.gz",
          *[f"mpo/evidence/run/{k}_setup_orders.csv.gz" for k in "ABC"]]:
    d = pd.read_csv(A/f); d["v"] = d["arrival_openN"].abs()
    for lag in (0, 60):
        d["ns"] = d["t"] + lag*1_000_000_000
        report(f"{f.split('/')[0]}/{Path(f).name} open@t+{lag}s", d, "instrument", "ns", "open", "v")
tr = pd.read_csv(A/"continuation_a/evidence/standalone/setup_trades.csv.gz")
tr["v"] = tr["trigger_closeN"].abs(); tr["ns"] = tr["t"] - 60_000_000_000
report("continuation_a setup_trades trigger_close @t-1m", tr, "instrument", "ns", "close", "v")
