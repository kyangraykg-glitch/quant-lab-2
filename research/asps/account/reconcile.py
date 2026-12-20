"""Reconciliation of ACCOUNT_RESULTS.md statements (no new data; re-runs the frozen simulator with capital logging)."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acct  # noqa: E402
import acct_eval as AE  # noqa: E402

orig = acct.capital
log = []


def cap(k, e):
    c = orig(k, e)
    log.append(c)
    return c


acct.capital = cap
out = {}
for name, T in AE.load_trades().items():
    last = "2025-12" if name == "HTC-A" else "2021-01"
    for v in ("U", "H"):
        caps, best = [], (0, None, None)
        for w in acct.windows("2016-01", last):
            log.clear()
            R = acct.simulate(T, w, v)
            caps.append(max(log) if log else 0)
            if R.end_equity > best[0]:
                best = (R.end_equity, str(w), sorted(set(log)))
        out[f"{name}_{v}"] = {"windows_with_capital_above_500": sum(c > 500 for c in caps),
                              "max_capital_any_window": max(caps), "best_window": best[1],
                              "best_end_equity": round(best[0], 2), "capital_levels_in_best_window": best[2]}
(Path(__file__).parent / "evidence/reconciliation.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
