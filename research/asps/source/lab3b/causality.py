"""Causality check for Lab 3b (plan section 9.2): rerun on minutes truncated at a cut (any
minute, so cuts fall inside 5m and 15m bars) and require every earlier 5m bar, atr5, armed level,
15m state row, setup and signal to be identical, and no partial 5m bar in the truncated run.

Not compared: the Q12 shadow tags (entry15_time, minutes_earlier_vs_15m, entry15_minus_entry5_r,
timing_vs_15m). They are descriptive, look forward by design (where would the 15m rule have
entered?) and never feed a decision."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab2.bars import build_all  # noqa: F401  (kept for symmetry with lab3.causality)
from lab2.config import ns
from lab3 import detector as d3
from lab3.causality import _same

from . import detector5m
from .bars5 import build_all5, truncated_bars5

SIGNAL_KEYS = ["setup", "pending_time", "signal_time", "entry_time", "entry_open", "trigger_level", "target",
               "invalidation", "stop", "stop_extreme", "atr15", "atr5", "skip_reason", "trend_1h", "trend_4h",
               "touch_time", "line_touches", "gap_flag", "consolidation", "shared_close"]
FIVE = pd.Timedelta(minutes=5).value


def run_on(bars, p, q, d, sym):
    return detector5m.run(bars["5m"], bars["15m"], bars["1h"], bars["4h"], p, q, d, sym)


def _frame_diff(fs, cs, name):
    if len(fs) != len(cs):
        return [f"{name} rows {len(fs)} vs {len(cs)}"]
    out = []
    for col in fs.columns:
        x, y = fs[col].to_numpy(), cs[col].to_numpy()
        eq = (x == y) | (pd.isna(x) & pd.isna(y)) if x.dtype.kind == "f" else (x == y)
        if not eq.all():
            out.append(f"{name}.{col} differs at {fs.index[np.flatnonzero(~eq)[0]]}")
    return out


def compare(full: dict, cut: dict, full_b5, cut_b5, cut_ns: int) -> list[str]:
    bad = []
    if len(cut_b5) and ns(cut_b5["end"]).max() > cut_ns:
        bad.append("partial 5m bar in the truncated run")
    fb = full_b5.loc[ns(full_b5["end"]) <= cut_ns, ["open", "high", "low", "close", "end"]]
    bad += _frame_diff(fb, cut_b5[["open", "high", "low", "close", "end"]], "bars5m")
    bad += _frame_diff(full["state"].loc[ns(full["state"].index) <= cut_ns], cut["state"], "state15")
    bad += _frame_diff(full["state5"].loc[ns(full["state5"].index) <= cut_ns], cut["state5"], "state5")
    sigs = lambda r: [s for s in r["signals"] if pd.notna(s["entry_time"]) and ns([s["entry_time"]])[0] + FIVE <= cut_ns]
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
    full_bars = full_bars or build_all5(minutes, sess, cfg)
    q = detector5m.Params5.from_cfg(cfg)
    params = {s: d3.Params.from_cfg(cfg, s) for s in setups}
    fulls = {(s, d): run_on(full_bars, params[s], q, d, symbol) for s in setups for d in directions}
    out = []
    for c in cuts_ns:
        tb = truncated_bars5(minutes, sess, cfg, int(c))
        for (s, d), fr in fulls.items():
            cr = run_on(tb, params[s], q, d, symbol)
            bad = compare(fr, cr, full_bars["5m"], tb["5m"], int(c))
            out.append({"symbol": symbol, "setup": s, "direction": d,
                        "cut": str(pd.Timestamp(int(c), tz="UTC").tz_convert(cfg["session.tz"])),
                        "signals_before_cut": len(cr["signals"]), "pass": not bad, "mismatches": bad[:5]})
    return out
