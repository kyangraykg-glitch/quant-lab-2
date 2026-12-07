"""Lab 4 random-walk check, detector part (plan section 9.5, stage 2): for each new symbol, synthetic
minutes (Lab 2's generator, volatility matched to that symbol's TRAIN minutes, started at its first
TRAIN adjusted price, over its own sessions, fixed seed) through both triggers' detectors; counts
only, plus a causality check (10 cuts) per trigger. The excess part needs exits and the benchmark
(stage 3) and is NOT computed here. Writes results/lab4_random_walk_detector.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from lab2.bars import rth_minutes
from lab2.calendar import sessions
from lab2.causality import random_cuts
from lab2.config import ROOT
from lab2.randomwalk import simulate, vol_profile
from lab3 import causality as cz3
from lab3 import detector as d3
from lab3b import causality as cz5
from lab3b import detector5m as d5
from lab3b.bars5 import build_all5
from lab4 import config as c4
from lab4.data import load_minutes


def main() -> None:
    c4.check_rules_hash()
    cfg = c4.load()
    sess_all = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    q = d5.Params5.from_cfg(cfg)
    out = {"data": "SYNTHETIC random walk, not market data", "seed": cfg["random_walk.seed"], "symbols": {}}
    for k, sym in enumerate(cfg["lab4.lab4.symbols_new"]):
        real = load_minutes(cfg, sym)
        rth = rth_minutes(real, sess_all)
        sess = sess_all.loc[rth["session"].iloc[0]:]
        prof, gap_sd = vol_profile(real, sess)
        start = float(rth["open"].iloc[0])
        m = simulate(sess, prof, gap_sd, start, cfg["random_walk.substeps_per_minute"], cfg["random_walk.seed"] + 50 + k)
        b = build_all5(m, sess, cfg)
        counts = {}
        for s in ("B", "C"):
            p = d3.Params.from_cfg(cfg, s)
            for d in ("long", "short"):
                for trig in ("15m", "5m"):
                    r = (d3.run(b["15m"], b["1h"], b["4h"], p, d, f"RW_{sym}") if trig == "15m"
                         else d5.run(b["5m"], b["15m"], b["1h"], b["4h"], p, q, d, f"RW_{sym}"))
                    sg = pd.DataFrame(r["signals"])
                    counts[f"{trig}_{s}_{d}"] = {"setups_pending": len(r["setups"]), "signals": len(sg),
                                                 "tradable": int((sg["skip_reason"] == "").sum()) if len(sg) else 0}
        cuts = random_cuts(m, 10, cfg["lab4.causality.seed"] + 100 + k)
        caus = cz3.check(m, sess, cfg, f"RW_{sym}", ["B", "C"], cuts, {kk: v for kk, v in b.items() if kk != "5m"}) \
            + cz5.check(m, sess, cfg, f"RW_{sym}", ["B", "C"], cuts, b)
        out["symbols"][f"RW_{sym}"] = {"vol_matched_to": sym, "start_price": round(start, 4), "sessions": len(sess),
                                       "counts": counts, "causality_checks": len(caus),
                                       "causality_failed": sum(not r["pass"] for r in caus)}
        print(sym, json.dumps(out["symbols"][f"RW_{sym}"]), flush=True)
    out["pass"] = all(v["causality_failed"] == 0 for v in out["symbols"].values())
    (ROOT / "results" / "lab4_random_walk_detector.json").write_text(json.dumps(out, indent=1))
    print("RANDOM-WALK DETECTOR CHECK", "PASS" if out["pass"] else "FAIL")


if __name__ == "__main__":
    main()
