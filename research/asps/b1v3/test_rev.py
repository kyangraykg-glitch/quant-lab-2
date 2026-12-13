"""Synthetic tests: targets, frozen-exit equivalence, stop activation timing, never loosening, fallback closure."""
from types import SimpleNamespace

import numpy as np

import rev

CON = SimpleNamespace(market_exit_slippage_per_share=.02, target_trade_through_per_share=.01,
                      stress_round_trip_per_share=.04, entry_latency_minutes=1)
R = {"session": {"swing_sessions": 1}}


def world(o, h, l):
    n = len(o)
    return {"t": np.arange(n, dtype=np.int64) * rev.MIN, "open": np.array(o, float), "high": np.array(h, float),
            "low": np.array(l, float), "close": np.array(o, float), "sid": np.zeros(n, int), "flat": np.array([n - 1])}


class Stub:
    def __init__(self, r15=None, r5=None):
        self.r15, self.r5 = r15, r5

    def ref15(self, kb, t0):
        v = self.r15(t0) if callable(self.r15) else self.r15
        return (v, 0) if v is not None else (None, None)

    def ref5(self, kb, t0):
        return (self.r5, "5m") if self.r5 is not None else (None, None)


def test_targets():
    Z = np.array([[100.5, 100.8, 3, 1], [101.6, 101.9, 1, 1], [102.0, 102.5, 2, 1], [102.3, 102.4, 2, 1], [103.0, 103.2, 2, 1]])
    assert rev.targets_for(Z, 101.0, 2, 3) == [101.0, 102.0, 103.0]     # TP3 beyond the far edge of TP2's area
    assert rev.targets_for(Z, 101.0, 2, 2) == [101.0, 102.0]
    assert rev.targets_for(Z[:2], 101.0, 2, 3) == [101.0]


def test_equivalence_with_frozen_exit_per_leg():
    import model as F
    m = world([100, 100.2, 100.5, 101.3, 101.0, 100.8, 102.2, 101.0, 100.5, 100.0],
              [100.1, 100.6, 101.2, 101.4, 101.2, 101.0, 102.3, 101.1, 100.6, 100.1],
              [99.9, 100.1, 100.4, 101.0, 100.7, 100.6, 101.8, 100.4, 99.4, 99.9])
    tps = [101.0, 102.0]
    P, log = rev.run_portions(R, m, 0, 100.0, 1.0, 99.0, tps, CON)
    X = {"cx": {"t": _S(np.array([10**20])), "al15": _S(np.zeros(1, int))}}
    for p, tp in zip(P, tps):
        xi, px, why = F.evaluate_exit(R, X, m, 0, 100.0, {"stop": 99.0, "target": tp}, CON)
        assert (p["xi"], p["px"], p["why"]) == (xi, px, why)
    assert not log


class _S:
    def __init__(self, a):
        self.a = a

    def to_numpy(self):
        return self.a


def test_stop_raised_only_from_next_minute_and_fallback():
    # TP1 (101) fills at minute 2 (low 100.45); the raised stop 100.4 is active from minute 3 and is hit there.
    m = world([100, 100.5, 100.9, 100.6, 100.6], [100.2, 100.8, 101.2, 100.8, 100.7], [99.9, 100.4, 100.45, 100.35, 100.5])
    adj = {"refs": Stub(100.45), "kb": 0, "buf": .05, "cost_R": .04}
    P, log = rev.run_portions(R, m, 0, 100.0, 1.0, 99.0, [101.0, 102.0], CON, adj)
    assert P[0]["why"] == "target" and P[0]["xi"] == 2
    assert log[0]["source"] == "15m" and abs(log[0]["stop"] - 100.4) < 1e-12
    assert P[1]["why"] == "stop" and P[1]["xi"] == 3 and abs(P[1]["px"] - 100.38) < 1e-12
    # no valid reference -> the runner closes at the next open
    P, log = rev.run_portions(R, m, 0, 100.0, 1.0, 99.0, [101.0, 102.0], CON, {**adj, "refs": Stub(None, None)})
    assert P[1]["why"] == "runner_closed_no_valid_stop" and P[1]["xi"] == 3 and abs(P[1]["px"] - 100.58) < 1e-12
    # a reference at or above the TP1-minute low is not executable: 15m fails, 5m used
    P, log = rev.run_portions(R, m, 0, 100.0, 1.0, 99.0, [101.0, 102.0], CON, {**adj, "refs": Stub(100.5, 100.2)})
    assert log[0]["source"] == "5m" and abs(log[0]["stop"] - 100.15) < 1e-12


def test_tp3_must_tighten_after_tp2_or_close():
    # TP1 at minute 1, TP2 at minute 2; the 15m reference does not move -> TP3 closes at minute 3's open.
    m = world([100, 100.8, 101.6, 101.5, 101.4], [100.2, 101.2, 102.2, 101.6, 101.5], [99.9, 100.7, 101.4, 101.3, 101.2])
    adj = {"refs": Stub(100.5), "kb": 0, "buf": .05, "cost_R": .04}
    P, log = rev.run_portions(R, m, 0, 100.0, 1.0, 99.0, [101.0, 102.0, 103.0], CON, adj)
    assert [p["why"] for p in P] == ["target", "target", "runner_closed_no_valid_stop"] and P[2]["xi"] == 3
    assert log[1]["after"] == "TP2" and log[1]["stop"] is None
    # a higher reference after TP2 -> TP3 stop raised (never loosened) and protected profit increases
    adj2 = {**adj, "refs": Stub(lambda t0: 100.5 if t0 < 2 * rev.MIN else 101.0)}
    P, log = rev.run_portions(R, m, 0, 100.0, 1.0, 99.0, [101.0, 102.0, 103.0], CON, adj2)
    assert abs(log[1]["stop"] - 100.95) < 1e-12 and log[1]["protected_R"] > log[0]["protected_R"]
    assert P[2]["why"] == "scheduled_open"


def test_stop_priority_same_minute_and_portions_sum():
    m = world([100, 100.5, 100.5], [100.2, 101.5, 100.6], [99.9, 98.9, 100.4])      # minute 1 touches stop and TP1
    P, _ = rev.run_portions(R, m, 0, 100.0, 1.0, 99.0, [101.0, 102.0, 103.0], CON,
                            {"refs": Stub(100.5), "kb": 0, "buf": .05, "cost_R": .04})
    assert all(p["why"] == "stop" and p["xi"] == 1 for p in P)
    assert abs(sum(p["w"] for p in P) - 1) < 1e-12
