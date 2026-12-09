"""Lab 6 panel (docs/rules_lab6.md sections 1-2 and the Phase S exit simulator).

features(): one row per 15m close (bar j), using bars <= j only: the baseline columns and the 12
discovery features. labels(): next-executable entry and the three horizon exits (plus the one-bar
delayed versions) from 1m bars. sim_v1(): stop/target exit on 1m bars. Reuses Lab 5's bars,
structure detectors, structure_pass, session frame and EMA code (read-only)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv

from lab5 import events as E
from lab5 import structure as st
from lab5.ema.core import emas
from scripts.lab5_ema_census import states_for

BASE = ["r1", "r4", "r26", "r130", "gap", "vol_bp", "atr_pct"] + [f"tod{k}" for k in range(1, 7)] + ["qqq"]
FEATS = ["disp", "eff8", "sqz", "cdepth", "cdur", "int_brk", "ext_brk", "fbr", "ltests", "esep", "eslope", "align1h"]
LEVELS = ["PDH", "PDL", "PWH", "PWL"]


def _ns(x):
    return pd.DatetimeIndex(x).as_unit("ns").asi8


def _lagwin(x, w):
    """Rows j: x[j-w+1..j] (NaN-padded at the start)."""
    pad = np.r_[np.full(w - 1, np.nan), x]
    return swv(pad, w)


def _brk(events: pd.DataFrame, n: int, decay: float, max_age: int) -> np.ndarray:
    ev = events[events["kind"].isin(["BRK", "BOS", "CHoCH"])].sort_values("j", kind="stable")
    ej, ed = ev["j"].to_numpy(int), ev["dir"].to_numpy(float)
    out = np.zeros(n)
    if len(ej):
        j = np.arange(n)
        k = np.searchsorted(ej, j, "right") - 1
        ok = k >= 0
        age = np.where(ok, j - ej[np.maximum(k, 0)], max_age + 1)
        out = np.where(ok & (age <= max_age), ed[np.maximum(k, 0)] * np.exp(-age / decay), 0.0)
    return out


def features(c6, c5, sym: str, bars: dict, sess: pd.DataFrame) -> pd.DataFrame:
    f = c6["features"]
    b = bars["15m"]
    C, O, H, L, A = (b[k].to_numpy(float) for k in ("close", "open", "high", "low", "atr"))
    n = len(b)
    s_lab = pd.DatetimeIndex(b["session"])
    sid = pd.factorize(s_lab)[0]
    out = pd.DataFrame(index=np.arange(n))
    out["j"] = np.arange(n)
    out["t"] = _ns(b["end"])
    out["session"] = s_lab
    out["last_of_session"] = b["last_of_session"].to_numpy(bool)
    out["atr"] = A
    out["close"] = C
    Cs = pd.Series(C)
    # ---- baseline
    for k in f["baseline_returns"]:
        out[f"r{k}"] = (Cs - Cs.shift(k)).to_numpy() / A
    first = np.r_[True, sid[1:] != sid[:-1]]
    prev_close = np.r_[np.nan, C[:-1]]
    gap_s = pd.Series(np.where(first, O - prev_close, np.nan)).groupby(sid).transform("first").to_numpy()
    out["gap"] = gap_s / A
    out["vol_bp"] = A / C * 1e4
    W = f["atr_pct_sessions"] * 26
    out["atr_pct"] = pd.Series(A).rolling(W + 1, min_periods=W + 1).rank(pct=True).to_numpy()
    barno = pd.Series(np.ones(n)).groupby(sid).cumsum().to_numpy()
    bucket = np.searchsorted(np.array(f["tod_bucket_bars"]), barno, "left")      # 0..6
    out["tod_bucket"] = bucket
    for k in range(1, 7):
        out[f"tod{k}"] = (bucket == k).astype(float)
    out["qqq"] = float(sym == "QQQ")
    # ---- 1 disp
    body = C - O
    wb = _lagwin(body, f["disp_bars"])
    ia = np.nanargmax(np.where(np.isnan(wb), -1, np.abs(wb)), axis=1)
    out["disp"] = np.where(np.isnan(wb).any(1), np.nan, wb[np.arange(n), ia]) / A
    # ---- 2 eff8
    m = f["eff_bars"]
    den = pd.Series(np.abs(np.diff(C, prepend=np.nan))).rolling(m).sum().to_numpy()
    num = (Cs - Cs.shift(m)).to_numpy()
    out["eff8"] = np.where(den > 0, num / np.where(den > 0, den, 1), 0.0)
    out.loc[np.isnan(num) | np.isnan(den), "eff8"] = np.nan
    # ---- 3 sqz
    cb = f["comp_bars"]
    Hm = pd.Series(H).shift(1).rolling(cb).max()
    Lm = pd.Series(L).shift(1).rolling(cb).min()
    comp = ((Hm - Lm) / pd.Series(A).shift(1))
    Wc = f["comp_pct_sessions"] * 26
    cthr = comp.shift(1).rolling(Wc, min_periods=Wc).quantile(f["comp_pct"] / 100)
    rng = pd.Series(H - L)
    expd = rng >= f["exp_range_mult"] * rng.shift(1).rolling(f["exp_mean_bars"]).mean()
    sq = np.where((comp <= cthr) & expd, body / A, 0.0)
    out["sqz"] = np.where(comp.isna() | cthr.isna(), np.nan, sq)
    # ---- 4, 5 correction depth and duration
    lb = f["leg_bars"]
    wh, wl = _lagwin(H, lb), _lagwin(L, lb)
    bad = np.isnan(wh).any(1)
    wh0, wl0 = np.where(np.isnan(wh), -np.inf, wh), np.where(np.isnan(wl), np.inf, wl)
    iH, iL = wh0.argmax(1), wl0.argmin(1)
    hmax, lmin = wh0.max(1), wl0.min(1)
    leg = np.sign(iH - iL).astype(float)
    r_ = np.where(hmax - lmin > 0, hmax - lmin, np.nan)
    depth = np.where(leg > 0, (hmax - C) / r_, (C - lmin) / r_)
    iext = np.where(leg > 0, iH, iL)
    out["cdepth"] = np.where(bad, np.nan, np.nan_to_num(leg * depth))
    out["cdur"] = np.where(bad, np.nan, leg * (lb - 1 - iext) / lb)
    # ---- 6, 7 internal and external structure (S2)
    buf, near, rd = c5["events.break_buffer_atr"], c5["events.H4.near_miss_atr"], c5["structure.trend_default"]
    raw = st.detect(c5, bars, f["structure_definition"])
    _, ext = E.structure_pass(raw["major"], b, buf, near, rd)
    _, itn = E.structure_pass(raw["internal"], b, buf, near, rd)
    out["int_brk"] = _brk(itn, n, f["brk_decay_bars"], f["brk_max_age_bars"])
    out["ext_brk"] = _brk(ext, n, f["brk_decay_bars"], f["brk_max_age_bars"])
    # ---- 8, 9 reference-level sequence
    sf = E.session_frame(c5, bars)
    lv = np.stack([sf[k].reindex(s_lab).to_numpy(float) for k in LEVELS], 1)          # (n, 4), known at the open
    bb = buf * A
    below = C[:, None] < lv - bb[:, None]
    above = C[:, None] > lv + bb[:, None]
    fpos = np.zeros((n, len(LEVELS)), bool)
    fneg = np.zeros((n, len(LEVELS)), bool)
    for k in range(1, f["fbr_window_bars"] + 1):
        same = np.r_[np.zeros(k, bool), sid[k:] == sid[:-k]][:, None]
        fpos |= np.r_[np.zeros((k, len(LEVELS)), bool), below[:-k]] & same
        fneg |= np.r_[np.zeros((k, len(LEVELS)), bool), above[:-k]] & same
    val = (fpos & (C[:, None] > lv)).astype(float) - (fneg & (C[:, None] < lv)).astype(float)
    out["fbr"] = np.clip(val.sum(1), -1, 1)
    tol = f["level_touch_atr"] * A
    touch = (L[:, None] <= lv + tol[:, None]) & (H[:, None] >= lv - tol[:, None])
    cnt = pd.DataFrame(touch.astype(float)).groupby(sid).cumsum().to_numpy()
    dist = np.abs(C[:, None] - lv)
    allnan = np.isnan(dist).all(1)
    ks = np.nanargmin(np.where(np.isnan(dist), np.inf, dist), 1)
    ix = np.arange(n)
    side = np.sign(C - lv[ix, ks])
    near_ok = dist[ix, ks] <= f["level_near_atr"] * A
    lt = np.where(near_ok, side * np.minimum(cnt[ix, ks], f["level_tests_cap"]) / f["level_tests_cap"], 0.0)
    out["ltests"] = np.where(allnan, np.nan, lt)
    # ---- 10, 11 EMA separation and slope (15m)
    pe = c5["a2.ema"]
    valid = ~b["low_coverage"].to_numpy(bool)
    pos = pd.Index(sess.index).get_indexer(s_lab)
    restart = np.r_[True, np.diff(pos) > 1]
    e = emas(C, valid, restart, pe["periods"])
    cntv = pd.Series(valid.astype(int)).groupby(np.cumsum(restart)).cumsum().to_numpy()
    sep = (e[:, 0] - e[:, 2]) / A
    sep[cntv <= pe["warmup_bars"]] = np.nan
    out["esep"] = sep
    out["eslope"] = sep - pd.Series(sep).shift(f["ema_slope_bars"]).to_numpy()
    # ---- 12 1h alignment
    s1 = states_for(c5, bars, sess)["1h"]
    e1 = _ns(s1["end"])
    k = np.searchsorted(e1, out["t"].to_numpy(), "right") - 1
    okk = k >= 0
    kk = np.maximum(k, 0)
    use = okk & (s1["state"].to_numpy()[kk] != "warmup") & ~s1["excluded_primary"].to_numpy(bool)[kk]
    out["align1h"] = np.where(use, s1["alignment"].to_numpy(float)[kk], 0.0)
    out["instrument"] = sym
    return out


def labels(c6, bars: dict, panel: pd.DataFrame) -> pd.DataFrame:
    """Entry = open of the first 1m bar starting at or after t (same session). y in ATR15 units, long sign."""
    m = bars["1m"]
    ms = _ns(m.index)
    mo, mc = m["open"].to_numpy(float), m["close"].to_numpy(float)
    msid = pd.factorize(pd.DatetimeIndex(m["session"]))[0]
    s_lab = pd.DatetimeIndex(m["session"])
    su = pd.Index(pd.unique(s_lab))
    last_min = pd.Series(np.arange(len(ms))).groupby(msid).max().to_numpy()           # per session ordinal
    b = bars["15m"]
    e15 = _ns(b["end"])
    sid15 = su.get_indexer(pd.DatetimeIndex(b["session"]))
    lastbar = pd.Series(np.arange(len(b))).groupby(sid15).transform("max").to_numpy()
    j = panel["j"].to_numpy()
    t = e15[j]
    A = panel["atr"].to_numpy(float)
    sj = sid15[j]
    d15 = pd.Timedelta(minutes=15).value
    out = pd.DataFrame(index=panel.index)
    out["cost_base"] = c6["costs"]["base_round_trip"] / A
    out["cost_stress"] = c6["costs"]["stress_round_trip"] / A
    hz = c6["horizons"]
    for tag, delay in (("", 0), ("_d", c6["horizons"]["delay_bars"])):
        e = np.searchsorted(ms, t + delay * d15, "left")
        ok = (e < len(ms)) & ~panel["last_of_session"].to_numpy(bool)
        e = np.minimum(e, len(ms) - 1)
        ok &= msid[e] == sj
        out[f"entry{tag}"] = np.where(ok, e, -1)
        for h, spec in hz.items():
            if h == "delay_bars":
                continue
            if spec["kind"] == "bars":
                jj = np.minimum(j + spec["bars"] + delay, lastbar[j])
                x = np.searchsorted(ms, e15[jj], "left") - 1
            elif spec["kind"] == "session_close":
                x = last_min[sj]
            else:
                tgt = sj + spec["sessions"]
                okh = tgt < len(last_min)
                x = np.where(okh, last_min[np.minimum(tgt, len(last_min) - 1)], -1)
            good = ok & (x >= e) & (x >= 0)
            y = np.where(good, (mc[np.maximum(x, 0)] - mo[e]) / A, np.nan)
            out[f"y_{h}{tag}"] = y
            out[f"x_{h}{tag}"] = np.where(good, x, -1)
            out[f"end_{h}{tag}"] = np.where(good, ms[np.maximum(x, 0)] + pd.Timedelta(minutes=1).value, -1)
    return out


def sim_v1(m1: dict, e: int, x: int, d: int, A: float, stop_mult: float, tgt_mult: float) -> tuple[float, int]:
    """Gross R (1R = A) and exit minute. Fill at open[e]; a later bar opening beyond the stop or target
    exits at that open; stop and target inside one bar = stop; unresolved = close of minute x."""
    fill = m1["open"][e]
    s, g = fill - d * stop_mult * A, fill + d * tgt_mult * A
    lo, hi, op = m1["low"][e:x + 1], m1["high"][e:x + 1], m1["open"][e:x + 1]
    if d > 0:
        hs, hg = lo <= s, hi >= g
    else:
        hs, hg = hi >= s, lo <= g
    hit = np.flatnonzero(hs | hg)
    if not len(hit):
        return d * (m1["close"][x] - fill) / A, x
    k = int(hit[0])
    o = op[k]
    if k > 0 and (o - s) * d <= 0:
        px = o
    elif k > 0 and (o - g) * d >= 0:
        px = o
    elif hs[k]:
        px = s
    else:
        px = g
    return d * (px - fill) / A, e + k
