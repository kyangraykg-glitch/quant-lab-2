import numpy as np
import pandas as pd

from lab2 import detector
from lab2.bars import build_all
from lab2.config import ns
from lab2.causality import compare, random_cuts, run_on, truncated_bars
from tests.helpers import cfg, minutes_for

DAYS = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2019-01-02", "2019-06-28")
        if d.strftime("%Y-%m-%d") not in {"2019-01-21", "2019-02-18", "2019-04-19", "2019-05-27"}]


def _data(seed):
    def path(n):
        rng = np.random.default_rng(seed)
        drift = np.sin(np.arange(n) / 4000.0) * 0.004
        return 100 + np.cumsum(rng.normal(drift, 0.04, n))
    return minutes_for(DAYS, path, seed)


def test_signals_fill_next_open_and_rules_hold():
    m, sess = _data(1)
    c = cfg()
    b = build_all(m, sess, c)
    p = detector.Params.from_cfg(c, "E4")
    for d in ("long", "short"):
        r = run_on(b, p, d, "SYN")
        b15 = b["15m"]
        for s in r["signals"]:
            t = s["signal_bar"]
            assert s["entry_time"] == b15.index[t + 1]
            assert s["entry_open"] == b15["open"].iloc[t + 1]
            close = b15["close"].iloc[t]
            sg = 1 if d == "long" else -1
            assert sg * (close - s["support"]) >= s["buffer"] - 1e-12
            assert sg * (s["support"] - s["stop"]) > 0
            assert sg * (s["target"] - s["support"]) > 0 and sg * (s["support"] - s["invalidation"]) > 0
            assert s["trend_1h"] and s["trend_4h"]


def test_short_is_exact_mirror_of_long():
    m, sess = _data(2)
    c = cfg()
    b = build_all(m, sess, c)
    neg = {k: detector.mirror(v) if k != "1m" else v for k, v in b.items()}
    p = detector.Params.from_cfg(c, "E2")
    short = run_on(b, p, "short", "SYN")["signals"]
    long_on_neg = run_on(neg, p, "long", "SYN")["signals"]
    assert len(short) == len(long_on_neg)
    for a, z in zip(short, long_on_neg):
        assert a["signal_time"] == z["signal_time"] and np.isclose(a["support"], -z["support"])


def test_causality_on_synthetic_data():
    m, sess = _data(3)
    c = cfg()
    full = build_all(m, sess, c)
    for v in ("E1", "E4", "ABL"):
        p = detector.Params.from_cfg(c, v)
        fr = {d: run_on(full, p, d, "SYN") for d in ("long", "short")}
        for cut in random_cuts(m, 6, seed=5, skip_frac=0.3):
            tb = truncated_bars(m, sess, c, int(cut))
            for d in ("long", "short"):
                assert compare(fr[d], run_on(tb, p, d, "SYN"), int(cut)) == []


def test_causality_test_catches_lookahead(monkeypatch):
    """A deliberately leaky detector (pivots usable at the pivot bar, without the N-bar
    confirmation lag) must fail the check."""
    from lab2 import pivots

    real = pivots.find_pivots

    def leaky(bars, n):
        hs, ls = real(bars, n)
        end = ns(bars["end"])
        for pv in (hs, ls):
            pv.confirmed_ns = end[pv.idx] if len(pv.idx) else pv.confirmed_ns
        return hs, ls

    monkeypatch.setattr(detector, "find_pivots", leaky)
    m, sess = _data(4)
    c = cfg()
    full = build_all(m, sess, c)
    p = detector.Params.from_cfg(c, "ABL")
    fr = run_on(full, p, "long", "SYN")
    fails = 0
    for cut in random_cuts(m, 6, seed=9, skip_frac=0.3):
        tb = truncated_bars(m, sess, c, int(cut))
        fails += bool(compare(fr, run_on(tb, p, "long", "SYN"), int(cut)))
    assert fails > 0


def test_cut_right_after_a_signal_bar():
    """Regression: the state on the signal bar must not depend on whether a next bar exists."""
    m, sess = _data(3)
    c = cfg()
    full = build_all(m, sess, c)
    p = detector.Params.from_cfg(c, "ABL")
    fr = run_on(full, p, "long", "SYN")
    assert fr["signals"]
    for s in fr["signals"][:5]:
        cut = int(ns([s["signal_time"]])[0])
        cr = run_on(truncated_bars(m, sess, c, cut), p, "long", "SYN")
        assert compare(fr, cr, cut) == []
        assert cr["signals"][-1]["skip_reason"] == "no_next_bar"


def test_v12_arm_depth_and_min_target():
    from lab2.indicators import atr
    m, sess = _data(1)
    c = cfg()
    b = build_all(m, sess, c)
    p = detector.Params.from_cfg(c, "ABL")
    assert p.arm_depth_atr == 1.0 and p.min_target_r == 1.0
    a15 = atr(b["15m"], p.atr_length)
    ends = b["15m"]["end"]
    n_checked = 0
    for d in ("long", "short"):
        sg = 1 if d == "long" else -1
        for s in run_on(b, p, d, "SYN")["signals"]:
            i = int(np.flatnonzero(ends == s["arm_time"])[0])
            ext = b["15m"]["low"].iloc[i] if d == "long" else b["15m"]["high"].iloc[i]
            assert sg * (s["support"] - ext) >= p.arm_depth_atr * a15[i] - 1e-9
            if s["skip_reason"] == "":
                assert s["target_r_at_open"] >= p.min_target_r
            n_checked += 1
    assert n_checked > 0


def test_episodes_and_clusters():
    from lab2.calendar import sessions
    from lab2.episodes import assign_clusters, assign_episodes, episode_table
    sess = sessions("2019-03-04", "2019-03-29", "XNYS", "America/New_York")
    t = lambda s: pd.Timestamp(s, tz="America/New_York")
    sig = pd.DataFrame({
        "symbol": ["SPY", "SPY", "SPY", "SPY", "QQQ", "QQQ"],
        "direction": ["long"] * 6,
        "support": [10.0, 10.0, 10.0, 11.0, 5.0, 5.0],
        "signal_time": [t("2019-03-04 10:00"), t("2019-03-06 15:00"), t("2019-03-07 10:00"),
                        t("2019-03-05 11:00"), t("2019-03-07 12:00"), t("2019-03-25 12:00")]})
    df = assign_episodes(sig, sess, 2)
    ep = episode_table(df)
    # SPY 10.0: Mar 4 and Mar 6 (2 sessions later) together; Mar 7 (3 later) new episode
    spy10 = ep[(ep.symbol == "SPY") & (ep.support == 10.0)].sort_values("first_session")
    assert list(spy10["signals"]) == [2, 1]
    assert len(ep) == 5
    cl = assign_clusters(ep, 2)
    assert cl["cluster_id"].nunique() == 2   # everything in Mar 4-7 joins; Mar 25 alone


def test_time_stop_calendar():
    from lab2.timestop import TimeStop
    m, sess = minutes_for(["2019-11-25", "2019-11-26", "2019-11-27", "2019-11-29", "2019-12-02"])
    b = build_all(m, sess, cfg())["15m"]
    ts = TimeStop(b, 2)
    tz = "America/New_York"
    # Mon 10:00 entry -> Wed 10:00
    assert ts.exit_ns(pd.Timestamp("2019-11-25 10:00", tz=tz)) == pd.Timestamp("2019-11-27 10:00", tz=tz).value
    # Tue 14:00 entry -> Fri 11-29 (Thanksgiving skipped) is an early close (13:00): exit at its last close
    assert ts.exit_ns(pd.Timestamp("2019-11-26 14:00", tz=tz)) == pd.Timestamp("2019-11-29 13:00", tz=tz).value
    # Wed 14:00 entry -> Mon 12-02 14:00 (Wed -> Fri is one trading day, Mon is two)
    assert ts.exit_ns(pd.Timestamp("2019-11-27 14:00", tz=tz)) == pd.Timestamp("2019-12-02 14:00", tz=tz).value
    # Tue 10:00 entry -> Fri (Thanksgiving skipped) 10:00
    assert ts.exit_ns(pd.Timestamp("2019-11-26 10:00", tz=tz)) == pd.Timestamp("2019-11-29 10:00", tz=tz).value
