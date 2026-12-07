"""Lab 3 causality check on real TRAIN data (plan section 8.1): 25 random cuts per symbol
(seed lab3 causality.seed + symbol index), Setups B and C, both directions. Detector output
only. Writes results/lab3_causality.json."""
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
from lab3 import config as l3config
from lab3.causality import check


def main() -> None:
    l3config.check_rules_hash()
    cfg = l3config.load()
    t0 = time.time()
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    rows = []
    for k, sym in enumerate(cfg["symbols"]):
        m = load_minutes(cfg, sym)
        rows += check(m, sess, cfg, sym, ["B", "C"], random_cuts(m, cfg["lab3.causality.cuts"], cfg["lab3.causality.seed"] + k))
        print(sym, "done", round(time.time() - t0), "s", flush=True)
    ok = all(r["pass"] for r in rows)
    out = {"data": "TRAIN (real Alpaca SIP minutes)", "cuts_per_symbol": cfg["lab3.causality.cuts"],
           "seed": cfg["lab3.causality.seed"], "setups": ["B", "C"], "checks": len(rows),
           "failed": sum(not r["pass"] for r in rows), "pass": ok, "runtime_s": round(time.time() - t0), "rows": rows}
    (ROOT / "results" / "lab3_causality.json").write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if ok else "FAIL", len(rows), "checks,", out["failed"], "failed")


if __name__ == "__main__":
    main()
