"""Location references (spec section 3): versioned zones built from the inherited sources and weights
(1H swing 1 / 30 sessions, 4H swing 2 / 60 sessions, prior day 1, prior week 2; merge adjacent prices
<= 0.25 ATR15), trendlines through the last two alternating 1H swings, and the barrier evidence
predicate (prior completed rejection from the approach side followed by opposing structural advancement).

Availability modes: 'strict' (confirmed before t: usable as a boundary broken at t) and 'inclusive'
(confirmed at or before t: usable as a stop, support or destination once published at t). The inherited
engine_v2 uses 'inclusive' everywhere; `inclusive` reproduces it for the reproduction tests."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np

from .types import Boundary, ge, gt, lt


def short_id(parts) -> str:
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:12]


@dataclass(frozen=True)
class Zone:
    id: str
    lo: float
    hi: float
    strength: float
    constituents: tuple      # reference ids
    kinds: tuple
    avail_ns: int            # latest constituent availability (the version's birth)
    first_avail_ns: int

    def normalized(self, d: int, significance: str = "") -> Boundary:
        a, b = d * self.lo, d * self.hi
        return Boundary(self.id, "zone", min(a, b), max(a, b), self.constituents, self.strength, significance)


class Inventory:
    """Zone inventory per 15m decision bar. Records version lineage (merge/split) without transferring
    interaction counts: evidence is always recomputed from prices against the frozen bounds."""

    def __init__(self, M, cfg):
        self.M = M
        z = cfg["zones"]
        self.src = z["sources"]
        self.merge = z["merge_atr15"]
        self.sig = z["significant_strength"]
        self.b15 = M.tf["15m"]
        self.lineage = []          # zone version log
        self._prev = {}            # constituent -> version id at the previous evaluated bar
        self._seen = set()
        self._cache = {}
        lv = []
        for tf, key in (("1h", "swing_1h"), ("4h", "swing_4h")):
            for s in M.swings[tf]:
                born = int(np.searchsorted(self.b15.end, s.avail_ns, "left"))
                if born >= len(self.b15.end):
                    continue
                bs = int(self.b15.session[born])
                lv.append((s, self.src[key]["weight"], bs, bs + self.src[key]["live_sessions"], key))
        self.swing_levels = lv
        sess_open = M.m1["sess_open"]
        self.day_levels = {}
        for r in M.levels:
            si = int(np.searchsorted(sess_open, r.avail_ns, "left"))
            self.day_levels.setdefault(si, []).append((r, self.src[r.kind]["weight"], r.kind))

    def levels(self, j: int, mode: str):
        t = int(self.b15.end[j])
        sj = int(self.b15.session[j])
        out = []
        for s, w, bs, die, key in self.swing_levels:
            ok = s.avail_ns < t if mode == "strict" else s.avail_ns <= t
            if ok and bs <= sj < die:
                out.append((s, w, key))
        for r, w, key in self.day_levels.get(sj, []):
            if r.avail_ns <= t:
                out.append((r, w, key))
        return out

    def zones(self, j: int, mode: str = "inclusive") -> list[Zone]:
        key = (j, mode)
        if key in self._cache:
            return self._cache[key]
        a = self.b15.A[j]
        lv = self.levels(j, mode)
        if not np.isfinite(a) or not lv:
            self._cache[key] = []
            return []
        lv.sort(key=lambda x: (x[0].price, x[0].id))
        groups, cur = [], [lv[0]]
        for x in lv[1:]:
            if x[0].price - cur[-1][0].price > self.merge * a:
                groups.append(cur)
                cur = [x]
            else:
                cur.append(x)
        groups.append(cur)
        out = []
        for g in groups:
            ids = tuple(sorted(x[0].id for x in g))
            out.append(Zone("Z" + short_id(ids), min(x[0].price for x in g), max(x[0].price for x in g),
                            float(sum(x[1] for x in g)), ids, tuple(sorted({x[2] for x in g})),
                            max(x[0].avail_ns for x in g), min(x[0].avail_ns for x in g)))
        if mode == "inclusive":
            self._log(j, out)
        self._cache[key] = out
        return out

    def _log(self, j, zones):
        cur = {}
        for z in zones:
            for c in z.constituents:
                cur[c] = z.id
            if z.id not in self._seen:
                parents = sorted({self._prev[c] for c in z.constituents if c in self._prev and self._prev[c] != z.id})
                self.lineage.append({"j": j, "t": int(self.b15.end[j]), "zone": z.id, "lo": z.lo, "hi": z.hi,
                                     "strength": z.strength, "constituents": list(z.constituents),
                                     "parents": parents,
                                     "event": "merge" if len(parents) > 1 else ("split_or_update" if parents else "new")})
                self._seen.add(z.id)
        self._prev = cur

    def display(self, j, close):
        """Six nearest per side (display only; the full inventory is used for economics)."""
        zs = self.zones(j)
        mid = [(z.lo + z.hi) / 2 for z in zs]
        above = [z for z, m in zip(zs, mid) if m > close][:6]
        below = [z for z, m in zip(zs, mid) if m <= close][-6:]
        return below + above


# ------------------------------------------------------------------ trendlines
def _alternated(swings_sorted):
    """Inherited alternation (engine_v2._trendlines): consecutive same-type swings keep the more extreme."""
    keep = []
    for s in swings_sorted:
        if keep and keep[-1].side == s.side:
            j = keep[-1]
            if (s.price > j.price) if s.side == 1 else (s.price < j.price):
                keep[-1] = s
        else:
            keep.append(s)
    return keep


def trendline(M, cfg, j: int, d: int, mode: str = "strict"):
    """The eligible 1H trendline for direction d at 15m bar j, in normalized space: a falling line through the
    last two alternating normalized 1H highs (raw highs for longs, raw lows for shorts). Returns
    (Boundary, value_at_j) or (None, reason)."""
    p = cfg["trendline"]
    b15, b1 = M.tf["15m"], M.tf["1h"]
    t = int(b15.end[j])
    sw = [s for s in M.swings["1h"] if (s.avail_ns < t if mode == "strict" else s.avail_ns <= t)]
    sw.sort(key=lambda s: (s.avail_ns, s.ext_idx))
    keep = _alternated(sw)
    hs = [s for s in keep if s.side == d][-2:]
    if len(hs) < 2:
        return None, "fewer_than_two_alternating_swings"
    a, z = hs
    pa, pz = d * a.price, d * z.price
    if z.ext_idx - a.ext_idx < p["min_spacing_1h_bars"]:
        return None, "spacing"
    if not pz < pa:
        return None, "not_falling"
    k1 = int(np.searchsorted(b1.end, t, "left"))
    if k1 - z.ext_idx > p["max_projection_1h_bars"]:
        return None, "projection"
    slope = (pz - pa) / (z.ext_idx - a.ext_idx)
    v = pz + slope * (k1 - z.ext_idx)
    if not abs(v - pz) >= p["min_distance_atr15"] * b15.A[j]:
        return None, "distance"
    bid = "T" + short_id((a.id, z.id))
    return Boundary(bid, "trendline", v, v, (a.id, z.id), 0.0, "trendline", (z.ext_idx, pz, slope)), v


def k1_of(M, j):
    return int(np.searchsorted(M.tf["1h"].end, int(M.tf["15m"].end[j]), "left"))


# ------------------------------------------------------------------ evidence
class Structure15:
    """Per direction: the latest preknown (strictly earlier) confirmed 15m supporting swing price at each bar,
    normalized; used for 'opposing structural advancement' and local structural breaks."""

    def __init__(self, M):
        self.M = M
        b = M.tf["15m"]
        n = len(b.C)
        self.sup = {}
        self.res = {}
        for d in (1, -1):
            lows = sorted([s for s in M.swings["15m"] if s.side == -d], key=lambda s: (s.avail_ns, s.ext_idx))
            highs = sorted([s for s in M.swings["15m"] if s.side == d], key=lambda s: (s.avail_ns, s.ext_idx))
            self.sup[d] = self._latest(lows, b.end, d, n)
            self.res[d] = self._latest(highs, b.end, d, n)

    @staticmethod
    def _latest(lst, end, d, n):
        px = np.full(n, np.nan)
        ref = [None] * n
        p = 0
        cur = None
        for i in range(n):
            while p < len(lst) and lst[p].avail_ns < end[i]:
                cur = lst[p]
                p += 1
            if cur is not None:
                px[i] = d * cur.price
                ref[i] = cur
        return px, ref


def rejection_then_advance(M, S15, d, lo, since_j, upto_j):
    """Memoized wrapper (performance only; identical results). The scan is a pure function of (M, S15, d, lo,
    since_j, upto_j) and proceeds bar by bar, so the state reached at a previous upto_j is resumed instead of
    rescanned. A call with an earlier upto_j than the cached scan falls back to the full scan."""
    cache = S15.__dict__.setdefault("_rta_cache", {})
    key = (id(M), d, float(lo), int(since_j))
    st = cache.get(key)
    if st is None or upto_j < st["upto"]:
        if st is not None:
            return _rejection_then_advance_scan(M, S15, d, lo, since_j, upto_j)
        st = {"next_k": max(since_j, 1), "upto": max(since_j, 1) - 1, "rej": None, "done": None}
        cache[key] = st
    if st["done"] is not None:
        if st["done"]["advance_j"] <= upto_j:
            return True, dict(st["done"])
        return _rejection_then_advance_scan(M, S15, d, lo, since_j, upto_j)
    b = M.tf["15m"]
    H, C = d * (b.H if d == 1 else b.L), d * b.C
    sup = S15.sup[d][0]
    rej = st["rej"]
    for k in range(st["next_k"], upto_j + 1):
        if rej is None:
            if lt(C[k - 1], lo) and ge(H[k], lo) and lt(C[k], lo):
                rej = k
        elif np.isfinite(sup[k]) and lt(C[k], sup[k]):
            st.update(rej=rej, done={"rejection_j": rej, "advance_j": k}, next_k=k + 1, upto=upto_j)
            return True, {"rejection_j": rej, "advance_j": k}
    st.update(rej=rej, next_k=max(st["next_k"], upto_j + 1), upto=max(st["upto"], upto_j))
    return False, {"rejection_j": rej}


def _rejection_then_advance_scan(M, S15, d, lo, since_j, upto_j):
    """Barrier [lo, ...] ahead in normalized space. True if, between since_j and upto_j (inclusive), a bar
    touched it from the approach side (previous close below lo, high >= lo) and closed back below lo, and a
    later bar closed strictly below the preknown 15m supporting swing (opposing structural advancement).
    Returns (bool, detail)."""
    b = M.tf["15m"]
    H, C = d * (b.H if d == 1 else b.L), d * b.C
    sup = S15.sup[d][0]
    rej = None
    for k in range(max(since_j, 1), upto_j + 1):
        if rej is None:
            if lt(C[k - 1], lo) and ge(H[k], lo) and lt(C[k], lo):
                rej = k
        elif np.isfinite(sup[k]) and lt(C[k], sup[k]):
            return True, {"rejection_j": rej, "advance_j": k}
    return False, {"rejection_j": rej}
