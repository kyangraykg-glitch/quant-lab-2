"""Adaptive Playbook V1: single controlled run (FROZEN_SPEC.md). Usage: run_apv1.py DEV_DIR OUT_DIR CACHE_DIR

Order: data checksums -> recognition/decisions (all symbols, both sides) -> setup books (A, B, C, D, A/B/C)
-> A/B/C portfolio -> management controls on identical fills -> missed-opportunity attribution ->
benchmark comparison -> tables, credibility criteria, ledgers. Executes once; no parameters are varied."""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

import apv1 as Q
import model as F
from lab5 import config, data, stats_a2 as sa
from load import load
from run import episodes

HERE = Path(__file__).resolve().parent
SYMS = ("SPY", "QQQ", "IWM")
WEEK = 7 * 24 * 60 * F.MIN
CR = Q.SPEC["credibility"]
PRIO = {p: i for i, p in enumerate(Q.SPEC["portfolio"]["priority"] + ["D"])}


def verify_data(dev):
    want = dict(line.split()[::-1] for line in (HERE / "data_verification/REDOWNLOAD_GZ_SHA256SUMS").read_text().splitlines())
    have = sorted(p.name for p in (dev / "data/cache/lab5").glob("*.csv.gz"))
    assert have == sorted(want), "unexpected market-data files present"
    for f, h in want.items():
        assert hashlib.sha256((dev / "data/cache/lab5" / f).read_bytes()).hexdigest() == h, f
    return len(want)


# ===================================================================== execution cache
class Exec:
    def __init__(self, ctxs, C):
        self.ctxs, self.C, self.cache = ctxs, C, {}

    def __call__(self, row, uncapped=False):
        key = (row["id"], row["tau"], row["horizon"], uncapped)
        if key not in self.cache:
            self.cache[key] = Q.execute(self.ctxs[(row["sym"], row["d"])], row, self.C, uncapped)
        return self.cache[key]


def pair_ok(row, consumed):
    a = row["atr"] * Q.P_S["rearm_atr"]
    pl = row["plans"][row["horizon"]]
    return all(abs(row["T"] - T) > a or abs(pl["stop_pt"] - I) > a for T, I in consumed)


def trade_record(row, x, book):
    pl = row["plans"][row["horizon"]]
    r = {k: row[k] for k in ("id", "sym", "d", "pathway", "tau", "trigger", "T", "closeN", "atr", "horizon", "final2h", "label", "opposing_context")}
    r.update(side="long" if row["d"] > 0 else "short", year=pd.Timestamp(row["tau"], tz="UTC").year, book=book,
             score=pl["score"], grade=pl["grade"], n_obs=pl["n_obs"], **{f"cat_{k}": v for k, v in pl["cats"].items()},
             stop_src=pl["stop_src"], stopN=pl["stop"], targetN=pl["target"], anchorN=pl["anchor"], rho=pl["rho"],
             rr=pl["rr"], est_cost_R=pl["est_cost_R"], ceilingN=pl["ceiling"], natural_atr=pl["natural_atr"],
             flag_natural_gt_1atr=pl["flag_natural_gt_1atr"], flag_floor=pl["flag_floor"], flag_cap=pl["flag_cap"],
             options_qty=1 if row["horizon"] == "intraday" else 2,
             other_plan_qualified=row["plans"]["swing" if row["horizon"] == "intraday" else "intraday"]["qualified"])
    r.update({k: v for k, v in x.items() if k not in ("status",)})
    r["base_net"] = r["R"] - 0.02 / r["rho"]
    r["net"] = r["R"] - 0.04 / r["rho"]
    for c in ("ctrl_unchanged", "ctrl_partial"):
        r[f"{c}_net"] = r[f"{c}_R"] - 0.04 / r["rho"]
    return r


# ===================================================================== books
def setup_book(rows, ex, pathways, book):
    """Every qualifying decision on its own: no capacity, no frequency cap; one fill per ID; consumption."""
    by = defaultdict(list)
    for r in rows:
        if r["pathway"] in pathways and r.get("qualified"):
            by[r["id"]].append(r)
    trades, orders = [], []
    for oid, rs in by.items():
        consumed = []
        for r in sorted(rs, key=lambda z: z["tau"]):
            if not pair_ok(r, consumed):
                orders.append({"id": oid, "tau": r["tau"], "pathway": r["pathway"], "state": "stale_pair"})
                continue
            x = ex(r)
            orders.append({"id": oid, "tau": r["tau"], "pathway": r["pathway"], "horizon": r["horizon"], "state": x["status"],
                           "arrival_openN": x.get("arrival_openN")})
            if x["status"] == "filled":
                trades.append(trade_record(r, x, book))
                break
            consumed.append((r["T"], r["plans"][r["horizon"]]["stop_pt"]))
    return pd.DataFrame(trades), pd.DataFrame(orders)


def portfolio(rows, ex, pathways=("A", "B", "C")):
    rs = sorted([r for r in rows if r["pathway"] in pathways and r.get("qualified")],
                key=lambda z: (z["tau"], PRIO[z["pathway"]], z["sym"], z["id"]))
    p = Q.SPEC["portfolio"]
    dup = p["duplicate_minutes"] * F.MIN
    active, last_sub, done, consumed = {}, {}, set(), defaultdict(list)
    trades, orders = [], []
    for r in rs:
        sym, t = r["sym"], r["tau"]
        active = {s: v for s, v in active.items() if v > t}
        ev = {"id": r["id"], "sym": sym, "d": r["d"], "pathway": r["pathway"], "tau": t, "horizon": r["horizon"]}
        if r["id"] in done:
            ev["state"] = "lineage_already_filled"
        elif not pair_ok(r, consumed[r["id"]]):
            ev["state"] = "stale_pair"
        elif t - last_sub.get((sym, r["d"]), -10**30) < dup:
            ev["state"] = "duplicate_window"
        elif sym in active or len(active) >= p["max_total"]:
            ev["state"] = "capacity_blocked"
        else:
            last_sub[(sym, r["d"])] = t
            x = ex(r)
            ev["state"], ev["arrival_openN"] = x["status"], x.get("arrival_openN")
            if x["status"] == "filled":
                active[sym] = x["exit_t"]
                done.add(r["id"])
                trades.append(trade_record(r, x, "portfolio_ABC"))
            else:
                consumed[r["id"]].append((r["T"], r["plans"][r["horizon"]]["stop_pt"]))
        orders.append(ev)
    return pd.DataFrame(trades), pd.DataFrame(orders)


# ===================================================================== metrics
def ci(v, t, seed):
    if len(v) < 5:
        return [None, None]
    return [round(float(x), 4) for x in sa.block_bootstrap_t(np.asarray(v, float), np.asarray(t) // WEEK,
                                                             CR["bootstrap_reps"], seed, CR["alpha"])["ci"]]


def streak(v):
    best = cur = 0
    for x in v:
        cur = cur + 1 if x <= 0 else 0
        best = max(best, cur)
    return best


def metrics(tr, seed=CR["seed"], with_ci=True):
    if not len(tr):
        return {"fills": 0}
    tr = tr.sort_values("exit_t")
    v = tr.net.to_numpy()
    w, l = v[v > 0], v[v <= 0]
    real = np.cumsum(v)
    dd = float(np.max(np.maximum.accumulate(np.r_[0, real]) - np.r_[0, real]))
    out = {"fills": int(len(v)), "win_rate": float((v > 0).mean()), "gross_exp": float(tr.R.mean()),
           "base_net_exp": float(tr.base_net.mean()), "net_exp": float(v.mean()), "net_R": float(v.sum()),
           "pf": float(w.sum() / -l.sum()) if (l < 0).any() else None,
           "avg_win": float(w.mean()) if len(w) else None, "avg_loss": float(l.mean()) if len(l) else None,
           "max_dd_realized": dd, "longest_losing_streak": streak(v),
           "mfe_mean": float(tr.mfe_R.mean()), "mae_mean": float(tr.mae_R.mean()),
           "hold_min_median": float(tr.hold_min.median()), "cost_R_mean": float((0.04 / tr.rho).mean()),
           "overnight_R": float(tr.overnight_R.sum()), "exit_reasons": tr.why.value_counts().to_dict()}
    if with_ci:
        out["ci95"] = ci(v, tr.tau.to_numpy(), seed)
    return out


def table(tr, col):
    return {str(k): metrics(g, with_ci=True) for k, g in tr.groupby(col)} if len(tr) else {}


def credibility(tr):
    m = metrics(tr)
    if m["fills"] == 0:
        return {"fills": 0, "verdict": "inconclusive (no fills)"}
    yr = tr.groupby("year").net.sum()
    ins = tr.groupby("sym").net
    g = {"min_fills": m["fills"] >= CR["min_fills"],
         "min_per_instrument": bool((ins.size().reindex(list(SYMS)).fillna(0) >= CR["min_per_instrument"]).all()),
         "positive_expectancy": m["net_exp"] > 0,
         "ci_lower_gt_0": m["ci95"][0] is not None and m["ci95"][0] > CR["ci_lower_gt"],
         "pf_ge_1.2": (m["pf"] or 0) >= CR["min_pf"], "dd_le_15R": m["max_dd_realized"] <= CR["max_realized_dd"],
         "positive_years_ge_4": int((yr > 0).sum()) >= CR["min_positive_years"],
         "positive_each_instrument": bool((ins.sum().reindex(list(SYMS)).fillna(0) > 0).all())}
    sample_ok = g["min_fills"] and g["min_per_instrument"]
    verdict = "meets preliminary criteria" if all(g.values()) else ("fails criteria" if sample_ok else "inconclusive (insufficient sample)")
    return {"gates": g, "verdict": verdict, "positive_years": int((yr > 0).sum()),
            "targets": {"win_rate": m["win_rate"], "net_exp": m["net_exp"], "pf": m["pf"], "dd": m["max_dd_realized"]}}


def marked_dd(D_all, tr, cost=0.04):
    if not len(tr):
        return None
    curves = []
    for sym, g in tr.groupby("sym"):
        m = D_all[sym]["m"]
        u, rr = np.zeros(len(m["t"])), np.zeros(len(m["t"]))
        for x in g.itertuples():
            cN = m["close"] if x.d > 0 else -m["close"]
            u[x.e:x.x] += (cN[x.e:x.x] - x.fillN - cost) / x.rho
            rr[x.x] += x.net
        curves.append(pd.Series(rr.cumsum() + u, index=m["t"], name=sym))
    mark = pd.concat(curves, axis=1).sort_index().ffill().fillna(0.).sum(axis=1)
    mark = mark.loc[int(tr.fill_ns.min()):int(tr.exit_t.max())]
    return episodes(np.r_[int(tr.fill_ns.min()) - 1, mark.index.to_numpy()], np.r_[0., mark.to_numpy()])


def full_report(tr, D_all=None):
    rep = {"all": metrics(tr), "credibility": credibility(tr)}
    for col in ("pathway", "grade", "sym", "side", "year", "horizon", "trigger", "opposing_context", "label", "stop_src"):
        if len(tr):
            rep[f"by_{col}"] = table(tr, col)
    if len(tr):
        rep["by_side_pathway"] = table(tr.assign(sp=tr.side + "_" + tr.pathway), "sp")
        rep["by_natural_atr_band"] = table(tr.assign(band=pd.cut(tr.natural_atr, [0, 0.4, 1, 2.5, 5, np.inf]).astype(str)), "band")
        rep["inherited_filter_flags"] = {f: table(tr, f) for f in ("flag_natural_gt_1atr", "flag_floor", "flag_cap")}
        rep["management"] = {"primary_net": float(tr.net.sum()), "ctrl_unchanged_net": float(tr.ctrl_unchanged_net.sum()),
                             "ctrl_partial_1R_net": float(tr.ctrl_partial_net.sum()),
                             "primary_exp": float(tr.net.mean()), "ctrl_unchanged_exp": float(tr.ctrl_unchanged_net.mean()),
                             "ctrl_partial_1R_exp": float(tr.ctrl_partial_net.mean()),
                             "ctrl_unchanged_win": float((tr.ctrl_unchanged_net > 0).mean()),
                             "ctrl_partial_win": float((tr.ctrl_partial_net > 0).mean()),
                             "diff_primary_minus_unchanged_ci95": ci((tr.net - tr.ctrl_unchanged_net).to_numpy(), tr.tau.to_numpy(), CR["seed"]),
                             "label": "underlying controls on identical fills; the 1R partial is NOT equivalent to the +30% options premium policy"}
        if D_all is not None:
            rep["marked_dd_RTH_close"] = marked_dd(D_all, tr)
    return rep


# ===================================================================== opportunity ledger and attribution
def opportunity_ledger(opps, rows, books, port_tr, port_or, ex):
    by = defaultdict(list)
    for r in rows:
        by[r["id"]].append(r)
    filled = {b: set(t.id) if len(t) else set() for b, (t, _) in books.items()}
    sub = {b: set(o[o.state.isin(["filled", "cancelled_above_ceiling"])].id) if len(o) else set() for b, (_, o) in books.items()}
    p_fill = set(port_tr.id) if len(port_tr) else set()
    p_block = set(port_or[port_or.state.isin(["capacity_blocked", "duplicate_window"])].id) if len(port_or) else set()
    out = []
    for o in opps:
        rs = sorted(by.get(o["id"], []), key=lambda z: z["tau"])
        for pw in (["B", "C"] if o["pathway"] == "B" else [o["pathway"]]):
            pr = [r for r in rs if r["pathway"] == pw]
            elig = [r for r in pr if "plans" in r]
            rec = {"id": o["id"], "sym": o["sym"], "d": o["d"], "side": "long" if o["d"] > 0 else "short", "pathway": pw,
                   "t0": o["t0"], "end": o["end"], "n_decisions": len(pr), "n_eligible": len(elig),
                   "opposing_context": o.get("opposing_context", False),
                   "lineage_B_filled": (o["id"] in filled.get("B", set())) if pw == "C" else None}
            if pw == "C" and o.get("first_retest") is None:
                rec["cls"] = "no retest recognised"
                out.append(rec)
                continue
            book = pw
            mand = [r for r in elig if r["plans"][r["horizon"]]["mandatory_ok"]]
            geo = [r for r in elig if not r["plans"][r["horizon"]]["unassessable"] and r["plans"][r["horizon"]]["M3"]]
            q1 = next((r for r in elig if r["qualified"]), None)
            first = q1 or (mand[0] if mand else (geo[0] if geo else (elig[0] if elig else None)))
            if first is not None:
                pl = first["plans"][first["horizon"]]
                rec.update(first_tau=first["tau"], horizon=first["horizon"], score=pl["score"], grade=pl["grade"],
                           cats=json.dumps(pl["cats"]), failed_obs=";".join(k for k, v in pl["obs"].items() if not v),
                           missing_obs=";".join(pl["missing"]), M3=pl["M3"], M4=pl["M4"], M5=pl["M5"], M6=pl["M6"],
                           rr=pl["rr"], est_cost_R=pl["est_cost_R"], ath=pl["ath"], stop_src=pl["stop_src"])
            if o["id"] in filled.get(book, set()) and (pw != "C" or any(r["pathway"] == "C" for r in rs)):
                cls = "executed"
            elif o["id"] in sub.get(book, set()):
                cls = "cancelled"
            elif q1 is not None:
                cls = "stale_or_unsubmitted"
            elif mand:
                cls = "score_rejected"
            elif geo:
                cls = "economics_rejected"
            elif elig:
                cls = "unassessable_ath" if first["plans"][first["horizon"]]["ath"] else "unassessable"
            elif pr:
                cls = "trigger_outside_clock"
            else:
                cls = f"never_triggered ({o['end']})"
            rec["cls"] = cls
            # counterfactuals (one per ID, first decision)
            if cls in ("score_rejected", "economics_rejected") and first is not None:
                x = ex(first) if np.isfinite(first["plans"][first["horizon"]]["ceiling"]) else {"status": "no_ceiling"}
                rec["cf_status"] = x["status"]
                if x["status"] == "filled":
                    rec["cf_net"] = x["R"] - 0.04 / first["plans"][first["horizon"]]["rho"]
            if cls == "cancelled":
                cr = next(r for r in elig if r["qualified"])
                x = ex(cr, uncapped=True)
                rec["uncapped_status"] = x["status"]
                if x["status"] == "filled":
                    rec["uncapped_net"] = x["R"] - 0.04 / cr["plans"][cr["horizon"]]["rho"]
            if pw in ("A", "B", "C"):
                rec["portfolio"] = "filled" if o["id"] in p_fill and any(r["pathway"] == pw for r in rs) else (
                    "capacity_or_duplicate_blocked" if o["id"] in p_block else "-")
            out.append(rec)
    return pd.DataFrame(out)


def attribution(ol, books):
    res = {}
    for pw in ("A", "B", "C", "D"):
        x = ol[ol.pathway == pw]
        tr = books[pw][0]
        if not len(x):
            continue
        w = tr.net > 0 if len(tr) else pd.Series(dtype=bool)
        cf = x[x.cf_status == "filled"] if "cf_status" in x else x.iloc[:0]
        cfw = cf.cf_net > 0
        r = {"opportunities": int(len(x)), "classes": x.cls.value_counts().to_dict(),
             "winners_captured": int(w.sum()), "losers_admitted": int((~w).sum()) if len(tr) else 0,
             "executable_missed_winners": int(cfw.sum()), "executable_missed_nonwinners_avoided": int((~cfw).sum()),
             "missed_cf_net_R": float(cf.cf_net.sum()) if len(cf) else 0.0,
             "cf_cancelled_not_executable": int((x.get("cf_status") == "cancelled_above_ceiling").sum()) if "cf_status" in x else 0}
        for c in ("score_rejected", "economics_rejected"):
            y = cf[cf.cls == c]
            r[f"{c}_cf"] = {"n": int(len(y)), "winners": int((y.cf_net > 0).sum()), "net_R": float(y.cf_net.sum()),
                            "exp": float(y.cf_net.mean()) if len(y) else None}
        if "uncapped_status" in x:
            u = x[x.uncapped_status == "filled"]
            r["execution_caused_misses_uncapped_DIAGNOSTIC"] = {"n": int(len(u)), "winners": int((u.uncapped_net > 0).sum()),
                                                                "net_R": float(u.uncapped_net.sum())}
        y = cf[cf.cls == "score_rejected"]
        miss = defaultdict(list)
        for f, v in zip(y.failed_obs, y.cf_net):
            for k in str(f).split(";"):
                if k and "_s_" not in k:
                    miss[k].append(v)
        r["score_rejected_by_failed_observation"] = {k: {"n": len(v), "win": float(np.mean(np.array(v) > 0)), "exp": float(np.mean(v))}
                                                     for k, v in sorted(miss.items())}
        y = cf[cf.cls == "economics_rejected"]
        r["economics_rejected_by_requirement"] = {req: {"n": int((~y[req].astype(bool)).sum()),
                                                        "exp": float(y[~y[req].astype(bool)].cf_net.mean()) if (~y[req].astype(bool)).any() else None}
                                                  for req in ("M4", "M5", "M6")} if len(y) else {}
        g = pd.concat([tr.assign(outcome=tr.net)[["grade", "outcome"]] if len(tr) else pd.DataFrame(columns=["grade", "outcome"]),
                       cf.assign(outcome=cf.cf_net)[["grade", "outcome"]]])
        r["outcome_by_grade_executed_plus_cf"] = {str(k): {"n": int(len(v)), "win": float((v.outcome > 0).mean()), "exp": float(v.outcome.mean())}
                                                  for k, v in g.groupby("grade")} if len(g) else {}
        r["ath_atl_exclusions"] = int((x.cls == "unassessable_ath").sum())
        res[pw] = r
    return res


def benchmark_compare(port_tr, setup_tr, X_spy_qqq):
    """Corrected benchmark (SPY/QQQ long) vs new A/B/C, matched by lineage. Context only, not causal."""
    ev = Path(__file__).resolve().parent.parent / "execution_foundation/release_evidence"
    b = pd.read_csv(ev / "corrected_execution_foundation_portfolio_trades.csv.gz")
    b["net"] = b.R - 0.04 / b.risk
    out = {}
    for name, tr in (("portfolio", port_tr), ("setup_book_ABC", setup_tr)):
        x = tr[(tr.d == 1) & tr.sym.isin(["SPY", "QQQ"])].copy()

        def key_new(r):
            parts = r.id.split("|")
            if parts[2] == "B":
                return ("A", r.sym, int(parts[3]), round(float(parts[4]), 2))
            return ("B", r.sym, int(parts[3]), None)

        def key_old(r):
            f, rest = r.opp.split(":", 1)
            if f.startswith("A"):
                k, lv = rest.split(":")
                return ("A", r.instrument, int(k), round(float(lv), 2))
            return ("B", r.instrument, int(rest), None)
        x["key"] = x.apply(key_new, axis=1) if len(x) else []
        b["key"] = b.apply(key_old, axis=1)
        kn, ko = set(x.key), set(b.key)
        add, disp, both = x[~x.key.isin(ko)], b[~b.key.isin(kn)], x[x.key.isin(ko)]
        out[name] = {"new_fills_SPY_QQQ_long": int(len(x)), "benchmark_fills": int(len(b)), "matched_lineages": int(len(both)),
                     "additional_winners": int((add.net > 0).sum()), "additional_losers": int((add.net <= 0).sum()),
                     "additional_net_R": float(add.net.sum()),
                     "displaced_benchmark_winners": int((disp.net > 0).sum()), "displaced_benchmark_losers": int((disp.net <= 0).sum()),
                     "displaced_benchmark_net_R": float(disp.net.sum()),
                     "matched_new_net_R": float(both.net.sum()), "matched_benchmark_net_R": float(b[b.key.isin(kn)].net.sum()),
                     "benchmark_total_net_R": float(b.net.sum()), "new_total_net_R": float(x.net.sum()),
                     "note": "Lineage match only; differences are not causal effects of individual rules. Historical 54/102 (V2_6->V3_D) is context only."}
    # index alignment check: benchmark 15m index j must map to the same bar end here
    chk = []
    for r in b.itertuples():
        t15 = X_spy_qqq[r.instrument]
        chk.append(int(t15[int(r.j)]) == int(r.t))
    out["bar_index_alignment_ok"] = bool(all(chk))
    return out


# ===================================================================== main
def main(dev, out, cache):
    out.mkdir(parents=True, exist_ok=False)
    res = {"freeze_sha256": {p: hashlib.sha256((HERE / p).read_bytes()).hexdigest() for p in ("FROZEN_SPEC.md", "freeze.json")},
           "source_sha256": {p: hashlib.sha256((HERE / p).read_bytes()).hexdigest() for p in ("apv1.py", "run_apv1.py")}}
    res["data_files_verified"] = verify_data(dev)
    C = F.Contract(**json.loads((HERE.parent / "execution_foundation/contract.json").read_text()))
    c5 = config.load()
    c5._d["periods"]["dev_end"] = "2021-12-31"
    sess = data.dev_sessions(c5)
    D_all = {s: load(dev, s, cache) for s in SYMS}
    rows, opps, ctxs, rec_counts = [], [], {}, {}
    for s in SYMS:
        P = Q.prepare(D_all[s], sess, c5)
        MT = {tf: Q.mtf_arrays(P, D_all[s], tf) for tf in ("5m", "15m")}
        for d in (1, -1):
            S = Q.side(P, d)
            o, dup = Q.recognize(P, S, s)
            r = Q.decisions(P, S, o)
            opps += o
            rows += r
            rec_counts[f"{s}_{d:+d}"] = {"opportunities": pd.Series([z["pathway"] for z in o]).value_counts().to_dict(),
                                         "duplicate_breaks": dup, "decision_rows": len(r)}
            mN = D_all[s]["m"] if d > 0 else {**D_all[s]["m"], "open": -D_all[s]["m"]["open"], "high": -D_all[s]["m"]["low"],
                                               "low": -D_all[s]["m"]["high"], "close": -D_all[s]["m"]["close"]}
            ctxs[(s, d)] = {"P": P, "S": S, "mN": mN, "D": D_all[s], "MT": {tf: Q.mtf_side(MT[tf], d) for tf in MT}}
        print(s, "recognized", flush=True)
    res["recognition"] = rec_counts
    ex = Exec(ctxs, C)
    books = {}
    for name, pws in (("A", ["A"]), ("B", ["B"]), ("C", ["C"]), ("D", ["D"]), ("ABC", ["A", "B", "C"])):
        books[name] = setup_book(rows, ex, pws, f"setup_{name}")
        print("setup", name, len(books[name][0]), flush=True)
    port_tr, port_or = portfolio(rows, ex)
    print("portfolio", len(port_tr), flush=True)
    checks(rows, books, port_tr, port_or, ctxs, C)
    res["checks"] = "passed"
    res["setup_books"] = {k: full_report(v[0], D_all) for k, v in books.items()}
    res["portfolio_ABC"] = full_report(port_tr, D_all)
    res["portfolio_orders"] = port_or.state.value_counts().to_dict() if len(port_or) else {}
    res["setup_orders"] = {k: (v[1].state.value_counts().to_dict() if len(v[1]) else {}) for k, v in books.items()}
    ol = opportunity_ledger(opps, rows, books, port_tr, port_or, ex)
    res["missed_opportunities"] = attribution(ol, books)
    abc = books["ABC"][0]
    b_attempted = {r["id"] for r in rows if r["pathway"] == "B" and "plans" in r}
    cfill = abc[abc.pathway == "C"] if len(abc) else abc
    res["missed_opportunities"]["recovered_alternative_pathway_B_to_C"] = {
        "C_fills_in_ABC_book": int(len(cfill)), "with_prior_eligible_B_decision": int(cfill.id.isin(b_attempted).sum()) if len(cfill) else 0,
        "net_R": float(cfill.net.sum()) if len(cfill) else 0.0}
    res["decision_stage_counts"] = pd.Series([f"{r['pathway']}|{r['stage']}" for r in rows]).value_counts().to_dict()
    res["missing_observation_incidence"] = missing_incidence(rows)
    res["benchmark_comparison"] = benchmark_compare(port_tr, books["ABC"][0], {s: ctxs[(s, 1)]["P"]["t15"] for s in ("SPY", "QQQ")})
    # ledgers
    for k, (t, o) in books.items():
        t.to_csv(out / f"setup_{k}_trades.csv.gz", index=False)
        o.to_csv(out / f"setup_{k}_orders.csv.gz", index=False)
    port_tr.to_csv(out / "portfolio_ABC_trades.csv.gz", index=False)
    port_or.to_csv(out / "portfolio_ABC_orders.csv.gz", index=False)
    ol.to_csv(out / "opportunities.csv.gz", index=False)
    decision_ledger(rows).to_csv(out / "decisions.csv.gz", index=False)
    res["counts"] = {"opportunities": int(len(opps)), "decision_rows": int(len(rows)), "executions_cached": len(ex.cache)}
    (out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res["setup_books"][k]["credibility"] for k in res["setup_books"]}, indent=1, default=str))
    print(json.dumps(res["portfolio_ABC"]["credibility"], indent=1, default=str))


def missing_incidence(rows):
    cnt, tot = defaultdict(int), defaultdict(int)
    for r in rows:
        if "plans" not in r:
            continue
        pl = r["plans"][r["horizon"]]
        tot[r["pathway"]] += 1
        for k in pl["missing"]:
            cnt[(r["pathway"], k)] += 1
    return {f"{p}|{k}": {"n": v, "share": v / tot[p]} for (p, k), v in sorted(cnt.items())}


def decision_ledger(rows):
    out = []
    for r in rows:
        base = {k: r[k] for k in ("id", "sym", "d", "pathway", "tau", "trigger", "T", "closeN", "atr", "eligible_time", "final2h", "label", "stage")}
        if "plans" in r:
            base["horizon"] = r["horizon"]
            for h, pl in r["plans"].items():
                for k in ("score", "grade", "qualified", "mandatory_ok", "M3", "M4", "M5", "M6", "stop", "target", "rho", "rr",
                          "est_cost_R", "ceiling", "stop_src", "n_obs"):
                    base[f"{h}_{k}"] = pl[k]
                base[f"{h}_cats"] = "".join(str(pl["cats"][c]) for c in ("context", "structure", "price_action", "entry", "economic"))
                base[f"{h}_obs"] = "".join("1" if v else ("-" if v is None else "0") for v in pl["obs"].values())
        out.append(base)
    return pd.DataFrame(out)


def checks(rows, books, port_tr, port_or, ctxs, C):
    """Ledger verification (spec §11)."""
    for name, (tr, _) in list(books.items()) + [("portfolio", (port_tr, None))]:
        if not len(tr):
            continue
        assert not tr.duplicated("id").any(), f"{name}: duplicate fill per lineage"
        assert ((tr.fill_ns - tr.tau) == C.entry_latency_minutes * F.MIN).all(), name
        assert (tr.fillN <= tr.ceilingN + 1e-9).all(), name
        assert (tr.stopN < tr.closeN).all() and (tr.targetN > tr.anchorN).all(), name
        assert ((tr.targetN - tr.anchorN) / tr.rho >= 1 - 1e-9).all(), name
        assert (0.08 / tr.rho <= 0.10 + 1e-12).all(), name
        for x in tr.itertuples():
            m = ctxs[(x.sym, x.d)]["mN"]
            sid_e, sid_x = m["sid"][x.e], m["sid"][x.x]
            if x.horizon == "intraday":
                assert sid_x == sid_e, f"{name}: intraday exit outside entry session"
            else:
                assert sid_x <= sid_e + 2, f"{name}: swing exit beyond horizon"
            if x.why.startswith("target"):
                assert x.exitN == x.targetN
    if len(port_tr):
        for _, g in port_tr.groupby("sym"):
            g = g.sort_values("fill_ns")
            assert (g.exit_t.to_numpy()[:-1] <= g.fill_ns.to_numpy()[1:]).all(), "per-instrument overlap"
        ev = sorted([(t, 1) for t in port_tr.fill_ns] + [(t, -1) for t in port_tr.exit_t], key=lambda z: (z[0], z[1]))
        assert max(np.cumsum([d for _, d in ev])) <= Q.SPEC["portfolio"]["max_total"], "total exposure"
    for r in rows:
        if "plans" in r:
            for pl in r["plans"].values():
                assert pl["score"] == sum(pl["cats"].values()) and all(0 <= v <= 3 for v in pl["cats"].values())
                assert pl["qualified"] == (pl["mandatory_ok"] and pl["score"] >= Q.P_SC["thresholds"][r["pathway"]])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
