"""Synthetic tests of the Phase 1 E5 trigger and S1 stop."""
import numpy as np
import pandas as pd

import phase1 as P1

M5 = 5 * 60 * 10**9


def world(c5, e5=1.0, e9=0.5, e20=90.0, st="bullish", A=2.0):
    """15m bars 0..3 (k = 1); 5m bars ending at 5,10,...,60 min."""
    n15 = 4
    t15 = (np.arange(n15) + 1) * 3 * M5
    c = {"t": t15, "O": np.array([99., 99.4, 100., 100.]), "H": np.array([100., 101., 102., 102.]),
         "L": np.array([98., 99., 99., 99.]), "C": np.array([99.5, 100.9, 101., 101.]), "A": np.full(n15, A),
         "e5": np.full(n15, e5), "e9": np.full(n15, e9), "e20": np.full(n15, e20),
         "st15": np.array([st] * n15, dtype=object), "last": np.zeros(n15, bool), "session": np.array(["s"] * n15)}
    c5 = np.asarray(c5, float)
    f = {"end5": (np.arange(len(c5)) + 1) * M5, "C5": c5, "H5": c5 + .1, "L5": c5 - .1, "O5": c5}
    return c, f, np.ones(n15, bool)


def five(seq):
    # bars 0-2 inside 15m bar 0, 3-5 inside bar 1 (breakout k=1), 6-8 inside bar 2 (window), 9-11 bar 3
    return [99] * 6 + list(seq) + [103, 103, 103]


def test_first_close_strictly_above_T():
    c, f, m = world(five([101.0, 101.2, 101.3]))
    b, q, why = P1.e5_decide(c, f, 1, 101.0, m)
    assert why is None and b == 7 and q == 1


def test_no_fourth_bar():
    c, f, m = world(five([100.5, 100.6, 100.7]))
    b, q, why = P1.e5_decide(c, f, 1, 101.0, m)
    assert b is None and why == "no 5m close above the breakout high"


def test_extension_skips_to_next_bar():
    c, f, m = world(five([102.5, 101.5, 101.6]))
    b, q, why = P1.e5_decide(c, f, 1, 101.0, m)
    assert why is None and b == 7


def test_third_bar_uses_completed_next_15m_bar():
    c, f, m = world(five([100., 100., 101.5]))
    c["e5"][2] = 0.0          # momentum of bar k+1 fails, known only at its close
    b, q, why = P1.e5_decide(c, f, 1, 101.0, m)
    assert b is None and why == "no 15m momentum"
    c, f, m = world(five([100., 100., 101.5]))
    b, q, why = P1.e5_decide(c, f, 1, 101.0, m)
    assert b == 8 and q == 2


def test_momentum_and_displacement_and_consolidation():
    c, f, m = world(five([101.5] * 3), e5=0.1)
    assert P1.e5_decide(c, f, 1, 101.0, m)[2] == "no 15m momentum"
    c, f, m = world(five([101.5] * 3), e20=101.0)
    assert P1.e5_decide(c, f, 1, 101.0, m)[2] == "no displacement"
    c, f, m = world(five([101.5] * 3), st="consolidation")
    assert P1.e5_decide(c, f, 1, 101.0, m)[2] == "no displacement"


def test_breakout_acceptance_and_mask():
    c, f, m = world(five([101.5] * 3))
    c["C"][1] = 99.6           # close in the lower half
    assert P1.e5_decide(c, f, 1, 101.0, m)[2] == "breakout candle not accepted"
    c, f, m = world(five([101.5] * 3))
    m[2] = False
    assert P1.e5_decide(c, f, 1, 101.0, m)[2] == "masked"


def test_future_values_do_not_matter():
    c, f, m = world(five([101.2, 101.3, 101.4]))
    b, q, _ = P1.e5_decide(c, f, 1, 101.0, m)
    f["C5"][b + 1:] = -5
    c["e5"][2:] = -9
    assert P1.e5_decide(c, f, 1, 101.0, m)[:2] == (b, q)


def test_s1_never_tighter():
    L = np.array([0., 99.0, 0.])
    P = {"X": ({"cx": pd.DataFrame({"L": L})}, None, None, None)}
    out = P1.s1([{"instrument": "X", "opp": "A+1:1:100.00", "I": 99.5},
                 {"instrument": "X", "opp": "A+1:1:100.00", "I": 98.5}], P)
    assert out[0]["I"] == 99.0 and out[0]["I0"] == 99.5
    assert out[1]["I"] == 98.5
