"""Causality check on TEST data for the frozen spec only (E4, long): 25 cuts per symbol inside
the TEST period (seed causality.seed + symbol index), bars built on TRAIN warm-up plus TEST
minutes. Detector output only; no exit or outcome is computed. Writes
results/lab2_causality_test.json. Usage: python scripts/causality_check_test.py --unlock-test
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
import yaml

from lab2.calendar import sessions
from lab2.causality import check
from lab2.config import ROOT, Config, ns
from lab2.data import load_minutes_with_test


def main() -> None:
    cfg = Config.load()
    spec = yaml.safe_load((ROOT / cfg["test_lock.frozen_spec"]).read_text())["spec"]
    unlock = "--unlock-test" in sys.argv
    t0 = time.time()
    sess = sessions(cfg["periods.train_start"], cfg["periods.test_end"], cfg["session.calendar"], cfg["session.tz"])
    test0 = ns([pd.Timestamp(cfg["periods.test_start"]).tz_localize(cfg["session.tz"])])[0]
    rows = []
    for k, sym in enumerate(cfg["symbols"]):
        m = load_minutes_with_test(cfg, sym, unlock)
        t = ns(m.index)
        idx = np.flatnonzero(t >= test0)
        rng = np.random.default_rng(cfg["causality.seed"] + k)
        pick = np.sort(rng.choice(idx, size=cfg["causality.cuts"], replace=False))
        cuts = t[pick] + pd.Timedelta(minutes=1).value + rng.integers(0, 60, size=len(pick)) * 10**9
        rows += check(m, sess, cfg, sym, [spec["entry_variant"]], cuts, directions=(spec["direction"],))
        print(sym, "done", round(time.time() - t0), "s", flush=True)
    ok = all(r["pass"] for r in rows)
    out = {"data": "TEST (real Alpaca SIP minutes, TRAIN as warm-up), cuts inside TEST",
           "spec": spec["name"], "cuts_per_symbol": cfg["causality.cuts"], "seed": cfg["causality.seed"],
           "checks": len(rows), "failed": sum(not r["pass"] for r in rows), "pass": ok,
           "runtime_s": round(time.time() - t0), "rows": rows}
    (ROOT / "results" / "lab2_causality_test.json").write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if ok else "FAIL", len(rows), "checks,", out["failed"], "failed")


if __name__ == "__main__":
    main()
