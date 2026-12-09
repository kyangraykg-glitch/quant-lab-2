"""Lab 6 checks before any real outcome is examined: feature causality on real bars (features only),
label mechanics and the exit simulator on synthetic prices, and the discovery statistics on
synthetic null and planted-signal data."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import yaml

from lab5 import config as c5
from lab5 import data
from lab6 import features as F
from scripts import lab6_run as R

C6 = yaml.safe_load((c5.ROOT / "config" / "lab6.yaml").read_text())


@pytest.fixture(scope="module")
def cfg():
    return c5.load()


@pytest.fixture(scope="module")
def real(cfg):
    sess = data.dev_sessions(cfg)
    m = data.load_minutes(cfg, "SPY")
    m = m[m.index < pd.Timestamp("2017-04-01", tz="UTC")]
    return sess, m


def test_features_are_causal(cfg, real):
    sess, m = real
    cut = pd.Timestamp("2017-02-15 18:00", tz="UTC")
    full = F.features(C6, cfg, "SPY", data.build_bars(cfg, m, sess), sess)
    part = F.features(C6, cfg, "SPY", data.build_bars(cfg, m[m.index < cut], sess), sess)
    k = part["t"] <= cut.value
    cols = F.BASE + F.FEATS
    a, b = full.loc[k[k].index, cols].to_numpy(float), part.loc[k, cols].to_numpy(float)
    assert np.allclose(np.nan_to_num(a, nan=-9e9), np.nan_to_num(b, nan=-9e9), atol=1e-9)
    assert (~np.isnan(b)).all(1).sum() > 2000


def _synthetic_bars(cfg, real, seed=0):
    sess, m = real
    m = m[m.index < pd.Timestamp("2016-03-01", tz="UTC")].copy()
    rng = np.random.default_rng(seed)
    px = 100 + np.cumsum(rng.normal(0, 0.05, len(m)))
    m["open"] = px
    m["close"] = px + rng.normal(0, 0.03, len(m))
    m["high"] = np.maximum(m["open"], m["close"]) + 0.02
    m["low"] = np.minimum(m["open"], m["close"]) - 0.02
    return sess, data.build_bars(cfg, m, sess)


def test_labels_entry_and_exits(cfg, real):
    sess, bars = _synthetic_bars(cfg, real)
    p = pd.DataFrame({"j": np.arange(len(bars["15m"])), "atr": 1.0,
                      "last_of_session": bars["15m"]["last_of_session"].to_numpy(bool)})
    lab = F.labels(C6, bars, p)
    ms = F._ns(bars["1m"].index)
    e15 = F._ns(bars["15m"]["end"])
    ok = lab["entry"] >= 0
    assert (ms[lab.loc[ok, "entry"]] == e15[p.loc[ok, "j"]]).all()          # first minute after t
    assert not ok[p["last_of_session"]].any()
    j = 3                                                                     # early bar: exit at bar j+4
    x = int(lab.at[j, "x_H1"])
    assert ms[x] + 60e9 == e15[j + 4]
    s = pd.DatetimeIndex(bars["1m"]["session"])
    assert s[int(lab.at[j, "x_H2"])] == s[int(lab.at[j, "entry"])]
    assert s[int(lab.at[j, "x_H2"]) + 1] != s[int(lab.at[j, "x_H2"])]         # last minute of the session
    su = pd.Index(pd.unique(s))
    assert su.get_loc(s[int(lab.at[j, "x_H3"])]) == su.get_loc(s[int(lab.at[j, "entry"])]) + 5
    assert ms[int(lab.at[j, "entry_d"])] == e15[j + 1]                       # one-bar delay
    assert int(lab.at[j, "x_H1_d"]) == np.searchsorted(ms, e15[j + 5]) - 1
    mo, mc = bars["1m"]["open"].to_numpy(), bars["1m"]["close"].to_numpy()
    assert lab.at[j, "y_H2"] == pytest.approx(mc[int(lab.at[j, "x_H2"])] - mo[int(lab.at[j, "entry"])])


def test_sim_v1_cases():
    m = {"open": np.array([100, 100.2, 98.5, 100.0]), "high": np.array([100.3, 100.4, 99, 100]),
         "low": np.array([99.8, 100.0, 98.0, 100]), "close": np.array([100.1, 100.3, 98.8, 100])}
    R1, k = F.sim_v1(m, 0, 3, 1, 1.0, 1.0, 1.5)
    assert k == 2 and R1 == pytest.approx(-1.5)                              # gap through the stop: exit at the open
    m2 = {k_: v.copy() for k_, v in m.items()}
    m2["high"][1], m2["low"][1] = 101.6, 98.9
    R2, k2 = F.sim_v1(m2, 0, 3, 1, 1.0, 1.0, 1.5)
    assert k2 == 1 and R2 == pytest.approx(-1.0)                             # both in one bar: stop
    m3 = {k_: v.copy() for k_, v in m.items()}
    m3["high"][1] = 101.6
    m3["low"][2], m3["open"][2] = 100.1, 100.5
    R3, _ = F.sim_v1(m3, 0, 3, 1, 1.0, 1.0, 1.5)
    assert R3 == pytest.approx(1.5)
    R4, k4 = F.sim_v1(m, 0, 1, -1, 1.0, 1.0, 1.5)
    assert k4 == 1 and R4 == pytest.approx(-(100.3 - 100))                   # unresolved short: close of the last minute


def _panel(rng, n_weeks=572, per_week=60, beta=0.0):
    n = n_weeks * per_week
    week = np.repeat(np.arange(n_weeks), per_week)
    year = 2014 + week // 52
    t = np.arange(n) * 10**9
    X = rng.normal(size=(n, len(F.BASE) + len(F.FEATS)))
    common = np.repeat(rng.normal(size=n_weeks), per_week)                   # week-level dependence
    y = beta * X[:, len(F.BASE)] + common + rng.normal(size=n)
    P = pd.DataFrame(X, columns=F.BASE + F.FEATS)
    P["y_H1"], P["year"], P["t"], P["end_H1"], P["week"] = y, year, t, t + 1, week
    return P


def test_discovery_null_and_planted():
    rng = np.random.default_rng(3)
    miss = 0
    sims = 40
    for s in range(sims):
        P = _panel(rng)
        pB, _, _ = R.wf(C6, P, F.BASE, "y_H1", "end_H1")
        pF, _, _ = R.wf(C6, P, F.BASE + F.FEATS, "y_H1", "end_H1")
        o = ~np.isnan(pF)
        yrs = P["year"].to_numpy()[o]
        d, ci = R.dic_boot(R.yr_rank(pF[o], yrs), R.yr_rank(pB[o], yrs), R.yr_rank(P["y_H1"].to_numpy()[o], yrs),
                           P["week"].to_numpy()[o], 400, s, 0.05)
        miss += ci[0] > 0
    assert miss <= 5                                                          # one-sided false pass ~2.5%
    P = _panel(rng, beta=0.15)
    pB, _, _ = R.wf(C6, P, F.BASE, "y_H1", "end_H1")
    pF, lo, hi = R.wf(C6, P, F.BASE + F.FEATS, "y_H1", "end_H1")
    o = ~np.isnan(pF)
    yrs = P["year"].to_numpy()[o]
    d, ci = R.dic_boot(R.yr_rank(pF[o], yrs), R.yr_rank(pB[o], yrs), R.yr_rank(P["y_H1"].to_numpy()[o], yrs),
                       P["week"].to_numpy()[o], 400, 1, 0.05 / 3)
    assert ci[0] > 0
    G, L, S = R.spread(P["y_H1"].to_numpy()[o], pF[o], lo[o], hi[o])
    assert G > 0 and 0.05 < L.mean() < 0.2


def test_walk_forward_purges_overlapping_labels():
    rng = np.random.default_rng(0)
    P = _panel(rng)
    P["end_H1"] = P["t"] + 10**15                                             # every label ends far ahead
    with pytest.raises(Exception):
        R.wf(C6, P, F.BASE, "y_H1", "end_H1")                                 # nothing left to train on


def test_one_position_per_instrument_and_drawdown():
    O = pd.DataFrame({"t": [0, 5, 10, 20], "instrument": ["SPY"] * 4, "year": 2020, "week": [0, 0, 1, 1],
                      "cost_stress": 0.1, "cost_base": 0.05})
    sig = np.array([1, 1, -1, 1])
    res = {1: (np.array([1.0, 2.0, 0, -2.0]), np.array([12, 6, 0, 30])), -1: (np.array([0, 0, -1.0, 0]), np.array([0, 0, 15, 0]))}
    tr = R._run(C6, O, sig, "H1", {}, res)
    assert tr["i"].tolist() == [0, 3]                                         # rows 1 and 2 arrive while row 0 is open
    m = R.metrics(C6, O, tr)
    assert m["n"] == 2 and m["max_drawdown_R"] == pytest.approx(2.1)
    assert m["expectancy"] == pytest.approx((0.9 - 2.1) / 2)
