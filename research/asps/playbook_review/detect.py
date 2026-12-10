"""Causal detection and measurement of every area interaction (long and short) for the playbook review.

No entries, stops, targets, R or P&L. Prices are side-normalised internally (long: as is; short: negated)
so one code path serves both sides; every reported price is in real units, every distance in ATR (15m ATR
at the interaction bar k, fixed per interaction) and signed so that positive = in the side's favour.

Definitions (fixed before any output was viewed):
  area          zone of the existing inventory Z[k-1] (strength >= 2) entirely beyond the previous close on the
                entry side (long: zone hi < close[k-1]); near edge = hi (long) / lo (short)
  away          a close >= 0.5 ATR (ATR of that bar) beyond the near edge
  interaction   first bar k whose low (long) reaches the near edge, with an 'away' close after the start of the
                latest earlier interaction on an overlapping area (0.25 ATR) and within the last 78 bars (3 sessions);
                one interaction per bar and side: the nearest area entered
  window        bar k through the last 15m bar of the following session ("next 2 sessions")
  label         rejected: a close back beyond the near edge, then a bar reaching near edge + 1 ATR, with no close
                beyond the far edge before it; accepted: two consecutive closes beyond the far edge; chop: neither
  triggers      T0 close of bar k; T1 first 15m close above the prior bar's high; T2 first 5m close above the
                latest confirmed 5m fractal high preceding the running 5m extreme; T3 same on 15m. Searched from k
                to the end of the window or the acceptance bar, whichever first (causal: every value is known at
                the trigger bar's close).
"""
import numpy as np
import pandas as pd

from lab5.structure.common import fractal_idx
from strategy import engine as G

AWAY_ATR = 0.5
REJECT_ATR = 1.0
OVERLAP_ATR = 0.25
ARM_LOOKBACK = 78
TRIGGERS = ("T0_touch_close", "T1_close_above_prior_bar", "T2_5m_structure_shift", "T3_15m_structure_shift")
BIT = {"swing_1h": 1, "swing_4h": 2, "PD": 4, "PW": 8}
MIN = 60_000_000_000


def ema_state(e5, e9, e20, d):
    if not np.isfinite([e5, e9, e20]).all():
        return "warmup"
    if (e5 - e9) * d > 0 and (e9 - e20) * d > 0:
        return "with"
    if (e5 - e9) * d < 0 and (e9 - e20) * d < 0:
        return "against"
    return "mixed"


def references(R, X):
    """All swing references (highs and lows) with birth bar and death session."""
    t = X["cx"].t.to_numpy()
    rows = []
    for role, key in (("major", "swing_1h"), ("context", "swing_4h")):
        r = X["raw"][role]
        bj = np.searchsorted(t, r["c"].to_numpy(), "left")
        ok = bj < len(t)
        rows.append(pd.DataFrame({"price": r.price.to_numpy(float)[ok], "born": bj[ok],
                                  "die": X["scode"][bj[ok]] + R["areas"]["sources"][key]["live_sessions"],
                                  "kind": np.where(r.type.to_numpy()[ok] > 0, f"{key}_high", f"{key}_low")}))
    return pd.concat(rows, ignore_index=True)


def five_minute(bars5):
    b = bars5.reset_index(drop=True)
    end = pd.DatetimeIndex(b["end"]).tz_convert("UTC").asi8
    hi, lo = fractal_idx(b, 2)
    return {"end": end, "O": b.open.to_numpy(float), "H": b.high.to_numpy(float), "L": b.low.to_numpy(float),
            "C": b.close.to_numpy(float), "fh": np.sort(hi), "fl": np.sort(lo)}


def detect(R, D, sym):
    X, m, mask = D["X"], D["m"], D["mask"]
    cx = X["cx"]
    n = len(cx)
    t = cx.t.to_numpy()
    O, H, L, C, A = (cx[k].to_numpy(float) for k in ("O", "H", "L", "C", "A"))
    scode = X["scode"]
    REF = references(R, X)
    f5 = five_minute(D["bars"]["5m"])
    x5 = X["x5"]
    win_end = np.searchsorted(scode, scode + 2, "left") - 1     # last bar of the following session
    ss = R["areas"]["significant_strength"]
    rows = []
    for d in (1, -1):
        lowN, highN, closeN, openN = (L, H, C, O) if d > 0 else (-H, -L, -C, -O)
        pivN = np.sort(X["frac"][d][0])        # opposite pivots (highs for long) in 15m bar indices
        extF = np.sort(X["frac"][-d][0])       # same-side pivots (lows for long)
        l5, h5, c5 = (f5["L"], f5["H"], f5["C"]) if d > 0 else (-f5["H"], -f5["L"], -f5["C"])
        piv5 = f5["fh"] if d > 0 else f5["fl"]
        hist = []                               # (loN, hiN, start bar, session code)
        for k in range(5, n):
            a = A[k]
            if not (np.isfinite(a) and mask[k] and np.isfinite(A[k - 1])):
                continue
            z = X["zones"][k - 1]
            if not len(z):
                continue
            zN = z[:, :2] if d > 0 else -z[:, [1, 0]]
            cand = (z[:, 2] >= ss) & (zN[:, 1] < closeN[k - 1]) & (lowN[k] <= zN[:, 1])
            if not cand.any():
                continue
            order = np.flatnonzero(cand)[np.argsort(-zN[cand, 1], kind="stable")]
            pick = None
            for zi in order:
                lo_, hi_ = zN[zi]
                prev = [s for (pl, ph, s, _) in hist if pl <= hi_ + OVERLAP_ATR * a and ph >= lo_ - OVERLAP_ATR * a]
                r0 = max([k - ARM_LOOKBACK] + [s + 1 for s in prev])
                r = np.arange(max(r0, 0), k)
                away = r[closeN[r] >= hi_ + AWAY_ATR * A[r]] if len(r) else r
                if len(away):
                    pick = (zi, int(away[-1]), prev)
                    break
            if pick is None:
                continue
            zi, away_q, prev = pick
            lo_, hi_ = zN[zi]
            prior = sum(1 for (pl, ph, s, sc) in hist if pl <= hi_ + OVERLAP_ATR * a and ph >= lo_ - OVERLAP_ATR * a
                        and scode[k] - sc <= 30)
            hist.append((lo_, hi_, k, scode[k]))
            w = int(win_end[k])
            # ---------------- label
            back, far_once, label, res_q = False, False, "chop", None
            for j in range(k, w + 1):
                if closeN[j] < lo_:
                    if j > k and closeN[j - 1] < lo_:
                        label, res_q = "accepted", j
                        break
                    far_once = True
                if closeN[j] > hi_:
                    back = True
                if back and not far_once and highN[j] >= hi_ + REJECT_ATR * a:
                    label, res_q = "rejected", j
                    break
            stop_q = res_q if label == "accepted" else w      # trigger search ends at acceptance
            # ---------------- interaction phase
            seg = np.arange(k, w + 1)
            out_close = seg[(closeN[seg] > hi_) | (closeN[seg] < lo_)]
            first_out = int(out_close[0]) if len(out_close) else w + 1
            back_close = seg[closeN[seg] > hi_]
            phase_end = min(int(back_close[0]) if len(back_close) else w, res_q if res_q is not None else w)
            ph = np.arange(k, phase_end + 1)
            extN = lowN[ph].min()
            rngs = H[ph] - L[ph]
            cloc = np.where(rngs > 0, (closeN[ph] - lowN[ph]) / np.where(rngs > 0, rngs, 1), .5)
            # ---------------- context and approach at the close of bar k
            bar = cx.iloc[k]
            p5 = int(np.searchsorted(x5["end"], t[k], "right")) - 1
            prot = (C[k] - bar.lo1h) / a if d > 0 else (bar.hi1h - C[k]) / a
            refs = REF[(REF.born <= k - 1) & (REF.die > scode[k - 1])]
            inside = refs[(refs.price >= z[zi, 0] - 1e-9) & (refs.price <= z[zi, 1] + 1e-9)]
            src = sorted(set(inside.kind))
            for lv in ("PDH", "PDL", "PWH", "PWL"):
                v = cx[lv].iat[k - 1]
                if np.isfinite(v) and z[zi, 0] - 1e-9 <= v <= z[zi, 1] + 1e-9:
                    src.append(lv)
            ages = scode[k] - scode[inside.born.to_numpy()] if len(inside) else np.array([])
            row = {"symbol": sym, "side": "long" if d > 0 else "short", "d": d, "k": k, "t": int(t[k]),
                   "timestamp_et": pd.Timestamp(int(t[k]), tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M"),
                   "session": str(pd.Timestamp(cx.session.iat[k]).date()), "year": pd.Timestamp(cx.session.iat[k]).year,
                   "area_lo": float(z[zi, 0]), "area_hi": float(z[zi, 1]), "area_width_atr": float((z[zi, 1] - z[zi, 0]) / a),
                   "area_strength": float(z[zi, 2]), "area_sources": "+".join(src),
                   "area_kinds": "+".join(kk for kk, v in BIT.items() if int(z[zi, 3]) & v),
                   "area_age_oldest_sessions": float(ages.max()) if len(ages) else np.nan,
                   "area_age_newest_sessions": float(ages.min()) if len(ages) else np.nan,
                   "n_areas_entered": int(cand.sum()), "atr": float(a),
                   "ctx_4h": bar.st4h, "ctx_1h": bar.st1h, "ctx_1h_ema": bar.ema1h, "ctx_router": G.condition(cx, k),
                   "ctx_1h_with_side": bar.st1h == ("bullish" if d > 0 else "bearish"),
                   "ctx_1h_against_side": bar.st1h == ("bearish" if d > 0 else "bullish"),
                   "ctx_4h_with_side": bar.st4h == ("bullish" if d > 0 else "bearish"),
                   "ctx_4h_against_side": bar.st4h == ("bearish" if d > 0 else "bullish"),
                   "dist_protected_1h_swing_atr": float(prot) if np.isfinite(prot) else np.nan,
                   "ema15_alignment": ema_state(cx.e5.iat[k], cx.e9.iat[k], cx.e20.iat[k], d),
                   "ema15_e20_slope_atr_per_bar": float(d * (cx.e20.iat[k] - cx.e20.iat[k - 4]) / (4 * a)),
                   "ema5m_alignment": ema_state(x5["e5"][p5], x5["e9"][p5], x5["e20"][p5], d) if p5 >= 0 else "warmup",
                   "approach_speed_atr_per_bar": float((closeN[k - 4] - closeN[k]) / (4 * a)),
                   "bars_since_away": int(k - away_q), "prior_touches_30s": int(prior),
                   "depth_into_area_atr": float((hi_ - max(extN, lo_)) / a),
                   "depth_beyond_area_atr": float(max(0.0, lo_ - extN) / a),
                   "close_loc_entry_bar": float(cloc[0]), "close_loc_phase_mean": float(cloc.mean()),
                   "bars_closing_inside": int(first_out - k), "phase_bars": int(len(ph)),
                   "label": label, "label_bar_offset": (res_q - k) if res_q is not None else np.nan}
            # ---------------- triggers
            for name in TRIGGERS:
                tr = trigger(name, k, stop_q, d, closeN, highN, lowN, t, pivN, f5, l5, h5, c5, piv5)
                pre = f"{name[:2]}_"
                if tr is None:
                    row[pre + "fired"] = False
                    continue
                t_ns, px_N, ext_N, ext_t, q15 = tr
                row.update(measure(pre, d, a, t_ns, px_N, ext_N, ext_t, q15, k, lowN, highN, extF, X, m, hi_))
            rows.append(row)
    return rows


def trigger(name, k, stop_q, d, closeN, highN, lowN, t, pivN, f5, l5, h5, c5, piv5):
    """Returns (trigger time ns, normalised price, running extreme, extreme time, last completed 15m bar)."""
    if name.startswith("T0"):
        return int(t[k]), closeN[k], lowN[k], int(t[k]), k
    if name.startswith("T1"):
        ext, ext_q = np.inf, k
        for j in range(k, stop_q + 1):
            if lowN[j] < ext:
                ext, ext_q = lowN[j], j
            if closeN[j] > highN[j - 1]:
                return int(t[j]), closeN[j], ext, int(t[ext_q]), j
        return None
    if name.startswith("T3"):
        ext, ext_q = np.inf, k
        for j in range(k, stop_q + 1):
            if lowN[j] < ext:
                ext, ext_q = lowN[j], j
            p = np.searchsorted(pivN, ext_q, "left")
            if p and pivN[p - 1] + 2 <= j and closeN[j] > highN[pivN[p - 1]]:
                return int(t[j]), closeN[j], ext, int(t[ext_q]), j
        return None
    # T2: 5m bars ending after the start of 15m bar k and no later than the end of stop_q
    end = f5["end"]
    b0 = int(np.searchsorted(end, t[k] - 15 * MIN, "right"))
    b1 = int(np.searchsorted(end, t[stop_q], "right")) - 1
    ext, ext_b = np.inf, b0
    for b in range(b0, b1 + 1):
        if l5[b] < ext:
            ext, ext_b = l5[b], b
        p = np.searchsorted(piv5, ext_b, "left")
        if p and piv5[p - 1] + 2 <= b and c5[b] > h5[piv5[p - 1]]:
            q15 = int(np.searchsorted(t, end[b], "right")) - 1
            return int(end[b]), c5[b], ext, int(end[ext_b]), q15
    return None


def measure(pre, d, a, t_ns, px_N, ext_N, ext_t, q15, k, lowN, highN, extF, X, m, hi_N):
    out = {pre + "fired": True, pre + "time_et": pd.Timestamp(t_ns, tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M"),
           pre + "t": t_ns, pre + "price": float(px_N * d),
           pre + "minutes_from_touch": (t_ns - int(X["cx"].t.iat[k])) / MIN,
           pre + "minutes_from_extreme": (t_ns - ext_t) / MIN,
           pre + "dist_from_extreme_atr": float((px_N - ext_N) / a),
           pre + "dist_above_near_edge_atr": float((px_N - hi_N) / a), pre + "extreme": float(ext_N * d)}
    # nearest confirmed 15m same-side swing at or beyond the trigger price, known by q15
    known = extF[extF + 2 <= q15]
    sw = lowN[known]
    sw = sw[sw <= px_N]
    out[pre + "dist_nearest_15m_swing_atr"] = float((px_N - sw[np.argmax(sw)]) / a) if len(sw) else np.nan
    z = X["zones"][q15]
    if len(z):
        zN = z[:, :2] if d > 0 else -z[:, [1, 0]]
        opp = zN[(z[:, 2] >= 2) & (zN[:, 0] > px_N), 0]
        out[pre + "dist_next_opposing_area_atr"] = float((opp.min() - px_N) / a) if len(opp) else np.nan
    # ------- AFTER (analysis only): excursions from the trigger price
    mt = m["t"]
    e = int(np.searchsorted(mt, t_ns, "left"))
    if e >= len(mt):
        return out
    sid = m["sid"][e]
    hiN, loN = (m["high"], m["low"]) if d > 0 else (-m["low"], -m["high"])
    for tag, lim in (("same_session", sid), ("2_sessions", sid + 1)):
        stop = int(np.searchsorted(m["sid"], lim, "right"))
        fav, adv = hiN[e:stop] - px_N, px_N - loN[e:stop]
        if not len(fav):
            continue
        out[pre + f"after_mfe_{tag}_atr"] = float(fav.max() / a)
        out[pre + f"after_mae_{tag}_atr"] = float(adv.max() / a)
        out[pre + f"after_min_to_mfe_{tag}"] = float((mt[e + int(fav.argmax())] - t_ns) / MIN)
        out[pre + f"after_min_to_mae_{tag}"] = float((mt[e + int(adv.argmax())] - t_ns) / MIN)
        if tag == "2_sessions":
            f1 = np.flatnonzero(fav >= 1.0 * a)
            a1 = np.flatnonzero(adv >= 1.0 * a)
            inv = np.flatnonzero(loN[e:stop] < ext_N)            # beyond the interaction extreme
            first = lambda v: int(v[0]) if len(v) else np.inf
            mins = lambda v: float((mt[e + int(v[0])] - t_ns) / MIN) if len(v) else np.nan
            out[pre + "after_min_to_fav_1atr"] = mins(f1)
            out[pre + "after_min_to_adv_1atr"] = mins(a1)
            out[pre + "after_adverse_1atr_first"] = bool(first(a1) < first(f1)) if (len(a1) or len(f1)) else False
            out[pre + "after_extreme_broken_before_fav_1atr"] = bool(first(inv) < first(f1)) if (len(inv) or len(f1)) else False
            out[pre + "after_reached_fav_1atr"] = bool(len(f1))
            # favourable excursion achieved before the extreme is broken (in ATR)
            cut = first(inv)
            fv = fav[:cut] if np.isfinite(cut) else fav
            out[pre + "after_mfe_before_extreme_break_atr"] = float(fv.max() / a) if len(fv) else 0.0
    return out
