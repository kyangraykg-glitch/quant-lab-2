"""Minute-level execution and accounting (spec 5.3, 6). A flat synthetic market supplies the calendar; the
normalized minute view is then edited minute by minute to script each case."""
import numpy as np
import pytest

from sss import execution as X
from helpers import build, cfg

MIN = 60 * 10**9


@pytest.fixture()
def mkt():
    M, m, s, k0 = build([], spikes=())
    mv = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in X.minute_view(M, 1).items()}
    for k in ("open", "high", "low", "close"):
        mv[k][:] = 100.0
    # entry minute: the 31st minute of the last session
    s_last = int(mv["sid"][-1])
    e = int(np.flatnonzero(mv["sid"] == s_last)[30])
    return M, mv, e


def plan(S=99.50, T=100.50, cap=100.00):
    D = cap - S + cfg["execution"]["stress_round_trip"] + cfg["execution"]["market_exit_slippage"]
    return {"stop": S, "target": T, "cap": cap, "worst_risk_D": D, "target_area": (T, T)}


def bar(mv, k, o, h, l, c):
    mv["open"][k], mv["high"][k], mv["low"][k], mv["close"][k] = o, h, l, c


def test_stop_and_target_same_minute_stop_first(mkt):
    M, mv, e = mkt
    bar(mv, e + 3, 100.0, 100.60, 99.40, 100.0)
    k, px, why, _ = X.simulate_exit(M, mv, e, 100.02, plan(), "intraday", "M0", None, cfg)
    assert (k, why) == (e + 3, "stop") and px == pytest.approx(99.48)


def test_target_needs_trade_through(mkt):
    M, mv, e = mkt
    bar(mv, e + 2, 100.0, 100.50, 100.0, 100.0)           # touch only
    bar(mv, e + 4, 100.0, 100.51, 100.0, 100.0)           # one tick through
    k, px, why, _ = X.simulate_exit(M, mv, e, 100.02, plan(), "intraday", "M0", None, cfg)
    assert (k, why, px) == (e + 4, "target", 100.50)


def test_target_gap_is_capped_and_stop_gap_fills_at_open(mkt):
    M, mv, e = mkt
    bar(mv, e + 2, 101.00, 101.0, 101.0, 101.0)
    k, px, why, _ = X.simulate_exit(M, mv, e, 100.02, plan(), "intraday", "M0", None, cfg)
    assert (why, px) == ("target_gap_capped", 100.50)
    bar(mv, e + 2, 99.00, 99.0, 99.0, 99.0)
    k, px, why, _ = X.simulate_exit(M, mv, e, 100.02, plan(), "intraday", "M0", None, cfg)
    assert why == "stop_gap" and px == pytest.approx(98.98)


def test_no_target_credit_on_entry_minute(mkt):
    M, mv, e = mkt
    bar(mv, e, 100.0, 101.0, 100.0, 100.0)
    k, px, why, _ = X.simulate_exit(M, mv, e, 100.02, plan(), "intraday", "M0", None, cfg)
    assert why == "deadline"


def test_fill_at_or_beyond_stop_unwinds_next_open(mkt):
    M, mv, e = mkt
    mv["open"][e + 1] = 99.30
    k, px, why, _ = X.simulate_exit(M, mv, e, 99.50, plan(), "intraday", "M0", None, cfg)
    assert (k, why) == (e + 1, "fill_beyond_stop_unwind") and px == pytest.approx(99.28)


def test_intraday_flat_five_minutes_before_close(mkt):
    M, mv, e = mkt
    k, px, why, _ = X.simulate_exit(M, mv, e, 100.02, plan(), "intraday", "M0", None, cfg)
    s = int(mv["sid"][e])
    assert why == "deadline" and int(mv["t"][k]) == int(M.m1["sess_close"][s]) - 5 * MIN
    assert px == pytest.approx(99.98)


def _drop(mv, keep):
    return {k: (v[keep] if isinstance(v, np.ndarray) and len(v) == len(keep) else v) for k, v in mv.items()}


def test_missing_flat_minute_uses_next_observable_open_else_unresolved(mkt):
    M, mv, e = mkt
    s = int(mv["sid"][e])
    flat = int(np.searchsorted(mv["t"], M.m1["flat_ns"][s]))
    keep = np.ones(len(mv["t"]), bool)
    keep[flat] = False
    mv2 = _drop(mv, keep)
    k, px, why, _ = X.simulate_exit(M, mv2, e, 100.02, plan(), "intraday", "M0", None, cfg)
    assert why == "deadline" and int(mv2["t"][k]) == int(M.m1["flat_ns"][s]) + MIN
    # no observable minute between the flat time and the close: unresolved, never fabricated
    keep[flat:] = mv["sid"][flat:] != s
    mv3 = _drop(mv, keep)
    k, px, why, _ = X.simulate_exit(M, mv3, e, 100.02, plan(), "intraday", "M0", None, cfg)
    assert k is None and why.startswith("unresolved_")


def test_swing_beyond_available_sessions_is_unresolved(mkt):
    M, mv, e = mkt
    k, px, why, _ = X.simulate_exit(M, mv, e, 100.02, plan(), "swing", "M0", None, cfg)
    assert k is None and why == "unresolved_deadline_beyond_available_sessions"


def test_management_exit_at_next_modeled_open(mkt):
    M, mv, e = mkt
    t_dec = int(mv["t"][e + 14])          # a completed-bar time after the fill
    mv["open"][e + 15] = 100.20
    k, px, why, _ = X.simulate_exit(M, mv, e, 100.02, plan(), "intraday", "M2", (t_dec, "M2A_test", {}), cfg)
    assert (k, why) == (e + 15, "M2A_test") and px == pytest.approx(100.18)


def test_ioc_arrival_reused_unchanged(mkt):
    M, mv, e = mkt
    due = int(mv["t"][e])
    s = int(mv["sid"][e])
    k, raw, why = X.F.arrival(mv, due, s, 100.02, 0.02)
    assert k == e and why is None and raw == 100.0
    k, raw, why = X.F.arrival(mv, due, s, 100.01, 0.02)             # open + slippage above the cap: cancel
    assert k is None and why == "opening_price_outside_limit"
    k, raw, why = X.F.arrival(mv, due + 30 * 10**9, s, 100.02, 0.02)   # no minute at the due time: cancel
    assert k is None and why == "arrival_minute_missing"


@pytest.mark.parametrize("fill,exit_px", [(100.00, 100.50), (99.90, 99.48), (99.97, 100.13)])
def test_allocated_vs_actual_R_identity(fill, exit_px):
    p = plan()
    a = X.accounting(fill, exit_px, p, cfg)
    cl = 0.06
    assert a["A"] == pytest.approx(fill - p["stop"] + cl)
    assert a["D"] == pytest.approx(p["worst_risk_D"])
    for lab, fee in (("stress", 0.04), ("base", 0.02)):
        num = exit_px - fill - fee
        assert a[f"R_alloc_{lab}"] * a["D"] == pytest.approx(num)
        assert a[f"R_actual_{lab}"] * a["A"] == pytest.approx(num)
    assert a["gross_R_alloc"] * a["D"] == pytest.approx(exit_px - fill)
    if fill <= p["cap"]:
        assert a["A"] <= a["D"] + 1e-12       # a fill at or better than the cap never enlarges risk
