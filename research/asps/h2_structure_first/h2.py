"""H2 structure-first range recognition (bullish range fade; bearish mirror recognition-only).

Order of recognition, at each completed 15m bar q (all inputs known at its close):
 1. structure: the latest four confirmed, alternated 1H swings (S2 detector; confirmation time c <= bar end)
 2. range establishment from those swings (equal highs, equal lows, width, maturity, not a trend correction)
 3. boundary bands, significance and range invalidation
 4. boundary interaction (a probe into a band after price had moved away from it)
 5. rejection and recovery (a completed 15m bar closing back out of the band with a directional body)
 6. readiness (eligible session, decision window, final-60-minute rule) and the plan
    (structural stop, target room, cost share) for the bullish side only.
No family-C opportunity or inherited arm is used. Nothing is classified after the fact.
"""
import numpy as np
import pandas as pd

import model as F

MIN = F.MIN
EQ_FRAC = 0.25          # two highs (lows) are "equal" when within 25% of the box width
MIN_WIDTH_ATR = 3.0     # box width >= 3 ATR15, so the midpoint is >= 1.5 ATR from either boundary
MATURITY_BARS = 26      # first to last swing extreme spans >= 26 15m bars (one full RTH session)
BAND_ATR = 0.25         # band tolerance beyond the tested swings (existing touch / merge tolerance)
BREAK_ATR = 0.25        # acceptance outside: a 15m close beyond the outer boundary by > 0.25 ATR
MAX_AGE_SESSIONS = 30   # live life of 1H swing areas
REJECT_BARS = 8         # rejection must come within 8 bars (2 hours) of the interaction start
RESET_FRAC = 0.25       # a new interaction needs a prior close >= 25% of the width away from the boundary
ALLOW = 0.25            # H1 frozen allowance: cancel if open + 0.02 > close + 0.25 * planned target distance
MIN_TARGET_R = 0.5
MAX_COST_SHARE = 0.10
LAST_ENTRY_MIN = 60


def classify(sw, cx, q, A):
    """Structure label of the latest four alternated swings sw = [(type, price, e_ns, c_ns), ...] (old->new)."""
    highs = [s[1] for s in sw if s[0] == 1]
    lows = [s[1] for s in sw if s[0] == -1]
    U, Lb = max(highs), min(lows)
    W = U - Lb
    dH = highs[-1] - highs[0]
    dL = lows[-1] - lows[0]
    tol = EQ_FRAC * W
    eqH, eqL = abs(dH) <= tol, abs(dL) <= tol
    if not (eqH and eqL):
        if dH > tol and dL > tol:
            return "trend_up", U, Lb, W
        if dH < -tol and dL < -tol:
            return "trend_down", U, Lb, W
        return "transition", U, Lb, W
    bar = cx.iloc[q]
    if (bar.st4h == "bullish" and bar.al1h == 1) or (bar.st4h == "bearish" and bar.al1h == -1):
        return "correction_in_trend", U, Lb, W
    if W < MIN_WIDTH_ATR * A:
        return "range_too_narrow", U, Lb, W
    t = cx.t.to_numpy()
    span = np.searchsorted(t, sw[-1][2], "left") - np.searchsorted(t, sw[0][2], "left")
    if span < MATURITY_BARS:
        return "range_immature", U, Lb, W
    return "range", U, Lb, W


def plan(R, Z, r, contract):
    """Bullish plan from decision-bar inputs (H1 economics; structural stop beyond the lower boundary)."""
    A, close = r["atr"], r["trigger_close"]
    anchor = close + contract.entry_limit_tolerance_per_share
    stop = min(r["range_lo"], r["probe"]) - R["risk"]["stop_buffer_atr"] * A
    rho = anchor - stop
    if close - stop < max(R["risk"]["stop_floor_atr"] * A, R["risk"]["stop_floor_usd"]):
        return None, "stop under existing floor"
    if rho > R["risk"]["stop_cap_atr"]["swing"] * A:
        return None, "limit risk exceeds swing cap"
    if contract.stress_round_trip_per_share / rho >= MAX_COST_SHARE:
        return None, "stressed cost >= 10% of planned risk"
    opp = Z[(Z[:, 2] >= R["areas"]["significant_strength"]) & (Z[:, 1] > close) & (Z[:, 0] > r["band_hi"])]
    zone_t = float(opp[:, 0].min()) if len(opp) else np.inf
    target = min(zone_t, r["mid"])
    dist = target - anchor
    if dist < MIN_TARGET_R * rho:
        return None, "target under 0.5R"
    return {"limit": close + ALLOW * dist, "stop": stop, "risk": rho, "target": target, "anchor": close,
            "anchor_limit": anchor, "target_dist": dist, "target_R": dist / rho,
            "target_source": "zone" if zone_t < r["mid"] else "midpoint"}, None


def recognize(R, X, m, mask, sym, contract):
    """Single causal pass. Returns (structure labels at each swing confirmation, ranges, interactions)."""
    cx, Z = X["cx"], X["zones"]
    t = cx.t.to_numpy()
    O, H, L, C, A = (cx[k].to_numpy(float) for k in ("O", "H", "L", "C", "A"))
    sessions = pd.DatetimeIndex(cx.session)
    su = pd.Index(m["su"])
    mj = X["raw"]["major"].sort_values("c", kind="stable")
    typ, px, ext, conf = (mj[k].to_numpy() for k in ("type", "price", "e", "c"))
    ss = R["areas"]["significant_strength"]
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    h1_, m1 = map(int, R["session"]["decision_window"][1].split(":"))
    alt, p = [], 0
    labels, ranges, inter = [], [], []
    rng, last_inval = None, -1
    for q in range(len(t)):
        changed = False
        while p < len(conf) and conf[p] <= t[q]:
            if alt and typ[alt[-1]] == typ[p]:
                if (px[p] > px[alt[-1]]) if typ[p] == 1 else (px[p] < px[alt[-1]]):
                    alt[-1] = p
                    changed = True
            else:
                alt.append(p)
                changed = True
            p += 1
        a = A[q]
        if not np.isfinite(a):
            continue
        # --- maintain the active range
        if rng is not None:
            why = None
            if changed and not (rng["lo"] - BAND_ATR * rng["atr"] <= px[alt[-1]] <= rng["hi"] + BAND_ATR * rng["atr"]):
                why = "new swing beyond boundary"
            elif C[q] < rng["lo"] - BREAK_ATR * a or C[q] > rng["hi"] + BREAK_ATR * a:
                why = "close beyond boundary"
            elif su.get_loc(sessions[q]) - su.get_loc(sessions[rng["q"]]) >= MAX_AGE_SESSIONS:
                why = "expired (30 sessions)"
            if why:
                for side in (1, -1):
                    e = rng["ep"][side]
                    if e is not None:
                        e.update(end_q=q, end="range invalidated")
                        rng["ep"][side] = None
                rng.update(end_q=q, end_t=int(t[q]), end=why)
                ranges.append(rng)
                rng, last_inval = None, int(t[q])
        # --- structure label and establishment (only when the swing set changes)
        if changed and len(alt) >= 4:
            sw = [(int(typ[i]), float(px[i]), int(ext[i]), int(conf[i])) for i in alt[-4:]]
            label, U, Lb, W = classify(sw, cx, q, a)
            labels.append({"instrument": sym, "q": q, "t": int(t[q]), "label": label, "width_atr": W / a})
            if (rng is None and label == "range" and max(s[3] for s in sw) > last_inval and Lb < C[q] < U):
                lows = sorted(s[1] for s in sw if s[0] == -1)
                highs = sorted(s[1] for s in sw if s[0] == 1)
                band = {1: (Lb - BAND_ATR * a, lows[-1] + BAND_ATR * a), -1: (highs[0] - BAND_ATR * a, U + BAND_ATR * a)}
                z = Z[q]
                sig = {d: bool(((z[:, 2] >= ss) & (z[:, 0] <= band[d][1]) & (z[:, 1] >= band[d][0])).any()) for d in (1, -1)}
                rid = f"{sym}|R:{q}:{Lb:.2f}-{U:.2f}"
                rng = {"instrument": sym, "id": rid, "q": q, "t": int(t[q]), "session": sessions[q], "lo": Lb, "hi": U, "width": W,
                       "atr": a, "mid": (Lb + U) / 2, "band": band, "significant": sig, "swings": sw,
                       "ready": {1: C[q] >= Lb + RESET_FRAC * W, -1: C[q] <= U - RESET_FRAC * W},
                       "ep": {1: None, -1: None}, "n": {1: 0, -1: 0}, "end_q": None, "end_t": None, "end": None,
                       "eligible_session": bool(mask[q])}
                continue  # interactions start on the next bar
        if rng is None:
            continue
        # --- boundary interaction, rejection and recovery
        for d in (1, -1):
            lo_b, hi_b = rng["band"][d]
            e = rng["ep"][d]
            if e is None:
                if not rng["ready"][d] and ((C[q] >= rng["lo"] + RESET_FRAC * rng["width"]) if d > 0 else (C[q] <= rng["hi"] - RESET_FRAC * rng["width"])):
                    rng["ready"][d] = True
                    continue
                if rng["ready"][d] and ((L[q] <= hi_b) if d > 0 else (H[q] >= lo_b)):
                    rng["n"][d] += 1
                    e = {"instrument": sym, "range_id": rng["id"], "side": "lower" if d > 0 else "upper", "d": d,
                         "id": f"{rng['id']}|{'L' if d > 0 else 'U'}{rng['n'][d]}", "start_q": q, "start_t": int(t[q]),
                         "probe": L[q] if d > 0 else H[q], "end_q": None, "end": None, "eligible": bool(mask[q])}
                    rng["ep"][d] = e
                    rng["ready"][d] = False
                    inter.append(e)
                else:
                    continue
            e["probe"] = min(e["probe"], L[q]) if d > 0 else max(e["probe"], H[q])
            span = H[q] - L[q]
            loc = (C[q] - L[q]) / span if span > 0 else 0.5
            recovered = (C[q] > hi_b) if d > 0 else (C[q] < lo_b)
            directional = (C[q] > O[q] and loc > 0.5) if d > 0 else (C[q] < O[q] and loc < 0.5)
            if recovered and directional:
                e.update(end_q=q, end="rejection", reject_q=q, reject_t=int(t[q]), close=C[q], atr=a)
                rng["ep"][d] = None
                readiness(R, X, m, mask, rng, e, q, contract, (h0 * 60 + m0, h1_ * 60 + m1))
            elif q - e["start_q"] >= REJECT_BARS:
                e.update(end_q=q, end="expired without rejection")
                rng["ep"][d] = None
    if rng is not None:
        rng.update(end="open at data end")
        ranges.append(rng)
    return labels, ranges, inter


def readiness(R, X, m, mask, rng, e, q, contract, window):
    cx = X["cx"]
    t = int(cx.t.iat[q])
    et = pd.Timestamp(t, tz="UTC").tz_convert("America/New_York")
    tod = et.hour * 60 + et.minute
    sid = int(pd.Index(m["su"]).get_loc(pd.Timestamp(cx.session.iat[q])))
    late = t + MIN > int(m["t"][m["flat"][sid]]) - LAST_ENTRY_MIN * MIN
    d = e["d"]
    if not mask[q]:
        why = "ineligible session"
    elif not rng["significant"][d]:
        why = "boundary not significant"
    elif bool(cx["last"].iat[q]) or not window[0] <= tod <= window[1] or late:
        why = "outside decision window or final 60 minutes"
    elif d < 0:
        why = "bearish mirror: recognition only"
    else:
        why = None
    e.update(range_lo=rng["lo"], range_hi=rng["hi"], mid=rng["mid"], width=rng["width"],
             band_lo=rng["band"][d][0], band_hi=rng["band"][d][1], session=cx.session.iat[q],
             trigger_close=e["close"], readiness=why)
    if why is None:
        p, reason = plan(R, X["zones"][q], e, contract)
        e["plan_reason"] = reason
        if p:
            e.update(**{f"plan_{k}": v for k, v in p.items()})
    e["qualified"] = why is None and e.get("plan_reason") is None
