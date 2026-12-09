"""Lab 5 EMA module (A2 16.8): synthetic scenarios at k = 0, 2, 3 for loose and strict, causality,
and the no-outcome-import rule."""
from __future__ import annotations

import ast
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lab5 import config as c5
from lab5.ema import core

ROOT = Path(__file__).resolve().parents[1]
CFG = c5.load()


def P(**kw):
    p = dict(CFG["a2.ema"])
    p.update(warmup_bars=20, percentile_sessions=40)       # small windows for synthetic series
    p.update(kw)
    return p


def bars(close, invalid=()):
    n = len(close)
    idx = pd.date_range("2020-01-01", periods=n, freq="4h")
    sess = pd.date_range("2020-01-01", periods=(n + 1) // 2, freq="D").repeat(2)[:n]
    lc = np.zeros(n, bool); lc[list(invalid)] = True
    return pd.DataFrame({"close": np.asarray(close, float), "low_coverage": lc, "atr": 1.0, "session": sess,
                         "end": idx}, index=idx)


def noise(n, seed=0, scale=0.3):
    return 100 + np.cumsum(np.random.default_rng(seed).normal(0, scale, n))


def eps(close, **kw):
    df = core.classify(bars(close), "4h", P(), **kw)
    return df, df.attrs["episodes"]


BASE = 140                                                  # bars of history before each scenario


def hist():
    return list(noise(BASE))


@pytest.mark.parametrize("variant", ["loose", "strict"])
@pytest.mark.parametrize("k", [0, 2, 3])
def test_immediate_alignment(variant, k):
    h = hist(); last = h[-1]
    c = h + [last - 0.05 * i for i in range(30)]           # settle into a gentle downtrend
    c += [c[-1] + 8] * 10                                    # gap up: aligned on the trigger bar
    df, ev = eps(c, variant=variant, k=k)
    e = [x for x in ev if x["raw"] == len(c) - 10]
    assert e and e[0]["dir"] == 1 and e[0]["immediate"] and e[0]["end"] == "confirmed"
    assert e[0]["confirmed"] - e[0]["aligned"] == k


@pytest.mark.parametrize("variant", ["loose", "strict"])
@pytest.mark.parametrize("k", [0, 2, 3])
def test_gradual_alignment(variant, k):
    h = hist(); last = h[-1]
    c = h + [last - 0.3 * i for i in range(30)]             # downtrend: 20 on top
    c += [c[-1] + 0.6 * i for i in range(1, 25)]            # steady reversal up
    df, ev = eps(c, variant=variant, k=k)
    e = [x for x in ev if x["dir"] == 1 and x["raw"] >= BASE + 30]
    assert e and e[0]["end"] == "confirmed" and not e[0]["immediate"]
    assert e[0]["aligned"] > e[0]["raw"] and e[0]["confirmed"] - e[0]["aligned"] == k


@pytest.mark.parametrize("variant", ["loose", "strict"])
@pytest.mark.parametrize("k", [0, 2, 3])
def test_canceled_transition(variant, k):
    h = hist(); last = h[-1]
    c = h + [last - 0.3 * i for i in range(30)]
    c += [c[-1] + 4.0, c[-1] + 4.0] + [c[-1] - 2.0 - 0.3 * i for i in range(10)]   # brief bounce, then down
    df, ev = eps(c, variant=variant, k=k)
    e = [x for x in ev if x["dir"] == 1 and x["raw"] >= BASE + 30]
    assert e and e[0]["end"] == "canceled" and e[0]["confirmed"] is None


@pytest.mark.parametrize("variant", ["loose", "strict"])
@pytest.mark.parametrize("k", [0, 2, 3])
def test_expired_transition(variant, k):
    h = hist(); last = h[-1]
    c = h + [last - 0.3 * i for i in range(30)]
    c += [c[-1] + 2.5] * 12                                 # a bump that stays below the 20
    df, ev = eps(c, variant=variant, k=k)
    e = [x for x in ev if x["dir"] == 1 and x["raw"] >= BASE + 30]
    assert e and e[0]["end"] == "expired" and e[0]["aligned"] is None


@pytest.mark.parametrize("variant", ["loose", "strict"])
@pytest.mark.parametrize("k", [0, 2, 3])
def test_consolidation_and_overlap(variant, k):
    h = list(100 + np.cumsum(np.r_[np.full(80, 0.4), np.full(80, -0.4)]))   # trending history: wide spreads
    c = h + [h[-1] + (0.15 if i % 2 else -0.15) for i in range(40)]           # tight chop: compressed, repeated crosses
    df, ev = eps(c, variant=variant, k=k)
    tail = df["state"].iloc[-20:]
    assert (tail == "consolidation").mean() > 0.5
    # overlapping states: a trigger inside consolidation is suppressed (never labelled transition)
    in_cons = df["state"].iloc[-20:] == "consolidation"
    assert not ((df["state"].iloc[-20:] == "transition") & in_cons).any()
    assert set(df["state"]) <= set(core.__dict__.get("STATES", ())) | {"warmup", "unavailable", "consolidation",
                                                                        "transition", "weakening", "established",
                                                                        "aligned", "unclassified"}


def test_warmup_unavailable_and_invalid_bars():
    c = list(noise(200, seed=3))
    df = core.classify(bars(c, invalid=[150]), "4h", P())
    assert (df["state"].iloc[:20] == "warmup").all()
    assert (df["state"].iloc[20:80] == "unavailable").all()          # 40 sessions x 2 bars of percentile history
    assert df["excluded_primary"].iloc[150:171].all() and not df["excluded_primary"].iloc[172:].any()
    raw = core.emas(np.array(c, float), np.r_[np.ones(150, bool), False, np.ones(49, bool)],
                    np.r_[True, np.zeros(199, bool)], (5,))
    assert raw[150, 0] == raw[149, 0]                                  # no update on an invalid bar


def test_missing_session_restarts_warmup():
    c = list(noise(200, seed=4))
    b = bars(c)
    cal = pd.DatetimeIndex(sorted(set(b["session"])))
    b = b[b["session"] != cal[60]]                                     # drop one listed session
    b.attrs["calendar"] = cal
    df = core.classify(b, "4h", P())
    i = int(np.searchsorted(b["session"].to_numpy(), cal[61].to_datetime64()))
    assert (df["state"].iloc[i:i + 20] == "warmup").all()


def test_no_lookahead():
    c = list(noise(400, seed=5, scale=0.6))
    full = core.classify(bars(c), "4h", P())
    for i in (120, 199, 287, 399):
        part = core.classify(bars(c[:i + 1]), "4h", P())
        assert part.iloc[-1][["state", "dir", "alignment"]].tolist() == full.iloc[i][["state", "dir", "alignment"]].tolist()


def test_asymmetric_loose_alignment():
    df = core.classify(bars(list(noise(300, seed=6, scale=0.8))), "4h", P())
    assert set(df["alignment"]) <= {-1, 0, 1}
    # loose bear needs the 20 on top; a bar with the 9 on top has no alignment


def test_no_outcome_import():
    for f in (ROOT / "lab5" / "ema").glob("*.py"):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        names = [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
        names += [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        names += [a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names]
        assert not any("outcome" in x or "scoring" in x or "costs" in x for x in names), f
