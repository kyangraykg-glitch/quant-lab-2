"""Bars for Lab 3b: Lab 2's 1m/15m/1h/4h bars plus 5m bars, built the same way (anchored at the
session open, never spanning two sessions, usable only at or after `end`)."""
from __future__ import annotations

from lab2.bars import aggregate, build_all, closed_bars, rth_minutes, truncate_minutes


def build_all5(minutes_utc, sess, cfg) -> dict:
    b = build_all(minutes_utc, sess, cfg)
    b["5m"] = aggregate(b["1m"], sess, cfg["lab3b.trigger5m.tf_5m_min"], cfg["session.min_coverage_flag"])
    return b


def truncated_bars5(minutes_utc, sess, cfg, cut_ns: int) -> dict:
    """Minutes closed by the cut; every bar still forming at the cut (5m included) is dropped."""
    b = build_all5(truncate_minutes(minutes_utc, cut_ns), sess, cfg)
    return {k: (closed_bars(v, cut_ns) if k != "1m" else v) for k, v in b.items()}
