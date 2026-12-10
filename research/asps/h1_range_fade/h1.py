"""H1: bullish structural range fade, the range pathway of the existing market-state router.

Every value is read at a completed 15m bar (decision bar q) or earlier. Reused, unmodified:
  strategy.engine.condition       market-state router (trend / range / transition)
  engine_v2 fam_cd (family C)     zone-rejection arm, trigger level T, invalidation, expiry
  engine_v2 _trigger("15m")       completed-15m trigger (close beyond T, EMA5>EMA9, <=0.5 ATR beyond T)
  context hi1h/lo1h, st4h/hi4h/lo4h   confirmed S2 1H/4H swings and structure
  zones (strength >= 2)           significant areas
  model.terminal / arrival / Contract   corrected execution contract
replay_generic is the frozen model.replay with three injection points (intents, plan, exit);
test_h1.py proves that with the frozen functions injected it reproduces the corrected control exactly.
"""
from collections import defaultdict

import numpy as np
import pandas as pd

import model as F
from strategy import engine as G, engine_v2 as V

MIN = F.MIN
BUFFER_ATR = 0.25          # zone touch tolerance / zone merge tolerance (existing constants)
ALLOW = 0.25               # entry allowance as a fraction of the planned target distance
MIN_TARGET_R = 0.5
MAX_COST_SHARE = 0.10
LAST_ENTRY_MIN = 60        # no new entries in the final 60 minutes before the session exit


# ------------------------------------------------------------------ generic replay (frozen logic)
def replay_generic(R, R3, P, contract, portfolio, intents_fn, plan_fn, exit_fn):
    """model.replay with injected intents, plan(R,X,r,contract) and exit. Order states, rearm,
    opportunity identity, duplicate window, arbitration, capacity and fills are unchanged."""
    events = []
    intents = intents_fn(R, R3, P, True, events)
    fills = []
    used = defaultdict(list)
    entered = set()
    active = {}
    repeated = {}
    duplicate_window = R["entry"]["duplicate_minutes"] * MIN
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    h1, m1 = map(int, R["session"]["decision_window"][1].split(":"))
    for r in intents:
        sym, t = r["instrument"], r["t"]
        key = (sym, r["opp"])
        active = {s: end for s, end in active.items() if end > t}
        X, m, _, _ = P[sym]
        row = {**r, "corrected_terminal": True, "portfolio_limit": portfolio}
        et = pd.Timestamp(t, tz="UTC").tz_convert("America/New_York")
        tod = et.hour * 60 + et.minute
        if key in entered:
            row["state"] = "opportunity_already_filled"
        elif not h0 * 60 + m0 <= tod <= h1 * 60 + m1 or r["last_bar"]:
            row["state"] = "signal_outside_decision_window"
        elif any(abs(r["T"] - T) <= R["entry"]["rearm_change_atr"] * r["arm_atr"]
                 and abs(r["I"] - I) <= R["entry"]["rearm_change_atr"] * r["arm_atr"] for T, I in used[key]):
            row["state"] = "stale_arm_no_material_rearm"
        else:
            plan, reason = plan_fn(R, X, r, contract)
            if reason:
                row["state"] = "qualification_rejected"
                row["reason"] = reason
                used[key].append((r["T"], r["I"]))
            elif t - repeated.get(sym, -duplicate_window) < duplicate_window:
                row["state"] = "submission_duplicate"
            elif portfolio and (sym in active or len(active) >= R["portfolio"]["max_total"]):
                row["state"] = "submission_capacity_blocked"
            else:
                repeated[sym] = t
                used[key].append((r["T"], r["I"]))
                due, e, raw, reason = F.unsettled_submission(r, m, plan, contract)
                row.update(plan, submitted_ns=t + 1, arrival_ns=due, arrival_open=raw,
                           state="order_canceled" if reason else "order_filled", reason=reason)
                if e is not None:
                    fill = min(plan["limit"], raw + contract.entry_slippage_per_share)
                    xi, exit_price, why = exit_fn(R, X, m, e, fill, plan, contract)
                    exit_t = int(m["t"][xi])
                    active[sym] = exit_t
                    entered.add(key)
                    risk_at_fill = fill - plan["stop"]
                    zones = X["zones"][r["jd"]]
                    significant = (zones[:, 2] >= R["areas"]["significant_strength"])
                    intervening = significant & (zones[:, 0] > fill) & (zones[:, 0] < plan["target"])
                    actual_room_reason = "significant zone before locked target" if intervening.any() else None
                    row.update(fill_ns=int(m["t"][e]), fill=fill, exit_ns=exit_t,
                               actual_risk=risk_at_fill, actual_room_exception=actual_room_reason,
                               actual_risk_below_1atr=risk_at_fill <= r["atr"])
                    fills.append({**r, **plan, "d": 1, "mode": "swing", "e": e, "xi": xi, "fill": fill,
                                  "fill_ns": int(m["t"][e]), "exit_t": exit_t, "exit": exit_price,
                                  "R": (exit_price - fill) / plan["risk"], "extra_cost": 0.,
                                  "why": why, "actual_risk": risk_at_fill,
                                  "actual_risk_below_1atr": risk_at_fill <= r["atr"],
                                  "actual_room_exception": actual_room_reason})
        events.append(row)
    ledger = pd.DataFrame(events)
    for col in ("submitted_ns", "arrival_ns", "fill_ns", "exit_ns"):
        if col in ledger:
            ledger[col] = pd.array([event.get(col) for event in events], dtype="Int64")
    return pd.DataFrame(fills), ledger


def frozen_plan(R, X, r, contract):
    return F.price_plan(R, X["zones"][r["jd"]], r["trigger_close"], r["atr"], r["I"], contract)


# ------------------------------------------------------------------ H1 context (decision bar q)
def strongly_bearish_4h(bar):
    """4H structure bearish (last two 4H pivots LH+LL) and the close in the lower half of the
    latest confirmed 4H swing range; if that range is unavailable, bearish structure alone."""
    if bar.st4h != "bearish":
        return False
    if np.isfinite(bar.hi4h) and np.isfinite(bar.lo4h) and bar.hi4h > bar.lo4h:
        return bool(bar.C < (bar.hi4h + bar.lo4h) / 2)
    return True


def strongly_bullish_4h(bar):
    if bar.st4h != "bullish":
        return False
    if np.isfinite(bar.hi4h) and np.isfinite(bar.lo4h) and bar.hi4h > bar.lo4h:
        return bool(bar.C > (bar.hi4h + bar.lo4h) / 2)
    return True


def context(cx, q, zone, atr, d=1):
    """Returns (dict, reason). reason None means the decision bar qualifies as a range fade location."""
    bar = cx.iloc[q]
    state = G.condition(cx, q)
    lo, hi = bar.lo1h, bar.hi1h
    info = {"market_state": state, "st1h": bar.st1h, "al1h": int(bar.al1h), "ema1h": bar.ema1h, "st4h": bar.st4h,
            "range_lo": lo, "range_hi": hi, "mid": (lo + hi) / 2 if np.isfinite(lo) and np.isfinite(hi) else np.nan,
            "zone_lo": zone[0], "zone_hi": zone[1]}
    if state != "range":
        return info, f"market state {state}"
    if (strongly_bearish_4h(bar) if d > 0 else strongly_bullish_4h(bar)):
        return info, "4h strongly " + ("bearish" if d > 0 else "bullish")
    if not (np.isfinite(lo) and np.isfinite(hi) and hi > lo):
        return info, "no active 1h range"
    boundary = lo if d > 0 else hi
    if not (zone[0] - BUFFER_ATR * atr <= boundary <= zone[1] + BUFFER_ATR * atr):
        return info, "zone not at range boundary (interior)"
    if not (lo < bar.C < hi):
        return info, "close not inside range"
    return info, None


def late(m, session, t):
    sid = int(pd.Index(m["su"]).get_loc(pd.Timestamp(session)))
    flat_t = int(m["t"][m["flat"][sid]])
    return t + MIN > flat_t - LAST_ENTRY_MIN * MIN


def h1_signals(R, P, d=1, log=None):
    """All completed-15m family-C rejection triggers with their H1 context verdict."""
    rows = []
    for sym, (X, m, opps, mask) in P.items():
        cx = X["cx"]
        for o in opps:
            if o["fam"] != "C" or o["d"] != d or not mask[o["j0"]]:
                continue
            for j, T, I, note in o["rows"]:
                q = j + 1
                if q >= len(cx) or not mask[q] or not mask[j]:
                    continue
                if F.terminal(o, q, True):
                    break
                trig, _ = V._trigger(R, X, j, T, d, "15m")
                if trig is None:
                    continue
                info, why = context(cx, q, o["zone"], trig[2], d)
                t = trig[0]
                rows.append({"instrument": sym, "opp": o["id"], "fam": "H1", "setup_note": "range_fade" if d > 0 else "range_fade_bearish",
                             "j": j, "jd": q, "T": T, "I": I, "t": t, "session": cx.session.iat[q],
                             "trigger_close": trig[1], "atr": trig[2], "arm_atr": cx.A.iat[j],
                             "late": late(m, cx.session.iat[q], t), "last_bar": bool(cx["last"].iat[q]),
                             "context_reason": why, "zone_strength": o["strength"], **info})
    rows.sort(key=lambda r: (r["t"], r["instrument"], r["opp"]))
    return rows


def intents(R, R3, P, corrected, log):
    rows = []
    for r in h1_signals(R, P, 1):
        if r["context_reason"]:
            log.append({**r, "state": "h1_context_rejected", "reason": r["context_reason"]})
            continue
        # The final-60-minute rule is applied through the existing decision-window state.
        rows.append({**r, "last_bar": r["last_bar"] or r["late"]})
    return rows


# ------------------------------------------------------------------ H1 plan and exit
def plan(R, X, r, contract):
    A, close = r["atr"], r["trigger_close"]
    anchor = close + contract.entry_limit_tolerance_per_share
    stop = r["zone_lo"] - R["risk"]["stop_buffer_atr"] * A
    rho = anchor - stop
    if close - stop < max(R["risk"]["stop_floor_atr"] * A, R["risk"]["stop_floor_usd"]):
        return None, "stop under existing floor"
    if rho > R["risk"]["stop_cap_atr"]["swing"] * A:
        return None, "limit risk exceeds swing cap"
    if contract.stress_round_trip_per_share / rho >= MAX_COST_SHARE:
        return None, "stressed cost >= 10% of planned risk"
    z = X["zones"][r["jd"]]
    opp = z[(z[:, 2] >= R["areas"]["significant_strength"]) & (z[:, 1] > close) & (z[:, 0] > r["zone_hi"])]
    zone_t = float(opp[:, 0].min()) if len(opp) else np.inf
    target = min(zone_t, r["mid"])
    dist = target - anchor
    if dist < MIN_TARGET_R * rho:
        return None, "target under 0.5R"
    return {"limit": close + ALLOW * dist, "stop": stop, "risk": rho, "target": target, "anchor": close,
            "anchor_limit": anchor, "target_dist": dist, "target_R": dist / rho,
            "target_source": "zone" if zone_t < r["mid"] else "midpoint"}, None


def exit_same_session(R, X, m, e, fill, plan, contract):
    """Frozen evaluate_exit bracket without the EMA exit; horizon is the calendar-aware flat bar
    of the entry session (5 minutes before that session's close)."""
    stop, target = plan["stop"], plan["target"]
    end = int(m["flat"][m["sid"][e]])
    if end <= e or end >= len(m["t"]):
        raise ValueError("No observable liquidation bar in the entry session")
    if fill <= stop:
        k = e + 1
        return k, float(m["open"][k]) - contract.market_exit_slippage_per_share, "fill_beyond_stop_unwind"
    through = target + contract.target_trade_through_per_share
    for k in range(e, end + 1):
        op = float(m["open"][k])
        if k > e and op <= stop:
            return k, op - contract.market_exit_slippage_per_share, "stop_gap"
        if k > e and op >= through:
            return k, target, "target_gap_capped"
        if k == end:
            return k, op - contract.market_exit_slippage_per_share, "session_exit"
        if m["low"][k] <= stop:
            return k, stop - contract.market_exit_slippage_per_share, "stop"
        if k > e and m["high"][k] >= through:
            return k, target, "target"
    raise AssertionError("Unreachable")


def replay_h1(R, R3, P, contract, portfolio=True):
    return replay_generic(R, R3, P, contract, portfolio, intents, plan, exit_same_session)
