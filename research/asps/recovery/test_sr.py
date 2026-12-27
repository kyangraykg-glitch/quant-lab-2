"""Synthetic tests only (hand-made or random-walk bars)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ASPS = Path(__file__).resolve().parent.parent
for d in ("htc", "data_expansion", "stocks", "earnings", "recovery"):
    sys.path.insert(0, str(ASPS / d))
import htc  # noqa: E402
import sr  # noqa: E402
import sr_eval as E  # noqa: E402

SESS = htc.B.sessions("2017-01-03", "2018-06-29")


def walk(seed, disc=(), n=None):
    rng = np.random.default_rng(seed)
    rows, p = [], 100.0
    for s in range(n or len(SESS)):
        o0, c0 = SESS["open"].iloc[s], SESS["close"].iloc[s]
        p *= 1 + rng.normal(0, 0.006)
        for k in range(int(np.ceil((c0 - o0) / pd.Timedelta(minutes=30)))):
            x = p * (1 + rng.normal(0, 0.004, 4).cumsum())
            o, c = p, x[-1]
            t = o0 + pd.Timedelta(minutes=30 * k)
            rows.append(dict(start=t, end=min(t + pd.Timedelta(minutes=30), c0), open=o, high=max(o, x.max()), low=min(o, x.min()), close=c, s=s))
            p = c
    return sr.prepare(htc.make_inst("TST", SESS, pd.DataFrame(rows), reserved_dates=pd.DatetimeIndex([]), divs={}, disc=list(disc)))


def daily(c, pad=0.5):
    c = np.array(c, float)
    return pd.DataFrame({"open": c, "high": c + pad, "low": c - pad, "close": c})


def test_control_hand_example():
    #          0    1    2   3(SL) 4    5    6(top) 7   8   9(break) 10  11(SL) 12  13  14(cont) 15..  change of control
    c = [105, 104, 103, 100, 103, 106, 110, 106, 102, 98, 96, 93, 95, 97, 92, 95, 98, 97.6, 97.9]
    g = sr.control(daily(c), [])
    assert g["st"][8] == 0 and g["st"][9] == -1                      # close 98 < swing low 99.5
    assert g["ps"][9] == 6 and g["pp"][9] == 110.5 and g["brk"][9] == 99.5
    assert g["ps"][13] == 6                                          # ordinary moves change nothing
    assert g["ps"][14] == 13 and g["pp"][14] == 97.5 and g["brk"][14] == 92.5     # 92 < 92.5: trend-aligned break, PH moves down
    assert g["st"][15] == -1 and g["st"][16] == 1                    # close 98 > 97.5: change of control
    assert g["ps"][16] == 14 and g["pp"][16] == 91.5                 # new protected low


def test_control_swing_needs_two_later_closes_and_resets_at_discontinuity():
    assert sr.control(daily([105, 104, 103, 100, 103, 99.0]), [])["st"][5] == 0      # undercut before confirmation: never a swing low
    assert list(sr.control(daily([105, 104, 103, 100, 103, 104, 99.0]), [])["st"][5:]) == [0, -1]
    d = sr.control(daily([105, 104, 103, 100, 103, 106, 110, 106, 102, 98, 96]), [9])
    assert d["st"][9] == 0 and d["seg"][9] == 9


def test_mirror_symmetry():
    I = walk(1)
    a, b = sr.control(I.d, []), sr.control(sr.mirror(I).d, [])
    assert (a["st"] == -b["st"]).all() and (a["ps"] == b["ps"]).all()
    M = sr.prepare(sr.mirror(sr.mirror(I)))
    pd.testing.assert_frame_equal(sr.scan(I)[0], sr.scan(M)[0])


def brute(I, r):
    """Independent re-derivation of one recovery event from bars 0..j only."""
    b = I.b30.iloc[:r["j"] + 1]
    h, l, c, s = (b[k].to_numpy() for k in ("high", "low", "close", "s"))
    a = np.flatnonzero((s == r["PH_s"]) & (h == r["PH"]))[0]
    Lj = a + 1 + int(np.argmin(l[a + 1:]))
    best = None
    for i in range(a + 1, Lj):
        if i + 2 <= r["j"] and h[i] > max(h[i - 1], h[i - 2]) and h[i] >= max(h[i + 1], h[i + 2]) and h[i] < r["PH"] and h[i] - l[Lj] >= 0.5 * r["atr"]:
            best = i
    assert (Lj, l[Lj], best, h[best]) == (r["Lj"], r["L"], r["Kj"], r["K"])
    assert c[-1] > r["K"] and (c[Lj + 1:-1] <= r["K"]).all() and r["j"] > Lj
    assert r["atr"] == I.atr[r["s"] - 1]


def test_scan_matches_independent_derivation():
    n = 0
    for seed in range(4):
        for I in (walk(seed), sr.prepare(sr.mirror(walk(seed)))):
            for r in sr.scan(I)[0].to_dict("records"):
                if r["kind"] == "recovery":
                    brute(I, r)
                    n += 1
    assert n > 40


def test_no_lookahead():
    """Replacing everything after a cut with nonsense, or removing it, changes no earlier event, target or tag."""
    for seed in (3, 4):
        I = walk(seed)
        a = sr.scan(I)[0]
        for cut in (120, 200, 300):
            b30 = I.b30.copy()
            m = b30["s"] > cut
            b30.loc[m, ["open", "high", "low", "close"]] *= np.random.default_rng(cut).uniform(0.3, 3, (int(m.sum()), 1))
            J = sr.prepare(htc.make_inst("TST", SESS, b30, reserved_dates=pd.DatetimeIndex([]), divs={}, disc=[]))
            K = sr.prepare(E.cutoff(I, cut))
            x = a[a["s"] <= cut].reset_index(drop=True)
            for Q in (J, K):
                y = sr.scan(Q)[0]
                pd.testing.assert_frame_equal(x, y[y["s"] <= cut].reset_index(drop=True))
                for r in x[(x["kind"] == "recovery") & (x["s"] < cut)].to_dict("records"):
                    assert sr.plan(I, r) == sr.plan(Q, r) and sr.tags(I, r) == sr.tags(Q, r)


def test_ready_bars_are_unbroken_as_of_the_bar():
    I = walk(5)
    ev, rd = sr.scan(I)
    c = I.b30["close"].to_numpy()
    for r in rd.to_dict("records")[::7]:
        assert (c[r["Lj"] + 1:r["j"] + 1] <= r["K"]).all() and I.b30["low"].to_numpy()[r["PHj"] + 1:r["j"] + 1].min() == r["L"]


def test_plan_targets_and_engine_levels():
    n = 0
    for seed in range(5):
        I = walk(seed)
        for r in sr.scan(I)[0].to_dict("records"):
            if r["kind"] != "recovery":
                continue
            p = sr.plan(I, r)
            if p["status"] != "ok":
                continue
            assert p["fill"] + p["risk"] - 1e-9 <= p["T1"] <= p["PH"] < p["T2"]
            t = sr.run(I, dict(entry_after=r["trig_end"], atr=r["atr"]), (p["risk_atr"], p["T1_R"], p["T2_R"]))
            assert t["fill"] == pytest.approx(p["fill"]) and t["fill"] - t["risk"] == pytest.approx(r["stop"]) and t["T2"] == pytest.approx(p["T2"])
            legs = {k: q for _, q, k in t["legs"]}
            if "t1" in legs:
                assert legs["t1"] == pytest.approx(p["T1"])
            assert t["cost_R"] == pytest.approx((0.04 + 0.001 * t["fill"]) / t["risk"])
            assert t["R"] == pytest.approx(t["R_gross"] - t["cost_R"])
            n += 1
    assert n > 10


def test_plan_cancels_gaps_and_poor_reward():
    I = walk(0)
    r = next(x for x in sr.scan(I)[0].to_dict("records") if x["kind"] == "recovery")
    o = float(I.b30["open"].iat[r["j"] + 1])
    assert sr.plan(I, {**r, "stop": o + 1})["status"] == "gap_below_stop"
    assert sr.plan(I, {**r, "PH": o - 0.1})["status"] == "gap_above_PH"
    assert sr.plan(I, {**r, "PH": o + 0.05, "stop": o - 5})["status"] == "reward_below_1R"


def test_areas():
    I = walk(0)
    I._dh, I._dl = np.array([10, 10.1, 12, 15.0]), np.array([10.15, 7, 5, 4.0])
    a = sr.areas(I, (np.array([0, 1, 2]), np.array([0, 1])), 50, -2, 20.0, 7.05, 1.0)
    assert a == [(7, 7.05), (10, 10.15), (20.0, 20.0)]              # 12 is a single swing: not significant


def test_short_side_accounting():
    """A short that falls to its target earns, pays the dividend, and pays costs."""
    I = walk(0)
    b = I.b30.copy()
    m = b["s"] >= 60
    b.loc[m, ["open", "high", "low", "close"]] = [100.0, 100.1, 99.9, 100.0]
    m = b["s"] >= 62
    b.loc[m, ["open", "high", "low", "close"]] = [90.0, 90.1, 89.9, 90.0]
    J = sr.mirror(htc.make_inst("TST", SESS, b, reserved_dates=pd.DatetimeIndex([]), divs={61: 0.5}, disc=[]))
    e = J.b30[J.b30["s"] == 60].iloc[0]
    t = sr.run(J, dict(entry_after=int(e["t1"]), atr=2.0), (1.0, 1.0, 2.0))
    # sold at 99.98, risk 2: half at 97.98 (gap filled at the limit), rest at 95.98
    assert t["fill"] == pytest.approx(-99.98) and t["R_gross"] == pytest.approx(1.5) and t["div_R"] == pytest.approx(-0.25)
    assert t["R"] == pytest.approx(1.5 - 0.25 - (0.04 + 0.09998) / 2)


def test_book_matches_frozen_portfolio_without_ties():
    rng = np.random.default_rng(0)
    n = 150
    e = np.sort(rng.choice(10000, n, replace=False))
    T = pd.DataFrame(dict(id=range(n), sym=rng.choice(list("ABCDEFG"), n), entry_time=e, exit_time=e + rng.integers(50, 900, n), fill=100.0, risk=1.0,
                          t1_time=[None] * n, trig_end=e, stops_hist=[[(int(x), 99.0)] for x in e]))
    assert list(E.book(T, rng)["id"]) == list(htc.portfolio(T)["id"])


def test_match_rules():
    base = dict(year=2018, bounce=1.0, depth=3.0, since_low=2.0, vol=0.02, d20=-1.0, trig_end=0, atr=1.0, leg=1.0, slot=1)
    pool = pd.DataFrame([{**base, "sym": "A", "s": 100, "j": 1, "Lj": 1}, {**base, "sym": "B", "s": 50, "j": 2, "Lj": 9}, {**base, "sym": "B", "s": 50, "j": 3, "Lj": 9},
                         {**base, "sym": "C", "s": 50, "j": 4, "Lj": 4, "bounce": 2.5}, {**base, "sym": "D", "s": 50, "j": 5, "Lj": 4, "year": 2017}])
    m = E.match({**base, "sym": "A", "s": 103}, E.mkpool(pool), np.array([1, 1, 1, .01, 1]))
    assert [x[1] for x in m] == [2]


def test_decision_classes():
    good = dict(exp=.35, pf=1.9, win=.52, max_dd=20, years_positive=5, stocks_positive_share=.7, per_week=2.5)
    r, d = {"excess": .2, "month_5_95": [.05, .3]}, {"excess": .1}
    f = lambda p=good, r=r, d=d, late=.2, n=200: E.decide(p, r, d, late, n)[1]    # noqa: E731
    assert f() == "ACCEPTED FOR VALIDATION"
    assert f({**good, "per_week": 1}) == "PROFITABLE, LOW FREQUENCY"
    assert f({**good, "exp": .1}) == "PROMISING" == f(late=-.1)
    assert f(r={"excess": .2, "month_5_95": [-.05, .3]}) == "PROMISING (unproven)"
    assert f(r={"excess": .05, "month_5_95": [.01, .1]}) == f(d={"excess": -.01}) == f({**good, "exp": -.01}) == "UNSUCCESSFUL"
    assert f(n=149) == "INFEASIBLE"


def test_end_to_end_on_synthetic_instruments(monkeypatch):
    """Every mode's full path runs for bull, bear and ETF; repeated runs agree; results and counts are serialisable."""
    import json

    class Serial:
        map = staticmethod(map)
    cache = {}

    def fake(sym, side):
        if (sym, side) not in cache:
            I = walk(sum(map(ord, sym)), disc=[200] if sym == "V" else ())
            I.sym = sym
            I.divs = {150: 0.3}
            cache[sym, side] = sr.prepare(sr.mirror(I)) if side == "bear" else I
        return cache[sym, side]
    monkeypatch.setattr(E, "inst", fake)
    monkeypatch.setattr(E, "STOCKS", ["AMZN", "V", "JNJ", "GE"])
    monkeypatch.setitem(sr.P, "years", [2017, 2018])
    monkeypatch.setitem(sr.P, "orderings", 5)
    for syms, side, etf in ((E.STOCKS, "bull", False), (E.STOCKS, "bear", False), (E.ETF, "bull", True)):
        a, tr, C = E.side_result(syms, side, Serial, etf)
        b, tr2, _ = E.side_result(syms, side, Serial, etf)
        assert json.dumps(a, default=float) == json.dumps(b, default=float)
        assert len(tr) > 10 and set(C["ckind"]) >= {"drift", "late"} and ("class" in a) == (not etf)
        assert (tr["entry_s"] == tr["es"]).all()
    c = E.count(Serial)
    text = json.dumps(c)
    assert not any(w in text for w in ('"R"', "win", "exp", "exit"))
