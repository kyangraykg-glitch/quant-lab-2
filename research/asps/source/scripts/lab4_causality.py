"""Lab 4 causality check on the new symbols' real TRAIN data (plan section 9.4): 25 random cuts per
new symbol at arbitrary minutes and seconds (seed lab4 causality.seed + symbol index), Setups B and
C, both directions, both triggers (Lab 3's and Lab 3b's own checks, unchanged), plus the
earnings-gap table: every session whose first minute closed by the cut must have the same gap,
ATRd at the previous close and flag. Detector output only. Writes results/lab4_causality.json."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from lab2.bars import rth_minutes, truncate_minutes
from lab2.calendar import sessions
from lab2.causality import random_cuts
from lab2.config import ROOT, ns
from lab3 import causality as cz3
from lab3b import causality as cz5
from lab3b.bars5 import build_all5
from lab4 import config as c4
from lab4 import gaps
from lab4.data import load_minutes


def gap_check(m, sess, cfg, cut: int, full: pd.DataFrame) -> list[str]:
    ge = cfg["lab4.lab4.earnings_gap"]
    cutg = gaps.gap_table(rth_minutes(truncate_minutes(m, cut), sess), ge["atr_daily_length"], ge["gap_atr_mult"])
    opened = ns(sess["open"]) + 60_000_000_000 <= cut
    days = sess.index[opened]
    f, c = full[full.index.isin(days)], cutg[cutg.index.isin(days)]
    if not f.index.equals(c.index):
        return [f"gap sessions {len(f)} vs {len(c)}"]
    bad = []
    for col in ("gap", "atr_d_prev", "gap_atr"):
        a, b = f[col].to_numpy(), c[col].to_numpy()
        if not np.array_equal(np.isnan(a), np.isnan(b)) or not np.allclose(a[~np.isnan(a)], b[~np.isnan(b)], atol=1e-9, rtol=0):
            bad.append(f"gap {col}")
    if not f["big"].equals(c["big"]):
        bad.append("gap flag")
    return bad


def main() -> None:
    c4.check_rules_hash()
    cfg = c4.load()
    t0 = time.time()
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    ge = cfg["lab4.lab4.earnings_gap"]
    rows = []
    for k, sym in enumerate(cfg["lab4.lab4.symbols_new"]):
        m = load_minutes(cfg, sym)
        b = build_all5(m, sess, cfg)
        cuts = random_cuts(m, cfg["lab4.causality.cuts"], cfg["lab4.causality.seed"] + k)
        rows += [dict(r, trigger="15m") for r in cz3.check(m, sess, cfg, sym, ["B", "C"], cuts,
                                                           {kk: v for kk, v in b.items() if kk != "5m"})]
        rows += [dict(r, trigger="5m") for r in cz5.check(m, sess, cfg, sym, ["B", "C"], cuts, b)]
        full = gaps.gap_table(b["1m"], ge["atr_daily_length"], ge["gap_atr_mult"])
        for c in cuts:
            bad = gap_check(m, sess, cfg, int(c), full)
            rows.append({"symbol": sym, "setup": "-", "direction": "-", "trigger": "earnings-gap tag",
                         "cut": str(pd.Timestamp(int(c), tz="UTC").tz_convert(cfg["session.tz"])),
                         "pass": not bad, "mismatches": bad})
        print(sym, "done", round(time.time() - t0), "s", flush=True)
    ok = all(r["pass"] for r in rows)
    cuts_all = {r["cut"] for r in rows}
    out = {"data": "TRAIN (real Alpaca SIP minutes), new symbols", "cuts_per_symbol": cfg["lab4.causality.cuts"],
           "seed": cfg["lab4.causality.seed"], "setups": ["B", "C"], "triggers": ["15m", "5m"],
           "checks": len(rows), "failed": sum(not r["pass"] for r in rows), "pass": ok,
           "by_part": pd.DataFrame(rows).groupby("trigger")["pass"].agg(["size", "sum"]).rename(
               columns={"size": "checks", "sum": "passed"}).to_dict("index"),
           "cuts_inside_a_5m_bar": sum(1 for c in cuts_all if (pd.Timestamp(c).minute % 5, pd.Timestamp(c).second) != (0, 0)),
           "distinct_cuts": len(cuts_all), "runtime_s": round(time.time() - t0), "rows": rows}
    (ROOT / "results" / "lab4_causality.json").write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if ok else "FAIL", len(rows), "checks,", out["failed"], "failed;", out["by_part"])


if __name__ == "__main__":
    main()
