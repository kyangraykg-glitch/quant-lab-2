"""Lab 5 candidate rules (Q81 step 2), written from the fitting half only. Parameters live in
config/lab5_candidate_rules.yaml and are frozen with a hash before any held-out log is read.

Each candidate has the interface lab5/replay_agreement.evaluate expects: fit(), decide(), levels().
decide() reads only bars completed at the decision's clock, and from the owner's row only the clock
and the position state the owner had before deciding: never the owner's label, stop, target or entry."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml

from lab5 import replay_agreement as ra

SPEC = Path(__file__).resolve().parent.parent / "config" / "lab5_candidate_rules.yaml"
VISIBLE = ("episode", "checkpoint", "level", "clock", "state")      # the only row fields a rule may read


def load_spec(path: Path = SPEC) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def completed(ep: dict, tf: str, g: int) -> dict:
    """Bars of `tf` whose end is at or before clock g."""
    b = ep["bars"][tf]
    ge = np.array([ra.G(s, e) for s, e in zip(b["s"], b["e"])])
    n = int(np.searchsorted(ge, g, side="right"))
    return {k: np.asarray(v[:n]) for k, v in b.items()}


def pivots(ep: dict, g: int, spec: dict) -> list[float]:
    """Swing highs and lows of the structure timeframe in the lookback window, merged within the tolerance."""
    st = spec["structure"]
    b = completed(ep, st["timeframe"], g)
    k, n = st["pivot_bars"], len(b["h"])
    lo_i = max(k, n - st["lookback_bars"])
    out = []
    for i in range(lo_i, n - k):
        h, l = b["h"], b["l"]
        if h[i] == max(h[i - k:i + k + 1]):
            out.append(float(h[i]))
        if l[i] == min(l[i - k:i + k + 1]):
            out.append(float(l[i]))
    a = ra.atr15_at(ep, g)
    merged = []
    for p in sorted(out):
        if merged and np.isfinite(a) and p - merged[-1] <= st["merge_atr15"] * a:
            continue
        merged.append(p)
    return merged


def trend(ep: dict, g: int, spec: dict) -> int:
    t = spec["trend"]
    c = completed(ep, t["timeframe"], g)["c"]
    if len(c) <= t["lookback_bars"]:
        return 0
    return int(np.sign(c[-1] - c[-1 - t["lookback_bars"]]))


def plan(ep: dict, g: int, d: int, spec: dict, rr_floor: float | None = None) -> dict:
    pl = spec["plan"]
    c5 = completed(ep, "5m", g)["c"]
    entry = float(c5[-1])
    a = ra.atr15_at(ep, g)
    lv = pivots(ep, g, spec)
    adverse = [p for p in lv if (entry - p) * d > 0]
    if adverse:
        piv = max(adverse, key=lambda p: p * d)                    # nearest pivot on the adverse side
        stop = piv - d * pl["stop_beyond_pivot_atr15"] * a
    else:
        stop = entry - d * pl["stop_fallback_atr15"] * a
    ahead = [p for p in lv if (p - entry) * d > 0]
    risk = abs(entry - stop)
    if rr_floor is None:
        target = min(ahead, key=lambda p: p * d) if ahead else entry + d * pl["target_fallback_reward_risk"] * risk
    else:
        far = [p for p in ahead if abs(p - entry) >= rr_floor * risk]
        target = min(far, key=lambda p: p * d) if far else entry + d * rr_floor * risk
    return {"entry": entry, "stop": float(stop), "target": float(target)}


def at_level(ep: dict, g: int, spec: dict) -> bool:
    """The last completed 5m close lies within the merge tolerance of a 4h pivot level."""
    c = completed(ep, "5m", g)["c"]
    a = ra.atr15_at(ep, g)
    if not len(c) or not np.isfinite(a):
        return False
    return any(abs(float(c[-1]) - p) <= spec["structure"]["merge_atr15"] * a for p in pivots(ep, g, spec))


class Candidate:
    def __init__(self, name: str, spec: dict | None = None):
        self.name, self.spec = name, spec or load_spec()
        c = self.spec["candidates"][name]
        self.wait_until, self.wait_for_level = c["wait_until_minute"], c.get("wait_for_level", False)
        self.rr_floor = self.spec["plan"]["min_reward_risk"] if name.endswith("r") else None

    def fit(self, rows, logs, episodes):
        return None                       # no parameter is estimated: the spec is fixed before scoring

    def decide(self, model, row, ep):
        row = {k: row[k] for k in VISIBLE}
        if row["state"] != "flat":
            return {"label": self.spec["state"][row["state"]]}
        g = row["clock"]
        if self.wait_until is not None and g % ra.DAY < self.wait_until:
            return {"label": "wait"}
        d = trend(ep, g, self.spec)
        if d == 0:
            return {"label": "wait"}
        if self.wait_for_level and not at_level(ep, g, self.spec):
            return {"label": "wait"}
        return {"label": "enter_long" if d == 1 else "enter_short", **plan(ep, g, d, self.spec, self.rr_floor)}

    def levels(self, model, ep):
        """Levels visible at the episode start, when the owner drew most of theirs."""
        g = min(ra.G(s["n"], s["open"]) for s in ep["sessions"] if s["n"] == 1)
        return {"levels": pivots(ep, g, self.spec), "anchors": list(self.spec["anchors"])}


C1 = Candidate("C1")
C2 = Candidate("C2")
C1r = Candidate("C1r")
C2r = Candidate("C2r")
