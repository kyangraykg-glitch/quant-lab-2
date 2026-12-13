"""Revised B1 V2: synthetic causality, lifecycle, execution and replay-identity tests.
Run from research/asps/source with PYTHONPATH=.:..:../execution_foundation:../capped_entry:../b1v2"""
import numpy as np
import pandas as pd
import pytest

import b1v2 as B
import model as F
from capped import capped_plan
from lab5.structure.common import fractal_idx
from model import Contract, MIN
from scripts.strategy_v2 import rules

C = Contract(1, .02, .02, .02, .01, .02, .04)
FIVE = 5 * MIN
T0 = pd.Timestamp("2019-03-05 14:30", tz="UTC").value


# ---------------------------------------------------------------- synthetic worlds
def world(bars5, ctx=None, k=None):
    """bars5: (n5, 4) open/high/low/close. 15m bars = consecutive triples. k truncates to the first k 5m bars
    (a trailing partial 15m bar is kept as a bar in progress, as at a real decision time)."""
    b5 = np.asarray(bars5, float)
    full15 = len(b5) // 3
    if k is not None:
        b5 = b5[:k]
    n5 = len(b5)
    n15 = -(-n5 // 3)
    start5 = T0 + np.arange(n5, dtype=np.int64) * FIVE
    end5 = start5 + FIVE
    O15 = np.array([b5[3 * i, 0] for i in range(n15)])
    H15 = np.array([b5[3 * i:3 * i + 3, 1].max() for i in range(n15)])
    L15 = np.array([b5[3 * i:3 * i + 3, 2].min() for i in range(n15)])
    C15 = np.array([b5[min(3 * i + 2, n5 - 1), 3] for i in range(n15)])
    start15 = T0 + np.arange(n15, dtype=np.int64) * 3 * FIVE
    t15 = start15 + 3 * FIVE
    df15 = pd.DataFrame({"high": H15, "low": L15})
    hi, lo = fractal_idx(df15, 2)
    ctx = ctx or {}
    def c(name, default):
        v = ctx.get(name)
        return (np.full(full15, default) if v is None else np.asarray(v))[:n15]
    a = {"t15": t15, "H": H15, "L": L15, "C": C15, "O": O15, "A": c("A", 1.0).astype(float),
         "st1h": c("st1h", "bullish").astype(object), "al1h": c("al1h", 1).astype(int),
         "st4h": c("st4h", "bullish").astype(object), "lo1h": c("lo1h", np.nan).astype(float),
         "last15": c("last15", False).astype(bool), "mask": c("mask", True).astype(bool),
         "fe": hi, "fc": hi + 2, "fp": H15[hi], "session": np.full(n15, "s", dtype=object)}
    hi5, _ = fractal_idx(pd.DataFrame({"high": b5[:, 1], "low": b5[:, 2]}), 2)
    f = {"end5": end5, "start5": start5, "O5": b5[:, 0], "H5": b5[:, 1], "L5": b5[:, 2], "C5": b5[:, 3],
         "hi5": np.sort(hi5), "q5": np.searchsorted(t15, end5, "right") - 1,
         "qq5": np.searchsorted(t15, end5, "left"), "start15": start15}
    return a, f


def run(a, f):
    opps = B.recognize_b(a)
    return B.decide_b(a, f, opps, "SYM")


def path(closes, first_open=None, wick=.05):
    out, prev = [], closes[0] if first_open is None else first_open
    for i, x in enumerate(closes):
        o = prev if not (i == 0 and first_open is not None) else first_open
        out.append((o, max(o, x) + wick, min(o, x) - wick, x))
        prev = x
    return out


def expand(c15, start):
    closes, prev = [], start
    for x in c15:
        closes += list(np.linspace(prev, x, 4)[1:])
        prev = x
    return closes


BASE15 = ([100 + .3 * k for k in range(10)] + [103.0] + list(np.linspace(102.7, 100.5, 9))
          + list(np.linspace(101.0, 106.0, 11)))           # 15m bars 0..30; P0 at 15m bar 30
CORR = [105.6, 105.2, 104.8, 104.6, 105.0, 105.3, 105.1, 104.7, 104.3, 104.25, 104.6, 105.0,
        105.5, 105.8, 105.9, 106.4, 106.6, 106.8]


def scenario(corr=CORR, tail=12, ctx_fn=None):
    pre = path(expand(BASE15, 99.7), first_open=99.7)
    post = path(corr + [corr[-1] + .1 * (i + 1) for i in range(tail)], first_open=105.8)
    bars = pre + post
    bars = bars[:len(bars) // 3 * 3]
    n15 = len(bars) // 3
    ctx = ctx_fn(n15) if ctx_fn else None
    return world(bars, ctx), len(pre)


# ---------------------------------------------------------------- independent oracle
def oracle(a, f, sym="SYM"):
    H, L, Cc, A, t15 = a["H"], a["L"], a["C"], a["A"], a["t15"]
    n = len(Cc)
    H5, L5, C5, end5 = f["H5"], f["L5"], f["C5"], f["end5"]
    def frac_hi(h, i, k=2):
        return all(h[i] > h[i - d] for d in range(1, k + 1)) and all(h[i] >= h[i + d] for d in range(1, k + 1))
    fr15 = [i for i in range(2, n - 2) if frac_hi(H, i)]
    fr5 = [i for i in range(2, len(H5) - 2) if frac_hi(H5, i)]
    opps = []
    for i0 in fr15:
        c0 = i0 + 2
        if i0 < 26 or c0 >= n or not a["mask"][c0]:
            continue
        P0 = H[i0]
        if P0 != max(H[i0 - 26:i0 + 1]) or a["st1h"][c0] != "bullish" or a["al1h"][c0] == -1:
            continue
        o = min(range(i0 - 26, i0 + 1), key=lambda x: (L[x], x))
        prior = [k for k in fr15 if k + 2 <= o]
        if o >= i0 or not prior or not P0 > H[prior[-1]]:
            continue
        opps.append((i0, c0, P0, o, L[o]))
    rows = []
    for idx, (i0, c0, P0, o, O_low) in enumerate(opps):
        nxt_c0 = opps[idx + 1][1] if idx + 1 < len(opps) else None
        inside = [b for b in range(len(H5)) if f["start5"][b] >= f["start15"][i0] and end5[b] <= t15[i0]]
        p_bar = [b for b in inside if H5[b] == P0][-1]
        hi_t = t15[min(i0 + 30, n - 1)]
        for b in range(p_bar + 1, len(H5)):
            tau = end5[b]
            if not t15[c0] <= tau <= hi_t:
                continue
            if nxt_c0 is not None and t15[nxt_c0] <= tau:
                continue
            if any(t15[j] <= tau and (Cc[j] > P0 or a["st1h"][j] != "bullish") for j in range(c0, n)):
                continue
            if any(L5[k] <= O_low or L5[k] <= a["lo1h"][f["q5"][k]] for k in range(p_bar + 1, b + 1)):
                continue
            q = f["q5"][b]
            cl = min(L5[p_bar + 1:b + 1])
            ext_b = max(k for k in range(p_bar + 1, b + 1) if L5[k] == cl)
            cands = [v for v in fr5 if p_bar < v < ext_b and v + 2 <= b and H5[v] < P0 and H5[v] - cl >= .5 * A[q]]
            if not cands:
                continue
            T = H5[cands[-1]]
            if not (C5[b] > T and C5[b - 1] <= T):
                continue
            qq = f["qq5"][b]
            why = None
            if C5[b] - T > .5 * A[q]:
                why = "extended beyond the reference"
            elif qq >= n or not a["mask"][qq]:
                why = "reserved or out-of-period session"
            elif a["st1h"][q] != "bullish" or a["al1h"][q] == -1:
                why = "1h context not bullish"
            elif a["st4h"][q] == "bearish":
                why = "4h context bearish"
            rows.append((f"B+1:{i0}", int(tau), float(T), float(cl), why))
    return rows


def random_world(seed, n15=420, k=None):
    rng = np.random.default_rng(seed)
    n5 = 3 * n15
    steps = rng.normal(.012, .18, n5)
    closes = 100 + np.cumsum(steps)
    closes = np.round(closes, 2)          # price grid creates equal highs (tie rules)
    opens = np.r_[100., closes[:-1]]
    wick_h = np.round(np.abs(rng.normal(0, .06, n5)), 2)
    wick_l = np.round(np.abs(rng.normal(0, .06, n5)), 2)
    bars = np.c_[opens, np.maximum(opens, closes) + wick_h, np.minimum(opens, closes) - wick_l, closes]
    def blocks(choices, p, size):
        out, cur = [], rng.choice(choices, p=p)
        for _ in range(size):
            if rng.random() < .04:
                cur = rng.choice(choices, p=p)
            out.append(cur)
        return np.array(out, dtype=object)
    lo15 = pd.Series(bars[:, 2]).groupby(np.arange(n5) // 3).min().to_numpy()
    ctx = {"st1h": blocks(["bullish", "neutral", "bearish"], [.75, .15, .1], n15),
           "al1h": blocks([1, 0, -1], [.6, .3, .1], n15).astype(int),
           "st4h": blocks(["bullish", "neutral", "bearish"], [.6, .3, .1], n15),
           "lo1h": np.r_[np.full(40, np.nan), pd.Series(lo15).rolling(40).min().to_numpy()[:-40]] - .3,
           "mask": blocks([True, False], [.9, .1], n15).astype(bool),
           "last15": (np.arange(n15) % 26 == 25),
           "A": .5 + .2 * rng.random(n15)}
    return world(bars, ctx, k)


# ---------------------------------------------------------------- Setup B recognition and decisions
def test_basic_scenario_reference_trigger_and_invalidation_level():
    (a, f), npre = scenario()
    intents, crossings, ledger = run(a, f)
    assert [o["opp"] for o in ledger] == ["B+1:30"]
    assert len(intents) == 1
    r = intents[0]
    b = npre + 12                                   # the 105.5 close after 105.0
    assert r["b"] == b and r["t"] == f["end5"][b]
    assert r["T"] == pytest.approx(105.35) and r["I"] == pytest.approx(104.20)
    assert r["P0"] == pytest.approx(106.05) and r["O_low"] == a["L"][ledger[0]["o"]]
    assert r["trigger_close"] == pytest.approx(105.5) and r["j"] == r["jd"] == f["q5"][b]
    assert r["fam"] == "B" and r["setup"] == "B"
    assert ledger[0]["end"] == "completed"        # the later 15m close above P0
    assert oracle(a, f) == [(c["opp"], c["t"], c["T"], c["I"], c["blocked"]) for c in crossings]


def test_minor_reference_is_ignored():
    # reference height is 105.35 - 104.20 = 1.15: meaningful iff 0.5 * ATR15 <= 1.15
    for atr, n in ((2.4, 0), (2.32, 0), (2.28, 1), (2.2, 1)):
        (a, f), _ = scenario(ctx_fn=lambda m: {"A": np.full(m, atr)})
        intents, crossings, _ = run(a, f)
        assert len(intents) == n, atr
        if n:
            assert intents[0]["T"] == pytest.approx(105.35)
        assert oracle(a, f) == [(c["opp"], c["t"], c["T"], c["I"], c["blocked"]) for c in crossings]


def test_no_fresh_cross_means_no_decision():
    (a, f), npre = scenario()
    intents, _, _ = run(a, f)
    assert len(intents) == 1                       # the 105.8/105.9 closes above T are not new decisions


def test_extension_blocks_but_opportunity_continues():
    corr = CORR[:12] + [106.0, 105.7, 105.2, 105.0, 105.5]
    (a, f), npre = scenario(corr, tail=3)
    intents, crossings, _ = run(a, f)
    assert crossings[0]["blocked"] == "extended beyond the reference"
    assert [c["blocked"] for c in crossings[1:]] == [None] * (len(crossings) - 1)
    assert len(intents) == len(crossings) - 1 >= 1
    assert oracle(a, f) == [(c["opp"], c["t"], c["T"], c["I"], c["blocked"]) for c in crossings]


def test_one_hour_invalidation_blocks_later_decisions_only():
    (a0, f0), npre = scenario()
    q = f0["q5"][npre + 12]
    for j, expect in ((q, 0), (q + 1, 1)):
        (a, f), _ = scenario(ctx_fn=lambda n: {"st1h": np.array(["bullish"] * j + ["neutral"] * (n - j), dtype=object)})
        intents, _, ledger = run(a, f)
        assert len(intents) == expect
        assert ledger[0]["end"] == "invalidated: 1h structure"


def test_price_invalidation_by_1h_swing_low_and_origin():
    (a, f), npre = scenario(ctx_fn=lambda n: {"lo1h": np.full(n, 104.25)})
    intents, crossings, ledger = run(a, f)
    assert intents == [] and crossings == [] and ledger[0]["end"] == "invalidated: 1h swing low"
    deep = [105.0, 103.0, 101.0, 100.6, 101.5, 102.5, 101.5, 100.8, 100.3, 101.0, 102.0, 103.0]
    (a, f), _ = scenario(deep)
    intents, crossings, ledger = run(a, f)
    assert intents == [] and ledger[0]["end"] == "invalidated: impulse origin"


def test_htf_context_at_decision():
    (a0, f0), npre = scenario()
    q = f0["q5"][npre + 12]
    for key, bad, why in (("st4h", "bearish", "4h context bearish"), ("al1h", -1, "1h context not bullish")):
        def ctx(n, key=key, bad=bad):
            v = np.array(["bullish"] * n, dtype=object) if key == "st4h" else np.ones(n, int)
            v[q] = bad
            return {key: v}
        (a, f), _ = scenario(ctx_fn=ctx)
        intents, crossings, _ = run(a, f)
        assert intents == [] and crossings[0]["blocked"] == why
    (a, f), _ = scenario(ctx_fn=lambda n: {"st4h": np.array(["neutral"] * n, dtype=object)})
    assert len(run(a, f)[0]) == 1                  # 4H neutral is permitted


def test_reserved_session_blocks_decision_and_identification():
    (a0, f0), npre = scenario()
    qq = f0["qq5"][npre + 12]
    def m1(n):
        m = np.ones(n, bool); m[qq] = False; return {"mask": m}
    (a, f), _ = scenario(ctx_fn=m1)
    _, crossings, _ = run(a, f)
    assert crossings[0]["blocked"] == "reserved or out-of-period session"
    def m2(n):
        m = np.ones(n, bool); m[32] = False; return {"mask": m}
    (a, f), _ = scenario(ctx_fn=m2)
    intents, crossings, ledger = run(a, f)
    assert ledger == [] and intents == []


def test_expiry_after_thirty_bars():
    slow = [105.6, 105.2, 104.8, 104.6, 105.0, 105.3, 105.1, 104.7, 104.3, 104.25] + [104.5, 104.6] * 50 + [105.5]
    (a, f), _ = scenario(slow, tail=0)
    intents, crossings, ledger = run(a, f)
    assert intents == [] and ledger[0]["end"] == "expired"


def test_structural_advancement_required():
    lower = ([100 + .3 * k for k in range(10)] + [107.0] + list(np.linspace(102.7, 100.5, 9))
             + list(np.linspace(101.0, 106.0, 11)))
    pre = path(expand(lower, 99.7), first_open=99.7)
    post = path(CORR + [107.0 + i * .01 for i in range(6)], first_open=105.8)
    a, f = world((pre + post)[:len(pre + post) // 3 * 3])
    assert [o["i0"] for o in B.recognize_b(a)] != [30]   # 106.05 < prior swing high 107.05: not a continuation leg


@pytest.mark.parametrize("seed", range(12))
def test_random_worlds_match_independent_oracle(seed):
    a, f = random_world(seed)
    intents, crossings, ledger = run(a, f)
    assert oracle(a, f) == [(c["opp"], c["t"], c["T"], c["I"], c["blocked"]) for c in crossings]
    assert [(r["opp"], r["t"]) for r in intents] == [(c["opp"], c["t"]) for c in crossings if c["blocked"] is None]
    opps = B.recognize_b(a)
    for x, y in zip(opps, opps[1:]):               # supersession: one live continuation thesis per instrument
        assert x["end_j"] is None or x["end_j"] <= max(y["c0"], x["end_j"])
        if x["end"] == "superseded":
            assert x["end_j"] == y["c0"]
    for r in intents:
        assert r["I"] < r["T"] < r["P0"] and f["C5"][r["b"] - 1] <= r["T"] < f["C5"][r["b"]]
        assert r["v"] + 2 <= r["b"] and f["H5"][r["v"]] - r["I"] >= .5 * a["A"][r["j"]] - 1e-12


def test_random_worlds_produce_decisions():
    total = sum(len(run(*random_world(s))[1]) for s in range(12))
    assert total >= 20


@pytest.mark.parametrize("seed", range(6))
def test_prefix_invariance(seed):
    full_a, full_f = random_world(seed)
    _, crossings, _ = run(full_a, full_f)
    n5 = len(full_f["end5"])
    for k in list(range(150, n5, 37)) + [n5]:
        a, f = random_world(seed, k=k)
        _, cr, _ = run(a, f)
        cutoff = full_f["end5"][k - 1]
        key = lambda c: (c["opp"], c["t"], c["T"], c["I"], c["blocked"], c["v"], c["ext_b"])
        assert [key(c) for c in cr] == [key(c) for c in crossings if c["t"] <= cutoff], k


# ---------------------------------------------------------------- plans
def test_plan_for_setup_a_is_capped_plan_and_b_adds_previous_high_room():
    R = rules()
    z = np.zeros((0, 4))
    r = {"trigger_close": 100.0, "atr": 1.0, "I": 98.6}
    a, ra = B.plan_for({**r, "setup": "A", "P0": 100.5}, R, z, C)
    b0, rb0 = capped_plan(R, z, 100.0, 1.0, 98.6, C)
    assert a == b0 and ra == rb0
    rho = 100.02 - (98.6 - .05)
    for P0, ok in ((100.5, False), (100.02 + rho - .01, False), (100.02 + rho + .01, True), (99.9, True)):
        p, why = B.plan_for({**r, "setup": "B", "P0": P0}, R, z, C)
        assert (why is None) == ok
        if ok:
            assert p == b0
        else:
            assert why == "previous impulse high inside planned 1R"
    p, why = B.plan_for({**r, "setup": "B", "P0": 200., "I": 99.5}, R, z, C)
    assert why == "decision risk at or under natural minimum"   # frozen reasons take precedence


# ---------------------------------------------------------------- replay identity and arbitration
def market(seed, n_sessions=4):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2019-03-04", periods=n_sessions)
    ts, sid, opens = [], [], []
    px = 100.
    for s, d in enumerate(days):
        start = pd.Timestamp(d.date()).tz_localize("America/New_York") + pd.Timedelta(hours=9, minutes=30)
        for k in range(390):
            ts.append((start + pd.Timedelta(minutes=k)).tz_convert("UTC").value)
            sid.append(s)
            px += rng.normal(0, .03)
            opens.append(round(px, 2))
    t = np.array(ts, dtype=np.int64)
    o = np.array(opens)
    hi = o + np.round(np.abs(rng.normal(0, .03, len(o))), 2)
    lo = o - np.round(np.abs(rng.normal(0, .03, len(o))), 2)
    sid = np.array(sid)
    flat = np.array([np.flatnonzero(sid == s)[0] + 385 for s in range(n_sessions)])
    m = {"t": t, "open": o, "high": hi, "low": lo, "sid": sid, "su": [str(d.date()) for d in days], "flat": flat}
    t15 = t[sid >= 0][14::15] + MIN
    al15 = rng.choice([1, 0, -1], p=[.5, .4, .1], size=len(t15))
    cx = pd.DataFrame({"t": t15, "al15": al15})
    zones = [np.array([[o.max() + 5, o.max() + 6, 3., 1.]]) for _ in t15]
    return {"cx": cx, "zones": zones}, m


def synth_intents(seed, X, m, sym, nA=40, nB=60):
    rng = np.random.default_rng(seed)
    t15 = X["cx"]["t"].to_numpy()
    out = []
    for k in range(nA + nB):
        fam = "A" if k < nA else "B"
        q = int(rng.integers(2, len(t15) - 30))
        t = int(t15[q] - (0 if fam == "A" else int(rng.integers(0, 3)) * 5 * MIN))
        e = int(np.searchsorted(m["t"], t, "left"))
        close = float(m["open"][min(e, len(m["t"]) - 1)] + rng.choice([-.05, 0, .05]))
        atr = .25
        I = round(close - rng.uniform(.2, .6), 2)
        opp = f"{fam}+1:{int(rng.integers(0, 12))}"
        out.append({"instrument": sym, "opp": opp, "fam": fam, "setup": fam, "setup_note": "immediate" if fam == "A" else "continuation",
                    "j": q, "jd": q, "T": round(close - .03, 2), "I": I, "t": t, "session": m["su"][int(m["sid"][min(e, len(m['t']) - 1)])],
                    "trigger_close": close, "atr": atr, "arm_atr": atr, "last_bar": bool(rng.random() < .05),
                    "P0": -np.inf})
    return out


@pytest.mark.parametrize("seed", range(4))
@pytest.mark.parametrize("portfolio", [True, False])
def test_replay_identical_to_frozen_capped_engine(seed, portfolio):
    R = rules()
    P, intents = {}, []
    for k, sym in enumerate(("SPY", "QQQ")):
        X, m = market(seed * 10 + k)
        P[sym] = (X, m, None, None)
        intents += synth_intents(seed * 10 + k, X, m, sym)
    pri = {f: i for i, f in enumerate(R["entry"]["duplicate_priority"])}
    srt = sorted(intents, key=lambda r: (r["t"], pri[r["fam"]], r["instrument"], r["opp"]))
    pre = [{"instrument": "SPY", "opp": "A+1:0", "t": 0, "state": "terminal_signal_block", "fam": "A"}]
    f1, l1 = B.replay(R, P, C, intents, pre, portfolio)
    f2, l2 = B.frozen_replay_with(R, None, P, C, srt, pre, portfolio)
    assert len(f1) > 5 and set(l1.state) >= {"order_filled", "submission_duplicate"}
    pd.testing.assert_frame_equal(f1, f2)
    pd.testing.assert_frame_equal(l1, l2)


def test_arbitration_b_first_at_equal_time_and_shared_window():
    R = rules()
    X, m = market(3)
    P = {"SPY": (X, m, None, None)}
    base = synth_intents(3, X, m, "SPY", 1, 1)
    a, b = dict(base[0]), dict(base[1])
    t = int(X["cx"]["t"].iat[5])
    e = int(np.searchsorted(m["t"], t))
    close = float(m["open"][e + 1])
    for r in (a, b):
        r.update(t=t, j=5, jd=5, trigger_close=close, I=close - .4, T=close - .03, last_bar=False,
                 session=m["su"][int(m["sid"][e])])
    fills, led = B.replay(R, P, C, [a, b], (), True)
    assert list(led.fam) == ["B", "A"] and list(led.state) == ["order_filled", "submission_duplicate"]
    # a B decision rejected for previous-impulse room consumes its (T, I) like any qualification rejection
    b2 = {**b, "P0": close + .05}
    e2 = int(np.searchsorted(m["t"], t + 20 * MIN))
    c2 = float(m["open"][e2 + 1])
    a2 = {**a, "t": t + 20 * MIN, "trigger_close": c2, "I": c2 - .4, "T": c2 - .03}
    b3 = {**b, "t": t + 40 * MIN, "P0": -np.inf}
    fills, led = B.replay(R, P, C, [b2, a2, b3], (), False)
    assert list(led.state) == ["qualification_rejected", "order_filled", "stale_arm_no_material_rearm"]
    assert led.reason.iat[0] == "previous impulse high inside planned 1R"


# ---------------------------------------------------------------- runner infrastructure and counterfactual
def test_attempt_chain_and_seal(tmp_path):
    import run_b1v2 as RB
    att = RB.Attempts(tmp_path)
    for k in range(3):
        att.log(event="e", k=k)
    assert RB.verify_chain(tmp_path / "ATTEMPTS.jsonl")
    lines = (tmp_path / "ATTEMPTS.jsonl").read_text().splitlines()
    (tmp_path / "ATTEMPTS.jsonl").write_text("\n".join([lines[0], lines[2]]) + "\n")
    assert not RB.verify_chain(tmp_path / "ATTEMPTS.jsonl")
    d = tmp_path / "job"
    d.mkdir()
    (d / "x.csv").write_text("a\n1\n")
    import json as _j
    (d / "job.json").write_text(_j.dumps({"outputs": {"x.csv": RB.sha(d / "x.csv")}}))
    (d / "job.seal").write_text(RB.sha(d / "job.json") + "\n")
    assert RB.sealed(d)
    (d / "x.csv").write_text("a\n2\n")
    assert not RB.sealed(d)


def test_counterfactual_ignores_cap_but_keeps_plan_arithmetic():
    R = rules()
    X, m = market(5)
    P = {"SPY": (X, m, None, None)}
    t = int(X["cx"]["t"].iat[6])
    e = int(np.searchsorted(m["t"], t))
    close = float(m["open"][e + 1]) - 1.0          # the arrival open is far above any cap
    r = {"instrument": "SPY", "t": t, "I": close - .4, "atr": .25, "trigger_close": close, "session": m["su"][int(m["sid"][e])]}
    x = B.counterfactual(R, P, C, r)
    rho = close + .02 - (close - .4 - .05 * .25)
    assert x["cf_risk"] == pytest.approx(rho) and x["cf_fill"] == pytest.approx(m["open"][e + 1] + .02)
    assert x["cf_net_R"] == pytest.approx(x["cf_R"] - .04 / rho)
    plan, why = capped_plan(R, X["zones"][6], close, .25, close - .4, C)
    assert why is None and m["open"][e + 1] + .02 > plan["cap"]   # the real order would have been canceled
