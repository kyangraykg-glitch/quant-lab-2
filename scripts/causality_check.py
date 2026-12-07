"""Causality check on real TRAIN data: 25 random cuts (seed fixed), every entry variant, both
directions, both symbols. Writes results/lab2_causality.json. Must pass before any result counts."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab2.calendar import sessions
from lab2.causality import check, random_cuts
from lab2.config import ROOT, Config
from lab2.data import load_minutes


def main() -> None:
    cfg = Config.load()
    t0 = time.time()
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    variants = list(cfg["detector.entry_variants"])
    rows = []
    for k, sym in enumerate(cfg["symbols"]):
        m = load_minutes(cfg, sym)
        cuts = random_cuts(m, cfg["causality.cuts"], cfg["causality.seed"] + k)
        rows += check(m, sess, cfg, sym, variants, cuts)
        print(sym, "done", round(time.time() - t0), "s", flush=True)
    ok = all(r["pass"] for r in rows)
    out = {"data": "TRAIN (real Alpaca SIP minutes)", "cuts_per_symbol": cfg["causality.cuts"],
           "seed": cfg["causality.seed"], "variants": variants, "checks": len(rows),
           "failed": sum(not r["pass"] for r in rows), "pass": ok, "runtime_s": round(time.time() - t0),
           "rows": rows}
    (ROOT / "results" / "lab2_causality.json").write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if ok else "FAIL", len(rows), "checks,", out["failed"], "failed")


if __name__ == "__main__":
    main()
