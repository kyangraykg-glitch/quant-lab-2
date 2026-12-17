"""Synthetic tests of the V4 exit engine (b1v4.run_portions_v4). No market data.

Covers: flags-off equivalence with the frozen rev.run_portions on random paths, same-minute stop/target conflicts,
the thesis exit (acceptance, reclaim, ignored after TP1, gap label), runner sizing (pending partial closure at the
next open, proportional allocation, protection), overnight gaps, same-minute TP1+TP2, a pending closure coinciding
with a gap, and integer share rounding."""
import types

import numpy as np
import pytest

import b1v4 as V4
import b1v4_rules as BR
import rev

MIN = rev.MIN
SLIP, TT = 0.02, 0.01
CON = types.SimpleNamespace(market_exit_slippage_per_share=SLIP, target_trade_through_per_share=TT)
R = {"session": {"swing_sessions": 2}}


def market(opens, highs, lows, per_session):
    """Minute arrays: sessions of `per_session` minutes; the flat minute is the last minute of each session."""
    n = len(opens)
    t = np.arange(n, dtype=np.int64) * MIN
    sid = np.arange(n) // per_session
    flat = np.array([min((s + 1) * per_session - 1, n - 1) for s in range(sid[-1] + 1)])
    return {"t": t, "open": np.asarray(opens, float), "high": np.asarray(highs, float),
            "low": np.asarray(lows, float), "sid": sid, "flat": flat}


def flat_market(n, px, per_session):
    return market([px] * n, [px + .05] * n, [px - .05] * n, per_session)


class Refs:
    def __init__(self, r15=None, r5=None):
        self.r15, self.r5 = r15, r5

    def ref15(self, kb, t0):
        return (self.r15(t0) if callable(self.r15) else self.r15), None

    def ref5(self, kb, t0):
        return (self.r5(t0) if callable(self.r5) else self.r5), None


def adj(refs, risk, buf=.05):
    return {"refs": refs, "kb": 0, "buf": buf, "cost_R": .04 / risk}


def strip(P):
    return [(p["w"], p["tp"], p["stop"], p["xi"], p["px"], p["why"]) for p in P]


# ----------------------------------------------------------------------- equivalence
@pytest.mark.parametrize("seed", range(200))
def test_flags_off_equals_frozen_run_portions(seed):
    rng = np.random.default_rng(seed)
    n, per = 240, 80
    c = 100 + np.cumsum(rng.normal(0, .08, n))
    o = c + rng.normal(0, .03, n)
    o[per::per] += rng.normal(0, .6, len(o[per::per]))                 # overnight gaps
    h = np.maximum(o, c) + rng.uniform(0, .1, n)
    lo = np.minimum(o, c) - rng.uniform(0, .1, n)
    m = market(o, h, lo, per)
    e = int(rng.integers(0, 30))
    fill = float(o[e])
    stop0 = fill - rng.uniform(.2, 1.0)
    risk = fill - stop0
    k = int(rng.integers(1, 4))
    tps = sorted(fill + rng.uniform(.05, .9, k))
    r15 = (lambda t0, s=rng.uniform(-1, 1): fill + s * risk) if rng.random() < .8 else None
    r5 = (lambda t0, s=rng.uniform(-1, 1): fill + s * risk) if rng.random() < .8 else None
    a = adj(Refs(r15, r5), risk) if rng.random() < .8 else None
    P0, L0 = rev.run_portions(R, m, e, fill, risk, stop0, tps, CON, a)
    P1, L1 = V4.run_portions_v4(R, m, e, fill, risk, stop0, tps, CON, a)
    assert strip(P0) == strip(P1)
    assert [{k: v for k, v in l.items() if k in l0} for l, l0 in zip(L1, L0)] == L0


# ----------------------------------------------------------------------- conflicts and gaps
def test_same_minute_stop_and_target_resolves_as_stop():
    m = flat_market(200, 100, 100)
    m["high"][5], m["low"][5] = 102, 98.9
    P, _ = V4.run_portions_v4(R, m, 0, 100.0, 1.0, 99.0, [101.0], CON)
    assert P[0]["xi"] == 5 and P[0]["why"] == "stop" and P[0]["px"] == pytest.approx(99.0 - SLIP)


def test_overnight_gap_through_stop_fills_at_open():
    m = flat_market(200, 100, 100)
    m["open"][100], m["high"][100], m["low"][100] = 98.0, 98.3, 97.9     # first minute of session 2
    P, _ = V4.run_portions_v4(R, m, 0, 100.0, 1.0, 99.0, [103.0], CON)
    assert P[0]["xi"] == 100 and P[0]["why"] == "stop_gap" and P[0]["px"] == pytest.approx(98.0 - SLIP)


def test_overnight_gap_through_target_fills_at_target():
    m = flat_market(200, 100, 100)
    m["open"][100], m["high"][100], m["low"][100] = 103.5, 103.6, 103.4
    P, _ = V4.run_portions_v4(R, m, 0, 100.0, 1.0, 99.0, [103.0], CON)
    assert P[0]["why"] == "target_gap_capped" and P[0]["px"] == 103.0


def test_same_minute_tp1_and_tp2():
    m = flat_market(300, 100, 150)
    m["high"][10] = 102.5
    P, L = V4.run_portions_v4(R, m, 0, 100.0, 1.0, 99.0, [101.0, 102.0, 104.0], CON,
                              adj(Refs(None, 99.6), 1.0), sizing=True)
    assert [p["why"] for p in P[:2]] == ["target", "target"] and P[0]["xi"] == P[1]["xi"] == 10
    assert L[0]["after"] == "TP1" and L[0]["stop"] == pytest.approx(99.55)
    assert L[1]["after"] == "TP2"


def test_scheduled_flat_exit():
    m = flat_market(200, 100, 100)
    P, _ = V4.run_portions_v4(R, m, 0, 100.0, 1.0, 99.0, [105.0], CON)
    assert P[0]["xi"] == 199 and P[0]["why"] == "scheduled_open"


# ----------------------------------------------------------------------- thesis exit
def thesis(closes, edge=100.0, test=99.85, q=0):
    t15 = np.arange(len(closes), dtype=np.int64) * 15 * MIN
    return {"t15": t15, "C15": np.asarray(closes, float), "q": q, "edge": edge, "test": test}


def test_thesis_exit_on_acceptance_at_next_minute_open():
    m = flat_market(400, 100.2, 200)
    th = thesis([100.3, 100.2, 99.8, 99.9, 100.4] + [100.4] * 20)
    P, _ = V4.run_portions_v4(R, m, 1, 100.2, 1.0, 99.0, [102.0], CON, thesis=th)
    # bar 2 closes <= test (99.85) and bar 3 closes <= edge -> exit at open of minute t15[3] + 1 min
    assert th["signal_bar"] == 3
    assert P[0]["xi"] == 3 * 15 + 1 and P[0]["why"] == "thesis_exit" and P[0]["px"] == pytest.approx(100.2 - SLIP)


def test_thesis_no_exit_on_reclaim():
    m = flat_market(400, 100.2, 200)
    th = thesis([100.3, 100.2, 99.8, 100.1, 100.4] + [100.4] * 20)
    P, _ = V4.run_portions_v4(R, m, 1, 100.2, 1.0, 99.0, [102.0], CON, thesis=th)
    assert th["signal_bar"] is None and P[0]["why"] == "scheduled_open"


def test_thesis_ignored_after_tp1():
    m = flat_market(400, 100.2, 200)
    m["high"][10] = 101.2                                               # TP1 before the signal (minute 46)
    th = thesis([100.3, 100.2, 99.8, 99.9, 100.4] + [100.4] * 20)
    P, _ = V4.run_portions_v4(R, m, 1, 100.2, 1.0, 99.0, [101.0, 103.0], CON, thesis=th)
    assert P[0]["why"] == "target" and P[1]["why"] == "scheduled_open"


def test_thesis_exit_through_stop_labelled_gap():
    m = flat_market(400, 100.2, 200)
    m["open"][46], m["low"][46], m["high"][46] = 98.8, 98.7, 98.9
    th = thesis([100.3, 100.2, 99.8, 99.9, 100.4] + [100.4] * 20)
    P, _ = V4.run_portions_v4(R, m, 1, 100.2, 1.0, 99.0, [102.0], CON, thesis=th)
    assert P[0]["xi"] == 46 and P[0]["why"] == "stop_gap" and P[0]["px"] == pytest.approx(98.8 - SLIP)


def test_thesis_signal_uses_only_bars_after_fill():
    m = flat_market(400, 100.2, 200)
    th = thesis([99.8, 99.9, 100.4] + [100.4] * 20)                     # acceptance before the fill
    P, _ = V4.run_portions_v4(R, m, 40, 100.2, 1.0, 99.0, [102.0], CON, thesis=th)
    assert th["signal_bar"] is None


# ----------------------------------------------------------------------- runner sizing
def sizing_case(sizing, gap=False):
    """TP1 at minute 10 (low 100.6). The 15m reference gives stop 99.40: tighter than 99.0 and below price, but the
    full runner at it is worth 1/3 + 2/3 (99.38 - 100) - 0.04 < 0 = need, so R3 closes the runner; V4 keeps a part."""
    m = flat_market(400, 100.8, 200)
    m["high"][10], m["low"][10] = 101.05, 100.6
    if gap:
        m["open"][11], m["high"][11], m["low"][11] = 99.0, 99.1, 98.9
    risk, fill = 1.0, 100.0
    refs = Refs(99.45, None)                                            # stop 99.40 > 99.0, < 100.6
    return m, V4.run_portions_v4(R, m, 0, fill, risk, 99.0, [101.0, 102.0, 104.0], CON, adj(refs, risk), sizing=sizing)


def test_r3_closes_runner_when_reference_unprotected():
    m, (P, L) = sizing_case(False)
    assert L[0]["stop"] is None
    assert [p["why"] for p in P] == ["target", "runner_closed_no_valid_stop", "runner_closed_no_valid_stop"]
    assert P[1]["xi"] == 11 and P[1]["px"] == pytest.approx(100.8 - SLIP)


def test_runner_sizing_keeps_protected_fraction_and_closes_rest_next_open():
    m, (P, L) = sizing_case(True)
    l = L[0]
    kw, cw = l["kept_w"], l["closed_w"]
    assert 0 < kw < 2 / 3 and kw + cw == pytest.approx(2 / 3)
    assert l["stop"] == pytest.approx(99.40) and l["stop"] > l["prev_stop"] and l["stop"] < m["low"][10]
    realized = (1 / 3) * (101.0 - 100.0)
    val = BR.protected_value(realized, kw, cw, l["stop"], m["low"][10], 100.0, 1.0, SLIP, .04)
    assert val >= 0 - 1e-9 and l["protected_R"] == pytest.approx(val)
    pend = [p for p in P if p.get("pending")]
    assert len(pend) == 2 and all(p["xi"] == 11 and p["why"] == "runner_sized_close"
                                  and p["px"] == pytest.approx(100.8 - SLIP) for p in pend)
    kept = [p for p in P[1:3]]
    ratios = [p["w"] / (p["w"] + q["w"]) for p, q in zip(kept, pend)]
    assert ratios[0] == pytest.approx(ratios[1]) == pytest.approx(kw / (2 / 3))
    assert all(p["stop"] == pytest.approx(99.40) for p in kept)
    assert sum(p["w"] for p in P) == pytest.approx(1.0)
    assert all(p["why"] == "scheduled_open" for p in kept)               # flat market: runners held to the flat


def test_runner_sizing_never_adds_exposure_or_loosens_stop():
    for seed in range(30):
        rng = np.random.default_rng(100 + seed)
        ml, s = 100 + rng.uniform(0, 1), 99 + rng.uniform(-.5, 1.5)
        d = BR.runner_decision([("15m", s + .05), ("5m", None)], 99.0, ml, .05, rng.uniform(0, .5), 2 / 3, 100.0, 1.0,
                               SLIP, .04, 0.0, BR.Flags.v4())
        assert d["keep_w"] <= 2 / 3 + 1e-12
        if d["stop"] is not None:
            assert d["stop"] > 99.0 and d["stop"] < ml


def test_pending_closure_coinciding_with_gap():
    m, (P, L) = sizing_case(True, gap=True)
    pend = [p for p in P if p.get("pending")]
    kept = P[1:3]
    assert all(p["xi"] == 11 and p["why"] == "runner_sized_close" and p["px"] == pytest.approx(99.0 - SLIP) for p in pend)
    assert all(p["xi"] == 11 and p["why"] == "stop_gap" and p["px"] == pytest.approx(99.0 - SLIP) for p in kept)
    assert sum(p["w"] for p in P) == pytest.approx(1.0)


def test_tp2_after_sizing_uses_realized_proceeds():
    m = flat_market(400, 100.8, 200)
    m["high"][10], m["low"][10] = 101.05, 100.6
    m["high"][30], m["low"][30] = 102.2, 101.6
    refs = Refs(lambda t0: 99.45 if t0 < 30 * MIN else 101.0, None)
    P, L = V4.run_portions_v4(R, m, 0, 100.0, 1.0, 99.0, [101.0, 102.0, 104.0], CON, adj(refs, 1.0), sizing=True)
    l2 = L[1]
    assert l2["after"] == "TP2"
    done = [p for p in P if p["xi"] is not None and p["xi"] <= 30]
    realized = sum(p["w"] * (p["px"] - 100.0) / 1.0 for p in done)
    assert l2["realized_R"] == pytest.approx(realized)                   # TP1, the sized close and TP2 proceeds
    assert l2["stop"] == pytest.approx(100.95) and P[2]["stop"] == pytest.approx(100.95)


# ----------------------------------------------------------------------- integer rounding
def test_integer_share_rounding_never_exceeds_plan():
    assert BR.shares(1 / 3, 10) == 3
    assert BR.shares(0.2999999999, 10) == 3                             # tolerance for floating representation
    assert BR.shares(0.29, 10) == 2
    assert BR.shares(0.05, 10) == 0                                     # no fractional runner
    for q0 in range(1, 200):
        for w in (1 / 3, .5, .17, .41):
            assert BR.shares(w, q0) <= w * q0 + 1e-6


def test_fill_beyond_stop_unwinds_at_next_open_identically():
    m = flat_market(200, 100, 100)
    m["open"][4] = 98.7
    for th in (None, thesis([100.3, 99.8, 99.9] + [100] * 20)):
        P, L = V4.run_portions_v4(R, m, 3, 98.9, 1.0, 99.0, [101.0, 102.0], CON, adj(Refs(99.5), 1.0), th, sizing=True)
        P0, _ = rev.run_portions(R, m, 3, 98.9, 1.0, 99.0, [101.0, 102.0], CON, adj(Refs(99.5), 1.0))
        assert strip(P) == strip(P0) and not L
        assert all(p["why"] == "fill_beyond_stop_unwind" and p["xi"] == 4 and p["px"] == pytest.approx(98.7 - SLIP) for p in P)
