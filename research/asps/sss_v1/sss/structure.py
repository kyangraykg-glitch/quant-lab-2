"""Directional, timeframe-specific protected structure (spec section 2).

Per completed bar of one timeframe, in this order:
1. Invalidation of each existing protected reference: a completed close strictly through it (a wick breach is
   not a closing invalidation). Protection becomes absent until a valid new assignment.
2. Breaks: a completed close strictly beyond the latest preknown confirmed swing of direction d (confirmed
   strictly before this bar's close, so a swing can never be broken by its own confirming candle). Each
   boundary swing is broken at most once. A break is a BOS when the previous break was in the same
   direction, otherwise a CHoCH (local transition).
3. Replacement on a break: the latest (by extreme time, then stable id) confirmed opposite swing that is
   (a) confirmed by this close, (b) has its extreme after the broken swing's extreme and before the breakout
   bar (the advancing leg), and (c) has not been closed through on this timeframe since its extreme.
   If none exists the existing intact protection is retained. Status is 'established' when the previous
   break was in the same direction, else 'emerging' (a transition).
Prevailing control of direction d is the existence of intact protection of d; a local transition does not
by itself remove the other side's protection. Prices here are raw; direction normalization is internal."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .types import lt, gt


@dataclass
class Tracker:
    tf: str
    n: int
    prot_id: dict = field(default_factory=dict)       # d -> list per bar (None or id)
    prot_px: dict = field(default_factory=dict)       # d -> np.ndarray raw price (nan if none)
    prot_status: dict = field(default_factory=dict)   # d -> list per bar
    prot_ext: dict = field(default_factory=dict)      # d -> np.ndarray ext ns
    last_break: np.ndarray = None                      # +1/-1/0 per bar
    transitions: list = field(default_factory=list)

    def protection(self, d, i):
        if i < 0:
            return None
        pid = self.prot_id[d][i]
        if pid is None:
            return None
        return {"id": pid, "price": float(self.prot_px[d][i]), "status": self.prot_status[d][i],
                "ext_ns": int(self.prot_ext[d][i])}


def track(tfb, swings) -> Tracker:
    n = len(tfb.C)
    T = Tracker(tfb.tf if hasattr(tfb, "tf") else tfb.name, n)
    T.tf = tfb.name
    for d in (1, -1):
        T.prot_id[d] = [None] * n
        T.prot_px[d] = np.full(n, np.nan)
        T.prot_status[d] = [None] * n
        T.prot_ext[d] = np.full(n, -1, dtype=np.int64)
    T.last_break = np.zeros(n, int)
    by_side = {d: [s for s in swings if s.side == d] for d in (1, -1)}
    for d in (1, -1):
        by_side[d].sort(key=lambda s: (s.avail_ns, s.ext_idx, s.id))
    ptr = {1: 0, -1: 0}
    latest = {1: None, -1: None}
    broken = set()
    prot = {1: None, -1: None}
    status = {1: None, -1: None}
    lastb = 0
    C, end = tfb.C, tfb.end
    for i in range(n):
        t = int(end[i])
        # 1. invalidation (before any replacement)
        for d in (1, -1):
            p = prot[d]
            if p is not None and lt(d * C[i], d * p.price):
                T.transitions.append({"tf": T.tf, "i": i, "t": t, "d": d, "kind": "protection_invalidated",
                                      "ref": p.id, "price": p.price})
                prot[d], status[d] = None, None
        # boundaries available strictly before this close
        for d in (1, -1):
            L = by_side[d]
            while ptr[d] < len(L) and L[ptr[d]].avail_ns < t:
                latest[d] = L[ptr[d]]
                ptr[d] += 1
        # 2. breaks, 3. replacement
        for d in (1, -1):
            b = latest[d]
            if b is None or b.id in broken or not gt(d * C[i], d * b.price):
                continue
            broken.add(b.id)
            kind = "BOS" if lastb == d else "CHoCH"
            cand = [s for s in swings if s.side == -d and s.avail_ns <= t and b.ext_idx < s.ext_idx < i
                    and not any(lt(d * C[k], d * s.price) for k in range(s.ext_idx + 1, i + 1))]
            cand.sort(key=lambda s: (s.ext_idx, s.id))
            rep = cand[-1] if cand else None
            T.transitions.append({"tf": T.tf, "i": i, "t": t, "d": d, "kind": kind, "broken": b.id,
                                  "broken_price": b.price, "replacement": rep.id if rep else None,
                                  "retained": None if rep else (prot[d].id if prot[d] else None),
                                  "eligible": [s.id for s in cand]})
            if rep is not None:
                prot[d] = rep
                status[d] = "established" if lastb == d else "emerging"
                T.transitions.append({"tf": T.tf, "i": i, "t": t, "d": d, "kind": "protection_assigned",
                                      "ref": rep.id, "price": rep.price, "status": status[d]})
            lastb = d
        T.last_break[i] = lastb
        for d in (1, -1):
            p = prot[d]
            if p is not None:
                T.prot_id[d][i], T.prot_px[d][i] = p.id, p.price
                T.prot_status[d][i], T.prot_ext[d][i] = status[d], p.ext_ns
    return T


def at_time(tfb, t) -> int:
    """Index of the last bar of this timeframe completed at or before t (-1 if none)."""
    return int(np.searchsorted(tfb.end, t, "right")) - 1
