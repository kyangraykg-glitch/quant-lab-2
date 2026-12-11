"""Typed state objects (spec section 7). Prices inside the engine are direction-normalized: for a short
(d = -1) every price is multiplied by -1, so OHLC becomes (-O, -L, -H, -C) and one code path serves both
directions. Raw prices are restored only in ledgers (`raw = d * normalized`)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

TICK = 0.01
EPS = 1e-9


def ticks(x: float) -> float:
    return x / TICK


def gt(a: float, b: float) -> bool:
    """Strict, tick-exact comparison: equality is not a break."""
    return ticks(a) > ticks(b) + EPS


def lt(a: float, b: float) -> bool:
    return ticks(a) < ticks(b) - EPS


def ge(a: float, b: float) -> bool:
    return not lt(a, b)


def le(a: float, b: float) -> bool:
    return not gt(a, b)


def floor_tick(x: float) -> float:
    import math
    return round(math.floor(x / TICK + EPS) * TICK, 10)


def ceil_tick(x: float) -> float:
    import math
    return round(math.ceil(x / TICK - EPS) * TICK, 10)


@dataclass(frozen=True)
class MarketSnapshot:
    """What is known at one completed 15m decision time t (ns, UTC)."""
    instrument: str
    j: int
    t: int
    session: str
    atr15: Optional[float]
    data_ok: bool
    reason: Optional[str] = None


@dataclass(frozen=True)
class StructuralReference:
    """A swing or level. side: +1 raw high, -1 raw low. Times kept separately (spec section 2):
    extreme (ext_ns), confirmation/availability (avail_ns); role assignment is logged separately."""
    id: str
    kind: str                 # swing_15m, swing_5m, swing_1h, swing_4h, PD, PW
    tf: str
    side: int
    price: float
    ext_idx: int
    ext_ns: int
    conf_idx: int
    avail_ns: int


@dataclass(frozen=True)
class Boundary:
    """A frozen boundary version in normalized space: zone [lo, hi] or a trendline (moving)."""
    id: str
    kind: str                 # zone | protected | trendline
    lo: float
    hi: float
    constituents: tuple = ()
    strength: float = 0.0
    significance: str = ""
    line: Optional[tuple] = None   # (x0_1h_idx, y0, slope) for trendlines, normalized

    def edges(self, k1: int) -> tuple[float, float]:
        if self.line is None:
            return self.lo, self.hi
        x0, y0, s = self.line
        v = y0 + s * (k1 - x0)
        return v, v


@dataclass(frozen=True)
class Evidence:
    id: str
    kind: str
    j: int
    t: int
    refs: tuple = ()


@dataclass(frozen=True)
class BehaviorEvent:
    id: str
    kind: str                 # crossing, failed_crossing, touch, reclaim, rejection, acceptance, expansion, ...
    d: int
    j: int
    avail_ns: int
    ref_version: str
    detail: tuple = ()


@dataclass
class Opportunity:
    lineage: str
    instrument: str
    d: int
    pathway: str              # breakout | retest | continuation | reversal (annotation)
    origin_event: str
    origin_j: int
    boundary: Optional[Boundary] = None
    state: str = "active"     # active | failed | ended | consumed
    end_reason: Optional[str] = None
    aliases: list = field(default_factory=list)
    info: dict = field(default_factory=dict)


@dataclass(frozen=True)
class TradePlan:
    lineage: str
    pathway: str
    horizon: str
    anchor: float             # normalized decision close
    stop: float
    stop_ref: str
    target: float
    target_ref: str
    target_kind: str          # barrier | projection
    cap: float
    cap_policy: str
    emax: float
    worst_risk_D: float
    worst_net_rr: float
    thesis_invalidation: str
    fingerprint: tuple


@dataclass(frozen=True)
class EntryDecision:
    instrument: str
    d: int
    j: int
    t: int
    lineage: str
    pathway: str
    action: str               # enter | wait | abandon | block | observe
    branch: str               # applicable branch of section 3.2
    reason: str
    plan: Optional[TradePlan] = None


@dataclass
class PositionState:
    instrument: str
    d: int
    lineage: str
    horizon: str
    plan: TradePlan
    fill_ns: int
    fill: float               # normalized entry price incl. slippage (E)
    qty: float
    actual_risk_A: float
    exit_ns: Optional[int] = None
    exit: Optional[float] = None
    exit_reason: Optional[str] = None
