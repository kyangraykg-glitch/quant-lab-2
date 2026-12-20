"""Synthetic tests for fbr.py (no market data)."""
import numpy as np
import pandas as pd
import pytest

import fbr

SESS = fbr.B.sessions("2019-01-02", "2019-04-30")
NSS = len(SESS)
S0 = 40
BASE = (100.0, 102.0, 98.0, 100.0)        # daily range 4 -> ATR_d about 4
PRIOR = (100.0, 105.0, 98.0, 100.0)       # session S0-1: PDH 105, PDL 98, PDM 101.5
NARROW = (100.0, 100.5, 99.5, 100.0)      # default 5m bar of session S0
MIN = pd.Timedelta(minutes=1)


def minutes(bars, scale=1.0, reflect=False, override=None):
    """bars: {(s, k): (o,h,l,c)} for 5m bar k of session s. Each 5m bar is 5 minutes moving o -> h -> l -> c -> c -> c
    (each minute moves from the previous price). override: {(s, minute_offset): (o,h,l,c)}."""
    rows, idx = [], []
    override = override or {}
    for s in range(NSS):
        o0, c0 = SESS["open"].iloc[s], SESS["close"].iloc[s]
        n = int((c0 - o0) / pd.Timedelta(minutes=5))
        dflt = NARROW if s == S0 else PRIOR if s == S0 - 1 else BASE
        for k in range(n):
            o, h, l, c = bars.get((s, k), dflt)
            prev = o
            for mnt, p in enumerate([h, l, c, c, c]):
                r = override.get((s, 5 * k + mnt), (prev, max(prev, p), min(prev, p), p))
                rows.append(r)
                idx.append(o0 + (5 * k + mnt) * MIN)
                prev = p
    a = np.array(rows) * scale
    df = pd.DataFrame(a, columns=["open", "high", "low", "close"], index=pd.DatetimeIndex(idx))
    if reflect:
        df = pd.DataFrame({"open": 200 - df["open"], "high": 200 - df["low"], "low": 200 - df["high"],
                           "close": 200 - df["close"]}, index=df.index)
    return df


def mk(bars, **kw):
    return fbr.make_inst("TST", SESS, minutes(bars, **kw))


PD = {(S0, 0): (100, 102, 99.5, 100), (S0, 3): (100, 100.2, 97.7, 98.5),     # break of PDL 98 (not a bullish body)
      (S0, 4): (98.5, 99.0, 98.3, 98.9),                                       # bullish close back above: trigger 09:55
      (S0, 5): (98.9, 99.2, 98.8, 99.0)}                                       # entry bar


def sigs(I, s=S0):
    return [g for g in fbr.scan(I) if g["s"] == s]


def test_pd_failure_trigger_stop_and_destination():
    I = mk(PD)
    A = I.atr_d[S0 - 1]
    g, = sigs(I)
    assert g["level"] == "PD" and g["levels_broken"] == "PD" and g["direction"] == "bull"
    assert g["j"] == I.f5[S0] + 4 and g["X"] == 98.0 and g["E"] == 97.7 and not g["or_known"] and g["orl"] is None
    assert g["stop"] == pytest.approx(97.7 - 0.05 * A)
    assert g["fill"] == pytest.approx(98.92) and g["status"] == "entry_ok"
    assert g["T"] == pytest.approx(101.5) and g["target_kind"] == "PDM" and g["obstacle"] == "PDM"
    assert g["reach_atr"] == pytest.approx(np.sqrt(360 / 390))


def test_room_fail_never_bypasses_obstacle_and_keeps_stop():
    bars = dict(PD)
    bars[(S0, 0)] = (100, 100.5, 99.5, 100)                  # session high 100.5 is inside 1.5R
    g, = sigs(mk(bars))
    g0, = sigs(mk(PD))
    assert g["status"] == "room_fail" and g["obstacle"] == "SESSION_HIGH" and g["stop"] == g0["stop"]
    assert "T" not in g


def test_acceptance_retires_level():
    bars = dict(PD)
    bars.update({(S0, 3): (100, 100.2, 97.7, 97.9), (S0, 4): (97.9, 97.95, 97.6, 97.8),     # two closes below
                 (S0, 5): (97.8, 99.0, 97.8, 98.9),                                          # recovery: no setup
                 (S0, 20): (100, 100.2, 97.5, 98.4), (S0, 21): (98.4, 99.0, 98.3, 98.9)})    # re-break: retired
    assert sigs(mk(bars)) == []


def test_expiry_after_12_bars_and_boundary():
    bars = dict(PD)
    bars[(S0, 3)] = (100, 100.2, 97.7, 98.0)                 # close at the level: neither trigger nor acceptance
    for k in range(4, 15):
        bars[(S0, k)] = (98.0, 98.1, 97.9, 98.0)
    late = dict(bars)
    late[(S0, 15)] = (98.0, 99.0, 97.95, 98.8)               # 13th bar: expired already
    assert sigs(mk(late)) == []
    edge = dict(bars)
    edge[(S0, 14)] = (98.0, 98.6, 97.95, 98.5)               # 12th bar: still valid
    edge[(S0, 15)] = (98.5, 98.7, 98.4, 98.6)
    g, = sigs(mk(edge))
    assert g["bars_from_break"] == 11


def test_trigger_window_consumes_without_signal():
    bars = {(S0, 0): (100, 100.2, 97.7, 98.5), (S0, 1): (98.5, 99.0, 98.3, 98.9),            # trigger ends 09:40
            (S0, 4): (100, 100.2, 97.6, 98.5), (S0, 5): (98.5, 99.0, 98.3, 98.9)}
    assert sigs(mk(bars)) == []


def test_overlapping_levels_give_one_opportunity():
    bars = {(S0, 0): (100, 102, 99.5, 100), (S0, 1): (100, 100.5, 98.1, 100),               # ORL 98.1 near PDL 98
            (S0, 8): (100, 100.2, 97.6, 98.4), (S0, 9): (98.4, 99.0, 98.3, 98.9), (S0, 10): (98.9, 99.2, 98.8, 99.0),
            (S0, 20): (100, 100.2, 97.5, 98.4), (S0, 21): (98.4, 99.0, 98.3, 98.9)}
    g, = sigs(mk(bars))
    assert g["levels_broken"] == "OR+PD" and g["level"] == "PD" and g["X"] == 98.0 and g["or_known"]


def test_distinct_later_level_is_a_new_opportunity():
    bars = dict(PD)                                          # OR low = 97.7 (break bar inside the OR)
    bars.update({(S0, 30): (100, 100.2, 97.4, 97.8), (S0, 31): (97.8, 98.5, 97.7, 98.4), (S0, 32): (98.4, 98.6, 98.3, 98.5)})
    g = sigs(mk(bars))
    assert [x["level"] for x in g] == ["PD", "OR"]


def test_internal_destination():
    bars = {(S0, 0): (100, 102, 99.5, 100), (S0, 1): NARROW, (S0, 2): NARROW}
    for k in (3, 4, 5):
        bars[(S0, k)] = (100, 100.5, 99.4, 100)              # ORL 99.4, ORH 102
    bars[(S0, 6)] = (100, 101.2, 99.6, 100.2)                # 15m swing high 101.2 (bars 6-8), confirmed 10:30
    bars[(S0, 7)] = bars[(S0, 8)] = (100.2, 100.6, 99.6, 100.2)
    for k in (9, 10, 11):
        bars[(S0, k)] = (100.2, 100.8, 99.6, 100.0)
    bars.update({(S0, 12): (100, 100.1, 99.1, 99.3), (S0, 13): (99.3, 99.8, 99.25, 99.7), (S0, 14): (99.7, 99.9, 99.6, 99.8)})
    g, = sigs(mk(bars))
    assert g["level"] == "OR" and g["status"] == "entry_ok" and g["obstacle"] == "PDM"
    assert g["T"] == pytest.approx(101.2) and g["target_kind"] == "internal"


def test_reachability_scales_with_time_left():
    bars = {(S0, 0): (100, 102, 97.9, 100), (S0, 63): (100, 100.2, 97.6, 98.5), (S0, 64): (98.5, 99.0, 98.3, 98.9),
            (S0, 65): (98.9, 99.2, 98.8, 99.0)}              # trigger ends 14:55; 60 minutes to the time exit
    g, = sigs(mk(bars))
    assert g["level"] == "OR" and g["status"] == "reach_fail" and g["reach_atr"] == pytest.approx(np.sqrt(60 / 390))


def test_risk_floor_cost_share():
    g, = sigs(mk(PD, scale=0.25))
    assert g["status"] == "risk_floor_fail" and g["risk"] < 0.40


def sim(bars, override=None):
    I = mk(bars, override=override)
    g = sigs(I)[0]                                           # the PD opportunity (a later OR break may follow)
    return fbr.simulate(I, g), g


def test_time_exit_and_costs():
    t, g = sim(PD)
    assert t["exit_reason"] == "time" and t["exit_px"] == pytest.approx(100 - 0.02)
    assert t["R"] == pytest.approx((99.98 - 98.92 - 0.04) / g["risk"])
    assert t["R_base"] == pytest.approx((99.98 - 98.92 - 0.02) / g["risk"])
    assert t["R_gross"] == pytest.approx((100 - 98.9) / g["risk"])


def test_stop_first_on_ambiguous_minute():
    t, g = sim(PD, override={(S0, 30): (99.0, 101.6, 97.0, 99.0)})
    assert t["exit_reason"] == "stop" and t["ambiguous"] and t["exit_px"] == pytest.approx(g["stop"] - 0.02)


def test_gap_through_stop():
    bars = dict(PD)
    bars[(S0, 6)] = (97.0, 97.2, 96.9, 97.1)
    t, _ = sim(bars)
    assert t["exit_reason"] == "stop_gap" and t["exit_px"] == pytest.approx(96.98)


def test_target_needs_trade_through():
    bars = dict(PD)
    bars[(S0, 6)] = (99.0, 101.5, 99.0, 100)
    assert sim(bars)[0]["exit_reason"] == "time"
    bars[(S0, 6)] = (99.0, 101.51, 99.0, 100)
    t, _ = sim(bars)
    assert t["exit_reason"] == "target" and t["exit_px"] == 101.5
    bars[(S0, 6)] = (101.6, 101.7, 101.0, 101.2)
    t, _ = sim(bars)
    assert t["exit_reason"] == "target_gap" and t["exit_px"] == 101.5


STRUCT = {(S0, 6): (99.0, 100.0, 99.0, 99.5), (S0, 7): (99.5, 99.9, 99.2, 99.6), (S0, 8): (99.6, 99.9, 99.2, 99.5),
          (S0, 9): (99.5, 99.6, 98.6, 98.8), (S0, 10): (98.8, 99.5, 98.7, 99.4), (S0, 11): (99.4, 99.8, 99.1, 99.6),
          (S0, 12): (99.6, 100.1, 99.5, 100.0), (S0, 13): (100.0, 100.1, 99.8, 100.05), (S0, 14): (100.05, 100.1, 99.9, 100.05),
          (S0, 15): (100.05, 100.1, 98.2, 98.3)}


def test_structural_stop_after_confirmed_swing_and_new_closing_high():
    bars = {**PD, **STRUCT}
    t, g = sim(bars)
    A = g["atr_d"]
    assert t["n_stop_adj"] == 1 and t["exit_reason"] == "structural_stop"
    assert t["exit_px"] == pytest.approx(98.6 - 0.05 * A - 0.02)


def test_no_stop_adjustment_without_new_closing_high():
    bars = {**PD, **STRUCT}
    bars.update({(S0, 12): (99.6, 100.0, 99.5, 99.9), (S0, 13): (99.9, 100.0, 99.8, 99.95), (S0, 14): (99.95, 100.0, 99.9, 99.95)})
    t, _ = sim(bars)
    assert t["n_stop_adj"] == 0 and t["exit_reason"] == "time"


def test_mirror_symmetry():
    I = mk(PD)
    g, = sigs(I)
    t = fbr.simulate(I, g)
    Ir = fbr.make_inst("TST", SESS, minutes(PD, reflect=True))
    J = fbr.mirror(Ir)
    h, = sigs(J)
    assert h["direction"] == "bear" and h["status"] == "entry_ok" and h["j"] == g["j"]
    u = fbr.simulate(J, h)
    assert u["R"] == pytest.approx(t["R"]) and u["exit_reason"] == t["exit_reason"]
    r = fbr.realize(u, True)
    assert r["stop0"] == pytest.approx(200 - g["stop"]) and r["T"] == pytest.approx(200 - g["T"])
    assert sigs(Ir) == [] or all(x["direction"] == "bull" for x in sigs(Ir))


def test_portfolio_one_position_per_instrument():
    T = pd.DataFrame({"sym": ["A", "A", "B", "A"], "entry_time": [0, 5, 6, 10], "exit_time": [10, 8, 9, 12],
                      "trig_end": [0, 5, 6, 10]})
    assert list(fbr.portfolio(T).index) == [0, 2, 3]


def test_data_scope_guard():
    with pytest.raises(PermissionError):
        fbr.read_minutes("SPY", years=[2022])
    with pytest.raises(PermissionError):
        fbr.read_minutes("IWM", years=[2019])
