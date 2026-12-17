"""B1 V4 integration layer (B1_V4_SPEC.md revision 4) over the frozen engine, replay and execution contract.

Nothing frozen is edited. Like rev.managed, the V4 plan and exit engine are installed into b1v2.plan_for and
model.evaluate_exit for the duration of a context, and the frozen b1v2.replay runs unchanged: latency, the
arrival/limit/cancel rule, fill = min(limit, open + slippage), rearm, duplicate window and portfolio capacity are
the frozen code.

Every V4 rule has a switch (b1v4_rules.Flags). With Flags.a0() the code path must reproduce the committed
A0 x R3 setup and portfolio ledgers exactly (b1v4_verify.py).

Run from research/asps/source with PYTHONPATH=.:..:../execution_foundation:../capped_entry:../b1v2:../b1v3:../sss_v1"""
import contextlib

import numpy as np
import pandas as pd

import b1v4_rules as BR
import rev

MIN = rev.MIN
EPS = rev.EPS
WEIGHTS = rev.WEIGHTS


# ===================================================================== data
def prepare(dev):
    """b1v2.prepare, line for line, additionally returning the controlling 1H/4H levels per 15m bar (ST)."""
    from lab5 import config, data
    from scripts import strategy_v2 as S, strategy_v3 as S3
    from strategy import engine as G, engine_v2 as V
    import b1v2 as B
    R, R3, c = S.rules(), S3.rules3(), config.load()
    c._d["periods"]["dev_end"] = "2021-12-31"
    sess = data.dev_sessions(c)
    reserved = pd.DatetimeIndex(pd.read_csv(dev / "replay_reserved_sessions_2016_2021.csv").session)
    P, FIVE, ST = {}, {}, {}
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
        FIVE[sym] = B.five_arrays(X, bars)
        ST[sym] = controlling(R, c, X, bars)
    return R, R3, P, FIVE, ST, reserved, (c, sess)


def controlling(R, c, X, bars):
    """Controlling highs/lows (spec §3.1) per 15m bar from the frozen lab5 structure_pass (the pass that produced
    cx.st1h / cx.st4h, asserted identical): bearish -> protected high (prot_type +1; the last swing high when no
    protected high has been set since the state began); bullish -> structure high (last_high), protected low;
    neutral -> range high/low = running max/min of last_high/last_low since the neutral state began."""
    from lab5 import events as E
    s, b, cx = R["structure"], bars["15m"], X["cx"]
    out = {}
    for tf, role, col in (("1h", "major", "st1h"), ("4h", "context", "st4h")):
        tl, _ = E.structure_pass(X["raw"][role], b, s["break_buffer_atr"], c["events.H4.near_miss_atr"], s["trend_reading"])
        st = tl["state"].to_numpy()
        if not (len(st) == len(cx) and (st == cx[col].to_numpy()).all()):
            raise AssertionError(f"{tf} structure pass does not reproduce cx.{col}")
        out[tf] = levels_from_pass(tl)
    return out


def levels_from_pass(tl):
    st = tl["state"].to_numpy()
    lh, ll = tl["last_high"].astype(float), tl["last_low"].astype(float)
    pt, pp = tl["prot_type"].to_numpy(), tl["prot_price"].to_numpy(float)
    run = pd.Series((st != np.r_[None, st[:-1]]).cumsum())
    rh = lh.groupby(run.values).cummax().to_numpy()
    rl = ll.groupby(run.values).cummin().to_numpy()
    lh, ll = lh.to_numpy(), ll.to_numpy()
    ph = np.where(pt == 1, pp, np.nan)
    pl = np.where(pt == -1, pp, np.nan)
    hi = np.where(st == "bullish", lh, np.where(st == "bearish", np.where(np.isfinite(ph), ph, lh), rh))
    lo = np.where(st == "bullish", np.where(np.isfinite(pl), pl, ll), np.where(st == "bearish", ll, rl))
    src = np.where(st == "bullish", "structure high", np.where(st == "bearish", np.where(np.isfinite(ph), "protected high",
                                                                                      "last high (no protected)"), "range high"))
    return {"state": st, "high": hi, "low": lo, "high_source": src}


# ===================================================================== intents and decision inputs
def intents(R, R3, P, flags):
    """A0 decision rows (rev.intents with the A0 EMA gates); the consolidation gate only if flags.consolidation_gate."""
    import rev2
    return rev2.intents(R, R3, P, flags.consolidation_gate)


def opp_index(P):
    return {(s, o["id"]): o for s in P for o in P[s][2]}


def decision_inputs(P, ST, OI, r):
    """Edge, breakout-bar ATR and low, broken area's base and the controlling highs at the decision bar."""
    sym = r["instrument"]
    X = P[sym][0]
    cx = X["cx"]
    o = OI[sym, r["opp"]]
    k, q = int(o["j0"]), int(r["jd"])
    edge = float(o["level"])
    z_base = None
    if o["area"] == "zone":
        Z = X["zones"][k - 1]
        hit = Z[Z[:, 1] == edge]
        if len(hit) != 1:
            raise AssertionError(f"broken area not unique in Z[k-1]: {sym} {r['opp']}")
        z_base = float(hit[0, 0])
    ctrl = [float(ST[sym]["1h"]["high"][q]), float(ST[sym]["4h"]["high"][q])]
    return {"edge": edge, "atr_k": float(cx["A"].iat[k]), "low_k": float(cx["L"].iat[k]), "z_base": z_base,
            "ctrl": ctrl, "k": k, "q": q, "type": {"bearish": "transition", "bullish": "trend expansion",
                                                  "neutral": "range expansion"}.get(str(cx["st1h"].iat[k]), "other")}


# ===================================================================== exit engine
def thesis_signal(t15, C15, q, fill_t, end_t, edge, test, m_t):
    """Minute index of the thesis exit: the first 15m bar j completing after the fill (j-1 >= q) with
    C[j-1] <= test and C[j] <= edge; execution at the open of the minute at t15[j] + 1 min (the frozen latency).
    None if no such bar completes before the scheduled flat minute."""
    j = int(np.searchsorted(t15, fill_t, "right"))
    j = max(j, q + 1)
    while j < len(t15) and t15[j] < end_t:
        if C15[j - 1] <= test + EPS and C15[j] <= edge + EPS:
            return int(np.searchsorted(m_t, t15[j] + MIN, "left")), j
        j += 1
    return None, None


def run_portions_v4(R, m, e, fill, risk, stop0, tps, contract, adjust=None, thesis=None, sizing=False):
    """rev.run_portions, plus (thesis) the acceptance exit before TP1 and (sizing) partial runner retention.
    With thesis=None and sizing=False it is rev.run_portions line for line (tested)."""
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
    sig_th = None
    if thesis is not None:
        sig_th, jth = thesis_signal(thesis["t15"], thesis["C15"], thesis["q"], int(m["t"][e]), int(m["t"][end]),
                                    thesis["edge"], thesis["test"], m["t"])
        if sig_th is not None and sig_th >= end:
            sig_th = None
        thesis["signal_bar"] = jth if sig_th is not None else None
    tp_hit = False
    close_next = False
    for k in range(e, end + 1):
        op = float(m["open"][k])
        if close_next:
            for p in P:
                if p["xi"] is None:
                    p.update(xi=k, px=op - slip, why="runner_closed_no_valid_stop")
            close_next = False
        if sizing:
            for p in P:
                if p["xi"] is None and p.get("pending"):
                    p.update(xi=k, px=op - slip, why="runner_sized_close")
        if sig_th is not None and k == sig_th and not tp_hit:
            for p in P:
                if p["xi"] is None:
                    p.update(xi=k, px=op - slip, why="stop_gap" if (k > e and op <= p["stop"]) else "thesis_exit")
        filled = []
        for i, p in enumerate(P):
            if p["xi"] is not None:
                continue
            st, tg = p["stop"], p["tp"]
            if k > e and op <= st:
                p.update(xi=k, px=op - slip, why="stop_gap")
            elif k > e and op >= tg + tt:
                p.update(xi=k, px=tg, why="target_gap_capped"); filled.append(i)
            elif k == end:
                p.update(xi=k, px=op - slip, why="scheduled_open")
            elif m["low"][k] <= st:
                p.update(xi=k, px=st - slip, why="stop")
            elif k > e and m["high"][k] >= tg + tt:
                p.update(xi=k, px=tg, why="target"); filled.append(i)
        if filled:
            tp_hit = True
        if adjust is None or not filled:
            if all(p["xi"] is not None for p in P):
                break
            continue
        for i in sorted(filled):
            rest = [p for p in P[i + 1:] if p["xi"] is None and not p.get("pending")]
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
            t0, ml = int(m["t"][k]), float(m["low"][k])
            s, src, pr = rev.select_stop(adjust["refs"], adjust["kb"], t0, ml, cur, adjust["buf"], protected)
            entry = {"after": f"TP{i + 1}", "k": k, "source": src, "stop": s, "protected_R": pr, "prev_stop": cur,
                     "realized_R": realized, "remaining_w": wr,
                     "remaining_risk_R": (wr * (fill - (s if s is not None else cur)) / risk)}
            if s is None and sizing:
                refs = [("15m", adjust["refs"].ref15(adjust["kb"], t0)[0]), ("5m", adjust["refs"].ref5(adjust["kb"], t0)[0])]
                d = BR.runner_decision(refs, cur, ml, adjust["buf"], realized, wr, fill, risk, slip, adjust["cost_R"], need,
                                       BR.Flags.v4())
                if d["stop"] is not None:
                    kw = d["keep_w"]
                    split = []
                    for p in rest:
                        kept = p["w"] * kw / wr
                        P.append({"w": p["w"] - kept, "tp": np.inf, "stop": cur, "xi": None, "px": None, "why": None,
                                  "pending": True, "split_from": p["tp"], "born": k})
                        split.append((p["tp"], kept, p["w"] - kept))
                        p.update(w=kept, stop=d["stop"])
                    entry["split"] = split
                    s = d["stop"]
                    entry.update(source=d["source"], stop=s, kept_w=kw, closed_w=wr - kw,
                                 protected_R=BR.protected_value(realized, kw, wr - kw, s, ml, fill, risk, slip, adjust["cost_R"]),
                                 remaining_risk_R=kw * (fill - s) / risk)
            log.append(entry)
            if s is None:
                close_next = True
            elif not entry.get("kept_w"):
                for p in rest:
                    p["stop"] = s
        if all(p["xi"] is not None for p in P) and not close_next:
            break
    return P, log


# ===================================================================== installation
@contextlib.contextmanager
def installed(flags, legs, sym_of, refs, P, ST, OI, info=None):
    """Install the V4 plan (b1v2.plan_for) and exit engine (model.evaluate_exit) for one replay."""
    import b1v2 as B
    import model as F
    orig_exit, orig_plan = F.evaluate_exit, B.plan_for
    info = {} if info is None else info

    def plan(r, R, zones, contract):
        x = decision_inputs(P, ST, OI, r)
        p, reason = BR.plan(R, zones, r["trigger_close"], r["atr"], x["edge"], x["atr_k"], x["low_k"], x["z_base"],
                            x["ctrl"], contract, flags, I=r["I"])
        info[r["instrument"], r["opp"], r["t"]] = {**x, "reason": reason, "atr_q": r["atr"], "zones_q": zones, **(p if p else {})}
        if p is not None:
            p = {**p, "kb": int(str(r["opp"]).split(":")[1]), "atr_dec": r["atr"]}
            if flags.thesis_exit:
                p.update(v4_edge=x["edge"], v4_test=x["edge"] - BR.THESIS_ATR * x["atr_k"], v4_q=x["q"])
        return p, reason

    def ev(R, X, m, e, fill, p, contract):
        sym = sym_of[id(m)]
        adj = {"refs": refs[sym], "kb": p["kb"], "buf": R["risk"]["stop_buffer_atr"] * p["atr_dec"],
               "cost_R": contract.stress_round_trip_per_share / p["risk"]}
        th = None
        if flags.thesis_exit:
            cx = X["cx"]
            th = {"t15": cx["t"].to_numpy(), "C15": cx["C"].to_numpy(float), "q": p["v4_q"], "edge": p["v4_edge"],
                  "test": p["v4_test"]}
        Pp, log = run_portions_v4(R, m, e, fill, p["risk"], p["stop"], p["tps"], contract, adj, th, flags.runner_sizing)
        legs[sym, e] = (Pp, log)
        px = sum(q["w"] * q["px"] for q in Pp)
        return max(q["xi"] for q in Pp), px, "+".join(q["why"] for q in Pp)
    B.plan_for, F.evaluate_exit = plan, ev
    try:
        yield
    finally:
        B.plan_for, F.evaluate_exit = orig_plan, orig_exit


def replay(R, P, C, rows, pre, portfolio, flags, refs, ST, OI, info=None):
    """One book: frozen b1v2.replay with the V4 plan and exits installed. Returns (trades, order ledger, legs)."""
    import b1v2 as B
    legs = {}
    sym_of = {id(P[s][1]): s for s in P}
    with installed(flags, legs, sym_of, refs, P, ST, OI, info):
        tr, led = B.replay(R, P, C, rows, pre, portfolio)
    return tr, led, legs
