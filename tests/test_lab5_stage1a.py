"""Stage 1A tests: detectors on hand-built and synthetic series against brute-force references,
alternation, trend readings, protected levels and BOS / CHoCH, the ATR warm-up rule, the safety gate,
an AST scan for forward-looking code, the chart panels (no bar after t), the scorer on synthetic forms
and, where the gitignored data cache is present, the Q62 causality check on a sample of t."""
from __future__ import annotations

import ast
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lab2.config import ns
from lab5 import config as c5
from lab5 import safety, scoring
from lab5 import structure as st
from lab5.structure import common as cm
from lab5.structure import state as stt
from lab5.structure.s2 import zigzag
from lab5.structure.s3 import prominent
from lab5.structure.s4 import ranked

ROOT = c5.ROOT
CFG = c5.load()
H = 3_600_000_000_000          # one hour in ns


# ---------------------------------------------------------------- synthetic bars
def synth(high, low, atr=1.0, tf="1h", warm=0, step=H, sessions=None):
    """One timeframe's bars plus a 1m frame with one 'minute' per bar holding the bar's range, so
    the extreme minute of a swing is the bar's start."""
    high, low = np.asarray(high, float), np.asarray(low, float)
    n = len(high)
    start = pd.DatetimeIndex(pd.Timestamp("2020-01-02 14:30", tz="UTC") + pd.to_timedelta(np.arange(n) * step, "ns"))
    a = np.full(n, float(atr))
    a[:warm] = np.nan
    close = (high + low) / 2
    b = pd.DataFrame({"open": close, "high": high, "low": low, "close": close, "atr": a,
                      "end": start + pd.Timedelta(step, "ns")}, index=start)
    sess = sessions if sessions is not None else np.arange(n) // 7
    m = pd.DataFrame({"high": high, "low": low, "close": close,
                      "session": pd.to_datetime("2020-01-01") + pd.to_timedelta(sess, "D")}, index=start)
    return {tf: b, "1m": m}


def walk(n, seed):
    r = np.random.default_rng(seed)
    c = 100 + np.cumsum(r.normal(0, 1, n))
    return c + r.uniform(0.1, 1, n), c - r.uniform(0.1, 1, n)


def ref_fractal(h, l, n):
    hi = [i for i in range(n, len(h) - n) if h[i] > max(h[i - n:i]) and h[i] >= max(h[i + 1:i + n + 1])]
    lo = [i for i in range(n, len(l) - n) if l[i] < min(l[i - n:i]) and l[i] <= min(l[i + 1:i + n + 1])]
    return hi, lo


@pytest.mark.parametrize("n", [3, 5])
def test_fractal_matches_reference(n):
    h, l = walk(400, n)
    hi, lo = cm.fractal_idx(pd.DataFrame({"high": h, "low": l}), n)
    rh, rl = ref_fractal(h, l, n)
    assert list(hi) == rh and list(lo) == rl


def test_s0_hand_built_and_confirmation():
    h = [1, 2, 3, 9, 3, 2, 1, 2, 3, 4, 5]
    l = [0, 1, 2, 8, 2, 1, 0.5, 1, 2, 3, 4]
    from lab5.structure.fractal import pivots
    sw = pivots(synth(h, l), "1h", 3)
    highs = sw[sw["type"] == 1]
    assert list(highs["ext_idx"]) == [3] and list(highs["c_idx"]) == [6]
    lows = sw[sw["type"] == -1]
    assert list(lows["ext_idx"]) == [6] and list(lows["c_idx"]) == [9]
    assert (sw["e"] <= sw["c"]).all()


def test_atr_warmup_excludes_early_pivots():
    h, l = walk(200, 7)
    from lab5.structure.fractal import pivots
    sw = pivots(synth(h, l, warm=13), "1h", 3)
    assert (sw["ext_idx"] >= 13).all()
    hi, lo = cm.fractal_idx(pd.DataFrame({"high": h, "low": l}), 3)
    assert min(list(hi) + list(lo)) < 13          # the warm-up rule removed something


def test_s3_matches_reference():
    h, l = walk(500, 11)
    bars = synth(h, l, atr=1.5)
    got = prominent(bars, "1h", 3, 1.0, 20)
    rh, rl = ref_fractal(h, l, 3)
    want_h = [i for i in rh if i >= 20 and h[i] - min(l[i - 20:i + 4]) >= 1.5]
    want_l = [i for i in rl if i >= 20 and max(h[i - 20:i + 4]) - l[i] >= 1.5]
    assert sorted(got[got["type"] == 1]["ext_idx"]) == want_h
    assert sorted(got[got["type"] == -1]["ext_idx"]) == want_l


def test_s4_matches_reference():
    h, l = walk(600, 13)
    got = ranked(synth(h, l), "1h", 3, 50)
    rh, rl = ref_fractal(h, l, 3)
    want_h = [i for i in rh if i >= 49 and h[i] > max(h[i - 49:i])]
    want_l = [i for i in rl if i >= 49 and l[i] < min(l[i - 49:i])]
    assert sorted(got[got["type"] == 1]["ext_idx"]) == want_h
    assert sorted(got[got["type"] == -1]["ext_idx"]) == want_l


def test_s2_hand_built():
    # rise to 10 at bar 5, fall to 4 at bar 9, rise again; ATR 1, k = 2
    h = [1, 2, 4, 6, 8, 10, 9, 7, 6, 5, 6, 8, 9]
    l = [0, 1, 3, 5, 7, 9, 8, 6, 5, 4, 5, 7, 8]
    sw = zigzag(synth(h, l), "1h", 2.0)
    got = list(zip(sw["type"], sw["ext_idx"], sw["c_idx"]))
    # the first low (bar 0) confirms at bar 1 (h 2 >= 0 + 2), the high at 5 confirms at bar 6
    # (l 8 <= 10 - 2), the low at 9 confirms at bar 10 (h 6 >= 4 + 2)
    assert got == [(-1, 0, 1), (1, 5, 6), (-1, 9, 10)]


def test_s2_properties():
    h, l = walk(800, 17)
    bars = synth(h, l, atr=1.2)
    sw = zigzag(bars, "1h", 2.0).sort_values("c_idx")
    t = sw["type"].to_numpy()
    assert (t[1:] != t[:-1]).all()                              # raw zigzag swings alternate
    assert (sw["c_idx"] > sw["ext_idx"]).all()                  # the extreme bar never confirms itself
    for _, r in sw.iterrows():
        j = int(r["c_idx"])
        rev = (r["price"] - l[j]) if r["type"] == 1 else (h[j] - r["price"])
        assert rev >= 2.0 * 1.2 - 1e-9


def test_s5_equals_s0_at_default_and_s6_split():
    h, l = walk(3200, 19)
    step15 = H // 4
    b15 = synth(h, l, tf="15m", step=step15, sessions=np.arange(3200) // 26)
    hh, ll = h.reshape(-1, 4).max(1), l.reshape(-1, 4).min(1)
    b1 = synth(hh, ll)["1h"]
    hh4, ll4 = h.reshape(-1, 16).max(1), l.reshape(-1, 16).min(1)
    b4 = synth(hh4, ll4, step=4 * H)["1h"]
    bars = {"1m": b15["1m"], "15m": b15["15m"], "1h": b1, "4h": b4}
    s0, s5 = st.detect(CFG, bars, "S0"), st.detect(CFG, bars, "S5")
    for role in st.ROLES:
        pd.testing.assert_frame_equal(s0[role], s5[role])
    s6 = st.detect(CFG, bars, "S6")
    p = st.defaults(CFG, "S6")
    base = pd.concat([s6["major"], s6["internal"]]).sort_values(["c", "ext_start", "type"])
    from lab5.structure.fractal import pivots
    assert len(base) == len(pivots(bars, "15m", p["base_n_bars"]))
    assert len(s6["context"]) == 0
    # no major before min_legs_in_window legs exist
    legs = pd.concat([s6["major"], s6["internal"]]).dropna(subset=["leg_size"]).sort_values("c")
    first = legs.iloc[:p["min_legs_in_window"]]
    assert not first["major_flag"].any()
    assert s6["major"]["major_flag"].all() and len(s6["major"]) > 0


# ---------------------------------------------------------------- alternation, trend, state
def _sw(rows, start_c=0):
    df = pd.DataFrame(rows, columns=["type", "price"])
    df["c"] = np.arange(len(df)) * 10 + start_c + 10
    df["e"] = df["c"] - 5
    return df


def test_alternate_replace_and_drop():
    df = _sw([(1, 10), (1, 12), (-1, 5), (-1, 6), (1, 11)])
    alt, log = cm.alternate(df)
    assert list(zip(alt["type"], alt["price"])) == [(1, 12), (-1, 5), (1, 11)]
    assert [x["kept_new"] for x in log] == [True, False]
    known = cm.known_at(df, 25)                      # only the first two swings known
    assert list(known["price"]) == [12]


def test_trend_readings():
    up = _sw([(-1, 1), (1, 5), (-1, 2), (1, 6)])
    assert stt.trend(up, "last_two_pivots") == "bullish"
    assert stt.trend(up, "last_three_pivots") == "neutral"
    dn = _sw([(1, 9), (-1, 5), (1, 8), (-1, 4), (1, 7), (-1, 3)])
    assert stt.trend(dn, "last_three_pivots") == "bearish"
    mixed = _sw([(-1, 1), (1, 5), (-1, 0.5), (1, 6)])       # higher high, lower low
    assert stt.trend(mixed, "last_two_pivots") == "neutral"
    dom = _sw([(-1, 1), (1, 10), (-1, 7)])                  # up leg 9 > down leg 3
    assert stt.trend(dom, "dominant_leg") == "bullish"


def test_timeline_bos_protected_choch():
    # 15m closes: build an uptrend L100 H110 L105 H115, BOS up of 115, then a fall through 105
    q = H // 4
    t0 = pd.Timestamp("2020-01-02 14:30", tz="UTC").value
    closes = [107, 108, 109, 112, 113, 114, 116, 117, 110, 106, 104.9, 104.8]
    n = len(closes)
    start = pd.DatetimeIndex(t0 + np.arange(n) * q, tz="UTC")
    b15 = pd.DataFrame({"close": closes, "atr": 1.0, "end": start + pd.Timedelta(q, "ns")}, index=start)
    ends = ns(b15["end"])
    major = pd.DataFrame({"type": [-1, 1, -1, 1], "price": [100.0, 110.0, 105.0, 115.0],
                          "e": [t0 - 4 * H, t0 - 3 * H, t0 - 2 * H, t0 - H],
                          "c": [t0, t0, t0, t0]})
    tl, ev = stt.timeline(major, b15, 0.15, "last_two_pivots")
    kinds = [(x["kind"], x["dir"], x["level"]) for x in ev]
    assert kinds[0] == ("BOS", 1, 115.0)                     # close 116 >= 115.15
    assert ev[0]["end"] == ends[6]
    row = stt.at(tl, ends[7])
    assert row["state"] == "bullish" and row["prot_type"] == -1 and row["prot_price"] == 105.0
    assert ("CHoCH", -1, 105.0) in kinds                     # close 104.8 <= 104.85
    assert next(x for x in ev if x["kind"] == "CHoCH")["end"] == ends[11]
    assert stt.at(tl, ends[11])["prot_type"] == 0
    # nothing after the cut changes the rows before it
    tl2, ev2 = stt.timeline(major, b15, 0.15, "last_two_pivots", upto_ns=int(ends[7]))
    pd.testing.assert_frame_equal(tl2, tl.iloc[:8].reset_index(drop=True))
    assert ev2 == [x for x in ev if x["end"] <= ends[7]]


# ---------------------------------------------------------------- safety and code scan
def test_safety_refuses_after_lock_and_other_symbols():
    with pytest.raises(safety.HoldoutLocked):
        safety.check_request(CFG, "SPY", "2024-12-31", "2025-01-02")
    with pytest.raises(safety.HoldoutLocked):
        safety.check_request(CFG, "SPY", "2024-12-31 20:00", "2024-12-31 21:01")   # 16:01 ET
    with pytest.raises(safety.HoldoutLocked):
        safety.check_request(CFG, "AAPL", "2020-01-02", "2020-01-03")
    with pytest.raises(safety.HoldoutLocked):
        safety.check_request(CFG, "SPY", "2015-12-31", "2016-01-05")
    safety.check_request(CFG, "SPY", "2016-01-04 05:00", "2024-12-31 21:00")      # 16:00 ET is allowed


FORBIDDEN_ARGS = {"horizon", "horizon_bars", "forward", "lookahead", "h_bars", "hold_bars"}
FORBIDDEN_NAMES = {"forward_return", "fwd_return", "mfe", "mae", "pvalue", "p_value", "ttest", "event_study"}


def test_no_forward_looking_code():
    files = list((ROOT / "lab5").rglob("*.py")) + [ROOT / "scripts" / n for n in
                                                    ("lab5_stage1a.py", "lab5_chartreview_score.py",
                                                     "lab5_causality_check.py")]
    for f in files:
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                names = {a.arg.lower() for a in node.args.args + node.args.kwonlyargs}
                assert not names & FORBIDDEN_ARGS, (f, node.name)
                assert node.name.lower() not in FORBIDDEN_NAMES, (f, node.name)
            if isinstance(node, ast.Name):
                assert node.id.lower() not in FORBIDDEN_NAMES, (f, node.id)
            if isinstance(node, ast.Attribute):
                assert node.attr not in ("ttest_ind", "ttest_1samp", "mannwhitneyu", "binomtest"), f
        assert "scipy.stats" not in f.read_text(encoding="utf-8"), f


def test_detector_files_have_hashes_recorded():
    led = json.loads((ROOT / "results" / "lab5_ledger.json").read_text())
    rec = led.get("stage1a_detector_hashes")
    assert rec and rec["status"] == "provisional"
    import hashlib
    for f in sorted((ROOT / "lab5" / "structure").glob("*.py")):
        assert rec["files"][f"lab5/structure/{f.name}"] == hashlib.sha256(f.read_bytes()).hexdigest()


# ---------------------------------------------------------------- scorer on synthetic forms
def _key():
    bars1 = [{"bar": -k, "high": 100 + k % 7, "low": 90 + k % 5, "high_min": 1000 - 60 * k + 10,
              "low_min": 1000 - 60 * k + 20, "close_min": 1000 - 60 * k + 60} for k in range(60)]
    bars15 = [{"bar": -k, "high": 100 + k % 3, "low": 95 - k % 4, "high_min": 1000 - 15 * k + 2,
               "low_min": 1000 - 15 * k + 3, "close_min": 1000 - 15 * k + 15} for k in range(78)]
    p1 = {b["bar"]: b for b in bars1}
    d = {"major": [{"type": 1, "price": p1[-12]["high"], "bar": -12, "e_min": p1[-12]["high_min"],
                    "c_min": p1[-9]["close_min"]},
                   {"type": -1, "price": p1[-30]["low"], "bar": -30, "e_min": p1[-30]["low_min"],
                    "c_min": p1[-27]["close_min"]}],
         "internal": [{"type": -1, "price": bars15[8]["low"], "bar": -8}],
         "trend_major": {"last_two_pivots": "bullish", "last_three_pivots": "neutral", "dominant_leg": "bullish"},
         "trend_internal": {"last_two_pivots": "bearish", "last_three_pivots": "neutral", "dominant_leg": "bearish"},
         "protected": {"type": -1, "price": p1[-30]["low"], "bar_1h": -30, "bar_15m": None},
         "breaks": [{"kind": "BOS", "dir": 1, "bar_15m": -3, "level": 0.0}]}
    out = []
    for i in range(24):
        stratum = "no_majority" if i >= 20 else ("bullish" if i % 2 else "bearish")
        out.append({"chart_id": f"C{i + 1:02d}", "stratum": stratum, "atr15_t": 1.0,
                    "panels": {"1h": bars1, "15m": bars15}, "definitions": {"S0": d, "S1": {**d, "major": []}}})
    return out


def test_parse_line_example():
    r = scoring.parse_line("C07 | 1h: up | 15m: down | 1h swings: H-12@-9 L-30 H-41 | 15m swings: L-8@-6 H-20 "
                           "| protected: L-30 | break: BOS up 15m-3 | late: no")
    assert r["chart_id"] == "C07" and r["trend_1h"] == "bullish" and r["trend_15m"] == "bearish"
    assert r["swings_1h"][0] == {"type": 1, "bar": -12, "rec": -9} and len(r["swings_1h"]) == 3
    assert r["protected"] == {"panel": "1h", "type": -1, "bar": -30}
    assert r["break"] == {"kind": "BOS", "dir": 1, "panel": "15m", "bar": -3}


def test_score_synthetic_perfect_and_wrong_forms():
    key = _key()
    good = "\n".join(f"C{i + 1:02d} | 1h: up | 15m: down | 1h swings: H-12@-9 L-30 | 15m swings: L-8 "
                     f"| protected: L-30 | break: BOS up 15m-3 | late: no" for i in range(24))
    res = scoring.score(CFG, scoring.parse_form(good), key)
    s0 = res["definitions"]["S0"]["clear"]
    assert s0["major_recall"] == 1.0 and s0["major_precision"] == 1.0
    assert s0["trend_state_agreement"] == 1.0 and s0["protected_level_agreement"] == 1.0
    assert s0["break_agreement"] == 1.0 and s0["pass"] is True
    assert s0["counts"]["trend_n"] == 20                       # thresholds on the 20 clear charts only
    assert res["definitions"]["S0"]["no_majority"]["counts"]["trend_n"] == 4
    assert s0["median_owner_lag_min"] == s0["median_algo_lag_min"] and s0["late"] is False
    s1 = res["definitions"]["S1"]["clear"]
    assert s1["major_recall"] == 0.0 and s1["pass"] is False
    bad = good.replace("H-12@-9", "H-20@-9").replace("1h: up", "1h: down")
    r2 = scoring.score(CFG, scoring.parse_form(bad), key)["definitions"]["S0"]["clear"]
    assert r2["major_recall"] == 0.5 and r2["trend_state_agreement"] == 0.0 and r2["pass"] is False
    near = good.replace("H-12@-9", "H-14@-9")                   # within 2 bars, but price must match too
    r3 = scoring.score(CFG, scoring.parse_form(near), key)["definitions"]["S0"]["clear"]
    hi12, hi14 = 100 + 12 % 7, 100 + 14 % 7
    assert r3["major_recall"] == (1.0 if abs(hi12 - hi14) <= 0.25 else 0.5)


def test_match_is_one_to_one():
    panel = {b: {"high": 10.0, "low": 9.0} for b in range(-10, 1)}
    marks = [{"type": 1, "bar": -5}, {"type": 1, "bar": -4}]
    algo = [{"type": 1, "price": 10.0, "bar": -5}]
    assert scoring.match(marks, algo, panel, 2, 0.25) == [(0, 0)]


def test_score_script_refuses_blank_form(tmp_path):
    from scripts import lab5_chartreview_score as sc  # noqa: F401  (import check only)
    blank = tmp_path / "f.md"
    blank.write_text("C01 | 1h: | 15m: | 1h swings: | 15m swings: | protected: | break: | late:\n")
    form = scoring.parse_form(blank.read_text())
    assert not any(f["swings_1h"] or f["trend_1h"] for f in form.values())


# ---------------------------------------------------------------- data-backed checks (cache needed)
def _cached(sym):
    from lab5 import data as d5
    return all(d5.cache_path(CFG, sym, y).exists() for y in range(2016, 2025))


@pytest.fixture(scope="module")
def spy():
    if not _cached("SPY"):
        pytest.skip("Lab 5 data cache not present")
    from lab5 import causality as ca
    from lab5 import data as d5
    sess = d5.dev_sessions(CFG)
    m = d5.load_minutes(CFG, "SPY")
    b = d5.build_bars(CFG, m, sess)
    raw, tls = ca.full_run(CFG, b)
    return {"sess": sess, "m": m, "b": b, "raw": raw, "tls": tls}


def test_data_within_lock(spy):
    assert spy["m"].index.max() + pd.Timedelta(minutes=1) <= safety.dev_end_close(CFG)
    assert spy["m"].index.min() >= safety.dev_start_open(CFG)


def test_no_swing_known_before_its_confirmation(spy):
    for sid in st.IDS:
        for role in st.ROLES:
            sw = spy["raw"][sid][role]
            assert (sw["e"] <= sw["c"]).all() and (sw["ext_end"] <= sw["c"]).all()
            assert not sw["atr_c"].isna().any()
    t = int(ns(spy["b"]["15m"]["end"])[30000])
    for sid in st.IDS:
        for role, sw in st.swings_at(spy["raw"][sid], t).items():
            assert (sw["c"] <= t).all()


def test_panels_hold_no_bar_after_t(spy):
    from lab5 import chartreview as cr
    ends = ns(spy["b"]["15m"]["end"])
    for t in ends[[5000, 20000, 40000, 58000]]:
        pn = cr.panels(CFG, spy["b"], int(t))
        for tf in cr.PANELS:
            assert (ns(pn[tf]["end"]) <= t).all()
            assert pn[tf]["bar"].iloc[-1] == 0


def test_causality_sample(spy):
    """Q62 on a small sample here; scripts/lab5_causality_check.py runs the full 200 t per symbol."""
    from lab5 import causality as ca
    ts = ca.candidate_ts(CFG, spy["b"], 6, CFG["stage1a.truncation_test.seed"])
    for t in ts:
        assert ca.check_one(CFG, spy["m"], spy["sess"], spy["b"], spy["raw"], spy["tls"], int(t)) == []
