"""ASPS revised immediate-breakout pathway (B) -- frozen implementation of SPEC.md / spec.json (revision 2).

Everything works on one side-normalised context (one instrument, one direction): N = price for a long,
-price for a short, highs and lows swapped, so one code path serves both sides. The context is built from
the inherited engine by adapter.py (read-only) or by synthetic.py for tests.

Context keys (15m arrays have length n; q is the 15m bar that has just completed):
  t15, start15         bar end / start (ns)          O, H, L, C, A   normalised OHLC, ATR15
  mask, last15, et_min unmasked bar, last bar of session, ET minute of the bar end
  close_ns, sess15     actual session close (ns), session label;  sid15  minute-session index of the bar
  zones[q]             (m, 4) normalised [z0 near, z1 far, strength, source bits] known at the close of q
  tl_self[q], tl_proj[q]  trendline known at q at q; known at q-1 projected to q (OD-3)
  st1h[q], st4h[q]     +1 structure with the trade, -1 against, 0 neutral
  al1h[q]              inherited loose 1H EMA alignment (normalised; 0 unavailable) -- the veto input
  al15[q]              inherited 15m loose alignment (benchmark management only)
  prot[q], prot_id[q]  genuine protected 1H level protecting the trade (normalised), NaN / -1 if none
  sup                  (ext, conf, px) supporting 15m fractals (lows, normalised), sorted by conf
  ema                  {"1h","4h"} per-15m observation records (adapter.ema_on_15m); diagnostic only
  h1_start, h1_end, h1_C   1H candles (normalised close)
  m                    minute arrays (normalised): t, sid, su, flat, open, high, low, close
  sess_ok[sid]         every 15m bar of the minute session is unmasked (horizon policy, R-HZN)
  MT                   {"5m": .., "15m": ..} management-timeframe bars for the deterioration logger
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import apv1 as Q
import model as F

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "spec.json").read_text())
MIN = F.MIN
P_R, P_C, P_S, P_P, P_K = SPEC["recognition"], SPEC["confirmation"], SPEC["stop"], SPEC["plan"], SPEC["clock"]
EPS = 1e-12
BIT_1H, BIT_4H, BIT_PD, BIT_PW = 1, 2, 4, 8          # engine_v2.BIT
HORIZONS = ("intraday", "swing")
TEMPORARY = ("stop_not_below_close", "economics_cost_gt_0p10R", "significant_obstacle_inside_1R")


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


# ===================================================================== recognition (OD-3, OD-5, OD-10; R-DUP rev. 2)
def _active_at(r, k):
    """Equivalent lifecycle still active at bar k, from events at bars <= k only. A lineage recognised on the
    same bar k is active (two equivalent levels broken by one candle are one breakout: inherited fam_a)."""
    return r["status"] == "active" and r["k"] <= k <= r["b_last"]


def _retest_obs(X, o, j):
    """C retest observation (never executed): the completed retest candle and whether it also closed beyond H[k]."""
    return {"bar": int(j), "t": int(X["t15"][j]), "low": float(X["L"][j]), "close": float(X["C"][j]),
            "closes_beyond_T": bool(X["C"][j] > o["T"])}


def recognize(X, sym=""):
    """B opportunities on completed, unmasked 15m bars. Every lifecycle field is indexed by the bar on
    which it became known; suppression at k reads only events at bars <= k."""
    d = X["d"]
    H, L, C, A, mask = X["H"], X["L"], X["C"], X["A"], X["mask"]
    n = len(C)
    buf, tol, W = P_R["break_buffer_atr"], P_C["retest_touch_atr"], P_C["window_bars"]
    out, recent = [], []                      # recent: recognised lineages (duplicates excluded, inherited)
    for k in range(1, n):
        a = A[k]
        if not np.isfinite(a) or not (mask[k] and mask[k - 1]):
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
                 "bits": bits, "T": float(H[k]), "predecessor": None, "predecessor_end": None, "status": "active",
                 "retests": [], "retest_obs": [], "first_retest": None, "invalidated_at": None,
                 "t_recognized": int(X["t15"][k])}
            eq = [r for r in recent if k - r["k"] < P_R["duplicate_level_bars"]
                  and abs(edge - r["edge"]) <= P_R["duplicate_level_atr"] * a]
            live = [r for r in eq if _active_at(r, k)]
            if live:                                             # equivalent lifecycle genuinely active
                o.update(status="duplicate", duplicate_of=live[-1]["id"], end_j=k, end="duplicate", b_last=None)
                out.append(o)
                continue
            if eq:                                               # terminal predecessor: new lineage
                o["predecessor"], o["predecessor_end"] = eq[-1]["id"], eq[-1]["end"]
            c = candle(X["O"][k], H[k], L[k], C[k])
            o.update(break_body=c["body"], break_loc=c["close_loc"],
                     break_safeguard=bool(c["body"] >= P_C["break_candle_min_body"]
                                          and c["close_loc"] > P_C["break_candle_min_close_loc_exclusive"]))
            if X["st1h"][k] == -1 and X["al1h"][k] == -1:       # inherited combined opposing restriction
                o.update(status="vetoed", end_j=k, end="vetoed", b_last=k)
                recent.append(o)
                out.append(o)
                continue
            end_j, end = min(k + W, n - 1), "expired"
            for j in range(k + 1, min(k + 1 + W, n)):
                if not mask[j]:
                    end_j, end = j, "masked_boundary"
                    break
                aj = A[j]
                if C[j] - edge <= -buf * aj:
                    o["invalidated_at"] = j
                    end_j, end = j, "invalidated"
                    break
                if L[j] <= edge + tol * aj and C[j] > edge:
                    # rev. 3 precedence: the completed retest candle ends B eligibility before any B decision on
                    # that same candle, even when it also closes beyond H[k]; it is a C observation only
                    o["retests"].append(j)
                    o["retest_obs"].append(_retest_obs(X, o, j))
                    o["first_retest"] = j
                    end_j, end = j, "retest_transition"
                    break
            b_last = end_j if end == "expired" else end_j - 1
            o.update(end_j=end_j, end=end, b_last=b_last)
            if o["first_retest"] is not None:                    # continue observing C retests (record only)
                for j in range(o["first_retest"] + 1, min(k + 1 + W, n)):
                    if not mask[j] or C[j] - edge <= -buf * A[j]:
                        break
                    if L[j] <= edge + tol * A[j] and C[j] > edge:
                        o["retests"].append(j)
                        o["retest_obs"].append(_retest_obs(X, o, j))
            recent.append(o)
            out.append(o)
    return out


# ===================================================================== stops (OD-7; amendment §3)
def swing_reference(X, i, q):
    """Lifecycle of one 15m supporting swing reference (rev. 3, amendment section 3).
    Activation: the close of its fractal confirmation bar c = conf[i] (the first moment the swing is known).
    The protective buffer is fixed at activation: stop = px - 0.05 * ATR15[c], never recomputed later.
    Structural failure: a completed close strictly below px on any bar after the extreme (ext+1 .. q).
    Protective breach: a low at or below the fixed buffered price on any bar after activation (c+1 .. q).
    Both are permanent: a failed or breached reference never becomes valid again."""
    ext, conf, px = X["sup"]
    e, c, p = int(ext[i]), int(conf[i]), float(px[i])
    a = float(X["A"][c]) if 0 <= c < len(X["A"]) else np.nan
    ref = {"ref_id": f"15m|{e}|{c}", "ext": e, "px": p, "activation_bar": c,
           "activation_ts": int(X["t15"][c]) if 0 <= c < len(X["t15"]) else None,
           "activation_atr": a if np.isfinite(a) else None, "stop": None,
           "structural_failure_bar": None, "protective_breach_bar": None, "valid": False, "status": None}
    if not np.isfinite(a):
        ref["status"] = "activation_atr_unavailable"
        return ref
    ref["stop"] = float(p - P_S["buffer_atr"] * a)
    fail = np.flatnonzero(X["C"][e + 1:q + 1] < p)
    brk = np.flatnonzero(X["L"][c + 1:q + 1] <= ref["stop"])
    if len(fail):
        ref["structural_failure_bar"] = int(e + 1 + fail[0])
    if len(brk):
        ref["protective_breach_bar"] = int(c + 1 + brk[0])
    ref["valid"] = not len(fail) and not len(brk)
    ref["status"] = ("valid" if ref["valid"] else "structural_failure" if len(fail) and (not len(brk) or
                     ref["structural_failure_bar"] <= ref["protective_breach_bar"]) else "protective_breach")
    return ref


def select_stop(X, k, q):
    """15m stop (OD-7, rev. 3 lifecycle): the latest causally confirmed pre-break supporting swing if its reference
    is valid; else the most recent valid older swing that is the leg origin (its low is the minimum of L[ext..k]);
    else None. References are judged with buffers fixed at their own activation (swing_reference). Independent of
    economics; never widened, tightened or searched."""
    ext, conf, px = X["sup"]
    lo = k - P_S["swing_window_bars"]
    cand = [i for i in range(len(ext)) if conf[i] <= k and lo <= ext[i] <= k - 1]
    cand.sort(key=lambda i: (ext[i], conf[i]), reverse=True)
    L = X["L"]
    rejected = []
    for rank, i in enumerate(cand):
        ref = swing_reference(X, i, q)
        origin = bool(L[int(ext[i])] <= L[int(ext[i]):k + 1].min())
        if ref["valid"] and (rank == 0 or origin):
            ref.update(source="15m_swing", rule="latest_intact" if rank == 0 else "older_leg_origin",
                       superseded=rejected)
            if rank > 0:                       # reported ambiguity (DEFECTS.md A-R3-1): latest failed after the break?
                fb = [r for r in rejected if r["rank"] == 0]
                bar = (fb[0]["failure_bar"] if fb else None)
                ref["latest_failed_after_break"] = bool(bar is not None and bar > k)
            return ref
        bars = [b for b in (ref["structural_failure_bar"], ref["protective_breach_bar"]) if b is not None]
        rejected.append({"rank": rank, "ref_id": ref["ref_id"],
                         "status": "not_leg_origin" if ref["valid"] else ref["status"],
                         "failure_bar": min(bars) if bars else None})
    return None


def protected_stop(X, q):
    """Swing-only alternative (amendment section 3, rev. 3 section 4): the genuine protected 1H level.
    Activation: the close of the 15m bar a0 on which the adapter first exposes this level id (BOS close); price
    movement on or before that bar is historical and is never treated as a post-activation breach.
    Buffer fixed at activation: stop = level - 0.05 * ATR15[a0]. Valid at q only if the level is still exposed
    with the same id, the 1H structure supports the trade, no completed close after activation is strictly below
    the level (structural failure), no low after activation reaches the fixed buffered price (protective breach),
    and the stop is below the decision close. Completed bars only; no intrabar ordering is assumed."""
    p, pid = X["prot"][q], X["prot_id"][q]
    if not np.isfinite(p) or pid < 0 or X["st1h"][q] != 1:
        return None
    a0 = q
    while a0 > 0 and X["prot_id"][a0 - 1] == pid and np.isfinite(X["prot"][a0 - 1]):
        a0 -= 1
    a = float(X["A"][a0])
    if not np.isfinite(a):
        return None
    stop = float(p - P_S["buffer_atr"] * a)
    if not (np.all(X["C"][a0 + 1:q + 1] >= p) and np.all(X["L"][a0 + 1:q + 1] > stop) and stop < X["C"][q]):
        return None
    return {"source": "protected_1h", "rule": "protected_1h_alternative", "ref_id": f"1h_protected|{int(pid)}",
            "ext": int(a0), "px": float(p), "stop": stop, "prot_id": int(pid), "activation_bar": int(a0),
            "activation_ts": int(X["t15"][a0]), "activation_atr": a, "valid": True, "status": "valid",
            "structural_failure_bar": None, "protective_breach_bar": None}


def horizon_stop(X, k, q, horizon):
    s15 = select_stop(X, k, q)
    if s15 is not None or horizon == "intraday":
        return s15
    return protected_stop(X, q)              # only when no valid 15m stop exists


# ===================================================================== plan (OD-8, OD-9 as amended, OD-12)
def destination(X, q, close, horizon):
    """Nearest applicable significant destination ahead: intraday 1H/PD sources, swing all sources."""
    z = sig_zones(X, q)
    z = z[z[:, 0] > close]
    if horizon == "intraday":
        z = z[(z[:, 3].astype(int) & (BIT_1H | BIT_PD)) != 0]
    return float(z[:, 0].min()) if len(z) else None


def plan(X, q, stop, horizon):
    close, a = float(X["C"][q]), float(X["A"][q])
    anchor = close + P_P["anchor_offset"]
    rho = anchor - stop
    T = anchor + P_P["target_R"] * rho
    p = {"horizon": horizon, "close": close, "atr": a, "anchor": anchor, "stop": stop, "rho": rho, "target": T}
    p["stop_below_close"] = bool(stop < close)
    p["est_cost_R"] = P_P["est_cost_per_share"] / rho if rho > 0 else np.inf
    p["economics_ok"] = bool(rho > 0 and p["est_cost_R"] <= P_P["max_est_cost_R"] + EPS)
    z = sig_zones(X, q)
    obst = z[(z[:, 0] > close) & (z[:, 0] < T)]                  # all significant sources, both horizons
    if len(obst):
        ob = obst[np.argmin(obst[:, 0])]
        p.update(obstacle=float(ob[0]), obstacle_strength=float(ob[2]), obstacle_bits=int(ob[3]),
                 obstacle_room_R=float((ob[0] - anchor) / rho) if rho > 0 else None)
    else:
        p.update(obstacle=None, obstacle_strength=None, obstacle_bits=None, obstacle_room_R=None)
    p["obstacle_ok"] = bool(len(obst) == 0)
    dst = destination(X, q, close, horizon)
    p["destination"] = dst
    if dst is not None:
        zd = z[z[:, 0] == dst]
        p["destination_bits"] = int(np.bitwise_or.reduce(zd[:, 3].astype(int)))
    else:
        p["destination_bits"] = None
    fe, fc, fp = X.get("fav", (np.zeros(0, int), np.zeros(0, int), np.zeros(0)))
    mn = [float(v) for v, cc in zip(fp, fc) if cc <= q and close < v < T]   # ordinary fractal highs: diagnostic
    p["minor_level_diag"] = min(mn) if mn else None
    p["room_R"] = (dst - anchor) / rho if (dst is not None and rho > 0) else None
    caps = {"entry_allowance": close + P_P["entry_ext_frac_rho"] * rho}
    if dst is not None:
        caps["destination"] = (dst + stop) / 2
    p["caps"] = caps
    p["cap"] = min(caps.values())
    p["cap_binding"] = min(caps, key=caps.get)
    p["former_c1_cap"] = (T + stop) / 2                           # diagnostic only (= anchor)
    p["max_entry_risk"] = p["cap"] - stop
    p["planned_RR"] = (T - anchor) / rho if rho > 0 else np.nan
    p["RR_at_cap"] = (T - p["cap"]) / (p["cap"] - stop) if p["cap"] > stop else np.nan
    rr = P_P["recorded_only"]
    p["flag_natural_gt_1atr"] = bool(close - stop > rr["natural_gt_1atr"] * a)
    p["flag_floor"] = bool(close - stop >= max(rr["floor_atr"] * a, rr["floor_usd"]))
    p["flag_cap"] = bool(rho <= rr["cap_atr"] * a)
    return p


# ===================================================================== horizon availability (R-HZN)
def horizon_sessions(X, q, horizon):
    sid = int(X["sid15"][q])
    need = 1 if horizon == "intraday" else P_K["swing_sessions"]
    last = sid + need - 1
    if last >= len(X["m"]["flat"]):
        return sid, last, "beyond_data_end"
    if not all(X["sess_ok"][sid:last + 1]):
        return sid, last, "masked_session_in_horizon"
    return sid, last, None


# ===================================================================== diagnostics (never read by a gate)
def ema_record(X, q):
    r = {}
    for tf in ("1h", "4h"):
        e = X["ema"][tf]
        for key in ("avail", "src_end", "loose", "broad", "broad_prev", "mom", "cross", "cross_ts", "new_event",
                    "last_cross_dir", "last_cross_ts"):
            v = e[key][q]
            r[f"ema{tf}_{key}"] = v.item() if hasattr(v, "item") else v
    return r


def diag6(X, o, q, er):
    comp = {"st1h_with": int(X["st1h"][q] == 1), "al1h_with": int(X["al1h"][q] == 1),
            "broad1h_with": int(er["ema1h_broad"] == 1), "broad4h_with": int(er["ema4h_broad"] == 1),
            "level_strength_ge3": int(o["strength"] >= 3), "break_body_ge_0p6": int(o["break_body"] >= 0.6)}
    out = {f"diag6_{k}": v for k, v in comp.items()}
    out["diag6_points"] = int(sum(comp.values()))
    return out


def apv1_grade(X, o, q, p, mandatory_ok):
    """APv1 B-pathway diagnostic score (apv1.score, pathway "B") mapped to the revised setup; see SPEC §9.
    Uses apv1._cat, apv1.candle, apv1.grade_of and the frozen APv1 scoring constants read-only."""
    SC = Q.P_SC
    obs, miss = {}, []

    def ob(name, fn):
        v = fn()
        if v is None:
            miss.append(name)
        obs[name] = v
        return v
    H, L, C, O = X["H"], X["L"], X["C"], X["O"]
    k = o["k"]
    a = X["A"][q]
    m1 = (X["ema"]["1h"]["mom"][q] == 1) if X["ema"]["1h"]["avail"][q] else None
    m4 = (X["ema"]["4h"]["mom"][q] == 1) if X["ema"]["4h"]["avail"][q] else None
    st1, st4 = X["st1h"][q], X["st4h"][q]
    c1 = ob("ctx_o1_htf_structure", lambda: bool(st1 == 1 or (st1 == 0 and st4 == 1)))
    c2 = ob("ctx_o2_htf_momentum", lambda: None if (m1 is None and m4 is None) else bool(m1) or bool(m4))
    cs = ob("ctx_s_1h_4h_structure", lambda: bool(st1 == 1 and st4 == 1))
    ext, conf, px = X["sup"]
    lat = [i for i in range(len(ext)) if conf[i] <= k and k - P_S["swing_window_bars"] <= ext[i] < k]
    i = max(lat, key=lambda i: (ext[i], conf[i])) if lat else None
    s1 = ob("str_o1_boundary", lambda: bool(o["strength"] >= SC["boundary_strength"] or o["kind"] == "trendline"))
    s2 = ob("str_o2_prebreak_swing_intact",
            lambda: bool(i is not None and L[int(ext[i]) + 1:q + 1].min() > px[i]))
    ss = ob("str_s_boundary_strength3", lambda: bool(o["strength"] >= SC["boundary_strength"]))
    bc = Q.candle(O[k], H[k], L[k], C[k])
    p1 = ob("pa_o1_break_body0.3", lambda: None if bc is None else bool(bc["body"] >= SC["break_body"] and bc["loc"] >= 0.5))
    p2 = ob("pa_o2_break_wick", lambda: None if bc is None else bool(bc["wick"] <= SC["max_adverse_wick"] + 1e-12))
    ps = ob("pa_s_break_body0.6", lambda: None if bc is None else bool(bc["body"] >= SC["strong_body"] and bc["loc"] >= 0.5))
    tc = Q.candle(O[q], H[q], L[q], C[q])                          # the completed 15m confirmation candle
    ex = p["anchor"] - o["T"]
    fav = None if tc is None else bool(tc["loc"] >= 0.5)
    es = ob("ent_s_fav_close_ext_0.25rho", lambda: None if fav is None else bool(fav and ex <= SC["ext_rho_strong"] * p["rho"]))
    e1 = ob("ent_o1_acceptance", lambda: bool(q > k and (C[k + 1:q + 1] > o["edge"]).any()))
    e2 = ob("ent_o2_timely", lambda: bool((q - k) <= SC["timely_bars"]["B"]))
    rr = p["room_R"]
    x1 = ob("eco_o1_rr1.25", lambda: None if (rr is None or not p["stop_below_close"]) else bool(rr >= SC["rr_obs"]))
    x2 = ob("eco_o2_ext_0.25atr", lambda: bool(ex <= SC["ext_atr"] * a))
    xs = ob("eco_s_rr1.5_cost0.05", lambda: None if (rr is None or not p["stop_below_close"])
            else bool(rr >= SC["rr_strong"] and p["est_cost_R"] <= SC["cost_strong_R"]))
    cats = {"context": Q._cat(c1, c2, cs), "structure": Q._cat(s1, s2, ss), "price_action": Q._cat(p1, p2, ps),
            "entry": Q._cat(e1, e2, es), "economic": Q._cat(x1, x2, xs)}
    total = int(sum(cats.values()))
    return {"apv1_score": total, "apv1_cats": cats, "apv1_obs": obs, "apv1_missing": miss,
            "apv1_grade": Q.grade_of(total, mandatory_ok)}


# ===================================================================== decisions (OD-6, OD-7, OD-11)
def decision_bars(X, o):
    if o["status"] != "active":
        return range(0)
    return range(o["k"] + 1, o["b_last"] + 1)


def evaluate(X, o, q):
    """Every mandatory requirement for both independently constructed horizon plans at bar q."""
    C, H, L = X["C"], X["H"], X["L"]
    r = {"lineage": o["id"], "sym": o["sym"], "d": o["d"], "k": o["k"], "q": q, "t": int(X["t15"][q]),
         "session": X["sess15"][q], "T_confirm": o["T"], "predecessor": o["predecessor"],
         "final_2h": final_two_hours(X, q), "close": float(C[q])}
    r["mask_ok"] = bool(X["mask"][o["k"]] and X["mask"][q - 1] and X["mask"][q])
    r["confirmed"] = bool(C[q] > o["T"])
    cc = candle(X["O"][q], H[q], L[q], C[q])
    r["confirm_loc"] = cc["close_loc"]
    r["clock_ok"] = clock_ok(X, q)
    r["break_safeguard"] = o["break_safeguard"]
    r["confirm_safeguard"] = bool(cc["close_loc"] > P_C["confirm_candle_min_close_loc_exclusive"])
    gate = None
    for flag, why in (("mask_ok", "masked_session"), ("confirmed", "not_confirmed"),
                      ("clock_ok", "outside_decision_window"), ("break_safeguard", "break_candle_safeguard"),
                      ("confirm_safeguard", "confirm_candle_safeguard")):
        if not r[flag]:
            gate = why
            break
    prot = X["prot"][q]
    r["prot"] = float(prot) if np.isfinite(prot) else None
    r["prot_id"] = int(X["prot_id"][q])
    r["swing_thesis"] = bool(X["st1h"][q] == 1 and np.isfinite(prot) and prot < C[q])
    er = ema_record(X, q)
    r.update(er)
    r.update(diag6(X, o, q, er))
    r["plans"] = {}
    for h in HORIZONS:
        st = horizon_stop(X, o["k"], q, h)
        p = plan(X, q, st["stop"], h) if st is not None else {"horizon": h}
        for key in ("source", "rule", "ref_id", "activation_ts", "activation_atr"):
            p[f"stop_{key}"] = None if st is None else st.get(key)
        p["stop_point"] = None if st is None else st["px"]
        p["stop_latest_failed_after_break"] = None if st is None else st.get("latest_failed_after_break")
        p["stop_superseded"] = None if st is None else st.get("superseded")
        hz = horizon_sessions(X, q, h)
        p["horizon_first_sid"], p["horizon_last_sid"], p["horizon_issue"] = hz
        reason = gate
        if reason is None and h == "swing" and not r["swing_thesis"]:
            reason = "swing_thesis_absent"
        if reason is None and st is None:
            reason = "stop_unassessable"
        if reason is None and hz[2] is not None:
            reason = "horizon_unavailable"
        kind = "gate" if reason else None
        if reason is None:
            if not p["stop_below_close"]:
                reason = "stop_not_below_close"
            elif not p["economics_ok"]:
                reason = "economics_cost_gt_0p10R"
            elif not p["obstacle_ok"]:
                reason = "significant_obstacle_inside_1R"
            kind = "temporary_rejection" if reason else "ok"
        p["status"], p["reason"] = kind, reason
        if st is not None:
            p.update(apv1_grade(X, o, q, p, kind == "ok"))
        r["plans"][h] = p
    return r


# ===================================================================== exits (OD-1, OD-13, OD-14)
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
            return min(k, end), {"signal": "protected_1h_invalidation", "signal_h1_end": int(X["h1_end"][j]),
                                 "ref": float(rv), "h1_close": float(X["h1_C"][j])}
    return None, None


def al15_exit_minute(X, e, end):
    """Benchmark management (model.evaluate_exit): first completed 15m bar after the fill with adverse loose al15."""
    m, t15 = X["m"], X["t15"]
    first = int(np.searchsorted(t15, m["t"][e], "right"))
    last = int(np.searchsorted(t15, m["t"][end], "left"))
    adv = np.flatnonzero(X["al15"][first:last] == -1)
    if not len(adv):
        return None, None
    k = min(end, int(np.searchsorted(m["t"], t15[first + adv[0]] + MIN, "left")))
    return k, {"signal": "ema_al15_exit", "signal_bar_end": int(t15[first + adv[0]])}


def run_exit(m, e, end, fill, stop, target, sched, sched_label, Cn):
    """Precedence per minute: stop gap, capped target gap, scheduled market exit, deadline, stop (stop-first),
    target. sched: minute index of a scheduled exit (< end) or None."""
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


def excursions(m, e, x, why, fill, stop, target, rho, through=None):
    """Conservative excursion bounds from the fill to the exit (never after it). Open-priced exits are exact
    (ranges of minutes e..x-1 plus the exit minute's open). Intrabar stop/target exits: the exit minute's
    other extreme has unknown order, so it bounds the excursion from above only."""
    hi, lo = fill, fill
    if x > e:
        hi = max(hi, float(m["high"][e:x].max()))
        lo = min(lo, float(m["low"][e:x].min()))
    if why == "stop":
        lo = min(lo, stop)
        b = {"mfe_lo": hi, "mfe_hi": max(hi, float(m["high"][x])), "mae_lo": lo, "mae_hi": lo, "exact": False}
    elif why == "target":
        hi = max(hi, target if through is None else through)  # the fill required a trade at T + trade-through
        b = {"mfe_lo": hi, "mfe_hi": hi, "mae_lo": lo, "mae_hi": min(lo, float(m["low"][x])), "exact": False}
    else:
        op = float(m["open"][x])
        hi, lo = max(hi, op), min(lo, op)
        b = {"mfe_lo": hi, "mfe_hi": hi, "mae_lo": lo, "mae_hi": lo, "exact": True}
    return {"mfe_R_lo": (b["mfe_lo"] - fill) / rho, "mfe_R_hi": (b["mfe_hi"] - fill) / rho,
            "mae_R_lo": (fill - b["mae_lo"]) / rho, "mae_R_hi": (fill - b["mae_hi"]) / rho,
            "excursion_exact": b["exact"]}


def det_log(MT, t_fill, t_exit, fn=2):
    """OD-4 deterioration diagnostics (amendment §8), fill to actual exit. Never an exit.
    latest favourable swing F is tracked separately from the frozen reference of an active warning."""
    e, H, L, C, st = MT["end"], MT["H"], MT["L"], MT["C"], MT["start"]
    b0 = int(np.searchsorted(e, t_fill, "right"))
    b1 = int(np.searchsorted(e, t_exit, "right"))           # bars completed by the exit minute only
    favs, sups = MT["fav"], MT["sup"]
    F_px, F_conf, warn, ev = None, None, None, []
    for bb in range(b0, b1):
        p = int(np.searchsorted(favs, bb - fn, "left"))
        if p < len(favs) and favs[p] == bb - fn and st[favs[p]] >= t_fill:
            F_px, F_conf = float(H[favs[p]]), bb
            ev.append({"kind": "favourable_swing_confirmed", "ts": int(e[bb]), "price": F_px,
                       "warning_active": warn is not None})
        if warn is not None:
            if C[bb] > warn["ref"]:
                ev.append({"kind": "warning_recovered", "ts": int(e[bb]), "ref": warn["ref"], "price": float(C[bb]),
                           "warning_ts": warn["ts"]})
                warn = None
            elif not warn["broke"]:
                ps = int(np.searchsorted(sups, bb - fn, "right")) - 1
                if ps >= 0 and C[bb] < L[sups[ps]]:
                    warn["broke"] = True
                    ev.append({"kind": "supporting_break", "ts": int(e[bb]), "ref": warn["ref"], "price": float(C[bb]),
                               "support": float(L[sups[ps]])})
            continue
        if F_px is not None and bb > F_conf and H[bb] >= F_px and C[bb] < F_px:
            warn = {"ref": F_px, "ts": int(e[bb]), "broke": False}
            ev.append({"kind": "failed_expansion_warning", "ts": int(e[bb]), "ref": F_px, "price": float(C[bb])})
    return ev


def manage(X, r, horizon, e, fill, mode, Cn):
    """Exit for one fill under `structural` (OD-14) or `benchmark` management (same entry and horizon)."""
    m, p = X["m"], r["plans"][horizon]
    end = int(m["flat"][p["horizon_last_sid"]])
    if not (e < end < len(m["t"])):
        return {"status": "no_horizon"}
    if mode == "structural":
        sched, info = protected_exit_minute(X, r["q"], e, end)
        label = "protected_1h_invalidation"
    else:
        (sched, info), label = al15_exit_minute(X, e, end), "ema_al15_exit"
    x, px, why = run_exit(m, e, end, fill, p["stop"], p["target"], sched, label, Cn)
    rho, act = p["rho"], fill - p["stop"]
    if info is not None:
        known = info.get("signal_h1_end", info.get("signal_bar_end"))
        if known > int(m["t"][x]):          # signal completed after the actual exit: post-exit data, not recorded
            info = None
        else:
            info = {**info, "scheduled_minute_ns": int(m["t"][sched]), "executed": why == label}
    net = lambda c: (px - fill - c) / rho
    out = {"status": "filled", "mode": mode, "horizon": horizon, "e": e, "fill": fill, "fill_ns": int(m["t"][e]),
           "x": x, "exit": px, "exit_ns": int(m["t"][x]), "why": why, "exit_cause": why,
           "deadline_ns": int(m["t"][end]), "scheduled_signal": info,
           "stop": p["stop"], "target": p["target"], "planned_risk": rho, "max_entry_risk": p["max_entry_risk"],
           "actual_risk": act, "planned_RR": p["planned_RR"], "RR_at_cap": p["RR_at_cap"],
           "actual_RR": (p["target"] - fill) / act if act > 0 else np.nan,
           "actual_RR_below_1": bool(act > 0 and (p["target"] - fill) / act < 1 - EPS),
           "would_fill_under_former_c1": bool(fill <= p["former_c1_cap"] + EPS), "cap_binding": p["cap_binding"],
           "gross_R": (px - fill) / rho, "net_R_stress": net(Cn.stress_round_trip_per_share),
           "net_R_base": net(Cn.base_round_trip_per_share),
           "net_actual_risk_R": (px - fill - Cn.stress_round_trip_per_share) / act if act > 0 else np.nan,
           "net_exposure_R": (px - fill - Cn.stress_round_trip_per_share) / p["max_entry_risk"],
           "hold_min": int((m["t"][x] - m["t"][e]) // MIN),
           "quantity_recorded": SPEC["portfolio"]["quantity_recorded"][horizon], "risk_weight_R": 1.0}
    out.update(excursions(m, e, x, why, fill, p["stop"], p["target"], rho,
                          p["target"] + Cn.target_trade_through_per_share))
    out["entry_risk_weight"] = act / p["max_entry_risk"] if p["max_entry_risk"] > 0 else np.nan
    mt = X["MT"].get("5m" if horizon == "intraday" else "15m") if X.get("MT") else None
    out["deterioration_events"] = det_log(mt, out["fill_ns"], out["exit_ns"]) if mt is not None else []
    return out


def submit(X, r, horizon, Cn):
    """One order: 1-minute latency, the pre-submission cap, conservative cancellation (model.arrival)."""
    due = r["t"] + Cn.entry_latency_minutes * MIN
    e, raw, why = F.arrival(X["m"], due, r["session"], r["plans"][horizon]["cap"], Cn.entry_slippage_per_share)
    if why:
        return None, raw, ("cancelled_above_cap" if why == "opening_price_outside_limit" else why)
    return e, raw, None


# ===================================================================== attempt log (amendment §4)
class Attempts:
    """Per-lineage attempt history: no consumption by rejection or cancellation; every row re-qualifies."""

    def __init__(self):
        self.n, self.last_reject, self.last_cancel, self.prev = 0, None, None, None

    def reject(self, why):
        self.last_reject = why

    def state(self):
        return {"attempts_before": self.n, "previous_rejection": self.last_reject,
                "previous_cancellation": self.last_cancel}

    def record(self, r, p, row):
        self.n += 1
        row.update(attempt=self.n, previous_rejection=self.last_reject, previous_cancellation=self.last_cancel)
        cur = {"close": r["close"], "stop": p["stop"], "target": p["target"], "cap": p["cap"]}
        for key, v in cur.items():
            row[f"change_{key}"] = None if self.prev is None else v - self.prev[key]
        self.prev = cur

    def cancel(self, why):
        self.last_cancel = why


DIAG_PLAN = ("stop_source", "stop_rule", "stop_ref_id", "stop_point", "stop_activation_ts", "stop_activation_atr",
             "stop_latest_failed_after_break", "stop", "anchor", "target", "rho", "cap", "cap_binding",
             "former_c1_cap", "max_entry_risk", "planned_RR", "RR_at_cap", "est_cost_R", "economics_ok",
             "stop_below_close", "obstacle", "obstacle_strength", "obstacle_bits", "obstacle_room_R", "obstacle_ok",
             "destination", "destination_bits", "room_R", "minor_level_diag", "horizon_first_sid",
             "horizon_last_sid", "horizon_issue", "status", "reason", "apv1_score", "apv1_grade")
DIAG_DECISION = ("final_2h", "close", "mask_ok", "confirmed", "confirm_loc", "clock_ok", "break_safeguard",
                 "confirm_safeguard", "swing_thesis", "prot", "prot_id", "diag6_points")


def decision_record(X, o, r, horizon, att):
    """Decision-time evidence for every decision row (amendment rev. 3 section 10). Fields that do not exist for
    this decision (e.g. no stop, so no plan) are None: never fabricated."""
    p = r["plans"][horizon] if horizon else {}
    rec = {"lineage": o["id"], "sym": o["sym"], "d": o["d"], "k": o["k"], "q": r["q"], "t": r["t"],
           "t_recognized": o["t_recognized"], "level": o["edge"], "level_kind": o["kind"],
           "level_strength": o["strength"], "T_confirm": o["T"], "predecessor": o["predecessor"],
           "break_body": o["break_body"], "break_loc": o["break_loc"], "horizon": horizon}
    rec.update({k: r.get(k) for k in DIAG_DECISION})
    rec.update({f"plan_{k}": p.get(k) for k in DIAG_PLAN})
    rec.update({k: v for k, v in r.items() if k.startswith("ema")})
    rec.update(att.state())
    return rec


def _lifecycle_row(o, book):
    end = {"invalidated": "structural_invalidation", "expired": "expiration", "retest_transition": "retest_transition",
           "masked_boundary": "masked_boundary"}.get(o["end"], o["end"])
    return {"lineage": o["id"], "sym": o["sym"], "d": o["d"], "book": book, "q": o["end_j"], "category": "lifecycle_end",
            "state": end, "t_recognized": o.get("t_recognized")}


def _trade(r, p, t, lineage):
    base = {k: v for k, v in r.items() if k != "plans"}
    plan_fields = {f"plan_{k}": v for k, v in p.items()
                   if k not in ("apv1_obs", "apv1_missing", "caps", "apv1_cats", "stop_superseded")}
    return {**base, **plan_fields, "plan_caps": p["caps"], "apv1_cats": p.get("apv1_cats"),
            "apv1_obs": p.get("apv1_obs"), **t, "lineage": lineage}


def equivalent_open_position(o, positions, t, a):
    """Rev. 3 section 5: a re-break of an equivalent level (|edge difference| <= 0.25 ATR at k) while a position
    taken on an earlier lineage of that level is still open at decision time t (fill <= t < exit). Uses only
    positions whose fill and exit are known at t. Returns that lineage id or None."""
    for lid, (edge, f_ns, x_ns) in positions.items():
        if lid != o["id"] and abs(o["edge"] - edge) <= P_R["duplicate_level_atr"] * a and f_ns <= t < x_ns:
            return lid
    return None


# ===================================================================== books (OD-11; rev. 3 sections 5, 10)
def setup_book(X, opps, horizon, Cn, mode="structural"):
    """Every lineage evaluated independently for one horizon: no capacity, no frequency cap. One fill per lineage;
    a re-break waits (per bar) while an equivalent earlier position of this book is open; a genuinely new breakout
    after that position closed is evaluated on its own merits."""
    rows, trades, positions = [], [], {}
    for o in opps:
        if o["status"] != "active":
            rows.append({"lineage": o["id"], "sym": o["sym"], "d": o["d"], "book": horizon, "q": o["k"],
                         "t_recognized": o.get("t_recognized"), "category": "recognition", "state": o["status"],
                         "duplicate_of": o.get("duplicate_of")})
            continue
        att, filled = Attempts(), False
        for q in decision_bars(X, o):
            r = evaluate(X, o, q)
            p = r["plans"][horizon]
            row = {**decision_record(X, o, r, horizon, att), "book": horizon, "category": p["status"],
                   "state": p["reason"] or "submitted"}
            rows.append(row)
            if p["status"] == "gate":
                continue
            if p["status"] == "temporary_rejection":
                att.reject(p["reason"])
                continue
            blk = equivalent_open_position(o, positions, r["t"], X["A"][o["k"]])
            if blk is not None:
                row.update(category="position_block", state="equivalent_position_open", blocking_lineage=blk)
                continue
            att.record(r, p, row)
            e, raw, why = submit(X, r, horizon, Cn)
            row["arrival_open"] = raw
            if e is None:
                row.update(category="cancellation", state=why)
                att.cancel(why)
                continue
            t = manage(X, r, horizon, e, raw + Cn.entry_slippage_per_share, mode, Cn)
            row.update(category="filled" if t["status"] == "filled" else "no_horizon", state=t["status"])
            if t["status"] == "filled":
                trades.append({**_trade(r, p, t, o["id"]), "attempt": row["attempt"], "level": o["edge"]})
                positions[o["id"]] = (o["edge"], t["fill_ns"], t["exit_ns"])
                filled = True
                break
        if not filled:
            rows.append(_lifecycle_row(o, horizon))
    return rows, trades


def portfolio(ctxs, opps_by, Cn, mode="structural"):
    """Capacity-aware portfolio over all instruments and both sides; one plan and one fill per lineage."""
    ev = []
    for key, X in ctxs.items():
        for o in opps_by[key]:
            if o["status"] != "active":
                continue
            for q in decision_bars(X, o):
                ev.append((int(X["t15"][q]), o["sym"], o["id"], key, o, q))
    ev.sort(key=lambda z: z[:3])
    rows, trades, filled, active, repeated, att = [], [], set(), {}, {}, {}
    positions = {}
    dup = SPEC["portfolio"]["duplicate_minutes"] * MIN
    for t, sym, oid, key, o, q in ev:
        X = ctxs[key]
        active = {s: x for s, x in active.items() if x > t}
        a = att.setdefault(oid, Attempts())
        if oid in filled:
            rows.append({"lineage": oid, "q": q, "t": t, "sym": sym, "d": o["d"], "book": "portfolio",
                         "category": "lineage_closed", "state": "lineage_already_filled"})
            continue
        r = evaluate(X, o, q)
        order = ["swing", "intraday"] if r["final_2h"] else ["intraday", "swing"]
        pick = next((h for h in order if r["plans"][h]["status"] == "ok"), None)
        if pick is None:
            tmp = [h for h in order if r["plans"][h]["status"] == "temporary_rejection"]
            h0 = tmp[0] if tmp else order[0]
            row = {**decision_record(X, o, r, h0, a), "book": "portfolio", "priority": order[0],
                   "category": r["plans"][h0]["status"], "state": r["plans"][h0]["reason"]}
            rows.append(row)
            if tmp:
                a.reject(r["plans"][h0]["reason"])
            continue
        p = r["plans"][pick]
        row = {**decision_record(X, o, r, pick, a), "book": "portfolio", "priority": order[0]}
        rows.append(row)
        blk = equivalent_open_position(o, positions, t, X["A"][o["k"]])
        if blk is not None:
            row.update(category="position_block", state="equivalent_position_open", blocking_lineage=blk)
            continue
        if t - repeated.get((sym, o["d"]), -dup) < dup:
            row.update(category="submission_spacing", state="submission_duplicate")
            continue
        if sym in active or len(active) >= SPEC["portfolio"]["max_total"]:
            row.update(category="capacity_block", state="capacity_blocked",
                       open_positions=sorted(active), instrument_open=sym in active)
            continue
        repeated[(sym, o["d"])] = t
        a.record(r, p, row)
        e, raw, why = submit(X, r, pick, Cn)
        row["arrival_open"] = raw
        if e is None:
            row.update(category="cancellation", state=why)
            a.cancel(why)
            continue
        tr = manage(X, r, pick, e, raw + Cn.entry_slippage_per_share, mode, Cn)
        row.update(category="filled" if tr["status"] == "filled" else "no_horizon", state=tr["status"])
        if tr["status"] == "filled":
            active[sym] = tr["exit_ns"]
            filled.add(oid)
            positions[oid] = (o["edge"], tr["fill_ns"], tr["exit_ns"])
            trades.append({**_trade(r, p, tr, oid), "attempt": row["attempt"], "level": o["edge"]})
    return rows, trades


def same_entry_comparison(X, trades, Cn):
    """Comparisons 2 and 3: identical fills (timestamp, price, stop, target, horizon) under both managements."""
    out = []
    for tr in trades:
        h = tr["horizon"]
        r = {"q": tr["q"], "plans": {h: {"stop": tr["stop"], "target": tr["target"], "rho": tr["planned_risk"],
                                         "max_entry_risk": tr["max_entry_risk"], "planned_RR": tr["planned_RR"],
                                         "RR_at_cap": tr["RR_at_cap"], "former_c1_cap": tr["plan_former_c1_cap"],
                                         "cap_binding": tr["cap_binding"],
                                         "horizon_last_sid": tr["plan_horizon_last_sid"]}}}
        a = manage(X, r, h, tr["e"], tr["fill"], "benchmark", Cn)
        b = manage(X, r, h, tr["e"], tr["fill"], "structural", Cn)
        out.append({"lineage": tr["lineage"], "sym": tr["sym"], "d": tr["d"], "fill_ns": tr["fill_ns"],
                    "fill": tr["fill"], "horizon": h, "stop": tr["stop"], "target": tr["target"],
                    "planned_risk": tr["planned_risk"], "max_entry_risk": tr["max_entry_risk"],
                    **{f"{lab}_{k}": z.get(src) for lab, z in (("benchmark", a), ("structural", b))
                       for k, src in (("why", "why"), ("exit", "exit"), ("exit_ns", "exit_ns"), ("net_R", "net_R_stress"),
                                      ("net_R_base", "net_R_base"), ("gross_R", "gross_R"), ("hold_min", "hold_min"),
                                      ("net_exposure_R", "net_exposure_R"), ("mfe_R_lo", "mfe_R_lo"),
                                      ("mae_R_hi", "mae_R_hi"))}})
    return out
