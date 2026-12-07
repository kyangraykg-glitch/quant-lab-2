"""Lab 3b: the 5m trigger and exits on top of rules v1.2 (docs/rules_lab3b.md v1.1)."""
import hashlib
import json
from dataclasses import replace

import numpy as np
import pandas as pd
import yaml

from lab2.causality import random_cuts
from lab2.config import ROOT, ns
from lab2.detector import mirror
from lab2.exits import B as RUNNER, simulate
from lab2.indicators import atr
from lab3 import detector as d3
from lab3b import config as c3b
from lab3b import detector5m as d5
from lab3b.backtest import EXIT_KIND, make_book5
from lab3b.bars5 import build_all5, truncated_bars5
from lab3b.causality import check
from tests.helpers import minutes_for
from tests.test_detector import DAYS


def _data(seed):
    def path(n):
        rng = np.random.default_rng(seed)
        drift = np.sin(np.arange(n) / 4000.0) * 0.004
        return 100 + np.cumsum(rng.normal(drift, 0.04, n))
    return minutes_for(DAYS, path, seed)


def _p(setup, **kw):
    return replace(d3.Params.from_cfg(c3b.load(), setup), **kw)


def _q():
    return d5.Params5.from_cfg(c3b.load())


def test_rules_hashes_lab3_v12_and_lab3b():
    c3b.check_rules_hash()      # raises SystemExit on any mismatch
    want = {l.split()[1]: l.split()[0] for l in (ROOT / "results" / "rules_lab3b.sha256").read_text().splitlines()}
    assert hashlib.sha256((ROOT / "docs" / "rules_lab3b.md").read_bytes()).hexdigest() == want["docs/rules_lab3b.md"]
    s = yaml.safe_load((ROOT / "config" / "lab3b.yaml").read_text())["trigger5m"]
    assert hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest() == want["config/lab3b.yaml:trigger5m"]


def test_v11_settings():
    c = c3b.load()
    assert c["lab3b.trigger5m.h4_role"] == "tag" and c["lab3b.trigger5m.h4_random_match"] is False
    assert c["lab3b.primary.family_size"] == 6 and c["lab3b.trigger5m.use_15m_trigger"] is False


def test_15m_mode_reproduces_lab3_detector():
    m, sess = _data(1)
    b = build_all5(m, sess, c3b.load())
    for s in "BC":
        p = _p(s, trend_filter=False)
        for d in ("long", "short"):
            r3 = d3.run(b["15m"], b["1h"], b["4h"], p, d, "SYN")
            r = d5.run(b["5m"], b["15m"], b["1h"], b["4h"], p, _q(), d, "SYN", trigger="15m")
            assert r3["state"].equals(r["state"])
            assert [(x["signal_time"], x["entry_open"], x["stop"], x["skip_reason"]) for x in r3["signals"]] == \
                   [(x["signal_time"], x["entry_open"], x["stop"], x["skip_reason"]) for x in r["signals"]]


def test_5m_signals_fill_next_5m_open_and_respect_arming():
    m, sess = _data(2)
    b = build_all5(m, sess, c3b.load())
    b5, b15 = b["5m"], b["15m"]
    a15 = {"long": atr(b15, 14), "short": atr(mirror(b15), 14)}
    n_sig = 0
    for s in "BC":
        p = _p(s, trend_filter=False)
        for d in ("long", "short"):
            sg = 1 if d == "long" else -1
            for x in d5.run(b5, b15, b["1h"], b["4h"], p, _q(), d, "SYN")["signals"]:
                n_sig += 1
                k = x["signal_bar5"]
                assert x["signal_time"] == b5["end"].iloc[k]
                if pd.notna(x["entry_time"]):
                    assert x["entry_time"] == b5.index[k + 1] and x["entry_open"] == b5["open"].iloc[k + 1]
                assert sg * (b5["close"].iloc[k] - x["trigger_level"]) > x["buffer"] - 1e-12
                assert b5.index[k] >= x["pending_time"]                        # Q1: armed bars only
                tl = x["last_bar15"]
                assert b15["end"].iloc[tl] <= x["signal_time"]                 # Q3: a completed 15m bar
                assert tl == x["parent_bar15"] - (0 if x["shared_close"] else 1)
                assert np.isclose(x["atr15"], a15[d][tl])
                assert np.isclose(sg * (x["stop_extreme"] - x["stop"]), 0.25 * x["atr15"])
                if s == "C":                                                   # Q4: P through the 5m bar
                    lo = (b5["low"] if d == "long" else -b5["high"]).to_numpy()
                    j1 = int(np.searchsorted(ns(b15.index), ns([x["H_prev_time"]])[0]))
                    k0 = int(np.searchsorted(ns(b5.index), ns(b15.index)[j1:j1 + 1])[0])
                    assert np.isclose(sg * x["stop_extreme"], lo[k0:k + 1].min())
    assert n_sig > 20


def test_short_is_exact_mirror_of_long():
    m, sess = _data(3)
    b = build_all5(m, sess, c3b.load())
    neg = {k: mirror(v) if k != "1m" else v for k, v in b.items()}
    for s in "BC":
        p = _p(s, trend_filter=False)
        lo = d5.run(b["5m"], b["15m"], b["1h"], b["4h"], p, _q(), "long", "SYN")["signals"]
        sh = d5.run(neg["5m"], neg["15m"], neg["1h"], neg["4h"], p, _q(), "short", "SYN")["signals"]
        assert [x["signal_time"] for x in lo] == [x["signal_time"] for x in sh]
        assert np.allclose([x["stop"] for x in lo], [-x["stop"] for x in sh])


def test_no_partial_5m_bar_after_a_mid_bar_cut():
    m, sess = _data(4)
    c = c3b.load()
    full = build_all5(m, sess, c)["5m"]
    cut = int(ns(full.index)[500]) + 3 * 60_000_000_000        # 3 minutes into a 5m bar
    tb = truncated_bars5(m, sess, c, cut)["5m"]
    assert ns(tb["end"]).max() <= cut
    assert len(tb) == 500 and tb[["open", "high", "low", "close"]].equals(full.iloc[:500][["open", "high", "low", "close"]])


def test_causality_on_synthetic_data():
    m, sess = _data(5)
    c = c3b.load()
    orig = d3.Params.from_cfg
    try:   # trend filter off so many setups occur on a short synthetic sample
        d3.Params.from_cfg = classmethod(lambda cls, cfg, s: replace(orig(cfg, s), trend_filter=False))
        rows = check(m, sess, c, "SYN", ["B", "C"], random_cuts(m, 6, 12))
    finally:
        d3.Params.from_cfg = orig
    assert rows and all(r["pass"] for r in rows), [r for r in rows if not r["pass"]][:2]
    assert sum(r["signals_before_cut"] for r in rows) > 0


def test_time_stop_on_5m_bar_at_entry_time_two_sessions_later():
    m, sess = _data(6)
    b = build_all5(m, sess, c3b.load())
    bk = make_book5(b, "SYN", "long", 2, 14)
    days = sorted(set(b["5m"]["session"]))
    for j in (100, 333, 1000):
        ent = b["5m"].index[j]
        d = days.index(b["5m"]["session"].iloc[j])
        ex = pd.Timestamp(int(bk.m_start[bk.ts_m[j]]), tz="UTC").tz_convert(ent.tz)
        assert bk.ts_mode[j] == 0 and ex.time() == ent.time()
        assert ex.normalize().tz_localize(None) == days[d + 2]


def test_runner_on_5m_bars():
    # 5 minutes per bar. Bar 1 touches T=102 and closes high; bar 2 closes above bar 1's low;
    # bar 3 closes below bar 2's low -> exit at the open of bar 4.
    F = (100, 100.2, 99.8, 100)
    rows = [F] * 5
    rows += [(101, 102.2, 101.5, 102.0)] + [(102.0, 102.3, 101.9, 102.1)] * 4     # bar 1, low 101.5
    rows += [(102.1, 102.4, 102.0, 102.2)] * 5                                    # bar 2, low 102.0
    rows += [(102.2, 102.2, 101.6, 101.7)] * 5                                    # bar 3 closes 101.7 < 102.0
    rows += [(101.3, 101.4, 101.2, 101.3)] * 5                                    # bar 4: exit at its open
    a = np.array(rows, float)
    n = len(a); m5 = np.arange(n) // 5; nb = m5[-1] + 1
    b_m0 = np.arange(nb) * 5; b_m1 = np.minimum(b_m0 + 5, n)
    b_close = np.array([a[b_m1[i] - 1, 3] for i in range(nb)])
    b_low = np.array([a[b_m0[i]:b_m1[i], 2].min() for i in range(nb)])
    pnl, lm, ac, reason, *_ = simulate(a[:, 0], a[:, 1], a[:, 2], a[:, 3], m5, b_close, b_low, b_m0, b_m1,
                                       0, 100.0, 99.0, 102.0, EXIT_KIND["B5"], n, 0)
    assert reason == 3 and lm == 20 and np.isclose(pnl, 1.3)
    assert EXIT_KIND["B5"] == RUNNER
