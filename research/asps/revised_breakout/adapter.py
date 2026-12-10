"""Read-only adapter: builds the side-normalised rb.py context from the inherited engine.

Nothing inherited is modified. Three inherited quantities that the engine computes and discards (or does
not compute) are exposed here, each by calling or mirroring the inherited code:

  protected 1H structure (OD-1)  lab5.events.structure_pass rows: prot_type, prot_price, prot_id
                                 (engine.context keeps only last_high / last_low)
  prior-bar trendline (OD-3)     engine_v2._trendlines snapshot logic, with the snapshot taken at
                                 bar k-1 and projected to bar k
  1H / 4H EMA observations (OD-2) lab5.ema.core.emas with classify's valid-bar, restart, warm-up and
                                 exclusion conventions; loose alignment reproduces classify's output

This module is not executed on market data by this package (historical testing is not authorized)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab5 import events as E
from lab5.ema.core import emas
from strategy import engine_v2 as V

MIN = 60 * 10**9


def _ns(x):
    return pd.DatetimeIndex(x).as_unit("ns").asi8


def map_causal(src_end, t):
    """Index of the latest source bar whose end <= t (-1 if none)."""
    return np.searchsorted(src_end, t, "right") - 1


# ------------------------------------------------------------------ OD-1 protected level
def protected_series(raw_major, bars15, buffer_atr, near_atr, reading, d):
    """Per 15m bar: normalised protecting level (prot_type == -d), its id, and the 1H structure state."""
    tl, ev = E.structure_pass(raw_major, bars15, buffer_atr, near_atr, reading)
    pt, pp, pid = (tl[c].to_numpy() for c in ("prot_type", "prot_price", "prot_id"))
    protecting = (pt == -d) & np.isfinite(pp.astype(float))
    prot = np.where(protecting, d * pp.astype(float), np.nan)
    st = tl["state"].to_numpy()
    st_n = np.where(st == ("bullish" if d > 0 else "bearish"), 1, np.where(st == ("bearish" if d > 0 else "bullish"), -1, 0))
    return prot, np.where(protecting, pid.astype(int), -1), st_n, tl, ev


# ------------------------------------------------------------------ OD-3 prior-bar trendline
def trendline_prior(R, maj, t15, A, end1):
    """{d: (tl_self, tl_proj)}: tl_self[j] = engine_v2._trendlines value (snapshot at j, projected to j);
    tl_proj[k] = snapshot at k-1 projected to k, with the same eligibility tests evaluated at k."""
    p = R["areas"]["trendline"]
    n = len(t15)
    k1 = np.searchsorted(end1, t15, "left")
    typ, px, ext, c = (maj[k].to_numpy() for k in ("type", "price", "ext_idx", "c"))
    keep, snaps, times = [], [], []
    for q in range(len(maj)):
        if keep and typ[keep[-1]] == typ[q]:
            j = keep[-1]
            if (px[q] > px[j]) if typ[q] == 1 else (px[q] < px[j]):
                keep[-1] = q
        else:
            keep.append(q)
        snaps.append((tuple(k for k in keep if typ[k] == 1)[-2:], tuple(k for k in keep if typ[k] == -1)[-2:]))
        times.append(c[q])
    times = np.array(times)
    si = np.searchsorted(times, t15, "right") - 1

    def value(snap_i, j, d):
        if snap_i < 0:
            return np.nan
        pair = snaps[snap_i][0 if d == 1 else 1]
        if len(pair) < 2:
            return np.nan
        a, z = pair
        if ext[z] - ext[a] < p["min_spacing_1h_bars"] or k1[j] - ext[z] > p["max_projection_1h_bars"]:
            return np.nan
        if (d == 1 and px[z] >= px[a]) or (d == -1 and px[z] <= px[a]):
            return np.nan
        v = px[z] + (px[z] - px[a]) / (ext[z] - ext[a]) * (k1[j] - ext[z])
        return v if abs(v - px[z]) >= p["min_distance_from_swing_atr"] * A[j] else np.nan

    out = {}
    for d in (1, -1):
        selfv = np.array([value(si[j], j, d) for j in range(n)])
        proj = np.array([value(si[j - 1], j, d) if j > 0 else np.nan for j in range(n)])
        out[d] = (selfv, proj)
    return out


# ------------------------------------------------------------------ OD-2 EMA observations
def ema_obs(bars, calendar, p):
    """Per bar of one timeframe: EMAs, usability (warm-up / exclusion), loose alignment (classify's),
    5/9 crosses and broad alignment (EMA5 and EMA9 both beyond EMA20) with its transitions."""
    close = bars["close"].to_numpy(float)
    valid = ~bars["low_coverage"].to_numpy(bool)
    sess = pd.DatetimeIndex(bars["session"])
    if calendar is not None:
        pos = pd.Index(calendar).get_indexer(sess)
    else:
        pos = pd.Index(sess.unique()).sort_values().get_indexer(sess)
    restart = np.r_[True, np.diff(pos) > 1] if len(pos) else np.array([], bool)
    e = emas(close, valid, restart, p["periods"])
    e5, e9, e20 = e[:, 0], e[:, 1], e[:, 2]
    n = len(close)
    warm, excl = np.zeros(n, bool), np.zeros(n, bool)
    cnt, ex = 0, 0
    for i in range(n):
        if restart[i]:
            cnt = 0
        if valid[i]:
            cnt += 1
        else:
            ex = p["invalid_bar_exclusion"] + 1
        warm[i] = cnt <= p["warmup_bars"]
        excl[i] = ex > 0
        ex = max(0, ex - 1)
    avail = ~warm & ~excl & np.isfinite(e20)
    loose = np.where((e5 > e9) & (e5 > e20), 1, np.where((e20 > e5) & (e20 > e9), -1, 0))
    broad = np.where((e5 > e20) & (e9 > e20), 1, np.where((e5 < e20) & (e9 < e20), -1, 0))
    prev_ok = np.r_[False, avail[:-1] & ~restart[1:]]
    p5, p9 = np.r_[np.nan, e5[:-1]], np.r_[np.nan, e9[:-1]]
    cross = np.where(prev_ok & avail & (p5 <= p9) & (e5 > e9), 1,
                     np.where(prev_ok & avail & (p5 >= p9) & (e5 < e9), -1, 0))
    broad_prev = np.where(prev_ok, np.r_[0, broad[:-1]], 0)
    return pd.DataFrame({"end": _ns(bars["end"]), "e5": e5, "e9": e9, "e20": e20, "avail": avail,
                         "loose": np.where(avail, loose, 0), "broad": np.where(avail, broad, 0),
                         "broad_prev": np.where(avail, broad_prev, 0), "cross": np.where(avail, cross, 0)})


def ema_on_15m(obs, t15, d):
    i = map_causal(obs["end"].to_numpy(), t15)
    ok = i >= 0
    ii = np.maximum(i, 0)
    g = lambda c: np.where(ok, obs[c].to_numpy()[ii], 0)
    return {"avail": np.where(ok, obs["avail"].to_numpy()[ii], False), "broad": d * g("broad"),
            "broad_prev": d * g("broad_prev"), "cross": d * g("cross"), "loose": d * g("loose")}


# ------------------------------------------------------------------ assembly
def _norm_bars(H, L, O, C, d):
    return (H, L, O, C) if d > 0 else (-L, -H, -O, -C)


def build_ctx(D, sess, c5, d, sym):
    """Side-normalised context for one instrument and direction from a playbook_review.load() bundle."""
    R, X, bars = D["R"], D["X"], D["bars"]
    cx, b15, b1 = X["cx"], bars["15m"], bars["1h"]
    t15 = cx["t"].to_numpy()
    A = cx["A"].to_numpy(float)
    H, L, O, C = _norm_bars(cx["H"].to_numpy(float), cx["L"].to_numpy(float), cx["O"].to_numpy(float),
                            cx["C"].to_numpy(float), d)
    s = R["structure"]
    prot, pid, st_n, _, _ = protected_series(X["raw"]["major"], b15, s["break_buffer_atr"],
                                             c5["events.H4.near_miss_atr"], s["trend_reading"], d)
    assert (st_n == np.where(cx["st1h"].to_numpy() == ("bullish" if d > 0 else "bearish"), 1,
                             np.where(cx["st1h"].to_numpy() == ("bearish" if d > 0 else "bullish"), -1, 0))).all()
    tl = trendline_prior(R, X["raw"]["major"], t15, A, _ns(b1["end"]))[d]
    p = dict(c5["a2.ema"])
    ema = {tf: ema_on_15m(ema_obs(bars[tf], sess.index, p), t15, d) for tf in ("1h", "4h")}
    zones = []
    for z in X["zones"]:
        zones.append(z.copy() if d > 0 or not len(z) else np.c_[-z[:, 1], -z[:, 0], z[:, 2], z[:, 3]])
    fe, fc, fp = X["frac"][-d]
    o = np.argsort(fc, kind="stable")
    m = D["m"] if d > 0 else {**D["m"], "open": -D["m"]["open"], "high": -D["m"]["low"], "low": -D["m"]["high"],
                              "close": -D["m"]["close"]}
    et = pd.DatetimeIndex(cx["t"].astype("datetime64[ns]")).tz_localize("UTC").tz_convert("America/New_York")
    close_ns = _ns(pd.DatetimeIndex(sess.loc[pd.DatetimeIndex(cx["session"]), "close"]))
    from lab5.structure.common import fractal_idx

    def mt(tf):
        b = bars[tf]
        hi, lo = fractal_idx(b, R["internal"]["fractal_n"])
        Hn, Ln, On, Cn = _norm_bars(b.high.to_numpy(float), b.low.to_numpy(float), b.open.to_numpy(float),
                                    b.close.to_numpy(float), d)
        return {"end": _ns(b["end"]), "start": _ns(b.index), "H": Hn, "L": Ln, "C": Cn, "O": On,
                "fav": np.sort(hi if d > 0 else lo), "sup": np.sort(lo if d > 0 else hi)}

    h1H, h1L, h1O, h1C = _norm_bars(b1.high.to_numpy(float), b1.low.to_numpy(float), b1.open.to_numpy(float),
                                    b1.close.to_numpy(float), d)
    return {"sym": sym, "d": d, "t15": t15, "start15": _ns(b15.index), "O": O, "H": H, "L": L, "C": C, "A": A,
            "mask": np.asarray(D["mask"], bool), "last15": cx["last"].to_numpy(bool),
            "et_min": (et.hour * 60 + et.minute).to_numpy(), "close_ns": close_ns,
            "sess15": cx["session"].to_numpy(), "zones": zones, "tl_self": d * tl[0], "tl_proj": d * tl[1],
            "st1h": st_n, "al1h": cx["al1h"].to_numpy(int) * d, "al15": cx["al15"].to_numpy(int) * d,
            "prot": prot, "prot_id": pid, "sup": (fe[o], fc[o], d * fp[o]), "ema": ema,
            "h1_start": _ns(b1.index), "h1_end": _ns(b1["end"]), "h1_C": h1C, "m": m,
            "MT": {"5m": mt("5m"), "15m": mt("15m")}}


def observe_A_D(D, sess, c5, sym):
    """Observation-only A (continuation) and D (reversal) records via the frozen APv1 recogniser.
    Never routed to decisions, books or the portfolio."""
    import apv1 as Q
    P = Q.prepare(D, sess, c5)
    out = []
    for d in (1, -1):
        opps, _ = Q.recognize(P, Q.side(P, d), sym)
        out += [o for o in opps if o["pathway"] in ("A", "D")]
    return out
