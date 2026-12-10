import numpy as np
import pandas as pd

import h1
import strategy_a as A
from lab5.structure.common import fractal_idx
from model import Contract, MIN
from scripts.strategy_v2 import rules

C = Contract(1, .02, .02, .02, .01, .02, .04)
B = 15 * MIN
NAN = np.nan


def bars():
    n = 40
    O = np.full(n, 104.0); H = np.full(n, 104.2); L = np.full(n, 103.8); Cl = np.full(n, 104.0)
    path = {16: (104.0, 103.0, 102.0, 102.2), 17: (102.2, 102.3, 101.5, 101.6), 18: (101.6, 103.2, 101.5, 102.8),
            19: (102.8, 102.9, 101.6, 101.7), 20: (101.7, 101.8, 100.9, 101.0), 21: (101.0, 101.1, 100.3, 100.4),
            22: (100.4, 100.6, 100.1, 100.5), 23: (100.5, 101.2, 100.4, 101.1), 24: (101.1, 103.5, 101.0, 103.4)}
    for k, v in path.items():
        O[k], H[k], L[k], Cl[k] = v
    for k in range(25, n):
        O[k] = H[k] = L[k] = Cl[k] = 103.4
        H[k] += .05; L[k] -= .05
    return O, H, L, Cl


def synthetic(sign=1):
    O, H, L, Cl = bars()
    f = (lambda x: x) if sign > 0 else (lambda x: 200 - x)
    if sign < 0:
        O, H, L, Cl = 200 - O, 200 - L, 200 - H, 200 - Cl
    n = len(O)
    t0 = pd.Timestamp("2020-01-02 11:00Z").value
    t = t0 + np.arange(n, dtype=np.int64) * B
    last = np.zeros(n, bool)
    cx = pd.DataFrame(dict(t=t, session=pd.Timestamp("2020-01-02"), O=O, H=H, L=L, C=Cl, A=2.0, last=last,
                           st1h="bullish" if sign > 0 else "bearish", al1h=sign, ema1h="aligned", st4h="neutral",
                           hi1h=f(107.0) if sign > 0 else NAN, lo1h=NAN if sign > 0 else f(107.0),
                           hi4h=NAN, lo4h=NAN, PDH=NAN, PDL=NAN, PWH=NAN, PWL=NAN))
    zl = np.array([[100.0, 100.5, 2, 1], [106.0, 106.2, 2, 1]])
    if sign < 0:
        zl = np.array([[200 - 106.2, 200 - 106.0, 2, 1], [99.5, 100.0, 2, 1]])
    hi, lo = fractal_idx(pd.DataFrame({"high": H, "low": L}), 2)
    X = {"cx": cx, "zones": [zl] * n, "frac": {1: (hi, hi + 2, H[hi]), -1: (lo, lo + 2, L[lo])}, "scode": np.zeros(n, int)}
    # two sessions of minutes: price 103.6 after the decision, 106.05 at +60 min, 107.05 at +120 min
    tm = t0 - 20 * B + np.arange(0, 2000, dtype=np.int64) * MIN
    dec = int(t[24])
    px = np.where(tm <= dec, 103.4, 103.6)
    hi_ = np.where(tm >= dec + 60 * MIN, 106.05, px + .01)
    hi_ = np.where(tm >= dec + 120 * MIN, 107.05, hi_)
    lo_ = px - .01
    if sign < 0:
        px, hi_, lo_ = 200 - px, 200 - lo_, 200 - hi_
    m = {"t": tm, "su": pd.Index([pd.Timestamp("2020-01-02"), pd.Timestamp("2020-01-03")]),
         "flat": np.array([999, 1999]), "sid": (np.arange(2000) >= 1000).astype(int),
         "open": px, "high": hi_, "low": lo_, "close": px}
    return {"X": X, "m": m, "mask": np.ones(n, bool)}


def test_recognition_and_plan():
    D = synthetic()
    out = A.recognize(rules(), D, "SYN", C)
    longs = [e for e in out if e["d"] == 1]
    assert len(longs) == 1
    e = longs[0]
    assert (e["k"], e["decision_q"], e["extreme_q"], e["pivot_q"]) == (21, 24, 22, 18)
    assert e["with_trend"] and e["stage"] == "qualified"
    assert abs(e["stopN"] - 100.0) < 1e-12 and abs(e["rho"] - 3.42) < 1e-12
    assert e["tp1N"] == 106.0 and e["runnerN"] == 107.0
    assert abs(e["capN"] - (103.4 + min(.25 * 3.42, .25 * (106 - 103.42)))) < 1e-12


def test_execution_two_legs_and_short_mirror():
    res = {}
    for sign in (1, -1):
        D = synthetic(sign)
        dec = [e for e in A.recognize(rules(), D, "SYN", C) if e["d"] == sign]
        tr, ev = A.replay(rules(), {"SYN": D}, dec, C, portfolio=True)
        assert len(tr) == 1
        r = tr.iloc[0]
        off = 0.0 if sign > 0 else -200.0           # side-normalised prices of the mirror are x - 200
        assert r.fill_ns - r.t == MIN and abs(r.fillN - (103.62 + off)) < 1e-9
        assert r.why1 == "target" and abs(r.exit1N - (106.0 + off)) < 1e-9
        assert r.why2 == "target" and abs(r.exit2N - (107.0 + off)) < 1e-9
        res[sign] = (r.R1, r.R2, r.R)
    assert np.allclose(res[1], res[-1])
    assert abs(res[1][2] - (.5 * (106 - 103.62) + .5 * (107 - 103.62)) / 3.42) < 1e-9


def test_leg_exit_equals_frozen_same_session_bracket():
    rng = np.random.default_rng(1)
    n = 600
    px = 100 + np.cumsum(rng.normal(0, .05, n))
    m = {"t": np.arange(n, dtype=np.int64) * MIN, "open": px, "high": px + rng.uniform(0, .1, n),
         "low": px - rng.uniform(0, .1, n), "close": px, "sid": np.zeros(n, int), "flat": np.array([n - 2])}
    for e in range(0, 400, 7):
        fill = px[e] + .02
        plan = {"stop": fill - .5, "target": fill + .6}
        a = h1.exit_same_session(rules(), None, m, e, fill, plan, C)
        b = A.leg_exit(m, e, n - 2, fill, plan["stop"], plan["target"], C)
        assert a[0] == b[0] and a[1] == b[1]


def test_cancel_above_cap():
    D = synthetic()
    D["m"]["open"] = np.where(D["m"]["t"] <= int(D["X"]["cx"].t.iat[24]), 103.4, 104.2)
    dec = [e for e in A.recognize(rules(), D, "SYN", C) if e["d"] == 1]
    tr, ev = A.replay(rules(), {"SYN": D}, dec, C, portfolio=True)
    assert len(tr) == 0 and (ev.state == "order_canceled").sum() == 1


def test_report_and_random_benchmark_run_on_synthetic():
    import run_a
    D = synthetic()
    dec = A.recognize(rules(), D, "SYN", C)
    tr, ev = A.replay(rules(), {"SYN": D}, dec, C, portfolio=True)
    tr = pd.concat([tr] * 12, ignore_index=True)          # enough rows for the bootstrap
    tr["id"] = [f"x{i}" for i in range(len(tr))]
    rep, x = run_a.report(rules(), {"SYN": D}, tr, ev, C)
    assert rep["trades"] == 12 and abs(rep["partial_contribution_net_R"] + rep["runner_contribution_net_R"] - rep["net_R"]) < 1e-9
    rb = run_a.random_benchmark(rules(), {"SYN": D}, x.iloc[:1], dec, C, {"seed": 1, "replications": 20})
    assert rb["trades_compared"] + rb["trades_without_pool"] == 1
