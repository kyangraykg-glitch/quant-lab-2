"""Strategy v1 engine: setups A, B, C from strategy/rules_v1.yaml, graded, simulated on 1m bars.

context(): per-15m-bar arrays known at each close (1h/4h S2 structure, 15m and 1h EMAs, levels).
candidates(): every setup candidate with its grade ("A", "acceptable", "skip") and skip reason.
simulate(): next-open fills, structural stop and target, time exit, optional EMA exit, one position
per instrument. Reuses the frozen Lab 5 detectors, structure_pass, EMA code and A2 level events."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab5 import events as E
from lab5 import structure as st
from lab5.ema.core import emas
from scripts.lab5_ema_census import states_for

MIN = pd.Timedelta(minutes=1).value


def _ns(x):
    return pd.DatetimeIndex(x).as_unit("ns").asi8


def _map(src_end, t):
    return np.searchsorted(src_end, t, "right") - 1


def context(R, c5, bars, sess):
    b = bars["15m"]
    n = len(b)
    C, O, H, L, A = (b[k].to_numpy(float) for k in ("close", "open", "high", "low", "atr"))
    s = R["structure"]
    raw = st.detect(c5, bars, s["detector"])
    tl1, ev1 = E.structure_pass(raw["major"], b, s["break_buffer_atr"], c5["events.H4.near_miss_atr"], s["trend_reading"])
    tl4, _ = E.structure_pass(raw["context"], b, s["break_buffer_atr"], c5["events.H4.near_miss_atr"], s["trend_reading"])
    s_lab = pd.DatetimeIndex(b["session"])
    valid = ~b["low_coverage"].to_numpy(bool)
    pos = pd.Index(sess.index).get_indexer(s_lab)
    restart = np.r_[True, np.diff(pos) > 1]
    e = emas(C, valid, restart, R["ema"]["periods"])
    cnt = pd.Series(valid.astype(int)).groupby(np.cumsum(restart)).cumsum().to_numpy()
    e5, e9, e20 = e[:, 0], e[:, 1], e[:, 2]
    al15 = np.where((e5 > e9) & (e5 > e20), 1, np.where((e20 > e5) & (e20 > e9), -1, 0))
    al15[cnt <= c5["a2.ema"]["warmup_bars"]] = 0
    s1 = states_for(c5, bars, sess)["1h"]
    t = _ns(b["end"])
    k = _map(_ns(s1["end"]), t)
    kk = np.maximum(k, 0)
    ok1 = (k >= 0) & (s1["state"].to_numpy()[kk] != "warmup") & ~s1["excluded_primary"].to_numpy(bool)[kk]
    sf = E.session_frame(c5, bars)
    tod = (pd.DatetimeIndex(b["end"]).hour * 60 + pd.DatetimeIndex(b["end"]).minute).to_numpy()
    cx = pd.DataFrame({"t": t, "session": s_lab, "C": C, "O": O, "H": H, "L": L, "A": A,
                       "e20": e20, "al15": al15,
                       "al1h": np.where(ok1, s1["alignment"].to_numpy(float)[kk], 0).astype(int),
                       "ema1h": np.where(ok1, s1["state"].to_numpy()[kk], "na"),
                       "st1h": tl1["state"].to_numpy(), "hi1h": tl1["last_high"].to_numpy(float), "lo1h": tl1["last_low"].to_numpy(float),
                       "st4h": tl4["state"].to_numpy(), "hi4h": tl4["last_high"].to_numpy(float), "lo4h": tl4["last_low"].to_numpy(float),
                       "tod": tod, "last": b["last_of_session"].to_numpy(bool)})
    for kx in ("PDH", "PDL", "PWH", "PWL"):
        cx[kx] = sf[kx].reindex(s_lab).to_numpy(float)
    return cx, ev1


def _areas(cx, j, d, exclude=None):
    """Opposing significant areas ahead of price in direction d (prices)."""
    cols = ("hi1h", "hi4h", "PDH", "PWH") if d > 0 else ("lo1h", "lo4h", "PDL", "PWL")
    v = np.array([cx[c].iat[j] for c in cols], float)
    if exclude is not None:
        v = v[np.abs(v - exclude) > 1e-9]
    return v[~np.isnan(v)]


def _cand(cx, j, d, setup, grade_a, stop, reason=None, **info):
    return {"j": j, "t": int(cx["t"].iat[j]), "d": d, "setup": setup, "gradeA": bool(grade_a),
            "stop_struct": float(stop), "reason": reason, **info}


def setup_a(R, cx):
    p = R["setups"]["A"]
    lb = p["lookback_bars"]
    al, lo, hi, e20, C = (cx[k].to_numpy() for k in ("al15", "L", "H", "e20", "C"))
    out = []
    for j in range(lb + 1, len(cx)):
        for d in (1, -1):
            trend = "bullish" if d > 0 else "bearish"
            if not (al[j] == d and al[j - 1] != d and (C[j] - e20[j]) * d > 0):
                continue
            w = slice(j - lb, j)
            weak = (al[w] != d).any()
            touch = ((lo[w] <= e20[w]) if d > 0 else (hi[w] >= e20[w])).any()
            if not (weak and touch):
                continue
            if cx["st1h"].iat[j] != trend or cx["al1h"].iat[j] != d:
                continue
            ext = lo[j - lb:j + 1].min() if d > 0 else hi[j - lb:j + 1].max()
            swing = cx["lo1h"].iat[j] if d > 0 else cx["hi1h"].iat[j]
            reason = "invalidated: correction broke the 1h swing" if not np.isnan(swing) and (ext - swing) * d <= 0 else None
            ga = cx["st4h"].iat[j] == trend and cx["ema1h"].iat[j] in ("aligned", "established")
            out.append(_cand(cx, j, d, "A", ga, ext, reason))
    return out


def setup_b(R, cx, lev: pd.DataFrame):
    out = []
    lo, hi, C = (cx[k].to_numpy() for k in ("L", "H", "C"))
    for r in lev.itertuples():
        j, j1, d = int(r.j), int(r.j1), int(r.d)
        if j1 >= len(cx) or (C[j1] - r.level) * d <= 0:
            continue
        ext = lo[j:j1 + 1].min() if d > 0 else hi[j:j1 + 1].max()
        reason = None
        if cx["st1h"].iat[j1] == ("bearish" if d > 0 else "bullish") and cx["al1h"].iat[j1] == -d:
            reason = "disqualified: strong opposing 1h trend"
        ga = cx["al15"].iat[j1] == d and cx["al1h"].iat[j1] != -d and (r.fam == "REF" or r.zone_size >= 2)
        out.append(_cand(cx, j1, d, "B", ga, ext, reason, level=float(r.level), touch_j=j))
    return out


def setup_c(R, cx, ev1: pd.DataFrame, buf_atr):
    p = R["setups"]["C"]
    tol = R["levels"]["touch_atr"]
    out = []
    lo, hi, C, A, e20 = (cx[k].to_numpy() for k in ("L", "H", "C", "A", "e20"))
    for r in ev1[ev1["kind"] == "BRK"].itertuples():
        jb, d, lvl = int(r.j), int(r.dir), float(r.level)
        for k in range(jb + 1, min(jb + 1 + p["retest_bars"], len(cx))):
            if (C[k] - lvl) * d < -buf_atr * A[k]:
                break                                                   # failed breakout
            near = (lo[k] <= lvl + tol * A[k]) if d > 0 else (hi[k] >= lvl - tol * A[k])
            if near and (C[k] - lvl) * d > 0:
                if (C[k] - e20[k]) * d > 0:
                    ext = min(lo[k], lvl) if d > 0 else max(hi[k], lvl)
                    trend_ok = cx["st4h"].iat[k] != ("bearish" if d > 0 else "bullish")
                    ga = cx["al1h"].iat[k] == d and trend_ok
                    out.append(_cand(cx, k, d, "C", ga, ext, None, level=lvl, break_j=jb))
                break
    return out


def candidates(R, cx, ev1, lev, setups):
    fn = {"A": lambda: setup_a(R, cx), "B": lambda: setup_b(R, cx, lev),
          "C": lambda: setup_c(R, cx, ev1, R["structure"]["break_buffer_atr"])}
    rows = sum((fn[s]() for s in setups), [])
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    se = R["session"]
    h0, m0 = map(int, se["first_entry_bar_end"].split(":"))
    h1, m1 = map(int, se["last_entry_bar_end"].split(":"))
    tod = cx["tod"].to_numpy()[df["j"]]
    win = (tod >= h0 * 60 + m0) & (tod <= h1 * 60 + m1)
    df.loc[~win & df["reason"].isna(), "reason"] = "skip: outside the entry window"
    df.loc[cx["last"].to_numpy()[df["j"]] & df["reason"].isna(), "reason"] = "skip: outside the entry window"
    df["session"] = cx["session"].to_numpy()[df["j"]]
    return df.sort_values(["t", "setup"], kind="stable").reset_index(drop=True)


# ------------------------------------------------------------------ execution
def minute_arrays(bars, sess, R):
    m = bars["1m"]
    ms = _ns(m.index)
    s_lab = pd.DatetimeIndex(m["session"])
    su = pd.Index(pd.unique(s_lab))
    sid = su.get_indexer(s_lab)
    close_ns = _ns(pd.DatetimeIndex(sess["close"].reindex(su)))
    flat = np.searchsorted(ms, close_ns - R["session"]["flat_minutes_before_close"] * MIN, "left")
    return {"t": ms, "sid": sid, "su": su, "flat": flat,
            **{k: m[k].to_numpy(float) for k in ("open", "high", "low", "close")}}


def _scan(m, e, end, d, stop, tgt):
    """Minutes e..end-1 checked for stop/target (gap beyond at a later open fills at that open; both
    in one minute = stop); otherwise exit at open[end]. Returns (exit price, minute index, reason)."""
    lo, hi, op = m["low"][e:end], m["high"][e:end], m["open"][e:end]
    hs = (lo <= stop) if d > 0 else (hi >= stop)
    hg = (hi >= tgt) if d > 0 else (lo <= tgt)
    hit = np.flatnonzero(hs | hg)
    if not len(hit):
        return m["open"][end], end, "time"
    k = int(hit[0])
    o = op[k]
    if k > 0 and (o - stop) * d <= 0:
        return o, e + k, "stop_gap"
    if k > 0 and (o - tgt) * d >= 0:
        return o, e + k, "target_gap"
    return (stop, e + k, "stop") if hs[k] else (tgt, e + k, "target")


def simulate(R, cx, cand: pd.DataFrame, m, mode: str, management: str, grades=("A", "acceptable")):
    """One position per instrument; returns (trades, candidate log with final grade)."""
    rk = R["risk"]
    al15, t15 = cx["al15"].to_numpy(), cx["t"].to_numpy()
    trades, log = [], []
    busy = -1
    pri = {s: i for i, s in enumerate(R["session"]["priority_on_same_bar"])}
    order = sorted(range(len(cand)), key=lambda i: (cand["t"].iat[i], not cand["gradeA"].iat[i], pri[cand["setup"].iat[i]]))
    for i in order:
        c = cand.iloc[i]
        j, d, A = int(c["j"]), int(c["d"]), float(cx["A"].iat[int(c["j"])])
        grade = "A" if c["gradeA"] else "acceptable"
        reason = c["reason"] if isinstance(c["reason"], str) else None
        rec = {**c.to_dict(), "grade": grade}
        e = int(np.searchsorted(m["t"], c["t"], "left"))
        if reason is None and (e >= len(m["t"]) or m["sid"][e] != m["su"].get_loc(c["session"])):
            reason = "skip: no next-open fill in the session"
        if reason is None:
            fill = m["open"][e]
            stop = c["stop_struct"] - d * rk["stop_buffer_atr"] * A
            risk = (fill - stop) * d
            if risk <= 0:
                reason = "skip: fill beyond the stop"
            elif risk > rk["stop_cap_atr"] * A:
                reason = "skip: stop wider than the cap"
            else:
                if risk < rk["stop_floor_atr"] * A:
                    risk = rk["stop_floor_atr"] * A
                    stop = fill - d * risk
                ar = _areas(cx, j, d, c.get("level") if c["setup"] == "C" else None)
                ahead = (ar - fill) * d
                ahead = ahead[ahead > 0]
                if len(ahead) and ahead.min() < rk["min_target_R"] * risk:
                    reason = "skip: opposing area closer than 1R"
                else:
                    dist = min(ahead.min(), rk["max_target_R"] * risk) if len(ahead) else rk["open_space_target_R"] * risk
                    tgt = fill + d * dist
        if reason is not None:
            rec["grade"] = "skip" if not reason.startswith("invalidated") else "invalidated"
            rec["reason"] = reason
            log.append(rec)
            continue
        rec["reason"] = None
        log.append(rec)
        if grade not in grades:
            continue
        if c["t"] < busy:
            log[-1]["reason"] = "skip: position already open"
            continue
        sidx = m["sid"][e]
        last_s = sidx + (R["session"]["swing_sessions"] - 1 if mode == "swing" else 0)
        if last_s >= len(m["flat"]):
            continue
        end = int(m["flat"][last_s])
        if end <= e:
            continue
        if management == "ema_exit":
            k = np.flatnonzero((t15 > m["t"][e]) & (t15 <= m["t"][end]) & (al15 == -d))
            if len(k):
                end = min(end, int(np.searchsorted(m["t"], t15[k[0]], "left")))
        px, xi, why = _scan(m, e, end, d, stop, tgt)
        if why == "time" and end < int(m["flat"][last_s]):
            why = "ema_exit"
        busy = m["t"][xi] + MIN
        trades.append({"j": j, "t": int(c["t"]), "setup": c["setup"], "grade": grade, "d": d, "fill": fill, "stop": stop,
                       "target": tgt, "risk": risk, "exit": px, "exit_t": int(m["t"][xi]), "why": why,
                       "pnl": d * (px - fill), "R": d * (px - fill) / risk, "target_R": dist / risk,
                       "session": c["session"], "e": e, "xi": xi})
    return pd.DataFrame(trades), pd.DataFrame(log)


def condition(cx, j):
    s, a, ema = cx["st1h"].iat[j], cx["al1h"].iat[j], cx["ema1h"].iat[j]
    if s in ("bullish", "bearish") and a == (1 if s == "bullish" else -1):
        return "trend"
    if ema == "consolidation" or (s == "neutral" and a == 0):
        return "range"
    return "transition"
