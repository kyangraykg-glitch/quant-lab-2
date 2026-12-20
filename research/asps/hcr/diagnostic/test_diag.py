"""Synthetic tests of the diagnostic path statistics (no market data)."""
import numpy as np

import diag

NS = diag.NS


def mk(bars, t_exit_idx=None):
    n = len(bars)
    o, h, l = (np.array([b[k] for b in bars], float) for k in range(3))
    m = {"t0": np.arange(n, dtype=np.int64) * NS, "s": np.zeros(n, int), "o": o, "h": h, "l": l}
    return m, (t_exit_idx if t_exit_idx is not None else n - 1) * NS


def flat(n, p=100.0):
    return [(p, p + 0.005, p - 0.005)] * n


def test_target_before_stop():
    bars = flat(3) + [(100, 101.2, 99.9)] + flat(5, 101)
    m, tx = mk(bars)
    r = diag.path(m, tx, 0, 100.0, 1.0, 2.0, {})
    assert r["fp1"] == 1.0 and r["fp0.5"] == 1.0 and r["fp2"] == 0.0 and not r["stopped"]


def test_ambiguous_minute_is_stop_first():
    bars = flat(2) + [(100, 101.5, 98.5)] + flat(5)
    m, tx = mk(bars)
    r = diag.path(m, tx, 0, 100.0, 1.0, 2.0, {})
    assert r["fp1"] == 0.0 and r["stopped"]


def test_gap_open_above_target_counts_as_target():
    bars = flat(2) + [(101.5, 101.6, 98.0)] + flat(5)
    m, tx = mk(bars)
    r = diag.path(m, tx, 0, 100.0, 1.0, 2.0, {})
    assert r["fp1"] == 1.0


def test_forward_truncated_at_time_exit_and_atr_units():
    bars = [(100 + 0.01 * i, 100 + 0.01 * i + 0.005, 100 + 0.01 * i - 0.005) for i in range(50)]
    m, tx = mk(bars, t_exit_idx=40)
    r = diag.path(m, tx, 0, 100.0, 5.0, 2.0, {})
    assert abs(r["fwd30"] - 0.30 / 2) < 1e-9 and abs(r["fwd60"] - 0.40 / 2) < 1e-9 and abs(r["fwd_exit"] - 0.40 / 2) < 1e-9


def test_level_crossed_vs_terminated_and_mfe_before_stop():
    up = flat(2) + [(100, 100.62, 99.9)] + flat(3, 100.3) + [(100.3, 100.35, 98.9)] + flat(3, 99)
    m, tx = mk(up)
    r = diag.path(m, tx, 0, 100.0, 1.0, 2.0, {"L": 100.5, "Far": 103.0})
    assert r["L_reached"] == 1.0 and r["L_crossed"] == 0.0 and r["L_stopped_after"] == 1.0   # 0.12 < 0.10*2
    assert r["Far_reached"] == 0.0 and np.isnan(r["Far_crossed"])
    assert abs(r["mfe_bs_R"] - 0.62) < 1e-9
    up2 = flat(2) + [(100, 100.75, 99.9)] + flat(5, 100.6)
    m, tx = mk(up2)
    r = diag.path(m, tx, 0, 100.0, 1.0, 2.0, {"L": 100.5})
    assert r["L_crossed"] == 1.0 and not r["stopped"]


def test_trade_through_required():
    bars = flat(2) + [(100, 101.005, 99.9)] + flat(5)
    m, tx = mk(bars)
    r = diag.path(m, tx, 0, 100.0, 1.0, 2.0, {"L": 101.0})
    assert r["fp1"] == 0.0 and r["L_reached"] == 0.0
