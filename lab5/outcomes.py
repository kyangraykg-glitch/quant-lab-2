"""Outcome functions (Stage 1B). Built and tested on synthetic bars only. On any other data they
refuse to run until the Stage 2 freeze exists (Lab 5's frozen spec with a matching hash, rules
section 10), so no real outcome can be computed before every test is fixed.

first_passage(): from an entry, which is hit first, the target or the protected level (stop), within
up to `max_sessions` sessions counting the entry session (Q65), on 1-minute bars:
- a bar that opens beyond the stop or the target (a gap, including the first bar of a new session)
  fills at that open, not at the level;
- if one bar touches both and their order cannot be known, the stop is taken first and the result is
  flagged ambiguous (conservative);
- the entry bar's own range counts;
- a position still open when the window ends is `unresolved`, never a win or a loss."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np

from .config import ROOT


class OutcomeRefused(RuntimeError):
    pass


def _frozen(cfg) -> bool:
    spec, h = ROOT / cfg["lock.frozen_spec"], ROOT / cfg["lock.frozen_hash"]
    if not spec.exists() or not h.exists():
        return False
    text = h.read_text(encoding="utf-8").split()
    return bool(text) and hashlib.sha256(spec.read_bytes()).hexdigest() == text[0]


def guard(cfg, data_kind: str) -> None:
    if data_kind == "synthetic":
        return
    if not _frozen(cfg):
        raise OutcomeRefused("Outcome functions run only on synthetic data before the Stage 2 freeze; refused.")


@dataclass
class Passage:
    status: str            # "target", "stop" or "unresolved"
    fill: float | None
    index: int | None      # minute index of the fill
    gap: bool
    ambiguous: bool


def first_passage(cfg, o, h, l, session, entry_idx: int, direction: int, stop: float | None, target: float | None,
                  max_sessions: int, data_kind: str) -> Passage:
    """o, h, l: 1-minute open, high, low arrays; session: an integer session number per minute.
    The position is entered at minute entry_idx (its open). direction +1 long, -1 short."""
    guard(cfg, data_kind)
    o, h, l, session = (np.asarray(x) for x in (o, h, l, session))
    last_session = session[entry_idx] + max_sessions - 1
    for j in range(entry_idx, len(o)):
        if session[j] > last_session:
            break
        stop_hit_open = stop is not None and (o[j] <= stop if direction == 1 else o[j] >= stop)
        tgt_hit_open = target is not None and (o[j] >= target if direction == 1 else o[j] <= target)
        if j > entry_idx and (stop_hit_open or tgt_hit_open):
            return Passage("stop" if stop_hit_open else "target", float(o[j]), j, True, False)
        s_t = stop is not None and (l[j] <= stop if direction == 1 else h[j] >= stop)
        t_t = target is not None and (h[j] >= target if direction == 1 else l[j] <= target)
        if s_t and t_t:
            return Passage("stop", float(stop), j, False, True)
        if s_t:
            return Passage("stop", float(stop), j, False, False)
        if t_t:
            return Passage("target", float(target), j, False, False)
    return Passage("unresolved", None, None, False, False)
