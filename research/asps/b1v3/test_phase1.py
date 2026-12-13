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


# ---------------------------------------------------------------- focused cycle: A1 and the B1 tracker trigger
import focused as FO
import cont


def test_a1_requires_upper_half_close():
    c, f, m = world(five([101.5, 101.6, 101.7]))
    f["H5"][6], f["L5"][6] = 102.0, 101.0          # close 101.5 at exactly mid -> not > 0.5
    f["H5"][7], f["L5"][7] = 101.7, 100.0          # close 101.6 in upper half
    b, q, why = FO.a1_decide(c, f, 1, 101.0, m)
    assert why is None and b == 7
    f["H5"][7], f["L5"][7] = 104.0, 100.0          # 101.6 lower half (0.40)
    f["H5"][8], f["L5"][8] = 105.0, 100.0          # 101.7 lower half (0.34)
    assert FO.a1_decide(c, f, 1, 101.0, m)[2] == "confirmation candle not in upper half"


def _five(h, l, c):
    n = len(c)
    return {"end5": (np.arange(n) + 1) * M5, "H5": np.asarray(h, float), "L5": np.asarray(l, float),
            "C5": np.asarray(c, float), "hi5": None}


def test_b1_tracker_close_through_controlling_lower_high():
    from lab5.structure.common import fractal_idx
    # impulse high 110 (bar 2); swing low 104 (bar 5); lower high 107 (bar 8); close-confirmed lower low
    # below 104 at bar 11 -> protected high = 107; wick above 107 at bar 14, close above at bar 16.
    h = [105, 108, 110, 108, 106, 105, 105.5, 106, 107, 106, 105, 103.5, 103, 103.6, 107.4, 106, 107.6, 107.8]
    l = [103, 106, 108, 106, 104.5, 104, 104.2, 105, 106, 105, 103.6, 102.5, 102, 102.5, 103.5, 104, 105, 106]
    c = [104, 107, 109, 106.5, 105, 104.5, 105, 105.8, 106.5, 105.2, 103.8, 102.9, 102.5, 103.4, 106.9, 105, 107.5, 107]
    f = _five(h, l, c)
    hi, lo = fractal_idx(pd.DataFrame({"high": f["H5"], "low": f["L5"]}), 2)
    f["hi5"] = np.sort(hi)
    T5, sw = cont.segment_tracker(f, np.sort(lo), 0, len(c) - 1)
    inv = [(t["i"], sw[t["ref"]].price) for t in T5.transitions if t["kind"] == "protection_invalidated" and t["d"] == -1]
    assert inv and inv[0] == (16, 107.0)          # the wick at bar 14 (high 107.4, close 106.9) is not a trigger
