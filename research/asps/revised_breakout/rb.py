"""ASPS revised immediate-breakout pathway (B) -- frozen implementation of SPEC.md / spec.json.

Everything here works on one side-normalised context (one instrument, one direction): N = price for a
long, -price for a short, with highs and lows swapped, so one code path serves both sides. The context
is built from the inherited engine by adapter.py (read-only) or directly by the synthetic tests.

Context keys (15m arrays have length n; index q is the 15m bar that has just completed):
  t15, start15         bar end / start (ns)          O, H, L, C, A   normalised OHLC, ATR15
  mask, last15, et_min unmasked bar, last bar of session, ET minute of the bar end
  close_ns, sess15     actual session close (ns) and session label of the bar
  zones[q]             (m, 4) normalised [z0 near, z1 far, strength, source bits] known at the close of q
  tl_self[q]           trendline known at q, projected to q (inherited TL[q])
  tl_proj[q]           trendline known at q-1, projected to q (OD-3)
  st1h[q]              +1 1H structure with the trade, -1 against, 0 neutral
  al1h[q]              lab5 loose 1H EMA alignment, normalised (0 when unavailable)
  al15[q]              inherited 15m loose alignment, normalised (benchmark management only)
  prot[q], prot_id[q]  genuine protected 1H level protecting the trade (normalised), NaN / -1 if none
  sup                  (ext, conf, px) supporting 15m fractals (lows, normalised), sorted by conf
  ema                  {"1h": {...}, "4h": {...}} per-15m mapped observations (diagnostic only)
  h1_start, h1_end, h1_C   1H candles (normalised close)
  m                    minute arrays (normalised): t, sid, su, flat, open, high, low, close
  MT                   {"5m": .., "15m": ..} management-timeframe bars for the deterioration logger
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import model as F

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "spec.json").read_text())
MIN = F.MIN
P_R, P_C, P_S, P_P, P_K = SPEC["recognition"], SPEC["confirmation"], SPEC["stop"], SPEC["plan"], SPEC["clock"]
EPS = 1e-12
BIT_1H, BIT_4H, BIT_PD, BIT_PW = 1, 2, 4, 8          # engine_v2.BIT


# ===================================================================== small helpers
def candle(o, h, l, c):
    """strategy.pa.candle convention (direction-normalised): zero range -> body 0, close location 0.5."""
    rng = h - l
    if not rng > 0:
        return {"body": 0.0, "close_loc": 0.5}
    return {"body": (c - o) / rng, "close_loc": (c - l) / rng}


def clock_ok(X, q):
    w0, w1 = (int(s[:2]) * 60 + int(s[3:]) for s in P_K["window_et"])
    return bool(X["mask"][q] and not X["last15"][q] and w0 <= X["et_min"][q] <= w1)


def final_two_hours(X, q):
    return bool(X["t15"][q] >= X["close_ns"][q] - P_K["final_two_hours_min"] * MIN)


def sig_zones(X, q):
    z = X["zones"][q]
    return z[z[:, 2] >= P_R["significant_strength"]] if len(z) else np.zeros((0, 4))


# ===================================================================== recognition (OD-3, OD-5, OD-10)
def recognize(X, sym=""):
    """B opportunities on completed 15m bars. Lifecycle fields are computed for the whole 16-bar
    window, but every field is indexed by the bar on which it became known."""
    d = X["d"]
    H, L, C, A = X["H"], X["L"], X["C"], X["A"]
    n = len(C)
    buf, tol, W = P_R["break_buffer_atr"], P_C["retest_touch_atr"], P_C["window_bars"]
    out, recent = [], []                      # recent: recognised (non-duplicate) opportunities
    for k in range(1, n):
        a = A[k]
        if not np.isfinite(a):
            continue
        lv = []
        for z in sig_zones(X, k - 1):        # zones known before the breakout candle
            edge = float(z[1])
            if C[k] - edge >= buf * a and C[k - 1] - edge < buf * a:
                lv.append((edge, "zone", float(z[2]), int(z[3])))
        v0, v1 = X["tl_self"][k - 1], X["tl_proj"][k]          # OD-3: both from the line known at k-1
        if np.isfinite(v0) and np.isfinite(v1) and C[k] - v1 >= buf * a and C[k - 1] - v0 < buf * a:
            lv.append((float(v1), "trendline", 0.0, 0))
        for edge, kind, strength, bits in lv:
            oid = f"{sym}|{'long' if d > 0 else 'short'}|B|{k}|{d * edge:.4f}|{kind}"
            o = {"id": oid, "sym": sym, "d": d, "k": k, "edge": edge, "kind": kind, "strength": strength,
                 "bits": bits, "T": float(H[k]), "rebreak_of": None, "status": "active"}
            eq = [r for r in recent if k - r["k"] < P_R["duplicate_level_bars"]
                  and abs(edge - r["edge"]) <= P_R["duplicate_level_atr"] * a]
            standing = [r for r in eq if not (r["invalidated_at"] is not None and r["invalidated_at"] < k)]
            if standing:                                         # equivalent opportunity still standing
                o.update(status="duplicate", duplicate_of=standing[-1]["id"], end_j=k, end="duplicate")
                out.append(o)
                continue
            if eq:                                               # OD-10: new breakout after invalidation
                o["rebreak_of"] = eq[-1]["id"]
            c = candle(X["O"][k], H[k], L[k], C[k])
            o.update(break_body=c["body"], break_loc=c["close_loc"],
                     break_safeguard=bool(c["body"] >= P_C["break_candle_min_body"]
                                          and c["close_loc"] > P_C["break_candle_min_close_loc_exclusive"]))
            if X["st1h"][k] == -1 and X["al1h"][k] == -1:       # inherited combined opposing restriction
                o.update(status="vetoed", end_j=k, end="rejected: 1h structure and EMA against",
                         invalidated_at=None, retests=[], first_retest=None, b_last=None)
                recent.append(o)
                out.append(o)
                continue
            b_end, end_j, end = None, min(k + W, n - 1), "expired"
            inval, retests = None, []
            for j in range(k + 1, min(k + 1 + W, n)):
                aj = A[j]
                if C[j] - edge <= -buf * aj:
                    inval = j
                    break
                if L[j] <= edge + tol * aj and C[j] > edge:
                    retests.append(j)
            first_retest = retests[0] if retests else None
            if first_retest is not None:
                end_j, end, b_end = first_retest, "retest_transition", first_retest
            elif inval is not None:
                end_j, end, b_end = inval, "invalidated", inval - 1
            else:
                b_end = end_j
            o.update(end_j=end_j, end=end, b_last=b_end, invalidated_at=inval, retests=retests,
                     first_retest=first_retest)
            recent.append(o)
            out.append(o)
    return out


# ===================================================================== stop (OD-7)
def select_stop(X, k, q):
    """Latest intact causally confirmed pre-break 15m supporting swing; else the most recent intact
    leg-origin swing; else None. Independent of economics; never widened, tightened or searched."""
    ext, conf, px = X["sup"]
    a = X["A"][q]
    buf = P_S["buffer_atr"] * a
    lo = k - P_S["swing_window_bars"]
    cand = [i for i in range(len(ext)) if conf[i] <= k and lo <= ext[i] <= k - 1]
    cand.sort(key=lambda i: (ext[i], conf[i]), reverse=True)
    C, L = X["C"], X["L"]

    def intact(i):
        s = int(ext[i]) + 1
        return bool(np.all(C[s:q + 1] >= px[i]) and np.all(L[s:q + 1] > px[i] - buf))

    log = []
    for rank, i in enumerate(cand):
        ok = intact(i)
        origin = bool(L[int(ext[i])] <= L[int(ext[i]):k + 1].min())
        log.append((int(ext[i]), float(px[i]), ok, origin))
        if rank == 0 and ok:
            return {"ext": int(ext[i]), "px": float(px[i]), "stop": float(px[i] - buf), "rule": "latest_intact",
                    "candidates": log}
        if rank > 0 and ok and origin:
            return {"ext": int(ext[i]), "px": float(px[i]), "stop": float(px[i] - buf), "rule": "older_leg_origin",
                    "candidates": log}
    return {"ext": None, "px": None, "stop": None, "rule": "unassessable", "candidates": log}


# ===================================================================== plan (OD-9, OD-12, OD-8)
def destination(X, q, close, horizon):
    """Available room (diagnostic): nearest significant zone ahead from horizon-appropriate sources."""
    z = sig_zones(X, q)
    z = z[z[:, 0] > close]
    if horizon == "intraday":
        z = z[(z[:, 3].astype(int) & (BIT_1H | BIT_PD)) != 0]
    return float(z[:, 0].min()) if len(z) else None


def plan(X, q, stop):
    close, a = float(X["C"][q]), float(X["A"][q])
    anchor = close + P_P["anchor_offset"]
    rho = anchor - stop
    T = anchor + P_P["target_R"] * rho
    p = {"close": close, "atr": a, "anchor": anchor, "stop": stop, "rho": rho, "target": T}
    p["stop_below_close"] = bool(stop < close)
    p["est_cost_R"] = P_P["est_cost_per_share"] / rho if rho > 0 else np.inf
    p["economics_ok"] = bool(rho > 0 and p["est_cost_R"] <= P_P["max_est_cost_R"] + EPS)
    z = sig_zones(X, q)
    obst = z[(z[:, 0] > close) & (z[:, 0] < T)]
    p["obstacle"] = float(obst[:, 0].min()) if len(obst) else None
    p["obstacle_ok"] = bool(len(obst) == 0)
    for h in ("intraday", "swing"):
        dst = destination(X, q, close, h)
        p[f"dest_{h}"] = dst
        p[f"room_R_{h}"] = (dst - anchor) / rho if (dst is not None and rho > 0) else None
    dst_all = destination(X, q, close, "swing")
    caps = {"entry_allowance": close + P_P["entry_ext_frac_rho"] * rho, "rr_ge_1": (T + stop) / 2,
            "destination": (dst_all + stop) / 2 if dst_all is not None else np.inf}
    p["cap"] = min(caps.values())
    p["cap_binding"] = min(caps, key=caps.get)
    p["caps"] = caps
    p["max_entry_risk"] = p["cap"] - stop
    p["planned_RR"] = (T - anchor) / rho if rho > 0 else np.nan
    p["RR_at_cap"] = (T - p["cap"]) / (p["cap"] - stop) if p["cap"] > stop else np.nan
    rr = P_P["recorded_only"]
    p["flag_natural_gt_1atr"] = bool(close - stop > rr["natural_gt_1atr"] * a)
    p["flag_floor"] = bool(close - stop >= max(rr["floor_atr"] * a, rr["floor_usd"]))
    p["flag_cap"] = bool(rho <= rr["cap_atr"] * a)
    return p


# ===================================================================== observation (diagnostic only)
def observe(X, o, q):
    """EMA observations (OD-2) and a points-only diagnostic grade. Nothing here is read by a decision."""
    r = {}
    for tf in ("1h", "4h"):
        e = X["ema"][tf]
        for key in ("avail", "broad", "cross", "broad_prev"):
            r[f"ema{tf}_{key}"] = e[key][q].item() if hasattr(e[key][q], "item") else e[key][q]
    comp = {"st1h_with": int(X["st1h"][q] == 1), "al1h_with": int(X["al1h"][q] == 1),
            "broad1h_with": int(r["ema1h_broad"] == 1), "broad4h_with": int(r["ema4h_broad"] == 1),
            "level_strength_ge3": int(o["strength"] >= 3), "break_body_ge_0p6": int(o["break_body"] >= 0.6)}
    r.update({f"diag_{k}": v for k, v in comp.items()})
    r["diag_points"] = int(sum(comp.values()))
    r["diag_grade"] = f"{r['diag_points']}/{len(comp)}"
    return r


# ===================================================================== decisions (OD-6, OD-7, OD-11)
def decision_bars(X, o):
    if o["status"] != "active":
        return range(0)
    return range(o["k"] + 1, o["b_last"] + 1)


def evaluate(X, o, q):
    """All mandatory qualification for both horizon plans at confirmation candidate bar q."""
    C, H, L = X["C"], X["H"], X["L"]
    r = {"lineage": o["id"], "sym": o["sym"], "d": o["d"], "k": o["k"], "q": q, "t": int(X["t15"][q]),
         "session": X["sess15"][q], "T_confirm": o["T"], "rebreak_of": o["rebreak_of"],
         "final_2h": final_two_hours(X, q), "arm_atr": float(X["A"][q - 1])}
    r["confirmed"] = bool(C[q] > o["T"])
    cc = candle(X["O"][q], H[q], L[q], C[q])
    r["confirm_loc"] = cc["close_loc"]
    r["clock_ok"] = clock_ok(X, q)
    # model.confirmed: the breakout bar, the row bar q-1 and the decision bar must all be unmasked
    r["mask_ok"] = bool(X["mask"][o["k"]] and X["mask"][q - 1] and X["mask"][q])
    r["break_safeguard"] = o["break_safeguard"]
    r["confirm_safeguard"] = bool(cc["close_loc"] > P_C["confirm_candle_min_close_loc_exclusive"])
    st = select_stop(X, o["k"], q)
    r.update(stop_rule=st["rule"], stop_swing_ext=st["ext"], stop_point=st["px"])
    reason = None
    for flag, why in (("mask_ok", "masked_session"), ("confirmed", "not_confirmed"),
                      ("clock_ok", "outside_decision_window"),
                      ("break_safeguard", "break_candle_safeguard"), ("confirm_safeguard", "confirm_candle_safeguard")):
        if not r[flag]:
            reason = why
            break
    if reason is None and st["stop"] is None:
        reason = "stop_unassessable"
    r["pre_plan_reason"] = reason
    r["plan"] = plan(X, q, st["stop"]) if st["stop"] is not None else None
    pr = None
    if reason is None:
        p = r["plan"]
        if not p["stop_below_close"]:
            pr = "stop_not_below_close"
        elif not p["economics_ok"]:
            pr = "economics_cost_gt_0p10R"
        elif not p["obstacle_ok"]:
            pr = "significant_obstacle_inside_1R"
    r["plan_reason"] = pr
    prot = X["prot"][q]
    r["prot"] = float(prot) if np.isfinite(prot) else None
    r["prot_id"] = int(X["prot_id"][q])
    r["swing_thesis"] = bool(X["st1h"][q] == 1 and np.isfinite(prot) and prot < C[q])
    r.update(observe(X, o, q))
    return r


def horizon_status(r, horizon):
    """Non-consuming gate (pre-plan + horizon thesis), then the consuming plan gate."""
    if r["pre_plan_reason"]:
        return "gate", r["pre_plan_reason"]
    if horizon == "swing" and not r["swing_thesis"]:
        return "gate", "swing_thesis_absent"
    if r["plan_reason"]:
        return "plan", r["plan_reason"]
    return "ok", None


def stale(used, r):
    a = SPEC["rearm_change_atr"] * r["arm_atr"]
    return any(abs(r["T_confirm"] - T) <= a and abs(r["stop_point"] - I) <= a for T, I in used)


# ===================================================================== exits (OD-1, OD-13, OD-14)
def horizon_end(m, e, horizon):
    sid = int(m["sid"][e])
    last = sid if horizon == "intraday" else min(sid + P_K["swing_sessions"] - 1, len(m["flat"]) - 1)
    return int(m["flat"][last])


def protected_ref_series(X, q):
    """Reference from q on: the genuine protecting level, persisting while the adapter shows none."""
    pr = X["prot"]
    ref = np.full(len(pr), np.nan)
    cur = pr[q]
    for i in range(q, len(pr)):
        if np.isfinite(pr[i]):
            cur = pr[i]
        ref[i] = cur
    return ref


def protected_exit_minute(X, q, e, end):
    """First completed 1H candle (end after the fill) closing strictly beyond the reference that applied
    before that candle; exit at the minute starting 1 minute after its close, bounded by the deadline."""
    m = X["m"]
    t_fill, t_end = int(m["t"][e]), int(m["t"][end])
    ref = protected_ref_series(X, q)
    t15 = X["t15"]
    j0 = int(np.searchsorted(X["h1_end"], t_fill, "right"))
    for j in range(j0, len(X["h1_end"])):
        if X["h1_end"][j] > t_end:
            break
        i = int(np.searchsorted(t15, max(X["h1_start"][j], t15[q]), "right")) - 1
        rv = ref[i]
        if np.isfinite(rv) and X["h1_C"][j] < rv:
            k = int(np.searchsorted(m["t"], X["h1_end"][j] + MIN, "left"))
            return min(k, end), {"h1_end": int(X["h1_end"][j]), "ref": float(rv), "h1_close": float(X["h1_C"][j])}
    return None, None


def al15_exit_minute(X, e, end):
    """Benchmark management (model.evaluate_exit): first completed 15m bar after the fill with adverse loose al15."""
    m, t15 = X["m"], X["t15"]
    first = int(np.searchsorted(t15, m["t"][e], "right"))
    last = int(np.searchsorted(t15, m["t"][end], "left"))
    adv = np.flatnonzero(X["al15"][first:last] == -1)
    if not len(adv):
        return None
    return min(end, int(np.searchsorted(m["t"], t15[first + adv[0]] + MIN, "left")))


def run_exit(m, e, end, fill, stop, target, sched, sched_label, Cn):
    """Precedence per minute: stop gap, capped target gap, scheduled market exit, stop (stop-first), target.
    sched: minute index of a scheduled exit (< end) or None; the deadline is always `end`."""
    if fill <= stop:
        return e + 1, float(m["open"][e + 1]) - Cn.market_exit_slippage_per_share, "fill_beyond_stop_unwind"
    through = target + Cn.target_trade_through_per_share
    for k in range(e, end + 1):
        op = float(m["open"][k])
        if k > e and op <= stop:
            return k, op - Cn.market_exit_slippage_per_share, "stop_gap"
        if k > e and op >= through:
            return k, target, "target_gap_capped"
        if sched is not None and k == sched and sched < end:
            return k, op - Cn.market_exit_slippage_per_share, sched_label
        if k == end:
            return k, op - Cn.market_exit_slippage_per_share, "deadline"
        if m["low"][k] <= stop:
            return k, stop - Cn.market_exit_slippage_per_share, "stop"
        if k > e and m["high"][k] >= through:
            return k, target, "target"
    raise AssertionError("unreachable")


def excursions(m, e, x, why, fill, stop, target, rho):
    """MFE/MAE from the fill to the exit only; never after the exit (audit issue 10)."""
    hi, lo = fill, fill
    if x > e:
        hi = max(hi, float(m["high"][e:x].max()))
        lo = min(lo, float(m["low"][e:x].min()))
    if why == "stop":
        lo = min(lo, stop)
    elif why == "target":
        hi = max(hi, target)
    else:
        op = float(m["open"][x])
        hi, lo = max(hi, op), min(lo, op)
    return (hi - fill) / rho, (fill - lo) / rho


def det_log(MT, t_fill, t_exit, fn=2):
    """OD-4 deterioration diagnostics on one timeframe, fill to actual exit. Never an exit."""
    e, H, L, C, st = MT["end"], MT["H"], MT["L"], MT["C"], MT["start"]
    b0 = int(np.searchsorted(e, t_fill, "right"))
    b1 = int(np.searchsorted(e, t_exit, "right"))
    favs, sups = MT["fav"], MT["sup"]
    F_px, F_conf, warn, ev = None, None, False, []
    for bb in range(b0, b1):
        p = int(np.searchsorted(favs, bb - fn, "left"))
        if p < len(favs) and favs[p] == bb - fn and st[favs[p]] >= t_fill:
            F_px, F_conf = float(H[favs[p]]), bb
        if F_px is None or bb <= F_conf:
            continue
        if warn and C[bb] > F_px:
            warn = False
            ev.append(("warning_reset", int(e[bb])))
        elif not warn and H[bb] >= F_px and C[bb] < F_px:
            warn = True
            ev.append(("failed_expansion_warning", int(e[bb])))
        elif warn:
            ps = int(np.searchsorted(sups, bb - fn, "right")) - 1
            if ps >= 0 and C[bb] < L[sups[ps]]:
                ev.append(("supporting_break", int(e[bb])))
    return ev


def manage(X, r, e, fill, horizon, mode, Cn):
    """Exit for one fill under `structural` (OD-14) or `benchmark` management (same entry, same horizon)."""
    m, p = X["m"], r["plan"]
    end = horizon_end(m, e, horizon)
    if not (e < end < len(m["t"])):
        return {"status": "no_horizon"}
    if mode == "structural":
        sched, info = protected_exit_minute(X, r["q"], e, end)
        label = "protected_1h_invalidation"
    else:
        sched, info, label = al15_exit_minute(X, e, end), None, "ema_al15_exit"
    x, px, why = run_exit(m, e, end, fill, p["stop"], p["target"], sched, label, Cn)
    rho, act = p["rho"], fill - p["stop"]
    mfe, mae = excursions(m, e, x, why, fill, p["stop"], p["target"], rho)
    net = lambda c: (px - fill - c) / rho
    out = {"status": "filled", "mode": mode, "horizon": horizon, "e": e, "fill": fill, "fill_ns": int(m["t"][e]),
           "x": x, "exit": px, "exit_ns": int(m["t"][x]), "why": why, "deadline_ns": int(m["t"][end]),
           "sched_info": info, "planned_risk": rho, "max_entry_risk": p["max_entry_risk"], "actual_risk": act,
           "planned_RR": p["planned_RR"], "actual_RR": (p["target"] - fill) / act if act > 0 else np.nan,
           "gross_R": (px - fill) / rho, "net_R_stress": net(Cn.stress_round_trip_per_share),
           "net_R_base": net(Cn.base_round_trip_per_share),
           "net_actual_risk_R": (px - fill - Cn.stress_round_trip_per_share) / act if act > 0 else np.nan,
           "net_exposure_R": (px - fill - Cn.stress_round_trip_per_share) / p["max_entry_risk"],
           "mfe_R": mfe, "mae_R": mae, "hold_min": int((m["t"][x] - m["t"][e]) // MIN),
           "quantity": SPEC["portfolio"]["quantity_recorded"][horizon]}
    mt = X["MT"].get("5m" if horizon == "intraday" else "15m") if X.get("MT") else None
    out["deterioration_events"] = det_log(mt, out["fill_ns"], out["exit_ns"]) if mt is not None else []
    return out


def submit(X, r, Cn):
    """One order: 1-minute latency, the pre-submission cap, conservative cancellation (model.arrival)."""
    due = r["t"] + Cn.entry_latency_minutes * MIN
    e, raw, why = F.arrival(X["m"], due, r["session"], r["plan"]["cap"], Cn.entry_slippage_per_share)
    if why:
        return None, raw, ("cancelled_above_cap" if why == "opening_price_outside_limit" else why)
    return e, raw, None


# ===================================================================== books (OD-11)
def setup_book(X, opps, horizon, Cn, mode="structural"):
    """Every lineage evaluated independently for one horizon: no capacity, no frequency cap."""
    rows, trades, filled = [], [], set()
    for o in opps:
        if o["status"] != "active":
            rows.append({"lineage": o["id"], "horizon": horizon, "state": o["status"]})
            continue
        if o["rebreak_of"] in filled:
            rows.append({"lineage": o["id"], "horizon": horizon, "state": "predecessor_filled"})
            continue
        used = []
        for q in decision_bars(X, o):
            r = evaluate(X, o, q)
            row = {"lineage": o["id"], "horizon": horizon, "q": q, "t": r["t"], "diag_points": r["diag_points"]}
            kind, why = horizon_status(r, horizon)
            if kind == "gate":
                row["state"] = why
            elif stale(used, r):
                row["state"] = "stale_arm_no_material_rearm"
            elif kind == "plan":
                used.append((r["T_confirm"], r["stop_point"]))
                row["state"] = why
            else:
                used.append((r["T_confirm"], r["stop_point"]))
                e, raw, why = submit(X, r, Cn)
                row["arrival_open"] = raw
                if e is None:
                    row["state"] = why
                else:
                    t = manage(X, r, e, raw + Cn.entry_slippage_per_share, horizon, mode, Cn)
                    row["state"] = "filled" if t["status"] == "filled" else t["status"]
                    if t["status"] == "filled":
                        trades.append({**{k: v for k, v in r.items() if k != "plan"}, **r["plan"], **t, "lineage": o["id"]})
                        filled.add(o["id"])
            rows.append(row)
            if o["id"] in filled:
                break
    return rows, trades


def portfolio(ctxs, opps_by, Cn, mode="structural"):
    """Capacity-aware portfolio over all instruments and both sides; one plan per lineage."""
    ev = []
    for key, X in ctxs.items():
        for o in opps_by[key]:
            if o["status"] != "active":
                continue
            for q in decision_bars(X, o):
                ev.append((int(X["t15"][q]), o["sym"], o["id"], key, o, q))
    ev.sort(key=lambda z: z[:3])
    rows, trades, filled, used, active, repeated = [], [], set(), {}, {}, {}
    dup = SPEC["portfolio"]["duplicate_minutes"] * MIN
    for t, sym, oid, key, o, q in ev:
        X = ctxs[key]
        active = {s: x for s, x in active.items() if x > t}
        row = {"lineage": oid, "q": q, "t": t, "sym": sym, "d": o["d"]}
        rows.append(row)
        if oid in filled:
            row["state"] = "lineage_already_filled"
            continue
        if o["rebreak_of"] in filled:
            row["state"] = "predecessor_filled"
            continue
        r = evaluate(X, o, q)
        order = ["swing", "intraday"] if r["final_2h"] else ["intraday", "swing"]
        row["priority"] = order[0]
        st = {h: horizon_status(r, h) for h in order}
        open_h = [h for h in order if st[h][0] != "gate"]
        u = used.setdefault(oid, [])
        if not open_h:
            row["state"] = st[order[0]][1]
            continue
        if stale(u, r):
            row["state"] = "stale_arm_no_material_rearm"
            continue
        if r["plan_reason"]:                       # one shared plan: rejected for every open horizon
            u.append((r["T_confirm"], r["stop_point"]))
            row["state"] = r["plan_reason"]
            continue
        pick = open_h[0]
        row["horizon"] = pick
        if t - repeated.get((sym, o["d"]), -dup) < dup:
            row["state"] = "submission_duplicate"
            continue
        if sym in active or len(active) >= SPEC["portfolio"]["max_total"]:
            row["state"] = "capacity_blocked"
            continue
        repeated[(sym, o["d"])] = t
        u.append((r["T_confirm"], r["stop_point"]))
        e, raw, why = submit(X, r, Cn)
        row["arrival_open"] = raw
        if e is None:
            row["state"] = why
            continue
        tr = manage(X, r, e, raw + Cn.entry_slippage_per_share, pick, mode, Cn)
        row["state"] = "filled" if tr["status"] == "filled" else tr["status"]
        if tr["status"] == "filled":
            active[sym] = tr["exit_ns"]
            filled.add(oid)
            trades.append({**{k: v for k, v in r.items() if k != "plan"}, **r["plan"], **tr, "lineage": oid})
    return rows, trades


def same_entry_comparison(X, trades, Cn):
    """Comparisons 2 and 3: identical fills (timestamp, price, stop, target, horizon) under both managements."""
    out = []
    for tr in trades:
        r = {"q": tr["q"], "plan": {k: tr[k] for k in ("stop", "target", "rho", "max_entry_risk", "planned_RR")}}
        a = manage(X, r, tr["e"], tr["fill"], tr["horizon"], "benchmark", Cn)
        b = manage(X, r, tr["e"], tr["fill"], tr["horizon"], "structural", Cn)
        out.append({"lineage": tr["lineage"], "fill_ns": tr["fill_ns"], "fill": tr["fill"], "horizon": tr["horizon"],
                    "benchmark_mgmt": {k: a.get(k) for k in ("why", "exit", "net_R_stress")},
                    "structural_mgmt": {k: b.get(k) for k in ("why", "exit", "net_R_stress")}})
    return out
