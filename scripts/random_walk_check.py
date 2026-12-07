"""Random-walk check, detector part: synthetic minutes (vol matched to SPY and QQQ TRAIN by
minute of session, same NYSE sessions, fixed seed) through bars, detector and causality.

The excess-R part of plan section 7.2 needs exits and the matched benchmark (stage 4) and is
NOT computed here. Writes results/lab2_random_walk_detector.json (counts only)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from lab2 import detector
from lab2.bars import build_all
from lab2.calendar import sessions
from lab2.causality import check, random_cuts
from lab2.config import ROOT, Config
from lab2.data import load_minutes
from lab2.randomwalk import simulate, vol_profile


def main() -> None:
    cfg = Config.load()
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    variants = list(cfg["detector.entry_variants"])
    out = {"data": "SYNTHETIC random walk, not market data", "seed": cfg["random_walk.seed"], "symbols": {}}
    for k, sym in enumerate(cfg["symbols"]):
        prof, gap_sd = vol_profile(load_minutes(cfg, sym), sess)
        m = simulate(sess, prof, gap_sd, cfg["random_walk.start_price"], cfg["random_walk.substeps_per_minute"],
                     cfg["random_walk.seed"] + k)
        b = build_all(m, sess, cfg)
        counts = {}
        for v in variants:
            for d in ("long", "short"):
                r = detector.run(b["15m"], b["1h"], b["4h"], detector.Params.from_cfg(cfg, v), d, f"RW_{sym}")
                s = pd.DataFrame(r["signals"])
                counts[f"{v}_{d}"] = {"arms": len(r["arms"]), "signals": len(s),
                                      "tradable": int((s["skip_reason"] == "").sum()) if len(s) else 0,
                                      "q3_skips": len(r["q3_skips"])}
        caus = check(m, sess, cfg, f"RW_{sym}", variants, random_cuts(m, 10, cfg["causality.seed"] + 100 + k), b)
        out["symbols"][f"RW_{sym}"] = {"vol_matched_to": sym, "gap_sd": gap_sd, "counts": counts,
                                       "causality_checks": len(caus),
                                       "causality_failed": sum(not r["pass"] for r in caus)}
        print(sym, json.dumps(out["symbols"][f"RW_{sym}"]["counts"]), "causality failed:",
              out["symbols"][f"RW_{sym}"]["causality_failed"], flush=True)
    (ROOT / "results" / "lab2_random_walk_detector.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
