"""Lab 3 detectors (Setups B and C): rules hash, causality, fills, mirror, hand-made edge cases."""
import hashlib
import json
from dataclasses import replace

import numpy as np
import pandas as pd
import yaml

from lab2.bars import build_all
from lab2.causality import random_cuts
from lab2.config import ROOT, ns
from lab2.detector import mirror
from lab2.pivots import find_pivots
from lab3 import config as l3config
from lab3 import detector
from lab3.causality import check
from tests.helpers import minutes_for
from tests.test_detector import DAYS

TZ = "America/New_York"


def _data(seed):
    def path(n):
        rng = np.random.default_rng(seed)
        drift = np.sin(np.arange(n) / 4000.0) * 0.004
        return 100 + np.cumsum(rng.normal(drift, 0.04, n))
    return minutes_for(DAYS, path, seed)


def _p(setup, **kw):
    return replace(detector.Params.from_cfg(l3config.load(), setup), **kw)


def test_rules_lab3_hash_unchanged():
    want = {l.split()[1]: l.split()[0] for l in (ROOT / "results" / "rules_lab3.sha256").read_text().splitlines()}
    assert hashlib.sha256((ROOT / "docs" / "rules_lab3.md").read_bytes()).hexdigest() == want["docs/rules_lab3.md"]
    s = yaml.safe_load((ROOT / "config" / "lab3.yaml").read_text())["setups"]
    assert hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest() == want["config/lab3.yaml:setups"]


def test_q4_one_close_rule_for_both_setups():
    c = l3config.load()
    assert c["lab3.setups.hl_cancel.B"] == "close" and c["lab3.setups.hl_cancel.C"] == "close"


def test_signals_fill_next_open_and_levels_hold():
    m, sess = _data(1)
    b = build_all(m, sess, l3config.load())
    for s in "BC":
        for tf in (True, False):
            p = _p(s, trend_filter=tf)
            for d in ("long", "short"):
                r = detector.run(b["15m"], b["1h"], b["4h"], p, d, "SYN")
                sg = 1 if d == "long" else -1
                for x in r["signals"]:
                    t = x["signal_bar"]
                    assert x["entry_time"] == b["15m"].index[t + 1]
                    assert x["entry_open"] == b["15m"]["open"].iloc[t + 1]
                    close = b["15m"]["close"].iloc[t]
                    assert sg * (close - x["trigger_level"]) > x["buffer"] - 1e-12
                    assert sg * (x["trigger_level"] - x["stop"]) > 0
                    assert sg * (x["stop_extreme"] - x["stop"]) > 0
                    if tf:
                        assert x["trend_1h"]                        # v1.2: 1h only; 4h is a tag
                    if s == "C":
                        assert x["signal_time"] > x["pending_time"]  # v1.2: not on the confirming bar
                    if s == "B":
                        assert x["touch_bar"] > x["line_i2"] + p.swing_n     # Q5: after L2 is confirmed
                        assert x["line_i2"] - x["line_i1"] >= p.line_min_gap_bars
                        assert sg * (x["line_p2"] - x["line_p1"]) > 0
                        assert t > x["touch_bar"] and x["line_touches"] >= 3


def test_short_is_exact_mirror_of_long():
    m, sess = _data(2)
    b = build_all(m, sess, l3config.load())
    neg = {k: mirror(v) if k != "1m" else v for k, v in b.items()}
    for s in "BC":
        p = _p(s, trend_filter=False)
        a = detector.run(b["15m"], b["1h"], b["4h"], p, "short", "SYN")["signals"]
        z = detector.run(neg["15m"], neg["1h"], neg["4h"], p, "long", "SYN")["signals"]
        assert len(a) == len(z) and len(a) > 0
        for x, y in zip(a, z):
            assert x["signal_time"] == y["signal_time"] and np.isclose(x["trigger_level"], -y["trigger_level"])


def test_causality_on_synthetic_data():
    m, sess = _data(3)
    c = l3config.load()
    import lab3.causality as lc
    orig = detector.Params.from_cfg
    try:   # trend filter off so many setups occur on a short synthetic sample
        detector.Params.from_cfg = classmethod(lambda cls, cfg, s: replace(orig(cfg, s), trend_filter=False))
        rows = check(m, sess, c, "SYN", ["B", "C"], random_cuts(m, 6, 11))
    finally:
        detector.Params.from_cfg = orig
    assert rows and all(r["pass"] for r in rows), [r for r in rows if not r["pass"]][:2]


def _bars_from_15m(lows, highs, closes, opens=None):
    """Hand-made 15m bars on consecutive 15m slots of real sessions (26 per session)."""
    n = len(lows)
    days = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2019-03-04", periods=n // 26 + 2)]
    start = []
    for dd in days:
        start += list(pd.date_range(f"{dd} 09:30", periods=26, freq="15min", tz=TZ))
    start = pd.DatetimeIndex(start[:n])
    opens = closes if opens is None else opens
    df = pd.DataFrame({"open": opens, "high": highs, "low": lows, "close": closes, "volume": 1.0,
                       "session": start.normalize().tz_localize(None), "end": start + pd.Timedelta(minutes=15)},
                      index=start)
    return df


def test_15m_pivot_invisible_until_three_bars_close():
    lows = np.array([10, 9, 8, 7, 8, 9, 10, 11, 12], float)
    b = _bars_from_15m(lows, lows + 1, lows + 0.5)
    h, l = find_pivots(b, 3)
    assert list(l.idx) == [3]
    assert l.known(ns(b["end"])[5]) == 0 and l.known(ns(b["end"])[6]) == 1


def _flat_1h(b15):
    """1h and 4h bars that keep HL far below and trend irrelevant (trend filter off in these tests)."""
    h = b15.copy()
    h["low"] = 0.5
    return h


def _b_case(drop_before_touch: bool):
    # 15m lows: pivot L1 at bar 3 (low 10), pivot L2 at bar 14 (low 11): line slope 1/11 per bar.
    n = 40
    lows = np.full(n, 20.0)
    lows[0:7] = [13, 12, 11, 10, 11, 12, 13]
    lows[11:18] = [14, 13, 12, 11, 12, 13, 14]
    highs = lows + 2.0
    highs[8] = 30.0                      # resistance R: a confirmed swing high at bar 8
    closes = lows + 1.0
    line = lambda t: 11 + (11 - 10) / 11 * (t - 14)
    tb = 22                              # touch bar: low on the line, close above it
    lows[18:tb] = [line(t) + 3 for t in range(18, tb)]
    closes[18:tb] = lows[18:tb] + 0.5
    highs[18:tb] = lows[18:tb] + 1.0
    if drop_before_touch:
        closes[19] = line(19) - 5.0      # a close far below the line kills it for good
        lows[19] = closes[19] - 0.2
    lows[tb], closes[tb], highs[tb] = line(tb), line(tb) + 0.5, line(tb) + 1.0
    lows[tb + 1:tb + 4] = line(tb) + 1
    closes[tb + 1:tb + 3] = line(tb) + 1.5
    highs[tb + 1:tb + 4] = line(tb) + 2
    closes[tb + 3], highs[tb + 3] = 40.0, 41.0       # trigger: close above R + buffer
    lows[tb + 4:] = 39.0; closes[tb + 4:] = 39.5; highs[tb + 4:] = 40.0
    b = _bars_from_15m(lows, highs, closes)
    return b, tb


def test_setup_b_touch_trigger_and_fill():
    b, tb = _b_case(False)
    p = _p("B", trend_filter=False, atr_length=3)
    r = detector.run(b, b, b, p, "long", "HAND")      # the same bars serve as 1h: HL = 15m swing lows
    assert len(r["signals"]) == 1
    s = r["signals"][0]
    assert s["touch_bar"] == tb and s["signal_bar"] == tb + 3
    h, _ = find_pivots(b, 3)
    R = h.price[h.known(ns(b["end"])[tb]) - 1]          # latest swing high confirmed at the touch
    assert s["trigger_level"] == R
    assert s["entry_open"] == b["open"].iloc[tb + 4]
    assert np.isclose(s["stop"], b["low"].iloc[tb] - 0.25 * s["atr15"])


def test_setup_b_dropped_line_never_returns():
    b, tb = _b_case(True)
    p = _p("B", trend_filter=False, atr_length=3)
    r = detector.run(b, b, b, p, "long", "HAND")
    assert r["signals"] == []
    line = r["state"]["line"].to_numpy()
    assert np.isfinite(line[18]) and np.isnan(line[19]) and np.isnan(line[20]) and np.isnan(line[21])
    b2, _ = _b_case(False)
    assert len(detector.run(b2, b2, b2, p, "long", "HAND")["signals"]) == 1   # control: alive line fires


def test_v12_trend_1h_only_and_4h_is_a_tag():
    c = l3config.load()
    assert list(c["lab3.setups.trend_timeframes"]) == ["1h"]
    assert c["lab3.setups.c_min_bars_after_pullback_confirm"] == 1
    m, sess = _data(4)
    b = build_all(m, sess, c)
    seen_4h_false = False
    for s in "BC":
        for d in ("long", "short"):
            for x in detector.run(b["15m"], b["1h"], b["4h"], _p(s), d, "SYN")["signals"]:
                assert x["trend_1h"]
                seen_4h_false |= not x["trend_4h"]
    assert seen_4h_false        # signals occur against the 4h trend, so the 4h is not filtering
