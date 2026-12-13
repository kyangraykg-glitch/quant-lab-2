"""Revised continuation trigger (B1): a completed 5m close strictly above the controlling lower high of the
correction, i.e. the bearish protected reference of the audited SSS tracker (sss.structure.track, unchanged)
run on B1's 5m bars and B1's n = 2 5m fractal swings, from the impulse origin onward.

The bearish protected high is assigned only when a 5m close breaks a confirmed swing low (a close-confirmed
lower low), and it is the latest confirmed swing high of the leg that produced that break (between the broken
low and the breaking bar) not closed through since. It is replaced only by a newer close-confirmed lower low;
it is consumed (protection absent) when a close goes strictly above it, so a stale reference cannot re-arm.
Everything else (identification, lifecycle, invalidation, stop reference I = running correction low,
extension limit, masks, 1H/4H context) is b1v2.decide_b unchanged."""
from types import SimpleNamespace

import numpy as np

EXT_ATR = 0.5     # b1v2.EXT_ATR, inherited extension limit (from the reference)


def lows5(f):
    from lab5.structure.common import fractal_idx
    import pandas as pd
    _, lo = fractal_idx(pd.DataFrame({"high": f["H5"], "low": f["L5"]}), 2)
    return np.sort(lo)


def segment_tracker(f, lo5, s, e):
    """Audited tracker on 5m bars s..e (inclusive) with the fractal swings whose extreme lies in s..e."""
    from sss.structure import track
    end5 = f["end5"]
    sw = []
    for side, idx, px in ((1, f["hi5"], f["H5"]), (-1, lo5, f["L5"])):
        for v in idx[(idx >= s) & (idx <= e) & (idx + 2 < len(end5))]:
            sw.append(SimpleNamespace(id=int(v) * 2 + (side > 0), side=side, price=float(px[v]),
                                      ext_idx=int(v) - s, avail_ns=int(end5[v + 2]), ext_ns=int(end5[v])))
    tfb = SimpleNamespace(name="5m", C=f["C5"][s:e + 1], end=end5[s:e + 1])
    return track(tfb, sw), {x.id: x for x in sw}


def decide_b1(a, f, opps, sym, lo5):
    t15, A = a["t15"], a["A"]
    end5, C5, L5 = f["end5"], f["C5"], f["L5"]
    intents, crossings, ledger = [], [], []
    import b1v2 as B
    for o in opps:
        oid = f"B+1:{o['i0']}"
        o["p_bar"], o["p_bar_exact"] = B.p_bar_of(f, a, o["i0"], o["P0"])
        rec = {"instrument": sym, "opp": oid, "crossings": 0, "intents": 0, "end": o["end"]}
        stop_t = t15[o["end_j"]] if o["end_j"] is not None else np.iinfo(np.int64).max
        hi_t = t15[o["last_j"]]
        b0 = int(np.searchsorted(end5, t15[o["c0"]], "left"))
        s = int(np.searchsorted(f["start5"], f["start15"][o["o"]], "left"))
        e = min(int(np.searchsorted(end5, hi_t, "right")) - 1, len(end5) - 1)
        T5, sw = segment_tracker(f, lo5, s, e)
        inv = {}
        for tr in T5.transitions:
            if tr["kind"] == "protection_invalidated" and tr["d"] == -1:
                inv[tr["i"] + s] = tr["ref"]
        cl, ext_b = np.inf, None
        for b in range(o["p_bar"] + 1, len(end5)):
            tau = end5[b]
            if tau > hi_t or tau >= stop_t:
                break
            q = int(f["q5"][b])
            if L5[b] <= cl:
                cl, ext_b = L5[b], b
            lo1h = a["lo1h"][q]
            if L5[b] <= o["O_low"] or (np.isfinite(lo1h) and L5[b] <= lo1h):
                rec["end"] = "invalidated: impulse origin" if L5[b] <= o["O_low"] else "invalidated: 1h swing low"
                break
            if b < b0 or b not in inv:
                continue
            ref = sw[inv[b]]
            v = ref.ext_idx + s
            if not (v > o["p_bar"] and ref.price < o["P0"]):
                continue                     # not a lower high of this correction
            T = ref.price
            rec["crossings"] += 1
            qq = int(f["qq5"][b])
            row = {"instrument": sym, "opp": oid, "t": int(tau), "b": b, "q": q, "v": v, "T": float(T), "I": float(cl),
                   "ext_b": ext_b, "close": float(C5[b]), "atr": float(A[q])}
            why = None
            if not np.isfinite(A[q]):
                why = "atr unavailable"
            elif C5[b] - T > EXT_ATR * A[q]:
                why = "extended beyond the reference"
            elif qq >= len(t15) or not a["mask"][qq]:
                why = "reserved or out-of-period session"
            elif a["st1h"][q] != "bullish" or a["al1h"][q] == -1:
                why = "1h context not bullish"
            elif a["st4h"][q] == "bearish":
                why = "4h context bearish"
            row["blocked"] = why
            crossings.append(row)
            if why:
                continue
            rec["intents"] += 1
            intents.append({"instrument": sym, "opp": oid, "fam": "B", "setup": "B", "setup_note": "continuation",
                            "j": q, "jd": q, "T": float(T), "I": float(cl), "t": int(tau),
                            "session": a["session"][qq], "trigger_close": float(C5[b]), "atr": float(A[q]),
                            "arm_atr": float(A[q]), "last_bar": bool(a["last15"][qq]),
                            "P0": o["P0"], "b": b, "v": v, "ext_b": ext_b, "i0": o["i0"], "c0": o["c0"],
                            "O_low": o["O_low"], "n_candidates": 0})
        ledger.append(rec)
    return intents, crossings, ledger


def protected_high_at(f, lo5, o, a, b):
    """Diagnostic: the bearish protected high known after bar b - 1 for opportunity o (None if absent)."""
    t15 = a["t15"]
    s = int(np.searchsorted(f["start5"], f["start15"][o["o"]], "left"))
    T5, sw = segment_tracker(f, lo5, s, b - 1)
    p = T5.protection(-1, b - 1 - s)
    return None if p is None else {"price": p["price"], "v": sw[p["id"]].ext_idx + s}
