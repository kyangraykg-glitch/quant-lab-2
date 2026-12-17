"""B1 V4 implementation integrity on development data (authorized: baseline reproduction and integrity testing only).

No V4 performance statistic is computed, printed or stored: no net R, expectancy, win rate, PF or drawdown of any V4
book. V4 books are replayed in memory only to audit mechanics (timing, caps, stops, thesis exits, targets, runner
sizing, partial-exit accounting, portfolio constraints); only pass/fail results and counts of audited events are written.
The A0 x R3 reproduction compares against the committed ledgers (evidence/c1/BASE_*).

Run from research/asps/source: python ../b1v3/b1v4_verify.py ../b1v3/evidence/v4_verify"""
import io
import json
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
from rev_run import attach  # noqa: E402

MIN = rev.MIN
TOL = 1e-9


def same_frame(a, b):
    """Exact equality on the committed columns (NaN == NaN)."""
    cols = [c for c in a.columns if c in b.columns]
    missing = [c for c in a.columns if c not in b.columns]
    bad = []
    if len(a) != len(b):
        return False, {"rows": (len(a), len(b))}
    for c in cols:
        x, y = a[c].reset_index(drop=True), b[c].reset_index(drop=True)
        eq = (x == y) | (x.isna() & y.isna())
        if not bool(eq.all()):
            try:
                xf, yf = pd.to_numeric(x), pd.to_numeric(y)
                if bool(((xf == yf) | (xf.isna() & yf.isna())).all()):
                    continue
            except (ValueError, TypeError):
                pass
            if not bool((x.astype(str) == y.astype(str)).all()):
                bad.append(c)
    return not bad and not missing, {"columns_compared": len(cols), "mismatched": bad, "missing_in_new": missing}


def main(out):
    import b1v2 as B
    import model as F
    from cont import lows5
    import rev2
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    R, R3, P, FIVE, ST, reserved, (c5, sess) = V4.prepare(ASPS / "dev")
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    OI = V4.opp_index(P)
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    chk, notes = {}, {}

    # ------------------------------------------------------------------ 1. A0 x R3 reproduction (all V4 switches off)
    a0 = BR.Flags.a0()
    ia_v4, pre = V4.intents(R, R3, P, a0)
    ia, pre0 = B.intents_a(R, R3, P)
    chk["a0_intents_equal_b1v2_intents_a"] = rev2.key(ia_v4) == rev2.key(ia) and pre == pre0
    for bk in ("setup", "portfolio"):
        tr, led, legs = V4.replay(R, P, C, ia, pre, bk == "portfolio", a0, refs, ST, OI)
        x = attach(P1.diagnostics(tr, P, C), legs, P, R)
        prev = pd.read_csv(HERE / f"evidence/c1/BASE_{bk}_trades.csv.gz", float_precision="round_trip")
        x2 = pd.read_csv(io.StringIO(x.to_csv(index=False)), float_precision="round_trip")
        ok, d = same_frame(prev, x2)
        chk[f"a0_reproduces_committed_{bk}_trades"] = ok
        notes[f"a0_{bk}_trades"] = d
        pl = pd.read_csv(HERE / f"evidence/c1/BASE_{bk}_orders.csv.gz", float_precision="round_trip")
        l2 = pd.read_csv(io.StringIO(led.to_csv(index=False)), float_precision="round_trip")
        ok, d = same_frame(pl, l2)
        chk[f"a0_reproduces_committed_{bk}_orders"] = ok
        notes[f"a0_{bk}_orders"] = d
        # the frozen rev.managed R3 path, run now, must give identical legs
        legs_r3 = {}
        sym_of = {id(P[s][1]): s for s in P}
        with rev.managed("R3", legs_r3, sym_of, refs):
            tr3, _ = B.replay(R, P, C, ia, pre, bk == "portfolio")
        chk[f"a0_legs_equal_rev_R3_{bk}"] = legs_r3.keys() == legs.keys() and all(
            [{k: v for k, v in p.items()} for p in legs[key][0]] == legs_r3[key][0] and legs[key][1] == legs_r3[key][1] for key in legs)
        print("A0", bk, {k: v for k, v in chk.items() if bk in k}, flush=True)
    if not all(chk.values()):
        (out / "checks.json").write_text(json.dumps({"checks": chk, "notes": notes}, indent=1, default=str))
        raise SystemExit("A0 reproduction failed: stop")

    chk["capacity_checker_accepts_committed_A0_portfolio"] = capacity_ok(
        pd.read_csv(HERE / "evidence/c1/BASE_portfolio_trades.csv.gz"), R["portfolio"]["max_total"])

    # ------------------------------------------------------------------ 2. V4 mechanics (in memory; no performance)
    v4 = BR.Flags.v4()
    iv, prev4 = V4.intents(R, R3, P, v4)
    same_TI = {}
    for r in iv:
        same_TI.setdefault((r["instrument"], r["opp"]), set()).add((r["T"], r["I"]))
    chk["one_decision_equivalent_to_rearm (T, I constant per opportunity)"] = all(len(v) == 1 for v in same_TI.values())
    audit = {}
    for bk in ("setup", "portfolio"):
        info = {}
        tr, led, legs = V4.replay(R, P, C, iv, prev4, bk == "portfolio", v4, refs, ST, OI, info)
        audit[bk] = audit_book(R, P, C, ST, OI, tr, led, legs, info, reserved, bk == "portfolio")
        print("V4 audit", bk, "all audits pass:", all(bool(v) for v in audit[bk].values() if isinstance(v, (bool, np.bool_))), flush=True)
        if bk == "setup":
            sized_events = [(s, l["k"], int(str(o).split(":")[1])) for (s, e), (Pp, log) in legs.items()
                            for l in log for o in [tr.set_index(["instrument", "e"]).loc[(s, e), "opp"]] if l.get("kept_w")]
            dec_sample = [(r["instrument"], r["opp"], r["t"]) for r in led.to_dict("records") if r.get("state") in ("order_filled", "order_canceled", "qualification_rejected")]
            V4tr, V4legs, V4info = tr, legs, info
    for bk in audit:
        for k, v in audit[bk].items():
            if isinstance(v, (bool, np.bool_)):
                chk[f"v4_{bk}_{k}"] = v

    # ------------------------------------------------------------------ 3. causality with structure regeneration
    rng = np.random.default_rng(23)
    pick = [dec_sample[i] for i in rng.choice(len(dec_sample), min(12, len(dec_sample)), replace=False)]
    chk["causality_decisions_with_regenerated_structure"], notes["causality"] = causality(R, R3, P, ST, OI, C, pick, c5, sess, reserved)
    # runner references: perturb everything after the event and regenerate 15m fractals and the 5m tracker
    chk["perturbation_runner_refs"], notes["perturbation_runner_refs"] = perturb_refs(R, P, FIVE, refs, sized_events, rng)
    # thesis signal: closes after the signal bar perturbed -> same signal bar
    chk["perturbation_thesis_signal"], notes["perturbation_thesis_signal"] = perturb_thesis(R, P, V4tr, V4legs, V4info, rng)

    res = {"checks": chk, "all_pass": all(bool(v) for v in chk.values()), "notes": notes,
           "audit_counts": {bk: {k: v for k, v in a.items() if not isinstance(v, (bool, np.bool_))} for bk, a in audit.items()},
           "statement": "No V4 performance statistic was computed; V4 books were replayed in memory for mechanics audits only."}
    (out / "checks.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(json.dumps({"all_pass": res["all_pass"], "failed": [k for k, v in chk.items() if not v]}, indent=1))
    if not res["all_pass"]:
        raise SystemExit("integrity failure")


# ====================================================================== audits
def audit_book(R, P, C, ST, OI, tr, led, legs, info, reserved, portfolio):
    slip, tt = C.market_exit_slippage_per_share, C.target_trade_through_per_share
    a = {}
    # ---- plans (every decision with a plan)
    plans = [{**v, "sym": key[0]} for key, v in info.items() if v["reason"] is None]
    a["plans_audited"] = len(plans)
    ok = {"stop_never_tighter_than_A0": True, "stop_not_below_area_base_unless_A0": True, "cap_never_looser_than_A0": True,
          "TP1_above_cap": True, "swing_cap_at_cap": True, "room_W_ge_u": True, "no_obstacle_inside_supply": True,
          "targets_ascending": True}
    for v in plans:
        s0, s = v["s0"], v["stop"]
        ok["stop_never_tighter_than_A0"] &= s <= s0 + TOL
        aq = v["atr_q"]
        if v["z_base"] is not None:
            ok["stop_not_below_area_base_unless_A0"] &= s >= min(s0, v["z_base"] - BR.STOP_BUF_ATR * aq) - 1e-9
        u = v["u"]
        ok["cap_never_looser_than_A0"] &= v["limit"] <= v["anchor"] + BR.CAP_R * u + TOL
        ok["TP1_above_cap"] &= v["target"] > v["limit"] + tt
        ok["swing_cap_at_cap"] &= v["limit"] - s <= R["risk"]["stop_cap_atr"]["swing"] * aq + TOL
        ok["room_W_ge_u"] &= v["W_theoretical_gross_at_anchor"] >= u - 1e-9
        ok["targets_ascending"] &= all(b > a for a, b in zip(v["tps"], v["tps"][1:]))
        obs = BR.obstacle_set(v["zones_q"], v["anchor_limit"], v["ctrl"], R["areas"]["significant_strength"], aq, BR.Flags.v4())
        ok["no_obstacle_inside_supply"] &= (not obs) or obs[0][0] >= v["limit"] + BR.MERGE_ATR * aq
    a.update(ok)
    # ---- orders and fills
    fl = led[led.state == "order_filled"]
    cn = led[led.state == "order_canceled"]
    a["fills_audited"], a["cancels_audited"] = len(fl), len(cn)
    a["fill_one_minute_after_decision"] = bool(((fl.fill_ns.astype("int64") - fl.t) == MIN).all())
    a["fill_le_cap"] = bool((fl.fill <= fl.limit + 1e-10).all())
    a["fill_is_min_cap_open_plus_slip"] = bool(np.allclose(fl.fill, np.minimum(fl.limit, fl.arrival_open + C.entry_slippage_per_share), atol=1e-12, rtol=0))
    a["cancels_only_when_open_above_cap"] = bool(((cn.arrival_open + C.entry_slippage_per_share > cn.limit + 1e-10) | cn.arrival_open.isna()).all())
    a["no_trade_in_reserved_session"] = not pd.DatetimeIndex(tr.session).isin(reserved).any()
    a["one_fill_per_opportunity"] = not tr.duplicated(["instrument", "opp"]).any()
    # ---- portfolio
    if portfolio:
        okc = capacity_ok(tr, R["portfolio"]["max_total"])
        a["portfolio_capacity_respected"] = bool(okc)
    # ---- exits
    cnt = {k: 0 for k in ("stop", "stop_gap", "target", "target_gap_capped", "thesis_exit", "runner_closed_no_valid_stop",
                          "runner_sized_close", "scheduled_open", "fill_beyond_stop_unwind")}
    ok = {"portions_sum_to_one": True, "trade_exit_is_weighted_portion_exit": True, "R_is_exit_minus_fill_over_risk": True,
          "stop_exit_at_stop_minus_slip_and_low_touch": True, "stop_gap_at_open_le_stop": True,
          "target_exit_at_target_with_trade_through": True, "targets_fill_in_order": True,
          "same_minute_stop_and_target_resolved_as_stop": True, "first_touch_exit": True,
          "thesis_exit_at_first_accepted_signal": True, "thesis_never_after_a_target": True,
          "sized_runner_weights_bounded": True, "sized_runner_stop_tighter_and_below_price": True,
          "sized_runner_planned_protection": True, "sized_runner_allocation_proportional": True,
          "pending_closed_at_next_open": True, "stop_never_loosened": True}
    budget = []
    trx = tr.set_index(["instrument", "e"])
    for (sym, e), (Pp, log) in legs.items():
        X, m = P[sym][0], P[sym][1]
        r = trx.loc[(sym, e)]
        fill, risk, stop0 = float(r.fill), float(r.risk), float(r.stop)
        ok["portions_sum_to_one"] &= abs(sum(p["w"] for p in Pp) - 1) < 1e-12
        ok["trade_exit_is_weighted_portion_exit"] &= abs(sum(p["w"] * p["px"] for p in Pp) - float(r.exit)) < 1e-9
        ok["R_is_exit_minus_fill_over_risk"] &= abs((float(r.exit) - fill) / risk - float(r.R)) < 1e-9
        tps = [p["tp"] for p in Pp if not p.get("pending")]
        hits = [p for p in Pp if not p.get("pending") and str(p["why"]).startswith("target")]
        first_target_xi = min([p["xi"] for p in hits], default=None)
        for i in range(len(hits) - 1):
            ok["targets_fill_in_order"] &= hits[i]["xi"] <= hits[i + 1]["xi"]
        for p in Pp:
            cnt[p["why"]] = cnt.get(p["why"], 0) + 1
            k = p["xi"]
            if p["why"] == "stop":
                ok["stop_exit_at_stop_minus_slip_and_low_touch"] &= m["low"][k] <= p["stop"] + 1e-12 and abs(p["px"] - (p["stop"] - slip)) < 1e-12
            elif p["why"] == "stop_gap":
                ok["stop_gap_at_open_le_stop"] &= m["open"][k] <= p["stop"] + 1e-12 and abs(p["px"] - (m["open"][k] - slip)) < 1e-12
            elif p["why"] in ("target", "target_gap_capped"):
                ok["target_exit_at_target_with_trade_through"] &= p["px"] == p["tp"] and (m["high"][k] >= p["tp"] + tt or m["open"][k] >= p["tp"] + tt)
                ok["same_minute_stop_and_target_resolved_as_stop"] &= not (m["low"][k] <= p["stop"])
        # first touch before any management change: the first portion exit of the trade is the first event in time
        first_k = min(p["xi"] for p in Pp)
        lo, hi, op = m["low"], m["high"], m["open"]
        th_sig = None
        if True:
            o = OI[sym, r.opp]
            k0 = int(o["j0"])
            edge, atrk = float(o["level"]), float(X["cx"]["A"].iat[k0])
            t15, C15 = X["cx"]["t"].to_numpy(), X["cx"]["C"].to_numpy(float)
            s = int(m["sid"][e])
            end = int(m["flat"][min(s + R["session"]["swing_sessions"] - 1, len(m["flat"]) - 1)])
            j = int(r.jd) + 1
            while j < len(t15) and t15[j] < m["t"][end]:            # brute force, independent of thesis_signal
                if t15[j] > m["t"][e] and C15[j - 1] <= edge - BR.THESIS_ATR * atrk + 1e-9 and C15[j] <= edge + 1e-9:
                    th_sig = int(np.searchsorted(m["t"], t15[j] + MIN, "left"))
                    break
                j += 1
            if th_sig is not None and th_sig >= end:
                th_sig = None
        # brute-force first event among: stop (low/open <= stop0), TP1 (high/open >= tp1 + tt), thesis minute
        tp1 = tps[0]
        exp_k, exp_why = None, None
        for k in range(e, len(m["t"])):
            if k == th_sig:
                exp_k, exp_why = k, "thesis"
                break
            if k > e and op[k] <= stop0:
                exp_k, exp_why = k, "stop_gap"; break
            if k > e and op[k] >= tp1 + tt:
                exp_k, exp_why = k, "target"; break
            if k == end:
                exp_k, exp_why = k, "scheduled_open"; break
            if lo[k] <= stop0:
                exp_k, exp_why = k, "stop"; break
            if k > e and hi[k] >= tp1 + tt:
                exp_k, exp_why = k, "target"; break
        if fill > stop0:
            ok["first_touch_exit"] &= first_k == exp_k
            if exp_why == "thesis":
                ok["thesis_exit_at_first_accepted_signal"] &= all(p["xi"] == exp_k for p in Pp) and \
                    all(p["why"] in ("thesis_exit", "stop_gap") for p in Pp)
            th_portions = [p for p in Pp if p["why"] == "thesis_exit"]
            if th_portions:
                ok["thesis_exit_at_first_accepted_signal"] &= exp_why == "thesis"
                ok["thesis_never_after_a_target"] &= first_target_xi is None or first_target_xi > th_portions[0]["xi"]
        # runner management
        for l in log:
            if l["stop"] is not None:
                ok["stop_never_loosened"] &= l["stop"] > l["prev_stop"]
            if not l.get("kept_w"):
                continue
            k = l["k"]
            kw, wr = l["kept_w"], l["remaining_w"]
            ok["sized_runner_weights_bounded"] &= 0 < kw < wr + 1e-12 and abs(kw + l["closed_w"] - wr) < 1e-12
            ok["sized_runner_stop_tighter_and_below_price"] &= l["stop"] > l["prev_stop"] and l["stop"] < m["low"][k]
            need = 0.0 if l["after"] == "TP1" else None
            if need is not None:
                ok["sized_runner_planned_protection"] &= l["protected_R"] >= need - 1e-9
            pend = [p for p in Pp if p.get("pending") and p["born"] == k]
            ok["pending_closed_at_next_open"] &= len(pend) == len(l["split"]) and all(
                p["xi"] == k + 1 and p["why"] == "runner_sized_close" and abs(p["px"] - (m["open"][k + 1] - slip)) < 1e-12 for p in pend)
            ratios = [kp / (kp + cp) for _, kp, cp in l["split"]]
            ok["sized_runner_allocation_proportional"] &= max(ratios) - min(ratios) < 1e-12 and abs(ratios[0] - kw / wr) < 1e-12
            budget += [risk / kp for _, kp, _ in l["split"]]   # 1R dollar budget at which this kept portion is one share
    a.update(ok)
    a["exit_paths_exercised"] = {k: v > 0 for k, v in cnt.items()}   # coverage only: per-path counts are outcome-adjacent
    if budget:
        a["integer_quantity_1R_budget_for_one_share_per_kept_portion_usd"] = {
            "n": len(budget), "q25": round(float(np.quantile(budget, .25)), 2), "median": round(float(np.median(budget)), 2),
            "q75": round(float(np.quantile(budget, .75)), 2), "max": round(float(max(budget)), 2)}
    return a


# ====================================================================== causality
def causality(R, R3, P, ST, OI, C, pick, c5, sess, reserved):
    """For each sampled decision: drop every minute after the decision time, rebuild bars, context, zones, structure
    (raw swings, structure_pass, controlling levels), opportunities and intents from that prefix only, and recompute
    the V4 plan. It must equal the full-history plan."""
    from lab5 import data
    from scripts import strategy_v2 as S
    from strategy import engine as G, engine_v2 as V
    import b1v2 as B
    rows, by = [], {}
    full_rows, _ = V4.intents(R, R3, P, BR.Flags.v4())
    fr = {(r["instrument"], r["opp"], r["t"]): r for r in full_rows}
    for sym, opp, t in pick:
        r = fr[sym, opp, t]
        x = V4.decision_inputs(P, ST, OI, r)
        z = P[sym][0]["zones"][r["jd"]]
        full = BR.plan(R, z, r["trigger_close"], r["atr"], x["edge"], x["atr_k"], x["low_k"], x["z_base"], x["ctrl"], C,
                       BR.Flags.v4(), I=r["I"])
        paths = sorted((ASPS / "dev/data/cache/lab5").glob(f"{sym}_sip_split_1m_*.csv.gz"))
        xm = pd.concat([pd.read_csv(p, index_col="start", float_precision="round_trip") for p in paths])
        xm.index = pd.to_datetime(xm.index, utc=True)
        xm = xm.sort_index()
        xm = xm[~xm.index.duplicated()]
        xm = xm[xm.index + pd.Timedelta(minutes=1) <= pd.Timestamp(t, tz="UTC")]       # minutes ended by t only
        bars = data.build_bars(c5, xm, sess)
        X = V.context(R, c5, bars, sess)
        mask = S.allowed_mask(R, X, [2016, 2021], sess, reserved)
        mask &= ~pd.DatetimeIndex(X["cx"]["session"]).isin(sess.index[-R["session"]["swing_sessions"]:])
        Pp = {sym: (X, None, V.opportunities(R, X), mask)}
        STp = {sym: V4.controlling(R, c5, X, bars)}
        OIp = V4.opp_index(Pp)
        rows_p, _ = V4.intents(R, R3, Pp, BR.Flags.v4())
        rp = [q for q in rows_p if q["opp"] == opp and q["t"] == t]
        if len(rp) != 1:
            rows.append({"sym": sym, "opp": opp, "t": t, "equal": False, "why": "decision row not reproduced"})
            continue
        rp = rp[0]
        xp = V4.decision_inputs(Pp, STp, OIp, rp)
        zp = X["zones"][rp["jd"]]
        trunc = BR.plan(R, zp, rp["trigger_close"], rp["atr"], xp["edge"], xp["atr_k"], xp["low_k"], xp["z_base"], xp["ctrl"], C,
                        BR.Flags.v4(), I=rp["I"])
        eq = (full[1] == trunc[1]) and ((full[0] is None and trunc[0] is None) or
                                         (full[0] is not None and trunc[0] is not None and _deq(full[0], trunc[0])))
        eq &= {k: v for k, v in x.items()} == {k: v for k, v in xp.items()} if all(np.isfinite(v) for v in x["ctrl"]) else \
            [str(v) for v in x.values()] == [str(v) for v in xp.values()]
        eq &= np.array_equal(z, zp)
        rows.append({"sym": sym, "opp": opp, "t": t, "equal": bool(eq), "reason": full[1]})
        print("causality", sym, opp, eq, flush=True)
    return all(r["equal"] for r in rows), rows


def _deq(a, b):
    if a.keys() != b.keys():
        return False
    for k in a:
        va, vb = a[k], b[k]
        if isinstance(va, list):
            if va != vb:
                return False
        elif isinstance(va, float):
            if not (va == vb or (np.isnan(va) and np.isnan(vb))):
                return False
        elif va != vb:
            return False
    return True


def perturb_refs(R, P, FIVE, refs, events, rng):
    from cont import lows5
    from lab5.structure.common import fractal_idx
    if not events:
        return True, {"sampled": 0, "note": "no sized-runner events"}
    samp = [events[i] for i in rng.choice(len(events), min(40, len(events)), replace=False)]
    same = 0
    fn = R["internal"]["fractal_n"]
    for sym, k, kb in samp:
        X, m = P[sym][0], P[sym][1]
        t0 = int(m["t"][k])
        cx = X["cx"].copy()
        cut = cx["t"].to_numpy() > t0
        H, L, Cc = (cx[c].to_numpy(float).copy() for c in ("H", "L", "C"))
        H[cut], L[cut], Cc[cut] = 1e6, 1.0, 1.0
        cx["H"], cx["L"], cx["C"] = H, L, Cc
        hi, lo = fractal_idx(pd.DataFrame({"high": H, "low": L}), fn)
        frac = {1: (hi, hi + fn, H[hi]), -1: (lo, lo + fn, L[lo])}
        f = dict(FIVE[sym])
        c5m = f["end5"] > t0
        for c in ("H5", "L5", "C5", "O5"):
            f[c] = np.where(c5m, 1.0, f[c])
        rf = rev.Refs({**X, "cx": cx, "frac": frac}, f, lows5(f))
        same += int((refs[sym].ref15(kb, t0)[0], refs[sym].ref5(kb, t0)[0]) == (rf.ref15(kb, t0)[0], rf.ref5(kb, t0)[0]))
    return same == len(samp), {"sampled": len(samp), "unchanged": same}


def capacity_ok(tr, max_total):
    """Frozen b1v2.replay rule: at the submission minute t, positions with exit_t > t are active; a fill requires
    its instrument inactive and fewer than max_total active. tr rows are in submission order."""
    rows = list(tr[["instrument", "t", "exit_t"]].itertuples(index=False))
    ok = True
    for i, (s, t, _) in enumerate(rows):
        act = [o for o in rows[:i] if o[2] > t]
        ok &= all(o[0] != s for o in act) and len(act) < max_total
    return bool(ok)


def perturb_thesis(R, P, tr, legs, info, rng):
    """Thesis-signal causality on development data. For every V4 setup trade the acceptance signal is computed over
    the whole swing horizon (ignoring earlier exits, so the sample is not empty when stops pre-empt the signal); all
    15m closes after the signal bar are then perturbed and the signal must not move. Also counts how many signals
    fell before the trade's actual exit (those must be the executed thesis exits)."""
    n = same = pre_empted = executed = 0
    for r in tr.itertuples():
        Pp, _ = legs[r.instrument, r.e]
        v = info[r.instrument, r.opp, r.t]
        X, m = P[r.instrument][0], P[r.instrument][1]
        t15, C15 = X["cx"]["t"].to_numpy(), X["cx"]["C"].to_numpy(float)
        s = int(m["sid"][r.e])
        end = int(m["flat"][min(s + R["session"]["swing_sessions"] - 1, len(m["flat"]) - 1)])
        test = v["edge"] - BR.THESIS_ATR * v["atr_k"]
        a, j = V4.thesis_signal(t15, C15, int(v["q"]), int(m["t"][r.e]), int(m["t"][end]), v["edge"], test, m["t"])
        if a is None:
            continue
        xi = max(p["xi"] for p in Pp)
        if a < xi or (a == xi and any(p["why"] == "thesis_exit" for p in Pp)):
            executed += int(any(p["why"] in ("thesis_exit",) or (p["why"] == "stop_gap" and p["xi"] == a) for p in Pp))
        else:
            pre_empted += 1
        C2 = C15.copy()
        C2[j + 1:] = rng.uniform(0.5, 2.0, len(C2) - j - 1) * C2[j + 1:]
        b, _ = V4.thesis_signal(t15, C2, int(v["q"]), int(m["t"][r.e]), int(m["t"][end]), v["edge"], test, m["t"])
        n += 1
        same += int(a == b)
    return n > 0 and same == n, {"signals_over_horizon": n, "unchanged_after_perturbation": same,
                                 "signal_after_actual_exit (pre-empted by stop/target/flat)": pre_empted,
                                 "signal_before_exit_executed": executed}


if __name__ == "__main__":
    main(sys.argv[1])
