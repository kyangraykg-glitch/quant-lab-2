"""Render the detector-check charts and the descriptive detector counts.

Counts are RAW signals (no one-trade-at-a-time filter yet; that needs exits, stage 4). No
performance number is computed here."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from lab2 import detector
from lab2.bars import build_all
from lab2.calendar import sessions
from lab2.charts import render
from lab2.config import ROOT, Config
from lab2.data import load_minutes


def main() -> None:
    cfg = Config.load()
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    bars = {s: build_all(load_minutes(cfg, s), sess, cfg) for s in cfg["symbols"]}
    rows, q3rows, runs = [], [], {}
    for v in cfg["detector.entry_variants"]:
        p = detector.Params.from_cfg(cfg, v)
        for sym, b in bars.items():
            for d in ("long", "short"):
                r = detector.run(b["15m"], b["1h"], b["4h"], p, d, sym)
                runs[(v, sym, d)] = r
                s = pd.DataFrame(r["signals"])
                cancels = pd.Series([a["cancel_reason"] for a in r["arms"]], dtype=object).value_counts()
                rows.append({"variant": v, "symbol": sym, "direction": d, "arms": len(r["arms"]),
                             "raw_signals": len(s),
                             "tradable_signals": int((s["skip_reason"] == "").sum()) if len(s) else 0,
                             "skip_open_beyond_stop": int((s["skip_reason"] == "open_beyond_stop").sum()) if len(s) else 0,
                             "skip_open_beyond_target": int((s["skip_reason"] == "open_beyond_target").sum()) if len(s) else 0,
                             "q3_skips_no_target": len(r["q3_skips"]),
                             **{f"cancel_{k}": int(cancels.get(k, 0)) for k in ("hl_break", "trend_lost", "levels_changed", "expired")}})
                q3rows += [{"variant": v, **x} for x in r["q3_skips"]]
    out_dir = ROOT / "results"
    counts = pd.DataFrame(rows)
    counts.to_csv(out_dir / "lab2_detector_counts.csv", index=False)
    pd.DataFrame(q3rows).to_csv(out_dir / "lab2_q3_skips.csv", index=False)
    print(counts.to_string(index=False))

    v = cfg["detector_check.variant"]
    pool = [(sym, d, s) for (vv, sym, d), r in runs.items() if vv == v for s in r["signals"] if s["skip_reason"] == ""]
    rng = np.random.default_rng(cfg["detector_check.seed"])
    pick = sorted(rng.choice(len(pool), size=cfg["detector_check.charts"], replace=False),
                  key=lambda i: pool[i][2]["signal_time"])
    cdir = out_dir / "detector_check"
    cdir.mkdir(exist_ok=True)
    index = []
    for n, i in enumerate(pick, 1):
        sym, d, s = pool[i]
        r = runs[(v, sym, d)]
        b = bars[sym]
        name = f"{n:02d}_{sym}_{d}_{s['signal_time']:%Y%m%d_%H%M}.png"
        render(s, b["15m"], b["1h"], b["4h"], r["pivots_1h"], r["pivots_4h"], r["sign"], cdir / name,
               cfg["detector_check.hours_1h_before"], cfg["detector_check.bars_15m_before"], cfg["detector_check.dpi"])
        index.append({"chart": name, **{k: (str(x) if isinstance(x, pd.Timestamp) else x) for k, x in s.items()
                                        if k in ("symbol", "direction", "arm_time", "signal_time", "entry_time",
                                                 "support", "target", "invalidation", "stop", "entry_open",
                                                 "atr15", "depth_bucket", "target_r_at_open")}})
    pd.DataFrame(index).to_csv(cdir / "index.csv", index=False)
    print(f"{len(pool)} tradable {v} signals in the pool; rendered {len(index)} charts to {cdir.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
