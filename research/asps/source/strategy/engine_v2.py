"""Strategy V2 engine (rules: strategy/rules_v2.yaml; manual version: docs/strategy_v2_playbook.md).

context():       V1 context (reused unchanged) plus 15m and 5m EMAs, the 15m Lab 5 EMA classifier,
                 15m fractal swings, 1h trendlines and the bounded area inventory (zones).
opportunities(): the four families A-D as lifecycles: identified, developing (armed with a trigger
                 level T and an invalidation point I at each 15m close), ended (invalidated,
                 expired or completed).
run():           entries from every opportunity (15m or 5m confirmation), qualification (stop,
                 target, room), setup-level simulation with management M_A, M_B or M_C and full
                 diagnostics. Every opportunity is evaluated independently (no portfolio limits).
Every value at a decision time uses only bars closed by then."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab5.ema import spec as espec
from lab5.ema.core import classify, emas
from lab5.structure.common import fractal_idx
from strategy import engine as G

MIN = pd.Timedelta(minutes=1).value
BIT = {"swing_1h": 1, "swing_4h": 2, "PD": 4, "PW": 8}
TREND = {1: "bullish", -1: "bearish"}


def _ns(x):
    return pd.DatetimeIndex(x).as_unit("ns").asi8


def _restart(b, sess):
    pos = pd.Index(sess.index).get_indexer(pd.DatetimeIndex(b["session"]))
    return np.r_[True, np.diff(pos) > 1]


def _ema3(b, sess, periods, warmup):
    valid = ~b["low_coverage"].to_numpy(bool)
    rs = _restart(b, sess)
    e = emas(b["close"].to_numpy(float), valid, rs, periods)
    cnt = pd.Series(valid.astype(int)).groupby(np.cumsum(rs)).cumsum().to_numpy()
    return e, cnt <= warmup


def _ffill_last(n, conf, px, idx):
    """Per bar: the last swing (price, extreme index) confirmed at or before it."""
    p, i = np.full(n, np.nan), np.full(n, -1)
    o = np.argsort(conf, kind="stable")
    p[conf[o]], i[conf[o]] = px[o], idx[o]
    p = pd.Series(p).ffill().to_numpy()
    i = pd.Series(np.where(i >= 0, i, np.nan)).ffill().fillna(-1).to_numpy(int)
    return p, i


# ------------------------------------------------------------------ context
def context(R, c5, bars, sess):
    cx, ev1 = G.context(R, c5, bars, sess)
    b, b5, b1 = bars["15m"], bars["5m"], bars["1h"]
    n = len(b)
    warm_n = c5["a2.ema"]["warmup_bars"]
    e, wm = _ema3(b, sess, R["ema"]["periods"], warm_n)
    cx["e5"], cx["e9"], cx["warm"] = e[:, 0], e[:, 1], wm
    bb = b.copy()
    bb.attrs["calendar"] = sess.index
    s15 = classify(bb, "15m", espec.params(c5))
    cx["st15"], cx["dir15"] = s15["state"].to_numpy(), s15["dir"].to_numpy(int)
    # 15m fractal swings
    fn = R["internal"]["fractal_n"]
    hi, lo = fractal_idx(b, fn)
    H, L = cx["H"].to_numpy(), cx["L"].to_numpy()
    cx["fh_px"], cx["fh_i"] = _ffill_last(n, hi + fn, H[hi], hi)
    cx["fl_px"], cx["fl_i"] = _ffill_last(n, lo + fn, L[lo], lo)
    frac = {1: (hi, hi + fn, H[hi]), -1: (lo, lo + fn, L[lo])}
    # 5m
    e5m, w5 = _ema3(b5, sess, R["ema"]["periods"], warm_n)
    x5 = {"end": _ns(b5["end"]), "C": b5["close"].to_numpy(float), "e5": e5m[:, 0], "e9": e5m[:, 1],
          "e20": e5m[:, 2], "warm": w5}
    # 1h trendlines from the alternated 1h swings known at each 15m close
    raw = G.st.detect(c5, bars, R["structure"]["detector"])
    tl = _trendlines(R, raw["major"], cx, b1)
    zones = _zones(R, raw, cx, sess)
    sess_codes = pd.Index(sess.index).get_indexer(pd.DatetimeIndex(cx["session"]))
    return {"cx": cx, "ev1": ev1, "x5": x5, "frac": frac, "tl": tl, "zones": zones, "scode": sess_codes, "raw": raw}


def _trendlines(R, maj, cx, b1):
    p = R["areas"]["trendline"]
    n = len(cx)
    t = cx["t"].to_numpy()
    end1 = _ns(b1["end"])
    k1 = np.searchsorted(end1, t, "left")                     # 1h bar holding the 15m close
    typ, px, ext, c = (maj[k].to_numpy() for k in ("type", "price", "ext_idx", "c"))
    keep, snaps, times = [], [], []
    for q in range(len(maj)):
        if keep and typ[keep[-1]] == typ[q]:
            j = keep[-1]
            if (px[q] > px[j]) if typ[q] == 1 else (px[q] < px[j]):
                keep[-1] = q
        else:
            keep.append(q)
        hs = [k for k in keep if typ[k] == 1][-2:]
        ls = [k for k in keep if typ[k] == -1][-2:]
        snaps.append((tuple(hs), tuple(ls)))
        times.append(c[q])
    times = np.array(times)
    out = {1: np.full(n, np.nan), -1: np.full(n, np.nan)}   # 1: falling line over highs (long break), -1: rising over lows
    si = np.searchsorted(times, t, "right") - 1
    for j in range(n):
        if si[j] < 0:
            continue
        hs, ls = snaps[si[j]]
        for d, pair in ((1, hs), (-1, ls)):
            if len(pair) < 2:
                continue
            a, z = pair
            if ext[z] - ext[a] < p["min_spacing_1h_bars"] or k1[j] - ext[z] > p["max_projection_1h_bars"]:
                continue
            if (d == 1 and px[z] >= px[a]) or (d == -1 and px[z] <= px[a]):
                continue
            slope = (px[z] - px[a]) / (ext[z] - ext[a])
            v = px[z] + slope * (k1[j] - ext[z])
            ref = px[z]
            if abs(v - ref) >= p["min_distance_from_swing_atr"] * cx["A"].iat[j]:
                out[d][j] = v
    return out


def _zones(R, raw, cx, sess):
    """Per 15m close: zones (lo, hi, strength, kinds bitmask), nearest keep_per_side above and below."""
    z = R["areas"]
    s = z["sources"]
    t = cx["t"].to_numpy()
    A, C = cx["A"].to_numpy(), cx["C"].to_numpy()
    scode = pd.Index(sess.index).get_indexer(pd.DatetimeIndex(cx["session"]))
    px, born, die, w, bit = [], [], [], [], []
    for role, key in (("major", "swing_1h"), ("context", "swing_4h")):
        r = raw[role]
        bj = np.searchsorted(t, r["c"].to_numpy(), "left")
        ok = bj < len(t)
        bs = scode[np.minimum(bj, len(t) - 1)]
        px.append(r["price"].to_numpy(float)[ok]); born.append(bj[ok]); die.append(bs[ok] + s[key]["live_sessions"])
        w.append(np.full(ok.sum(), s[key]["weight"])); bit.append(np.full(ok.sum(), BIT[key]))
    px, born, die, w, bit = (np.concatenate(x) for x in (px, born, die, w, bit))
    refs = [("PDH", "PDH_PDL", "PD"), ("PDL", "PDH_PDL", "PD"), ("PWH", "PWH_PWL", "PW"), ("PWL", "PWH_PWL", "PW")]
    R_px = np.stack([cx[k].to_numpy(float) for k, _, _ in refs], 1)
    R_w = np.array([s[g]["weight"] for _, g, _ in refs])
    R_b = np.array([BIT[b] for _, _, b in refs])
    k_side, merge = z["keep_per_side"], z["merge_atr"]
    out = []
    for j in range(len(t)):
        a = A[j]
        if not np.isfinite(a):
            out.append(np.zeros((0, 4)))
            continue
        m = (born <= j) & (die > scode[j])
        rp = R_px[j]
        okr = np.isfinite(rp)
        P = np.r_[px[m], rp[okr]]
        W = np.r_[w[m], R_w[okr]]
        B = np.r_[bit[m], R_b[okr]]
        if not len(P):
            out.append(np.zeros((0, 4)))
            continue
        o = np.argsort(P)
        P, W, B = P[o], W[o], B[o]
        grp = np.r_[0, np.cumsum(np.diff(P) > merge * a)]
        ng = grp[-1] + 1
        lo = np.full(ng, np.inf); hi = np.full(ng, -np.inf)
        np.minimum.at(lo, grp, P); np.maximum.at(hi, grp, P)
        st = np.bincount(grp, W, ng)
        kb = np.zeros(ng, int)
        np.bitwise_or.at(kb, grp, B.astype(int))
        Z = np.c_[lo, hi, st, kb]
        mid = (lo + hi) / 2
        above, below = Z[mid > C[j]][:k_side], Z[mid <= C[j]][-k_side:]
        out.append(np.r_[below, above])
    return out


def kinds(bits: int) -> str:
    return "+".join(k for k, v in BIT.items() if int(bits) & v) or "none"


# ------------------------------------------------------------------ opportunities (lifecycles)
def _opp(fam, d, j0, ident, **info):
    return {"fam": fam, "d": d, "j0": j0, "id": ident, "rows": [], "end_j": None, "end": None, **info}


def fam_a(R, X, d):
    p = R["families"]["A"]
    cx, Z, TL = X["cx"], X["zones"], X["tl"][d]
    C, H, L, A = (cx[k].to_numpy() for k in ("C", "H", "L", "A"))
    st1h, al1h, al4 = cx["st1h"].to_numpy(), cx["al1h"].to_numpy(), cx["st4h"].to_numpy()
    buf, tol, ss = R["structure"]["break_buffer_atr"], p["retest"]["touch_atr"], R["areas"]["significant_strength"]
    n = len(C)
    out, recent = [], []
    for k in range(1, n):
        a = A[k]
        if not np.isfinite(a):
            continue
        lv = []
        for z in Z[k - 1]:
            edge = z[1] if d > 0 else z[0]
            if z[2] >= ss and (C[k] - edge) * d >= buf * a and (C[k - 1] - edge) * d < buf * a:
                lv.append((edge, "zone", z[2], int(z[3])))
        v0, v1 = TL[k - 1], TL[k]
        if np.isfinite(v0) and np.isfinite(v1) and (C[k] - v1) * d >= buf * a and (C[k - 1] - v0) * d < buf * a:
            lv.append((v1, "trendline", 0.0, 0))
        for edge, kind, strength, bits in lv:
            recent = [r for r in recent if k - r[1] < p["duplicate_level_bars"]]
            o = _opp("A", d, k, f"A{d:+d}:{k}:{edge:.2f}", level=edge, area=kind, strength=strength, kinds=bits)
            if any(abs(edge - r[0]) <= 0.25 * a for r in recent):
                o["end_j"], o["end"] = k, "duplicate signal (same level broken again)"
                out.append(o)
                continue
            recent.append((edge, k))
            if st1h[k] == TREND[-d] and al1h[k] == -d:
                o["end_j"], o["end"] = k, "rejected: 1h structure and EMA against"
                out.append(o)
                continue
            o["gradeA"] = bool(al1h[k] == d and al4[k] != TREND[-d])
            T = H[k] if d > 0 else L[k]
            I = edge - d * 0.25 * a
            o["rows"].append((k, T, I, "immediate"))
            for j in range(k + 1, min(k + 1 + p["window_bars"], n)):
                aj = A[j]
                if (C[j] - edge) * d <= -buf * aj:
                    o["end_j"], o["end"] = j, "invalidated: failed breakout"
                    break
                near = (L[j] <= edge + tol * aj) if d > 0 else (H[j] >= edge - tol * aj)
                if near and (C[j] - edge) * d > 0:
                    T = H[j] if d > 0 else L[j]
                    I = min(L[j], edge) if d > 0 else max(H[j], edge)
                    o["rows"].append((j, T, I, "retest"))
                else:
                    o["rows"].append((j, T, I, o["rows"][-1][3]))
            else:
                o["end_j"], o["end"] = min(k + p["window_bars"], n - 1), "expired"
            out.append(o)
    return out


def fam_b(R, X, d):
    p = R["families"]["B"]
    cx, Z = X["cx"], X["zones"]
    C, H, L, A = (cx[k].to_numpy() for k in ("C", "H", "L", "A"))
    st1h, al1h, al15 = cx["st1h"].to_numpy(), cx["al1h"].to_numpy(), cx["al15"].to_numpy()
    sw = cx["lo1h"].to_numpy() if d > 0 else cx["hi1h"].to_numpy()
    weak = (cx["al15"].to_numpy() != d) | ((cx["st15"].to_numpy() == "weakening") & (cx["dir15"].to_numpy() == d))
    ext_i, conf_i, ext_px = X["frac"][d]
    n, lb, tol = len(C), 26, p["area_touch_atr"]
    out = []
    for i0, c0, P0 in zip(ext_i, conf_i, ext_px):
        if c0 >= n or i0 < lb:
            continue
        seg = H[i0 - lb:i0 + 1] if d > 0 else L[i0 - lb:i0 + 1]
        if P0 != (seg.max() if d > 0 else seg.min()):
            continue
        if not (st1h[c0] == TREND[d] and al1h[c0] != -d):
            continue
        o = _opp("B", d, c0, f"B{d:+d}:{i0}", leg_px=float(P0), leg_i=int(i0))
        o["gradeA"] = None
        for j in range(c0, min(i0 + p["window_bars"] + 1, n)):
            a = A[j]
            if not np.isfinite(a):
                continue
            if (C[j] - P0) * d > 0:
                o["end_j"], o["end"] = j, "completed: new leg extreme"
                break
            if st1h[j] != TREND[d]:
                o["end_j"], o["end"] = j, "invalidated: 1h structure changed"
                break
            w = L[i0 + 1:j + 1] if d > 0 else H[i0 + 1:j + 1]
            icl = i0 + 1 + (int(np.argmin(w)) if d > 0 else int(np.argmax(w)))
            cl = L[icl] if d > 0 else H[icl]
            if np.isfinite(sw[j]) and (cl - sw[j]) * d <= 0:
                o["end_j"], o["end"] = j, "invalidated: 1h swing broken"
                break
            depth = (P0 - cl) * d
            if depth > p["max_depth_atr"] * a:
                o["end_j"], o["end"] = j, "invalidated: correction too deep"
                break
            if depth < p["min_depth_atr"] * a or not weak[i0 + 1:j + 1].any():
                continue
            zz = Z[j]
            beyond = (P0 - (zz[:, 0] + zz[:, 1]) / 2) * d >= 0.5 * a if len(zz) else np.array([], bool)
            hit = (cl >= zz[:, 0] - tol * a) & (cl <= zz[:, 1] + tol * a) & beyond if len(zz) else np.array([], bool)
            if not hit.any():
                continue
            k = int(np.argmax(np.where(hit, zz[:, 2], -1)))
            T = H[icl:j + 1].max() if d > 0 else L[icl:j + 1].min()
            o["rows"].append((j, T, cl, f"area {kinds(zz[k, 3])} s{zz[k, 2]:.0f}"))
            o.setdefault("strength", float(zz[k, 2]))
        else:
            o["end_j"], o["end"] = min(i0 + p["window_bars"], n - 1), "expired"
        out.append(o)
    return out


def fam_cd(R, X, d):
    p = R["families"]["C"]
    cx, Z = X["cx"], X["zones"]
    C, H, L, A = (cx[k].to_numpy() for k in ("C", "H", "L", "A"))
    al15, st15, dir15 = cx["al15"].to_numpy(), cx["st15"].to_numpy(), cx["dir15"].to_numpy()
    fpx = (cx["fh_px"] if d > 0 else cx["fl_px"]).to_numpy()
    fi = (cx["fh_i"] if d > 0 else cx["fl_i"]).to_numpy()
    ss, tol = R["areas"]["significant_strength"], 0.25
    n = len(C)
    out, recent = [], []
    for k in range(9, n):
        a = A[k]
        if not np.isfinite(a) or not (al15[k - 8:k + 1] == -d).any():
            continue
        for z in Z[k - 1]:
            if z[2] < ss:
                continue
            near_edge, far_edge = (z[1], z[0]) if d > 0 else (z[0], z[1])
            if not ((C[k - 1] - near_edge) * d > tol * a and (near_edge + d * tol * a - (L[k] if d > 0 else H[k])) * d >= 0):
                continue
            mid = (z[0] + z[1]) / 2
            recent = [r for r in recent if k - r[1] <= p["repeat_touch_bars"]]
            if any(abs(mid - r[0]) <= 0.25 * a for r in recent):
                recent = [r if abs(mid - r[0]) > 0.25 * a else (r[0], k) for r in recent]
                continue
            recent.append((mid, k))
            o = _opp("C", d, k, f"C{d:+d}:{k}:{mid:.2f}", zone=(float(z[0]), float(z[1])), strength=float(z[2]), kinds=int(z[3]))
            weak_seen = False
            for j in range(k, min(k + p["window_bars"] + 1, n)):
                aj = A[j]
                if (C[j] - far_edge) * d < -0.25 * aj:
                    o["end_j"], o["end"] = j, "invalidated: area broken"
                    break
                weak_seen = weak_seen or bool(((st15[max(0, j - 4):j + 1] == "weakening") & (dir15[max(0, j - 4):j + 1] == -d)).any())
                weak = weak_seen or al15[j] != -d
                ext = L[k:j + 1].min() if d > 0 else H[k:j + 1].max()
                if not ((C[j] - far_edge) * d >= 0 and weak):
                    continue
                if fi[j] >= k - 10 and np.isfinite(fpx[j]):
                    T = fpx[j]
                else:
                    T = H[k:j + 1].max() if d > 0 else L[k:j + 1].min()
                if (T - C[j]) * d <= 0:
                    continue
                o["rows"].append((j, T, ext, "weakening" if weak_seen else "alignment lost"))
                o["weak_seen"] = weak_seen
            else:
                o["end_j"], o["end"] = min(k + p["window_bars"], n - 1), "expired"
            out.append(o)
    return out


def opportunities(R, X):
    out = []
    for d in (1, -1):
        out += fam_a(R, X, d) + fam_b(R, X, d) + fam_cd(R, X, d)
    return out


# ------------------------------------------------------------------ entries
def _mom(e5, e9, e20, d):
    return (e5 > e9) if d > 0 else (e20 > e5)


def _trigger(R, X, j, T, d, method):
    """Trigger in the bar after j. Returns (decision ns, close, ATR ref, zone bar) or (None, reason)."""
    cx = X["cx"]
    C, A = cx["C"].to_numpy(), cx["A"].to_numpy()
    q = j + 1
    ext = R["entry"]["max_extension_atr"] * A[j]
    if method == "15m":
        c = C[q]
        if (c - T) * d <= 0:
            return None, None
        if cx["warm"].iat[q] or not _mom(cx["e5"].iat[q], cx["e9"].iat[q], cx["e20"].iat[q], d):
            return None, "incomplete: no momentum"
        if (c - T) * d > R["entry"]["max_extension_atr"] * A[q]:      # ATR15 of the last closed 15m bar
            return None, "incomplete: extended beyond the trigger"
        return (int(cx["t"].iat[q]), c, A[q], q, q), None
    x5 = X["x5"]
    t = cx["t"].to_numpy()
    a5, b5 = np.searchsorted(x5["end"], t[j], "right"), np.searchsorted(x5["end"], t[q], "right")
    why = None
    for r in range(a5, b5):
        c = x5["C"][r]
        if (c - T) * d <= 0:
            continue
        if x5["warm"][r] or not _mom(x5["e5"][r], x5["e9"][r], x5["e20"][r], d):
            why = "incomplete: no momentum"
            continue
        if (c - T) * d > ext:
            why = "incomplete: extended beyond the trigger"
            continue
        return (int(x5["end"][r]), c, A[j], j, q), None
    return None, why


def target_for(R, zones, fill, risk, d, fam):
    """Near edge of the nearest opposing zone >= min_R away; a significant zone closer rejects."""
    tg = R["targets"]
    ss = R["areas"]["significant_strength"]
    max_r = tg["D"]["max_R"] if fam == "D" else tg["max_R"]
    if len(zones):
        lo, hi, st = zones[:, 0], zones[:, 1], zones[:, 2]
        inside = (lo <= fill) & (fill <= hi)
        near = np.where(d > 0, lo, hi)
        dist = (near - fill) * d
        ok = (dist > 0) & ~inside
        if (ok & (st >= ss) & (dist < tg["min_R"] * risk)).any():
            return None, "rejected: significant opposing area within 1R"
        far = ok & (dist >= tg["min_R"] * risk)
        if far.any():
            k = np.flatnonzero(far)[np.argmin(dist[far])]
            return (min(dist[k], max_r * risk), f"zone {kinds(zones[k, 3])} s{st[k]:.0f}"), None
    if fam == "D":
        return None, "rejected: no target area for a countertrend trade"
    return (tg["open_space_R"] * risk, "open space"), None


def qualify(R, X, m, opp, trig, I, mode, allowed):
    cx = X["cx"]
    t, close_px, a, zj, q = trig
    d, fam = opp["d"], opp["fam"]
    rk = R["risk"]
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    h1, m1 = map(int, R["session"]["decision_window"][1].split(":"))
    et = pd.Timestamp(t, tz="UTC").tz_convert("America/New_York")
    tod = et.hour * 60 + et.minute
    last_close = bool(cx["last"].iat[q]) and int(cx["t"].iat[q]) == t      # decision at the session's last close
    if not (h0 * 60 + m0 <= tod <= h1 * 60 + m1) or last_close:
        return None, "rejected: outside the decision window"
    e = int(np.searchsorted(m["t"], t, "left"))
    if e >= len(m["t"]) or m["su"][m["sid"][e]] != cx["session"].iat[q]:
        return None, "rejected: no next-open fill in the session"
    fill = m["open"][e]
    stop = I - d * rk["stop_buffer_atr"] * a
    risk = (fill - stop) * d
    if risk <= 0:
        return None, "rejected: fill beyond the stop"
    floor = max(rk["stop_floor_atr"] * a, rk["stop_floor_usd"])
    if risk < floor:
        risk, stop = floor, fill - d * floor
    eff_mode = "intraday" if fam == "D" else mode
    if risk > rk["stop_cap_atr"][eff_mode] * a:
        return None, "rejected: stop wider than the cap"
    tg, why = target_for(R, X["zones"][zj], fill, risk, d, fam)
    if tg is None:
        return None, why
    dist, tname = tg
    return {"t": t, "e": e, "zj": zj, "fill": fill, "stop": stop, "risk": risk, "target": fill + d * dist,
            "target_R": dist / risk, "target_area": tname, "atr": a, "mode": eff_mode, "trigger_close": close_px}, None


def classify_cd(cx, j, d):
    return "D" if cx["st1h"].iat[j] == TREND[-d] and cx["al1h"].iat[j] == -d else "C"


def grade(o, cx, j, fam):
    d = o["d"]
    if fam == "A":
        return bool(o.get("gradeA"))
    if fam == "B":
        return bool(cx["st4h"].iat[j] == TREND[d] and cx["ema1h"].iat[j] in ("aligned", "established"))
    if fam == "C":
        return bool(o.get("strength", 0) >= 3 and o.get("weak_seen"))
    return bool(o.get("strength", 0) >= 3)


# ------------------------------------------------------------------ management and diagnostics
def _deterioration(X, m, je, kmax, d):
    """Minute index of the next open after the first 15m close in (je, kmax] that shows (a) loose
    alignment against the trade or (b) lost momentum and a close beyond the last 15m fractal low
    (high) formed after entry. Returns (index or None, kind, index of the (a)-only exit or None)."""
    cx = X["cx"]
    C, al = cx["C"].to_numpy(), cx["al15"].to_numpy()
    e5, e9, e20, t = cx["e5"].to_numpy(), cx["e9"].to_numpy(), cx["e20"].to_numpy(), cx["t"].to_numpy()
    ext_i, conf_i, px = X["frac"][-d]
    first, first_a = None, None
    for k in range(je, kmax + 1):
        if al[k] == -d:
            idx = int(np.searchsorted(m["t"], t[k], "left"))
            if first is None:
                first = (idx, "opposing alignment")
            first_a = idx
            break
        if first is None and not _mom(e5[k], e9[k], e20[k], d):
            ok = (ext_i >= je) & (conf_i <= k)
            if ok.any():
                lvl = px[ok][np.argmax(conf_i[ok])]
                if (C[k] - lvl) * d < 0:
                    first = (int(np.searchsorted(m["t"], t[k], "left")), "momentum lost + internal break")
    if first is None:
        return None, None, first_a
    return first[0], first[1], first_a


def simulate(R, X, m, ent, d, mgmt):
    rk_c = R["costs"]
    cx = X["cx"]
    e = ent["e"]
    sidx = m["sid"][e]
    last_s = sidx + (R["session"]["swing_sessions"] - 1 if ent["mode"] == "swing" else 0)
    if last_s >= len(m["flat"]):
        return None
    end = int(m["flat"][last_s])
    if end <= e or end >= len(m["t"]):
        return None
    fill, stop, tgt, risk = ent["fill"], ent["stop"], ent["target"], ent["risk"]
    t15 = cx["t"].to_numpy()
    je = int(np.searchsorted(t15, m["t"][e], "right"))           # first 15m bar closing after the fill
    kmax = int(np.searchsorted(t15, m["t"][end], "right")) - 1
    det, det_kind, det_a = _deterioration(X, m, je, kmax, d)
    end_eff = min(end, det) if det is not None else end
    thr = fill + d * R["management"]["early_threshold_R"] * risk
    extra = 0.0
    if mgmt == "M_A":
        px, xi, why = G._scan(m, e, end_eff, d, stop, tgt)
        rr = d * (px - fill) / risk
    elif mgmt == "M_B":
        px, xi, why = G._scan(m, e, end_eff, d, stop, thr if (thr - tgt) * d < 0 else tgt)
        rr = d * (px - fill) / risk
        if why.startswith("target"):
            why = why.replace("target", "early") if (thr - tgt) * d < 0 else why
    else:                                                          # M_C
        p1, x1, w1 = G._scan(m, e, end_eff, d, stop, thr if (thr - tgt) * d < 0 else tgt)
        if w1.startswith("target") and (thr - tgt) * d < 0:
            extra = rk_c["partial_extra_per_share"]
            p2, xi, w2 = G._scan(m, x1, end_eff, d, fill, tgt)     # from the threshold minute: stop first
            rr = 0.5 * d * (p1 - fill) / risk + 0.5 * d * (p2 - fill) / risk
            px, why = p2, "partial+" + w2
        else:
            px, xi, why = p1, x1, w1
            rr = d * (px - fill) / risk
    if why == "time" and end_eff < end:
        why = "deterioration"
    # diagnostics: in-trade excursions (fill to exit) and the hypothetical structural path (to stop or horizon)
    hi, lo = m["high"], m["low"]
    seg_h = np.r_[hi[e:xi], px] if xi > e else np.array([max(fill, px)])
    seg_l = np.r_[lo[e:xi], px] if xi > e else np.array([min(fill, px)])
    fav = (seg_h.max() - fill) if d > 0 else (fill - seg_l.min())
    adv = (fill - seg_l.min()) if d > 0 else (seg_h.max() - fill)
    H, L = hi[e:end], lo[e:end]
    hs = (L <= stop) if d > 0 else (H >= stop)
    s_i = int(np.argmax(hs)) if hs.any() else len(H)
    path_f = ((H - fill) if d > 0 else (fill - L)) / risk
    diag = {"mfe_R": fav / risk, "mae_R": adv / risk,
            "path_mfe_before_stop_R": float(path_f[:s_i].max()) if s_i > 0 else 0.0,
            "path_stopped": bool(hs.any()), "path_stop_min": s_i}
    for th in (0.5, 1.0, 1.5, 2.0):
        hit = np.flatnonzero(path_f >= th)
        k = int(hit[0]) if len(hit) else -1
        diag[f"p{th}_before_stop"] = bool(k >= 0 and k < s_i)
        diag[f"p{th}_min"] = k if k >= 0 and k < s_i else None
        diag[f"p{th}_after_exit"] = bool(k >= 0 and k < s_i and e + k > xi)
    tr_ = (H - tgt >= 0) if d > 0 else (L - tgt <= 0)
    kt = int(np.argmax(tr_)) if tr_.any() else -1
    diag["path_target_before_stop"] = bool(kt >= 0 and kt < s_i)
    diag["det_kind"] = det_kind
    if det_a is not None and det_a > e:                            # counterfactual: V1-style exit (opposing alignment only)
        pa, _, wa = G._scan(m, e, min(end, det_a), d, stop, tgt)
    else:
        pa, _, wa = G._scan(m, e, end, d, stop, tgt)
    diag["cf_opposing_only_R"] = d * (pa - fill) / risk if mgmt == "M_A" else None
    jx = min(int(np.searchsorted(t15, m["t"][xi], "right")) - 1, len(cx) - 1)
    diag["exit_st15"], diag["exit_al15"] = cx["st15"].iat[jx], int(cx["al15"].iat[jx])
    return {"exit": px, "xi": xi, "exit_t": int(m["t"][xi]), "why": why, "R": rr, "extra_cost": extra, **diag}


# ------------------------------------------------------------------ run one configuration on one instrument
def run(R, X, m, opps, cfg, allowed):
    """Setup level: every opportunity evaluated on its own. allowed: per 15m bar, the decision session
    is in the period and not replay-reserved. Returns (trades, opportunity log)."""
    cx = X["cx"]
    method, mode, mgmt = cfg["entry"], cfg["mode"], cfg["management"]
    chg = R["entry"]["rearm_change_atr"]
    A = cx["A"].to_numpy()
    trades, log = [], []
    for o in opps:
        rec = {"id": o["id"], "fam": o["fam"], "d": o["d"], "j0": o["j0"], "end": o["end"], "armed": len(o["rows"]) > 0,
               "entries": 0, "rejections": [], "incomplete": None, "in_period": bool(allowed[o["j0"]])}
        if not rec["in_period"]:
            continue
        used, busy = [], -1
        for (j, T, I, note) in o["rows"]:
            if j + 1 >= len(cx) or (method == "15m" and o["end_j"] is not None and j + 1 >= o["end_j"] and o["end"].startswith("invalid")):
                break
            if cx["t"].iat[j] < busy or not allowed[j]:
                continue
            if any(abs(T - u[0]) <= chg * A[j] and abs(I - u[1]) <= chg * A[j] for u in used):
                continue
            trig, why = _trigger(R, X, j, T, o["d"], method)
            if trig is None:
                if why:
                    rec["incomplete"] = why
                continue
            if not allowed[trig[4]]:
                continue
            fam = classify_cd(cx, trig[4], o["d"]) if o["fam"] == "C" else o["fam"]
            used.append((T, I))
            ent, rej = qualify(R, X, m, {**o, "fam": fam}, trig, I, mode, allowed)
            if ent is None:
                rec["rejections"].append(rej)
                rec.setdefault("rej_detail", []).append({"t": trig[0], "j": j, "q": trig[4], "T": T, "I": I, "fam": fam, "reason": rej})
                continue
            sim = simulate(R, X, m, ent, o["d"], mgmt)
            if sim is None:
                rec["rejections"].append("rejected: horizon beyond the data")
                continue
            busy = sim["exit_t"]
            rec["entries"] += 1
            jd = trig[4]
            trades.append({"opp": o["id"], "fam": fam, "d": o["d"], "setup_note": note, "entry_no": rec["entries"],
                           "j": j, "jd": jd, "T": T, "I": I, "gradeA": grade(o, cx, j, fam),
                           "session": cx["session"].iat[jd], "condition": G.condition(cx, j),
                           "area": o.get("area") or ("zone" if "zone" in o else "correction"),
                           "area_strength": o.get("strength"), **ent, **sim})
            if rec["entries"] >= cfg.get("max_entries", R["entry"]["max_entries_per_opportunity"]):
                break
        log.append(rec)
    tr = pd.DataFrame(trades)
    if len(tr):
        tr = flag_duplicates(R, tr)
    return tr, pd.DataFrame(log)


def flag_duplicates(R, tr):
    pri = {f: i for i, f in enumerate(R["entry"]["duplicate_priority"])}
    tr = tr.assign(_p=tr["fam"].map(pri)).sort_values(["t", "_p"], kind="stable").reset_index(drop=True)
    win = R["entry"]["duplicate_minutes"] * MIN
    dup = np.zeros(len(tr), bool)
    kept = {1: [], -1: []}
    for i, r in enumerate(tr.itertuples()):
        if any(r.t - k < win for k in kept[r.d][-3:]):
            dup[i] = True
        else:
            kept[r.d].append(r.t)
    return tr.drop(columns="_p").assign(duplicate=dup)
