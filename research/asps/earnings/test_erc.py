"""Synthetic tests for erc.py (no market data)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import erc  # noqa: E402


def make(n=120, seed=0, divs=None, disc=(), shift_entry=0):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2017-01-02", periods=n)
    op = pd.DatetimeIndex([d + pd.Timedelta(hours=9, minutes=30) for d in days]).tz_localize(erc.TZ)
    sess = pd.DataFrame({"open": op, "close": op + pd.Timedelta(hours=6, minutes=30)}, index=days)
    px = 100 + np.cumsum(rng.normal(0, 0.3, n * 13 + 1))
    s, slot = np.repeat(np.arange(n), 13), np.tile(np.arange(13), n)
    t0 = op.as_unit("ns").asi8[s] + slot * 1800 * 10**9
    t0 = np.where(slot == 1, t0 + shift_entry, t0)
    b = pd.DataFrame(dict(s=s, slot=slot, t0=t0, t1=t0 + 1800 * 10**9, open=px[:-1], close=px[1:], volume=1000.0))
    return erc.panel(sess, b, np.full(n, 100.0), np.full(n, 2.0), np.zeros(n, bool), divs or {}, list(disc)), b


def test_costs_adverse_both_directions():
    for d in (1, -1):
        e, x = erc.fills(d, 100.0, 100.0)
        assert d * (e - 100.0) == pytest.approx(0.07) and d * (100.0 - x) == pytest.approx(0.07)
        assert d * (x - e) == pytest.approx(-0.14)
        e, x = erc.fills(d, 100.0, 100.0, bps=0)
        assert d * (x - e) == pytest.approx(-0.04)


def test_return_matches_hand_calculation_long_and_short():
    p, _ = make(divs={62: 0.5})
    R = erc.returns(p, 3)
    seen = set()
    for s in range(30, 100):
        d = np.sign(p["c"][s, 0] + p["div"][s] - p["c"][s - 1, 12])
        e, x = p["o"][s, 1], p["c"][s + 3, 12]
        dv = 0.5 if s < 62 <= s + 3 else 0.0
        assert R[s] == pytest.approx((d * (x - e + dv) - 0.04 - 0.0005 * (e + x)) / 2.0)
        seen.add(d)
    assert seen == {1, -1}


def test_entry_before_observation_complete_is_refused():
    p, _ = make(shift_entry=-1)
    with pytest.raises(AssertionError):
        erc.returns(p, 0)


def test_signal_and_eligibility_ignore_future_bars():
    """Changing every bar from the 10:00 entry of s onward leaves r0, volatility, ATR input and controls' keys at s unchanged."""
    p, b = make()
    s = 60
    b2 = b.copy()
    late = (b2["s"] > s) | ((b2["s"] == s) & (b2["slot"] >= 1))
    b2.loc[late, ["open", "close"]] *= 1.5
    q = erc.panel(p["sess"], b2, p["x"], np.full(p["n"], 2.0), p["reserved"], {}, [])
    for f in ("r0", "rv", "atr1"):
        np.testing.assert_array_equal(p[f][:s + 1], q[f][:s + 1])


def test_reaction_session():
    ix = pd.DatetimeIndex(["2017-01-05", "2017-01-06", "2017-01-09"])
    f = lambda d, t: erc.reaction_index(ix, pd.Timestamp(d), t)
    assert (f("2017-01-06", "pre-market"), f("2017-01-06", "post-market")) == (1, 2)
    assert (f("2017-01-07", "pre-market"), f("2017-01-07", "post-market")) == (2, 2)      # Saturday
    assert (f("2017-01-06", ""), f("2017-01-09", "post-market")) == (-1, -1)


def test_timing_classes():
    p, _ = make()
    s = 60

    def cl(vol, x):
        p["vol"][s - 1:s + 2], p["x"][s - 1:s + 2] = vol, x
        return erc.timing(p, s)[0]
    assert cl([1, 3, 2], [100, 100, 100]) == "consistent"
    assert cl([1, 2, 3], [100, 900, 300]) == "volume_variation"
    assert cl([1, 2, 3], [100, 110, 900]) == "timing_conflict"
    assert cl([3, 2, 1], [900, 110, 100]) == "timing_conflict"
    assert cl([1, 2, 3], [100, 700, 900]) == "unresolved"
    assert cl([1, 2, 3], [100, 110, 120]) == "unresolved"


def test_discontinuity_and_window():
    p, _ = make(200, disc=[70])
    ok, why = erc.eligible(p)
    assert why[70] == why[129] == "discontinuity" and why[130] == "" and ok[69]
    assert np.isfinite(erc.returns(p, 0)[69]) and np.isnan(erc.returns(p, 1)[69])
    assert np.isnan(erc.returns(p, 3)[-3:]).all() and np.isfinite(erc.returns(p, 3)[-4])


def test_controls_same_sign_outside_buffer():
    p, _ = make(300)
    q = pd.DataFrame({"report": p["sess"].index[[60, 100, 150, 210, 270]], "time": ["pre-market", "", "", "", ""], "surprise": 0.0})
    pool = erc.control_pool(p, q)
    assert not pool[55:67].any() and not pool[145:157].any() and pool[70:80].any()
    c = erc.match(p, pool, 60)
    assert len(c) and (np.sign(p["r0"][c]) == np.sign(p["r0"][60])).all() and (abs(p["r0"][c] - p["r0"][60]) <= 0.005).all()


def test_missing_report_gap_gives_no_controls():
    p, _ = make(300)
    ix = p["sess"].index
    f = lambda a: erc.control_pool(p, pd.DataFrame({"report": ix[a], "time": "pre-market", "surprise": 0.0}))
    assert not f([30, 210, 270])[31:210].any() and f([30, 90, 150, 210, 270])[100:140].any()


def test_duplicates_give_one_event():
    p, _ = make(300)
    ix = p["sess"].index
    q = erc.clean(pd.DataFrame({"report": [ix[60], ix[61], ix[120], ix[120]], "time": ["post-market", "pre-market", "pre-market", "post-market"],
                                "surprise": 0.0}))
    E, _ = erc.events({"A": p}, {"A": q})
    assert E["use"].tolist() == [True, False, False] and E["status"].tolist() == ["eligible", "duplicate_session", "ambiguous"]


def test_gates_and_overlay():
    n = 60
    E = pd.DataFrame(dict(sym=["A"] * n, s=np.arange(n), S=pd.bdate_range("2016-01-04", periods=n), r0=np.tile([0.01, -0.01], n // 2),
                          year=np.repeat(range(2016, 2022), 10)))
    z = pd.DataFrame({"R": np.full(n, 0.2), "excess": np.full(n, 0.1)})
    assert all(erc.gates(E, z)[0].values())
    assert not erc.gates(E, z.assign(R=-0.01))[0]["S4_net_positive"]
    assert not erc.gates(E, z.assign(excess=0.049))[0]["S1_excess_ge_005"]
    assert not erc.gates(E, z.assign(excess=np.where(E["r0"] > 0, 0.4, -0.1)))[0]["S2_same_sign"]
    assert not erc.gates(E, z.assign(excess=np.where(E["year"] < 2019, 0.4, -0.1)))[0]["S3_years"]
    keep = erc.overlay(E)
    assert keep[:3] == [0, 4, 8]


def test_planted_edge_is_recovered_and_absent_edge_is_not():
    p, _ = make(1200, seed=3)
    ev = np.arange(40, 1150, 25)
    q = pd.DataFrame({"report": p["sess"].index[ev], "time": "pre-market", "surprise": 0.0})
    E = pd.DataFrame({"sym": "A", "s": ev})
    base = erc.with_excess(E, {"A": p}, {"A": q}, 3)
    p2 = dict(p, dclose=p["dclose"].copy())
    p2["dclose"][ev + 3] += 1.0 * np.sign(p["r0"][ev])        # +0.5R of continuation at the exit; signals untouched
    z = erc.with_excess(E, {"A": p2}, {"A": q}, 3)
    m = base["excess"].notna()
    assert m.sum() > 20 and (z["excess"] - base["excess"])[m].mean() == pytest.approx(0.5, abs=0.01)


@pytest.mark.parametrize("stage", ["full", "prelim"])
def test_full_evaluation_on_noise(tmp_path, monkeypatch, stage):
    """Whole pipeline (quality, count, evaluate) on random walks with fake report dates: no crash, one run only."""
    import json

    import erc_eval as V
    B = V.B
    sess = B.sessions()
    n = len(sess)
    exp = B.expected_slots(sess).to_numpy()
    syms = ["A", "B", "C", "D", "E", "F"]
    panels, meta = {}, {}
    for j, sym in enumerate(syms):
        rng = np.random.default_rng(j)
        s = np.repeat(np.arange(n), exp)
        slot = np.concatenate([np.arange(e) for e in exp])
        t0 = pd.DatetimeIndex(sess["open"]).as_unit("ns").asi8[s] + slot * 1800 * 10**9
        px = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, len(s) + 1)))
        b = pd.DataFrame(dict(s=s, slot=slot, t0=t0, t1=t0 + 1800 * 10**9, open=px[:-1], close=px[1:], volume=rng.uniform(1, 2, len(s))))
        panels[sym] = erc.panel(sess, b, rng.uniform(50, 150, n), np.full(n, 1.5), np.zeros(n, bool), {}, [])
        ix = np.arange(5 + j, n, 63)
        meta[sym] = pd.DataFrame({"report": sess.index[ix], "time": ["pre-market", "post-market"][j % 2], "surprise": rng.normal(size=len(ix))})
    monkeypatch.setattr(V, "OUT", tmp_path)
    monkeypatch.setattr(V, "SYMS", syms)
    monkeypatch.setattr(V, "queried", lambda: syms)
    monkeypatch.setattr(V, "load", lambda have: panels)
    monkeypatch.setattr(V, "integrity", lambda: {"test": True})
    monkeypatch.setattr(erc, "load_events", lambda s: meta[s])
    monkeypatch.setattr(V, "STAGE", stage)
    V.quality()
    V.counts()
    V.evaluate()
    r, c = json.loads((tmp_path / "results.json").read_text()), json.loads((tmp_path / "counts.json").read_text())
    assert r["verdict"].startswith("PRELIMINARY") == (stage == "prelim")
    h = r["horizons_secondary_except_primary"]["3"]
    assert h["net"]["n"] == c["events_k3"] and h["n_excess"] == c["matched"] >= 50
    assert abs(h["excess"]) < 0.5 and h["exp_2c_only"] < h["gross_exp"] and h["net"]["exp"] < h["exp_2c_only"]
    assert r["path"]["intraday_gross"] + r["path"]["overnight_gross"] == pytest.approx(h["gross_exp"])
    with pytest.raises(SystemExit):
        V.evaluate()
    monkeypatch.setattr(V, "queried", lambda: syms[:3])
    with pytest.raises(SystemExit):
        V.counts()
