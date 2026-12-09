"""Lab 3b exits on Lab 2's 1-minute engine (lab2/exits.py), with the 5m bar as the engine's bar:
- entry at the open of the next 5m bar (rules 3.5);
- exit A: target, stop or time stop on 1m bars (unchanged engine);
- exit B5: Lab 2/3's runner with 5m bars in place of 15m bars: after a 1m high reaches T, the
  first 5m close below the previous 5m low exits at the next 5m open (rules 5, Q8);
- time stop: the 5m bar at the entry's time of day on the second trading day (Q7), from Lab 2's
  TimeStop built on the 5m bars.
One trade at a time per symbol, direction and setup uses the real exit time (Lab 2 Q6)."""
from __future__ import annotations

import pandas as pd

from lab2.backtest import Book, _sim, make_book
from lab2.config import ns
from lab2.exits import KINDS, REASONS

from . import detector5m

EXIT_KIND = {"A": KINDS["A"], "B5": KINDS["B"]}
LINE_GEOMETRY = {"line_i1", "line_i2", "line_p1", "line_p2", "line_t1", "line_t2", "line_at_touch"}


def make_book5(bars: dict, symbol: str, direction: str, time_stop_sessions: int, atr_len: int) -> Book:
    """Lab 2's Book with the 5m bars in the bar slot (b15, b_*, ts_* all refer to 5m bars).
    book.atr15 then holds atr5; the detector computes its own atr15 from bars['15m']."""
    bk = make_book({"1m": bars["1m"], "15m": bars["5m"], "1h": bars["1h"], "4h": bars["4h"]},
                   symbol, direction, time_stop_sessions, atr_len)
    bk.b15m = bars["15m"]
    return bk


def sim_signal(book: Book, sig: dict, exit_kind: str):
    """Exit of one 5m signal. Returns the engine tuple plus the exit time (ns)."""
    j = sig["signal_bar5"] + 1
    s = book.sign
    E, st, T = s * sig["entry_open"], s * sig["stop"], s * sig["target"]
    res = _sim(book, j, E, st, T, EXIT_KIND[exit_kind])
    exit_ns = int(book.m_start[res[1]]) + (60_000_000_000 if res[2] else 0)
    return res + (exit_ns,)


def run_setup5(book: Book, p, q, exit_kind: str, cost: float):
    out = {}

    def exit_fn(sig):
        r = sim_signal(book, sig, exit_kind)
        out[sig["signal_bar5"]] = r
        return r[-1]

    r = detector5m.run(book.b15, book.b15m, book.b1h, book.b4h, p, q, book.direction, book.symbol,
                       exit_ns_fn=exit_fn)
    trades, s = [], book.sign
    for sig in r["signals"]:
        if sig["skip_reason"] != "":
            continue
        pnl, lm, ac, reason, mfe, mae, fe, exit_ns = out[sig["signal_bar5"]]
        E, st, T = s * sig["entry_open"], s * sig["stop"], s * sig["target"]
        R = E - st
        trades.append({**{k: v for k, v in sig.items() if k not in LINE_GEOMETRY},
                       "entry": sig["entry_open"], "exit_price_avg": s * (E + pnl),
                       "exit_time": pd.Timestamp(exit_ns, tz="UTC").tz_convert(book.b15.index.tz),
                       "exit_reason": REASONS[int(reason)], "risk_usd": R, "exit_variant": exit_kind,
                       "gross_r": pnl / R, "net_r": (pnl - 2 * cost) / R, "cost_r": 2 * cost / R,
                       "mfe_r": mfe / R, "mae_r": mae / R, "giveback_r": (mfe - pnl) / R, "target_r": (T - E) / R,
                       "hold_minutes": (exit_ns - ns([sig["entry_time"]])[0]) / 60e9,
                       "trend_state": bool(sig["trend_1h"])})
    return trades, r
