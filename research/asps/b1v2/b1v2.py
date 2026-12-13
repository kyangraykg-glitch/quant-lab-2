"""Revised B1 V2 engine (frozen specification: spec.json, FROZEN_SPEC.md; review: REVIEW.md).

Setup A   original B1 immediate breakout: the frozen model.confirmed() intents with fam A / note immediate.
Setup B   redesigned bullish continuation: 15m impulse/correction lifecycle, 5m recovery trigger on a fresh
          break of a meaningful internal correction swing high. Pure array functions (recognize_b,
          decide_b) so synthetic worlds can drive them directly.
replay    the frozen model.replay, copied to accept external intents and a per-pathway plan; asserted
          identical to capped.replay_capped for Setup A intents (test_b1v2 / check_setup_a).
Every decision uses bars whose end is at or before the decision time only."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

import model as F
from capped import capped_plan
from lab5.structure.common import fractal_idx
from strategy import engine_v2 as V

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "spec.json").read_text())
MIN = F.MIN
LOOKBACK = 26                 # spec setup_B.identification.lookback_bars (B1 Family B leg lookback)
WINDOW = 30                   # spec setup_B.lifecycle.window_bars (B1 Family B window)
REF_MIN_ATR = 0.5             # spec setup_B.recovery_reference.meaningful
EXT_ATR = 0.5                 # spec setup_B.trigger.extension (B1 max_extension_atr)
FRACTAL_N = 2                 # S0 fractal rule, n = 2 (B1 internal fractals)
SUPPORT_TOL_ATR = 0.25        # diagnostics only: support interaction tolerance


# ===================================================================== data preparation
def prepare(dev):
    """reconcile.prepare, unchanged in every computed value, additionally keeping the 5m bars."""
    from lab5 import config, data
    from scripts import strategy_v2 as S, strategy_v3 as S3
    from strategy import engine as G
    R, R3, c = S.rules(), S3.rules3(), config.load()
    c._d["periods"]["dev_end"] = "2021-12-31"
    sess = data.dev_sessions(c)
    reserved = pd.DatetimeIndex(pd.read_csv(dev / "replay_reserved_sessions_2016_2021.csv").session)
    P, FIVE = {}, {}
    for sym in R["instruments"]:
        paths = sorted((dev / "data/cache/lab5").glob(f"{sym}_sip_split_1m_*.csv.gz"))
        if [p.name.rsplit("_", 1)[-1] for p in paths] != [f"{y}.csv.gz" for y in range(2016, 2022)]:
            raise ValueError("Development minute files must cover exactly 2016-2021")
        x = pd.concat([pd.read_csv(p, index_col="start", float_precision="round_trip") for p in paths])
        x.index = pd.to_datetime(x.index, utc=True)
        x = x.sort_index()
        x = x[~x.index.duplicated()]
        x = x[x.index + pd.Timedelta(minutes=1) <= sess.close.iloc[-1]]
        bars = data.build_bars(c, x, sess)
        X = V.context(R, c, bars, sess)
        mask = S.allowed_mask(R, X, [2016, 2021], sess, reserved)
        mask &= ~pd.DatetimeIndex(X["cx"]["session"]).isin(sess.index[-R["session"]["swing_sessions"]:])
        P[sym] = (X, G.minute_arrays(bars, sess, R), V.opportunities(R, X), mask)
        FIVE[sym] = five_arrays(X, bars)
    return R, R3, P, FIVE, reserved


def five_arrays(X, bars):
    b5, b15 = bars["5m"], bars["15m"]
    cx = X["cx"]
    hi5, _ = fractal_idx(b5, FRACTAL_N)
    end5 = V._ns(b5["end"])
    t15 = cx["t"].to_numpy()
    if not np.array_equal(V._ns(b15["end"]), t15):
        raise AssertionError("15m bar ends differ from the context")
    et = pd.DatetimeIndex(b5["end"]).tz_convert("America/New_York")
    x5 = X["x5"]
    if not np.array_equal(x5["end"], end5):
        raise AssertionError("5m EMA arrays are not aligned with the 5m bars")
    return {"end5": end5, "start5": V._ns(b5.index), "O5": b5["open"].to_numpy(float),
            "H5": b5["high"].to_numpy(float), "L5": b5["low"].to_numpy(float), "C5": b5["close"].to_numpy(float),
            "hi5": np.sort(hi5), "min5": (et.hour * 60 + et.minute).to_numpy(),
            "q5": np.searchsorted(t15, end5, "right") - 1, "qq5": np.searchsorted(t15, end5, "left"),
            "start15": V._ns(b15.index), "e5": x5["e5"], "e9": x5["e9"], "e20": x5["e20"], "warm5": x5["warm"]}


def arrays15(X, mask):
    cx = X["cx"]
    fe, fc, fp = X["frac"][1]
    le, lc, lp = X["frac"][-1]
    return {"t15": cx["t"].to_numpy(), "H": cx["H"].to_numpy(float), "L": cx["L"].to_numpy(float),
            "C": cx["C"].to_numpy(float), "O": cx["O"].to_numpy(float), "A": cx["A"].to_numpy(float),
            "st1h": cx["st1h"].to_numpy(), "al1h": cx["al1h"].to_numpy(int), "st4h": cx["st4h"].to_numpy(),
            "lo1h": cx["lo1h"].to_numpy(float), "last15": cx["last"].to_numpy(bool), "mask": np.asarray(mask, bool),
            "fe": np.asarray(fe, int), "fc": np.asarray(fc, int), "fp": np.asarray(fp, float),
            "le": np.asarray(le, int), "lc": np.asarray(lc, int), "lp": np.asarray(lp, float),
            "al15": cx["al15"].to_numpy(int), "st15": cx["st15"].to_numpy(), "dir15": cx["dir15"].to_numpy(int),
            "e20_15": cx["e20"].to_numpy(float), "session": cx["session"].to_numpy(),
            "tl_rise": np.asarray(X["tl"][-1], float)}


# ===================================================================== Setup A
def intents_a(R, R3, P):
    """Frozen model.confirmed() rows, immediate breakouts only. Returns (intents, pre-replay events)."""
    events = []
    rows = F.confirmed(R, R3, P, True, events)
    keep = [{**r, "setup": "A"} for r in rows if r["fam"] == "A" and r["setup_note"] == "immediate"]
    pre = [e for e in events if e.get("fam") == "A"]
    return keep, pre


# ===================================================================== Setup B: 15m recognition
def recognize_b(a):
    """Identified continuation opportunities (spec setup_B.identification) with their 15m lifecycle end."""
    H, L, C, n = a["H"], a["L"], a["C"], len(a["C"])
    fe, fc, fp = a["fe"], a["fc"], a["fp"]
    found = []
    for idx, (i0, c0, P0) in enumerate(zip(fe, fc, fp)):
        i0, c0 = int(i0), int(c0)
        if c0 >= n or i0 < LOOKBACK or not a["mask"][c0]:      # period clause belongs to identification
            continue
        if P0 != H[i0 - LOOKBACK:i0 + 1].max():
            continue
        if not (a["st1h"][c0] == "bullish" and a["al1h"][c0] != -1):
            continue
        o = i0 - LOOKBACK + int(np.argmin(L[i0 - LOOKBACK:i0 + 1]))
        if o >= i0:
            continue
        k = int(np.searchsorted(fc, o, "right")) - 1          # latest 15m fractal high confirmed at or before o
        if k < 0 or not P0 > fp[k]:
            continue
        found.append({"i0": i0, "c0": c0, "P0": float(P0), "o": o, "O_low": float(L[o]),
                      "prior_high": float(fp[k]), "prior_i": int(fe[k])})
    for cur, nxt in zip(found, found[1:] + [None]):
        i0, c0, P0 = cur["i0"], cur["c0"], cur["P0"]
        last_j = min(i0 + WINDOW, n - 1)
        end_j, end = None, "expired"
        for j in range(c0, last_j + 1):
            if C[j] > P0:
                end_j, end = j, "completed"
                break
            if a["st1h"][j] != "bullish":
                end_j, end = j, "invalidated: 1h structure"
                break
        if nxt is not None and nxt["c0"] <= (end_j if end_j is not None else last_j):
            end_j, end = nxt["c0"], "superseded"
        cur.update(end_j=end_j, end=end, last_j=last_j)
    return found


# ===================================================================== Setup B: 5m decisions
def _reference(f, a, o, b, ext_b, cl, q):
    """Latest confirmed 5m fractal high inside the active correction that is meaningful. -> (v, n_candidates)"""
    hi5, H5 = f["hi5"], f["H5"]
    lim = REF_MIN_ATR * a["A"][q]
    p = int(np.searchsorted(hi5, ext_b, "left"))           # pivots with v < ext_b
    n_cand = 0
    best = None
    while p > 0:
        v = int(hi5[p - 1])
        p -= 1
        if v <= o["p_bar"]:
            break
        if v + FRACTAL_N > b or H5[v] >= o["P0"]:
            continue
        n_cand += 1
        if best is None and H5[v] - cl >= lim:
            best = v
    return best, n_cand


def p_bar_of(f, a, i0, P0):
    s, e = int(np.searchsorted(f["start5"], f["start15"][i0], "left")), int(np.searchsorted(f["end5"], a["t15"][i0], "right"))
    hit = [b for b in range(s, e) if f["H5"][b] == P0]
    return (hit[-1], True) if hit else (e - 1, False)


def decide_b(a, f, opps, sym):
    """Every fresh reference break of every eligible opportunity -> (intents, crossing ledger, opp ledger)."""
    t15, A = a["t15"], a["A"]
    end5, C5, L5 = f["end5"], f["C5"], f["L5"]
    intents, crossings, ledger = [], [], []
    for o in opps:
        oid = f"B+1:{o['i0']}"
        o["p_bar"], o["p_bar_exact"] = p_bar_of(f, a, o["i0"], o["P0"])
        rec = {"instrument": sym, "opp": oid, **{k: o[k] for k in ("i0", "c0", "P0", "o", "O_low", "prior_high", "end")},
               "crossings": 0, "intents": 0, "invalidated_price_t": None}
        stop_t = t15[o["end_j"]] if o["end_j"] is not None else np.iinfo(np.int64).max
        hi_t = t15[o["last_j"]]
        b0 = int(np.searchsorted(end5, t15[o["c0"]], "left"))
        cl, ext_b = np.inf, None
        for b in range(o["p_bar"] + 1, len(end5)):
            tau = end5[b]
            if tau > hi_t or tau >= stop_t:
                break
            q = int(f["q5"][b])
            if L5[b] <= cl:
                cl, ext_b = L5[b], b
            lo1h = a["lo1h"][q]
            if L5[b] <= o["O_low"] or (np.isfinite(lo1h) and L5[b] <= lo1h):
                rec["invalidated_price_t"] = int(tau)
                rec["end"] = "invalidated: impulse origin" if L5[b] <= o["O_low"] else "invalidated: 1h swing low"
                break
            if b < b0:
                continue
            v, ncand = _reference(f, a, o, b, ext_b, cl, q)
            if v is None:
                continue
            T = f["H5"][v]
            if not (C5[b] > T and C5[b - 1] <= T):
                continue
            rec["crossings"] += 1
            qq = int(f["qq5"][b])
            row = {"instrument": sym, "opp": oid, "t": int(tau), "b": b, "q": q, "v": v, "T": float(T), "I": float(cl),
                   "ext_b": ext_b, "close": float(C5[b]), "atr": float(A[q]), "n_candidates": ncand}
            why = None
            if not np.isfinite(A[q]):
                why = "atr unavailable"
            elif C5[b] - T > EXT_ATR * A[q]:
                why = "extended beyond the reference"
            elif qq >= len(t15) or not a["mask"][qq]:
                why = "reserved or out-of-period session"
            elif a["st1h"][q] != "bullish" or a["al1h"][q] == -1:
                why = "1h context not bullish"
            elif a["st4h"][q] == "bearish":
                why = "4h context bearish"
            row["blocked"] = why
            crossings.append(row)
            if why:
                continue
            rec["intents"] += 1
            intents.append({"instrument": sym, "opp": oid, "fam": "B", "setup": "B", "setup_note": "continuation",
                            "j": q, "jd": q, "T": float(T), "I": float(cl), "t": int(tau),
                            "session": a["session"][qq], "trigger_close": float(C5[b]), "atr": float(A[q]),
                            "arm_atr": float(A[q]), "last_bar": bool(a["last15"][qq]),
                            "P0": o["P0"], "b": b, "v": v, "ext_b": ext_b, "i0": o["i0"], "c0": o["c0"],
                            "O_low": o["O_low"], "n_candidates": ncand})
        ledger.append(rec)
    return intents, crossings, ledger


# ===================================================================== plans and replay
def plan_for(r, R, zones, contract):
    """Setup A: capped.capped_plan. Setup B: the same, plus the previous-impulse-high target-room test."""
    plan, reason = capped_plan(R, zones, r["trigger_close"], r["atr"], r["I"], contract)
    if reason or r.get("setup") != "B":
        return plan, reason
    anchor = r["trigger_close"] + contract.entry_limit_tolerance_per_share
    if r["P0"] > r["trigger_close"] and r["P0"] - anchor < plan["risk"]:
        return None, "previous impulse high inside planned 1R"
    return plan, None


def replay(R, P, contract, intents, pre_events=(), portfolio=True):
    """model.replay (corrected=True) with external intents and plan_for; every other line is the frozen code."""
    events = list(pre_events)
    priority = {f: i for i, f in enumerate(R["entry"]["duplicate_priority"])}
    intents = sorted(intents, key=lambda r: (r["t"], priority[r["fam"]], r["instrument"], r["opp"]))
    corrected = True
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
        row = {**r, "corrected_terminal": corrected, "portfolio_limit": portfolio}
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
            plan, reason = plan_for(r, R, X["zones"][r["jd"]], contract)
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
                    xi, exit_price, why = F.evaluate_exit(R, X, m, e, fill, plan, contract)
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
                                  "actual_room_exception": actual_room_reason, "target_R": 1.})
        events.append(row)
    ledger = pd.DataFrame(events)
    for col in ("submitted_ns", "arrival_ns", "fill_ns", "exit_ns"):
        if col in ledger:
            ledger[col] = pd.array([event.get(col) for event in events], dtype="Int64")
    return pd.DataFrame(fills), ledger


def frozen_replay_with(R, R3, P, contract, intents, pre_events, portfolio):
    """The frozen capped replay (capped.replay_capped) with model.confirmed substituted by fixed intents."""
    from types import FunctionType

    def confirmed(R_, R3_, P_, corrected, log):
        log.extend(pre_events)
        return [dict(r) for r in intents]
    g = {**F.replay.__globals__, "price_plan": capped_plan, "confirmed": confirmed}
    engine = FunctionType(F.replay.__code__, g, "replay_capped_fixed", F.replay.__defaults__)
    return engine(R, R3, P, contract, True, portfolio)


# ===================================================================== counterfactual (diagnostic only)
def counterfactual(R, P, contract, r):
    """Hypothetical outcome of one decision ignoring its rejection or cancellation: frozen plan arithmetic,
    fill at the arrival open + 0.02 whatever the cap, frozen exit. None if not measurable."""
    X, m, _, _ = P[r["instrument"]]
    stop = r["I"] - R["risk"]["stop_buffer_atr"] * r["atr"]
    anchor = r["trigger_close"] + contract.entry_limit_tolerance_per_share
    risk = anchor - stop
    if not risk > 0:
        return None
    plan = {"limit": np.inf, "stop": stop, "risk": risk, "target": anchor + risk, "anchor": r["trigger_close"]}
    due = r["t"] + contract.entry_latency_minutes * MIN
    e, raw, reason = F.arrival(m, due, r["session"], np.inf, contract.entry_slippage_per_share)
    if e is None:
        return None
    fill = raw + contract.entry_slippage_per_share
    try:
        xi, px, why = F.evaluate_exit(R, X, m, e, fill, plan, contract)
    except ValueError:
        return None
    return {"cf_R": (px - fill) / risk, "cf_net_R": (px - fill) / risk - contract.stress_round_trip_per_share / risk,
            "cf_why": why, "cf_fill": fill, "cf_risk": risk}
