"""B1 D5 single historical evaluation (frozen at ce160a7; contract b1d5_contract.json; criteria B1_D5_SPEC.md §8.6).

No strategy logic: D5 = b1d5.intents_d5 under b1d5.configuration_d5 through b1v2.replay with rev.managed('R3');
A0 x R3 and N re-run through the same code and asserted equal to their committed ledgers (evidence/n/).
Measurements follow spec §8 (validity, common-unit entry quality, friction, context, attribution).

Run from research/asps/source:
  python ../b1v3/b1d5_eval.py run ../b1v3/evidence/d5_eval      the one authorized run (refuses unless committed)
  python ../b1v3/b1d5_eval.py dryrun <scratch dir>                 pipeline check: A0 in the candidate slot, no D5 outcome
"""
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import b1d5 as D  # noqa: E402
import natrisk as N  # noqa: E402
import phase1 as P1  # noqa: E402
import rev  # noqa: E402
import tradefeat as TF  # noqa: E402
from rev_run import attach  # noqa: E402

MIN = rev.MIN
DAY = 86400 * 10**9
KEY = ["instrument", "opp"]
FROZEN = "ce160a7d553717f9ff95d2cd3345af5b5d1f7177"
CONTRACT = json.loads((HERE / "b1d5_contract.json").read_text())
NAT = "decision risk at or under natural minimum"
FT_ATR = CONTRACT["measurement"]["validity"]["follow_through_atr"]
EXT_CUTS = CONTRACT["measurement"]["extension_tercile_cuts_atr"]
EDGE_TOL, KWIN = CONTRACT["measurement"]["matching"]["edge_tol_atr"], CONTRACT["measurement"]["matching"]["k_window_bars"]


# ===================================================================== integrity
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True)


def integrity(mode):
    chk = {}
    for line in (HERE / "b1d5_freeze.sha256").read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        h, p = line.split()
        chk[f"frozen:{p}"] = sha(ASPS / p) == h
    chk["frozen_commit_is_ancestor"] = git("merge-base", "--is-ancestor", FROZEN, "HEAD").returncode == 0
    if mode == "run":
        rec = (HERE / "b1d5_eval.sha256").read_text().split()[0]
        chk["eval_script_matches_committed_checksum"] = sha(Path(__file__)) == rec
        chk["eval_script_committed_unmodified"] = git("status", "--porcelain", "--", "b1d5_eval.py", "b1d5_eval.sha256").stdout.strip() == ""
    return chk


# ===================================================================== statistics
def pf(v):
    g, l_ = v[v > 0].sum(), -v[v < 0].sum()
    return float(g / l_) if l_ > 0 else None


def dd_stats(x):
    if not len(x):
        return {"max_dd_R": 0.0, "longest_underwater_days": 0.0}
    y = x.sort_values(["exit_t", "fill_ns"])
    eq = y.net_R.cumsum().to_numpy()
    t = y.exit_t.to_numpy().astype("int64")
    peak = np.maximum.accumulate(np.r_[0.0, eq])[1:]
    longest, start, best, best_t = 0.0, None, 0.0, int(y.fill_ns.min())
    for ti, e in zip(t, eq):
        if e >= best - 1e-12:
            if start is not None:
                longest, start = max(longest, (ti - start) / DAY), None
            best, best_t = max(best, e), ti
        elif start is None:
            start = best_t
    if start is not None:
        longest = max(longest, (t[-1] - start) / DAY)
    return {"max_dd_R": round(float((peak - eq).max()), 3), "longest_underwater_days": round(longest, 1)}


def r3(v):
    return None if v is None or (isinstance(v, float) and not np.isfinite(v)) else round(float(v), 4)


def summ(x):
    if not len(x):
        return {"n": 0}
    o = {"n": int(len(x))}
    for lab, col in (("gross", "gross_R"), ("base", "base_R"), ("stressed", "net_R")):
        v = x[col]
        o[lab] = {"net_R": r3(v.sum()), "exp_R": r3(v.mean()), "PF": r3(pf(v)), "win": r3((v > 0).mean())}
    o.update(net_R=r3(x.net_R.sum()), exp_R=r3(x.net_R.mean()), PF=r3(pf(x.net_R)), win=r3((x.net_R > 0).mean()),
             tp1=r3(x.tp1_hit.astype(bool).mean()), net_usd_ps_atr_mean=r3(x.net_atr.mean()),
             avg_win=r3(x.net_R[x.net_R > 0].mean()), avg_loss=r3(x.net_R[x.net_R <= 0].mean()),
             mfe_R_med=r3(x.mfe_R.median()), mae_R_med=r3(x.mae_R.median()),
             mfe60_atr_med=r3(x.mfe60_atr.median()), mae60_atr_med=r3(x.mae60_atr.median()),
             fwd60_atr_mean=r3(x.fwd60_atr.mean()), fwd_sess_atr_mean=r3(x.fwd_sess_atr.mean()),
             risk_atr_med=r3(x.risk_atr.median()), fill_edge_atr_med=r3(x.fill_edge_atr.median()),
             tp1_dist_atr_med=r3(x.tp1_dist_atr.median()), cost_R=r3((x.gross_R - x.net_R).sum()))
    return o


def grp(x, col):
    return {str(k): summ(g) for k, g in x.groupby(col, dropna=False)}


def full(x):
    t2, t3 = x[x.n_targets >= 2], x[x.n_targets >= 3]
    o = summ(x)
    if not len(x):
        return o
    o.update(dd_stats(x))
    o.update(tp2_rate=r3(t2.tp2_hit.astype(bool).mean()) if len(t2) else None,
             tp3_rate=r3(t3.tp3_hit.astype(bool).mean()) if len(t3) else None,
             positive_years=int((x.groupby("year").net_R.sum() > 0).sum()),
             ex_top15=r3(x.net_R.sort_values(ascending=False).iloc[15:].sum()),
             top15_R=r3(x.net_R.sort_values(ascending=False).iloc[:15].sum()),
             by_year=grp(x, "year"), by_instrument=grp(x, "instrument"), by_band=grp(x, "band"),
             by_type=grp(x, "type"), by_validity=grp(x, "validity"), by_overnight=grp(x, "overnight"),
             by_hold=grp(x, "hold_class"), lt10_net_R=r3(x[x.cost_share < .10].net_R.sum()),
             validity_rates={k: r3(v) for k, v in x.validity.value_counts(normalize=True).items()})
    return o


def boot_diff(a, b, n=4000, seed=7):
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(n)]
    return {"diff": r3(a.mean() - b.mean()), "ci95": [r3(np.quantile(d, .025)), r3(np.quantile(d, .975))]}


# ===================================================================== per-trade enrichment (spec §8.1-8.3)
def levels(P):
    return {s: {o["id"]: (float(o["level"]), int(o["j0"])) for o in P[s][2] if o["fam"] == "A" and o["d"] == 1} for s in P}


def enrich(x, P, R, C, LV, arm):
    if not len(x):
        return x
    swing = R["session"]["swing_sessions"]
    buf = R["structure"]["break_buffer_atr"]
    cols = {}

    def put(k, v):
        cols.setdefault(k, []).append(v)
    for r in x.itertuples():
        X, m = P[r.instrument][0], P[r.instrument][1]
        cx = X["cx"]
        t15, C15 = cx["t"].to_numpy(), cx["C"].to_numpy(float)
        if str(r.opp).startswith(D.OPP_PREFIX):
            edge, kb = float(r.edge), int(r.k)
        else:
            edge, kb = LV[r.instrument][r.opp]
        atr = float(r.atr)
        e, xi = int(r.e), int(r.xi)
        s = int(m["sid"][e])
        flat_s = int(m["flat"][s])
        end = int(m["flat"][min(s + swing - 1, len(m["flat"]) - 1)])
        hi, lo = m["high"], m["low"]
        put("edge", edge); put("kb", kb)
        jt = int(r.jd) if str(r.opp).startswith(D.OPP_PREFIX) else kb    # type where the 1H rejection was evaluated
        put("type", D.context_type(cx["st1h"].iat[jt], int(cx["al1h"].iat[jt])))
        put("fill_edge_atr", (r.fill - edge) / atr); put("risk_atr", r.risk / atr)
        put("tp1_dist_atr", (json.loads(r.tps)[0] - r.fill) / atr if isinstance(r.tps, str) else (r.target - r.fill) / atr)
        put("cost_share", C.stress_round_trip_per_share / r.risk); put("band", TF.band(C.stress_round_trip_per_share / r.risk))
        put("net_atr", r.net_R * r.risk / atr)                    # stressed net $ per share / ATR
        put("gross_atr", r.gross_R * r.risk / atr)
        for h in (30, 60):
            put(f"fwd{h}_atr", (m["open"][min(e + h, flat_s)] - r.fill) / atr)
        put("fwd_sess_atr", (m["open"][flat_s] - r.fill) / atr)
        b60 = max(min(e + 59, flat_s - 1), e)
        put("mfe60_atr", (hi[e:b60 + 1].max() - r.fill) / atr); put("mae60_atr", (r.fill - lo[e:b60 + 1].min()) / atr)
        bs = max(flat_s - 1, e)
        put("mfe_sess_atr", (hi[e:bs + 1].max() - r.fill) / atr); put("mae_sess_atr", (r.fill - lo[e:bs + 1].min()) / atr)
        # validity over the fixed window (independent of exits)
        up = np.nonzero(hi[e:end] >= r.fill + FT_ATR * atr)[0]
        t_up = int(m["t"][e + up[0]]) + MIN if len(up) else None
        js = np.nonzero((t15 > int(m["t"][e])) & (t15 <= int(m["t"][end])))[0]
        fj = js[C15[js] <= edge - buf * atr] if len(js) else js
        t_fail = int(t15[fj[0]]) if len(fj) else None
        v = ("follow-through" if t_up is not None and (t_fail is None or t_up <= t_fail) else
             "structural failure" if t_fail is not None else "neither")
        put("validity", v)
        put("unconfirmed_15m", bool(C15[kb] < edge + buf * atr) if str(r.opp).startswith(D.OPP_PREFIX) else False)
        put("hold_class", "overnight" if bool(r.overnight) else "intraday")
        ce = (r.trigger_close - edge) / atr
        put("ext_tercile", "low" if ce <= EXT_CUTS[0] else ("mid" if ce <= EXT_CUTS[1] else "extended"))
    return x.assign(**cols)


# ===================================================================== matching and attribution (spec §8.2, §8.5)
def match_a0(d5, P, LV):
    """D5 opportunity -> first A0 opportunity on the same level (|edge diff| <= 0.25 ATR, k_A in [k_D, k_D + 26))."""
    out = {}
    for r in d5.itertuples():
        best = None
        for oid, (lvl, kA) in LV[r.instrument].items():
            if abs(lvl - r.edge) <= EDGE_TOL * r.atr and r.k <= kA < r.k + KWIN:
                cand = (kA, abs(lvl - r.edge), oid)
                best = cand if best is None or cand < best else best
        out[r.instrument, r.opp] = best[2] if best else None
    return out


def pair_stats(d, a, tag):
    if not len(d):
        return {"n": 0}
    j = d.merge(a, on=["instrument", "opp_a0"], suffixes=("_d", "_a"))
    if not len(j):
        return {"n": 0}
    adv = (j.fill_a - j.fill_d) / j.atr_d
    return {"n": int(len(j)), "reference": tag,
            "entry_price_advantage_atr_mean": r3(adv.mean()), "entry_price_advantage_atr_med": r3(adv.median()),
            "D5_exited_before_ref_fill": int((j.exit_t_d <= j.fill_ns_a).sum()),
            "net_atr_D5_mean": r3(j.net_atr_d.mean()), "net_atr_ref_mean": r3(j.net_atr_a.mean()),
            "net_atr_diff": boot_diff(j.net_atr_d, j.net_atr_a),
            "paired_net_atr_diff_mean": r3((j.net_atr_d - j.net_atr_a).mean()),
            "net_R_D5": r3(j.net_R_d.sum()), "net_R_ref": r3(j.net_R_a.sum()),
            "win_D5": r3((j.net_R_d > 0).mean()), "win_ref": r3((j.net_R_a > 0).mean()),
            "fwd60_atr_D5": r3(j.fwd60_atr_d.mean()), "fwd60_atr_ref": r3(j.fwd60_atr_a.mean()),
            "mfe60_atr_D5_med": r3(j.mfe60_atr_d.median()), "mfe60_atr_ref_med": r3(j.mfe60_atr_a.median()),
            "mae60_atr_D5_med": r3(j.mae60_atr_d.median()), "mae60_atr_ref_med": r3(j.mae60_atr_a.median()),
            "risk_atr_D5_med": r3(j.risk_atr_d.median()), "risk_atr_ref_med": r3(j.risk_atr_a.median()),
            "tp1_dist_atr_D5_med": r3(j.tp1_dist_atr_d.median()), "tp1_dist_atr_ref_med": r3(j.tp1_dist_atr_a.median()),
            "validity_D5": j.validity_d.value_counts().to_dict(), "validity_ref": j.validity_a.value_counts().to_dict()}


def attribution(d5, a0, n, a0_orders, M):
    d5 = d5.assign(opp_a0=[M[(r.instrument, r.opp)] for r in d5.itertuples()])
    traded = set(zip(a0.instrument, a0.opp))
    nat = set(zip(a0_orders[a0_orders.reason == NAT].instrument, a0_orders[a0_orders.reason == NAT].opp))
    grpcol = []
    for r in d5.itertuples():
        k = (r.instrument, r.opp_a0)
        grpcol.append("U no A0 opportunity" if r.opp_a0 is None else "M A0 traded" if k in traded
                      else "E A0 natural-minimum rejection" if k in nat else "F A0 other non-trade")
    d5 = d5.assign(attr_group=grpcol)
    a0m = a0.assign(opp_a0=a0.opp)
    nm = n.assign(opp_a0=n.opp)
    matched_a0 = set(zip(d5.instrument, d5.opp_a0))
    lost = a0[[(i, o) not in matched_a0 for i, o in zip(a0.instrument, a0.opp)]]
    out = {"groups": grp(d5, "attr_group"),
           "L_A0_trades_without_D5_trade": summ(lost),
           "pairs_vs_A0": pair_stats(d5[d5.attr_group == "M A0 traded"], a0m, "A0"),
           "pairs_vs_N_all": pair_stats(d5[d5.opp_a0.notna()], nm, "N"),
           "pairs_vs_N_natural_enabled": pair_stats(d5[d5.attr_group == "E A0 natural-minimum rejection"], nm, "N"),
           "recovered_winners": int(((d5.attr_group != "M A0 traded") & (d5.net_R > 0)).sum()),
           "added_losers": int(((d5.attr_group != "M A0 traded") & (d5.net_R <= 0)).sum()),
           "lost_A0_winners": int((lost.net_R > 0).sum()), "lost_A0_losers": int((lost.net_R <= 0).sum()),
           "by_type_and_group": {t: grp(g, "attr_group") for t, g in d5.groupby("type")}}
    return out, d5


# ===================================================================== in-run assertions (D5 ledgers)
def runner_integrity(x, legs, P):
    ok = {"portions_sum_to_one": True, "stop_below_event_low": True, "stop_tighter": True, "protected_positive_tp1": True}
    for r in x.itertuples():
        Pp, log = legs[r.instrument, r.e]
        m = P[r.instrument][1]
        ok["portions_sum_to_one"] &= abs(sum(p["w"] for p in Pp) - 1) < 1e-12
        for l in log:
            if l["stop"] is None:
                continue
            ok["stop_below_event_low"] &= bool(l["stop"] < m["low"][l["k"]])
            ok["stop_tighter"] &= bool(l["stop"] > l["prev_stop"])
            if l["after"] == "TP1":
                ok["protected_positive_tp1"] &= bool(l["protected_R"] > 0)
    return ok


# ===================================================================== main
def main(mode, out):
    import b1v2 as B
    import model as F
    from cont import lows5
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rec = {"mode": mode, "start_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "head": git("rev-parse", "HEAD").stdout.strip()}
    chk = integrity(mode)
    if not all(chk.values()):
        rec["integrity"] = chk
        (out / "execution_record.jsonl").open("a").write(json.dumps({**rec, "result": "refused: integrity"}) + "\n")
        raise SystemExit("integrity check failed: " + json.dumps(chk))
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    sym_of = {id(P[s][1]): s for s in P}
    LV = levels(P)
    ia, pre = B.intents_a(R, R3, P)
    rows_d5, it_d5 = D.intents_d5(R, P, FIVE)
    books, orders, legsd = {}, {}, {}

    def run(name, intents, pre_, ctx):
        for bk in ("setup", "portfolio"):
            legs = {}
            with ctx():
                with rev.managed("R3", legs, sym_of, refs):
                    tr, led = B.replay(R, P, C, intents, pre_, bk == "portfolio")
            x = attach(P1.diagnostics(tr, P, C), legs, P, R)
            assert not pd.DatetimeIndex(x.session).isin(reserved).any(), "reserved-session entry"
            assert not x.duplicated(KEY).any(), "duplicate opportunity trade"
            assert ((x.fill_ns - x.t) == MIN).all() and (x.fill <= x.limit + 1e-10).all(), "execution timing / cap"
            books[name, bk], orders[name, bk], legsd[name, bk] = x, led, legs
            print(name, bk, len(x), flush=True)

    import contextlib
    run("A0", ia, pre, contextlib.nullcontext)
    run("N", ia, pre, lambda: N.configuration_n(True))
    for nm in ("A0", "N"):
        for bk in ("setup", "portfolio"):
            prev = pd.read_csv(HERE / f"evidence/n/{'BASE' if nm == 'A0' else 'N'}_{bk}_trades.csv.gz", float_precision="round_trip")
            g = books[nm, bk]
            chk[f"{nm}_reproduces_committed_{bk}"] = bool(len(prev) == len(g) and all((prev[c].to_numpy() == g[c].to_numpy()).all() for c in P1.COLS))
    if mode == "dryrun":
        run("D5", ia, pre, contextlib.nullcontext)           # A0 in the candidate slot: no D5 outcome
    else:
        run("D5", it_d5, [], D.configuration_d5)
    for bk in ("setup", "portfolio"):
        chk.update({f"D5_{bk}_{k}": v for k, v in runner_integrity(books["D5", bk], legsd["D5", bk], P).items()})
    chk["all_pass"] = all(v for v in chk.values())
    if not chk["all_pass"]:
        (out / "execution_record.jsonl").open("a").write(json.dumps({**rec, "integrity": chk, "result": "failed checks"}) + "\n")
        raise SystemExit("in-run checks failed: " + json.dumps(chk))
    E = {k: enrich(v, P, R, C, LV, k[0]) for k, v in books.items()}
    res = {"mode": mode, "frozen": FROZEN, "head": rec["head"], "eval_script_sha256": sha(Path(__file__)), "checks": chk,
           "d5_recognition": pd.DataFrame(rows_d5).gate.value_counts().to_dict(), "d5_intents": len(it_d5), "books": {}}
    for bk in ("setup", "portfolio"):
        a0, n, d5 = E["A0", bk], E["N", bk], E["D5", bk]
        M = match_a0(d5, P, LV) if mode == "run" else {(r.instrument, r.opp): r.opp for r in d5.itertuples()}
        att, d5a = attribution(d5, a0, n, orders["A0", bk], M)
        E["D5", bk] = d5a
        b = {"A0": full(a0), "N": full(n), "D5": full(d5a), "attribution": att,
             "exp_diff_D5_minus_A0": boot_diff(d5a.net_R, a0.net_R),
             "D5_unconfirmed_x_validity": pd.crosstab(d5a.unconfirmed_15m, d5a.validity).to_dict() if len(d5a) else {},
             "D5_unconfirmed": grp(d5a, "unconfirmed_15m"), "D5_ext_tercile": grp(d5a, "ext_tercile"),
             "A0_ext_tercile": grp(a0, "ext_tercile"),
             "D5_order_states": orders["D5", bk].state.value_counts().to_dict(),
             "D5_rejections": orders["D5", bk].reason.value_counts().to_dict()}
        res["books"][bk] = b
    # criteria (spec §8.6)
    crit = {}
    for bk in ("setup", "portfolio"):
        a, d = res["books"][bk]["A0"], res["books"][bk]["D5"]
        crit[bk] = {"1_net_R": d["net_R"] > a["net_R"], "1_exp": d["exp_R"] > a["exp_R"], "2_PF": (d["PF"] or 0) > a["PF"],
                    "3_DD": d["max_dd_R"] <= a["max_dd_R"],
                    "4_instruments": all(v["net_R"] >= 0 for v in d["by_instrument"].values()),
                    "6_ex_top15": d["ex_top15"] > a["ex_top15"], "7_lt10": d["lt10_net_R"] > a["lt10_net_R"]}
        if bk == "setup":
            crit[bk]["5_years"] = d["positive_years"] >= 4
            pm = res["books"][bk]["attribution"]["pairs_vs_A0"]
            crit[bk]["8_matched_net_atr"] = bool(pm.get("n", 0) and pm["paired_net_atr_diff_mean"] > 0)
    reject = not all(v for c in crit.values() for v in c.values())
    p = res["books"]["portfolio"]["D5"]
    obj = {"exp_ge_0.30": p["exp_R"] >= .30, "PF_ge_1.75": (p["PF"] or 0) >= 1.75, "DD_le_15": p["max_dd_R"] <= 15,
           "win_ge_0.65": p["win"] >= .65}
    res["criteria"] = crit
    res["objectives_portfolio"] = obj
    res["decision"] = "REJECT" if reject else ("PROCEED TO VALIDATION (owner approval)" if all(obj.values()) else "RETAIN as development candidate")
    for (nm, bk), x in E.items():
        x.to_csv(out / f"{nm}_{bk}_trades.csv.gz", index=False)
        orders[nm, bk].to_csv(out / f"{nm}_{bk}_orders.csv.gz", index=False)
    pd.DataFrame(rows_d5).to_csv(out / "D5_recognition.csv.gz", index=False)
    (out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    (out / "execution_record.jsonl").open("a").write(json.dumps({**rec, "end_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                                                                 "result": "completed", "decision": res["decision"]}) + "\n")
    print(json.dumps({"decision": res["decision"], "criteria": crit, "objectives": obj}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
