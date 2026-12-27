"""Re-add the headline figures behind outline Section 5-7 findings from committed ledgers. No market data, no strategy run.
R columns are before extra cost; stressed = R - 0.04 / risk, as in check_ledgers.py."""
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1] / "b1v3/evidence"


def load(p):
    d = pd.read_csv(ROOT / p, low_memory=False)
    return d[d["R"].notna()].copy()


def line(name, d):
    r = d.sort_values("exit_t")["net_R"]
    dd = (r.cumsum().cummax().clip(lower=0) - r.cumsum()).max()
    print(f"{name}: {len(r)} trades, {r.sum():+.2f}R, {r.mean():+.3f}R each, "
          f"PF {r[r > 0].sum() / -r[r < 0].sum():.2f}, {100 * (r > 0).mean():.1f}% wins, DD {dd:.1f}R")


for b in ("setup", "portfolio"):
    print(f"== {b}")
    line("B1 V3 benchmark (A0 x R3)", load(f"c1/BASE_{b}_trades.csv.gz"))
    line("C1, consolidation gate removed", load(f"c1/C1_{b}_trades.csv.gz"))
    line("A0 x R1 (N1's comparison)", load(f"revisions/R1_{b}_trades.csv.gz"))
    line("N1, EMA-free entries", load(f"revisions/N1_{b}_trades.csv.gz"))
    line("B1 V4", load(f"v4_eval/V4_{b}_trades.csv.gz"))
