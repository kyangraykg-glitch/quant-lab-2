import numpy as np
import pandas as pd

import h2
from model import Contract, MIN
from scripts.strategy_v2 import rules

C = Contract(1, .02, .02, .02, .01, .02, .04)
B = 15 * MIN


def synthetic(probe_close=100.3, reject=True):
    """60 15m bars. Swings: H 110 (bar 5), L 100 (bar 15), H 109.5 (bar 25), L 100.4 (bar 35),
    each confirmed 2 bars after its extreme. Price drifts mid-range, probes the lower band at
    bar 45 and recovers at bar 46."""
    n = 60
    t = np.arange(1, n + 1, dtype=np.int64) * B
    C_ = np.full(n, 105.0)
    C_[44] = 104.0
    C_[45] = probe_close
    C_[46] = 101.2 if reject else 100.6
    O_ = C_.copy()
    O_[46] = 100.5
    H_ = C_ + .1
    L_ = C_ - .1
    L_[45] = 100.1
    L_[46] = 100.4
    df = pd.DataFrame(dict(t=t, session=pd.Timestamp("2020-01-02"), O=O_, H=H_, L=L_, C=C_, A=1.0,
                           st4h="neutral", al1h=0, last=False))
    sw = [(1, 110., 5), (-1, 100., 15), (1, 109.5, 25), (-1, 100.4, 35)]
    major = pd.DataFrame({"type": [s[0] for s in sw], "price": [s[1] for s in sw],
                          "e": [t[s[2]] for s in sw], "c": [t[s[2] + 2] for s in sw]})
    zones = [np.array([[100.0, 100.4, 2, 1], [109.5, 110.0, 2, 1]])] * n
    X = {"cx": df, "zones": zones, "raw": {"major": major}}
    tm = np.arange(0, n * 15 + 400, dtype=np.int64) * MIN
    m = {"t": tm, "su": pd.Index([pd.Timestamp("2020-01-02")]), "flat": np.array([len(tm) - 1]), "sid": np.zeros(len(tm), int)}
    return X, m


def test_box_classification():
    X, _ = synthetic()
    sw = [(1, 110., X["cx"].t[5], 0), (-1, 100., X["cx"].t[15], 0), (1, 109.5, X["cx"].t[25], 0), (-1, 100.4, X["cx"].t[35], 0)]
    assert h2.classify(sw, X["cx"], 40, 1.0)[0] == "range"
    up = [(1, 110., X["cx"].t[5], 0), (-1, 100., X["cx"].t[15], 0), (1, 114., X["cx"].t[25], 0), (-1, 104., X["cx"].t[35], 0)]
    assert h2.classify(up, X["cx"], 40, 1.0)[0] == "trend_up"
    mixed = [(1, 110., X["cx"].t[5], 0), (-1, 100., X["cx"].t[15], 0), (1, 109.5, X["cx"].t[25], 0), (-1, 104., X["cx"].t[35], 0)]
    assert h2.classify(mixed, X["cx"], 40, 1.0)[0] == "transition"
    assert h2.classify(sw, X["cx"], 40, 4.0)[0] == "range_too_narrow"
    X["cx"].loc[40, ["st4h", "al1h"]] = ["bullish", 1]
    assert h2.classify(sw, X["cx"], 40, 1.0)[0] == "correction_in_trend"


def test_recognition_sequence_on_a_hand_built_range():
    X, m = synthetic()
    mask = np.ones(len(X["cx"]), bool)
    labels, ranges, inter = h2.recognize(rules(), X, m, mask, "SYN", C)
    assert [l["label"] for l in labels] == ["range"]
    assert labels[0]["q"] == 37  # established when the 4th swing is confirmed
    assert len(ranges) == 1 and ranges[0]["lo"] == 100.0 and ranges[0]["hi"] == 110.0
    lower = [e for e in inter if e["d"] == 1]
    assert len(lower) == 1 and lower[0]["start_q"] == 45 and lower[0]["end"] == "rejection" and lower[0]["reject_q"] == 46
    assert lower[0]["probe"] == 100.1


def test_no_rejection_without_recovery_close():
    X, m = synthetic(reject=False)
    _, _, inter = h2.recognize(rules(), X, m, np.ones(len(X["cx"]), bool), "SYN", C)
    assert all(e.get("end") != "rejection" for e in inter)


def test_close_beyond_boundary_invalidates():
    X, m = synthetic(probe_close=99.6)   # 99.6 < 100 - 0.25 ATR
    _, ranges, inter = h2.recognize(rules(), X, m, np.ones(len(X["cx"]), bool), "SYN", C)
    assert ranges[0]["end"] == "close beyond boundary" and ranges[0]["end_q"] == 45
    assert inter == [] or inter[0]["end"] == "range invalidated"


def test_plan_structural_stop_and_target():
    R = rules()
    r = dict(atr=1.0, trigger_close=101.2, range_lo=100.0, probe=99.9, mid=105.0, band_hi=100.65)
    p, why = h2.plan(R, np.array([[103.0, 103.2, 2, 1], [102.0, 102.1, 1, 1]]), r, C)
    assert why is None
    assert abs(p["stop"] - (99.9 - .05)) < 1e-12 and abs(p["risk"] - (101.22 - 99.85)) < 1e-12
    assert p["target"] == 103.0 and p["target_source"] == "zone"
    assert abs(p["limit"] - (101.2 + .25 * (103.0 - 101.22))) < 1e-12
    p, why = h2.plan(R, np.empty((0, 4)), {**r, "mid": 101.6}, C)
    assert why == "target under 0.5R"
