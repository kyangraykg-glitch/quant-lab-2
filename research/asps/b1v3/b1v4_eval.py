"""B1 V4 single historical evaluation: reporting script for b1v4_contract.json (frozen implementation d6c78ef).

Contains no strategy logic: it runs the frozen Flags.v4() configuration through b1v4.replay, re-runs A0 x R3 through the
same code (asserted identical to the committed ledgers) and computes only the quantities the contract defines, plus the
market-condition cohorts the owner's authorization asks the review to cover (labelled; not criteria).

Run from research/asps/source:
  python ../b1v3/b1v4_eval.py run ../b1v3/evidence/v4_eval          the one authorized run (refuses unless committed)
  python ../b1v3/b1v4_eval.py dryrun-a0 <scratch dir>               pipeline check with A0 as candidate (no V4 outcome)
"""
import dataclasses
import datetime as dt
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import b1v4 as V4  # noqa: E402
import b1v4_rules as BR  # noqa: E402
import phase1 as P1  # noqa: E402
import rev  # noqa: E402
import tradefeat as TF  # noqa: E402
from rev_run import attach, extras  # noqa: E402

MIN = rev.MIN
DAY = 86400 * 10**9
KEY = ["instrument", "opp"]
FROZEN = "d6c78ef12c1204dfebe0fd0ed39ab002f86454b6"
CONTRACT = json.loads((HERE / "b1v4_contract.json").read_text())
NAT = "decision risk at or under natural minimum"
SUPPLY = "entry inside supply"
BUDGETS = (100.0, 1000.0)


# ===================================================================== integrity
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def verify_checksums():
    out = {}
    for line in (HERE / "b1v4_freeze.sha256").read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        h, p = line.split()
        out[p] = sha(ASPS / p) == h
    return out


def git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True).stdout.strip()


# ===================================================================== helpers
def dd_stats(x):
    """Stressed cumulative R ordered by exit time from a zero start: max drawdown, underwater durations (days)."""
    if not len(x):
        return {"max_dd_R": 0.0, "longest_underwater_days": 0.0, "underwater_share_of_period": 0.0}
    y = x.sort_values(["exit_t", "fill_ns"])
    eq = y.net_R.cumsum().to_numpy()
    t = y.exit_t.to_numpy().astype("int64")
    peak = np.maximum.accumulate(np.r_[0.0, eq])[1:]
    dd = float((peak - eq).max())
    t0 = int(y.fill_ns.min())
    longest, under, start, level = 0.0, 0.0, None, 0.0
    best, best_t = 0.0, t0
    for ti, e in zip(t, eq):
        if e >= best - 1e-12:
            if start is not None:
                d = (ti - start) / DAY
                longest, under, start = max(longest, d), under + d, None
            best, best_t = max(best, e), ti
        elif start is None:
            start = best_t
    if start is not None:
        d = (t[-1] - start) / DAY
        longest, under = max(longest, d), under + d
    span = max((t[-1] - t0) / DAY, 1e-9)
    return {"max_dd_R": round(dd, 4), "longest_underwater_days": round(longest, 1), "underwater_share_of_period": round(under / span, 3)}


def pf(v):
    g, l_ = v[v > 0].sum(), -v[v < 0].sum()
    return float(g / l_) if l_ > 0 else None


def grp(x, col):
    out = {}
    for k, g in x.groupby(col, dropna=False):
        out[str(k)] = {"n": int(len(g)), "net_R": round(float(g.net_R.sum()), 3), "exp_R": round(float(g.net_R.mean()), 4),
                       "win": round(float((g.net_R > 0).mean()), 3), "tp1": round(float(g.tp1_hit.astype(bool).mean()), 3),
                       "net_u": round(float(g.net_u.sum()), 3)}
    return out


# ===================================================================== per-trade enrichment
def daily_context(P):
    """Per instrument and session id: previous-session close vs its 200-session SMA (trend regime), and the full-sample
    terciles of 15m ATR as a fraction of price (volatility regime). Reporting cohorts only."""
    out = {}
    for s, (X, m, _, _) in P.items():
        sid = m["sid"]
        last = np.r_[np.nonzero(np.diff(sid))[0], len(sid) - 1]
        closes = pd.Series(m["close"][last], index=sid[last])
        sma = closes.rolling(200).mean()
        prev_c, prev_sma = closes.shift(1), sma.shift(1)
        reg = pd.Series(np.where(prev_sma.isna(), "n/a (first 200 sessions)", np.where(prev_c > prev_sma, "above 200-SMA", "below 200-SMA")), index=closes.index)
        cx = X["cx"]
        atrp = (cx["A"] / cx["C"]).to_numpy(float)
        q = np.nanquantile(atrp, [1 / 3, 2 / 3])
        out[s] = {"regime": reg.to_dict(), "vol_q": q}
    return out


def integer_pnl(r, Pp, log, budget, C):
    """Integer-share accounting (contract distinction 6). Returns (net $, any zero-share portion, q0)."""
    q0 = int(math.floor(budget / r.risk + 1e-9))
    base = [p for p in Pp if not p.get("pending")]
    n = len(base)
    w = BR.WEIGHTS[n]
    sh = [int(math.floor(w[i] * q0 + 1e-9)) for i in range(n)]
    sh[0] = q0 - sum(sh[1:])
    zero = q0 == 0 or any(v == 0 for v in sh)
    cur = {p["tp"]: v for p, v in zip(base, sh)}
    pnl = 0.0
    for l in log:
        for tp, kept, _ in l.get("split", []):
            new = min(cur[tp], BR.shares(kept, q0))
            pend = next(p for p in Pp if p.get("pending") and p["split_from"] == tp and p["born"] == l["k"])
            pnl += (cur[tp] - new) * (pend["px"] - r.fill)
            zero |= new == 0
            cur[tp] = new
    for p in base:
        pnl += cur[p["tp"]] * (p["px"] - r.fill)
    return pnl - C.stress_round_trip_per_share * q0, bool(zero), q0


def enrich(x, legs, info, P, ST, R, C, ctx, reserved):
    if not len(x):
        return x
    swing = R["session"]["swing_sessions"]
    sig = R["areas"]["significant_strength"]
    slip, tt = C.market_exit_slippage_per_share, C.target_trade_through_per_share
    rs = set(pd.DatetimeIndex(reserved).date)
    cols = {}

    def put(k, v):
        cols.setdefault(k, []).append(v)
    for r in x.itertuples():
        sym = r.instrument
        v = info[sym, r.opp, r.t]
        X, m = P[sym][0], P[sym][1]
        cx = X["cx"]
        t15, C15 = cx["t"].to_numpy(), cx["C"].to_numpy(float)
        Pp, log = legs[sym, r.e]
        base = [p for p in Pp if not p.get("pending")]
        edge, atr_k, atr_q = v["edge"], v["atr_k"], v["atr_q"]
        s0 = BR.a0_stop(edge, atr_k, atr_q, r.I)
        u = r.anchor_limit - s0
        tps = [float(z) for z in v["tps"]]
        e, xi = int(r.e), int(r.xi)
        s = int(m["sid"][e])
        end = int(m["flat"][min(s + swing - 1, len(m["flat"]) - 1)])
        hi, lo = m["high"], m["low"]
        put("edge", edge); put("atr_k", atr_k); put("atr_q", atr_q); put("s0", s0); put("u", u)
        put("stop_wider_than_A0", bool(r.stop < s0 - 1e-9)); put("R_over_u", r.risk / u)
        put("breakout_type", v["type"]); put("area", "trendline" if v["z_base"] is None else "zone"); put("z_base", v["z_base"])
        put("trigger_delay_bars", int(v["q"]) - int(v["k"]))
        src = [str(ST[sym][tf]["high_source"][v["q"]]) for tf in ("1h", "4h")]
        put("ctrl_1h_source", src[0]); put("ctrl_4h_source", src[1])
        put("fallback_active", any(z == "last high (no protected)" for z in src))
        # geometry at the anchor and at the cap
        for tag, ent in (("anchor", r.anchor_limit), ("cap", r.limit)):
            g = BR.geometry(ent, tps, edge, atr_k, r.stop, C)
            put(f"W_{tag}_u", g["W_theoretical_gross"] / u); put(f"theta_{tag}_u", g["thesis_risk_gross"] / u)
            put(f"Rrisk_{tag}_u", g["max_protective_risk_gross"] / u)
        put("W_over_u", BR.geometry(r.anchor_limit, tps, edge, atr_k, r.stop, C)["W_theoretical_gross"] / u)
        put("fill_minus_cap_u", (r.fill - r.limit) / u); put("fill_minus_anchor_u", (r.fill - r.anchor_limit) / u)
        # TP1 placement
        capped = tps[0] < r.anchor_limit + u - 1e-9
        put("tp1_capped", bool(capped))
        obs = BR.obstacle_set(v["zones_q"], r.anchor_limit, v["ctrl"], sig, atr_q, BR.Flags.v4())
        lo1 = tps[0] + 0.01
        o1 = next((o for o in obs if abs(o[0] - lo1) < 1e-9), None)
        if not capped or o1 is None:
            tsrc = "A0 reward unit (uncapped)"
        elif abs(o1[0] - v["ctrl"][0]) < 1e-9:
            tsrc = "1H controlling high"
        elif abs(o1[0] - v["ctrl"][1]) < 1e-9:
            tsrc = "4H controlling high"
        else:
            tsrc = "significant area"
        put("tp1_source", tsrc)
        a0tp = r.anchor_limit + u
        put("a0_tp1_price_reached", bool((hi[e + 1:xi + 1] >= a0tp + tt).any()) if xi > e else False)
        # entry quality independent of targets (fixed A0 units from the fill)
        for tag, b in (("60m", min(e + 59, end)), ("session", int(m["flat"][s])), ("swing", end)):
            put(f"mfe_u_{tag}", (hi[e:b + 1].max() - r.fill) / u); put(f"mae_u_{tag}", (r.fill - lo[e:b + 1].min()) / u)
        up = np.nonzero(hi[e:end + 1] >= r.fill + u)[0]
        dn = np.nonzero(lo[e:end + 1] <= r.fill - u)[0]
        fu, fd = (up[0] if len(up) else None), (dn[0] if len(dn) else None)
        put("plus1u_first", "+1u first" if fu is not None and (fd is None or fu < fd) else ("-1u first" if fd is not None else "neither"))
        # A0 stop touched during the trade; structural failure (15m close below the area base / S0) before exit
        put("a0_stop_touched", bool((lo[e:xi + 1] <= s0).any()))
        fl = v["z_base"] if v["z_base"] is not None else s0
        js = np.nonzero((t15 > int(m["t"][e])) & (t15 <= int(m["t"][xi])))[0]
        put("structural_failure", bool((C15[js] < fl).any()) if len(js) else False)
        test = edge - BR.THESIS_ATR * atr_k
        rec = sum(1 for j in js if j >= 1 and C15[j - 1] <= test and C15[j] > edge and t15[j - 1] > int(m["t"][e]))
        put("reclaimed_tests", rec)
        # exits
        first = min(base, key=lambda p: p["xi"])
        tp1 = str(base[0]["why"]).startswith("target")
        put("first_exit_why", first["why"])
        put("pre_tp1_exit", None if tp1 else base[0]["why"])
        k1 = int(base[0]["xi"]) if tp1 else xi
        put("overnight_before_tp1", bool(m["sid"][k1] != s))
        put("reserved_session_exit", pd.Timestamp(int(r.exit_t), tz="UTC").tz_convert("America/New_York").date() in rs)
        # runners
        lg = {l["after"]: l for l in log}
        l1 = lg.get("TP1")
        dec = "no runner" if (not tp1 or len(base) < 2) else ("closed" if l1 is None or l1["stop"] is None else
                                                              ("sized" if l1.get("kept_w") else "kept whole"))
        put("runner_decision_tp1", dec)
        put("runner_keep_frac", (l1["kept_w"] / l1["remaining_w"]) if (l1 and l1.get("kept_w")) else None)
        if tp1 and len(Pp) > 1:
            rp = [p for p in Pp if p is not base[0]]
            last = max(p["xi"] for p in rp)
            put("runner_hold_min", (int(m["t"][last]) - int(m["t"][k1])) / MIN)
            put("runner_sessions_held", int(m["sid"][last] - m["sid"][k1]))
            put("runner_R", sum(p["w"] * (p["px"] - r.fill) / r.risk for p in rp))
            gap = 0.0
            for p in rp:
                ks = [k for k in range(k1 + 1, int(p["xi"]) + 1) if m["sid"][k] != m["sid"][k - 1]]
                gap += p["w"] * sum((m["open"][k] - m["close"][k - 1]) / r.risk for k in ks)
            put("runner_gap_R", gap)
        else:
            for k in ("runner_hold_min", "runner_sessions_held", "runner_R", "runner_gap_R"):
                put(k, None)
        prot = any(l["stop"] is not None for l in log)
        put("protected", prot)
        if prot and r.net_R < 0:
            ps = [p for p in Pp if p["why"] == "stop_gap" and p["xi"] > min(l["k"] for l in log if l["stop"] is not None)]
            cause = ("gap through protected stop" if ps else "costs (gross >= 0)" if r.gross_R >= 0
                     else "sized close below protection" if any(p["why"] == "runner_sized_close" for p in Pp) else "other")
        else:
            cause = None
        put("protected_net_loss_cause", cause)
        # classification inputs
        floor = max(R["risk"]["stop_floor_atr"] * atr_q, R["risk"]["stop_floor_usd"])
        put("n_type", bool(r.trigger_close - r.stop <= atr_q or r.trigger_close - r.stop < floor))
        put("friction_band", TF.band(C.stress_round_trip_per_share / r.risk))
        put("regime", ctx[sym]["regime"].get(s, "n/a"))
        vq = ctx[sym]["vol_q"]
        ap = atr_q / r.trigger_close
        put("vol_tercile", "low" if ap < vq[0] else ("mid" if ap < vq[1] else "high"))
        put("n_plan_targets", len(base))
        hits = [str(p["why"]).startswith("target") for p in base]
        put("tp_pattern", "none" if not hits[0] else ("all" if all(hits) else f"TP1..TP{sum(hits)}"))
        for i, b_ in enumerate((2, 3)):
            put(f"tp{b_}_hit_plan", hits[b_ - 1] if len(base) >= b_ else None)
        # integer accounting
        for B_ in BUDGETS:
            usd, zero, q0 = integer_pnl(r, Pp, log, B_, C)
            put(f"int_usd_{int(B_)}", usd); put(f"int_zero_{int(B_)}", zero); put(f"q0_{int(B_)}", q0)
    y = x.assign(**cols)
    y["n_targets"] = y.n_plan_targets
    y["tp2_hit"], y["tp3_hit"] = y.tp2_hit_plan, y.tp3_hit_plan
    y["net_u"] = y.net_R * y.risk / y.u
    y["net_R_1p5"] = y.gross_R - 1.5 * C.stress_round_trip_per_share / y.risk
    return y


# ===================================================================== summaries
def core(x, C):
    out = {"n": int(len(x))}
    for lab, col in (("gross", "gross_R"), ("base", "base_R"), ("stressed", "net_R"), ("stressed_x1.5", "net_R_1p5")):
        v = x[col]
        out[lab] = {"net_R": round(float(v.sum()), 3), "exp_R": round(float(v.mean()), 4) if len(v) else None,
                    "PF": round(pf(v), 3) if pf(v) is not None else None, "win_rate": round(float((v > 0).mean()), 4) if len(v) else None}
    t2, t3 = x[x.n_plan_targets >= 2], x[x.n_plan_targets >= 3]
    out.update({"win_rate_stressed": out["stressed"]["win_rate"], "tp1_rate": round(float(x.tp1_hit.astype(bool).mean()), 4),
                "tp2_rate_of_2plus": round(float(t2.tp2_hit_plan.astype(bool).mean()), 4) if len(t2) else None,
                "tp3_rate_of_3": round(float(t3.tp3_hit_plan.astype(bool).mean()), 4) if len(t3) else None,
                **dd_stats(x),
                "avg_win_R": round(float(x.net_R[x.net_R > 0].mean()), 4), "avg_loss_R": round(float(x.net_R[x.net_R <= 0].mean()), 4),
                "mfe_R_median": round(float(x.mfe_R.median()), 3), "mae_R_median": round(float(x.mae_R.median()), 3),
                "mfe_u_swing_median": round(float(x.mfe_u_swing.median()), 3), "mae_u_swing_median": round(float(x.mae_u_swing.median()), 3),
                "net_u": round(float(x.net_u.sum()), 3),
                "by_year": grp(x, "year"), "positive_years": int((x.groupby("year").net_R.sum() > 0).sum()),
                "by_instrument": grp(x, "instrument"),
                "net_R_ex_top15": round(float(x.net_R.sort_values(ascending=False).iloc[15:].sum()), 3),
                "top15_net_R": round(float(x.net_R.sort_values(ascending=False).iloc[:15].sum()), 3),
                "overnight": grp(x, "overnight"), "reserved_session_exits": grp(x[x.reserved_session_exit], "instrument")})
    return out


def criteria(s, ref, bk):
    c = {}
    c["1_stressed_expectancy"] = {"value": s["stressed"]["exp_R"], "threshold": round(ref["stressed_expectancy_R"] + .05, 4),
                                  "pass": s["stressed"]["exp_R"] >= ref["stressed_expectancy_R"] + .05 - 1e-12}
    c["2_stressed_PF"] = {"value": s["stressed"]["PF"], "threshold": 1.35, "pass": (s["stressed"]["PF"] or 0) >= 1.35}
    c["3_max_drawdown"] = {"value": s["max_dd_R"], "threshold": ref["max_drawdown_R"], "pass": s["max_dd_R"] <= ref["max_drawdown_R"] + 1e-9}
    inst = {k: v["net_R"] for k, v in s["by_instrument"].items()}
    c["4_positive_years_and_instruments"] = {"value": {"positive_years": s["positive_years"], "by_instrument": inst},
                                             "threshold": {"positive_years": ref["positive_years"], "instruments": "both > 0"},
                                             "pass": s["positive_years"] >= ref["positive_years"] and len(inst) == 2 and all(v > 0 for v in inst.values())}
    c["5_net_R_ex_top15"] = {"value": s["net_R_ex_top15"], "threshold": ref["stressed_net_R_ex_top15"],
                             "pass": s["net_R_ex_top15"] >= ref["stressed_net_R_ex_top15"] - 1e-9}
    c["6_net_R_at_1.5x_stressed"] = {"value": s["stressed_x1.5"]["net_R"], "threshold": "> 0", "pass": s["stressed_x1.5"]["net_R"] > 0}
    if bk == "setup":
        c["7_setup_trades"] = {"value": s["n"], "threshold": 110, "pass": s["n"] >= 110}
    return c


def objectives(s):
    w, e, p, d = s["win_rate_stressed"], s["stressed"]["exp_R"], s["stressed"]["PF"] or 0, s["max_dd_R"]
    return {"win_rate_65_75": {"value": w, "met": .65 <= w <= .75, "gap": round(.65 - w, 4) if w < .65 else 0},
            "stressed_expectancy_ge_0.30R": {"value": e, "met": e >= .30, "gap": round(.30 - e, 4) if e < .30 else 0},
            "PF_1.75_2.0": {"value": p, "met": 1.75 <= p <= 2.0, "at_least_1.75": p >= 1.75, "gap": round(1.75 - p, 3) if p < 1.75 else 0},
            "max_drawdown_le_15R": {"value": d, "met": d <= 15, "gap": round(d - 15, 3) if d > 15 else 0}}


def attribution(a, b, la, lb):
    """Matched opportunities: same entry (same fill minute), moved, new (V4 only, by A0's admitting-rule state), lost
    (A0 only, by V4's rejecting rule)."""
    A, Bx = a.set_index(KEY), b.set_index(KEY)

    def last_state(led, k):
        g = led[(led.instrument == k[0]) & (led.opp == k[1])]
        if not len(g):
            return "no decision row"
        r = g.iloc[-1]
        rs = r.get("reason")
        return f"{r['state']}" + (f": {rs}" if isinstance(rs, str) and rs else "")
    rows = []
    for k, r in Bx.iterrows():
        if k in A.index:
            ra = A.loc[k]
            cls = "same entry" if int(ra.e) == int(r.e) else "moved entry"
            rows.append({"instrument": k[0], "opp": k[1], "class": cls, "rule": None, "v4_net_R": r.net_R, "a0_net_R": ra.net_R,
                         "v4_net_u": r.net_u, "a0_net_u": ra.net_u, "v4_tp1": bool(r.tp1_hit), "a0_tp1": bool(ra.tp1_hit),
                         "v4_pre_tp1_exit": r.pre_tp1_exit, "a0_pre_tp1_exit": ra.pre_tp1_exit,
                         "v4_xi": int(r.xi), "a0_first_exit_xi": None, "year": r.year})
        else:
            rows.append({"instrument": k[0], "opp": k[1], "class": "new", "rule": last_state(la, k), "v4_net_R": r.net_R, "a0_net_R": None,
                         "v4_net_u": r.net_u, "a0_net_u": None, "v4_tp1": bool(r.tp1_hit), "a0_tp1": None,
                         "v4_pre_tp1_exit": r.pre_tp1_exit, "a0_pre_tp1_exit": None, "year": r.year})
    for k, ra in A.iterrows():
        if k not in Bx.index:
            rows.append({"instrument": k[0], "opp": k[1], "class": "lost", "rule": last_state(lb, k), "v4_net_R": None, "a0_net_R": ra.net_R,
                         "v4_net_u": None, "a0_net_u": ra.net_u, "v4_tp1": None, "a0_tp1": bool(ra.tp1_hit),
                         "v4_pre_tp1_exit": None, "a0_pre_tp1_exit": ra.pre_tp1_exit, "year": ra.year})
    d = pd.DataFrame(rows)
    summ = {}
    for c, g in d.groupby("class"):
        summ[c] = {"n": int(len(g)), "v4_net_R": round(float(g.v4_net_R.fillna(0).sum()), 3),
                   "a0_net_R": round(float(g.a0_net_R.fillna(0).sum()), 3)}
        if c in ("new", "lost"):
            summ[c]["by_rule"] = {str(k): {"n": int(len(h)), "net_R": round(float((h.v4_net_R if c == "new" else h.a0_net_R).sum()), 3)}
                                  for k, h in g.groupby("rule")}
    return d, summ


def distinctions(a, b, att, P, C):
    """Contract reporting.required_distinctions 1-6 (a = A0 x R3, b = V4, same book)."""
    out = {}
    # 1 entry quality vs nearer targets
    q = {}
    for n, x in (("A0", a), ("V4", b)):
        q[n] = {"n": int(len(x)),
                **{f"median_mfe_u_{t}": round(float(x[f"mfe_u_{t}"].median()), 3) for t in ("60m", "session", "swing")},
                **{f"median_mae_u_{t}": round(float(x[f"mae_u_{t}"].median()), 3) for t in ("60m", "session", "swing")},
                "plus1u_first_share": {k: round(float(v), 3) for k, v in x.plus1u_first.value_counts(normalize=True).items()},
                "tp1_rate": round(float(x.tp1_hit.astype(bool).mean()), 3),
                "tp1_rate_capped": {"n": int(x.tp1_capped.sum()), "rate": round(float(x[x.tp1_capped].tp1_hit.astype(bool).mean()), 3) if x.tp1_capped.any() else None},
                "tp1_rate_uncapped": {"n": int((~x.tp1_capped).sum()), "rate": round(float(x[~x.tp1_capped].tp1_hit.astype(bool).mean()), 3) if (~x.tp1_capped).any() else None},
                "a0_tp1_price_reached_rate": round(float(x.a0_tp1_price_reached.mean()), 3),
                "median_tp1_distance_u": round(float(((x.tps.map(lambda t: json.loads(t)[0] if isinstance(t, str) else t[0])) - x.fill).div(x.u).median()), 3)}
    sm = att[att["class"] == "same entry"]
    mk = sm.set_index(KEY).index
    am, bm = a.set_index(KEY).loc[mk], b.set_index(KEY).loc[mk]
    q["matched_same_entry"] = {"n": int(len(mk)), "v4_tp1_rate": round(float(bm.tp1_hit.astype(bool).mean()), 3) if len(mk) else None,
                               "a0_tp1_rate": round(float(am.tp1_hit.astype(bool).mean()), 3) if len(mk) else None,
                               "a0_tp1_price_reached_in_v4_trade": round(float(bm.a0_tp1_price_reached.mean()), 3) if len(mk) else None}
    out["1_entry_quality_vs_nearer_targets"] = q
    # 2 unnecessary stop-outs vs structural failures (matched same or moved entries)
    both = att[att["class"].isin(["same entry", "moved entry"])].set_index(KEY)
    A, Bx = a.set_index(KEY), b.set_index(KEY)
    stopy = ("stop", "stop_gap")
    avoided, bothst = [], []
    for k in both.index:
        ra, rb = A.loc[k], Bx.loc[k]
        if ra.pre_tp1_exit in stopy:
            if rb.pre_tp1_exit in stopy:
                bothst.append({"key": k, "extra_loss_u": rb.net_u - ra.net_u, "extra_loss_R": rb.net_R - ra.net_R,
                               "genuine_failure": bool(rb.structural_failure), "v4_net_u": rb.net_u, "a0_net_u": ra.net_u})
            else:
                avoided.append({"key": k, "v4_net_R": rb.net_R, "v4_net_u": rb.net_u, "v4_tp1": bool(rb.tp1_hit), "a0_net_R": ra.net_R})
    av, bs = pd.DataFrame(avoided), pd.DataFrame(bothst)
    out["2_stopouts"] = {
        "avoided_a0_stopouts": {"n": int(len(av)), "v4_net_R": round(float(av.v4_net_R.sum()), 3) if len(av) else 0,
                                "a0_net_R_same_trades": round(float(av.a0_net_R.sum()), 3) if len(av) else 0,
                                "went_on_to_tp1": int(av.v4_tp1.sum()) if len(av) else 0,
                                "v4_net_positive": int((av.v4_net_R > 0).sum()) if len(av) else 0},
        "stopped_under_both": {"n": int(len(bs)), "extra_loss_u_sum": round(float(bs.extra_loss_u.sum()), 3) if len(bs) else 0,
                               "extra_loss_R_sum": round(float(bs.extra_loss_R.sum()), 3) if len(bs) else 0,
                               "genuine_structural_failure": int(bs.genuine_failure.sum()) if len(bs) else 0,
                               "extra_loss_u_on_genuine_failures": round(float(bs[bs.genuine_failure].extra_loss_u.sum()), 3) if len(bs) else 0},
        "v4_pre_tp1_stops": {"n": int(b.pre_tp1_exit.isin(stopy).sum()), "loss_u_sum": round(float(b[b.pre_tp1_exit.isin(stopy)].net_u.sum()), 3),
                             "with_structural_failure": int((b.pre_tp1_exit.isin(stopy) & b.structural_failure).sum()),
                             "wider_than_A0": int((b.pre_tp1_exit.isin(stopy) & b.stop_wider_than_A0).sum())},
        "a0_pre_tp1_stops": {"n": int(a.pre_tp1_exit.isin(stopy).sum()), "loss_u_sum": round(float(a[a.pre_tp1_exit.isin(stopy)].net_u.sum()), 3),
                             "with_structural_failure": int((a.pre_tp1_exit.isin(stopy) & a.structural_failure).sum())}}
    # 3 runner retention vs overnight exposure
    rr = {}
    for n, x in (("A0", a), ("V4", b)):
        y = x[x.runner_R.notna()]
        rr[n] = {"runners": int(len(y)), "decisions_after_tp1": x.runner_decision_tp1.value_counts().to_dict(),
                 "keep_frac_median_sized": round(float(x.runner_keep_frac.dropna().median()), 3) if x.runner_keep_frac.notna().any() else None,
                 "keep_frac_quartiles_sized": [round(float(z), 3) for z in x.runner_keep_frac.dropna().quantile([.25, .5, .75])] if x.runner_keep_frac.notna().any() else None,
                 "runner_hold_min_median": round(float(y.runner_hold_min.median()), 1) if len(y) else None,
                 "runner_held_overnight": int((y.runner_sessions_held > 0).sum()),
                 "runner_R_intraday": round(float(y[y.runner_sessions_held == 0].runner_R.sum()), 3),
                 "runner_R_overnight": round(float(y[y.runner_sessions_held > 0].runner_R.sum()), 3),
                 "runner_gap_R": round(float(y.runner_gap_R.sum()), 3),
                 "by_decision": {k: {"n": int(len(g)), "runner_R": round(float(g.runner_R.sum()), 3), "net_R": round(float(g.net_R.sum()), 3)}
                                 for k, g in y.groupby("runner_decision_tp1")},
                 "overnight_before_tp1": {"n": int(x.overnight_before_tp1.sum()), "net_R": round(float(x[x.overnight_before_tp1].net_R.sum()), 3)}}
    out["3_runner_retention_vs_overnight"] = rr
    # 4 sizing and the R denominator
    dd = {}
    for n, x in (("A0", a), ("V4", b)):
        price = float(x.net_u.sum())
        dd[n] = {"net_R": round(float(x.net_R.sum()), 3), "net_u (fixed A0 unit)": round(price, 3),
                 "denominator_effect_R": round(float(x.net_R.sum()) - price, 3),
                 "median_R_over_u": round(float(x.R_over_u.median()), 3),
                 "constant_dollar_1000_per_R_usd": round(float(x.net_R.sum() * 1000), 0),
                 "constant_dollar_1000_per_u_usd": round(price * 1000, 0)}
    dd["V4_minus_A0"] = {"net_R": round(dd["V4"]["net_R"] - dd["A0"]["net_R"], 3),
                         "price_outcome_u": round(dd["V4"]["net_u (fixed A0 unit)"] - dd["A0"]["net_u (fixed A0 unit)"], 3),
                         "denominator_effect_R": round(dd["V4"]["denominator_effect_R"] - dd["A0"]["denominator_effect_R"], 3)}
    out["4_sizing_and_R_denominator"] = dd
    # 5 whole position vs target hits
    out["5_whole_position_vs_target_hits"] = {n: {"by_pattern": {k: {"n": int(len(g)), "net_R": round(float(g.net_R.sum()), 3),
                                                                    "exp_R": round(float(g.net_R.mean()), 4)} for k, g in x.groupby("tp_pattern")},
                                                 "tp1_then_net_loss": {"n": int((x.tp1_hit.astype(bool) & (x.net_R <= 0)).sum()),
                                                                       "net_R": round(float(x[x.tp1_hit.astype(bool) & (x.net_R <= 0)].net_R.sum()), 3)},
                                                 "net_R_distribution": [round(float(z), 3) for z in x.net_R.quantile([.1, .25, .5, .75, .9])]}
                                             for n, x in (("A0", a), ("V4", b))}
    # 6 integer quantities
    iq = {}
    for n, x in (("A0", a), ("V4", b)):
        iq[n] = {}
        for B_ in BUDGETS:
            k = int(B_)
            ok = x[x[f"q0_{k}"] > 0]
            iq[n][f"${k}_per_R"] = {"trades_takeable": int(len(ok)), "trades_not_takeable": int((x[f"q0_{k}"] == 0).sum()),
                                    "integer_net_usd": round(float(ok[f"int_usd_{k}"].sum()), 0),
                                    "integer_net_R": round(float(ok[f"int_usd_{k}"].sum() / B_), 3),
                                    "fractional_net_R_same_trades": round(float(ok.net_R.sum()), 3),
                                    "fractional_net_R_all": round(float(x.net_R.sum()), 3),
                                    "trades_with_zero_share_portion": int(x[f"int_zero_{k}"].sum())}
    out["6_integer_vs_fractional"] = iq
    return out


def exits_geometry(x, C):
    st = x[x.pre_tp1_exit.isin(["stop", "stop_gap"])]
    th = x[x.first_exit_why == "thesis_exit"]
    q = lambda v: [round(float(z), 3) for z in v.quantile([.1, .25, .5, .75, .9])] if len(v) else None
    bands = pd.cut(x.W_over_u, [0, 1, 1.5, 2, 3, np.inf], right=False)
    return {"geometry_quantiles_u": {c: q(x[c]) for c in ("W_anchor_u", "W_cap_u", "theta_anchor_u", "theta_cap_u", "Rrisk_anchor_u", "Rrisk_cap_u", "R_over_u")},
            "fill_minus_cap_u": q(x.fill_minus_cap_u), "fill_minus_anchor_u": q(x.fill_minus_anchor_u),
            "thesis_exits": {"n": int(len(th)), "realized_R": q(th.net_R), "loss_vs_theta": q((th.fill - th.exit) / (th.theta_cap_u * th.u)) if len(th) else None},
            "pre_tp1_stop_exits": {"n": int(len(st)), "realized_R": q(st.net_R), "gap_exits": int((st.pre_tp1_exit == "stop_gap").sum()),
                                   "wider_than_A0": int(st.stop_wider_than_A0.sum())},
            "trades_with_reclaimed_tests": int((x.reclaimed_tests > 0).sum()),
            "exit_paths": pd.Series("|".join(x.portion_why).split("|")).value_counts().to_dict(),
            "by_W_over_u_band": {str(k): {"n": int(len(g)), "net_R": round(float(g.net_R.sum()), 3), "exp_R": round(float(g.net_R.mean()), 4) if len(g) else None,
                                          "tp1": round(float(g.tp1_hit.astype(bool).mean()), 3) if len(g) else None,
                                          "tp2_of_2plus": round(float(g[g.n_plan_targets >= 2].tp2_hit_plan.astype(bool).mean()), 3) if (g.n_plan_targets >= 2).any() else None}
                                 for k, g in x.groupby(bands, observed=False)},
            "protected_exits_with_net_loss": x[x.protected_net_loss_cause.notna()][["instrument", "opp", "net_R", "gross_R", "protected_net_loss_cause", "portion_why"]].to_dict("records")}


def cohorts(x):
    d = x.trigger_delay_bars.clip(upper=3).map({1: "1 bar", 2: "2 bars", 3: "3+ bars"}).fillna("other")
    y = x.assign(delay=d)
    return {c: grp(y, c) for c in ("breakout_type", "tp1_source", "fallback_active", "area", "n_type", "friction_band", "delay",
                                   "regime", "vol_tercile", "instrument", "year", "overnight", "stop_wider_than_A0", "tp1_capped")}


# ===================================================================== main
def run_book(R, P, C, rows, pre, bk, flags, refs, ST, OI):
    info = {}
    tr, led, legs = V4.replay(R, P, C, rows, pre, bk == "portfolio", flags, refs, ST, OI, info)
    x = attach(P1.diagnostics(tr, P, C), legs, P, R)
    return x, led, legs, info


def portions(legs):
    rows = []
    for (s, e), (Pp, _) in legs.items():
        for i, p in enumerate(Pp):
            rows.append({"instrument": s, "e": e, "i": i, "w": p["w"], "tp": p["tp"], "stop": p["stop"], "xi": p["xi"], "px": p["px"],
                         "why": p["why"], "pending": bool(p.get("pending", False))})
    return pd.DataFrame(rows)


def main(mode, out):
    import b1v2 as B
    import model as F
    from cont import lows5
    import b1v4_verify as VF
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rec_path = out / "execution_record.jsonl"
    head = git("rev-parse", "HEAD")
    me = sha(__file__)
    rec = {"start_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "mode": mode, "head": head, "script_sha256": me}
    with rec_path.open("a") as f:
        f.write(json.dumps({**rec, "status": "started"}) + "\n")
    chk = {}
    cs = verify_checksums()
    chk["frozen_checksums"] = all(cs.values())
    chk["frozen_commit_is_ancestor"] = subprocess.run(["git", "merge-base", "--is-ancestor", FROZEN, "HEAD"], cwd=HERE).returncode == 0
    if mode == "run":
        rec_sha = (HERE / "b1v4_eval.sha256").read_text().split()[0]
        chk["eval_script_matches_committed_checksum"] = rec_sha == me
        chk["eval_script_committed_unmodified"] = git("status", "--porcelain", "--", "b1v4_eval.py", "b1v4_eval.sha256") == ""
    chk["verifier_checks_all_pass"] = json.loads((HERE / "evidence/v4_verify/checks.json").read_text())["all_pass"]
    if not all(chk.values()):
        with rec_path.open("a") as f:
            f.write(json.dumps({**rec, "status": "refused", "checks": chk, "checksums": cs}) + "\n")
        raise SystemExit(f"pre-run integrity failed: {chk}")

    R, R3, P, FIVE, ST, reserved, _ = V4.prepare(ASPS / "dev")
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    OI = V4.opp_index(P)
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    ctx = daily_context(P)
    a0, cand = BR.Flags.a0(), (BR.Flags.v4() if mode == "run" else BR.Flags.a0())
    name = "V4" if mode == "run" else "A0dry"
    ia, pre_a = V4.intents(R, R3, P, a0)
    ic, pre_c = V4.intents(R, R3, P, cand)
    books = {}
    for arm, flags, rows, pre in (("A0", a0, ia, pre_a), (name, cand, ic, pre_c)):
        for bk in ("setup", "portfolio"):
            x, led, legs, info = run_book(R, P, C, rows, pre, bk, flags, refs, ST, OI)
            x = enrich(x, legs, info, P, ST, R, C, ctx, reserved)
            books[arm, bk] = (x, led, legs, info)
            print(arm, bk, "trades", len(x), flush=True)
    # in-run integrity: A0 equals the committed ledgers; candidate audits (same audits as the frozen verifier)
    for bk in ("setup", "portfolio"):
        prev = pd.read_csv(HERE / f"evidence/c1/BASE_{bk}_trades.csv.gz", float_precision="round_trip")
        g = books["A0", bk][0]
        chk[f"A0_rerun_equals_committed_{bk}"] = bool(len(prev) == len(g) and all((prev[c].to_numpy() == g[c].to_numpy()).all() for c in P1.COLS)
                                                      and np.allclose(prev.net_R, g.net_R, atol=0, rtol=0))
        if mode != "run":
            continue                                    # A0 plan records lack V4 keys; A0 is checked by equality above
        x, led, legs, info = books[name, bk]
        aud = VF.audit_book(R, P, C, ST, OI, x, led, legs, info, reserved, bk == "portfolio")
        for k, v in aud.items():
            if isinstance(v, (bool, np.bool_)):
                chk[f"{name}_{bk}_{k}"] = bool(v)
    integrity = all(bool(v) for v in chk.values())
    # shadow: entry inside supply (V4) / natural-minimum (dry run) rejections, setup book, never mixed
    if mode == "run":
        sf, why = dataclasses.replace(BR.Flags.v4(), entry_inside_supply=False), SUPPLY
    else:
        sf, why = dataclasses.replace(BR.Flags.a0(), natural_clause=False), NAT
    led_c = books[name, "setup"][1]
    rej = set(map(tuple, led_c[led_c.reason == why][KEY].to_numpy()))
    isf, pre_sf = V4.intents(R, R3, P, sf)
    xs, _, legs_s, info_s = run_book(R, P, C, isf, pre_sf, "setup", sf, refs, ST, OI)
    xs = enrich(xs, legs_s, info_s, P, ST, R, C, ctx, reserved)
    sh = xs[[tuple(k) in rej for k in xs[KEY].to_numpy()]]
    # summaries
    res = {"mode": mode, "frozen_implementation": FROZEN, "head": head, "eval_script_sha256": me, "integrity_checks": chk,
           "integrity_all_pass": integrity, "R_convention": "engine ledger R = (exit - fill) / plan risk, plan risk = anchor_limit - stop "
           "(the convention of the committed A0 reference values; the contract's conventions line that says fill - stop is inaccurate)"}
    att, att_s = {}, {}
    for bk in ("setup", "portfolio"):
        a, b = books["A0", bk][0], books[name, bk][0]
        sa, sb = core(a, C), core(b, C)
        ref = CONTRACT["a0_reference_values"][bk]
        res.setdefault("A0_reference_reproduced", {})[bk] = {
            "stressed_net_R": abs(sa["stressed"]["net_R"] - ref["stressed_net_R"]) < .006,
            "max_drawdown_R": abs(sa["max_dd_R"] - ref["max_drawdown_R"]) < .006,
            "positive_years": sa["positive_years"] == ref["positive_years"],
            "ex_top15": abs(sa["net_R_ex_top15"] - ref["stressed_net_R_ex_top15"]) < .006,
            "x1.5": abs(sa["stressed_x1.5"]["net_R"] - ref["net_R_at_1.5x_stressed"]) < .006}
        crit = criteria(sb, ref, bk)
        crit["8_integrity"] = {"value": integrity, "pass": integrity}
        att[bk], att_s[bk] = attribution(a, b, books["A0", bk][1], books[name, bk][1])
        res.setdefault("books", {})[bk] = {
            "A0": sa, name: sb, "criteria": crit, "all_criteria_pass": all(c["pass"] for c in crit.values()),
            "objectives": {"A0": objectives(sa), name: objectives(sb)},
            "established_summary": {"A0": {**P1.arm_summary(R, P, C, a, books["A0", bk][1]), **extras(a)},
                                    name: {**P1.arm_summary(R, P, C, b, books[name, bk][1]), **extras(b)}},
            "weekly_bootstrap_vs_A0": P1.weekly_diff(a, b),
            "attribution": att_s[bk], "distinctions": distinctions(a, b, att[bk], P, C),
            "exits_geometry": {"A0": exits_geometry(a, C), name: exits_geometry(b, C)},
            "cohorts": {"A0": cohorts(a), name: cohorts(b)}}
    res["shadow_setup"] = {"rule": why, "rejected_opportunities": len(rej), "shadow_trades": core(sh, C) if len(sh) else {"n": 0},
                           "note": "simulated under the same contract; never mixed into results"}
    # files
    for (arm, bk), (x, led, legs, _) in books.items():
        x.to_csv(out / f"{arm}_{bk}_trades.csv.gz", index=False)
        led.to_csv(out / f"{arm}_{bk}_orders.csv.gz", index=False)
        portions(legs).to_csv(out / f"{arm}_{bk}_portions.csv.gz", index=False)
    sh.to_csv(out / f"shadow_{name}_setup_trades.csv.gz", index=False)
    for bk, d in att.items():
        d.to_csv(out / f"attribution_{bk}.csv.gz", index=False)
    (out / "results.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    with rec_path.open("a") as f:
        f.write(json.dumps({**rec, "end_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "status": "completed",
                            "integrity_all_pass": integrity}) + "\n")
    print(json.dumps({"integrity_all_pass": integrity, "failed_checks": [k for k, v in chk.items() if not v],
                      "A0_reference_reproduced": res["A0_reference_reproduced"]}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
