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
    p = detector.Params.from_cfg(c, "E2")
    fr = run_on(full, p, "long", "SYN")
    assert fr["signals"]
    for s in fr["signals"][:5]:
        cut = int(ns([s["signal_time"]])[0])
        cr = run_on(truncated_bars(m, sess, c, cut), p, "long", "SYN")
        assert compare(fr, cr, cut) == []
        assert cr["signals"][-1]["skip_reason"] == "no_next_bar"
