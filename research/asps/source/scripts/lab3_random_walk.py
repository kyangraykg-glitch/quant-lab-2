"""Lab 3 random-walk check, detector part (plan section 8.2, stage 2): synthetic minutes (Lab 2's
generator, volatility matched to each symbol's TRAIN minutes, fixed seed) through the B and C
detectors, counts only, plus a causality check (10 cuts). The excess-R part needs exits and the
matched benchmark (stage 3) and is NOT computed here. Writes results/lab3_random_walk_detector.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from lab2.bars import build_all
from lab2.calendar import sessions
from lab2.causality import random_cuts
from lab2.config import ROOT
from lab2.data import load_minutes
from lab2.randomwalk import simulate, vol_profile
from lab3 import config as l3config
from lab3 import detector
from lab3.causality import check


def main() -> None:
    l3config.check_rules_hash()
    cfg = l3config.load()
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    out = {"data": "SYNTHETIC random walk, not market data", "seed": cfg["random_walk.seed"], "symbols": {}}
    for k, sym in enumerate(cfg["symbols"]):
        prof, gap_sd = vol_profile(load_minutes(cfg, sym), sess)
        m = simulate(sess, prof, gap_sd, cfg["random_walk.start_price"], cfg["random_walk.substeps_per_minute"],
                     cfg["random_walk.seed"] + k)
        b = build_all(m, sess, cfg)
        counts = {}
        for s in ("B", "C"):
            for d in ("long", "short"):
                r = detector.run(b["15m"], b["1h"], b["4h"], detector.Params.from_cfg(cfg, s), d, f"RW_{sym}")
                sg = pd.DataFrame(r["signals"])
                counts[f"{s}_{d}"] = {"setups_pending": len(r["setups"]), "signals": len(sg),
                                      "tradable": int((sg["skip_reason"] == "").sum()) if len(sg) else 0}
        caus = check(m, sess, cfg, f"RW_{sym}", ["B", "C"], random_cuts(m, 10, cfg["lab3.causality.seed"] + 100 + k), b)
        out["symbols"][f"RW_{sym}"] = {"vol_matched_to": sym, "counts": counts, "causality_checks": len(caus),
                                       "causality_failed": sum(not r["pass"] for r in caus)}
        print(sym, json.dumps(counts), "causality failed:", out["symbols"][f"RW_{sym}"]["causality_failed"], flush=True)
    (ROOT / "results" / "lab3_random_walk_detector.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
