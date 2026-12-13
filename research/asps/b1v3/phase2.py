"""B1 V3 Phase 2: breakout-only management, profit capture and holding-period evaluation.
Frozen specification: PHASE2_SPEC.md / phase2_spec.json. Run from research/asps/source with
PYTHONPATH=.:..:../execution_foundation:../capped_entry:../b1v2:../b1v3:../sss_v1

Continuation (setup B) is disabled in the active strategy: only setup A intents are built or replayed here.
Earlier continuation code and evidence stay in place for reference."""
import contextlib
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
MIN = 60 * 10**9
WEEK = 7 * 86400 * 10**9
ACTIVE_SETUPS = ("A",)


@dataclass(frozen=True)
class Cfg:
    mgmt: str      # "ema" (original 15m al15 exit) | "h1" (1H protected-structure invalidation)
    partial: bool  # False: full position at TP1 | True: 50% TP1, 50% runner to TP2 when one exists
    sessions: int  # 3 | 4 (entry session is day 1)


ARMS = {
    "G0": Cfg("ema", False, 3),   # original A0 management (baseline)
    "M": Cfg("h1", False, 3),     # management factor
    "T": Cfg("ema", True, 3),     # profit-capture factor
    "H": Cfg("ema", False, 4),    # holding-period factor
    "MT": Cfg("h1", True, 3),
    "MH": Cfg("h1", False, 4),
    "TH": Cfg("ema", True, 4),
    "MTH": Cfg("h1", True, 4),    # the planned full thesis set (descriptive)
}
FACTORS = {"M": "mgmt", "T": "partial", "H": "sessions"}


# ------------------------------------------------------------------ TP2 (decision-time zone inventory)
def tp2_for(zones, target, significant):
    """Near (lower) edge of the nearest significant opposing area whose near edge lies above TP1; None if there is none."""
    if not len(zones):
        return None
    lo, st = zones[:, 0], zones[:, 2]
    ok = (st >= significant) & (lo > target)
    return float(lo[ok].min()) if ok.any() else None


def inside_area_edge(zones, close, anchor, risk, significant):
    """The room-rule area: nearest significant near edge above the close and less than rho above the anchor (close + 0.02)."""
    if not len(zones):
        return None
    lo, st = zones[:, 0], zones[:, 2]
    ok = (st >= significant) & (lo > close) & ((lo - anchor) < risk)
    return float(lo[ok].min()) if ok.any() else None


# ------------------------------------------------------------------ 1H protected-structure signal (Stage 1 primitive)
def h1_inputs(P, store):
    """Per instrument: X with al15 replaced by the 1H bullish-protection invalidation signal, and the tracker."""
    from stage1 import tracker_1h, invalidation_times, signal, with_signal
    XH, prot = {}, {}
    for sym, bars in zip(P, store):
        X = P[sym][0]
        T, tfb = tracker_1h(bars["1h"], X["raw"]["major"])
        t15 = X["cx"]["t"].to_numpy()
        XH[sym] = with_signal(X, signal(t15, invalidation_times(T)))
        prot[sym] = (T, tfb, bars["1h"])
    return XH, prot


def protection_at(prot, sym, t_ns):
    T, tfb, _ = prot[sym]
    i = int(np.searchsorted(tfb.end, t_ns, "right")) - 1
    return T.protection(1, i) if i >= 0 else None


# ------------------------------------------------------------------ managed exits
@contextlib.contextmanager
def managed(cfg, legs, sym_of):
    """Patch b1v2's plan (adds TP2) and exit (holding period, partial legs). Entries and the stop are untouched."""
    import b1v2 as B
    import model as F
    orig_exit, orig_plan = F.evaluate_exit, B.plan_for

    def plan(r, R, zones, contract):
        p, reason = orig_plan(r, R, zones, contract)
        if p is not None:
            p = {**p, "tp2": tp2_for(zones, p["target"], R["areas"]["significant_strength"])}
        return p, reason

    def ev(R, X, m, e, fill, p, contract):
        Rh = {**R, "session": {**R["session"], "swing_sessions": cfg.sessions}}
        a = orig_exit(Rh, X, m, e, fill, {"stop": p["stop"], "target": p["target"]}, contract)
        tp2 = p.get("tp2") if cfg.partial else None
        if tp2 is None:
            legs[sym_of[id(m)], e] = (a, None, None)
            return a
        b = orig_exit(Rh, X, m, e, fill, {"stop": p["stop"], "target": tp2}, contract)
        legs[sym_of[id(m)], e] = (a, b, tp2)
        return max(a[0], b[0]), .5 * a[1] + .5 * b[1], f"{a[2]}+{b[2]}"
    B.plan_for, F.evaluate_exit = plan, ev
    try:
        yield
    finally:
        B.plan_for, F.evaluate_exit = orig_plan, orig_exit


def attach_legs(x, legs, P, C):
    """Leg columns, uncapped-then-target-capped MFE over the whole holding, giveback, runner contribution."""
    if not len(x):
        return x
    cols = {k: [] for k in ("tp1_xi", "tp1_exit", "tp1_why", "tp1_R", "run_xi", "run_exit", "run_why", "run_R", "tp2",
                            "tp2_R", "has_runner", "mfe_R", "giveback_R", "runner_contrib_R")}
    for r in x.itertuples():
        a, b, tp2 = legs[r.instrument, r.e]
        m = P[r.instrument][1]
        r1 = (a[1] - r.fill) / r.risk
        hi = m["high"][r.e:r.xi + 1].max()
        cap = tp2 if (b is not None and b[2].startswith("target")) else (r.target if b is None and a[2].startswith("target") else np.inf)
        mfe = (min(hi, cap) - r.fill) / r.risk
        cols["tp1_xi"].append(a[0]); cols["tp1_exit"].append(a[1]); cols["tp1_why"].append(a[2]); cols["tp1_R"].append(r1)
        if b is None:
            for k in ("run_xi", "run_exit", "run_why", "run_R"):
                cols[k].append(None)
            cols["runner_contrib_R"].append(0.)
        else:
            r2 = (b[1] - r.fill) / r.risk
            cols["run_xi"].append(b[0]); cols["run_exit"].append(b[1]); cols["run_why"].append(b[2]); cols["run_R"].append(r2)
            cols["runner_contrib_R"].append(.5 * (r2 - r1))
        cols["tp2"].append(tp2)
        cols["tp2_R"].append((tp2 - r.fill) / r.risk if tp2 is not None else np.nan)
        cols["has_runner"].append(b is not None)
        cols["mfe_R"].append(mfe)
        cols["giveback_R"].append(mfe - r.R)
    return x.assign(**cols)


def premature(x, P, R, horizon_sessions=4):
    """Ex-post label: a leg that exited without reaching its target, after which price traded through that target
    (+$0.01) before trading at or below the stop, within the 4-session window from entry."""
    out = []
    for r in x.itertuples():
        m = P[r.instrument][1]
        s = int(m["sid"][r.e])
        end = int(m["flat"][min(s + horizon_sessions - 1, len(m["flat"]) - 1)])
        flags = []
        for xi, why, tgt in ((r.tp1_xi, r.tp1_why, r.target), (r.run_xi, r.run_why, r.tp2)):
            if why is None or (isinstance(why, float) and np.isnan(why)) or str(why).startswith("target") or str(why).startswith("stop"):
                flags.append(False)
                continue
            k0 = int(xi) + 1
            hit = np.flatnonzero(m["high"][k0:end + 1] >= tgt + .01)
            stp = np.flatnonzero(m["low"][k0:end + 1] <= r.stop)
            flags.append(bool(len(hit) and (not len(stp) or hit[0] < stp[0])))
        out.append(flags)
    f = np.array(out, bool).reshape(-1, 2)
    return x.assign(premature_tp1_leg=f[:, 0], premature_runner_leg=f[:, 1])


def stop_then_target(x, P, horizon_sessions=4):
    """Ex-post: stop exits after which price traded through TP1 within the 4-session window."""
    out = []
    for r in x.itertuples():
        if not str(r.tp1_why).startswith("stop"):
            out.append(False)
            continue
        m = P[r.instrument][1]
        s = int(m["sid"][r.e])
        end = int(m["flat"][min(s + horizon_sessions - 1, len(m["flat"]) - 1)])
        out.append(bool((m["high"][int(r.tp1_xi) + 1:end + 1] >= r.target + .01).any()))
    return x.assign(stop_then_tp1=out)
