"""Synthetic tests for pmr.py (no market data)."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmr  # noqa: E402


def inst(close, divs=None, reserved=None, atr=1.0):
    n = len(close)
    c = np.asarray(close, float)
    d = pd.DataFrame({"open": c, "high": c + 0.5, "low": c - 0.5, "close": c})
    idx = pd.bdate_range("2016-01-04", periods=n)
    return SimpleNamespace(sym="X", d=d, sess=pd.DataFrame(index=idx), atr=np.full(n, atr),
                           reserved=np.zeros(n, bool) if reserved is None else np.asarray(reserved), divs=divs or {})


def test_tr_index_removes_dividend_drop():
    P, _ = pmr.tr_index([100, 100, 99, 99], {2: 1.0})
    assert np.isclose(P[2], P[1])          # ex-div drop of exactly the dividend is not a decline
    assert np.isclose(P[3], P[2])


def test_p1_and_episode_start():
    c = [10, 11, 10.5, 10.2, 10.0, 10.1, 9.9, 9.8]
    cond = pmr.conditions(np.array(c, float))["P1"]
    assert list(np.flatnonzero(cond)) == [3, 4, 7]
    I = inst(c + [10] * 6)
    T = pmr.table(I, np.ones(len(c) + 6, bool))
    ev = pmr.events(T, "P1")
    assert list(np.flatnonzero(ev)) == [3, 7]   # 4 continues the episode begun at 3


def test_a3_and_rsi():
    P = np.array([10, 11, 12, 13, 14, 15, 9.0])
    assert pmr.conditions(P)["A3"][6]
    r = pmr.rsi2(np.array([10, 11, 12, 11, 10, 9.0]))
    assert np.allclose(r[2:], [100, 50, 25, 12.5])   # Wilder, seeded with the mean of the first two changes
    assert pmr.rsi2(np.array([10, 11, 12, 11, 10, 9, 8.0]))[-1] < 10


def test_context_and_reserved_exclusion():
    c = [10, 11, 10.5, 10.2] + [10.2] * 6
    res = np.zeros(10, bool); res[3] = True
    T = pmr.table(inst(c, reserved=res), np.ones(10, bool))
    assert not pmr.events(T, "P1")[3]
    T = pmr.table(inst(c), np.zeros(10, bool))
    assert not pmr.events(T, "P1").any()


def test_forward_and_causality():
    rng = np.random.default_rng(1)
    c = 100 + np.cumsum(rng.normal(0, 1, 60))
    T = pmr.table(inst(c), np.ones(60, bool))
    assert np.isclose(T.fwd3[10], (c[13] / c[10] - 1) * c[10])
    assert np.isnan(T.fwd3[58]) and not T.complete[55]
    T2 = pmr.table(inst(c[:40]), np.ones(40, bool))
    for k in ("P1", "A2", "A3"):
        assert (T2[k].to_numpy() == T[k].to_numpy()[:40]).all()    # conditions use no future data
    assert np.allclose(T2.fwd3[:30], T.fwd3[:30])


def test_overnight_plus_intraday_equals_total():
    rng = np.random.default_rng(2)
    c = 100 + np.cumsum(rng.normal(0, 1, 30))
    I = inst(c, divs={7: 0.5})
    I.d["open"] = c + rng.normal(0, .3, 30)
    T = pmr.table(I, np.ones(30, bool))
    for h in pmr.HORIZONS:
        f = T[f"fwd{h}"].to_numpy()
        on, it = T[f"on{h}"].to_numpy(), T[f"in{h}"].to_numpy()
        m = np.isfinite(f)
        assert np.allclose((on + it)[m], f[m])
    o = I.d.open.to_numpy()
    gap = o[1:] + np.r_[np.zeros(6), .5, np.zeros(22)] - c[:-1]        # ATR = 1, so on1 = open gap incl. dividend
    assert np.allclose(T.on1.to_numpy()[:-1], gap)


def test_controls_exclude_events():
    c = [10, 11, 10.5, 10.2] + list(np.linspace(10.3, 12, 16))
    T = pmr.table(inst(c), np.ones(20, bool))
    E, nctl = pmr.with_excess(T, "P1")
    assert len(E) == 1 and nctl == int(T.complete.sum()) - 1
    ctl = T[T.complete & (T.s != 3)].fwd3.mean()
    assert np.isclose(E.xs3.iloc[0], E.fwd3.iloc[0] - ctl)


def test_mae_until_first_positive_close():
    c = [10, 10, 10, 9, 8, 11, 7, 7, 7, 7]
    T = pmr.table(inst(c), np.ones(10, bool))
    assert np.isclose(T.mae[2], 10 - 7.5)       # lows 8.5, 7.5, then close 11 > 10 ends the window
