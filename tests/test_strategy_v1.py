"""Strategy v1: no lookahead in the context and setups (truncation), next-open fills, exit scan rules."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import yaml

from lab5 import config as c5
from lab5 import data
from strategy import engine as G

RULES = yaml.safe_load((c5.ROOT / "strategy" / "rules_v1.yaml").read_text())


@pytest.fixture(scope="module")
def setup():
    cfg = c5.load()
    sess = data.dev_sessions(cfg)
    m = data.load_minutes(cfg, "SPY")
    m = m[m.index < pd.Timestamp("2017-06-01", tz="UTC")]
    return cfg, sess, m


def test_context_and_setups_are_causal(setup):
    cfg, sess, m = setup
    cut = pd.Timestamp("2017-04-20 17:00", tz="UTC").value
    full = data.build_bars(cfg, m, sess)
    part = data.build_bars(cfg, m[m.index.asi8 < cut], sess)
    cf, ef = G.context(RULES, cfg, full, sess)
    cp, ep = G.context(RULES, cfg, part, sess)
    k = cp["t"].to_numpy() <= cut
    cols = [c for c in cf.columns if c != "last"]
    a, b = cf.iloc[:len(cp)].loc[k, cols], cp.loc[k, cols]
    for c in cols:
        x, y = a[c].to_numpy(), b[c].to_numpy()
        if x.dtype.kind == "f":
            assert np.allclose(np.nan_to_num(x, nan=-9e9), np.nan_to_num(y, nan=-9e9)), c
        else:
            assert (x == y).all(), c
    for s in ("A", "C"):
        qf = G.candidates(RULES, cf, ef, pd.DataFrame(), [s])
        qp = G.candidates(RULES, cp, ep, pd.DataFrame(), [s])
        qf, qp = qf[qf["t"] <= cut - 86400e9], qp[qp["t"] <= cut - 86400e9]
        assert len(qf) > 5
        assert qf[["t", "d", "stop_struct", "gradeA"]].reset_index(drop=True).equals(qp[["t", "d", "stop_struct", "gradeA"]].reset_index(drop=True))


def test_fills_at_next_open(setup):
    cfg, sess, m = setup
    bars = data.build_bars(cfg, m, sess)
    cx, ev = G.context(RULES, cfg, bars, sess)
    cand = G.candidates(RULES, cx, ev, pd.DataFrame(), ["C"])
    mm = G.minute_arrays(bars, sess, RULES)
    tr, lg = G.simulate(RULES, cx, cand, mm, "intraday", "base")
    assert len(tr)
    assert (mm["t"][tr["e"].to_numpy()] == tr["t"].to_numpy()).all()             # first minute starting at t
    assert np.allclose(tr["fill"], mm["open"][tr["e"].to_numpy()])
    assert (tr["target_R"] >= 1 - 1e-9).all() and (tr["risk"] <= RULES["risk"]["stop_cap_atr"] * cx["A"].to_numpy()[tr["j"]] + 1e-9).all()
    assert (tr["exit_t"].to_numpy() < mm["t"][mm["flat"][mm["sid"][tr["e"].to_numpy()]]]).all() or (tr["why"] == "time").any()
    ex = np.diff(np.r_[tr["t"].to_numpy()])
    assert (tr["t"].to_numpy()[1:] >= tr["exit_t"].to_numpy()[:-1]).all()        # one position at a time


def test_scan_rules():
    m = {"open": np.array([100, 100.2, 98.5, 100.0]), "high": np.array([100.3, 100.4, 99, 100]),
         "low": np.array([99.8, 100.0, 98.0, 100]), "close": np.array([100.1, 100.3, 98.8, 100])}
    assert G._scan(m, 0, 3, 1, 99.0, 101.5)[1:] == (2, "stop_gap")                 # gap through the stop: at the open
    m2 = {k: v.copy() for k, v in m.items()}
    m2["high"][1], m2["low"][1] = 101.6, 98.9
    assert G._scan(m2, 0, 3, 1, 99.0, 101.5) == (99.0, 1, "stop")                  # both in one minute: stop
    px, k, why = G._scan(m, 0, 2, 1, 98.0, 103.0)
    assert (px, k, why) == (98.5, 2, "time")                                       # time exit at the next open
