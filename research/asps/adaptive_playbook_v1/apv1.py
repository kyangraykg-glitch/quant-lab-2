"""Adaptive Playbook V1: frozen initial implementation (FROZEN_SPEC.md, freeze.json).

Shared intelligence is reused read-only: the engine context X (15m bars, 1H/4H S2 structure, zones,
trendlines, 15m fractals, 15m/1H EMA states), 5m bars, minute arrays, the reserved-session mask and the
corrected execution primitives (model.arrival, the contract). New here: the pathway layer (recognition on
15m, decisions on every completed 5m bar), scoring, horizon plans, execution with the capped ceiling,
structural management, and the books.

Everything is side-normalised: N = price (long) or -price (short); highs and lows swap. One code path
serves both sides. Every decision uses bars whose end <= tau only (asserted in `decide`)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import model as F
from lab5.structure.common import fractal_idx
from strategy import engine_v2 as V

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "freeze.json").read_text())
MIN = F.MIN
M15 = 15 * MIN
TREND = {1: "bullish", -1: "bearish"}
P_S, P_R, P_SC = SPEC["structure"], SPEC["risk"], SPEC["scoring"]
BUF = P_R["stop_buffer_atr"]
EST_COST = P_R["est_cost_per_share"]


# ===================================================================== preparation
def _ema_tf(bars, sess, warm):
    e, wm = V._ema3(bars, sess, [5, 9, 20], warm)
    return {"end": V._ns(bars["end"]), "e5": e[:, 0], "e9": e[:, 1], "e20": e[:, 2], "warm": wm,
            "C": bars["close"].to_numpy(float)}


def prepare(D, sess, c5):
    """Per-symbol arrays shared by both sides."""
    X, bars = D["X"], D["bars"]
    cx = X["cx"]
    b5 = bars["5m"]
    hi5, lo5 = fractal_idx(b5, P_S["fractal_n"])
    warm = c5["a2.ema"]["warmup_bars"]
    close_ns = V._ns(pd.DatetimeIndex(sess["close"]))
    s5 = pd.Index(sess.index).get_indexer(pd.DatetimeIndex(b5["session"]))
    end5 = V._ns(b5["end"])
    et5 = pd.DatetimeIndex(b5["end"]).tz_convert("America/New_York")
    P = {"X": X, "cx": cx, "m": D["m"], "mask": np.asarray(D["mask"], bool),
         "t15": cx.t.to_numpy(), "start15": V._ns(bars["15m"].index), "last15": cx["last"].to_numpy(bool),
         "A": cx.A.to_numpy(float), "end5": end5, "start5": V._ns(b5.index),
         "O5": b5.open.to_numpy(float), "H5": b5.high.to_numpy(float), "L5": b5.low.to_numpy(float),
         "C5": b5.close.to_numpy(float), "hi5": np.sort(hi5), "lo5": np.sort(lo5),
         "min5": (et5.hour * 60 + et5.minute).to_numpy(), "close5": close_ns[s5],
         "sess5": pd.DatetimeIndex(b5["session"]),
         "e1h": _ema_tf(bars["1h"], sess, warm), "e4h": _ema_tf(bars["4h"], sess, warm),
         "h1end": V._ns(bars["1h"]["end"]), "h1C": bars["1h"].close.to_numpy(float)}
    P["q5"] = np.searchsorted(P["t15"], end5, "right") - 1          # latest completed 15m bar
    P["qq5"] = np.searchsorted(P["t15"], end5, "left")              # 15m bar containing the 5m bar
    return P


def side(P, d):
    """Side-normalised view."""
    cx = P["cx"]
    g = lambda k: cx[k].to_numpy(float)
    if d > 0:
        S = {"H": g("H"), "L": g("L"), "C": g("C"), "O": g("O"),
             "H5": P["H5"], "L5": P["L5"], "C5": P["C5"], "O5": P["O5"],
             "fav5": P["hi5"], "sup5": P["lo5"], "lo1h": g("lo1h"), "hi1h": g("hi1h"), "lo4h": g("lo4h"),
             "hi4h": g("hi4h"), "PDH": g("PDH"), "PDL": g("PDL"), "PWH": g("PWH"), "PWL": g("PWL")}
    else:
        S = {"H": -g("L"), "L": -g("H"), "C": -g("C"), "O": -g("O"),
             "H5": -P["L5"], "L5": -P["H5"], "C5": -P["C5"], "O5": -P["O5"],
             "fav5": P["lo5"], "sup5": P["hi5"], "lo1h": -g("hi1h"), "hi1h": -g("lo1h"), "lo4h": -g("hi4h"),
             "hi4h": -g("lo4h"), "PDH": -g("PDL"), "PDL": -g("PDH"), "PWH": -g("PWL"), "PWL": -g("PWH")}
    fe, fc, fp = P["X"]["frac"][d]
    se, sc, sp = P["X"]["frac"][-d]
    o = np.argsort(fc, kind="stable")
    S["fav15"] = (fe[o], fc[o], d * fp[o])
    o = np.argsort(sc, kind="stable")
    S["sup15"] = (se[o], sc[o], d * sp[o])
    S["d"] = d
    S["st1h"], S["st4h"] = cx.st1h.to_numpy(), cx.st4h.to_numpy()
    S["al1h"] = cx.al1h.to_numpy(int) * d
    S["al15"] = cx.al15.to_numpy(int) * d
    S["st15"], S["dir15"] = cx.st15.to_numpy(), cx.dir15.to_numpy(int) * d
    S["tl"] = d * P["X"]["tl"][d]
    S["e5_15"], S["e9_15"], S["e20_15"] = d * cx.e5.to_numpy(float), d * cx.e9.to_numpy(float), d * cx.e20.to_numpy(float)
    return S


def zonesN(P, q, d):
    z = P["X"]["zones"][q]
    if not len(z):
        return np.zeros((0, 4))
    if d > 0:
        return z.copy()
    return np.c_[-z[:, 1], -z[:, 0], z[:, 2], z[:, 3]]


def htf(P, tf, tau, d):
    """EMA state of the last completed 1H/4H bar at tau: (mom, bear_loose) or (None, None) if unavailable."""
    e = P[tf]
    i = int(np.searchsorted(e["end"], tau, "right")) - 1
    if i < 0 or e["warm"][i] or not np.isfinite(e["e5"][i]):
        return None, None
    e5, e9, e20 = d * e["e5"][i], d * e["e9"][i], d * e["e20"][i]
    return bool(e5 > e9), bool(e20 > e5 and e20 > e9)


def last_conf(fr, q):
    """Index into fractal arrays (sorted by confirmation) of the latest one confirmed at or before 15m bar q."""
    return int(np.searchsorted(fr[1], q, "right")) - 1


def candle(o, h, l, c):
    rng = h - l
    if not rng > 0:
        return None
    return {"body": (c - o) / rng, "loc": (c - l) / rng, "wick": (h - max(o, c)) / rng, "range": rng}


# ===================================================================== recognition (15m)
def recognize(P, S, sym):
    """Opportunities per pathway on completed 15m bars. Returns list of dicts with a 15m lifecycle."""
    d = S["d"]
    H, L, C, A = S["H"], S["L"], S["C"], P["A"]
    n = len(C)
    out = []
    side_s = "long" if d > 0 else "short"
    # ---------------- B / C lineage (Family A breakout)
    buf, tol, ss = P_S["break_buffer_atr"], P_S["retest_touch_atr"], 2
    recent = []
    dup_count = 0
    for k in range(1, n):
        a = A[k]
        if not np.isfinite(a):
            continue
        lv = []
        for z in zonesN(P, k - 1, d):
            edge = z[1]
            if z[2] >= ss and C[k] - edge >= buf * a and C[k - 1] - edge < buf * a:
                lv.append((edge, "zone", float(z[2]), int(z[3])))
        v0, v1 = S["tl"][k - 1], S["tl"][k]
        if np.isfinite(v0) and np.isfinite(v1) and C[k] - v1 >= buf * a and C[k - 1] - v0 < buf * a:
            lv.append((v1, "trendline", 0.0, 0))
        for edge, kind, strength, bits in lv:
            recent = [r for r in recent if k - r[1] < P_S["duplicate_level_bars"]]
            if any(abs(edge - r[0]) <= 0.25 * a for r in recent):
                dup_count += 1
                continue
            recent.append((edge, k))
            o = {"pathway": "B", "id": f"{sym}|{side_s}|B|{k}|{d * edge:.4f}", "sym": sym, "d": d, "k": k,
                 "edge": edge, "kind": kind, "strength": strength, "bits": bits, "t0": int(P["t15"][k]),
                 "opposing_context": bool(S["st1h"][k] == TREND[-d] and S["al1h"][k] == -1)}
            end_j, end = min(k + P_S["breakout_window_bars"], n - 1), "expired"
            first_retest, retests = None, []
            for j in range(k + 1, min(k + 1 + P_S["breakout_window_bars"], n)):
                aj = A[j]
                if C[j] - edge <= -buf * aj:
                    end_j, end = j, "invalidated"
                    break
                if L[j] <= edge + tol * aj and C[j] > edge:
                    retests.append(j)
                    if first_retest is None:
                        first_retest = j
            o.update(end_j=end_j, end=end, first_retest=first_retest, retests=retests)
            out.append(o)
    # ---------------- A continuation (Family B leg)
    fe, fc, fp = S["fav15"]
    lb = P_S["continuation_leg_lookback"]
    for i0, c0, P0 in zip(fe, fc, fp):
        if c0 >= n or i0 < lb:
            continue
        if P0 != H[i0 - lb:i0 + 1].max():
            continue
        if not (S["st1h"][c0] == TREND[d] and S["al1h"][c0] != -1):
            continue
        o = {"pathway": "A", "id": f"{sym}|{side_s}|A|{int(i0)}", "sym": sym, "d": d, "i0": int(i0), "c0": int(c0),
             "P0": float(P0), "t0": int(P["t15"][c0])}
        end_j, end = min(int(i0) + P_S["continuation_window_bars"], n - 1), "expired"
        for j in range(c0, min(int(i0) + P_S["continuation_window_bars"] + 1, n)):
            a = A[j]
            if C[j] > P0:
                end_j, end = j, "completed"
                break
            if S["st1h"][j] != TREND[d]:
                end_j, end = j, "invalidated: 1h structure"
                break
            cl = L[i0 + 1:j + 1].min() if j > i0 else np.inf
            if np.isfinite(S["lo1h"][j]) and cl <= S["lo1h"][j]:
                end_j, end = j, "invalidated: 1h swing broken"
                break
            if np.isfinite(a) and P0 - cl > P_S["continuation_max_depth_atr"] * a:
                end_j, end = j, "invalidated: depth safeguard"
                break
        o.update(end_j=end_j, end=end)
        out.append(o)
    # ---------------- D reversal (exploratory)
    se, sc, sp = S["sup15"]
    used = set()
    for s in range(2, n):
        p = last_conf(S["fav15"], s - 1)
        if p < 1:
            continue
        h, h2 = int(fe[p]), int(fe[p - 1])
        PLH, PH2 = float(fp[p]), float(fp[p - 1])
        if h in used or not PLH < PH2:
            continue
        if not (C[s] > PLH and C[s - 1] <= PLH):
            continue
        ps = last_conf(S["sup15"], s - 1)
        prev_lows = [i for i in range(ps + 1) if se[i] < h]
        if not prev_lows:
            continue
        pl = float(sp[prev_lows[-1]])
        seg = L[h + 1:s + 1]
        if not len(seg):
            continue
        xb = h + 1 + int(np.argmin(seg))
        Xp = float(seg.min())
        if not Xp < pl:
            continue
        ax = A[xb]
        if not np.isfinite(ax):
            continue
        loc = False
        for z in zonesN(P, xb, d):
            if z[2] >= 2 and z[0] - 0.25 * ax <= Xp <= z[1] + 0.25 * ax:
                loc = True
        for key in ("lo1h", "lo4h", "PDL", "PWL"):
            v = S[key][xb]
            if np.isfinite(v) and abs(Xp - v) <= P_S["reversal_location_atr"] * ax:
                loc = True
        if not loc:
            continue
        used.add(h)
        o = {"pathway": "D", "id": f"{sym}|{side_s}|D|{s}|{d * PLH:.4f}", "sym": sym, "d": d, "s": s, "h": h,
             "PLH": PLH, "X": Xp, "xb": xb, "t0": int(P["t15"][s])}
        end_j, end = min(s + P_S["reversal_window_bars"], n - 1), "expired"
        for j in range(s + 1, min(s + P_S["reversal_window_bars"] + 1, n)):
            if C[j] < Xp:
                end_j, end = j, "invalidated"
                break
        o.update(end_j=end_j, end=end)
        out.append(o)
    return out, dup_count


# ===================================================================== decisions (5m clock)
def _five_range(P, t_lo, t_hi):
    """5m bar indices with end in [t_lo, t_hi]."""
    e = P["end5"]
    return int(np.searchsorted(e, t_lo, "left")), int(np.searchsorted(e, t_hi, "right"))


def eligible(P, b):
    qq = P["qq5"][b]
    if qq >= len(P["t15"]) or not P["mask"][qq] or P["last15"][qq]:
        return False
    w0, w1 = (int(x[:2]) * 60 + int(x[3:]) for x in SPEC["clock"]["window_et"])
    return w0 <= P["min5"][b] <= w1


def pivot_before(S, start5, ext_b, b):
    """T2 logic: latest favourable 5m pivot with extreme before ext_b, after start5, confirmed by b."""
    piv = S["fav5"]
    p = int(np.searchsorted(piv, ext_b, "left"))
    while p > 0:
        v = int(piv[p - 1])
        if v < start5:
            return None
        if v + P_S["fractal_n"] <= b:
            return v
        p -= 1
    return None


def pivot_after(S, start5, b):
    """Latest favourable 5m pivot with extreme at/after start5 confirmed by b."""
    piv = S["fav5"]
    p = int(np.searchsorted(piv, b - P_S["fractal_n"], "right"))
    if p and piv[p - 1] >= start5:
        return int(piv[p - 1])
    return None


def decisions(P, S, opps):
    """Every triggered, eligible 5m decision with both horizon plans, mandatory tests and scores."""
    rows = []
    t15, start15 = P["t15"], P["start15"]
    n15 = len(t15)
    for o in opps:
        pw, d = o["pathway"], S["d"]
        if pw == "B":
            t_lo = t15[o["k"]] + 1
            t_hi = t15[min(o["k"] + P_S["breakout_window_bars"], n15 - 1)]
            inval_t = t15[o["end_j"]] if o["end"] == "invalidated" else np.inf
            b0, b1 = _five_range(P, t_lo, min(t_hi, inval_t - 1))
            fr = o["first_retest"]
            fr_t = t15[fr] if fr is not None else np.inf
            ext_start5 = int(np.searchsorted(P["start5"], start15[o["k"]], "left"))
            for b in range(b0, b1):
                tau = P["end5"][b]
                q = P["q5"][b]
                if tau < fr_t:                                          # immediate status
                    T = S["H"][o["k"]]
                    # a 15m close beyond T is also the 5m close at the same tau: recorded as the 5m trigger
                    if S["C5"][b] > T:
                        _emit(P, S, o, b, tau, q, "B", T, "5m", rows)
                else:                                                   # retest pathway (C)
                    r_bars = [j for j in o["retests"] if t15[j] <= tau]
                    if not r_bars:
                        continue
                    j0 = r_bars[0]
                    r_start5 = int(np.searchsorted(P["start5"], start15[j0], "left"))
                    seg = S["L5"][r_start5:b + 1]
                    ext_b = r_start5 + int(np.argmin(seg))
                    piv = pivot_before(S, ext_start5, ext_b, b)
                    trig, T = None, None
                    if piv is not None and S["C5"][b] > S["H5"][piv]:
                        trig, T = "5m", S["H5"][piv]
                    elif tau == t15[q] and q > j0:
                        T15 = S["H"][r_bars[-1]] if r_bars[-1] < q else (S["H"][r_bars[-2]] if len(r_bars) > 1 else None)
                        if T15 is not None and S["C"][q] > T15:
                            trig, T = "15m", T15
                    if trig:
                        _emit(P, S, o, b, tau, q, "C", T, trig, rows, ext_b=ext_b, retest_bars=r_bars)
        elif pw == "A":
            t_lo = t15[o["c0"]]
            t_hi = t15[min(o["i0"] + P_S["continuation_window_bars"], n15 - 1)]
            end_t = t15[o["end_j"]] if o["end"] != "expired" else np.inf
            b0, b1 = _five_range(P, t_lo, min(t_hi, end_t - 1))
            st5 = int(np.searchsorted(P["start5"], start15[o["i0"] + 1], "left"))
            lead5 = int(np.searchsorted(P["start5"], start15[o["i0"]], "left"))
            for b in range(b0, b1):
                if b < st5:
                    continue
                tau, q = P["end5"][b], P["q5"][b]
                seg = S["L5"][st5:b + 1]
                ext_b = st5 + int(np.argmin(seg))
                piv = pivot_before(S, lead5, ext_b, b)
                trig, T = None, None
                if piv is not None and S["C5"][b] > S["H5"][piv]:
                    trig, T = "5m", S["H5"][piv]
                elif tau == t15[q]:
                    icl = o["i0"] + 1 + int(np.argmin(S["L"][o["i0"] + 1:q + 1])) if q > o["i0"] else None
                    if icl is not None and q - 1 >= icl and S["C"][q] > S["H"][icl:q].max():
                        trig, T = "15m", S["H"][icl:q].max()
                if trig:
                    _emit(P, S, o, b, tau, q, "A", T, trig, rows, ext_b=ext_b)
        else:                                                           # D
            t_lo = t15[o["s"]]
            t_hi = t15[min(o["s"] + P_S["reversal_window_bars"], n15 - 1)]
            end_t = t15[o["end_j"]] if o["end"] == "invalidated" else np.inf
            b0, b1 = _five_range(P, t_lo, min(t_hi, end_t - 1))
            s5 = int(np.searchsorted(P["start5"], start15[o["s"]], "left"))
            for b in range(b0, b1):
                tau, q = P["end5"][b], P["q5"][b]
                piv = pivot_after(S, s5, b)
                trig, T = None, None
                if piv is not None and S["C5"][b] > S["H5"][piv]:
                    trig, T = "5m", S["H5"][piv]
                elif tau == t15[q] and q > o["s"] and S["C"][q] > o["PLH"]:
                    trig, T = "15m", o["PLH"]
                if trig:
                    _emit(P, S, o, b, tau, q, "D", T, trig, rows)
    return rows


# ----------------------------------------------------------------------------- plans and scoring
def _destinations(P, S, o, q, b, close, horizon, pw):
    zs = zonesN(P, q, S["d"])
    cand = []
    for z in zs:
        if z[2] >= 2 and z[0] > close:
            if horizon == "swing" or (int(z[3]) & (V.BIT["swing_1h"] | V.BIT["PD"])):
                cand.append(float(z[0]))
    keys = ["hi1h", "PDH"] + (["hi4h", "PWH"] if horizon == "swing" else [])
    for k_ in keys:
        v = S[k_][q]
        if np.isfinite(v) and v > close:
            cand.append(float(v))
    fe, fc, fp = S["fav15"]
    p = last_conf(S["fav15"], q)
    lbk = P_S["destination_fractal_lookback_15m"]
    for i in range(p, -1, -1):
        if fe[i] < q - lbk:
            if fc[i] < q - lbk:
                break
            continue
        if fp[i] > close:
            cand.append(float(fp[i]))
    if pw == "A":
        cand.append(o["P0"]) if o["P0"] > close else None
    if pw == "C" and o["first_retest"] is not None:
        # previous breakout extreme: highest high from the break bar to the bar before the first retest bar
        hh = S["H"][o["k"]:o["first_retest"]].max()
        if hh > close:
            cand.append(float(hh))
    return (min(cand), len(cand)) if cand else (None, 0)


def _prebreak_swing(P, S, o, b):
    """Latest confirmed 15m supporting fractal formed before break bar k (within 26 bars), and intact."""
    se, sc, sp = S["sup15"]
    k = o["k"]
    p = last_conf(S["sup15"], k)
    for i in range(p, -1, -1):
        if se[i] < k and se[i] >= k - P_S["duplicate_level_bars"]:
            lowN = sp[i]
            st = int(np.searchsorted(P["start5"], P["start15"][se[i] + 1], "left"))
            intact = S["L5"][st:b + 1].min() > lowN if b >= st else True
            return int(se[i]), float(lowN), bool(intact)
        if se[i] < k - P_S["duplicate_level_bars"]:
            break
    return None, None, False


def _stop_point(P, S, o, pw, b, ext_b):
    if pw == "A":
        return float(S["L5"][ext_b]), "A: correction extreme (5m/15m)"
    if pw == "C":
        return float(S["L5"][ext_b]), "C: retest extreme"
    if pw == "D":
        st = int(np.searchsorted(P["start5"], P["start15"][o["h"] + 1], "left"))
        return float(S["L5"][st:b + 1].min()), "D: reversal extreme"
    i, lowN, intact = _prebreak_swing(P, S, o, b)
    if i is not None and intact:
        return lowN, "B: pre-break 15m swing"
    return float(S["L"][o["k"]]), "B: breakout candle extreme (fallback)"


def _plan(P, S, o, pw, b, q, close, T, horizon, ext_b):
    A = P["A"][q]
    if horizon == "intraday":
        sp, src = _stop_point(P, S, o, pw, b, ext_b)
    else:
        sp, src = S["lo1h"][q], "swing: protected 1H swing"
    tgt, ncand = _destinations(P, S, o, q, b, close, horizon, pw)
    pl = {"horizon": horizon, "stop_pt": sp, "stop_src": src, "target": tgt, "n_dest": ncand}
    anchor = close + 0.02
    stop = sp - BUF * A if np.isfinite(sp) else np.nan
    rho = anchor - stop
    pl.update(stop=stop, anchor=anchor, rho=rho)
    m3 = bool(np.isfinite(stop) and stop < close)
    m4 = bool(m3 and tgt is not None and (tgt - anchor) / rho >= P_R["min_rr"])
    rr = (tgt - anchor) / rho if (m3 and tgt is not None) else np.nan
    est = EST_COST / rho if m3 else np.nan
    ceiling = min(close + P_R["entry_ext_frac_rho"] * rho, (tgt + stop) / 2) if (m3 and tgt is not None) else np.nan
    m5 = bool(m3 and est <= P_R["max_est_cost_R"] and np.isfinite(ceiling) and ceiling > close)
    if horizon == "intraday":
        m6 = bool(tgt is not None and np.isfinite(sp))
    else:
        m6 = bool(S["st1h"][q] == TREND[S["d"]] and np.isfinite(S["lo1h"][q]) and S["lo1h"][q] < close
                  and tgt is not None and m4)
    pl.update(rr=rr, est_cost_R=est, ceiling=ceiling, M3=m3, M4=m4, M5=m5, M6=m6,
              unassessable=bool(tgt is None or not np.isfinite(sp)), ath=bool(ncand == 0),
              natural_atr=(close - stop) / A if m3 else np.nan)
    pl["flag_natural_gt_1atr"] = bool(m3 and close - stop > A)
    pl["flag_floor"] = bool(m3 and close - stop >= max(0.4 * A, 0.20))
    pl["flag_cap"] = bool(m3 and rho <= 2.5 * A)
    return pl


def _cat(o1, o2, s):
    """Points: neither 0, one 1, both 2, both + strength 3. None = unavailable = no point."""
    a, b = bool(o1), bool(o2)
    return (a + b) + (1 if (a and b and bool(s)) else 0)


def score(P, S, o, pw, b, q, tau, T, trig, pl, ext_b, retest_bars):
    d = S["d"]
    H, L, C, O, A = S["H"], S["L"], S["C"], S["O"], P["A"]
    a = A[q]
    obs, miss = {}, []

    def ob(name, fn):
        try:
            v = fn()
        except (IndexError, ValueError):
            v = None
        if v is None:
            miss.append(name)
        obs[name] = v
        return v

    m1h, bear1h_unused = htf(P, "e1h", tau, d)
    m4h, bear4h = htf(P, "e4h", tau, d)
    st1, st4 = S["st1h"][q], S["st4h"][q]
    if trig == "5m":
        tc = candle(S["O5"][b], S["H5"][b], S["L5"][b], S["C5"][b])
    else:
        tc = candle(O[q], H[q], L[q], C[q])
    k = o.get("k")
    bc = candle(O[k], H[k], L[k], C[k]) if k is not None else None
    rho, close = pl["rho"], S["C5"][b]
    ext = pl["anchor"] - T
    if pw == "A":
        c1 = ob("ctx_o1_4h_structure", lambda: st4 == TREND[d])
        c2 = ob("ctx_o2_1h_momentum", lambda: None if m1h is None else (m1h or S["al1h"][q] == 1))
        cs = ob("ctx_s_1h_4h_momentum", lambda: None if (m1h is None or m4h is None) else (m1h and m4h))
    elif pw in ("B", "C"):
        c1 = ob("ctx_o1_htf_structure", lambda: st1 == TREND[d] or (st1 == "neutral" and st4 == TREND[d]))
        c2 = ob("ctx_o2_htf_momentum", lambda: None if (m1h is None and m4h is None) else bool(m1h) or bool(m4h))
        cs = ob("ctx_s_1h_4h_structure", lambda: st1 == TREND[d] and st4 == TREND[d])
    else:
        xb, Xp = o["xb"], o["X"]
        ax = A[xb]

        def strong_loc():
            if any(z[2] >= 3 and z[0] - 0.25 * ax <= Xp <= z[1] + 0.25 * ax for z in zonesN(P, xb, d)):
                return True
            return any(np.isfinite(S[kk][xb]) and abs(Xp - S[kk][xb]) <= 0.25 * ax for kk in ("lo1h", "lo4h"))
        c1 = ob("ctx_o1_significant_location", strong_loc)
        c2 = ob("ctx_o2_htf_ema_transition", lambda: None if (m1h is None and m4h is None) else bool(m1h) or bool(m4h))
        cs = ob("ctx_s_htf_not_bearish", lambda: None if bear4h is None else (S["al1h"][q] != -1 and not bear4h))
    ctx = _cat(c1, c2, cs)

    # ---------------- structure
    if pw == "A":
        i0 = o["i0"]
        se, sc, sp = S["sup15"]

        def impulse():
            p = last_conf(S["sup15"], o["c0"])
            for i in range(p, -1, -1):
                if se[i] < i0:
                    return (o["P0"] - sp[i]) >= P_SC["impulse_atr"] * A[i0], int(se[i])
            return None, None
        imp, origin = impulse()
        s1 = ob("str_o1_impulse_1.5atr", lambda: imp)
        cl = S["L5"][ext_b]
        zs = zonesN(P, q, d)
        tol = P_SC["struct_prox_atr"] * a
        near_zone = any(z[2] >= 2 and z[0] - tol <= cl <= z[1] + tol for z in zs)

        def near_struct():
            if near_zone:
                return True
            for kk in ("lo1h", "lo4h"):
                if np.isfinite(S[kk][q]) and abs(cl - S[kk][q]) <= tol:
                    return True
            p = last_conf(S["sup15"], q)
            for i in range(p, -1, -1):
                if i0 - P_S["continuation_leg_lookback"] <= se[i] <= i0 and abs(cl - sp[i]) <= tol:
                    return True
            return False
        s2 = ob("str_o2_near_area_or_swing", near_struct)
        ss_ = ob("str_s_touch_significant_zone", lambda: near_zone)
    elif pw == "B":
        i, lowN, intact = _prebreak_swing(P, S, o, b)
        s1 = ob("str_o1_boundary", lambda: o["strength"] >= P_SC["boundary_strength"] or o["kind"] == "trendline")
        s2 = ob("str_o2_prebreak_swing_intact", lambda: bool(i is not None and intact))
        ss_ = ob("str_s_boundary_strength3", lambda: o["strength"] >= P_SC["boundary_strength"])
    elif pw == "C":
        i, lowN, intact = _prebreak_swing(P, S, o, b)
        rx = S["L5"][ext_b]
        s1 = ob("str_o1_break_candle_A2", lambda: None if bc is None else (bc["body"] >= P_SC["break_body"] and bc["loc"] >= 0.5))
        s2 = ob("str_o2_holds_prebreak_swing", lambda: None if i is None else bool(rx > lowN))
        ss_ = ob("str_s_tested_edge", lambda: bool(rx <= o["edge"]))
    else:
        s, xb, Xp = o["s"], o["xb"], o["X"]
        se, sc, sp = S["sup15"]
        s1 = ob("str_o1_shift_0.15atr", lambda: C[s] - o["PLH"] >= P_SC["shift_close_atr"] * A[s])

        def hl():
            p = last_conf(S["sup15"], q)
            for i in range(p, -1, -1):
                if se[i] > xb and sp[i] > Xp:
                    return True
                if se[i] <= xb:
                    break
            return False
        s2 = ob("str_o2_new_higher_low", hl)
        ss_ = ob("str_s_htf_extreme", lambda: any(np.isfinite(S[kk][xb]) and abs(Xp - S[kk][xb]) <= 0.25 * A[xb]
                                                  for kk in ("lo1h", "lo4h", "PDL", "PWL")))
    stc = _cat(s1, s2, ss_)

    # ---------------- price action
    if pw == "A":
        def rel():
            if origin is None or q <= o["i0"]:
                return None
            imp_b = np.abs(C[origin:o["i0"] + 1] - O[origin:o["i0"] + 1]).mean()
            cor_b = np.abs(C[o["i0"] + 1:q + 1] - O[o["i0"] + 1:q + 1]).mean()
            return bool(cor_b < imp_b)
        p1 = ob("pa_o1_correction_weaker", rel)
        p2 = ob("pa_o2_trigger_body0.5", lambda: None if tc is None else (tc["body"] >= P_SC["trigger_body"] and tc["loc"] >= 0.5))
        ps = ob("pa_s_trigger_body0.6", lambda: None if tc is None else (tc["body"] >= P_SC["strong_body"] and tc["loc"] >= 0.5))
    elif pw == "B":
        p1 = ob("pa_o1_break_body0.3", lambda: None if bc is None else (bc["body"] >= P_SC["break_body"] and bc["loc"] >= 0.5))
        p2 = ob("pa_o2_break_wick", lambda: None if bc is None else bc["wick"] <= P_SC["max_adverse_wick"] + 1e-12)
        ps = ob("pa_s_break_body0.6", lambda: None if bc is None else (bc["body"] >= P_SC["strong_body"] and bc["loc"] >= 0.5))
    elif pw == "C":
        def ctrl():
            i, lowN, _ = _prebreak_swing(P, S, o, b)
            if i is None:
                return None
            hb = o["k"] + int(np.argmax(H[o["k"]:q + 1]))
            if hb >= q:
                return None
            tr = lambda j0, j1: np.mean([max(H[j], C[j - 1]) - min(L[j], C[j - 1]) for j in range(j0, j1 + 1)])
            return bool(tr(hb + 1, q) <= tr(max(i, 1), hb))
        p1 = ob("pa_o1_controlled_return", ctrl)
        rb = [j for j in retest_bars if j <= q]

        def rclose():
            if not rb:
                return None
            j = rb[-1]
            c_ = candle(O[j], H[j], L[j], C[j])
            return None if c_ is None else bool(C[j] > o["edge"] and c_["loc"] >= 0.5)
        p2 = ob("pa_o2_retest_recovery_close", rclose)
        ps = ob("pa_s_trigger_body0.6", lambda: None if tc is None else (tc["body"] >= P_SC["strong_body"] and tc["loc"] >= 0.5))
    else:
        xb = o["xb"]
        p1 = ob("pa_o1_weakening", lambda: bool(((S["st15"][xb:q + 1] == "weakening") & (S["dir15"][xb:q + 1] == -1)).any()))
        cand = [candle(O[j], H[j], L[j], C[j]) for j in range(xb + 1, q + 1)]
        big = [(c_, j) for c_, j in zip(cand, range(xb + 1, q + 1)) if c_ is not None and c_["range"] >= P_SC["expansion_range_atr"] * A[j]]
        p2 = ob("pa_o2_opposing_expansion", lambda: any(c_["body"] >= P_SC["expansion_body"] for c_, _ in big))
        ps = ob("pa_s_expansion_body0.6", lambda: any(c_["body"] >= P_SC["strong_body"] and c_["loc"] >= 0.5 for c_, _ in big))
    pac = _cat(p1, p2, ps)

    # ---------------- entry quality
    fav = None if tc is None else tc["loc"] >= 0.5
    es = ob("ent_s_fav_close_ext_0.25rho", lambda: None if fav is None else (fav and ext <= P_SC["ext_rho_strong"] * rho))
    if pw in ("A", "C"):
        e1 = ob("ent_o1_fav_trigger_close", lambda: fav)
        xbar = int(np.searchsorted(P["t15"], P["end5"][ext_b], "left"))
        lim = P_SC["timely_bars"][pw]
        e2 = ob("ent_o2_timely", lambda: max(q - xbar, 0) <= lim)
    elif pw == "B":
        e1 = ob("ent_o1_acceptance", lambda: bool(q > k and (C[k + 1:q + 1] > o["edge"]).any()))
        e2 = ob("ent_o2_timely", lambda: (q - k) <= P_SC["timely_bars"]["B"])
    else:
        s = o["s"]

        def consec():
            n_ = 0
            for j in range(s, q + 1):
                if C[j] > o["PLH"]:
                    n_ += 1
                else:
                    break
            return n_ >= 2
        e1 = ob("ent_o1_two_closes", consec)
        e2 = ob("ent_o2_timely", lambda: (q - s) <= P_SC["timely_bars"]["D"])
    enc = _cat(e1, e2, es)

    # ---------------- economic quality
    ok = pl["M3"] and pl["target"] is not None
    x1 = ob("eco_o1_rr1.25", lambda: None if not ok else pl["rr"] >= P_SC["rr_obs"])
    x2 = ob("eco_o2_ext_0.25atr", lambda: ext <= P_SC["ext_atr"] * a)
    xs = ob("eco_s_rr1.5_cost0.05", lambda: None if not ok else (pl["rr"] >= P_SC["rr_strong"] and pl["est_cost_R"] <= P_SC["cost_strong_R"]))
    ecc = _cat(x1, x2, xs)
    cats = {"context": ctx, "structure": stc, "price_action": pac, "entry": enc, "economic": ecc}
    total = sum(cats.values())
    n_obs = sum(bool(obs[kk]) for kk in obs if "_s_" not in kk)
    return total, cats, obs, miss, n_obs


def grade_of(total, mandatory_ok):
    if not mandatory_ok:
        return "F"
    for g, (lo, hi) in P_SC["grades"].items():
        if lo <= total <= hi:
            return g
    raise AssertionError(total)


def _emit(P, S, o, b, tau, q, pw, T, trig, rows, ext_b=None, retest_bars=()):
    """Build one decision row (only for triggered 5m closes). Causality asserted."""
    assert P["end5"][b] == tau and P["t15"][q] <= tau and (q + 1 >= len(P["t15"]) or P["t15"][q + 1] > tau)
    elig = eligible(P, b)
    close = S["C5"][b]
    row = {"id": o["id"], "sym": o["sym"], "d": S["d"], "pathway": pw, "tau": int(tau), "b5": int(b), "q": int(q),
           "trigger": trig, "T": float(T), "closeN": float(close), "atr": float(P["A"][q]), "eligible_time": elig,
           "session": P["sess5"][b], "final2h": bool(tau >= P["close5"][b] - 120 * MIN),
           "label": label(S, q), "opposing_context": o.get("opposing_context", False)}
    if not elig:
        row["stage"] = "trigger outside eligible clock"
        rows.append(row)
        return
    if ext_b is None:
        ext_b = b
    plans = {}
    for h in ("intraday", "swing"):
        pl = _plan(P, S, o, pw, b, q, close, T, h, ext_b)
        tot, cats, obs, miss, n_obs = score(P, S, o, pw, b, q, tau, T, trig, pl, ext_b, retest_bars)
        mand = pl["M3"] and pl["M4"] and pl["M5"] and pl["M6"]
        pl.update(score=tot, cats=cats, obs=obs, missing=miss, n_obs=n_obs, mandatory_ok=bool(mand),
                  grade=grade_of(tot, mand), qualified=bool(mand and tot >= P_SC["thresholds"][pw]))
        plans[h] = pl
    order = ("swing", "intraday") if row["final2h"] else ("intraday", "swing")
    pick = next((h for h in order if plans[h]["qualified"]), None)
    if pick is None:
        pick = next((h for h in order if plans[h]["mandatory_ok"]), None)
    if pick is None:
        pick = next((h for h in order if not plans[h]["unassessable"] and plans[h]["M3"]), order[0])
    row["plans"] = plans
    row["horizon"] = pick
    row["qualified"] = plans[pick]["qualified"]
    row["stage"] = "qualified" if row["qualified"] else ("score below threshold" if plans[pick]["mandatory_ok"] else "mandatory failed")
    rows.append(row)


def label(S, q):
    st1, a15, cls = S["st1h"][q], S["al15"][q], S["st15"][q]
    if cls == "consolidation":
        return "consolidation"
    if st1 == "neutral":
        return "transition"
    if cls == "weakening" and S["dir15"][q] == 1:
        return "deterioration"
    if st1 == TREND[S["d"]]:
        exp = cls in ("aligned", "established") and S["dir15"][q] == 1
        if exp:
            prev_corr = q > 0 and S["al15"][q - 1] != 1
            return "resumption" if prev_corr else "expansion"
        if a15 != 1:
            return "correction"
    return "other"


# ===================================================================== execution and management
def mtf_arrays(P, D, tf):
    b = D["bars"][tf]
    hi, lo = fractal_idx(b, P_S["fractal_n"])
    return {"end": V._ns(b["end"]), "start": V._ns(b.index), "H": b.high.to_numpy(float), "L": b.low.to_numpy(float),
            "C": b.close.to_numpy(float), "O": b.open.to_numpy(float), "hi": np.sort(hi), "lo": np.sort(lo)}


def mtf_side(M, d):
    if d > 0:
        return {**M, "fav": M["hi"], "sup": M["lo"]}
    return {**M, "H": -M["L"], "L": -M["H"], "C": -M["C"], "O": -M["O"], "fav": M["lo"], "sup": M["hi"]}


def det_signal(MT, t_fill, t_end):
    """U13 deterioration on one management timeframe. Returns (time of completed bar or None, events)."""
    e, H, L, C = MT["end"], MT["H"], MT["L"], MT["C"]
    fn = P_S["fractal_n"]
    b0 = int(np.searchsorted(e, t_fill + MIN, "left"))
    b1 = int(np.searchsorted(e, t_end, "right"))
    favs, sups = MT["fav"], MT["sup"]
    F_px, F_conf, failed, ev = None, None, None, []
    for bb in range(b0, b1):
        # favourable pivots confirmed at bb, formed after the fill
        p = int(np.searchsorted(favs, bb - fn, "left"))
        if p < len(favs) and favs[p] == bb - fn and MT["start"][favs[p]] >= t_fill:
            F_px, F_conf = H[favs[p]], bb
        if F_px is not None and bb > F_conf and failed is None and H[bb] >= F_px and C[bb] < F_px:
            failed = int(e[bb])
            ev.append(("failed_expansion", failed))
        if failed is not None:
            ps = int(np.searchsorted(sups, bb - fn, "right")) - 1
            if ps >= 0 and C[bb] < L[sups[ps]]:
                ev.append(("supporting_break", int(e[bb])))
                return int(e[bb]), ev
    return None, ev


def protected_signal(P, S, D, horizon, d, t_fill, t_end):
    """Independent exit: intraday 15m close below latest confirmed 15m fractal low (known before the bar);
    swing: 1H close below lo1h known at that close."""
    t15 = P["t15"]
    if horizon == "intraday":
        q0 = int(np.searchsorted(t15, t_fill + MIN, "left"))
        q1 = int(np.searchsorted(t15, t_end, "right"))
        for j in range(q0, q1):
            p = last_conf(S["sup15"], j - 1)
            if p >= 0 and S["C"][j] < S["sup15"][2][p]:
                return int(t15[j])
        return None
    e1 = P["h1end"]
    c1 = d * P["h1C"]
    j0 = int(np.searchsorted(e1, t_fill + MIN, "left"))
    j1 = int(np.searchsorted(e1, t_end, "right"))
    for j in range(j0, j1):
        q = int(np.searchsorted(t15, e1[j], "right")) - 1
        lv = S["lo1h"][q]
        if np.isfinite(lv) and c1[j] < lv:
            return int(e1[j])
    return None


def ema_exit_signal(P, S, t_fill, t_end):
    """Inherited M_B: completed 15m close with bearish loose alignment (EMA20 above EMA5 and EMA9)."""
    t15 = P["t15"]
    q0 = int(np.searchsorted(t15, t_fill + MIN, "left"))
    q1 = int(np.searchsorted(t15, t_end, "right"))
    hit = np.flatnonzero(S["al15"][q0:q1] == -1)
    return int(t15[q0 + hit[0]]) if len(hit) else None


def run_exit(m, e, end, fill, stop, target, mexit, C):
    """Exit precedence per minute (spec §6). mexit: minute index of a scheduled market exit (<= end)."""
    if fill <= stop:
        k = e + 1
        return k, float(m["open"][k]) - C.market_exit_slippage_per_share, "fill_beyond_stop_unwind"
    through = target + C.target_trade_through_per_share
    for k in range(e, end + 1):
        op = float(m["open"][k])
        if k > e and op <= stop:
            return k, op - C.market_exit_slippage_per_share, "stop_gap"
        if k > e and op >= through:
            return k, target, "target_gap_capped"
        if k == mexit:
            return k, op - C.market_exit_slippage_per_share, "market"
        if m["low"][k] <= stop:
            return k, stop - C.market_exit_slippage_per_share, "stop"
        if k > e and m["high"][k] >= through:
            return k, target, "target"
    raise AssertionError("unreachable")


def execute(ctx, row, C, uncapped=False):
    """Entry and all management variants for one decision row (its selected plan). Side-normalised."""
    P, S, mN, MTs, D = ctx["P"], ctx["S"], ctx["mN"], ctx["MT"], ctx["D"]
    pl = row["plans"][row["horizon"]]
    due = row["tau"] + C.entry_latency_minutes * MIN
    cap = np.inf if uncapped else pl["ceiling"]
    e, raw, why = F.arrival(mN, due, row["session"], cap, C.entry_slippage_per_share)
    if why:
        return {"status": "cancelled_above_ceiling" if why == "opening_price_outside_limit" else why, "arrival_openN": raw}
    fill = raw + C.entry_slippage_per_share
    sid = int(mN["sid"][e])
    last = sid if row["horizon"] == "intraday" else min(sid + SPEC["clock"]["swing_sessions"] - 1, len(mN["flat"]) - 1)
    end = int(mN["flat"][last])
    if not (e < end < len(mN["t"])):
        return {"status": "no_horizon", "arrival_openN": raw}
    t_fill, t_end = int(mN["t"][e]), int(mN["t"][end])
    mt = MTs["5m" if row["horizon"] == "intraday" else "15m"]
    t_det, evs = det_signal(mt, t_fill, t_end)
    t_pro = protected_signal(P, S, D, row["horizon"], row["d"], t_fill, t_end)

    def to_minute(t_sig):
        if t_sig is None:
            return end
        k = int(np.searchsorted(mN["t"], t_sig + C.entry_latency_minutes * MIN, "left"))
        return min(k, end)
    cands = [(to_minute(t_det), "deterioration_failed_expansion"), (to_minute(t_pro), "deterioration_protected_break"), (end, "liquidation" if row["horizon"] == "intraday" else "horizon")]
    mexit, mwhy = min(cands, key=lambda z: z[0])
    stop, target, rho = pl["stop"], pl["target"], pl["rho"]
    x, px, why = run_exit(mN, e, end, fill, stop, target, mexit, C)
    if why == "market":
        why = mwhy
    out = {"status": "filled", "arrival_openN": raw, "e": e, "fillN": fill, "fill_ns": t_fill, "x": x, "exitN": px,
           "why": why, "R": (px - fill) / rho, "exit_t": int(mN["t"][x]), "end": end,
           "events": ";".join(f"{a}@{b}" for a, b in evs), "t_det": t_det, "t_protected": t_pro}
    hi, lo = mN["high"][e:x + 1], mN["low"][e:x + 1]
    out["mfe_R"] = float((hi.max() - fill) / rho)
    out["mae_R"] = float((fill - lo.min()) / rho)
    out["hold_min"] = int((out["exit_t"] - t_fill) // MIN)
    # overnight contribution: gaps across session boundaries while held
    sids = mN["sid"][e:x + 1]
    brk = np.flatnonzero(np.diff(sids) != 0)
    out["overnight_R"] = float(sum(mN["open"][e + i + 1] - mN["close"][e + i] for i in brk) / rho)
    out["overnight_sessions"] = int(len(brk))
    # controls on the identical fill
    t_ema = ema_exit_signal(P, S, t_fill, t_end)
    xu, pu, wu = run_exit(mN, e, end, fill, stop, pl["anchor"] + rho, to_minute(t_ema), C)
    out.update(ctrl_unchanged_R=(pu - fill) / rho, ctrl_unchanged_why=wu, ctrl_unchanged_exit_t=int(mN["t"][xu]))
    x1, p1, w1 = run_exit(mN, e, end, fill, stop, pl["anchor"] + rho, mexit, C)
    out.update(ctrl_partial_R=0.5 * (p1 - fill) / rho + 0.5 * out["R"], ctrl_partial_leg1_why=w1)
    return out
