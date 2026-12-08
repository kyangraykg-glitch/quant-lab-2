"""Q62: cut the 1-minute data at 200 random 15m closes per symbol, rebuild every bar and ATR, rerun
S0 to S6 and the state walk; everything known at t must equal the full-data result. Writes
results/lab5_causality_check.json. Refuses on a rules-hash mismatch. Computes no outcome."""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import causality as ca  # noqa: E402
from lab5 import config as c5  # noqa: E402
from lab5 import data as d5  # noqa: E402

_S = {}


def _init(sym):
    cfg = c5.load()
    sess = d5.dev_sessions(cfg)
    m = d5.load_minutes(cfg, sym)
    b = d5.build_bars(cfg, m, sess)
    raw, tls = ca.full_run(cfg, b)
    _S.update(cfg=cfg, sess=sess, m=m, b=b, raw=raw, tls=tls)


def _one(t):
    s = _S
    return int(t), ca.check_one(s["cfg"], s["m"], s["sess"], s["b"], s["raw"], s["tls"], int(t))


def main() -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    p = cfg["stage1a.truncation_test"]
    out = {"t_per_symbol": p["t_per_symbol"], "seed": p["seed"], "symbols": {}}
    for k, sym in enumerate(cfg["instruments.primary"]):
        _init(sym)
        ts = ca.candidate_ts(cfg, _S["b"], p["t_per_symbol"], p["seed"] + k)
        with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1), initializer=_init,
                                 initargs=(sym,)) as ex:
            res = list(ex.map(_one, ts))
        fails = [{"t": t, "diff": d} for t, d in res if d]
        out["symbols"][sym] = {"checked": len(res), "failed": len(fails), "failures": fails[:20]}
        print(sym, "checked", len(res), "failed", len(fails), flush=True)
    path = c5.ROOT / "results" / "lab5_causality_check.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    return 1 if any(v["failed"] for v in out["symbols"].values()) else 0


if __name__ == "__main__":
    sys.exit(main())
