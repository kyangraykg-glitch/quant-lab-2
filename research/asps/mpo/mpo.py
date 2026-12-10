"""MPO frozen initial strategy test: enter on the completed 15m interaction candle (no structure-shift wait),
structural invalidation at the candle's adverse extreme, three frozen exit policies on identical entries.

At the close of interaction bar k (all inputs known then; shared intelligence reused unchanged):
  interaction  identical to playbook_review/detect.py (and continuation_a): bar k reaches the near edge of the
               nearest armed significant zone (strength >= 2) of Z[k-1] lying beyond close[k-1]; eligible session
  geometry     close[k] beyond the area's near edge (side-normalised close - near edge > 0);
               stop = bar k's adverse extreme - 0.05 ATR[k]; planned risk = close - stop > $0.40
               (equivalently stressed cost 0.04 < 10% of planned risk);
               T = near edge of the nearest significant zone of Z[k] beyond the close (the next opposing area);
               room: T - close >= planned risk (>= 1R)
  readiness    established session rules (rules_v2 decision window 09:45-15:30 ET; not the session's last bar)
  plan         anchor = close + 0.02; rho = anchor - stop (planned R unit, fixed at decision);
               +1R = anchor + rho; runner = near edge of the nearest significant zone of Z[k] strictly beyond
               +1R, else anchor + 2 rho;
               cap = min(close + 0.25 rho, close + 0.25 (T - anchor), (T + stop) / 2)  -> a fill at or below the cap
               keeps >= 1R of realised room to T; floor: a fill with fill - stop <= $0.40 is cancelled (keeps the
               stressed cost below 10% of realised risk). Both limits are fixed at decision.
  execution    1-minute latency; one arrival minute; cancel if open + 0.02 > cap or below the floor; fill open + 0.02
  exits        every leg: original stop, stop-first within a minute, adverse stop gaps at the open - 0.02,
               targets on trade-through (+0.01) filled at the target, target gaps capped at the target, flat at the
               calendar-aware flat bar of the entry session (same-session liquidation); no breakeven, no trailing
    A  full position: stop / T
    B  50%: stop / +1R; 50%: stop / runner
    C  full position: stop / T, plus a pressure exit: the first completed 15m bar j > k of the entry session that
       closes beyond the previous bar's adverse extreme and in the adverse half of its own range; market exit at
       the open of the minute t[j] + 1 min (open - 0.02) unless the stop or target was hit first; gap rules apply
       at that minute.
  R            on rho; stressed net = R - 0.04 / rho; each policy as two half legs (A and C: identical halves)
Shorts: identical code on negated prices.
"""
import numpy as np
import pandas as pd

import model as F
import strategy_a as SA
from strategy import engine as G

MIN = F.MIN
AWAY_ATR, OVERLAP_ATR, ARM_LOOKBACK = SA.AWAY_ATR, SA.OVERLAP_ATR, SA.ARM_LOOKBACK
STOP_BUFFER_ATR, MIN_RISK_USD, CAP_FRAC = 0.05, 0.40, 0.25
POLICIES = ("A", "B", "C")


def recognize(R, D, sym, contract):
    """Every interaction on both sides with T0 geometry, readiness and plan. Causal (inputs at the close of k)."""
    X, mask = D["X"], D["mask"]
    cx = X["cx"]
    n = len(cx)
    t = cx.t.to_numpy()
    H, L, C, A = (cx[k].to_numpy(float) for k in ("H", "L", "C", "A"))
    last = cx["last"].to_numpy(bool)
    ss = R["areas"]["significant_strength"]
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    h1, m1 = map(int, R["session"]["decision_window"][1].split(":"))
    out = []
    for d in (1, -1):
        lowN, highN, closeN = (L, H, C) if d > 0 else (-H, -L, -C)
        hist = []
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
            pick = None
            for zi in np.flatnonzero(cand)[np.argsort(-zN[cand, 1], kind="stable")]:
                lo_, hi_ = zN[zi]
                prev = [s for (pl, ph, s) in hist if pl <= hi_ + OVERLAP_ATR * a and ph >= lo_ - OVERLAP_ATR * a]
                r0 = max([k - ARM_LOOKBACK] + [s + 1 for s in prev])
                r = np.arange(max(r0, 0), k)
                if len(r) and (closeN[r] >= hi_ + AWAY_ATR * A[r]).any():
                    pick = zi
                    break
            if pick is None:
                continue
            zi = pick
            lo_, hi_ = zN[zi]
            hist.append((lo_, hi_, k))
            side = "long" if d > 0 else "short"
            close, ext = float(closeN[k]), float(lowN[k])
            rng_ = highN[k] - lowN[k]
            e = {"instrument": sym, "d": d, "side": side, "id": f"{sym}|{side}|{int(t[k])}", "k": k, "decision_q": k,
                 "t": int(t[k]), "session": cx.session.iat[k], "year": pd.Timestamp(cx.session.iat[k]).year,
                 "area_lo": float(z[zi, 0]), "area_hi": float(z[zi, 1]), "area_strength": float(z[zi, 2]),
                 "nearN": float(hi_), "closeN": close, "extremeN": ext, "atr": float(a),
                 "close_loc": float((closeN[k] - lowN[k]) / rng_) if rng_ > 0 else .5,
                 "approach_speed_atr_per_bar": float((closeN[k - 4] - closeN[k]) / (4 * a)),
                 "ctx_router": G.condition(cx, k), "ctx_1h": cx.st1h.iat[k], "ctx_4h": cx.st4h.iat[k]}
            out.append(e)
            stop = ext - STOP_BUFFER_ATR * a
            risk0 = close - stop
            zk = X["zones"][k]
            T = None
            if len(zk):
                zkN = zk[:, :2] if d > 0 else -zk[:, [1, 0]]
                opp = zkN[(zk[:, 2] >= ss) & (zkN[:, 0] > close), 0]
                T = float(opp.min()) if len(opp) else None
            e.update(stopN=stop, risk0=risk0, above_near_atr=(close - hi_) / a,
                     TN=T, room0=(T - close) if T is not None else np.nan)
            if not close - hi_ > 0:
                e["stage"] = "geometry: close not beyond near edge"
            elif not risk0 > MIN_RISK_USD:
                e["stage"] = "geometry: planned risk <= $0.40 (stressed cost >= 10%)"
            elif T is None:
                e["stage"] = "geometry: no opposing significant area"
            elif not T - close >= risk0:
                e["stage"] = "geometry: room to opposing area < 1R"
            else:
                e["geometry_pass"] = True
                et = pd.Timestamp(int(t[k]), tz="UTC").tz_convert("America/New_York")
                minute = et.hour * 60 + et.minute
                if last[k] or not h0 * 60 + m0 <= minute <= h1 * 60 + m1:
                    e["stage"] = "readiness: outside decision window"
                    continue
                e.update(plan(R, X, e, contract))
                e["stage"] = "qualified"
    return out


def plan(R, X, e, contract):
    d, k, close, stop, T = e["d"], e["k"], e["closeN"], e["stopN"], e["TN"]
    anchor = close + contract.entry_limit_tolerance_per_share
    rho = anchor - stop
    p1 = anchor + rho
    z = X["zones"][k]
    zN = z[:, :2] if d > 0 else -z[:, [1, 0]]
    beyond = zN[(z[:, 2] >= R["areas"]["significant_strength"]) & (zN[:, 0] > p1), 0]
    runner, runner_src = (float(beyond.min()), "area") if len(beyond) else (anchor + 2 * rho, "+2R")
    cap = min(close + CAP_FRAC * rho, close + CAP_FRAC * (T - anchor), (T + stop) / 2)
    return {"anchorN": anchor, "rho": rho, "p1N": p1, "runnerN": runner, "runner_src": runner_src, "capN": cap,
            "floorN": stop + MIN_RISK_USD, "T_R": (T - anchor) / rho, "runner_R": (runner - anchor) / rho}


def pressure_bars(X, d):
    """Bar j closes beyond the previous bar's adverse extreme and in the adverse half of its own range."""
    cx = X["cx"]
    H, L, C = (cx[k].to_numpy(float) for k in ("H", "L", "C"))
    lowN, highN, closeN = (L, H, C) if d > 0 else (-H, -L, -C)
    det = np.zeros(len(cx), bool)
    det[1:] = (closeN[1:] < lowN[:-1]) & (closeN[1:] < (highN[1:] + lowN[1:]) / 2)
    return det


def same_session_end(m, e):
    end = int(m["flat"][int(m["sid"][e])])
    return end if e < end < len(m["t"]) else None


def execute(m, X, det, r, contract):
    """Shared entry, then the three policies on the same fill. Side-normalised minutes."""
    due = r["t"] + contract.entry_latency_minutes * MIN
    e, raw, why = F.arrival(m, due, r["session"], r["capN"], contract.entry_slippage_per_share)
    if why:
        return None, why, raw
    fill = raw + contract.entry_slippage_per_share
    if fill <= r["floorN"] + 1e-12:
        return None, "fill_below_cost_floor", raw
    end = same_session_end(m, e)
    if end is None:
        return None, "no_same_session_horizon", raw
    stop, T = r["stopN"], r["TN"]
    # pressure exit minute: first deterioration bar after k in the entry session, exit at its close + latency
    cx_t, scode = X["cx"].t.to_numpy(), X["scode"]
    endC, pbar = end, None
    j = r["k"] + 1
    while j < len(cx_t) and scode[j] == scode[r["k"]]:
        if det[j]:
            q = int(np.searchsorted(m["t"], cx_t[j] + contract.entry_latency_minutes * MIN, "left"))
            if q < end:
                endC, pbar = q, j
            break
        j += 1
    xA, pA, wA = SA.leg_exit(m, e, end, fill, stop, T, contract)
    xB1, pB1, wB1 = SA.leg_exit(m, e, end, fill, stop, r["p1N"], contract)
    xB2, pB2, wB2 = SA.leg_exit(m, e, end, fill, stop, r["runnerN"], contract)
    xC, pC, wC = SA.leg_exit(m, e, endC, fill, stop, T, contract)
    if wC == "horizon_exit" and endC < end:
        wC = "pressure_exit"
    hi, lo = m["high"][e:end + 1], m["low"][e:end + 1]
    rho = r["rho"]
    out = {"e": e, "fillN": fill, "fill_ns": int(m["t"][e]), "end": end, "pressure_bar": pbar, "pressure_minute": endC if pbar is not None else None,
           "realized_risk": fill - stop, "realized_reward": T - fill, "price_sacrifice_usd": fill - r["closeN"],
           "mfe_session_R": float((hi.max() - fill) / rho), "mae_session_R": float((fill - lo.min()) / rho)}
    for pol, legs in (("A", ((xA, pA, wA), (xA, pA, wA))), ("B", ((xB1, pB1, wB1), (xB2, pB2, wB2))),
                      ("C", ((xC, pC, wC), (xC, pC, wC)))):
        (x1, p1, w1), (x2, p2, w2) = legs
        R1, R2 = (p1 - fill) / rho, (p2 - fill) / rho
        out[pol] = {"x1": x1, "x2": x2, "exit1N": p1, "exit2N": p2, "why1": w1, "why2": w2, "R1": R1, "R2": R2,
                    "R": .5 * R1 + .5 * R2, "exit_t": int(m["t"][max(x1, x2)])}
    return out, None, raw


def run_all(R, D_all, decisions, contract):
    """Execute every qualified decision once (fills do not depend on portfolio state)."""
    mins = {(s, d): SA.normalised_minutes(D_all[s]["m"], d) for s in D_all for d in (1, -1)}
    dets = {(s, d): pressure_bars(D_all[s]["X"], d) for s in D_all for d in (1, -1)}
    res = {}
    for r in decisions:
        if r.get("stage") == "qualified":
            key = (r["instrument"], r["d"])
            res[r["id"]] = execute(mins[key], D_all[r["instrument"]]["X"], dets[key], r, contract)
    return res


def book(R, decisions, executed, policy, portfolio):
    """Setup book (portfolio=False: every qualified setup, identity per interaction) or the chronological
    portfolio for one policy: 15-minute duplicate window per symbol, one position per symbol, max total 2."""
    rows = sorted([r for r in decisions if r.get("stage") == "qualified"], key=lambda r: (r["t"], r["instrument"], -r["d"]))
    dup = R["entry"]["duplicate_minutes"] * MIN if portfolio else 0
    active, last_sub, events, fills, seen = {}, {}, [], [], set()
    for r in rows:
        sym, t = r["instrument"], r["t"]
        active = {s: x for s, x in active.items() if x > t}
        ev = {k: r[k] for k in ("id", "instrument", "side", "t")}
        if r["id"] in seen:
            ev["state"] = "duplicate_opportunity"
        elif portfolio and t - last_sub.get(sym, -10**30) < dup:
            ev["state"] = "submission_duplicate"
        elif portfolio and (sym in active or len(active) >= R["portfolio"]["max_total"]):
            ev["state"] = "submission_capacity_blocked"
        else:
            seen.add(r["id"])
            last_sub[sym] = t
            x, why, raw = executed[r["id"]]
            ev["arrival_openN"] = raw
            if x is None:
                ev["state"] = "order_canceled_above_cap" if why == "opening_price_outside_limit" else why
            else:
                ev["state"] = "order_filled"
                p = x[policy]
                active[sym] = p["exit_t"]
                base = {k: v for k, v in x.items() if k not in POLICIES}
                fills.append({**r, **base, **p, "policy": policy})
        events.append(ev)
    tr = pd.DataFrame(fills)
    if len(tr):
        tr["risk"] = tr.rho
        tr["extra_cost"] = 0.0
        tr["target_R"] = tr.T_R
    return tr, pd.DataFrame(events)
