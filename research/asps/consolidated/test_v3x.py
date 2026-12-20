"""Synthetic tests of v3x.scan (execution semantics only)."""
import numpy as np
import v3x
from v3x import CORR, HIST, scan


def mk(o, h, l):
    return {"open": np.array(o, float), "high": np.array(h, float), "low": np.array(l, float)}


def test_hist_entry_minute_target_and_gap_at_open():
    m = mk([100, 100, 103, 104], [101.5, 101, 104, 104], [99.5, 99.9, 102.5, 103])
    assert scan(m, 0, 3, 1, 99, 101.5, 100, HIST) == (101.5, 0, "target")
    m = mk([100, 100, 103, 104], [100.5, 101, 104, 104], [99.5, 99.9, 102.5, 103])
    assert scan(m, 0, 3, 1, 99, 102, 100, HIST) == (103, 2, "target_gap")      # uncapped favourable gap


def test_corr_no_entry_minute_target_capped_gap_slippage():
    m = mk([100, 100, 103, 104], [101.5, 101, 104, 104], [99.5, 99.9, 102.5, 103])
    px, k, why = scan(m, 0, 3, 1, 99, 101.5, 100.02, CORR)
    assert (k, why) == (2, "target_gap") and px == 101.5                         # capped at the target
    m = mk([100, 100, 98, 98], [100.5, 100.2, 98.5, 98.5], [99.5, 99.5, 97.5, 97.5])
    px, k, why = scan(m, 0, 3, 1, 99, 102, 100.02, CORR)
    assert (k, why) == (2, "stop_gap") and abs(px - 97.98) < 1e-12


def test_corr_trade_through_and_stop_first():
    m = mk([100, 100, 100, 100], [100.5, 102.0, 102.01, 100], [99.5, 99.5, 99.5, 99.5])
    assert scan(m, 0, 3, 1, 99, 102, 100.02, CORR)[1:] == (2, "target")         # 102.00 is not a fill; 102.01 is
    m = mk([100, 100, 100], [100.5, 103, 100], [99.5, 98.9, 99.5])
    px, k, why = scan(m, 0, 2, 1, 99, 102, 100.02, CORR)
    assert (k, why) == (1, "stop") and abs(px - 98.98) < 1e-12


def test_time_exit_at_end_open_not_scanned():
    m = mk([100, 100, 105], [100.5, 100.5, 106], [99.5, 99.5, 104])
    assert scan(m, 0, 2, 1, 99, 102, 100, HIST) == (105, 2, "time")
    px, k, why = scan(m, 0, 2, 1, 99, 102, 100.02, CORR)
    assert (k, why) == (2, "time") and abs(px - 104.98) < 1e-12


def test_fill_beyond_stop_unwinds_next_open():
    m = mk([100, 98.5, 99], [100, 99, 99], [98, 98, 98])
    px, k, why = scan(m, 0, 2, 1, 99, 102, 98.9, CORR)
    assert (k, why) == (1, "fill_beyond_stop_unwind") and abs(px - 98.48) < 1e-12


def test_terminal_cut():
    o = {"end": "invalid: x", "end_j": 5, "rows": [(2, 0, 0, ""), (3, 0, 0, ""), (4, 0, 0, ""), (5, 0, 0, "")]}
    assert [r[0] for r in v3x.cut_terminal([o])[0]["rows"]] == [2, 3]
    o = {"end": "expired", "end_j": 5, "rows": [(4, 0, 0, ""), (5, 0, 0, "")]}
    assert [r[0] for r in v3x.cut_terminal([o])[0]["rows"]] == [4]
    o = {"end": None, "end_j": None, "rows": [(4, 0, 0, "")]}
    assert len(v3x.cut_terminal([o])[0]["rows"]) == 1
