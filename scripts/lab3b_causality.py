"""Lab 3b causality check on real TRAIN data (plan section 9.2): 25 random cuts per symbol at
arbitrary minutes and seconds (seed lab3b causality.seed + symbol index), Setups B and C with
the 5m trigger, both directions. Detector output only. Writes results/lab3b_causality.json."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab2.calendar import sessions
from lab2.causality import random_cuts
from lab2.config import ROOT
from lab2.data import load_minutes
from lab3b import config as c3b
from lab3b.causality import check


def main() -> None:
    c3b.check_rules_hash()
    cfg = c3b.load()
    t0 = time.time()
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    rows = []
    for k, sym in enumerate(cfg["symbols"]):
        m = load_minutes(cfg, sym)
        rows += check(m, sess, cfg, sym, ["B", "C"], random_cuts(m, cfg["lab3b.causality.cuts"], cfg["lab3b.causality.seed"] + k))
        print(sym, "done", round(time.time() - t0), "s", flush=True)
    ok = all(r["pass"] for r in rows)
    out = {"data": "TRAIN (real Alpaca SIP minutes)", "cuts_per_symbol": cfg["lab3b.causality.cuts"],
           "seed": cfg["lab3b.causality.seed"], "setups": ["B", "C"], "trigger": "5m", "checks": len(rows),
           "failed": sum(not r["pass"] for r in rows), "pass": ok,
           "cuts_inside_a_5m_bar": None, "runtime_s": round(time.time() - t0), "rows": rows}
    cuts = {r["cut"] for r in rows}
    import pandas as pd
    out["cuts_inside_a_5m_bar"] = sum(1 for c in cuts if (pd.Timestamp(c).minute % 5, pd.Timestamp(c).second) != (0, 0))
    out["distinct_cuts"] = len(cuts)
    (ROOT / "results" / "lab3b_causality.json").write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if ok else "FAIL", len(rows), "checks,", out["failed"], "failed;",
          out["cuts_inside_a_5m_bar"], "of", len(cuts), "cuts fall inside a 5m bar")


if __name__ == "__main__":
    main()
