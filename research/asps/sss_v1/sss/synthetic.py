"""Synthetic market construction (no market data is read). A world is a list of 15m candles; each candle is
expanded into 15 one-minute bars whose path visits open, the first extreme, the second extreme and the
close (low first for an up candle, high first for a down candle), so the inherited aggregation returns the
scripted candle exactly. Dates are synthetic labels on the real XNYS calendar (2014), chosen to be
outside every research sample; no price from any dataset is used."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import inherited as INH  # noqa: F401
from lab2.calendar import sessions as xsessions

TICK = 0.01


def rt(x):
    return np.round(np.asarray(x, float) / TICK) * TICK


def session_table(start="2014-01-02", n=40):
    s = xsessions(pd.Timestamp(start), pd.Timestamp(start) + pd.Timedelta(days=int(n * 1.6) + 20), "XNYS",
                  "America/New_York")
    return s.iloc[:n]


def bars_per_session(sess):
    return ((sess["close"] - sess["open"]) // pd.Timedelta(minutes=15)).astype(int).to_numpy()


def minute_path(o, h, l, c):
    """16 price points p0..p15 for one 15m candle; minute i spans p_i..p_{i+1}."""
    up = c >= o
    w = [o, l, h, c] if up else [o, h, l, c]
    x = [0, 5, 10, 15]
    p = np.interp(np.arange(16), x, w)
    return rt(p)


def expand(candles, sess):
    """candles: array (n, 4) O,H,L,C in session order, 26 per full session (fewer on early closes).
    Returns a UTC minute DataFrame."""
    per = bars_per_session(sess)
    if len(candles) != per.sum():
        raise ValueError(f"need {per.sum()} candles for {len(sess)} sessions, got {len(candles)}")
    rows, idx = [], []
    k = 0
    for s, nb in zip(sess.itertuples(), per):
        t0 = s.open.tz_convert("UTC")
        for b in range(nb):
            o, h, l, c = candles[k]
            assert h >= max(o, c) - 1e-9 and l <= min(o, c) + 1e-9, (k, candles[k])
            p = minute_path(o, h, l, c)
            for i in range(15):
                a, z = p[i], p[i + 1]
                rows.append((a, max(a, z), min(a, z), z, 100.0))
                idx.append(t0 + pd.Timedelta(minutes=15 * b + i))
            k += 1
    df = pd.DataFrame(rows, columns=["open", "high", "low", "close", "volume"], index=pd.DatetimeIndex(idx))
    # each candle's scripted extremes must survive exactly
    return df


def background(n_bars, seed=7, start=100.0, step=0.12, rng_atr=0.35):
    """Deterministic noisy candles (for warm-up and random-stream reachability checks only)."""
    r = np.random.default_rng(seed)
    out = []
    px = start
    for _ in range(n_bars):
        o = px
        c = o + r.normal(0, step)
        h = max(o, c) + abs(r.normal(0, rng_atr / 3))
        l = min(o, c) - abs(r.normal(0, rng_atr / 3))
        out.append(rt([o, h, l, c]))
        px = out[-1][3]
    return np.array(out)


def path_candles(points, start_open=None, wick=0.05):
    """Candles whose closes follow `points` (one candle per point); each candle opens at the prior close
    and has small wicks. Used to script structure explicitly."""
    out = []
    o = points[0] if start_open is None else start_open
    for c in points:
        h = max(o, c) + wick
        l = min(o, c) - wick
        out.append(rt([o, h, l, c]))
        o = c
    return np.array(out)


def world(script, n_sessions=None, warm_sessions=8, seed=7, start="2014-01-02", start_price=100.0):
    """Warm-up background candles followed by a scripted candle array; pads the tail with flat candles
    to complete the final session. Returns (minutes_utc, sess, index_of_first_scripted_15m_bar)."""
    script = np.asarray(script, float)
    probe = session_table(start, warm_sessions + 40)
    per = bars_per_session(probe)
    nwarm = per[:warm_sessions].sum()
    bg = background(nwarm, seed=seed, start=start_price)
    if len(script):
        shift = bg[-1][3] - script[0][0]
        script = rt(script + shift)
    allc = np.vstack([bg, script]) if len(script) else bg
    cum = np.cumsum(per)
    ns_ = int(np.searchsorted(cum, len(allc), "left")) + 1
    need = cum[ns_ - 1] - len(allc)
    if need > 0:
        last = allc[-1][3]
        allc = np.vstack([allc, rt(np.tile([last, last + 0.02, last - 0.02, last], (need, 1)))])
    sess = probe.iloc[:ns_]
    return expand(allc, sess), sess, int(nwarm)


def oscillation(n_sessions, sess, center=99.5, amp=0.4, wick=0.05):
    """Deterministic range background: a sine of one cycle per session between center-amp and center+amp."""
    per = bars_per_session(sess)[:n_sessions]
    out = []
    for nb in per:
        x = center + amp * np.sin(2 * np.pi * np.arange(nb + 1) / 26.0)
        for b in range(nb):
            o, c = x[b], x[b + 1]
            out.append(rt([o, max(o, c) + wick, min(o, c) - wick, c]))
    return np.array(out)


def spike(bg, at, top, width=6):
    """Replace candles at..at+2*width with a symmetric excursion to `top` (creates a remembered swing level
    with a completed rejection: touched from below, closed back below, then a structural decline)."""
    bg = bg.copy()
    base = bg[at][0]
    up = np.linspace(base, top, width + 1)
    dn = np.linspace(top, bg[at + 2 * width][3], width + 1)
    path = np.r_[up, dn[1:]]
    for i in range(2 * width):
        o, cl = path[i], path[i + 1]
        bg[at + i] = rt([o, max(o, cl) + 0.03, min(o, cl) - 0.03, cl])
    bg[at + width - 1][1] = top
    return bg


def scenario(script_ohlc, warm_sessions=7, start="2014-01-02", center=99.5, amp=0.4, tail_flat=True,
             spikes=()):
    """Deterministic background (`warm_sessions` sessions) followed by scripted candles given in ABSOLUTE
    prices (no shift). Pads to the end of the last session with flat candles at the last close.
    Returns (minutes, sess, first_scripted_bar_index)."""
    probe = session_table(start, warm_sessions + 30)
    bg = oscillation(warm_sessions, probe, center, amp)
    for at, top in spikes:
        bg = spike(bg, at, top)
    script = rt(np.asarray(script_ohlc, float)) if len(script_ohlc) else np.zeros((0, 4))
    allc = np.vstack([bg, script]) if len(script) else bg
    per = bars_per_session(probe)
    cum = np.cumsum(per)
    ns_ = int(np.searchsorted(cum, len(allc), "left")) + 1
    need = cum[ns_ - 1] - len(allc)
    if need > 0:
        last = allc[-1][3]
        allc = np.vstack([allc, rt(np.tile([last, last + 0.02, last - 0.02, last], (need, 1)))])
    return expand(allc, probe.iloc[:ns_]), probe.iloc[:ns_], len(bg)


def mirror_minutes(m, K=200.0):
    """Price mirror x -> K - x (high and low swap). Used for the symmetry tests."""
    out = m.copy()
    out["open"], out["close"] = K - m["open"], K - m["close"]
    out["high"], out["low"] = K - m["low"], K - m["high"]
    return out[["open", "high", "low", "close", "volume"]]


def c(o, h, l, cl):
    return [o, h, l, cl]
