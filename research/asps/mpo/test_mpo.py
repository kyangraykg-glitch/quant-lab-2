import numpy as np
import pandas as pd

import mpo as M
from model import Contract, MIN
from scripts.strategy_v2 import rules

C = Contract(1, .02, .02, .02, .01, .02, .04)
B = 15 * MIN
K = 20


def synthetic(sign=1, deteriorate=False, open_after=101.0):
    n = 40
    O = np.full(n, 104.0); H = np.full(n, 104.2); L = np.full(n, 103.8); Cl = np.full(n, 104.0)
    path = {16: (104.0, 104.1, 102.9, 103.0), 17: (103.0, 103.1, 102.4, 102.5), 18: (102.5, 102.6, 101.9, 102.0),
            19: (102.0, 102.1, 101.6, 101.7), 20: (101.7, 101.8, 100.3, 100.9)}
    for k in range(21, n):
        O[k], H[k], L[k], Cl[k] = 101.0, 101.2, 100.95, 101.1
    if deteriorate:                               # bar 22 closes below bar 21's low, in the lower half of its range
        path[22] = (101.1, 101.15, 100.8, 100.85)
    for k, v in path.items():
        O[k], H[k], L[k], Cl[k] = v
    if sign < 0:
        O, H, L, Cl = 200 - O, 200 - L, 200 - H, 200 - Cl
    t0 = pd.Timestamp("2020-01-02 11:00Z").value
    t = t0 + np.arange(n, dtype=np.int64) * B
    cx = pd.DataFrame(dict(t=t, session=pd.Timestamp("2020-01-02"), O=O, H=H, L=L, C=Cl, A=2.0, last=np.zeros(n, bool),
                           st1h="neutral", al1h=0, ema1h="mixed", st4h="neutral", hi1h=np.nan, lo1h=np.nan, hi4h=np.nan,
                           lo4h=np.nan, PDH=np.nan, PDL=np.nan, PWH=np.nan, PWL=np.nan))
    zl = np.array([[100.0, 100.5, 2, 1], [103.0, 103.2, 2, 1], [106.0, 106.2, 2, 1]])
    if sign < 0:
        zl = np.array([[200 - z[1], 200 - z[0], z[2], z[3]] for z in zl])
    X = {"cx": cx, "zones": [zl] * n, "frac": {1: (np.array([], int),) * 3, -1: (np.array([], int),) * 3}, "scode": np.zeros(n, int)}
    tm = t0 - 20 * B + np.arange(0, 2000, dtype=np.int64) * MIN
    dec = int(t[K])
    px = np.where(tm <= dec, 101.7, open_after)
    hi_ = px + .01
    if not deteriorate:
        hi_ = np.where(tm >= dec + 30 * MIN, 101.70, hi_)       # +1R (101.64) traded through
        hi_ = np.where(tm >= dec + 90 * MIN, 103.05, hi_)       # T (103) traded through
    lo_ = px - .01
    if sign < 0:
        px, hi_, lo_ = 200 - px, 200 - lo_, 200 - hi_
    m = {"t": tm, "su": pd.Index([pd.Timestamp("2020-01-02"), pd.Timestamp("2020-01-03")]),
         "flat": np.array([999, 1999]), "sid": (np.arange(2000) >= 1000).astype(int),
         "open": px, "high": hi_, "low": lo_, "close": px}
    return {"X": X, "m": m, "mask": np.ones(n, bool)}


def setups(D, sign=1):
    return [e for e in M.recognize(rules(), D, "SYN", C) if e["d"] == sign and e["stage"] == "qualified"]


def test_recognition_geometry_and_plan():
    out = setups(synthetic())
    assert len(out) == 1
    e = out[0]
    assert e["k"] == K and e["stage"] == "qualified"
    assert abs(e["stopN"] - 100.2) < 1e-12 and abs(e["risk0"] - .7) < 1e-12 and abs(e["rho"] - .72) < 1e-12
    assert e["TN"] == 103.0 and abs(e["p1N"] - 101.64) < 1e-12 and e["runnerN"] == 103.0 and e["runner_src"] == "area"
    assert abs(e["capN"] - min(100.9 + .25 * .72, 100.9 + .25 * (103 - 100.92), (103 + 100.2) / 2)) < 1e-12
    assert abs(e["close_loc"] - (100.9 - 100.3) / 1.5) < 1e-12
    assert abs(e["approach_speed_atr_per_bar"] - (103.0 - 100.9) / 8) < 1e-12


def test_three_policies_same_fill_and_short_mirror():
    res = {}
    for sign in (1, -1):
        D = synthetic(sign)
        dec = setups(D, sign)
        ex = M.run_all(rules(), {"SYN": D}, dec, C)
        trs = {p: M.book(rules(), dec, ex, p, True)[0].iloc[0] for p in M.POLICIES}
        off = 0.0 if sign > 0 else -200.0
        for p, r in trs.items():
            assert r.fill_ns - r.t == MIN and abs(r.fillN - (101.02 + off)) < 1e-9
        a, b, c = trs["A"], trs["B"], trs["C"]
        assert a.why1 == "target" and abs(a.exit1N - (103 + off)) < 1e-9
        assert b.why1 == "target" and abs(b.exit1N - (101.64 + off)) < 1e-9 and abs(b.exit2N - (103 + off)) < 1e-9
        assert c.R == a.R and c.why1 == "target"
        res[sign] = (a.R, b.R, c.R)
    assert np.allclose(res[1], res[-1])
    assert abs(res[1][0] - (103 - 101.02) / .72) < 1e-9
    assert abs(res[1][1] - (.5 * (101.64 - 101.02) + .5 * (103 - 101.02)) / .72) < 1e-9


def test_pressure_exit_next_minute():
    D = synthetic(deteriorate=True)
    dec = setups(D)
    ex = M.run_all(rules(), {"SYN": D}, dec, C)
    c = M.book(rules(), dec, ex, "C", True)[0].iloc[0]
    a = M.book(rules(), dec, ex, "A", True)[0].iloc[0]
    t22 = int(D["X"]["cx"].t.iat[22])
    assert c.why1 == "pressure_exit" and int(D["m"]["t"][c.x1]) == t22 + MIN
    assert abs(c.exit1N - (101.0 - .02)) < 1e-9
    assert a.why1 == "horizon_exit"


def test_cancel_above_cap_and_below_floor():
    for px, state in ((101.2, "order_canceled_above_cap"), (100.55, "fill_below_cost_floor")):
        D = synthetic(open_after=px)
        dec = setups(D)
        ex = M.run_all(rules(), {"SYN": D}, dec, C)
        tr, ev = M.book(rules(), dec, ex, "A", True)
        assert len(tr) == 0 and (ev.state == state).sum() == 1


def test_screen_reproduces_committed_counts():
    import feasibility
    scr, ids, _ = feasibility.screen_from_csv()
    assert scr["n"] == 1244 and scr["by_symbol"] == {"SPY": 476, "QQQ": 422, "IWM": 346}
    assert scr["by_side"] == {"long": 685, "short": 559}
    assert round(scr["same_session_mfe_reaching_1R"], 3) == .644 and round(scr["same_session_mfe_reaching_opposing_area"], 3) == .275


def test_report_and_random_benchmark_run_on_synthetic():
    import run_mpo
    D = synthetic()
    dec = setups(D)
    ex = M.run_all(rules(), {"SYN": D}, dec, C)
    tr, ev = M.book(rules(), dec, ex, "B", False)
    tr = pd.concat([tr] * 12, ignore_index=True)
    tr["id"] = [f"x{i}" for i in range(len(tr))]
    rep, x = run_mpo.report(rules(), {"SYN": D}, tr, ev, C, .05 / 3)
    assert rep["trades"] == 12
    rb = run_mpo.random_benchmark(rules(), {"SYN": D}, x.iloc[:1], C, "B", {"seed": 1, "replications": 20, "pool_bars": 4}, .05 / 3)
    assert rb["setups_compared"] + rb["setups_without_pool"] == 1
