"""Download TRAIN minutes for every symbol into the cache and print a data report.

Keys come from the environment and are never printed. TEST minutes are never requested.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from lab2.bars import build_all
from lab2.calendar import sessions
from lab2.config import ROOT, Config
from lab2.data import load_minutes


def main() -> None:
    cfg = Config.load()
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    report = {"period": [cfg["periods.train_start"], cfg["periods.train_end"]],
              "feed": cfg["alpaca.feed"], "adjustment": cfg["alpaca.adjustment"],
              "calendar_sessions": int(len(sess)), "early_closes": int(sess["early_close"].sum()), "symbols": {}}
    for sym in cfg["symbols"]:
        m = load_minutes(cfg, sym)
        b = build_all(m, sess, cfg)
        rth = b["1m"]
        exp_minutes = int(((sess["close"] - sess["open"]).dt.total_seconds() // 60).sum())
        r = {
            "minutes_all_hours": int(len(m)),
            "first_minute_utc": str(m.index.min()), "last_minute_utc": str(m.index.max()),
            "rth_minutes": int(len(rth)), "rth_minutes_expected": exp_minutes,
            "rth_minutes_missing": exp_minutes - int(len(rth)),
            "sessions_with_data": int(rth["session"].nunique()),
            "sessions_without_data": [str(d.date()) for d in sess.index.difference(pd.DatetimeIndex(rth["session"].unique()))],
        }
        for tf in ("15m", "1h", "4h"):
            x = b[tf]
            r[tf] = {"bars": int(len(x)), "short_bars": int(x["short_bar"].sum()),
                     "low_coverage_bars": int(x["low_coverage"].sum())}
        report["symbols"][sym] = r
        print(sym, json.dumps(r, indent=1))
    out = ROOT / "results" / "lab2_data_report.json"
    out.write_text(json.dumps(report, indent=1))
    print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
