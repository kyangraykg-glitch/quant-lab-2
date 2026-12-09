"""Entry and position-management rules declared in continuation_rules.yaml."""
import numpy as np

from strategy import engine_v2 as V

MINUTE = 60 * 10**9


def confirmed_pivot(X, direction, after, known_by):
    pivots, confirmations, prices = X["frac"][direction]
    eligible = np.flatnonzero((pivots > after) & (confirmations <= known_by))
    if len(eligible):
        i = eligible[-1]
        return pivots[i], confirmations[i], prices[i]
    return None


def entry_rows(X, opportunity, changes):
    cx = X["cx"]
    d = opportunity["d"]
    adverse = cx["L" if d > 0 else "H"].to_numpy() * d
    close = cx["C"].to_numpy() * d
    atr = cx["A"].to_numpy()
    episode_start = None
    deep = False
    for j, T, I, note in opportunity["rows"]:
        q = j + 1
        if q >= len(cx):
            break
        depth = None
        block = None
        # These variations receive the same inherited opportunities and expiry.
        if opportunity["fam"] == "A" and note == "retest":
            if episode_start is None:
                episode_start = j
            extreme_bar = episode_start + np.argmin(adverse[episode_start:q + 1])
            extreme = adverse[extreme_bar]
            boundary = opportunity["level"] * d
            depth = max(0.0, (boundary - extreme) / atr[q])
            deep |= depth > 0.50
            if "C1" in changes and depth > 0.50:
                block = "active penetration > 0.50 ATR"
            if "C2" in changes and deep:
                # The decision bar cannot establish a pivot that its own close breaks.
                reclaims = np.flatnonzero(close[extreme_bar:j + 1] > boundary)
                if not len(reclaims):
                    yield j, T, I, note, depth, "await boundary reclaim"
                    continue
                reclaim = extreme_bar + reclaims[0]
                high = confirmed_pivot(X, d, reclaim, j)
                low = confirmed_pivot(X, -d, high[1], j) if high else None
                if not low or low[2] * d < boundary or low[2] * d <= extreme:
                    yield j, T, I, note, depth, "await confirmed recovery swings"
                    continue
                T = high[2]
                if close[j] > T * d:
                    block = "await fresh recovery cross"
        if opportunity["fam"] == "B" and "E1" in changes:
            start = opportunity["leg_i"] + 1
            extreme_bar = start + np.argmin(adverse[start:q + 1])
            pivot = confirmed_pivot(X, d, extreme_bar, j)
            if not pivot:
                yield j, T, I, note, depth, "await confirmed continuation swing"
                continue
            T = pivot[2]
            if close[j] > T * d:
                block = "await fresh continuation cross"
        yield j, T, I, note, depth, block


def protect(R, X, minutes, ent, d, I, kind, cost_multiplier, original):
    """Walk minute opens and ranges, then observe completed bars for the next open."""
    t = minutes["t"]
    cx = X["cx"]
    e = ent["e"]
    end = int(minutes["flat"][minutes["sid"][e] +
                              (R["session"]["swing_sessions"] - 1 if ent["mode"] == "swing" else 0)])
    t15 = cx["t"].to_numpy()
    je = np.searchsorted(t15, t[e], "right")
    kmax = np.searchsorted(t15, t[end], "right") - 1
    det, _, _ = V._deterioration(X, minutes, je, kmax, d)
    end_eff = min(end, det) if det is not None else end
    fill, risk, stop = ent["fill"], ent["risk"], ent["stop"]
    target = fill + d * min(ent["target_R"], 1.0) * risk
    progress = False
    progress_time = None
    events = []
    pivots, confirmations, prices = X["frac"][-d]
    available = (pivots >= je) & (confirmations <= kmax)
    ci = confirmations[available]
    candidates = list(zip(t15[ci], prices[available], cx["A"].to_numpy()[ci]))
    cursor = 0
    structural_stop = stop
    why = "time"
    for k in range(e, end_eff + 1):
        op = minutes["open"][k]
        if k > e and (op - stop) * d <= 0:
            px, why = op, "stop_gap"
            break
        if k == end_eff:
            px = op
            why = "deterioration" if end_eff < end else "time"
            break
        favorable = minutes["high" if d > 0 else "low"][k]
        adverse = minutes["low" if d > 0 else "high"][k]
        if k > e and (op - target) * d >= 0:
            px, why = op, "early_gap"
            break
        if (adverse - stop) * d <= 0:
            px, why = stop, "stop"
            break
        if (favorable - target) * d >= 0:
            px, why = target, "early"
            break
        close_time = t[k] + MINUTE
        if not progress and (favorable - fill) * d >= 0.50 * risk:
            progress = True
            progress_time = int(close_time)
        while kind == "D2" and cursor < len(candidates) and candidates[cursor][0] <= t[k + 1]:
            confirmation, pivot, atr = candidates[cursor]
            cursor += 1
            proposed = pivot - d * R["risk"]["stop_buffer_atr"] * atr
            if (pivot - I) * d > 0 and (proposed - structural_stop) * d > 0:
                structural_stop = proposed
                swing_known = int(confirmation)
        revised = (fill + d * 2 * cost_multiplier * R["costs"]["per_share_side"]
                   if kind == "D1" else structural_stop)
        if progress and (revised - stop) * d > 0:
            known = max(progress_time, swing_known) if kind == "D2" else progress_time
            events.append({"known_ns": known, "active_ns": int(t[k + 1]),
                           "previous_stop": stop, "revised_stop": revised,
                           "progress_ns": progress_time, "original_risk": risk})
            stop = revised
    hi = np.r_[minutes["high"][e:k], px, fill].max()
    lo = np.r_[minutes["low"][e:k], px, fill].min()
    jx = np.searchsorted(t15, t[k], "right") - 1
    return {**original, "exit": px, "xi": k, "exit_t": int(t[k]), "why": why,
            "R": d * (px - fill) / risk, "mfe_R": (hi - fill if d > 0 else fill - lo) / risk,
            "mae_R": (fill - lo if d > 0 else hi - fill) / risk,
            "exit_st15": cx["st15"].iat[jx], "exit_al15": int(cx["al15"].iat[jx]),
            "management_events": events, "progress_ns": progress_time}
