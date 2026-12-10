"""Strategy A: directional continuation. A with-trend pullback into a significant area, joined on the
15m structure shift, with a structural stop, TP1 (50%) at the next opposing area and a structural runner.

Shared intelligence (one representation, reused unchanged): the engine context X (15m bars, 1H/4H
structure, router, zones, 15m fractals, EMAs) and the playbook-review interaction definition.

At each completed 15m bar (all inputs known at its close):
  interaction  bar k reaches the near edge of a significant zone (strength >= 2) of Z[k-1] lying beyond the
               previous close, after a close >= 0.5 ATR beyond that edge since the latest earlier interaction
               on an overlapping area (0.25 ATR) and within 78 bars; the nearest such area; one per bar and side
               (identical to playbook_review/detect.py); eligible session at k
  context      at k: router trend with 1H structure in the side's direction (long: st1h bullish, al1h +1)
  trigger      T3: the first 15m close beyond the latest confirmed 15m fractal pivot (against the side) whose
               extreme precedes the running interaction extreme; searched from k until two consecutive closes
               beyond the area's far edge (acceptance) or the end of the following session
  readiness    decision bar in an eligible session, not the session's last bar, 09:45-15:30 ET
  plan         anchor close + 0.02; stop = running extreme - 0.05 ATR (natural, never widened);
               reject if close - stop < max(0.4 ATR, $0.20) or 0.04 / rho >= 0.10;
               TP1 = near edge of the nearest significant zone beyond the close (required, > anchor);
               runner = nearest structural level beyond the TP1 zone's far edge (significant zone near edge,
               1H/4H swing, previous day/week extreme on the side's target side); none -> runner has no target;
               cap = close + min(0.25 rho, 0.25 (TP1 - anchor))
  execution    1-minute latency; cancel if arrival open + 0.02 > cap, else fill open + 0.02; two equal legs:
               leg 1 stop/TP1, leg 2 stop/runner; both flat at the calendar-aware flat bar of the session after
               the entry session; stop-first, adverse stop gaps at the open - 0.02, conservative target fills
               (trade-through 0.01, filled at the target), target gaps capped at the target; no breakeven,
               no trailing; R = 0.5 R1 + 0.5 R2 on rho; stressed cost 0.04 per share per round trip.
Shorts are evaluated on side-normalised (negated) prices with the identical code path.
"""
from collections import defaultdict

import numpy as np
import pandas as pd

import model as F
from strategy import engine as G

MIN = F.MIN
AWAY_ATR, OVERLAP_ATR, ARM_LOOKBACK = 0.5, 0.25, 78
CAP_FRAC = 0.25
MAX_COST_SHARE = 0.10


def normalised_minutes(m, d):
    if d > 0:
        return m
    return {**m, "open": -m["open"], "high": -m["low"], "low": -m["high"], "close": -m["close"]}


def recognize(R, D, sym, contract):
    """Every interaction on both sides with context, T3 decision, readiness and plan. Causal."""
    X, m, mask = D["X"], D["m"], D["mask"]
    cx = X["cx"]
    n = len(cx)
    t = cx.t.to_numpy()
    O, H, L, C, A = (cx[k].to_numpy(float) for k in ("O", "H", "L", "C", "A"))
    scode = X["scode"]
    win_end = np.searchsorted(scode, scode + 2, "left") - 1
    last = cx["last"].to_numpy(bool)
    ss = R["areas"]["significant_strength"]
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    h1, m1 = map(int, R["session"]["decision_window"][1].split(":"))
    out = []
    for d in (1, -1):
        lowN, highN, closeN = (L, H, C) if d > 0 else (-H, -L, -C)
        pivN = np.sort(X["frac"][d][0])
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
            bar = cx.iloc[k]
            router = G.condition(cx, k)
            with_trend = router == "trend" and bar.st1h == ("bullish" if d > 0 else "bearish")
            e = {"instrument": sym, "d": d, "side": "long" if d > 0 else "short", "id": f"{sym}|{'long' if d > 0 else 'short'}|{int(t[k])}",
                 "k": k, "start_t": int(t[k]), "area_lo": float(z[zi, 0]), "area_hi": float(z[zi, 1]),
                 "area_strength": float(z[zi, 2]), "ctx_router": router, "ctx_1h": bar.st1h, "ctx_4h": bar.st4h,
                 "with_trend": bool(with_trend), "year": pd.Timestamp(cx.session.iat[k]).year}
            out.append(e)
            # T3 search until acceptance or the end of the following session
            w = int(win_end[k])
            ext, ext_q, j_dec = np.inf, k, None
            for j in range(k, w + 1):
                if j > k and closeN[j] < lo_ and closeN[j - 1] < lo_:
                    e["accepted_q"] = j
                    break
                if lowN[j] < ext:
                    ext, ext_q = lowN[j], j
                p = np.searchsorted(pivN, ext_q, "left")
                if p and pivN[p - 1] + 2 <= j and closeN[j] > highN[pivN[p - 1]]:
                    j_dec, h = j, int(pivN[p - 1])
                    break
            if j_dec is None:
                e["stage"] = "no trigger"
                continue
            j = j_dec
            e.update(decision_q=j, t=int(t[j]), session=cx.session.iat[j], extreme_q=ext_q, pivot_q=h,
                     extremeN=float(ext), pivotN=float(highN[h]), trigger_closeN=float(closeN[j]), atr=float(A[j]),
                     bars_k_to_decision=j - k)
            if not with_trend:
                e["stage"] = "context: not with-trend"
                continue
            et = pd.Timestamp(int(t[j]), tz="UTC").tz_convert("America/New_York")
            minute = et.hour * 60 + et.minute
            if not mask[j]:
                e["stage"] = "readiness: ineligible session"
            elif last[j] or not h0 * 60 + m0 <= minute <= h1 * 60 + m1:
                e["stage"] = "readiness: outside decision window"
            else:
                p_, why = plan(R, X, e, contract)
                e["stage"] = "plan: " + why if why else "qualified"
                if p_:
                    e.update(p_)
    return out


def plan(R, X, e, contract):
    """Side-normalised plan; every price ends in N (negated for shorts)."""
    d, j, A, close = e["d"], e["decision_q"], e["atr"], e["trigger_closeN"]
    anchor = close + contract.entry_limit_tolerance_per_share
    stop = e["extremeN"] - R["risk"]["stop_buffer_atr"] * A
    rho = anchor - stop
    if close - stop < max(R["risk"]["stop_floor_atr"] * A, R["risk"]["stop_floor_usd"]):
        return None, "stop under minimum-risk floor"
    if contract.stress_round_trip_per_share / rho >= MAX_COST_SHARE:
        return None, "stressed cost >= 10% of planned risk"
    z = X["zones"][j]
    if not len(z):
        return None, "no TP1 area"
    zN = z[:, :2] if d > 0 else -z[:, [1, 0]]
    sig = z[:, 2] >= R["areas"]["significant_strength"]
    ahead = np.flatnonzero(sig & (zN[:, 0] > close))
    if not len(ahead):
        return None, "no TP1 area"
    i1 = ahead[np.argmin(zN[ahead, 0])]
    tp1, tp1_far = float(zN[i1, 0]), float(zN[i1, 1])
    if tp1 - anchor <= 0:
        return None, "TP1 not beyond anchor"
    bar = X["cx"].iloc[j]
    refs = [bar.hi1h, bar.hi4h, bar.PDH, bar.PWH] if d > 0 else [-bar.lo1h, -bar.lo4h, -bar.PDL, -bar.PWL]
    cands = [float(v) for v in zN[sig & (zN[:, 0] > tp1_far), 0]] + [float(v) for v in refs if np.isfinite(v) and v > tp1_far]
    runner = min(cands) if cands else None
    cap = close + min(CAP_FRAC * rho, CAP_FRAC * (tp1 - anchor))
    return {"stopN": stop, "rho": rho, "tp1N": tp1, "tp1_farN": tp1_far, "runnerN": runner, "capN": cap,
            "anchorN": anchor, "tp1_R": (tp1 - anchor) / rho,
            "runner_R": (runner - anchor) / rho if runner is not None else np.nan}, None


def leg_exit(m, e, end, fill, stop, target, contract):
    """Frozen bracket rules for one leg on side-normalised minutes; target None = no target."""
    if fill <= stop:
        k = e + 1
        return k, float(m["open"][k]) - contract.market_exit_slippage_per_share, "fill_beyond_stop_unwind"
    through = target + contract.target_trade_through_per_share if target is not None else np.inf
    for k in range(e, end + 1):
        op = float(m["open"][k])
        if k > e and op <= stop:
            return k, op - contract.market_exit_slippage_per_share, "stop_gap"
        if k > e and op >= through:
            return k, target, "target_gap_capped"
        if k == end:
            return k, op - contract.market_exit_slippage_per_share, "horizon_exit"
        if m["low"][k] <= stop:
            return k, stop - contract.market_exit_slippage_per_share, "stop"
        if k > e and m["high"][k] >= through:
            return k, target, "target"
    raise AssertionError("unreachable")


def horizon_end(m, e):
    s = int(m["sid"][e]) + 1
    if s >= len(m["flat"]):
        return None
    end = int(m["flat"][s])
    return end if e < end < len(m["t"]) else None


def execute(m, r, contract):
    """Entry + two legs for one decision on side-normalised minutes. Returns dict or (None, reason)."""
    due = r["t"] + contract.entry_latency_minutes * MIN
    e, raw, why = F.arrival(m, due, r["session"], r["capN"], contract.entry_slippage_per_share)
    if why:
        return None, why, raw
    fill = raw + contract.entry_slippage_per_share
    end = horizon_end(m, e)
    if end is None:
        return None, "no horizon", raw
    x1, p1, w1 = leg_exit(m, e, end, fill, r["stopN"], r["tp1N"], contract)
    x2, p2, w2 = leg_exit(m, e, end, fill, r["stopN"], r["runnerN"], contract)
    R1, R2 = (p1 - fill) / r["rho"], (p2 - fill) / r["rho"]
    return {"e": e, "fillN": fill, "fill_ns": int(m["t"][e]), "x1": x1, "x2": x2, "exit1N": p1, "exit2N": p2,
            "why1": w1, "why2": w2, "R1": R1, "R2": R2, "R": 0.5 * R1 + 0.5 * R2,
            "exit_t": int(m["t"][max(x1, x2)]), "end": end}, None, raw


def replay(R, D_all, decisions, contract, portfolio):
    """Chronological order handling: duplicate window per symbol, one position per symbol, max total,
    one fill per opportunity. Setup book: portfolio=False (no capacity, no duplicate window)."""
    rows = sorted([r for r in decisions if r.get("stage") == "qualified"], key=lambda r: (r["t"], r["instrument"], -r["d"]))
    mins = {(s, d): normalised_minutes(D_all[s]["m"], d) for s in D_all for d in (1, -1)}
    dup = R["entry"]["duplicate_minutes"] * MIN if portfolio else 0
    active, last_sub, events, fills, seen = {}, {}, [], [], set()
    for r in rows:
        sym, t = r["instrument"], r["t"]
        active = {s: x for s, x in active.items() if x > t}
        ev = {k: r[k] for k in ("id", "instrument", "side", "t")}
        sig = (sym, r["d"], r["decision_q"])
        if sig in seen:
            ev["state"] = "duplicate_signal_same_bar"
        elif portfolio and t - last_sub.get(sym, -10**30) < dup:
            ev["state"] = "submission_duplicate"
        elif portfolio and (sym in active or len(active) >= R["portfolio"]["max_total"]):
            ev["state"] = "submission_capacity_blocked"
        else:
            seen.add(sig)
            last_sub[sym] = t
            x, why, raw = execute(mins[(sym, r["d"])], r, contract)
            ev["arrival_openN"] = raw
            if x is None:
                ev["state"] = "order_canceled" if why == "opening_price_outside_limit" else why
            else:
                ev["state"] = "order_filled"
                active[sym] = x["exit_t"]
                fills.append({**r, **x})
        events.append(ev)
    tr = pd.DataFrame(fills)
    if len(tr):
        tr["risk"] = tr.rho
        tr["extra_cost"] = 0.0
        tr["target_R"] = tr.tp1_R
    return tr, pd.DataFrame(events)


def equity(D_all, tr, cost):
    """Realized and RTH-close-marked equity (both legs, both sides) -> drawdown episodes."""
    from run import episodes
    curves = []
    for sym, g in tr.groupby("instrument"):
        m = D_all[sym]["m"]
        u = np.zeros(len(m["t"]))
        rr = np.zeros_like(u)
        for x in g.itertuples():
            cN = m["close"] if x.d > 0 else -m["close"]
            for xi, R_leg in ((x.x1, x.R1), (x.x2, x.R2)):
                u[x.e:xi] += 0.5 * (cN[x.e:xi] - x.fillN - cost) / x.rho
                rr[xi] += 0.5 * R_leg - 0.5 * cost / x.rho
        curves.append(pd.Series(rr.cumsum() + u, index=m["t"], name=sym))
    mark = pd.concat(curves, axis=1).sort_index().ffill().fillna(0.).sum(axis=1)
    first = int(tr.fill_ns.min())
    mark = mark.loc[first:int(tr.exit_t.max())]
    real = tr.assign(net=tr.R - cost / tr.rho).groupby("exit_t").net.sum().sort_index().cumsum()
    return {"realized": episodes(np.r_[first - 1, real.index.to_numpy()], np.r_[0., real.to_numpy()]),
            "marked_RTH_close": episodes(np.r_[first - 1, mark.index.to_numpy()], np.r_[0., mark.to_numpy()])}
