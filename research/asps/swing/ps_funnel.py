"""Outcome-blind recognition funnel for the INFEASIBLE Protocol S definition (counts of distinct corrections only;
no prices after any decision). Descriptive; changes nothing."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ps  # noqa: E402

sess, res = ps.sessions(), ps.reserved()
out = {}
for s in ps.SYMS:
    D = ps.build_daily(s, ps.load_minutes(s), sess)
    d = D.d
    high, low, close = d.high.to_numpy(), d.low.to_numpy(), d.close.to_numpy()
    atr, e9, e20, hh = ps.indicators(d)
    sh, sl = ps.fractals(high, low)
    n = len(d)
    hs = [h for h in np.nonzero(hh)[0]]
    f = dict(highs_20=0, ctx_structure=0, ctx_ema=0, depth=0, depth_and_intact=0, area=0, trigger_any=0, event=0)
    for k, h in enumerate(hs):
        nxt = hs[k + 1] if k + 1 < len(hs) else n
        if nxt - h < 2 or np.isnan(atr[h]):
            continue
        f["highs_20"] += 1
        ih, vh = ps.asof_swings(sh, high, h); il, vl = ps.asof_swings(sl, low, h)
        if not (len(vh) >= 2 and len(vl) >= 2 and vh[-1] > vh[-2] and vl[-1] > vl[-2]):
            continue
        f["ctx_structure"] += 1
        if np.isnan(e20[h]) or not e9[h] > e20[h]:
            continue
        f["ctx_ema"] += 1
        A, H, slh = atr[h], high[h], vl[-1]
        dep = intact = area = trig = False
        for t in range(h + ps.MIN_SESS_H_TO_T, nxt):
            seg = low[h + 1:t + 1]; li = h + 1 + int(np.argmin(seg)); L = low[li]
            if H - L >= ps.MIN_DEPTH_ATR * A:
                dep = True
                if L >= slh - ps.SWEEP_ATR * A:
                    intact = True
                    lv = [v for i, v in zip(ih, vh) if i >= h - ps.AREA_LOOKBACK and v < H] + [slh]
                    if any(abs(L - v) <= ps.AREA_TOL_ATR * A for v in lv):
                        area = True
                        if close[t] > high[t - 1] and t - li <= ps.TRIGGER_WINDOW:
                            trig = True
        f["depth"] += dep; f["depth_and_intact"] += intact; f["area"] += area; f["trigger_any"] += trig
    ev, _, _ = ps.scan(D, res)
    f["event"] = int(len(ev))
    out[s] = f
print(json.dumps(out, indent=1))
(Path(__file__).resolve().parent / "evidence/feasibility/funnel.json").write_text(json.dumps(out, indent=1))
