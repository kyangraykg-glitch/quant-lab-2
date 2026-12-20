import numpy as np
import pandas as pd
import pytest

import dsc

SESS = dsc.B.sessions("2019-01-02", "2019-04-30")
NS = len(SESS)
BASE = (100.0, 100.1, 99.9, 100.0)
P = dsc.P


def minutes(bars, order=None, shift=0.0):
    """bars: {(s, k): (o,h,l,c)} for 15m bar k of session s; others BASE. Each 15m bar becomes 15 minutes:
    open at minute 0, first extreme at minute 5, second at minute 10, close at minute 14 (order 'hl' = high first)."""
    rows, idx = [], []
    order = order or {}
    for s in range(NS):
        o0, c0 = SESS["open"].iloc[s], SESS["close"].iloc[s]
        n = int((c0 - o0) / pd.Timedelta(minutes=15))
        for k in range(n):
            o, h, l, c = bars.get((s, k), BASE)
            first, second = (h, l) if order.get((s, k), "hl") == "hl" else (l, h)
            path = [o] * 5 + [first] * 5 + [second] * 4 + [c]
            prev = o
            for mnt, p in enumerate(path):
                a, z = prev + shift, p + shift          # each minute moves from the previous price to p
                rows.append((a, max(a, z), min(a, z), z))
                idx.append(o0 + pd.Timedelta(minutes=15 * k + mnt))
                prev = p
    df = pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=pd.DatetimeIndex(idx))
    return df


def mk(bars, order=None, warmup=1, shift=0.0):
    return dsc.make_inst("TST", SESS, minutes(bars, order, shift), warmup=warmup)


S0 = 40
SETUP = {(S0, 0): (100.0, 100.5, 99.8, 100.4), (S0, 1): (100.4, 100.8, 100.3, 100.7),
         (S0, 2): (100.7, 101.5, 100.6, 101.4),                      # IH = 101.5
         (S0, 3): (101.0, 101.05, 100.9, 100.95), (S0, 4): (100.95, 101.25, 100.9, 101.0),   # K = 101.25
         (S0, 5): (101.0, 101.1, 100.7, 100.8),                      # PB = 100.7; K confirmed
         (S0, 6): (100.8, 101.35, 100.75, 101.3),                    # close above K, below IH: trigger
         (S0, 7): (101.3, 101.4, 101.2, 101.3)}                      # entry bar


def forced(I):
    ok, orh, orl = dsc.session_momentum(I)
    return np.ones(NS, bool), (np.ones(NS, bool), orh, orl), np.zeros(NS, bool)


def scan_forced(I):
    ctx, mom, opp = forced(I)
    return dsc.scan(I, ctx=ctx, mom=mom, ctx_opp=opp)


def test_bars_and_fractal_lag():
    I = mk(SETUP)
    j = I.first_bar[S0]
    assert I.b["h"][j + 2] == 101.5 and I.b["l"][j + 5] == 100.7 and I.b["c"][j + 6] == 101.3
    h = np.array([1, 2, 3, 2, 1, 2, 5, 4.0])
    sh, sl = dsc.fractals(h, h - 1, 2)
    assert list(np.flatnonzero(sh)) == [2] and list(np.flatnonzero(sl)) == [4]


def test_trigger_levels_and_structural_stop():
    I = mk(SETUP)
    sigs = [x for x in scan_forced(I) if x["s"] == S0]
    assert len(sigs) == 1
    g = sigs[0]
    assert g["j"] == I.first_bar[S0] + 6 and g["IH"] == 101.5 and g["K"] == 101.25 and g["PB"] == 100.7
    assert g["stop"] == pytest.approx(100.7 - 0.10 * I.atr15[g["j"]])


def test_opportunity_consumed_until_new_session_high():
    bars = dict(SETUP)
    bars.update({(S0, 7): (101.3, 101.32, 100.8, 100.85), (S0, 8): (100.85, 101.31, 100.8, 101.0),   # swing high 101.32
                 (S0, 9): (101.0, 101.05, 100.82, 100.9), (S0, 10): (100.9, 101.4, 100.88, 101.38)})  # recovers again
    I = mk(bars)
    assert len([x for x in scan_forced(I) if x["s"] == S0]) == 1      # same opportunity: no second entry
    bars.update({(S0, 11): (101.38, 101.8, 101.3, 101.7),               # new session high -> new opportunity
                 (S0, 12): (101.5, 101.52, 101.3, 101.35), (S0, 13): (101.35, 101.6, 101.32, 101.4),
                 (S0, 14): (101.4, 101.45, 101.2, 101.25), (S0, 15): (101.25, 101.7, 101.22, 101.65)})
    I = mk(bars)
    got = [x for x in scan_forced(I) if x["s"] == S0]
    assert len(got) == 2 and got[1]["IH"] == 101.8


def test_opening_range_loss_ends_session_and_window():
    bars = dict(SETUP)
    bars[(S0, 3)] = (101.0, 101.05, 99.7, 100.95)          # trades below ORL 99.8
    assert not [x for x in scan_forced(mk(bars)) if x["s"] == S0]
    late = {(S0, k + 18): v for (s, k), v in SETUP.items() if k >= 2}
    late.update({(S0, 0): SETUP[(S0, 0)], (S0, 1): SETUP[(S0, 1)]})
    assert not [x for x in scan_forced(mk(late)) if x["s"] == S0]   # trigger bar ends 15:15 > 14:30


def test_session_momentum_and_conflicting_daily_context():
    I = mk(SETUP)
    ok, orh, orl = dsc.session_momentum(I)
    assert ok[S0] and orh[S0] == 100.8 and orl[S0] == 99.8       # 10:00 close 100.7 > prior close 100, > midpoint
    ctx, mom, _ = forced(I)
    assert not [x for x in dsc.scan(I, ctx=ctx, mom=mom, ctx_opp=np.ones(NS, bool)) if x["s"] == S0]


def sig_for(I, T, stop=None):
    g = [x for x in scan_forced(I) if x["s"] == S0][0]
    g = dict(g, T=T)
    if stop is not None:
        g["stop"] = stop
    return dsc.entry_check(I, g)


def test_room_failure_never_tightens_the_stop():
    I = mk(SETUP)
    g0 = [x for x in scan_forced(I) if x["s"] == S0][0]
    g = sig_for(I, T=101.6)
    assert g["status"] in ("room_fail", "risk_band_fail") and g["stop"] == g0["stop"]
    assert g["risk"] == pytest.approx(g["fill"] - g0["stop"])


def test_reachability_and_risk_band_checks():
    I = mk(SETUP)
    g = [x for x in scan_forced(I) if x["s"] == S0][0]
    A = g["atr_d"]
    fill = I.m["o"][int(np.searchsorted(I.m["t0"], g["trig_end"]))] + 0.02
    g = dict(g, atr_d=1.0, stop=fill - 0.3, sess_high=fill + 0.05, sess_low=fill - 0.4)   # risk 0.30 ATR_d
    assert dsc.entry_check(I, dict(g, T=fill + 0.50))["status"] == "entry_ok"          # 1.67R, move 0.50
    assert dsc.entry_check(I, dict(g, T=fill + 0.40))["status"] == "room_fail"         # 1.33R
    assert dsc.entry_check(I, dict(g, T=fill + 0.65))["status"] in ("reach_range_fail", "reach_move_fail")
    assert dsc.entry_check(I, dict(g, stop=fill - 0.7, T=fill + 0.5))["status"] == "risk_band_fail"
    assert A > 0


def ok_sig(I, T, risk=0.3):
    g = [x for x in scan_forced(I) if x["s"] == S0][0]
    e = int(np.searchsorted(I.m["t0"], g["trig_end"]))
    fill = I.m["o"][e] + 0.02
    return dict(g, e=e, fill=fill, stop=fill - risk, T=T, atr15=0.1, status="entry_ok")


def test_stop_moves_only_after_confirmed_swing_low_and_new_closing_high():
    bars = dict(SETUP)
    # after entry (bar 7 starts at 11:15): bar 7 up, bar 8 dips (swing low 101.0), bar 9 higher low but closes BELOW
    # the high since entry (ordinary correction: no adjustment), bar 10 closes above it (confirmation)
    bars.update({(S0, 7): (101.3, 101.6, 101.25, 101.55), (S0, 8): (101.55, 101.56, 101.0, 101.2),
                 (S0, 9): (101.2, 101.5, 101.1, 101.45), (S0, 10): (101.45, 101.7, 101.4, 101.65)})
    I = mk(bars)
    g = ok_sig(I, T=105.0, risk=0.5)
    t = dsc.simulate(I, g)
    assert t["n_stop_adj"] == 1
    t_conf = int(I.b["t1"][I.first_bar[S0] + 10])
    assert t["stops_hist"][1] == (t_conf, pytest.approx(101.0 - 0.10 * 0.1))
    bars[(S0, 10)] = (101.45, 101.55, 101.4, 101.5)          # never closes above 101.6: stop stays
    t = dsc.simulate(mk(bars), ok_sig(mk(bars), T=105.0, risk=0.5))
    assert t["n_stop_adj"] == 0 and t["exit_reason"] == "stop_gap" and t["stop0"] == t["stops_hist"][-1][1]


def test_stop_first_gap_target_and_time_exit():
    bars = dict(SETUP)
    I = mk(bars)
    g = ok_sig(I, T=101.8)
    fill, stop = g["fill"], g["stop"]
    bars[(S0, 7)] = (101.3, 101.9, fill - 0.35, 101.5)       # both touched in one 15m bar; high first -> target
    t = dsc.simulate(mk(bars), ok_sig(mk(bars), T=101.8))
    assert t["exit_reason"] == "target" and t["exit_px"] == 101.8
    t = dsc.simulate(mk(bars, order={(S0, 7): "lh"}), ok_sig(mk(bars, order={(S0, 7): "lh"}), T=101.8))
    assert t["exit_reason"] == "stop" and t["exit_px"] == pytest.approx(stop - 0.02)
    bars[(S0, 7)] = (101.3, 101.4, 101.2, 101.3)
    bars[(S0, 8)] = (fill - 0.5, fill - 0.45, fill - 0.6, fill - 0.5)     # next bar gaps through the stop
    t = dsc.simulate(mk(bars), ok_sig(mk(bars), T=101.8))
    assert t["exit_reason"] == "stop_gap" and t["exit_px"] == pytest.approx(fill - 0.5 - 0.02)
    bars = dict(SETUP)
    bars[(S0, 7)] = (101.3, 101.805, 101.25, 101.5)           # trades through T by less than $0.01
    I = mk(bars)
    g = ok_sig(I, T=101.8, risk=2.0)
    t = dsc.simulate(I, g)
    i55 = int(np.searchsorted(I.m["t0"], I.t_exit[S0]))
    assert t["exit_reason"] == "time" and t["exit_px"] == pytest.approx(I.m["o"][i55] - 0.02)
    assert t["exit_time"] - int(I.t_close[S0]) == -4 * dsc.NS_MIN                 # 15:55 minute
    assert t["R"] == pytest.approx((t["exit_px"] - g["fill"] - P["cost_stress"]) / 2.0)


def test_bearish_mirror_matches_reflected_bullish():
    refl = {k: (200 - o, 200 - l, 200 - h, 200 - c) for k, (o, h, l, c) in SETUP.items()}
    I_bear = dsc.mirror(dsc.make_inst("TST", SESS, minutes(refl, order={k: "lh" for k in refl}), warmup=1))
    I_bull = mk(SETUP)
    a = [x for x in scan_forced(I_bull) if x["s"] == S0][0]
    b = [x for x in scan_forced(I_bear) if x["s"] == S0][0]
    assert b["direction"] == "bear" and a["j"] == b["j"]
    assert b["IH"] == pytest.approx(a["IH"] - 200) and b["PB"] == pytest.approx(a["PB"] - 200)
    ga, gb = dict(a, T=105.0), dict(b, T=105.0 - 200)
    ea, eb = dsc.entry_check(I_bull, ga), dsc.entry_check(I_bear, gb)
    for k in ("risk_atr", "room_R", "day_range_atr", "move_atr"):
        assert ea[k] == pytest.approx(eb[k])
    sa = dsc.simulate(I_bull, ok_sig(I_bull, T=101.8))
    gbb = [x for x in scan_forced(I_bear) if x["s"] == S0][0]
    e = int(np.searchsorted(I_bear.m["t0"], gbb["trig_end"]))
    fill = I_bear.m["o"][e] + 0.02
    sb = dsc.simulate(I_bear, dict(gbb, e=e, fill=fill, stop=fill - 0.3, T=101.8 - 200, atr15=0.1))
    assert sa["R"] == pytest.approx(sb["R"]) and sa["exit_reason"] == sb["exit_reason"]


def test_portfolio_one_position_per_instrument():
    t = pd.DataFrame([dict(sym="SPY", entry_time=1, exit_time=10, trig_end=0, R=1.0),
                      dict(sym="SPY", entry_time=5, exit_time=12, trig_end=4, R=1.0),
                      dict(sym="QQQ", entry_time=5, exit_time=12, trig_end=4, R=1.0),
                      dict(sym="SPY", entry_time=10, exit_time=20, trig_end=9, R=1.0)])
    p = dsc.portfolio(t)
    assert sorted(zip(p.sym, p.entry_time)) == [("QQQ", 5), ("SPY", 1), ("SPY", 10)]


def test_daily_context_oracle_on_real_data():
    """Independent re-derivation of the daily context (bullish and bearish) on SPY daily bars."""
    I = dsc.load("SPY")
    ctx = dsc.daily_context(I)
    h, l, c = I.d["h"], I.d["l"], I.d["c"]
    n = len(h)

    def piv(x, i, hi):
        w = x[i - 2:i + 3]
        return (x[i] > max(w[:2]) and x[i] >= max(w[3:])) if hi else (x[i] < min(w[:2]) and x[i] <= min(w[3:]))
    rng = np.random.default_rng(1)
    for s in rng.choice(np.arange(80, n), 120, replace=False):
        x = s - 1
        shs = [i for i in range(2, x - 1) if piv(h, i, True)]
        sls = [i for i in range(2, x - 1) if piv(l, i, False)]
        exp = False
        if shs:
            hs = shs[-1] + int(np.argmax(h[shs[-1]:x + 1]))
            pl = [i for i in sls if i < hs]
            if len(pl) >= 2:
                shp = [i for i in shs if i < pl[-1]]
                if shp:
                    exp = l[pl[-1]] > l[pl[-2]] and h[hs:x + 1].max() > h[shp[-1]] and (c[hs:x + 1] >= l[pl[-1]]).all()
        assert ctx[s] == exp, s
