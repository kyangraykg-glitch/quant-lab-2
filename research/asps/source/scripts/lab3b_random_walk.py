"""Lab 3b random-walk check, detector part (plan section 9.3, stage 2): synthetic minutes (Lab 2's
generator, volatility matched to each symbol's TRAIN minutes, fixed seed) through the 5m-trigger
detectors, counts only, plus a causality check (10 cuts). The excess part needs exits and the
benchmark (stage 3) and is NOT computed here. Writes results/lab3b_random_walk_detector.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from lab2.calendar import sessions
from lab2.causality import random_cuts
from lab2.config import ROOT
from lab2.data import load_minutes
from lab2.randomwalk import simulate, vol_profile
from lab3 import detector as d3
from lab3b import config as c3b
from lab3b import detector5m as d5
from lab3b.bars5 import build_all5
from lab3b.causality import check


def main() -> None:
    c3b.check_rules_hash()
    cfg = c3b.load()
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    q = d5.Params5.from_cfg(cfg)
    out = {"data": "SYNTHETIC random walk, not market data", "seed": cfg["random_walk.seed"], "symbols": {}}
    for k, sym in enumerate(cfg["symbols"]):
        prof, gap_sd = vol_profile(load_minutes(cfg, sym), sess)
        m = simulate(sess, prof, gap_sd, cfg["random_walk.start_price"], cfg["random_walk.substeps_per_minute"],
                     cfg["random_walk.seed"] + k)
        b = build_all5(m, sess, cfg)
        counts = {}
        for s in ("B", "C"):
            for d in ("long", "short"):
                r = d5.run(b["5m"], b["15m"], b["1h"], b["4h"], d3.Params.from_cfg(cfg, s), q, d, f"RW_{sym}")
                sg = pd.DataFrame(r["signals"])
                counts[f"{s}_{d}"] = {"setups_pending": len(r["setups"]), "signals": len(sg),
                                      "tradable": int((sg["skip_reason"] == "").sum()) if len(sg) else 0,
                                      "trigger_15m_without_5m": r["notes"]["trigger_15m_without_5m"]}
        caus = check(m, sess, cfg, f"RW_{sym}", ["B", "C"], random_cuts(m, 10, cfg["lab3b.causality.seed"] + 100 + k), b)
        out["symbols"][f"RW_{sym}"] = {"vol_matched_to": sym, "counts": counts, "causality_checks": len(caus),
                                       "causality_failed": sum(not r["pass"] for r in caus)}
        print(sym, json.dumps(counts), "causality failed:", out["symbols"][f"RW_{sym}"]["causality_failed"], flush=True)
    (ROOT / "results" / "lab3b_random_walk_detector.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
