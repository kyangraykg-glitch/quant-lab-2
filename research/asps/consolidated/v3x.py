"""V3_D / V3_E execution replay (protocol.json defect_handling.V3_D_V3_E).

The strategy is the frozen engine (strategy/engine_v2.run under strategy/engine_v3.applied): recognition, triggers,
displacement, acceptance, structural stop, target choice, +1R exit (M_B), opposing-alignment exit, 3-session horizon,
re-arm and duplicate rules are unchanged. Only the execution layer is replaced, through the engine's own hooks:
  - engine_v3._ORIG['qualify'] (the frozen V2 qualify that engine_v3 wraps) -> qualify(), and
  - engine_v2.simulate -> simulate(),
and, for the terminal-bar fix, opportunity rows are cut at the first terminal decision bar
(execution_foundation.model.terminal semantics with corrected=True).

HIST = the original engine's execution (identity check: must reproduce engine_v2 trade for trade).
CORR = the corrected execution (zero-latency, favourable gap fills, missing slippage and the terminal-bar defect fixed)."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass

import numpy as np
import pandas as pd

MIN = 60 * 10**9


@dataclass(frozen=True)
class Exec:
    latency_min: int          # entry minute = decision + latency
    entry_slip: float
    exit_slip: float          # market, stop and scheduled exits
    trade_through: float      # target fills need this much beyond the target
    cap_target: bool          # favourable fills capped at the target (also at an opening print)
    entry_minute_target: bool # a target can fill in the entry minute
    plan_from_anchor: bool    # stop/risk/target from close + anchor_tol (decision) instead of the fill
    anchor_tol: float
    terminal_fix: bool
    exit_latency_min: int     # opposing-alignment exit: minutes after the 15m close


HIST = Exec(0, 0.0, 0.0, 0.0, False, True, False, 0.0, False, 0)
CORR = Exec(1, 0.02, 0.02, 0.01, True, False, True, 0.02, True, 1)


def terminal(o, q):
    """execution_foundation.model.terminal(o, q, corrected=True)."""
    end = o["end_j"]
    if end is None or not o["end"]:
        return False
    return ((o["end"].startswith("invalid") and q >= end) or (o["end"].startswith("completed:") and q >= end)
            or (o["end"] == "expired" and q > end))


def cut_terminal(opps):
    out = []
    for o in opps:
        rows = []
        for r in o["rows"]:
            if terminal(o, r[0] + 1):
                break
            rows.append(r)
        out.append({**o, "rows": rows})
    return out


def make_qualify(V, X_exec: Exec):
    def qualify(R, X, m, opp, trig, I, mode, allowed):
        """engine_v2.qualify with the entry minute, fill price and plan price set by the execution model."""
        cx = X["cx"]
        t, close_px, a, zj, q = trig
        d, fam = opp["d"], opp["fam"]
        rk = R["risk"]
        h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
        h1, m1 = map(int, R["session"]["decision_window"][1].split(":"))
        et = pd.Timestamp(t, tz="UTC").tz_convert("America/New_York")
        tod = et.hour * 60 + et.minute
        last_close = bool(cx["last"].iat[q]) and int(cx["t"].iat[q]) == t
        if not (h0 * 60 + m0 <= tod <= h1 * 60 + m1) or last_close:
            return None, "rejected: outside the decision window"
        due = t + X_exec.latency_min * MIN
        e = int(np.searchsorted(m["t"], due, "left"))
        if e >= len(m["t"]) or m["su"][m["sid"][e]] != cx["session"].iat[q]:
            return None, "rejected: no next-open fill in the session"
        if X_exec.latency_min and (m["t"][e] != due or e >= m["flat"][m["sid"][e]]):
            return None, "rejected: arrival minute missing or outside the execution session"
        fill_exec = m["open"][e] + d * X_exec.entry_slip
        plan = close_px + d * X_exec.anchor_tol if X_exec.plan_from_anchor else m["open"][e]
        stop = I - d * rk["stop_buffer_atr"] * a
        risk = (plan - stop) * d
        if risk <= 0:
            return None, "rejected: fill beyond the stop"
        floor = max(rk["stop_floor_atr"] * a, rk["stop_floor_usd"])
        if risk < floor:
            risk, stop = floor, plan - d * floor
        eff_mode = "intraday" if fam == "D" else mode
        if risk > rk["stop_cap_atr"][eff_mode] * a:
            return None, "rejected: stop wider than the cap"
        tg, why = V.target_for(R, X["zones"][zj], plan, risk, d, fam)
        if tg is None:
            return None, why
        dist, tname = tg
        return {"t": t, "e": e, "zj": zj, "fill": plan, "fill_exec": fill_exec, "stop": stop, "risk": risk,
                "target": plan + d * dist, "target_R": dist / risk, "target_area": tname, "atr": a, "mode": eff_mode,
                "trigger_close": close_px}, None
    return qualify


def scan(m, e, end, d, stop, tgt, fill, X_exec: Exec):
    """Minutes e..end: exit price (raw execution price incl. slippage), minute index, reason."""
    if (fill - stop) * d <= 0:                                     # filled at/beyond the stop: unwind next open
        k = e + 1
        return m["open"][k] - d * X_exec.exit_slip, k, "fill_beyond_stop_unwind"
    thr = tgt + d * X_exec.trade_through
    for k in range(e, end + 1):
        op = m["open"][k]
        if k == end:                                              # engine._scan: minute `end` is not scanned
            return op - d * X_exec.exit_slip, k, "time"
        if k > e and (op - stop) * d <= 0:
            return op - d * X_exec.exit_slip, k, "stop_gap"
        if k > e and (op - thr) * d >= 0:
            return (tgt if X_exec.cap_target else op), k, "target_gap"
        lo, hi = m["low"][k], m["high"][k]
        if (lo <= stop) if d > 0 else (hi >= stop):
            return stop - d * X_exec.exit_slip, k, "stop"
        if (k > e or X_exec.entry_minute_target) and ((hi if d > 0 else lo) - thr) * d >= 0:
            return tgt, k, "target"
    raise AssertionError("unreachable")


def make_simulate(V, X_exec: Exec):
    def simulate(R, X, m, ent, d, mgmt):
        if mgmt != "M_B":
            raise ValueError("V3 replay supports the frozen V2_6 management (M_B) only")
        cx = X["cx"]
        e = ent["e"]
        sidx = m["sid"][e]
        last_s = sidx + (R["session"]["swing_sessions"] - 1 if ent["mode"] == "swing" else 0)
        if last_s >= len(m["flat"]):
            return None
        end = int(m["flat"][last_s])
        if end <= e or end >= len(m["t"]):
            return None
        plan, fill, stop, tgt, risk = ent["fill"], ent["fill_exec"], ent["stop"], ent["target"], ent["risk"]
        t15 = cx["t"].to_numpy()
        je = int(np.searchsorted(t15, m["t"][e], "right"))
        kmax = int(np.searchsorted(t15, m["t"][end], "right")) - 1
        det, _, _ = V._deterioration(X, m, je, kmax, d)
        if det is not None and X_exec.exit_latency_min:
            det = int(np.searchsorted(m["t"], m["t"][det] + X_exec.exit_latency_min * MIN, "left"))
        end_eff = min(end, det) if det is not None else end
        thr = plan + d * R["management"]["early_threshold_R"] * risk
        tg = thr if (thr - tgt) * d < 0 else tgt
        px, xi, why = scan(m, e, end_eff, d, stop, tg, fill, X_exec)
        if why == "time" and end_eff < end:
            why = "deterioration"
        elif why.startswith("target") and (thr - tgt) * d < 0:
            why = why.replace("target", "early")
        gross = d * (px - fill)
        gap = 0.0
        for k in range(e + 1, xi + 1):
            if m["sid"][k] != m["sid"][k - 1]:
                gap += d * (m["open"][k] - m["close"][k - 1])
        hi, lo = m["high"][e:xi + 1], m["low"][e:xi + 1]
        fav = (hi.max() - fill) if d > 0 else (fill - lo.min())
        adv = (fill - lo.min()) if d > 0 else (hi.max() - fill)
        return {"exit": px, "xi": xi, "exit_t": int(m["t"][xi]), "why": why, "R": gross / risk, "extra_cost": 0.0,
                "overnight_R": gap / risk, "intraday_R": (gross - gap) / risk, "mfe_R": fav / risk, "mae_R": adv / risk,
                "fill_vs_plan_R": d * (fill - plan) / risk, "hold_min": int((m["t"][xi] - m["t"][e]) // MIN),
                "sessions_crossed": int(m["sid"][xi] - m["sid"][e])}
    return simulate


@contextmanager
def execution(X_exec: Exec):
    from strategy import engine_v2 as V
    from strategy import engine_v3 as E3
    orig_q, orig_s = E3._ORIG["qualify"], V.simulate
    E3._ORIG["qualify"] = make_qualify(V, X_exec)
    V.simulate = make_simulate(V, X_exec)
    try:
        yield
    finally:
        E3._ORIG["qualify"], V.simulate = orig_q, orig_s
        V.qualify = orig_q              # engine_v3.applied restores V.qualify from _ORIG on exit


def run(R, R3, P, changes, X_exec: Exec | None, masks=None):
    """Distinct long A/B trades (cells A_long, B_long) under the frozen config V2_6. X_exec None = original engine."""
    from scripts import strategy_v2 as S
    from strategy import engine_v2 as V
    from strategy import engine_v3 as E3
    cfg = R["configurations"][R3["base"]["config"]]
    trs = []
    for sym, (X, m, opps, mask) in P.items():
        mk = mask if masks is None else masks[sym]
        if X_exec is None:
            with E3.applied(R3, changes):
                tr, _ = V.run(R, X, m, opps, cfg, mk)
        else:
            op = cut_terminal(opps) if X_exec.terminal_fix else opps
            with execution(X_exec), E3.applied(R3, changes):
                tr, _ = V.run(R, X, m, op, cfg, mk)
        if len(tr):
            trs.append(tr.assign(instrument=sym))
    tr = pd.concat(trs, ignore_index=True) if trs else pd.DataFrame()
    tr = S.distinct(tr)
    tr = tr[(tr.d > 0) & tr.fam.isin(["A", "B"])].copy()
    return tr.assign(cell=tr.fam + "_long")


def portfolio(R, tr):
    """strategy_v2.portfolio's selection (chronological, <= 1 per instrument, <= 2 total), returning the trades."""
    p = R["portfolio"]
    tr = tr.sort_values("t", kind="stable")
    open_, taken = [], []
    for r in tr.itertuples():
        open_ = [x for x in open_ if x[1] > r.t]
        if sum(x[0] == r.instrument for x in open_) >= p["max_per_instrument"] or len(open_) >= p["max_total"]:
            continue
        open_.append((r.instrument, r.exit_t))
        taken.append(r.Index)
    return tr.loc[taken]
