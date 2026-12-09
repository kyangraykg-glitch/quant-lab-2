"""Exit rules on hand-made minute paths (docs/rules.md section 7)."""
import numpy as np

from lab2.exits import A, B, C, D, simulate


def path(rows, per_bar=3):
    """rows: list of (o, h, l, c) minutes; every `per_bar` minutes form one '15m' bar."""
    a = np.array(rows, float)
    n = len(a)
    m15 = np.arange(n) // per_bar
    nb = m15[-1] + 1
    b_m0 = np.arange(nb) * per_bar
    b_m1 = np.minimum(b_m0 + per_bar, n)
    b_close = np.array([a[b_m1[i] - 1, 3] for i in range(nb)])
    b_low = np.array([a[b_m0[i]:b_m1[i], 2].min() for i in range(nb)])
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3], m15, b_close, b_low, b_m0, b_m1


def run(rows, kind, E=100.0, stop=99.0, T=102.0, ts=None, mode=0, per_bar=3):
    p = path(rows, per_bar)
    ts = len(rows) if ts is None else ts
    return simulate(*p, 0, E, stop, T, kind, ts, mode)


FLAT = (100, 100.2, 99.8, 100)


def test_stop_and_target_and_gap():
    assert run([FLAT, (100, 100.1, 98.9, 99)], A)[:4][0] == -1.0          # stop at the stop
    assert run([FLAT, (100, 102.5, 99.5, 102)], A)[0] == 2.0               # target at T
    assert run([FLAT, (98.5, 98.6, 98.0, 98.2)], A)[0] == -1.5             # gap: fill at the open
    assert np.isclose(run([FLAT, (102.4, 102.6, 102.0, 102.2)], A)[0], 2.4)  # gap above target: open


def test_stop_first_when_both_in_one_minute():
    pnl, *_ , reason, mfe, mae, fe = run([FLAT, (100, 102.5, 98.5, 100)], A)
    assert pnl == -1.0 and reason == 1


def test_time_stop_open_and_close():
    rows = [FLAT] * 6
    assert run(rows, A, ts=4, mode=0)[3] == 4
    pnl, lm, ac, reason, *_ = run(rows, A, ts=4, mode=1)
    assert reason == 4 and ac == 1 and lm == 3


def test_breakeven_variant():
    rows = [FLAT, (100, 101.1, 100.5, 101), (100.8, 100.9, 99.9, 100.2), FLAT]
    pnl, lm, ac, reason, *_ = run(rows, D)
    assert pnl == 0.0 and reason == 5 and lm == 2


def test_runner_trails_after_target():
    # bar0: minutes 0-2 below T; bar1 touches T and closes high; bar2 closes below bar1's low
    rows = [FLAT, FLAT, FLAT,
            (101, 102.2, 101.5, 102.0), (102, 102.4, 101.8, 102.3), (102.3, 102.5, 102.1, 102.4),
            (102.4, 102.5, 101.0, 101.2), (101.2, 101.3, 100.95, 101.0), (101, 101.1, 100.95, 100.98),
            (100.9, 101.0, 100.8, 100.9), FLAT, FLAT]
    pB, lmB, _, rB, *_ = run(rows, B)
    assert rB == 3 and lmB == 9 and np.isclose(pB, 0.9)                  # exit at bar3 open
    pA = run(rows, A)[0]
    assert pA == 2.0
    pC, *_ , rC, _, _, feC = run(rows, C)
    assert rC == 3 and np.isclose(pC, 0.5 * 2.0 + 0.5 * 0.9) and feC == 3
