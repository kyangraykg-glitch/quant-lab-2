"""Post-run correction of the benchmark bar-index self-check in run_apv1.benchmark_compare.

The run's check compared t15[j] with the benchmark's t, but in execution_foundation/model.py
j is the arm bar and t is the trigger time at bar jd = j + 1. The correct check is t15[jd] == t.
This script does not change any strategy result; it only verifies that the benchmark's 15m bar
indices (used in the lineage keys) are in the same index space as APv1's.
Usage (from research/asps/source, same PYTHONPATH as run_apv1.py): python check_bench_alignment.py DEV CACHE"""
import sys, numpy as np, pandas as pd
from pathlib import Path
import run_apv1 as RA, apv1 as Q
from lab5 import config, data
dev, cache = Path(sys.argv[1]), Path(sys.argv[2])
c5 = config.load(); c5._d["periods"]["dev_end"] = "2021-12-31"; sess = data.dev_sessions(c5)
b = pd.read_csv(Path(RA.__file__).resolve().parent.parent / "execution_foundation/release_evidence/corrected_execution_foundation_portfolio_trades.csv.gz")
ok_all = True
for s in ("SPY", "QQQ"):
    t15 = Q.prepare(RA.load(dev, s, cache), sess, c5)["t15"]
    x = b[b.instrument == s]
    wrong = int(sum(int(t15[j]) == int(t) for j, t in zip(x.j, x.t)))
    right = int(sum(int(t15[jd]) == int(t) for jd, t in zip(x.jd, x.t)))
    jd_is_j1 = bool((x.jd == x.j + 1).all())
    print(f"{s}: rows={len(x)} t15[j]==t:{wrong} t15[jd]==t:{right} jd==j+1:{jd_is_j1}")
    ok_all &= right == len(x) and jd_is_j1
print("bar_index_alignment_ok (corrected):", ok_all)
