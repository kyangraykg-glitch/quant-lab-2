"""Strategy V2: no lookahead (truncation), decision rules as written in the playbook, targets, and the
management accounting (early and partial profit-taking) on synthetic paths."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import yaml

from lab5 import config as c5
from lab5 import data
from strategy import engine as G
from strategy import engine_v2 as V

RULES = yaml.safe_load((c5.ROOT / "strategy" / "rules_v2.yaml").read_text())
MIN = V.MIN


@pytest.fixture(scope="module")
def setup():
    cfg = c5.load()
    sess = data.dev_sessions(cfg)
    m = data.load_minutes(cfg, "SPY")
    m = m[m.index < pd.Timestamp("2017-06-01", tz="UTC")]
    bars = data.build_bars(cfg, m, sess)
    X = V.context(RULES, cfg, bars, sess)
    return cfg, sess, m, bars, X


def test_context_zones_and_opportunities_are_causal(setup):
    cfg, sess, m, bars, X = setup
    cut = pd.Timestamp("2017-04-20 17:00", tz="UTC").value
    part = data.build_bars(cfg, m[m.index.asi8 < cut], sess)
    Xp = V.context(RULES, cfg, part, sess)
    n = int((Xp["cx"]["t"].to_numpy() <= cut).sum())
    for col in ("e5", "e9", "st15", "dir15", "fh_px", "fl_px", "fh_i", "fl_i"):
        x, y = X["cx"][col].to_numpy()[:n], Xp["cx"][col].to_numpy()[:n]
        if x.dtype.kind == "f":
            assert np.allclose(np.nan_to_num(x, nan=-9e9), np.nan_to_num(y, nan=-9e9)), col
        else:
            assert (x == y).all(), col
    for d in (1, -1):
        assert np.allclose(np.nan_to_num(X["tl"][d][:n], nan=-9), np.nan_to_num(Xp["tl"][d][:n], nan=-9))
    for j in range(0, n, 97):
        assert np.allclose(X["zones"][j], Xp["zones"][j])
    of, op = V.opportunities(RULES, X), V.opportunities(RULES, Xp)
    lim = n - 40                                            # windows of at most 30 bars must lie before the cut
    key = lambda os: sorted((o["id"], tuple((r[0], round(r[1], 6), round(r[2], 6)) for r in o["rows"]), o["end"])
                            for o in os if o["j0"] < lim and (o["end_j"] or 0) < lim)
    kf, kp = key(of), key(op)
    assert len(kf) > 300 and kf == kp


def test_entries_are_causal_and_follow_the_written_rules(setup):
    cfg, sess, m, bars, X = setup
    mm = G.minute_arrays(bars, sess, RULES)
    opps = V.opportunities(RULES, X)
    allowed = np.ones(len(X["cx"]), bool)
    cx = X["cx"]
    for method in ("15m", "5m"):
        cf = {"entry": method, "mode": "swing", "management": "M_A"}
        tr, lg = V.run(RULES, X, mm, opps, cf, allowed)
        assert len(tr) > 100 and set(tr["fam"]) >= {"A", "B", "C"}
        # playbook checklist, re-derived independently from the context at the decision
        assert (mm["t"][tr["e"]] >= tr["t"]).all() and np.allclose(tr["fill"], mm["open"][tr["e"]])
        assert (mm["t"][tr["e"]] - tr["t"] < 60 * MIN).all()
        et = pd.to_datetime(tr["t"], utc=True).dt.tz_convert("America/New_York")
        tod = et.dt.hour * 60 + et.dt.minute
        assert ((tod >= 9 * 60 + 45) & (tod <= 15 * 60 + 30)).all()
        cap = np.where(tr["mode"] == "swing", 2.5, 1.5) * tr["atr"]
        assert (tr["risk"] <= cap + 1e-9).all()
        assert (tr["risk"] >= np.maximum(0.4 * tr["atr"], 0.2) - 1e-9).all()
        assert (tr["target_R"] >= 1 - 1e-9).all() and (tr["target_R"] <= np.where(tr["fam"] == "D", 2, 3) + 1e-9).all()
        assert (tr.loc[tr["fam"] == "D", "mode"] == "intraday").all()
        assert ((tr["stop"] - tr["I"]) * tr["d"] <= 1e-9).all()               # the stop is beyond the invalidation point
        assert ((tr["trigger_close"] - tr["T"]) * tr["d"] > 0).all()
        assert ((tr["trigger_close"] - tr["T"]) * tr["d"] <= 0.5 * tr["atr"] + 1e-9).all()
        b = tr[tr["fam"] == "B"]
        assert (cx["st1h"].to_numpy()[b["j"]] == np.where(b["d"] > 0, "bullish", "bearish")).all()
        dd = tr[tr["fam"] == "D"]
        assert (cx["al1h"].to_numpy()[dd["jd"]] == -dd["d"]).all()
        if method == "15m":
            q = tr["jd"].to_numpy()
            mom = np.where(tr["d"] > 0, cx["e5"].to_numpy()[q] > cx["e9"].to_numpy()[q], cx["e20"].to_numpy()[q] > cx["e5"].to_numpy()[q])
            assert mom.all()
            assert (tr["t"].to_numpy() == cx["t"].to_numpy()[q]).all()
    # truncation: entries decided well before the cut are identical on truncated data
    cut = pd.Timestamp("2017-04-20 17:00", tz="UTC").value
    part = data.build_bars(cfg, m[m.index.asi8 < cut], sess)
    Xp = V.context(RULES, cfg, part, sess)
    mp = G.minute_arrays(part, sess, RULES)
    cf = {"entry": "5m", "mode": "intraday", "management": "M_A"}
    tf, _ = V.run(RULES, X, mm, opps, cf, allowed)
    tp, _ = V.run(RULES, Xp, mp, V.opportunities(RULES, Xp), cf, np.ones(len(Xp["cx"]), bool))
    lim = cut - 5 * 86400 * 10**9
    cols = ["opp", "t", "fam", "d", "fill", "stop", "target", "entry_no"]
    a = tf[tf["t"] < lim][cols].reset_index(drop=True)
    b = tp[tp["t"] < lim][cols].reset_index(drop=True)
    assert len(a) > 50 and a.equals(b)


def test_targets():
    z = np.array([[101.5, 101.6, 1, 1], [103.0, 103.2, 2, 2], [99.0, 99.5, 3, 2]], float)
    (dist, name), _ = V.target_for(RULES, z, 100.0, 1.0, 1, "A")
    assert dist == pytest.approx(1.5)                                       # weak zone at 1.5R is the target
    zb = np.array([[100.6, 100.7, 2, 1], [103.0, 103.2, 2, 2]], float)
    assert V.target_for(RULES, zb, 100.0, 1.0, 1, "A")[0] is None          # significant zone inside 1R blocks
    zw = np.array([[100.6, 100.7, 1, 1], [105.0, 105.2, 2, 2]], float)
    assert V.target_for(RULES, zw, 100.0, 1.0, 1, "B")[0][0] == pytest.approx(3.0)   # capped at 3R
    assert V.target_for(RULES, zw, 100.0, 1.0, 1, "D")[0][0] == pytest.approx(2.0)   # D capped at 2R
    assert V.target_for(RULES, np.zeros((0, 4)), 100.0, 1.0, 1, "A")[0][0] == pytest.approx(2.0)
    assert V.target_for(RULES, np.zeros((0, 4)), 100.0, 1.0, 1, "D")[0] is None
    zs = np.array([[97.5, 97.8, 2, 1]], float)
    assert V.target_for(RULES, zs, 100.0, 1.0, -1, "C")[0][0] == pytest.approx(2.2)  # short: zone top is the near edge


def _synthetic(closes):
    n = len(closes)
    c = np.asarray(closes, float)
    o = np.r_[c[0], c[:-1]]
    m = {"t": np.arange(n) * MIN, "sid": np.zeros(n, int), "su": pd.Index([pd.Timestamp("2020-01-02")]),
         "flat": np.array([n - 1]), "open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}
    k = n // 15
    cx = pd.DataFrame({"t": (np.arange(k) + 1) * 15 * MIN, "al15": 1, "e5": 2.0, "e9": 1.0, "e20": 0.5,
                       "C": c[np.arange(k) * 15 + 14], "st15": "aligned"})
    e = np.array([], int)
    X = {"cx": cx, "frac": {1: (e, e, np.array([])), -1: (e, e, np.array([]))}}
    return X, m


def test_management_accounting():
    path = [100, 100.4, 100.8, 101.2, 100.6, 100.0, 99.6, 98.9] + [98.9] * 52
    X, m = _synthetic(path)
    ent = {"e": 0, "fill": 100.0, "stop": 99.0, "risk": 1.0, "target": 102.0, "mode": "intraday"}
    a = V.simulate(RULES, X, m, ent, 1, "M_A")
    b = V.simulate(RULES, X, m, ent, 1, "M_B")
    c = V.simulate(RULES, X, m, ent, 1, "M_C")
    assert a["R"] == pytest.approx(-1.0) and a["why"] == "stop"
    assert b["R"] == pytest.approx(1.0) and b["why"] == "early"
    assert c["R"] == pytest.approx(0.5) and c["why"].startswith("partial+stop") and c["extra_cost"] == RULES["costs"]["partial_extra_per_share"]
    assert a["mfe_R"] == pytest.approx(1.2) and a["p1.0_before_stop"] and not a["p1.5_before_stop"]
    up = [100, 100.5, 101.1, 101.6, 102.1] + [102.1] * 55
    X, m = _synthetic(up)
    c = V.simulate(RULES, X, m, ent, 1, "M_C")
    assert c["R"] == pytest.approx(0.5 * 1 + 0.5 * 2) and "target" in c["why"]
