"""Causality check for Lab 3 (plan section 8.1): rerun on minutes truncated at a cut and require
every earlier state row, setup and signal to be identical."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab2.bars import build_all
from lab2.causality import _same as _same2, truncated_bars
from lab2.config import ns

from . import detector

def _same(a, b) -> bool:
    if pd.isna(a) is True and pd.isna(b) is True:
        return True
    return _same2(a, b)


SIGNAL_KEYS = ["setup", "pending_time", "signal_time", "entry_time", "entry_open", "trigger_level", "target",
               "invalidation", "stop", "stop_extreme", "atr15", "skip_reason", "trend_1h", "trend_4h",
               "touch_time", "line_touches", "gap_flag", "consolidation"]


def run_on(bars, p, d, sym):
    return detector.run(bars["15m"], bars["1h"], bars["4h"], p, d, sym)


def compare(full: dict, cut: dict, cut_ns: int) -> list[str]:
    bad = []
    fs = full["state"].loc[ns(full["state"].index) <= cut_ns]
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
    sigs = lambda r: [s for s in r["signals"] if pd.notna(s["entry_time"]) and ns([s["entry_time"]])[0] + tf15 <= cut_ns]
    a, b = sigs(full), sigs(cut)
    if len(a) != len(b):
        bad.append(f"signals {len(a)} vs {len(b)}")
    else:
        for s1, s2 in zip(a, b):
            for k in SIGNAL_KEYS:
                if not _same(s1[k], s2[k]):
                    bad.append(f"signal {s1['signal_time']} field {k}: {s1[k]} vs {s2[k]}")
                    break

    def st(r):
        out = []
        for x in r["setups"]:
            if x["start_ns"] > cut_ns:
                continue
            ended = pd.notna(x["end_time"]) and ns([x["end_time"]])[0] <= cut_ns
            out.append((x["start_ns"], round(float(x["level"]), 9), x["fate"] if ended else None))
        return out
    if st(full) != st(cut):
        bad.append(f"setups {len(st(full))} vs {len(st(cut))}")
    return bad


def check(minutes, sess, cfg, symbol, setups, cuts_ns, full_bars=None, directions=("long", "short")):
    full_bars = full_bars or build_all(minutes, sess, cfg)
    params = {s: detector.Params.from_cfg(cfg, s) for s in setups}
    fulls = {(s, d): run_on(full_bars, params[s], d, symbol) for s in setups for d in directions}
    out = []
    for c in cuts_ns:
        tb = truncated_bars(minutes, sess, cfg, int(c))
        for (s, d), fr in fulls.items():
            bad = compare(fr, run_on(tb, params[s], d, symbol), int(c))
            out.append({"symbol": symbol, "setup": s, "direction": d,
                        "cut": str(pd.Timestamp(int(c), tz="UTC").tz_convert(cfg["session.tz"])),
                        "pass": not bad, "mismatches": bad[:5]})
    return out
