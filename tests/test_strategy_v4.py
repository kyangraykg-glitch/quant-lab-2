"""Strategy V4: the instrumented engine reproduces frozen V2_6/V3_D/V3_E exactly; early pathway and 1h re-check
follow the declared rules; decision-time causality."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import yaml

from lab5 import config as c5
from lab5 import data
from strategy import engine as G
from strategy import engine_v2 as V
from strategy import engine_v3 as E3
from strategy import engine_v4 as E4
from strategy import pa

ROOT = c5.ROOT
R = yaml.safe_load((ROOT / "strategy" / "rules_v2.yaml").read_text())
R3 = yaml.safe_load((ROOT / "strategy" / "rules_v3.yaml").read_text())
R4 = yaml.safe_load((ROOT / "strategy" / "rules_v4.yaml").read_text())
CFG = R["configurations"]["V2_6"]
V3D = R4["benchmark"]["v3_changes"]


@pytest.fixture(scope="module")
def setup():
    cfg = c5.load()
    sess = data.dev_sessions(cfg)
    m = data.load_minutes(cfg, "SPY")
    m = m[m.index < pd.Timestamp("2017-06-01", tz="UTC")]
    bars = data.build_bars(cfg, m, sess)
    X = V.context(R, cfg, bars, sess)
    return cfg, sess, m, bars, X, G.minute_arrays(bars, sess, R), V.opportunities(R, X)


@pytest.mark.parametrize("v3", [[], V3D, V3D + ["acceptance"]])
def test_reproduces_frozen_engine(setup, v3):
    cfg, sess, m, bars, X, mm, opps = setup
    al = np.ones(len(X["cx"]), bool)
    with E3.applied(R3, v3):
        a, la = V.run(R, X, mm, opps, CFG, al)
        b, lb, at = E4.run(R, R3, R4, X, mm, opps, CFG, al, (), "SPY", log_attempts=True)
    pd.testing.assert_frame_equal(a, b)
    pd.testing.assert_frame_equal(la, lb)
    assert len(at) > len(a) and set(at["result"]) >= {"executed", "rejected", "incomplete"}


def test_early_pathway_rules(setup):
    cfg, sess, m, bars, X, mm, opps = setup
    cx = X["cx"]
    al = np.ones(len(cx), bool)
    with E3.applied(R3, V3D):
        base, _, _ = E4.run(R, R3, R4, X, mm, opps, CFG, al, ())
        tr, _, at = E4.run(R, R3, R4, X, mm, opps, CFG, al, ("early_break",), "SPY", log_attempts=True)
    e = tr[tr["setup_note"] == "early_break"]
    assert len(e) > 5
    byid = {o["id"]: o for o in opps}
    for r in e.itertuples():
        o, k = byid[r.opp], int(r.jd)
        assert k == o["j0"] and r.T == o["level"] and r.t == cx["t"].iat[k]
        c = pa.candle(cx, k, r.d)
        assert c["body"] >= 0.6 and c["close_loc"] > 0.5
        assert 0 < (cx["C"].iat[k] - o["level"]) * r.d <= 0.5 * cx["A"].iat[k] + 1e-12
        assert (cx["C"].iat[k] - cx["e20"].iat[k]) * r.d >= 0.5 * cx["A"].iat[k] and cx["st15"].iat[k] != "consolidation"
        assert cx["e5"].iat[k] > cx["e9"].iat[k] if r.d > 0 else True
        assert r.risk >= max(0.4 * r.atr, 0.2) - 1e-9                                # structural stop only
    assert tr.groupby(["opp"]).size().max() == 1                                     # one entry per opportunity
    fails = at[(at["path"] == "early") & (at["result"] != "executed")]["opp"]
    kept = base[base["opp"].isin(fails)]
    assert len(kept) and kept["opp"].isin(tr["opp"]).all()                           # failed early attempts keep the V3_D lifecycle


def test_context_recheck_rules(setup):
    cfg, sess, m, bars, X, mm, opps = setup
    cx = X["cx"]
    al = np.ones(len(cx), bool)
    with E3.applied(R3, V3D):
        tr, _, at = E4.run(R, R3, R4, X, mm, opps, CFG, al, ("context_recheck",), "SPY", log_attempts=True)
    a = tr[tr["fam"] == "A"]
    q = a["jd"].to_numpy()
    assert not ((cx["st1h"].to_numpy()[q] == np.where(a["d"] > 0, "bearish", "bullish")) & (cx["al1h"].to_numpy()[q] == -a["d"])).any()
    blk = at[at["result"] == "blocked"]
    later = tr[tr["opp"].isin(blk["opp"])]
    for r in later.itertuples():                                                    # fresh price confirmation after a block
        b = blk[(blk["opp"] == r.opp) & (blk["q"] < r.jd)]
        if len(b):
            hb = cx["H"].iat[int(b["q"].max())]
            assert cx["C"].iat[int(r.jd)] > hb


def test_v4_causal(setup):
    cfg, sess, m, bars, X, mm, opps = setup
    cut = pd.Timestamp("2017-04-20 17:00", tz="UTC").value
    part = data.build_bars(cfg, m[m.index.asi8 < cut], sess)
    Xp = V.context(R, cfg, part, sess)
    mp, op = G.minute_arrays(part, sess, R), V.opportunities(R, Xp)
    with E3.applied(R3, V3D):
        tr, _, _ = E4.run(R, R3, R4, X, mm, opps, CFG, np.ones(len(X["cx"]), bool), ("early_break", "context_recheck"))
        tp, _, _ = E4.run(R, R3, R4, Xp, mp, op, CFG, np.ones(len(Xp["cx"]), bool), ("early_break", "context_recheck"))
    early = tr[tr["exit_t"] < cut - 4 * 86400 * 10**9]
    assert len(early) > 20
    k = ["opp", "t", "fill", "stop", "exit_t", "R"]
    pd.testing.assert_frame_equal(early[k].reset_index(drop=True), tp[tp["opp"].isin(early["opp"])][k].reset_index(drop=True))
