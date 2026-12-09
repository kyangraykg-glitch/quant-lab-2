"""Strategy V3: declared changes as written, frozen V2 functions restored, and decision-time causality."""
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

R = yaml.safe_load((c5.ROOT / "strategy" / "rules_v2.yaml").read_text())
R3 = yaml.safe_load((c5.ROOT / "strategy" / "rules_v3.yaml").read_text())
CFG = R["configurations"]["V2_6"]


@pytest.fixture(scope="module")
def setup():
    cfg = c5.load()
    sess = data.dev_sessions(cfg)
    m = data.load_minutes(cfg, "SPY")
    m = m[m.index < pd.Timestamp("2017-06-01", tz="UTC")]
    bars = data.build_bars(cfg, m, sess)
    X = V.context(R, cfg, bars, sess)
    return cfg, sess, m, bars, X


def _cx(C, e20, A, st):
    return {"cx": pd.DataFrame({"C": C, "e20": e20, "A": A, "st15": st})}


def test_displacement_rule():
    X = _cx([100.6, 100.4, 100.6, 99.4], [100.0, 100.0, 100.0, 100.0], [1.0] * 4,
            ["established", "established", "consolidation", "unavailable"])
    f = E3.chk_displacement
    assert f(R3, X, 0, 1, None) is None                      # 0.6 ATR above EMA20
    assert "near EMA20" in f(R3, X, 1, 1, None)              # 0.4 ATR
    assert "consolidation" in f(R3, X, 2, 1, None)
    assert f(R3, X, 3, -1, None) is None                     # short: 0.6 ATR below; 'unavailable' does not block


def test_structural_stop_rule():
    ent = {"atr": 1.0, "fill": 100.0}
    assert E3.chk_structural_stop(R, ent, 99.6, 1) is None   # 0.45 ATR structural risk >= 0.4 floor
    assert "floor" in E3.chk_structural_stop(R, ent, 99.8, 1)
    assert "floor" in E3.chk_structural_stop(R, {"atr": 0.3, "fill": 100.0}, 99.85, 1)   # $0.20 floor


def test_frozen_functions_restored_and_undeclared_refused():
    before = (V._trigger, V.qualify, V._deterioration)
    with E3.applied(R3, ["displacement", "structural_stop", "exit_opposing_only"]):
        assert V._trigger is not before[0] and V._deterioration is not before[2]
    assert (V._trigger, V.qualify, V._deterioration) == before
    with pytest.raises(ValueError):
        with E3.applied(R3, ["no_such_change"]):
            pass
    with pytest.raises(RuntimeError):
        with E3.applied(R3, ["displacement"]):
            raise RuntimeError
    assert (V._trigger, V.qualify, V._deterioration) == before


def test_changes_behave_and_are_causal(setup):
    cfg, sess, m, bars, X = setup
    mm = G.minute_arrays(bars, sess, R)
    opps = V.opportunities(R, X)
    al = np.ones(len(X["cx"]), bool)
    base, _ = V.run(R, X, mm, opps, CFG, al)
    cut = pd.Timestamp("2017-04-20 17:00", tz="UTC").value
    part = data.build_bars(cfg, m[m.index.asi8 < cut], sess)
    Xp = V.context(R, cfg, part, sess)
    mp = G.minute_arrays(part, sess, R)
    op = V.opportunities(R, Xp)
    alp = np.ones(len(Xp["cx"]), bool)
    for ch in (["displacement"], ["structural_stop"], ["exit_opposing_only"]):
        tr, lg = E3.run(R, R3, X, mm, opps, CFG, al, ch)
        trp, _ = E3.run(R, R3, Xp, mp, op, CFG, alp, ch)
        if ch == ["displacement"]:
            cx = X["cx"]
            q = tr["jd"].to_numpy()
            assert ((cx["C"].to_numpy()[q] - cx["e20"].to_numpy()[q]) * tr["d"] >= 0.5 * cx["A"].to_numpy()[q] - 1e-9).all()
            assert (cx["st15"].to_numpy()[q] != "consolidation").all()
            assert lg["incomplete"].astype(str).str.contains("displacement").any()
        if ch == ["structural_stop"]:
            assert (tr["risk"] > np.maximum(0.4 * tr["atr"], 0.2) - 1e-9).all() and len(tr) < len(base)
        if ch == ["exit_opposing_only"]:
            assert not (tr["det_kind"] == "momentum lost + internal break").any()
            assert len(tr) <= len(base)
        early = tr[tr["exit_t"] < cut - 4 * 86400 * 10**9]                      # trades closed well before the cut
        assert len(early) > 20
        k = ["opp", "t", "fill", "stop", "exit_t", "R"]
        a = early[k].reset_index(drop=True)
        b = trp[trp["opp"].isin(early["opp"])][k].reset_index(drop=True)
        pd.testing.assert_frame_equal(a, b, check_exact=False)


def test_pa_measures():
    from strategy import pa
    cx = pd.DataFrame({"O": [100.0, 100.2, 101.0, 100.5], "H": [101.0, 101.2, 101.2, 101.0],
                       "L": [99.8, 100.0, 100.4, 100.2], "C": [100.9, 100.4, 100.6, 100.9], "A": [1.0] * 4})
    c = pa.candle(cx, 0, 1)
    assert abs(c["body"] - 0.75) < 1e-9 and abs(c["close_loc"] - 1.1 / 1.2) < 1e-9 and abs(c["adverse_wick"] - 0.1 / 1.2) < 1e-9
    assert pa.candle(cx, 0, -1)["body"] < 0
    a = pa.acceptance(cx, {"j0": 0, "level": 100.5, "d": 1}, 3)
    assert a["closes_back_inside"] == 1 and a["bars_since_break"] == 3
    r = pa.correction(cx, {"d": 1, "leg_i": 1, "leg_px": 101.2}, 3)
    assert abs(r["retrace"] - 1.0 / 1.4) < 1e-9 and abs(r["recovery"] - 0.7) < 1e-9


def test_acceptance_rule():
    from strategy import pa
    cx = pd.DataFrame({"O": [100.0, 100.9], "H": [101.0, 101.0], "L": [99.0, 100.0], "C": [100.9, 100.2], "A": [1.0, 1.0]})
    X = {"cx": cx}
    assert pa.chk_trigger_close(R3, X, 0, 1, None) is None
    assert "adverse half" in pa.chk_trigger_close(R3, X, 1, 1, None)
    assert pa.chk_break_bar(R3, X, {"fam": "A", "j0": 0, "d": 1}, None) is None
    assert "not accepted" in pa.chk_break_bar(R3, X, {"fam": "A", "j0": 1, "d": 1}, None)
    assert pa.chk_break_bar(R3, X, {"fam": "B", "j0": 1, "d": 1}, None) is None


def test_acceptance_in_run_is_causal(setup):
    cfg, sess, m, bars, X = setup
    mm = G.minute_arrays(bars, sess, R)
    opps = V.opportunities(R, X)
    al = np.ones(len(X["cx"]), bool)
    tr, lg = E3.run(R, R3, X, mm, opps, CFG, al, ["acceptance"])
    from strategy import pa
    assert all(pa.candle(X["cx"], int(q), int(d))["close_loc"] > 0.5 for q, d in zip(tr["jd"], tr["d"]))
    byid = {o["id"]: o for o in opps}
    for r in tr[tr["fam"] == "A"].itertuples():
        c = pa.candle(X["cx"], int(byid[r.opp]["j0"]), int(r.d))
        assert c["body"] >= 0.3 and c["close_loc"] > 0.5
