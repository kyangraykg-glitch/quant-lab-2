"""Synthetic tests for Protocol S recognition, causality, controls and outcome accounting (no market data)."""
import numpy as np
import pandas as pd
import pytest

import ps
import ps_eval as PE


def world(seed, n=700, drift=0.0015, vol=0.012):
    rng = np.random.default_rng(seed)
    r = drift + vol * rng.standard_normal(n)
    c = 100 * np.exp(np.cumsum(r))
    o = np.r_[100, c[:-1]] * np.exp(0.003 * rng.standard_normal(n))
    h = np.maximum(o, c) * (1 + np.abs(0.006 * rng.standard_normal(n)))
    l = np.minimum(o, c) * (1 - np.abs(0.006 * rng.standard_normal(n)))
    idx = pd.bdate_range("2016-01-04", periods=n)
    return daily_from(pd.DataFrame({"open": o, "high": h, "low": l, "close": c}, index=idx))


def daily_from(d, sym="SPY"):
    n = len(d)
    a = np.arange(n)
    return ps.Daily(sym, d, d.index.asi8, d.open.to_numpy(), d.high.to_numpy(), d.low.to_numpy(), a, a)


def oracle(D, e):
    """Independent re-check of every recognition condition of one event, using sessions <= t only."""
    d = D.d.iloc[: e["i"] + 1]
    high, low, close = d.high.to_numpy(), d.low.to_numpy(), d.close.to_numpy()
    t, h = e["i"], e["h"]
    roll = pd.Series(high).rolling(20).max().to_numpy()
    assert high[h] == roll[h] and not any(high[j] == roll[j] for j in range(h + 1, t + 1))
    assert t - h >= 3
    atr, e9, e20, _ = ps.indicators(d)
    sh, sl = ps.fractals(high, low)
    assert ps.context(h, sh, sl, high, low, e9, e20)
    L = low[h + 1:t + 1].min()
    assert L == e["L"] and high[h] - L >= 1.5 * atr[h]
    slh = low[[i for i in np.nonzero(sl)[0] if i + 2 <= h]][-1]
    assert L >= slh - 0.25 * atr[h]
    assert abs(L - e["area"]) <= 0.5 * atr[h] and close[t] >= e["area"]
    assert close[t] > high[t - 1] and t - e["l_i"] <= 3


@pytest.mark.parametrize("seed", range(6))
def test_events_pass_independent_oracle(seed):
    D = world(seed)
    ev, st, _ = ps.scan(D, pd.DatetimeIndex([]))
    for e in ev.to_dict("records"):
        oracle(D, e)


def test_some_worlds_produce_events():
    assert sum(len(ps.scan(world(s), pd.DatetimeIndex([]))[0]) for s in range(6)) > 5


@pytest.mark.parametrize("seed", range(4))
def test_prefix_invariance(seed):
    D = world(seed)
    full, st, _ = ps.scan(D, pd.DatetimeIndex([]))
    for cut in (250, 400, 550, 699):
        P = daily_from(D.d.iloc[:cut])
        part, stp, _ = ps.scan(P, pd.DatetimeIndex([]))
        a = full[full.i < cut][["i", "h", "L", "area"]].reset_index(drop=True)
        assert a.equals(part[["i", "h", "L", "area"]].reset_index(drop=True))
        assert st.iloc[:cut][["ctx", "pullback", "event"]].reset_index(drop=True).equals(stp[["ctx", "pullback", "event"]])


def test_future_perturbation_does_not_change_past_events():
    D = world(3)
    ev, _, _ = ps.scan(D, pd.DatetimeIndex([]))
    t = int(ev.i.iloc[len(ev) // 2])
    d2 = D.d.copy()
    d2.iloc[t + 1:] *= 0.7
    ev2, _, _ = ps.scan(daily_from(d2), pd.DatetimeIndex([]))
    assert ev[ev.i <= t][["i", "L"]].reset_index(drop=True).equals(ev2[ev2.i <= t][["i", "L"]].reset_index(drop=True))


def test_reserved_session_blocks_event():
    D = world(1)
    ev, _, _ = ps.scan(D, pd.DatetimeIndex([]))
    s = ev.session.iloc[0]
    ev2, st2, _ = ps.scan(D, pd.DatetimeIndex([s]))
    assert s not in set(ev2.session) and st2.set_index("session").loc[s, "reserved"]


def test_one_event_per_correction():
    for s in range(6):
        ev, _, _ = ps.scan(world(s), pd.DatetimeIndex([]))
        assert not ev.h.duplicated().any()


def test_controls_exclude_events_and_post_event_sessions():
    D = world(2)
    ev, st, atr = ps.scan(D, pd.DatetimeIndex([]))
    assert not (st.event & st.post_event).any()
    data = {"SPY": (D, ev, st, atr)}
    E, K = PE.measure(data)
    assert not set(K.i) & set(ev.i)
    post = set(st[st.post_event].i)
    assert not set(K.i) & post
    c2 = K[K.C2]
    assert st.set_index("i").loc[c2.i, "pullback"].all()


def test_forward_cost_gap_and_split():
    d = pd.DataFrame({"open": [10, 11, 12, 13], "high": [10.5, 11.5, 12.5, 13.5], "low": [9.5, 10.5, 11.5, 12.5],
                      "close": [10.2, 11.2, 12.2, 13.2]}, index=pd.bdate_range("2020-01-01", periods=4))
    D = daily_from(d)
    f = ps.forward(D, 0, 1.0)
    assert f["entry"] == 11 and abs(f["gap_atr"] - 0.8) < 1e-12
    assert abs(f["r1"] - (11.2 - 11 - ps.COST_PS)) < 1e-12
    assert abs(f["r2"] - (12.2 - 11 - ps.COST_PS)) < 1e-12
    assert abs(f["on2"] + f["id2"] - (12.2 - 11)) < 1e-12


def test_race_stop_first_and_gap_through():
    d = pd.DataFrame({"open": [10, 10, 9.0], "high": [10, 11.5, 9.2], "low": [10, 8.9, 8.8], "close": [10, 10, 9]},
                     index=pd.bdate_range("2020-01-01", periods=3))
    D = daily_from(d)
    w1, w2, R = ps.race(D, 0, 10.0, 9.0)        # same minute touches +1R (11) and the stop (9): stop first
    assert w1 == 0.0 and R == 1.0
    w1, w2, R = ps.race(D, 0, 9.0, 9.5)         # entry below invalidation: loss
    assert w1 == 0.0 and R < 0


def test_scope_refusal():
    with pytest.raises(PermissionError):
        ps.load_minutes("GLD")


def test_block_ci_groups_blocks():
    v = np.r_[np.ones(10), -np.ones(10)]
    b = np.r_[np.zeros(10), np.ones(10)]
    lo, hi = ps.block_ci(v, b, n_boot=2000)
    assert lo == -1.0 and hi == 1.0


def test_full_evaluation_pipeline_on_synthetic_worlds():
    """The evaluate path (measure, excess, verdict, describe, race controls, exposure book) runs end to end."""
    data = {}
    for k, s in enumerate(ps.SYMS):
        D = world(10 + k, n=1500)
        D = ps.Daily(s, D.d, D.mt, D.mo, D.mh, D.ml, D.sfirst, D.slast)
        ev, st, atr = ps.scan(D, pd.DatetimeIndex([]))
        ev["instrument"] = s
        data[s] = (D, ev, st, atr)
    E, K = PE.measure(data)
    assert len(E) > 0 and K.C1.any() and K.C2.any()
    for tag, sub in (("C0", K), ("C1", K[K.C1]), ("C2", K[K.C2])):
        E = PE.add_excess(E, sub, None, tag)
    v = PE.verdict(E)
    assert v["verdict"] in ("SUPPORTED", "CONTRADICTED", "INSUFFICIENT EVIDENCE")
    d = PE.describe(E, K)
    assert "excess10_vs_C1" in d and "by_year" in d
    r = PE.race_controls(data, K, float(E.risk_atr.median()))
    assert 0 <= r["p_plus1R_first"] <= 1
    b = PE.exposure_book(data, E)
    assert 0 < b["time_in_market"] < 1
    m = K.groupby(["instrument", "year"]).r10.mean()
    e0 = E.iloc[0]
    assert abs(e0.xC0_10 - (e0.r10 - m.loc[(e0.instrument, e0.year)])) < 1e-12
