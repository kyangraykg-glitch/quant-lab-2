"""A2 analysis functions on synthetic data; the guard refuses real data before the freeze."""
import numpy as np
import pandas as pd
import pytest

from lab5 import analysis_a2 as an
from lab5 import config as c5
from lab5 import outcomes as oc

CFG = c5.load()


def m1(n=780, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2020-01-02 14:30", periods=n, freq="1min", tz="UTC")
    c = 100 + np.cumsum(rng.normal(0, 0.05, n))
    o = np.r_[100, c[:-1]] + rng.normal(0, 0.01, n)
    h = np.maximum(o, c) + 0.02; l = np.minimum(o, c) - 0.02
    sess = np.repeat(pd.date_range("2020-01-02", periods=2), n // 2)
    return pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "session": sess}, index=idx)


def test_guard_refuses_real_data_before_freeze(monkeypatch):
    monkeypatch.setattr(oc, "_frozen", lambda cfg: False)   # the lock is open since the run; simulate pre-freeze
    with pytest.raises(oc.OutcomeRefused):
        an.o60(CFG, pd.DataFrame({"close": [1.0], "atr": [1.0], "session": [0]}), np.array([0]), np.array([1]), "real")


def test_passage_matches_reference_first_passage():
    m = m1()
    sess = pd.factorize(m["session"])[0]
    rng = np.random.default_rng(1)
    for _ in range(60):
        i = int(rng.integers(0, 700)); d = int(rng.choice([1, -1]))
        e = m["open"].iat[i]
        sp, tg = e - d * rng.uniform(0.05, 0.4), e + d * rng.uniform(0.05, 0.6)
        got = an.passage(CFG, m, np.array([m.index[i].value]), np.array([d]), np.array([sp]), np.array([tg]), "synthetic", 2).iloc[0]
        ref = oc.first_passage(CFG, m["open"].to_numpy(), m["high"].to_numpy(), m["low"].to_numpy(), sess, i, d, sp, tg, 2, "synthetic")
        assert got["status"] == ref.status
        if ref.fill is not None:
            assert got["R"] == pytest.approx((ref.fill - e) * d / ((e - sp) * d))
            assert bool(got["ambiguous"]) == ref.ambiguous and bool(got["gap"]) == ref.gap


def test_entry_is_next_open_not_touch_price():
    m = m1()
    t = m.index[100].value                                    # decision at a close = start of the next bar
    r = an.passage(CFG, m, np.array([t]), np.array([1]), np.array([m["open"].iat[100] - 0.2]),
                   np.array([m["open"].iat[100] + 0.3]), "synthetic", 1)
    assert r["status"].iat[0] in ("stop", "target", "unresolved")
    r2 = an.passage(CFG, m, np.array([t]), np.array([1]), np.array([m["open"].iat[100] + 0.01]),
                    np.array([m["open"].iat[100] + 0.3]), "synthetic", 1)
    assert r2["status"].iat[0] == "entry_beyond"             # stop already crossed at the fill: no trade


def test_o60_session_cut_and_direction():
    b = pd.DataFrame({"close": [1.0, 2, 3, 4, 5, 6, 7], "atr": 1.0, "session": [0, 0, 0, 0, 0, 1, 1]})
    v = an.o60(CFG, b, np.array([0, 3, 4, 5]), np.array([1, -1, 1, 1]), "synthetic")
    assert v[0] == 4 and v[1] == -1 and np.isnan(v[2]) and v[3] == 1


def test_delta_holm_verdicts():
    pairs = pd.DataFrame({"event": [0, 0, 1], "control": [10, 11, 12]})
    d = an.delta(pairs, pd.Series([1.0, 2.0], index=[0, 1]), pd.Series([0.0, 1.0, 1.0], index=[10, 11, 12]))
    assert list(d) == [0.5, 1.0]
    adj = an.holm_adjusted({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adj == pytest.approx({"a": 0.03, "c": 0.06, "b": 0.06})
    M = 0.1
    assert an.verdict(False, True, 1, 2, 1.5, M) == "failed gate"
    assert an.verdict(True, False, -0.5, -0.2, -0.3, M) == "meaningful harm"
    assert an.verdict(True, True, 0.12, 0.3, 0.2, M) == "supported"
    assert an.verdict(True, True, 0.02, 0.3, 0.2, M) == "detectable, below margin"
    assert an.verdict(True, False, -0.05, 0.05, 0.0, M) == "not supported (negligible)"
    assert an.verdict(True, False, -0.2, 0.3, 0.05, M) == "inconclusive"
