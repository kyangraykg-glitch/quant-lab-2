"""Synthetic tests for pmr2.py (no market data)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmr  # noqa: E402
import pmr2  # noqa: E402
from test_pmr import inst  # noqa: E402


def test_events_ignore_context_and_reserved_excluded():
    c = [10, 11, 10.5, 10.2, 10.0, 10.1, 9.9, 9.8] + [10] * 6
    res = np.zeros(14, bool); res[7] = True
    T = pmr.table(inst(c, reserved=res), np.zeros(14, bool))     # context false everywhere
    assert list(np.flatnonzero(pmr2.events(T))) == [3]


def test_symbol_boundary_does_not_continue_episode():
    a = pmr.table(inst([10, 9, 8, 7, 6] + [6] * 6), np.ones(11, bool))
    b = pmr.table(inst([10, 9, 8] + [8] * 8), np.ones(11, bool))
    b["sym"] = "Y"
    T = pd.concat([a, b], ignore_index=True)
    assert pmr2.events(T)[11 + 2]


def test_controls_are_non_event_sessions():
    c = [10, 11, 10.5, 10.2] + list(np.linspace(10.3, 12, 16))
    T = pmr.table(inst(c), np.zeros(20, bool))
    E, n = pmr2.with_excess(T)
    assert len(E) == 1 and n == int(T.complete.sum()) - 1


def test_trade_rule_and_dividend_window():
    c = [10, 11, 10.5, 10.2, 10.4, 10.6, 10.8] + [11] * 6
    I = inst(c, divs={4: 0.1, 5: 0.2, 6: 0.4})
    I.d["open"] = np.array(c) + 0.05
    T = pmr.table(I, np.zeros(len(c), bool))
    E, _ = pmr2.with_excess(T)
    tr = pmr2.trades(T, I, E)
    assert len(tr) == 1
    r = tr.iloc[0]
    assert np.isclose(r.fill, c[4] + 0.05 + 0.02) and np.isclose(r.exit_px, c[6] - 0.02)
    assert np.isclose(r["div"], 0.2 + 0.4)          # ex-date t+1 (index 4) excluded
    assert np.isclose(r.ret, (r.exit_px + r["div"] - r.fill) / r.fill)
