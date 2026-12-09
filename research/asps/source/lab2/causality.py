"""Causality check: rerun on minutes truncated at a cut time and require every earlier output
to be identical (LESSONS.md rule 3, plan section 7.1)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import detector
from .bars import build_all, closed_bars, truncate_minutes
from .config import ns

SIGNAL_KEYS = ["dip_time", "arm_time", "signal_time", "entry_time", "entry_open", "support", "target", "invalidation",
               "atr15", "stop", "depth", "depth_bucket", "trend_1h", "trend_4h", "skip_reason"]


def run_on(bars: dict, params, direction: str, symbol: str) -> dict:
    return detector.run(bars["15m"], bars["1h"], bars["4h"], params, direction, symbol)


def truncated_bars(minutes: pd.DataFrame, sess: pd.DataFrame, cfg, cut_ns: int) -> dict:
    b = build_all(truncate_minutes(minutes, cut_ns), sess, cfg)
    return {k: (closed_bars(v, cut_ns) if k != "1m" else v) for k, v in b.items()}


def _same(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        return (np.isnan(a) and np.isnan(b)) if (pd.isna(a) or pd.isna(b)) else a == b
    return a == b


def compare(full: dict, cut: dict, cut_ns: int) -> list[str]:
    """Return a list of mismatches (empty = pass)."""
    bad = []
    fs = full["state"]
    fs = fs.loc[ns(fs.index) <= cut_ns]
    cs = cut["state"]
    if len(fs) != len(cs):
        bad.append(f"state rows {len(fs)} vs {len(cs)}")
    else:
        for col in fs.columns:
            x, y = fs[col].to_numpy(), cs[col].to_numpy()
            eq = (x == y) | (pd.isna(x) & pd.isna(y)) if x.dtype.kind == "f" else (x == y)
            if not eq.all():
                bad.append(f"state.{col} differs at {fs.index[np.flatnonzero(~eq)[0]]}")
    tf15 = pd.Timedelta(minutes=15).value

    def sigs(r):
        return [s for s in r["signals"]
                if pd.notna(s["entry_time"]) and ns([s["entry_time"]])[0] + tf15 <= cut_ns]

    a, b = sigs(full), sigs(cut)
    if len(a) != len(b):
        bad.append(f"signals {len(a)} vs {len(b)}")
    else:
        for s1, s2 in zip(a, b):
            for k in SIGNAL_KEYS:
                if not _same(s1[k], s2[k]):
                    bad.append(f"signal {s1['signal_time']} field {k}: {s1[k]} vs {s2[k]}")
                    break
    def armed(x):
        return x["arm_ns"] if x["arm_ns"] is not None and x["arm_ns"] <= cut_ns else None

    arms_a = [(x["dip_ns"], armed(x)) for x in full["arms"] if x["dip_ns"] <= cut_ns]
    arms_b = [(x["dip_ns"], armed(x)) for x in cut["arms"]]
    if arms_a != arms_b:
        bad.append(f"arms {len(arms_a)} vs {len(arms_b)}")
    return bad


def check(minutes: pd.DataFrame, sess: pd.DataFrame, cfg, symbol: str, variants, cuts_ns, full_bars=None,
          directions=("long", "short")) -> list[dict]:
    full_bars = full_bars or build_all(minutes, sess, cfg)
    fulls = {(v, d): run_on(full_bars, detector.Params.from_cfg(cfg, v), d, symbol)
             for v in variants for d in directions}
    out = []
    for c in cuts_ns:
        tb = truncated_bars(minutes, sess, cfg, int(c))
        for (v, d), fr in fulls.items():
            cr = run_on(tb, detector.Params.from_cfg(cfg, v), d, symbol)
            bad = compare(fr, cr, int(c))
            out.append({"symbol": symbol, "variant": v, "direction": d,
                        "cut": str(pd.Timestamp(int(c), tz="UTC").tz_convert(cfg["session.tz"])),
                        "signals_before_cut": sum(1 for s in cr["signals"]), "pass": not bad, "mismatches": bad[:5]})
    return out


def random_cuts(minutes: pd.DataFrame, n: int, seed: int, skip_frac: float = 0.05) -> np.ndarray:
    """Random minute ends inside the data (not aligned to 15m), skipping the first part (warm-up)."""
    t = ns(minutes.index)
    rng = np.random.default_rng(seed)
    lo = int(len(t) * skip_frac)
    pick = np.sort(rng.choice(np.arange(lo, len(t)), size=n, replace=False))
    return t[pick] + pd.Timedelta(minutes=1).value + rng.integers(0, 60, size=n) * 10**9
