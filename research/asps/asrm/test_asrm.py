import numpy as np
import pandas as pd

import asrm
from lab5.structure.common import fractal_idx
from model import Contract, MIN
from scripts.strategy_v2 import rules

C = Contract(1, .02, .02, .02, .01, .02, .04)
B = 15 * MIN
NAN = np.nan


def bars(recover_close=103.4, break_close=None):
    """40 15m bars, ATR 2. Flat at 104, a decline with a pivot high at bar 18 (103.2), entry into the
    support area [100, 100.5] at bar 21, local low 100.1 at bar 22 (confirmed at 24), close above the
    lower high at bar 24 (decision)."""
    n = 40
    O = np.full(n, 104.0); H = np.full(n, 104.2); L = np.full(n, 103.8); Cl = np.full(n, 104.0)
    path = {16: (104.0, 103.0, 102.0, 102.2), 17: (102.2, 102.3, 101.5, 101.6), 18: (101.6, 103.2, 101.5, 102.8),
            19: (102.8, 102.9, 101.6, 101.7), 20: (101.7, 101.8, 100.9, 101.0), 21: (101.0, 101.1, 100.3, 100.4),
            22: (100.4, 100.6, 100.1, 100.5), 23: (100.5, 101.2, 100.4, 101.1), 24: (101.1, 103.5, 101.0, recover_close)}
    if break_close is not None:
        path[22] = (100.4, 100.6, 99.3, break_close)
    for k, (o, h, l, c) in path.items():
        O[k], H[k], L[k], Cl[k] = o, h, l, c
    for k in range(25, n):
        O[k] = H[k] = L[k] = Cl[k] = Cl[24]
        H[k] += .05; L[k] -= .05
    return O, H, L, Cl


def synthetic(sign=1, A=2.0, **kw):
    O, H, L, Cl = bars(**kw)
    n = len(O)
    if sign < 0:                       # mirror image around 200
        O, H, L, Cl = 200 - O, 200 - L, 200 - H, 200 - Cl
    t0 = pd.Timestamp("2020-01-02 11:00Z").value
    t = t0 + np.arange(n, dtype=np.int64) * B
    last = np.zeros(n, bool); last[-1] = True
    f = lambda x: x if sign > 0 else 200 - x
    cx = pd.DataFrame(dict(t=t, session=pd.Timestamp("2020-01-02"), O=O, H=H, L=L, C=Cl, A=A, last=last,
                           st1h="bullish" if sign > 0 else "bearish", al1h=sign, ema1h="aligned", st4h="neutral",
                           lo1h=f(100.0) if sign > 0 else f(107.0), hi1h=f(107.0) if sign > 0 else f(100.0),
                           lo4h=NAN, hi4h=NAN, PDL=NAN, PWL=NAN, PDH=NAN, PWH=NAN,
                           e5=1.0, e9=1.0, e20=1.0, al15=0))
    zl = np.array([[100.0, 100.5, 2, 1], [106.0, 106.2, 2, 1]])
    if sign < 0:
        zl = np.array([[200 - 106.2, 200 - 106.0, 2, 1], [99.5, 100.0, 2, 1]])
    zones = [zl] * n
    hi, lo = fractal_idx(pd.DataFrame({"high": H, "low": L}), 2)
    frac = {1: (hi, hi + 2, H[hi]), -1: (lo, lo + 2, L[lo])}
    major = pd.DataFrame({"type": [-sign], "price": [f(100.0)], "e": [t[0] - B], "c": [t[0]]})
    context = pd.DataFrame({"type": pd.Series([], dtype=int), "price": pd.Series([], dtype=float), "e": pd.Series([], dtype="int64"), "c": pd.Series([], dtype="int64")})
    X = {"cx": cx, "zones": zones, "frac": frac, "raw": {"major": major, "context": context}, "scode": np.zeros(n, int),
         "x5": {"end": t, "C": Cl, "e5": np.ones(n), "e9": np.ones(n), "e20": np.ones(n), "warm": np.zeros(n, bool)}}
    tm = t0 - 20 * B + np.arange(0, 2000, dtype=np.int64) * MIN
    m = {"t": tm, "su": pd.Index([pd.Timestamp("2020-01-02")]), "flat": np.array([len(tm) - 1]), "sid": np.zeros(len(tm), int)}
    return X, m


def run(X, m, d=1):
    mask = np.ones(len(X["cx"]), bool)
    out = asrm.recognize(rules(), X, m, mask, "SYN", d)
    for e in out:
        if e.get("end") == "recovery":
            asrm.decision(rules(), X, m, mask, e, C)
    return out


def test_lifecycle_area_interaction_low_lower_high_recovery():
    X, m = synthetic()
    out = run(X, m)
    assert len(out) == 1
    e = out[0]
    assert (e["start_q"], e["local_i"], e["lh_i"], e["decision_q"]) == (21, 22, 18, 24)
    assert e["area_lo"] == 100.0 and e["area_hi"] == 100.5 and e["area_refs"].startswith("1h_low@")
    assert e["low_conf_q"] == 24 and e["lh_conf_q"] == 20 and e["lower_high"] == 103.2
    assert e["context"] == "trend" and e["qualified"], e["qualification"]
    assert abs(e["plan_stop"] - (100.1 - 0.05 * 2)) < 1e-12
    rho = 103.4 + .02 - e["plan_stop"]
    assert abs(e["plan_risk"] - rho) < 1e-12 and abs(e["plan_limit"] - (103.4 + .25 * rho)) < 1e-12
    assert e["plan_target"] == 106.0 and e["plan_target_source"] == "opposing area"


def test_no_decision_without_close_above_lower_high():
    X, m = synthetic(recover_close=103.1)
    out = run(X, m)
    assert len(out) == 1 and out[0]["end"] != "recovery"


def test_close_through_area_ends_interaction():
    X, m = synthetic(break_close=99.4)          # 99.4 < 100 - 0.25 * 2
    out = run(X, m)
    assert out[0]["end"] == "area broken" and out[0]["end_q"] == 22


def test_unarmed_area_is_not_an_interaction():
    X, m = synthetic(A=4.0)                      # arming needs a close >= 100.5 + 4
    assert run(X, m) == []


def test_prefix_truncation_does_not_change_the_decision():
    X, m = synthetic()
    full = run(X, m)[0]
    for cut in (23, 24, 30):
        Xc = {**X, "cx": X["cx"].iloc[:cut + 1].copy(), "zones": X["zones"][:cut + 1], "scode": X["scode"][:cut + 1]}
        Xc["cx"].loc[cut, "last"] = True if cut != 24 else Xc["cx"].loc[cut, "last"]
        hi, lo = fractal_idx(pd.DataFrame({"high": Xc["cx"].H, "low": Xc["cx"].L}), 2)
        Xc["frac"] = {1: (hi, hi + 2, Xc["cx"].H.to_numpy()[hi]), -1: (lo, lo + 2, Xc["cx"].L.to_numpy()[lo])}
        out = run(Xc, m)
        if cut < 24:
            assert out[0].get("decision_q") is None
        else:
            assert out[0]["decision_q"] == full["decision_q"] and out[0]["plan_stop"] == full["plan_stop"]


def test_context_exclusions_and_protected_low():
    X, m = synthetic()
    X["cx"]["st1h"], X["cx"]["st4h"], X["cx"]["al1h"] = "bearish", "bearish", 0
    assert run(X, m)[0]["context_reason"] == "1H and 4H structure both opposing"
    X, m = synthetic()
    X["cx"]["lo1h"] = 100.8                       # local low 100.1 < 100.8 - 0.25 * 2
    assert run(X, m)[0]["context_reason"] == "protected 1H swing broken"
    X, m = synthetic()
    X["cx"]["al1h"], X["cx"]["ema1h"] = 0, "mixed"   # bullish 1H structure, unaligned EMAs: router transition
    e = run(X, m)[0]
    assert e["context"] == "transition" and e["context_reason"] == "transition area strength < 3"


def test_bearish_mirror_is_recognised_but_not_qualified():
    X, m = synthetic(sign=-1)
    out = run(X, m, d=-1)
    assert len(out) == 1
    e = out[0]
    assert (e["start_q"], e["local_i"], e["lh_i"], e["decision_q"]) == (21, 22, 18, 24)
    assert e["context"] == "trend" and e["context_reason"] is None
    assert not e["qualified"] and e["qualification"] == "bearish mirror: recognition only"


def test_plan_floor_cap_and_target_hierarchy():
    X, m = synthetic()
    R = rules()
    r = dict(atr=2.0, trigger_close=100.5, local_extreme=100.1, jd=24, area_hi=100.5, context="trend", mid1h=NAN)
    assert asrm.plan(R, X, r, C) == (None, "stop under minimum-risk floor")      # 0.5 < 0.4 * 2
    r.update(trigger_close=106.1, local_extreme=100.1)
    assert asrm.plan(R, X, r, C)[1] == "planned risk exceeds 2.5 ATR"
    r.update(trigger_close=103.4, context="range", mid1h=104.0)
    assert asrm.plan(R, X, r, C)[1] == "target under 0.5R"                    # midpoint is nearest
    r.update(mid1h=105.5)
    p, why = asrm.plan(R, X, r, C)
    assert why is None and p["target"] == 105.5 and p["target_source"] == "range midpoint"


def test_capped_execution_through_frozen_engine():
    """Arrival 1 minute after the decision close; fill at open + 0.02 under the cap; fixed target."""
    X, m = synthetic()
    tm = m["t"]
    dec = int(X["cx"].t.iat[24])
    px = np.where(tm <= dec, 103.4, 103.6)
    later = tm >= dec + 30 * MIN
    m.update(open=px.copy(), high=np.where(later, 106.2, px + .01), low=px - .01, close=px)
    P = {"SYN": (X, m, [], np.ones(len(X["cx"]), bool))}
    asrm._CACHE.clear()
    tr, orders = asrm.replay_asrm(rules(), None, P, C, True)
    assert len(tr) == 1
    r = tr.iloc[0]
    assert r.fill_ns - r.t == MIN and abs(r.fill - 103.62) < 1e-12 and r.limit == r.trigger_close + .25 * r.risk
    assert r.why == "target" and r.exit == 106.0
    # an arrival open above the cap cancels the order
    m.update(open=np.where(tm <= dec, 103.4, 104.5))
    asrm._CACHE.clear()
    tr, orders = asrm.replay_asrm(rules(), None, P, C, True)
    assert len(tr) == 0 and (orders.state == "order_canceled").sum() == 1
