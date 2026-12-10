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
    """Map one timeframe's completed-candle observations onto 15m closes (causal: source end <= t15).
    Persistent states (loose, broad, momentum) are repeated on every 15m bar; a crossover is an event of
    its source candle: `new_event` is true only on the first 15m bar on which that candle is visible, so a
    single 1H/4H crossover is attributed exactly once. The most recent event is kept separately as context."""
    end = obs["end"].to_numpy()
    i = map_causal(end, t15)
    ok = i >= 0
    ii = np.maximum(i, 0)
    g = lambda c: np.where(ok, obs[c].to_numpy()[ii], 0)
    cross_src = obs["cross"].to_numpy()
    last_idx = np.where(cross_src != 0, np.arange(len(cross_src)), -1)
    last_idx = np.maximum.accumulate(last_idx) if len(last_idx) else last_idx
    li = np.where(ok, last_idx[ii] if len(last_idx) else -1, -1)
    first_view = ok & np.r_[True, i[1:] != i[:-1]]
    cross = g("cross")
    mom = np.where(obs["avail"].to_numpy(), np.sign(obs["e5"].to_numpy() - obs["e9"].to_numpy()), 0)
    mom = np.nan_to_num(mom).astype(int)
    return {"avail": np.where(ok, obs["avail"].to_numpy()[ii], False), "src_end": np.where(ok, end[ii], 0),
            "loose": d * g("loose"), "broad": d * g("broad"), "broad_prev": d * g("broad_prev"),
            "mom": d * np.where(ok, mom[ii], 0), "cross": d * cross, "cross_ts": np.where(cross != 0, end[ii], 0),
            "new_event": first_view & (cross != 0),
            "last_cross_dir": d * np.where(li >= 0, cross_src[np.maximum(li, 0)], 0),
            "last_cross_ts": np.where(li >= 0, end[np.maximum(li, 0)], 0)}


def al1h_mismatch(cx_al1h, ema1h_15m_long):
    """Indices where the engine's cx["al1h"] (lab5 classify alignment, mapped by engine.context) differs from
    the canonical adapter's loose 1H alignment (long-normalised). Both must represent the same definition."""
    return np.flatnonzero(np.asarray(cx_al1h, int) != np.asarray(ema1h_15m_long["loose"], int))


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
    prot, pid, st_n, _, sev = protected_series(X["raw"]["major"], b15, s["break_buffer_atr"],
                                             c5["events.H4.near_miss_atr"], s["trend_reading"], d)
    assert (st_n == np.where(cx["st1h"].to_numpy() == ("bullish" if d > 0 else "bearish"), 1,
                             np.where(cx["st1h"].to_numpy() == ("bearish" if d > 0 else "bullish"), -1, 0))).all()
    tl = trendline_prior(R, X["raw"]["major"], t15, A, _ns(b1["end"]))[d]
    p = dict(c5["a2.ema"])
    obs = {tf: ema_obs(bars[tf], sess.index, p) for tf in ("1h", "4h")}
    ema = {tf: ema_on_15m(obs[tf], t15, d) for tf in ("1h", "4h")}
    bad = al1h_mismatch(cx["al1h"].to_numpy(), ema_on_15m(obs["1h"], t15, 1))
    if len(bad):                         # identify the source before either is used for the veto (amendment §7)
        raise AssertionError(f"{sym}: cx al1h differs from the canonical 1H EMA adapter on {len(bad)} bars, "
                             f"first at 15m index {int(bad[0])}")
    st4 = cx["st4h"].to_numpy()
    st4_n = np.where(st4 == ("bullish" if d > 0 else "bearish"), 1, np.where(st4 == ("bearish" if d > 0 else "bullish"), -1, 0))
    zones = []
    for z in X["zones"]:
        zones.append(z.copy() if d > 0 or not len(z) else np.c_[-z[:, 1], -z[:, 0], z[:, 2], z[:, 3]])
    fe, fc, fp = X["frac"][-d]
    o = np.argsort(fc, kind="stable")
    ge, gc, gp = X["frac"][d]
    og = np.argsort(gc, kind="stable")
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

    su = pd.Index(D["m"]["su"])
    sid15 = su.get_indexer(pd.Index(cx["session"]))
    assert (sid15 >= 0).all(), "every 15m bar's session must exist in the minute arrays"
    mask = np.asarray(D["mask"], bool)
    sess_ok = np.ones(len(su), bool)
    np.logical_and.at(sess_ok, sid15, mask)
    h1H, h1L, h1O, h1C = _norm_bars(b1.high.to_numpy(float), b1.low.to_numpy(float), b1.open.to_numpy(float),
                                    b1.close.to_numpy(float), d)
    return {"sym": sym, "d": d, "t15": t15, "start15": _ns(b15.index), "O": O, "H": H, "L": L, "C": C, "A": A,
            "mask": mask, "last15": cx["last"].to_numpy(bool), "sid15": sid15, "sess_ok": sess_ok, "st4h": st4_n,
            "et_min": (et.hour * 60 + et.minute).to_numpy(), "close_ns": close_ns,
            "sess15": cx["session"].to_numpy(), "zones": zones, "tl_self": d * tl[0], "tl_proj": d * tl[1],
            "st1h": st_n, "al1h": cx["al1h"].to_numpy(int) * d, "al15": cx["al15"].to_numpy(int) * d,
            "prot": prot, "prot_id": pid, "sup": (fe[o], fc[o], d * fp[o]), "ema": ema,
            "h1_start": _ns(b1.index), "h1_end": _ns(b1["end"]), "h1_C": h1C, "m": m,
            "MT": {"5m": mt("5m"), "15m": mt("15m")}, "fav": (ge[og], gc[og], d * gp[og]),
            "verify": verification(D, sess, R, sev, d, t15)}


def verification(D, sess, R, sev, d, t15):
    """Inherited quantities exposed for the assembly check only (assembly_check.ctx_checks); never read by rb.py."""
    maj = D["X"]["raw"]["major"]
    su = pd.Index(D["m"]["su"])
    c = maj["c"].to_numpy("int64")                                   # ns (lab5.structure.common.COLS)
    si = np.searchsorted(c, t15, "right") - 1                       # engine_v2._trendlines snapshot index per bar
    snap = np.r_[-1, np.where(si[:-1] >= 0, c[np.maximum(si[:-1], 0)], -1)] if len(t15) else np.zeros(0, np.int64)
    bos = sev[(sev["kind"] == "BOS") & (sev["dir"] == d)]["j"].to_numpy(int) if len(sev) else np.zeros(0, int)
    return {"fractal_n": int(R["internal"]["fractal_n"]),
            "flat_minutes": int(R["session"]["flat_minutes_before_close"]),
            "session_close": _ns(pd.DatetimeIndex(sess["close"].reindex(su))),
            "major": {"type": maj["type"].to_numpy(int), "price": maj["price"].to_numpy(float), "c": c,
                      "e": maj["e"].to_numpy("int64")},
            "bos_bars": bos, "tl_snapshot_time": snap,
            "tf_end": {tf: _ns(D["bars"][tf]["end"]) for tf in ("5m", "15m", "1h", "4h")},
            "tf_start": {tf: _ns(D["bars"][tf].index) for tf in ("5m", "15m", "1h", "4h")}}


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
