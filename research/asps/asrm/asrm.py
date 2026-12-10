"""ASRM: Adaptive Structural Rejection Model (area-first, context-gated local structural rejection).

One recognition pathway. Bullish side is tradable; the bearish mirror is recognised and logged only.
Lifecycle at completed 15m bars (every value used at bar q is known at its close):
  1. significant area     zones of strength >= 2 known at the previous close (Z[k-1]) that contain a
                          confirmed support reference alive at k-1 (1H swing low, 4H swing low, PDL, PWL)
  2. interaction          bar k whose low enters the area's upper edge after an arming close >= 1 ATR above it;
                          the area is frozen at k and the opportunity id is instrument|side|t[k]
  3. local rejection      the interaction's lowest low (min L[k..q]) is a confirmed 15m 2-bar fractal low
                          (extreme i >= k, confirmed at i + 2 <= q)
  4. structural recovery  first completed 15m close above the local lower high: the last confirmed 15m
                          fractal high whose extreme lies in [i - 26, i - 1] (the pivot high of the decline)
  5. context              4H/1H context at the decision bar (trend / range / transition, exclusions)
  6. readiness and plan   eligible session, decision window, final 60 minutes; local stop, target hierarchy,
                          minimum-risk floor, maximum risk, cost share, 0.5R room, capped entry
Execution reuses h1_range_fade.h1.replay_generic and h1.exit_same_session (corrected contract, no EMA exit).
"""
import numpy as np
import pandas as pd

import model as F
from strategy import engine as G, pa
import h1

MIN = F.MIN
ARM_ATR = 1.0            # an arming close must be >= 1 ATR beyond the area's near edge ...
ARM_BARS = 26            # ... within the 26 completed bars before the interaction starts
BREAK_ATR = 0.25         # a close beyond the far edge by > 0.25 ATR ends the interaction (area accepted through)
OVERLAP_ATR = 0.25       # areas closer than this are the same area for re-arming
MAX_BARS = 26            # an interaction lasts at most 26 bars after its start bar
LH_BARS = 26             # the lower high must lie within 26 bars before the local low
PROTECT_ATR = 0.25       # trend: local low >= protected 1H swing low - 0.25 ATR
RANGE_FRAC = 1 / 3       # range: area within the lower third of the confirmed 1H swing range
TRANSITION_STRENGTH = 3  # transition: area strength >= 3
CAP_R = 0.25             # cap = close + 0.25 * rho
MIN_TARGET_R = 0.5
MAX_COST_SHARE = 0.10
LAST_ENTRY_MIN = 60
BIT = {"swing_1h": 1, "swing_4h": 2, "PD": 4, "PW": 8}


# ------------------------------------------------------------------ references (support for d=+1)
def references(R, X):
    """Swing references with their bar of birth and session of death (same rules as the zone inventory)."""
    cx = X["cx"]
    t = cx.t.to_numpy()
    scode = X["scode"]
    out = {}
    for d, typ in ((1, -1), (-1, 1)):
        px, born, die, lab = [], [], [], []
        for role, key, tag in (("major", "swing_1h", "1h"), ("context", "swing_4h", "4h")):
            r = X["raw"][role]
            r = r[r.type == typ]
            bj = np.searchsorted(t, r["c"].to_numpy(), "left")
            ok = bj < len(t)
            px.append(r.price.to_numpy(float)[ok])
            born.append(bj[ok])
            die.append(scode[bj[ok]] + R["areas"]["sources"][key]["live_sessions"])
            lab += [f"{tag}_{'low' if typ < 0 else 'high'}@{int(e)}" for e in r.e.to_numpy()[ok]]
        out[d] = (np.concatenate(px), np.concatenate(born), np.concatenate(die), np.array(lab, dtype=object))
    return out


def refs_at(X, REF, j, d):
    px, born, die, lab = REF[d]
    alive = (born <= j) & (die > X["scode"][j])
    cx = X["cx"]
    pr = list(px[alive])
    lb = list(lab[alive])
    for k in (("PDL", "PWL") if d > 0 else ("PDH", "PWH")):
        v = cx[k].iat[j]
        if np.isfinite(v):
            pr.append(float(v))
            lb.append(k)
    return np.array(pr, float), lb


# ------------------------------------------------------------------ context (decision bar j)
def context(cx, j, area, extreme, a, d=1):
    """Returns (label, reason, info). reason None means the context is eligible for side d."""
    bar = cx.iloc[j]
    state = G.condition(cx, j)
    bull, bear = ("bullish", "bearish") if d > 0 else ("bearish", "bullish")
    lo, hi = (bar.lo1h, bar.hi1h)
    near = lo if d > 0 else hi          # protected swing / defended boundary on side d
    info = {"market_state": state, "st1h": bar.st1h, "al1h": int(bar.al1h), "ema1h": bar.ema1h, "st4h": bar.st4h,
            "lo1h": lo, "hi1h": hi, "lo4h": bar.lo4h, "hi4h": bar.hi4h,
            "mid1h": (lo + hi) / 2 if np.isfinite(lo) and np.isfinite(hi) else np.nan}
    if state == "trend" and bar.st1h == bear:
        return "excluded", "opposing 1H trend", info
    if bar.st1h == bear and bar.st4h == bear:
        return "excluded", "1H and 4H structure both opposing", info
    if (h1.strongly_bearish_4h(bar) if d > 0 else h1.strongly_bullish_4h(bar)):
        return "excluded", "4H strongly opposing", info
    if state == "trend":                # with-trend pullback (st1h == bull here)
        if not np.isfinite(near):
            return "trend", "no protected 1H swing", info
        if d * (extreme - near) < -PROTECT_ATR * a:
            return "trend", "protected 1H swing broken", info
        return "trend", None, info
    if state == "range":
        if not (np.isfinite(lo) and np.isfinite(hi) and hi > lo):
            return "range", "no confirmed 1H range", info
        third = (hi - lo) * RANGE_FRAC
        if d > 0:
            ok = area[0] <= lo + third and area[1] >= lo - PROTECT_ATR * a
        else:
            ok = area[1] >= hi - third and area[0] <= hi + PROTECT_ATR * a
        return "range", None if ok else "area not at the defended range boundary", info
    if area[2] < TRANSITION_STRENGTH:
        return "transition", "transition area strength < 3", info
    return "transition", None, info


# ------------------------------------------------------------------ recognition (single causal pass)
def recognize(R, X, m, mask, sym, d=1, REF=None):
    """Returns the list of interactions on side d with their full lifecycle (outcome-blind)."""
    cx, Z = X["cx"], X["zones"]
    REF = REF or references(R, X)
    t = cx.t.to_numpy()
    s = d                                   # work in side-normalised prices: support below, lows = s*L
    O, H, L, C, A = (cx[k].to_numpy(float) for k in ("O", "H", "L", "C", "A"))
    lowN, highN, closeN = (L, H, C) if s > 0 else (-H, -L, -C)
    ext_idx = X["frac"][-s][0]              # fractal extremes on side d (lows for d=+1)
    piv_idx = np.sort(X["frac"][s][0])      # opposite pivots (highs for d=+1)
    is_ext = np.zeros(len(t), bool)
    is_ext[ext_idx] = True
    last = cx["last"].to_numpy(bool)
    ss = R["areas"]["significant_strength"]
    sessions = cx.session.to_numpy()
    out, act, history = [], None, []        # history: (area_lo_N, area_hi_N, end bar) of ended interactions
    for q in range(1, len(t)):
        a = A[q]
        if not np.isfinite(a):
            continue
        ended_now = False
        if act is not None:
            e = act
            zlo, zhi = e["_zN"]
            if lowN[q] < e["_extN"]:
                e["_extN"], e["_i"] = lowN[q], q
            if closeN[q] < zlo - BREAK_ATR * a:
                e.update(end_q=q, end="area broken")
            else:
                i = e["_i"]
                low_ok = is_ext[i] and i + 2 <= q
                if low_ok and e.get("_low_i") != i:          # a (new) local low becomes confirmed at q
                    e["low_confirm_q"], e["_low_i"] = q, i
                    e["n_local_lows"] = e.get("n_local_lows", 0) + 1
                h = None
                if low_ok:
                    k0 = np.searchsorted(piv_idx, i - LH_BARS, "left")
                    k1 = np.searchsorted(piv_idx, i, "left")
                    if k1 > k0:
                        h = int(piv_idx[k1 - 1])
                if low_ok and h is not None and closeN[q] > highN[h]:
                    e.update(end_q=q, end="recovery", decision_q=q, local_i=i, lh_i=h)
                elif q - e["start_q"] >= MAX_BARS:
                    e.update(end_q=q, end="expired (26 bars)", _no_lh=low_ok and h is None)
                elif last[q]:
                    e.update(end_q=q, end="session end", _no_lh=low_ok and h is None)
            if e["end"] is not None:
                history.append((zlo, zhi, q))
                act, ended_now = None, True
        if act is not None or ended_now:
            continue
        # ---- new interaction from areas known at the previous close
        ap = A[q - 1]
        z = Z[q - 1]
        if not np.isfinite(ap) or not len(z):
            continue
        zN = z[:, :2] if s > 0 else -z[:, [1, 0]]          # (near-far ordered so that zN[:,0] <= zN[:,1])
        cand = (z[:, 2] >= ss) & (zN[:, 1] < closeN[q - 1]) & (lowN[q] <= zN[:, 1])
        if not cand.any():
            continue
        rp, rl = refs_at(X, REF, q - 1, s)
        rpN = rp if s > 0 else -rp
        best = None
        for k in np.flatnonzero(cand)[np.argsort(-zN[cand, 1], kind="stable")]:
            lo_, hi_ = zN[k]
            inside = (rpN >= lo_ - 1e-9) & (rpN <= hi_ + 1e-9)
            if not inside.any():
                continue
            prev = [end for (pl, ph, end) in history if pl <= hi_ + OVERLAP_ATR * ap and ph >= lo_ - OVERLAP_ATR * ap]
            start = max([q - ARM_BARS] + [end + 1 for end in prev])
            r = np.arange(max(start, 0), q)
            armed = r[closeN[r] >= hi_ + ARM_ATR * A[r]] if len(r) else r
            if not len(armed):
                continue
            best = (k, inside, int(armed[-1]))
            break
        if best is None:
            continue
        k, inside, arm_q = best
        lo_, hi_ = zN[k]
        act = {"instrument": sym, "d": d, "side": "bullish" if d > 0 else "bearish",
               "id": f"{sym}|{'B' if d > 0 else 'S'}|{int(t[q])}", "start_q": q, "start_t": int(t[q]),
               "session": sessions[q], "arm_q": arm_q,
               "area_lo": float(z[k, 0]), "area_hi": float(z[k, 1]), "area_strength": float(z[k, 2]),
               "area_bits": int(z[k, 3]), "area_refs": ";".join(np.array(rl, dtype=object)[inside]),
               "area_atr": float(ap), "eligible_start": bool(mask[q]), "end_q": None, "end": None,
               "_zN": (lo_, hi_), "_extN": lowN[q], "_i": q}
        out.append(act)
        if closeN[q] < lo_ - BREAK_ATR * a:              # accepted through on the start bar itself
            act.update(end_q=q, end="area broken")
            history.append((lo_, hi_, q))
            act = None
        elif last[q]:
            act.update(end_q=q, end="session end", _no_lh=False)
            history.append((lo_, hi_, q))
            act = None
    if act is not None:
        act.update(end="open at data end")
    for e in out:
        e["extreme"] = float(e.pop("_extN")) * s
        e["extreme_i"] = e.pop("_i")
        e.pop("_zN")
        e.pop("_low_i", None)
    return out


# ------------------------------------------------------------------ decision record, readiness, plan
def ema_order(e5, e9, e20):
    if not np.isfinite([e5, e9, e20]).all():
        return "warmup"
    return "bullish" if e5 > e9 > e20 else "bearish" if e5 < e9 < e20 else "mixed"


def decision(R, X, m, mask, e, contract):
    """Completes a recovered interaction with context, readiness, diagnostics and (bullish) plan."""
    cx = X["cx"]
    j, i, h, k, d = e["decision_q"], e["local_i"], e["lh_i"], e["start_q"], e["d"]
    A_ = cx.A.to_numpy(float)
    a = A_[j]
    H, L, C, O = (cx[c].to_numpy(float) for c in ("H", "L", "C", "O"))
    ext = L[i] if d > 0 else H[i]
    lh = H[h] if d > 0 else L[h]
    tj = int(cx.t.iat[j])
    label, why_ctx, info = context(cx, j, (e["area_lo"], e["area_hi"], e["area_strength"]), ext, a, d)
    et = pd.Timestamp(tj, tz="UTC").tz_convert("America/New_York")
    tod = et.hour * 60 + et.minute
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    h1_, m1 = map(int, R["session"]["decision_window"][1].split(":"))
    late = h1.late(m, cx.session.iat[j], tj)
    if not mask[j]:
        ready = "ineligible session"
    elif bool(cx["last"].iat[j]) or not h0 * 60 + m0 <= tod <= h1_ * 60 + m1 or late:
        ready = "outside decision window or final 60 minutes"
    else:
        ready = None
    x5 = X["x5"]
    p5 = int(np.searchsorted(x5["end"], tj, "right")) - 1
    rng_i = H[i] - L[i]
    wick = ((min(O[i], C[i]) - L[i]) if d > 0 else (H[i] - max(O[i], C[i]))) / rng_i if rng_i > 0 else 0.0
    al = cx.al15.to_numpy()[k:j + 1]
    e.update(context=label, context_reason=why_ctx, **info, readiness=ready, late=bool(late),
             t=tj, decision_t=tj, session=cx.session.iat[j], trigger_close=float(C[j]), atr=float(a),
             local_extreme=float(ext), local_t=int(cx.t.iat[i]), lower_high=float(lh), lh_t=int(cx.t.iat[h]),
             lh_conf_q=h + 2, low_conf_q=i + 2,
             bars_start_to_low=i - k, bars_low_to_decision=j - i, bars_start_to_decision=j - k,
             bars_lh_to_low=i - h, minutes_low_to_decision=(tj - int(cx.t.iat[i])) / MIN,
             displacement_atr=float(d * (C[j] - ext) / a), close_beyond_lh_atr=float(d * (C[j] - lh) / a),
             lh_height_atr=float(d * (lh - ext) / a),
             close_vs_area_atr=float((C[j] - e["area_hi"]) / a if d > 0 else (e["area_lo"] - C[j]) / a),
             extreme_vs_area_far_atr=float((ext - e["area_lo"]) / a if d > 0 else (e["area_hi"] - ext) / a),
             ema15=ema_order(cx.e5.iat[j], cx.e9.iat[j], cx.e20.iat[j]),
             ema15_at_start=ema_order(cx.e5.iat[k], cx.e9.iat[k], cx.e20.iat[k]),
             ema5m=ema_order(x5["e5"][p5], x5["e9"][p5], x5["e20"][p5]) if p5 >= 0 else "warmup",
             al15_start=int(cx.al15.iat[k]), al15_decision=int(cx.al15.iat[j]),
             al15_changes=int((np.diff(al) != 0).sum()) if len(al) > 1 else 0,
             **{f"decision_{kk}": v for kk, v in pa.candle(cx, j, d).items()},
             low_bar_rejection_wick=float(wick),
             low_bar_close_loc=float(((C[i] - L[i]) / rng_i if d > 0 else (H[i] - C[i]) / rng_i) if rng_i > 0 else .5))
    if d < 0:
        e["qualification"] = "bearish mirror: recognition only"
    elif why_ctx:
        e["qualification"] = "context: " + why_ctx
    elif ready:
        e["qualification"] = "readiness: " + ready
    else:
        p, why = plan(R, X, {**e, "jd": j}, contract)
        e["plan_reason"] = why
        if p:
            e.update(**{f"plan_{kk}": v for kk, v in p.items()})
        e["qualification"] = "plan: " + why if why else "qualified"
    e["qualified"] = e["qualification"] == "qualified"
    return e


def plan(R, X, r, contract):
    """Bullish plan from decision-bar inputs only. Never widens the natural stop."""
    A, close = r["atr"], r["trigger_close"]
    j = r["jd"]
    anchor = close + contract.entry_limit_tolerance_per_share
    stop = r["local_extreme"] - R["risk"]["stop_buffer_atr"] * A
    rho = anchor - stop
    if close - stop < max(R["risk"]["stop_floor_atr"] * A, R["risk"]["stop_floor_usd"]):
        return None, "stop under minimum-risk floor"
    if rho > R["risk"]["stop_cap_atr"]["swing"] * A:
        return None, "planned risk exceeds 2.5 ATR"
    if contract.stress_round_trip_per_share / rho >= MAX_COST_SHARE:
        return None, "stressed cost >= 10% of planned risk"
    z = X["zones"][j]
    cands = []
    opp = z[(z[:, 2] >= R["areas"]["significant_strength"]) & (z[:, 1] > close) & (z[:, 0] > r["area_hi"])]
    if len(opp):
        cands.append((float(opp[:, 0].min()), "opposing area"))
    bar = X["cx"].iloc[j]
    for k_ in ("hi1h", "hi4h", "PDH", "PWH"):
        v = float(bar[k_])
        if np.isfinite(v) and v > close:
            cands.append((v, k_))
    if r["context"] == "range" and np.isfinite(r["mid1h"]) and r["mid1h"] > close:
        cands.append((float(r["mid1h"]), "range midpoint"))
    if not cands:
        return None, "no opposing target"
    target, source = min(cands, key=lambda c: c[0])
    dist = target - anchor
    if dist <= 0:
        return None, "no positive target distance"
    if dist < MIN_TARGET_R * rho:
        return None, "target under 0.5R"
    return {"limit": close + CAP_R * rho, "stop": stop, "risk": rho, "target": target, "anchor": close,
            "anchor_limit": anchor, "target_dist": dist, "target_R": dist / rho, "target_source": source}, None


def run_recognition(R, P, contract):
    """All interactions (both sides) with decisions completed; sorted by start time."""
    rows = []
    for sym, (X, m, _, mask) in P.items():
        REF = references(R, X)
        for d in (1, -1):
            for e in recognize(R, X, m, mask, sym, d, REF):
                if e.get("end") == "recovery":
                    decision(R, X, m, mask, e, contract)
                rows.append(e)
    rows.sort(key=lambda e: (e["start_t"], e["instrument"], -e["d"]))
    return rows


# ------------------------------------------------------------------ execution (frozen engine)
_CACHE = {}


def intents(R, R3, P, corrected, log):
    key = id(P)
    if key not in _CACHE:
        _CACHE.clear()
        _CACHE[key] = run_recognition(R, P, _CONTRACT[0])
    rows = []
    for e in _CACHE[key]:
        if e["d"] < 0 or e.get("end") != "recovery":
            continue
        if e["context_reason"] or e["readiness"]:
            log.append({**{k: v for k, v in e.items() if not k.startswith("plan_")}, "opp": e["id"],
                        "state": "asrm_not_ready", "reason": e["qualification"]})
            continue
        rows.append({**{k: v for k, v in e.items() if not k.startswith("plan_")}, "opp": e["id"],
                     "fam": "ASRM", "T": e["lower_high"], "I": e["local_extreme"], "arm_atr": e["atr"],
                     "jd": e["decision_q"], "last_bar": False})
    rows.sort(key=lambda r: (r["t"], r["instrument"], r["opp"]))
    return rows


_CONTRACT = [None]


def replay_asrm(R, R3, P, contract, portfolio=True):
    _CONTRACT[0] = contract
    return h1.replay_generic(R, R3, P, contract, portfolio, intents, plan, h1.exit_same_session)
