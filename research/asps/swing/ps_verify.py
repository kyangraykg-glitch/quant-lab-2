"""Data-level pre-freeze checks for Protocol S on development data, outcome-blind: daily-bar construction and
prefix invariance of recognition on real data. Prints pass/fail only (no counts, no prices after any event)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ps  # noqa: E402

sess = ps.sessions()
res = ps.reserved()
out = {}
for s in ps.SYMS:
    D = ps.build_daily(s, ps.load_minutes(s), sess)
    d = D.d
    out[f"{s}_bars_valid"] = bool((d.high >= d[["open", "close"]].max(axis=1)).all() and (d.low <= d[["open", "close"]].min(axis=1)).all()
                                  and len(d) == len(sess) and (D.slast >= D.sfirst).all())
    ev, st, _ = ps.scan(D, res)
    ok = True
    for cut in (400, 800, 1100, 1400):
        P = ps.Daily(s, d.iloc[:cut], D.mt, D.mo, D.mh, D.ml, D.sfirst[:cut], D.slast[:cut])
        e2, s2, _ = ps.scan(P, res)
        k = ["i", "h", "L", "area"]
        ok &= ev[ev.i < cut][k].astype(float).values.tolist() == e2[k].astype(float).values.tolist()
        ok &= st.iloc[:cut][["ctx", "pullback", "event", "post_event"]].reset_index(drop=True).equals(s2[["ctx", "pullback", "event", "post_event"]])
    out[f"{s}_prefix_invariance"] = bool(ok)
    out[f"{s}_no_reserved_events"] = bool(not ev.session.isin(res).any()) if len(ev) else True
    out[f"{s}_one_event_per_correction"] = bool(not ev.h.duplicated().any()) if len(ev) else True
print(json.dumps(out, indent=1))
sys.exit(0 if all(out.values()) else 1)
