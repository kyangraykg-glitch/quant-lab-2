"""Synthetic tests for hcr.py (no market data). Builder and calendar from the frozen FBR tests."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fbr"))
import hcr  # noqa: E402
import test_fbr as TB  # noqa: E402

S0 = TB.S0
NSS = TB.NSS

SETUP = {(S0, 0): (100, 103, 99.9, 100.1), (S0, 1): (100.1, 100.2, 99.5, 99.6), (S0, 2): (99.6, 99.7, 99.2, 99.3),   # P = 103
         (S0, 3): (99.3, 99.4, 98.9, 99.0), (S0, 4): (99.0, 99.2, 98.8, 99.1), (S0, 5): (99.1, 99.3, 99.0, 99.2),
         (S0, 6): (99.2, 100.0, 99.1, 99.9), (S0, 7): (99.9, 100.2, 99.8, 100.1), (S0, 8): (100.1, 100.2, 99.9, 100.0),  # K = 100.2
         (S0, 9): (100.0, 100.1, 99.2, 99.3), (S0, 10): (99.3, 99.4, 98.7, 98.8), (S0, 11): (98.8, 98.9, 98.6, 98.7),   # Lc 98.6
         (S0, 12): (98.7, 99.5, 98.6, 99.4), (S0, 13): (99.4, 100.0, 99.3, 99.9),
         (S0, 14): (99.9, 100.5, 99.8, 100.4)}                                                                     # trigger 10:45


def ctx(I, H=np.nan):
    n = len(I.sess)
    return dict(ok=np.ones(n, bool), H=np.full(n, H), depth=np.full(n, 1.5))


def mk(bars, **kw):
    return TB.mk(bars, **kw)


def sigs(I, c=None):
    c = ctx(I) if c is None else c
    return [g for g in hcr.scan(I, c) if g["s"] == S0]


def test_trigger_levels_and_decision_qualification():
    I = mk(SETUP)
    A = I.atr_d[S0 - 1]
    g, = sigs(I)
    assert g["j"] == I.f5[S0] + 14 and g["P"] == 103 and g["Lc"] == 98.6 and g["K"] == 100.2
    assert g["ref"] == pytest.approx(100.42) and g["stop"] == pytest.approx(98.6 - 0.05 * A)
    assert g["Rp"] == pytest.approx(100.42 - (98.6 - 0.05 * A))
    assert g["T1"] == 103 and g["status"] == "entry_ok" and g["T2"] is None      # PDH 105 is beyond the session reach
    assert g["reach_atr"] == pytest.approx(np.sqrt(310 / 390))


def test_runner_target_only_if_within_reach():
    I = mk(SETUP)
    g, = sigs(I, ctx(I, H=104.0))
    assert g["T2"] == 104.0 and g["t2_kind"] == "DH"
    g, = sigs(I, ctx(I, H=106.0))                     # daily H beyond PDH; PDH 105 beyond reach -> no runner
    assert g["T2"] is None and g["status"] == "entry_ok"


def test_shallow_correction_no_trigger():
    bars = dict(SETUP)
    bars[(S0, 0)] = (100, 100.2, 99.9, 100.1)         # P - Lc = 1.6 < 0.40 ATR_d
    assert sigs(mk(bars)) == []


def test_one_trigger_per_correction():
    bars = dict(SETUP)
    for k in range(15, 21):
        bars[(S0, k)] = (100.0, 100.1, 99.0, 99.1) if k < 18 else (99.1, 100.8, 99.0, 100.7)
    assert len(sigs(mk(bars))) == 1


def test_no_context_no_scan():
    I = mk(SETUP)
    c = ctx(I)
    c["ok"][:] = False
    assert [g for g in hcr.scan(I, c) if g["s"] == S0] == []


def _sig(I, **kw):
    g, = sigs(I)
    base = {k: g[k] for k in ("sym", "direction", "s", "j", "trig_end", "P", "Pj", "Lc", "K", "kq", "atr_d", "depth_atr", "close")}
    base.update(kw)
    return hcr.qualify(I, base, ctx(I))


def test_risk_floor_room_and_reach_checks():
    I = mk(SETUP)
    A = I.atr_d[S0 - 1]
    assert _sig(I, Lc=100.42 - 0.05 * A)["status"] == "risk_floor_fail"
    assert _sig(I, P=101.0)["status"] == "room_fail"
    late = int(I.t_exit[S0] - 20 * hcr.NS_MIN)
    r = _sig(I, trig_end=late)
    assert r["status"] == "reach_fail" and r["reach_atr"] == pytest.approx(np.sqrt(20 / 390))


def sim(bars, H=np.nan, override=None):
    I = mk(bars, override=override)
    g, = sigs(I, ctx(I, H))
    return hcr.simulate(I, g), g


def test_executes_without_cancellation_and_time_exit():
    t, g = sim(SETUP)                                  # next 1m open (100.0) differs from the decision reference
    assert t["fill"] == pytest.approx(100.02) and t["fill_slip_R"] < 0
    assert t["exit_reason"] == "time" and t["R"] == pytest.approx((99.98 - 100.02 - 0.04) / g["Rp"])
    assert t["R_base"] == pytest.approx((99.98 - 100.02 - 0.02) / g["Rp"])


def test_gap_below_stop_at_entry_executes_and_exits():
    t, g = sim(SETUP, override={(S0, 75): (98.0, 98.1, 97.9, 98.0)})
    assert t["exit_reason"] == "stop" and t["fill"] == pytest.approx(98.02)
    assert t["R"] == pytest.approx((97.98 - 98.02 - 0.04) / g["Rp"])


def test_full_exit_at_t1_without_runner():
    bars = dict(SETUP)
    bars[(S0, 16)] = (100.0, 103.1, 99.9, 102.0)
    t, g = sim(bars)
    assert t["t1_hit"] and not t["runner"] and t["exit_reason"] == "target"
    assert t["R"] == pytest.approx((103 - 100.02 - 0.04) / g["Rp"])


def test_target_needs_trade_through():
    bars = dict(SETUP)
    bars[(S0, 16)] = (100.0, 103.0, 99.9, 102.0)
    assert sim(bars)[0]["exit_reason"] == "time"


def test_partial_and_runner_target():
    bars = dict(SETUP)
    bars[(S0, 16)] = (100.0, 103.1, 99.9, 102.0)
    bars[(S0, 17)] = (102.0, 104.05, 101.9, 103.0)
    t, g = sim(bars, H=104.0)
    assert t["runner"] and t["t1_hit"] and t["exit_reason"] == "target"
    assert t["R"] == pytest.approx((0.5 * (103 - 100.02) + 0.5 * (104 - 100.02) - 0.04) / g["Rp"])


def test_stop_first_on_ambiguous_minute():
    t, g = sim(SETUP, override={(S0, 76): (100.0, 103.5, 98.0, 100.0)})
    assert t["exit_reason"] == "stop" and t["R"] == pytest.approx((g["stop"] - 0.02 - 100.02 - 0.04) / g["Rp"])


RUN = {(S0, 15): (100.0, 103.1, 99.9, 102.5), (S0, 16): (102.5, 102.6, 101.0, 101.2), (S0, 17): (101.2, 101.5, 100.9, 101.0),
       (S0, 18): (101.0, 101.3, 100.5, 100.6), (S0, 19): (100.6, 100.8, 99.7, 99.8), (S0, 20): (99.8, 101.0, 100.45, 100.9),
       (S0, 21): (100.9, 101.5, 100.8, 101.4), (S0, 22): (101.4, 102.5, 101.3, 102.4), (S0, 23): (102.4, 103.6, 102.3, 103.5),
       (S0, 24): (103.5, 103.6, 99.4, 99.5)}


def test_runner_structural_stop_after_confirmed_higher_low():
    t, g = sim({**SETUP, **RUN}, H=104.0)
    A = g["atr_d"]
    assert t["t1_hit"] and t["n_stop_adj"] == 1 and t["exit_reason"] == "runner_structural_stop"
    assert t["runner_leg_R"] == pytest.approx((99.7 - 0.05 * A - 0.02 - 100.02) / g["Rp"])


def test_no_stop_adjustment_before_t1():
    bars = {**SETUP, **RUN}
    bars[(S0, 15)] = (100.0, 102.9, 99.9, 102.5)       # T1 (103) never reached; higher low still confirmed
    bars[(S0, 23)] = (102.4, 102.95, 102.3, 102.92)
    bars[(S0, 24)] = (102.92, 102.95, 99.4, 99.5)       # retrace above the structural stop
    t, _ = sim(bars, H=104.0)
    assert not t["t1_hit"] and t["n_stop_adj"] == 0 and t["exit_reason"] == "time"


def test_mirror_symmetry():
    I = mk(SETUP)
    g, = sigs(I, ctx(I, 104.0))
    t = hcr.simulate(I, g)
    Ir = TB.fbr.make_inst("TST", TB.SESS, TB.minutes(SETUP, reflect=True))
    J = TB.fbr.mirror(Ir)
    h, = sigs(J, ctx(J, 104.0 - 200))
    assert h["direction"] == "bear" and h["j"] == g["j"] and h["status"] == g["status"]
    u = hcr.simulate(J, h)
    assert u["R"] == pytest.approx(t["R"]) and u["exit_reason"] == t["exit_reason"]
    r = hcr.realize(u, True)
    assert r["stop0"] == pytest.approx(200 - g["stop"]) and r["T1"] == pytest.approx(200 - g["T1"])


def test_portfolio_one_position_per_instrument():
    T = pd.DataFrame({"sym": ["A", "A", "B", "A"], "entry_time": [0, 5, 6, 10], "exit_time": [10, 8, 9, 12], "trig_end": [0, 5, 6, 10]})
    assert list(hcr.portfolio(T).index) == [0, 2, 3]


def test_data_guard_holdout():
    with pytest.raises(PermissionError):
        hcr.minutes("SPY", [2025])
    with pytest.raises(PermissionError):
        hcr.minutes("IWM", [2019])
