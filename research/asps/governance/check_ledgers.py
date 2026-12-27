"""Re-aggregate committed trade ledgers to check headline figures.

Arithmetic on files already in the repository. Reads no market data, runs no
strategy code and computes no new outcome.
"""
import glob
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent


def stats(df, r, t="exit_ns"):
    df = df.sort_values(t)
    x = df[r].astype(float)
    loss = -x[x < 0].sum()
    eq = x.cumsum()
    dd = (eq.cummax().clip(lower=0) - eq).max()
    return (f"n={len(x)} win={100 * (x > 0).mean():.1f}% exp={x.mean():+.3f}R net={x.sum():+.2f}R "
            f"PF={x[x > 0].sum() / loss:.2f} DD={dd:.1f}R "
            f"avgW={x[x > 0].mean():+.2f} avgL={x[x < 0].mean():+.2f}")


def load(paths):
    return pd.concat([pd.read_csv(p) for p in paths], ignore_index=True)


def consolidated():
    base = ROOT / "consolidated/evidence"
    for cand, ex in [("HTC-A", "frozen"), ("HTC-B", "frozen"), ("V3_D", "corrected"), ("V3_D", "historical"),
                     ("V3_E", "corrected"), ("B1_R3", "frozen"), ("B1_T", "frozen")]:
        for book in ("portfolio", "setup"):
            fs = [base / f"trades_{cand}_{ex}_{book}_P{i}.csv.gz" for i in (1, 2, 3)]
            for name, sel in [("2016-21", fs[:1]), ("2022-24", fs[1:2]), ("2025-26", fs[2:]), ("2016-now", fs)]:
                print(f"{cand} {ex} {book} {name}: {stats(load(sel), 'stress_R')}")


def others():
    # The R columns of the SR, FBR, HTCX and V30 ledgers are already stressed.
    specs = [("SR " + pathlib.Path(p).name, p) for p in sorted(glob.glob(str(ROOT / "recovery/evidence/trades_*.csv.gz")))]
    specs += [("FBR " + pathlib.Path(p).name, p) for p in sorted(glob.glob(str(ROOT / "fbr/evidence/period/portfolio.csv.gz")))]
    specs += [("HTCX " + pathlib.Path(p).name, p) for p in sorted(glob.glob(str(ROOT / "stocks/evidence/trades_*.csv.gz")))]
    specs += [("B1 frozen " + b, str(ROOT / f"execution_foundation/release_evidence/frozen_B1_{b}_trades.csv.gz")) for b in ("setup", "portfolio")]
    specs += [("B1 corrected " + b, str(ROOT / f"execution_foundation/release_evidence/corrected_execution_foundation_{b}_trades.csv.gz")) for b in ("setup", "portfolio")]
    specs += [("capped " + pathlib.Path(p).name, p) for p in sorted(glob.glob(str(ROOT / "capped_entry/evidence/run/*trades*")))]
    specs += [("V3_D reconciled", str(ROOT / "reconciled/V3_D_trades.csv.gz")), ("B1 reconciled", str(ROOT / "reconciled/B1_trades.csv.gz"))]
    specs += [("V30 setup", str(ROOT / "htc/evidence/evaluation/V30_trades.csv.gz")), ("V30 portfolio", str(ROOT / "htc/evidence/evaluation/V30_portfolio.csv.gz"))]
    for name, p in specs:
        d = pd.read_csv(p, low_memory=False)
        r = next((c for c in ("stress_R", "R_stress", "stressed_R", "net_R_stress", "R", "net_R", "netR", "stress") if c in d), None)
        t = next((c for c in ("exit_ns", "exit_time", "exit_t", "exit", "t_exit", "entry_time") if c in d), None)
        if r is None or t is None:
            print(name, "COLUMNS", list(d.columns)); continue
        d = d[d[r].notna()]
        if "extra_cost" in d:  # B1-era ledgers store R before costs; stressed cost is $0.04 a share round trip
            d["stress"], r = d["R"] - 0.04 / d["risk"], "stress"
        print(f"{name} [{r}]: {stats(d, r, t)}")
        if "side" in d or "direction" in d:
            k = "side" if "side" in d else "direction"
            for v, g in d.groupby(k):
                print(f"   {v}: {stats(g, r, t)}")


if __name__ == "__main__":
    consolidated()
    others()
