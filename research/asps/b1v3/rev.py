"""B1 V3 breakout revisions: EMA-free entries, structural runner-stop hierarchy, multi-portion exit engine.
Rules frozen in REVISIONS_SPEC.md / revisions_spec.json. Run from research/asps/source with
PYTHONPATH=.:..:../execution_foundation:../capped_entry:../b1v2:../b1v3:../sss_v1
Continuation stays disabled: only setup A is built here."""
import contextlib

import numpy as np
import pandas as pd

MIN = 60 * 10**9
EPS = 1e-9
ACTIVE_SETUPS = ("A",)


# ===================================================================== entries
def opportunities_no_e1(R, X):
    """engine_v2.opportunities with the 1H EMA term of the family-A rejection removed: the rule rejects only when
    1H structure AND 1H EMA are against, so a neutral 1H EMA array removes the rejection and nothing else."""
    from strategy import engine_v2 as V
    cx = X["cx"].copy()
    cx["al1h"] = 0
    return V.opportunities(R, {**X, "cx": cx})


def ema_flags(X, R3, q):
    cx = X["cx"]
    return {"warm": bool(cx["warm"].iat[q]), "mom": bool(cx["e5"].iat[q] > cx["e9"].iat[q]),
            "disp": bool((cx["C"].iat[q] - cx["e20"].iat[q]) >= R3["changes"]["displacement"]["min_e20_atr"] * cx["A"].iat[q]),
            "st15_cons": bool(cx["st15"].iat[q] == "consolidation")}


def intents(R, R3, P, ema_gates, opps=None):
    """model.confirmed's loop for family A immediate rows (long), with the 15m trigger written out:
    close > T, extension <= max_extension_atr * ATR15[q], breakout/trigger candle acceptance.
    ema_gates=True adds warm-up, 15m EMA5>EMA9 and displacement (EMA20 distance, 15m EMA consolidation state):
    that must reproduce b1v2.intents_a exactly (checked by the runner)."""
    import model as F
    from strategy import pa
    rows, events = [], []
    for sym, (X, _, opps0, mask) in P.items():
        cx = X["cx"]
        C, A = cx["C"].to_numpy(), cx["A"].to_numpy()
        for o in (opps[sym] if opps is not None else opps0):
            if o["d"] != 1 or o["fam"] not in ("A", "B") or not mask[o["j0"]]:
                continue
            for j, T, I, note in o["rows"]:
                q = j + 1
                if q >= len(cx) or not mask[q] or not mask[j]:
                    continue
                if F.terminal(o, q, True):
                    if C[q] > T and not F.terminal(o, q, False):
                        events.append({"instrument": sym, "opp": o["id"], "t": int(cx.t.iat[q]),
                                       "state": "terminal_signal_block", "fam": o["fam"]})
                    break
                if not C[q] - T > 0:
                    continue
                fl = ema_flags(X, R3, q)
                if ema_gates and (fl["warm"] or not fl["mom"]):
                    continue
                if (C[q] - T) > R["entry"]["max_extension_atr"] * A[q]:
                    continue
                if ema_gates and (not fl["disp"] or fl["st15_cons"]):
                    continue
                if o["fam"] == "A" and note == "immediate":
                    c = pa.candle(cx, o["j0"], 1)
                    if c["body"] < .3 or c["close_loc"] <= .5 or pa.candle(cx, q, 1)["close_loc"] <= .5:
                        continue
                if o["fam"] != "A" or note != "immediate":
                    continue
                rows.append({"instrument": sym, "opp": o["id"], "fam": "A", "setup_note": note, "j": j, "jd": q, "T": T, "I": I,
                             "t": int(cx["t"].iat[q]), "session": cx.session.iat[q], "trigger_close": float(C[q]),
                             "atr": float(A[q]), "arm_atr": cx.A.iat[j], "last_bar": bool(cx["last"].iat[q]), "setup": "A",
                             **{f"ema_{k}": v for k, v in fl.items()}})
    rows.sort(key=lambda r: (r["t"], r["instrument"], r["opp"]))
    return rows, [e for e in events if e["fam"] == "A"]


# ===================================================================== targets
def targets_for(zones, tp1, significant, n_max):
    """TP1 = planned target; TP2 = near edge of the nearest significant area with near edge > TP1;
    TP3 = near edge of the nearest significant area with near edge > the far edge of TP2's area."""
    out = [tp1]
    if n_max < 2 or not len(zones):
        return out
    lo, hi, st = zones[:, 0], zones[:, 1], zones[:, 2]
    ok = (st >= significant) & (lo > tp1)
    if not ok.any():
        return out
    k2 = np.flatnonzero(ok)[np.argmin(lo[ok])]
    out.append(float(lo[k2]))
    if n_max < 3:
        return out
    ok3 = (st >= significant) & (lo > hi[k2])
    if ok3.any():
        out.append(float(lo[ok3].min()))
    return out


WEIGHTS = {1: (1.0,), 2: (.5, .5), 3: (1 / 3, 1 / 3, 1 / 3)}


# ===================================================================== structural references
class Refs:
    """Causal supporting-structure references for one instrument (15m first, then 5m)."""

    def __init__(self, X, f, lo5):
        cx = X["cx"]
        self.t15, self.C15 = cx["t"].to_numpy(), cx["C"].to_numpy(float)
        le, lc, lp = X["frac"][-1]
        self.le, self.lc, self.lp = np.asarray(le, int), np.asarray(lc, int), np.asarray(lp, float)
        self.f, self.lo5 = f, lo5
        self.start15 = f["start15"]

    def ref15(self, kb, t0):
        """Latest 15m two-bar-fractal swing low with extreme at or after the breakout bar kb, confirmed by a 15m bar
        that closed at or before t0, and intact: no 15m close strictly below it up to the last 15m close <= t0."""
        i = int(np.searchsorted(self.t15, t0, "right")) - 1
        ok = (self.le >= kb) & (self.lc < len(self.t15))
        ok &= np.where(ok, self.t15[np.minimum(self.lc, len(self.t15) - 1)] <= t0, False)
        for v in np.flatnonzero(ok)[np.argsort(-self.le[ok], kind="stable")]:
            e, px = int(self.le[v]), float(self.lp[v])
            if not (self.C15[e + 1:i + 1] < px - EPS).any():
                return px, int(e)
        return None, None

    def ref5(self, kb, t0):
        """Bullish protected low of the audited structure tracker run on the 5m bars of the breakout expansion
        (from the breakout bar's first 5m bar to the last 5m bar closed at or before t0): a 5m higher low confirmed
        by a 5m close above a 5m swing high, and not closed through since (minor fractals alone do not qualify)."""
        from cont import segment_tracker
        f = self.f
        s = int(np.searchsorted(f["start5"], self.start15[kb], "left"))
        e = int(np.searchsorted(f["end5"], t0, "right")) - 1
        if e < s:
            return None, None
        T, _ = segment_tracker(f, self.lo5, s, e)
        p = T.protection(1, e - s)
        return (float(p["price"]), "5m") if p is not None else (None, None)


def select_stop(refs, kb, t0, minute_low, cur_stop, buf, protected_fn):
    """The single hierarchy. Returns (stop, source, protected_R) or (None, reason, None).
    A candidate is valid if it is strictly tighter than the current stop, strictly below the low of the minute in
    which the target executed (so it is below every executable price when it activates), and protected_fn(stop) > the
    required protected profit."""
    tried = []
    for tier, (px, _) in (("15m", refs.ref15(kb, t0)), ("5m", refs.ref5(kb, t0))):
        if px is None:
            tried.append(f"{tier}:none")
            continue
        s = px - buf
        pr = protected_fn(s)
        if not s > cur_stop + EPS:
            tried.append(f"{tier}:not_tighter")
        elif not s < minute_low - EPS:
            tried.append(f"{tier}:not_below_price")
        elif pr is None:
            tried.append(f"{tier}:protection")
        else:
            return s, tier, pr
    return None, "|".join(tried), None


# ===================================================================== exit engine
def run_portions(R, m, e, fill, risk, stop0, tps, contract, adjust=None, signal=None):
    """Frozen model.evaluate_exit semantics applied per portion, plus (adjust) structural stop updates after TP1/TP2.
    adjust = dict(refs, kb, buf, cost_R) or None. signal = optional discretionary-exit minute index (EMA arm)."""
    slip, tt = contract.market_exit_slippage_per_share, contract.target_trade_through_per_share
    n = len(tps)
    w = WEIGHTS[n]
    session = int(m["sid"][e])
    last = min(session + R["session"]["swing_sessions"] - 1, len(m["flat"]) - 1)
    end = int(m["flat"][last])
    if end <= e or end >= len(m["t"]):
        raise ValueError("No observable liquidation bar")
    P = [{"w": w[i], "tp": tps[i], "stop": stop0, "xi": None, "px": None, "why": None} for i in range(n)]
    log = []
    if fill <= stop0:
        for p in P:
            p.update(xi=e + 1, px=float(m["open"][e + 1]) - slip, why="fill_beyond_stop_unwind")
        return P, log
    end_eff = min(end, signal) if signal is not None else end
    close_next = False
    for k in range(e, end_eff + 1):
        op = float(m["open"][k])
        if close_next:
            for p in P:
                if p["xi"] is None:
                    p.update(xi=k, px=op - slip, why="runner_closed_no_valid_stop")
            close_next = False
        filled = []
        for i, p in enumerate(P):
            if p["xi"] is not None:
                continue
            st, tg = p["stop"], p["tp"]
            if k > e and op <= st:
                p.update(xi=k, px=op - slip, why="stop_gap")
            elif k > e and op >= tg + tt:
                p.update(xi=k, px=tg, why="target_gap_capped"); filled.append(i)
            elif k == end_eff:
                p.update(xi=k, px=op - slip, why="ema_open" if end_eff < end else "scheduled_open")
            elif m["low"][k] <= st:
                p.update(xi=k, px=st - slip, why="stop")
            elif k > e and m["high"][k] >= tg + tt:
                p.update(xi=k, px=tg, why="target"); filled.append(i)
        if adjust is None or not filled:
            if all(p["xi"] is not None for p in P):
                break
            continue
        for i in sorted(filled):
            rest = [p for p in P[i + 1:] if p["xi"] is None]
            if i >= n - 1 or not rest or close_next:
                continue
            done = [p for p in P if p["xi"] is not None]
            realized = sum(p["w"] * (p["px"] - fill) / risk for p in done)
            wr = sum(p["w"] for p in rest)
            cur = rest[0]["stop"]
            prev = realized + wr * (cur - slip - fill) / risk - adjust["cost_R"] if i > 0 else 0.0
            need = 0.0 if i == 0 else prev

            def protected(s, realized=realized, wr=wr, need=need):
                v = realized + wr * (s - slip - fill) / risk - adjust["cost_R"]
                return v if v > need + EPS else None
            s, src, pr = select_stop(adjust["refs"], adjust["kb"], int(m["t"][k]), float(m["low"][k]), cur, adjust["buf"], protected)
            log.append({"after": f"TP{i + 1}", "k": k, "source": src, "stop": s, "protected_R": pr, "prev_stop": cur,
                        "realized_R": realized, "remaining_w": wr,
                        "remaining_risk_R": (wr * (fill - (s if s is not None else cur)) / risk)})
            if s is None:
                close_next = True
            else:
                for p in rest:
                    p["stop"] = s
        if all(p["xi"] is not None for p in P) and not close_next:
            break
    if close_next:                                        # target filled on the last bar: nothing left to close
        pass
    return P, log


@contextlib.contextmanager
def managed(mode, legs, sym_of, refs=None, cost=None):
    """mode: 'R0' (Phase 2 two-target with 15m EMA exit), 'R1' (two targets, no EMA exit, original stop),
    'R2' (two targets + structural stop hierarchy after TP1), 'R3' (three targets, progressive stops)."""
    import b1v2 as B
    import model as F
    orig_exit, orig_plan = F.evaluate_exit, B.plan_for
    n_max = 3 if mode == "R3" else 2

    def plan(r, R, zones, contract):
        p, reason = orig_plan(r, R, zones, contract)
        if p is not None:
            p = {**p, "tps": targets_for(zones, p["target"], R["areas"]["significant_strength"], n_max),
                 "kb": int(str(r["opp"]).split(":")[1]), "atr_dec": r["atr"]}
        return p, reason

    def ev(R, X, m, e, fill, p, contract):
        sym = sym_of[id(m)]
        sig = None
        if mode == "R0":
            t15 = X["cx"]["t"].to_numpy()
            s = int(m["sid"][e])
            end = int(m["flat"][min(s + R["session"]["swing_sessions"] - 1, len(m["flat"]) - 1)])
            first = int(np.searchsorted(t15, m["t"][e], "right"))
            lastj = int(np.searchsorted(t15, m["t"][end], "left"))
            adv = np.flatnonzero(X["cx"]["al15"].to_numpy()[first:lastj] == -1)
            if len(adv):
                sig = int(np.searchsorted(m["t"], t15[first + adv[0]] + contract.entry_latency_minutes * MIN, "left"))
        adj = None
        if mode in ("R2", "R3"):
            adj = {"refs": refs[sym], "kb": p["kb"], "buf": R["risk"]["stop_buffer_atr"] * p["atr_dec"],
                   "cost_R": contract.stress_round_trip_per_share / p["risk"]}
        P, log = run_portions(R, m, e, fill, p["risk"], p["stop"], p["tps"], contract, adj, sig)
        legs[sym, e] = (P, log)
        px = sum(q["w"] * q["px"] for q in P)
        return max(q["xi"] for q in P), px, "+".join(q["why"] for q in P)
    B.plan_for, F.evaluate_exit = plan, ev
    try:
        yield
    finally:
        B.plan_for, F.evaluate_exit = orig_plan, orig_exit
