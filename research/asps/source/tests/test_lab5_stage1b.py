"""Stage 1B continuation (Revision 3): ledgers and allocations, the power calculator, the
multi-session first-passage outcome with gap fills and `unresolved`, the outcome guard, and the
replay-discovery exclusion. Synthetic data only."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lab5 import config as c5
from lab5 import ledgers as lg
from lab5 import outcomes as oc
from lab5 import power
from lab5 import replay_exclusion as rx

CFG = c5.load()
MAXS = CFG["outcomes.multi_session.max_sessions"]


# ---------------------------------------------------------------- ledgers
def test_ledgers_from_config_and_scaling():
    led = lg.from_config(CFG, {"A": {"P": ["a1", "a2"], "I": ["i1"]}, "B": {"P": ["b1"]}})
    assert led["A"].alpha == led["B"].alpha == 0.025          # Amendment A2
    assert led["A"].families["P"].alpha == pytest.approx(0.0175)
    assert lg.scale_split({"P": 0.035, "I": 0.015}, 0.04) == pytest.approx({"P": 0.028, "I": 0.012})


def test_ledger_overspend_refused():
    led = lg.Ledger("x", 0.01, {"F": lg.Family("F", 0.02)})
    with pytest.raises(ValueError):
        led.check()


def test_holm_and_by():
    p = np.array([0.001, 0.02, 0.03, 0.5])
    assert list(lg.holm(p, 0.05)) == [True, False, False, False]      # 0.02 > 0.05/3
    assert list(lg.holm(np.array([0.01, 0.012]), 0.05)) == [True, True]
    by = lg.benjamini_yekutieli(np.array([0.0001, 0.001, 0.2, 0.9]), 0.10)
    assert list(by) == [True, True, False, False]


def test_families_evaluated_independently():
    led = lg.from_config(CFG, {"A": {"P": ["a1"], "I": ["i1", "i2"]}, "B": {"P": ["b1"]}})
    res = lg.evaluate(led, {"a1": 0.001, "i1": 0.9, "i2": 0.8, "b1": 0.002})
    assert res["A.P"] == {"a1": True} and res["B.P"] == {"b1": True}
    assert res["A.I"] == {"i1": False, "i2": False}


# ---------------------------------------------------------------- power
def test_power_ceilings_monotone():
    rows = power.ceiling_table(CFG)
    a = {r["ceiling"]: r["events_required"] for r in rows if r["ledger"] == "A"}
    b = {r["ceiling"]: r["events_required"] for r in rows if r["ledger"] == "B"}
    assert a[96] < a[120] < a[144] and all(b[m] == a[m] for m in a)   # equal ledgers (A2)
    # planning check against the closed form
    from statistics import NormalDist
    z = NormalDist().inv_cdf
    want = int(np.ceil(1.3 * ((z(1 - 0.025 / 144 / 2) + z(0.8)) * 1.5 / 0.15) ** 2))
    assert a[144] == want


def test_powered_is_per_test():
    need = power.events_required(0.028 / 14, 0.8, 1.5, 0.15, 1.3)
    res = power.powered(CFG, 0.028, 14, {"big": need, "small": need - 1})
    assert res == {"big": True, "small": False}


# ---------------------------------------------------------------- first passage
def _bars(rows, sess=None):
    o, h, l = (np.array([r[k] for r in rows], float) for k in range(3))
    s = np.zeros(len(rows), int) if sess is None else np.asarray(sess)
    return o, h, l, s


def fp(rows, direction, stop, target, sess=None, entry=0):
    o, h, l, s = _bars(rows, sess)
    return oc.first_passage(CFG, o, h, l, s, entry, direction, stop, target, MAXS, "synthetic")


def test_target_and_stop_at_level():
    r = fp([(100, 100.5, 99.8), (100.2, 101.2, 100.1)], 1, 99, 101)
    assert (r.status, r.fill, r.gap) == ("target", 101.0, False)
    r = fp([(100, 100.5, 99.8), (100, 100.1, 98.9)], 1, 99, 101)
    assert (r.status, r.fill) == ("stop", 99.0)


def test_gap_fills_at_open():
    r = fp([(100, 100.5, 99.8), (98.5, 99.2, 98.0)], 1, 99, 101, sess=[0, 1])        # gap through stop
    assert (r.status, r.fill, r.gap) == ("stop", 98.5, True)
    r = fp([(100, 100.5, 99.8), (102, 102.5, 101.5)], 1, 99, 101, sess=[0, 1])       # gap through target
    assert (r.status, r.fill, r.gap) == ("target", 102.0, True)
    r = fp([(100, 100.2, 99.5), (101.6, 101.8, 101.0)], -1, 101, 98)                  # short, gap above stop
    assert (r.status, r.fill, r.gap) == ("stop", 101.6, True)


def test_ambiguous_bar_stop_first():
    r = fp([(100, 100.5, 99.8), (100, 101.5, 98.5)], 1, 99, 101)
    assert (r.status, r.fill, r.ambiguous) == ("stop", 99.0, True)


def test_entry_bar_counts():
    r = fp([(100, 100.2, 98.9), (100, 101.5, 99.5)], 1, 99, 101)
    assert (r.status, r.index) == ("stop", 0)


def test_unresolved_at_window_end():
    rows = [(100, 100.5, 99.5)] * 12
    sess = [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5]
    rows[10] = (100, 103, 99.5)                    # target only in the 6th session: outside the window
    r = fp(rows, 1, 98, 102, sess=sess)
    assert r.status == "unresolved" and r.fill is None


def test_outcomes_refuse_real_data_before_freeze(monkeypatch):
    monkeypatch.setattr(oc, "_frozen", lambda cfg: False)   # the lock is open since the run; simulate pre-freeze
    o, h, l, s = _bars([(100, 101, 99)])
    for kind in ("real", "spy_minutes", ""):
        with pytest.raises(oc.OutcomeRefused):
            oc.first_passage(CFG, o, h, l, s, 0, 1, 99, 101, MAXS, kind)


# ---------------------------------------------------------------- replay exclusion
def _cal(n=200):
    return pd.bdate_range("2020-01-01", periods=n)


def test_exclusion_synthetic_manifest():
    cal = _cal()
    m = {"official": [{"first_session": str(cal[50].date()), "last_session": str(cal[52].date())}],
         "practice": [{"first_session": str(cal[100].date()), "last_session": str(cal[102].date())}],
         "reserve": [{"first_session": str(cal[3].date()), "last_session": str(cal[5].date())}]}
    res = rx.reserved_sessions(m, cal, 5)
    assert cal[45] in res and cal[57] in res and cal[44] not in res and cal[58] not in res
    assert cal[0] in res                                    # clipped at the start
    assert len(res) == 13 + 13 + 11                         # sessions 45-57, 95-107 and 0-10
    ev = pd.DataFrame({"session": cal})
    kept = rx.exclude_events(ev, m, cal, 5)
    assert len(kept) == len(cal) - len(res) and not kept["session"].isin(res).any()
    assert rx.excluded_fraction(m, cal, 5) == pytest.approx(len(res) / len(cal))


def test_exclusion_overlapping_buffers_counted_once():
    cal = _cal()
    m = {"official": [{"first_session": str(cal[50].date()), "last_session": str(cal[52].date())},
                      {"first_session": str(cal[58].date()), "last_session": str(cal[60].date())}]}
    assert len(rx.reserved_sessions(m, cal, 5)) == 66 - 45
