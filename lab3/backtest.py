"""Lab 3 trades with real exits (A fixed, B runner), one trade at a time per symbol, direction and
setup, on Lab 2's exit engine and book (lab2/backtest.py, lab2/exits.py). Matched random benchmark:
lab2.backtest.pool_keys and random_benchmark, unchanged."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab2.backtest import Book, _sim
from lab2.config import ns
from lab2.exits import KINDS, REASONS

from . import detector


def pool_keys_1h(book: Book, state: pd.DataFrame) -> pd.DataFrame:
    """Lab 2's matching keys, with the trend state on the 1h only (rules v1.2)."""
    from lab2.backtest import pool_keys
    st = state.copy()
    st["trend_4h"] = True
    return pool_keys(book, st)


def run_setup(book: Book, p: detector.Params, exit_kind: str, cost: float):
    k = KINDS[exit_kind]
    out = {}

    def exit_fn(sig):
        j = sig["signal_bar"] + 1
        s = book.sign
        E, st, T = s * sig["entry_open"], s * sig["stop"], s * sig["target"]
        res = _sim(book, j, E, st, T, k)
        exit_ns = int(book.m_start[res[1]]) + (60_000_000_000 if res[2] else 0)
        out[sig["signal_bar"]] = res + (exit_ns,)
        return exit_ns

    r = detector.run(book.b15, book.b1h, book.b4h, p, book.direction, book.symbol, exit_ns_fn=exit_fn)
    trades, s = [], book.sign
    for sig in r["signals"]:
        if sig["skip_reason"] != "":
            continue
        pnl, lm, ac, reason, mfe, mae, fe, exit_ns = out[sig["signal_bar"]]
        E, st, T = s * sig["entry_open"], s * sig["stop"], s * sig["target"]
        R = E - st
        keep = {kk: sig[kk] for kk in ("setup", "symbol", "direction", "pending_time", "touch_time", "signal_time",
                                       "entry_time", "trigger_level", "support", "target", "invalidation", "stop",
                                       "atr15", "weekday", "signal_slot", "hour_bucket", "year", "trend_1h", "trend_4h",
                                       "entry_position_pct", "gap_flag", "gap_touch", "gap_trigger", "consolidation",
                                       "line_touches", "signal_bar")}
        trades.append({
            **keep, "entry": sig["entry_open"], "exit_price_avg": s * (E + pnl),
            "exit_time": pd.Timestamp(exit_ns, tz="UTC").tz_convert(book.b15.index.tz),
            "exit_reason": REASONS[int(reason)], "risk_usd": R,
            "gross_r": pnl / R, "net_r": (pnl - 2 * cost) / R, "cost_r": 2 * cost / R,
            "mfe_r": mfe / R, "mae_r": mae / R, "giveback_r": (mfe - pnl) / R, "target_r": (T - E) / R,
            "hold_minutes": (exit_ns - ns([sig["entry_time"]])[0]) / 60e9,
            "trend_state": bool(sig["trend_1h"]),   # v1.2: the filter is the 1h; trend_4h is a tag
        })
    return trades, r


def side_by_side(book: Book, trades: list, cost: float) -> list:
    """Exits A and B on the same trades (those of the exit-A book)."""
    rows, s = [], book.sign
    for t in trades:
        j = t["signal_bar"] + 1
        E, st, T = s * t["entry"], s * t["stop"], s * t["target"]
        R = E - st
        row = {"setup": t["setup"], "symbol": t["symbol"], "direction": t["direction"], "signal_time": t["signal_time"]}
        for ek in ("A", "B"):
            pnl, lm, ac, reason, mfe, mae, fe = _sim(book, j, E, st, T, KINDS[ek])
            row.update({f"{ek}_net_r": (pnl - 2 * cost) / R, f"{ek}_mfe_r": mfe / R, f"{ek}_mae_r": mae / R,
                        f"{ek}_giveback_r": (mfe - pnl) / R, f"{ek}_exit_reason": REASONS[int(reason)]})
        rows.append(row)
    return rows
