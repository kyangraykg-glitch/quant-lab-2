"""B1 T one-time 2022-2024 reference-period confirmation (TRANSITION_REFERENCE_SPEC.md; contract b1t_contract.json).

No strategy logic: candidate = b1t.intents_t (frozen A0 intents restricted to the existing transition label) through
b1v2.replay under rev.managed('R3'), contract execution_foundation/contract.json, both books.

  python ../b1v3/b1t_eval.py development ../b1v3/evidence/t_dev      development baseline (cohort already known)
  python ../b1v3/b1t_eval.py reference ../b1v3/evidence/t_ref        the one authorized reference run
The reference mode refuses unless: frozen checksums match, the freeze commit is an ancestor, this script matches its
committed checksum and is unmodified, the owner authorization file exists, and no earlier reference attempt exists.
Run from research/asps/source."""
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import b1t as T  # noqa: E402
import b1d5_eval as E5  # noqa: E402  (frozen reporting helpers: summ, full, enrich, dd_stats, runner_integrity)
import phase1 as P1  # noqa: E402
import rev  # noqa: E402
from rev_run import attach  # noqa: E402

MIN = rev.MIN
KEY = ["instrument", "opp"]
CONTRACT = json.loads((HERE / "b1t_contract.json").read_text())
CR = CONTRACT["criteria"]


def sha(p):
    return E5.sha(p)


def integrity(mode):
    chk = {}
    for line in (HERE / "b1t_freeze.sha256").read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        h, p = line.split()
        chk[f"frozen:{p}"] = sha(ASPS / p) == h
    if mode == "reference":
        chk["eval_script_matches_committed_checksum"] = sha(Path(__file__)) == (HERE / "b1t_eval.sha256").read_text().split()[0]
        chk["eval_script_committed_unmodified"] = E5.git("status", "--porcelain", "--", "b1t_eval.py", "b1t_eval.sha256", "b1t.py").stdout.strip() == ""
        chk["owner_authorization_present"] = T.AUTH.exists()
        chk["freeze_commit_is_ancestor"] = T.AUTH.exists() and E5.git("merge-base", "--is-ancestor",
                                                                     json.loads(T.AUTH.read_text())["freeze_commit"], "HEAD").returncode == 0
    return chk


# ===================================================================== drift benchmarks (spec §5)
def session_table(m):
    sid = m["sid"]
    first = np.r_[0, np.nonzero(np.diff(sid))[0] + 1]
    last = np.r_[first[1:] - 1, len(sid) - 1]
    return first, last


def drift(x, legs, P, sess, years):
    """Per trade: portion-weighted overnight gap R (actual and drift-expected from the instrument-year mean gap), and
    excess forward returns vs unconditional same-minute-of-day entries in the same instrument-year (ATR units)."""
    if not len(x):
        return x
    tz = "America/New_York"
    cache = {}
    cols = {k: [] for k in ("gap_R_w", "gap_R_drift", "xs60_atr", "xs_sess_atr", "xs_next_open_atr", "xs_swing_atr")}
    for r in x.itertuples():
        m = P[r.instrument][1]
        first, last = session_table(m)
        su = pd.DatetimeIndex(m["su"]) if not isinstance(m["su"], pd.DatetimeIndex) else m["su"]
        yr = pd.Timestamp(r.session).year
        ck = (r.instrument, yr)
        if ck not in cache:
            ss = [s for s in range(len(first) - 1) if su[m["sid"][first[s]]].year == yr]
            g = [(m["open"][first[s + 1]] - m["close"][last[s]]) / m["close"][last[s]] for s in ss]
            cache[ck] = (ss, float(np.mean(g)))
        ss, mg = cache[ck]
        Pp, _ = legs[r.instrument, r.e]
        e = int(r.e)
        act = exp = 0.0
        for p in Pp:
            for k in range(e + 1, int(p["xi"]) + 1):
                if m["sid"][k] != m["sid"][k - 1]:
                    act += p["w"] * (m["open"][k] - m["close"][k - 1]) / r.risk
                    exp += p["w"] * mg * m["close"][k - 1] / r.risk
        cols["gap_R_w"].append(act); cols["gap_R_drift"].append(exp)
        et = pd.Timestamp(int(m["t"][e]), tz="UTC").tz_convert(tz)
        tau = pd.Timedelta(hours=et.hour, minutes=et.minute)

        def fwd(s0, i0, p0):
            sidx = m["sid"][i0]
            sp = int(np.searchsorted(first, i0, "right")) - 1
            fl = int(m["flat"][sidx])
            out = {"60": m["open"][min(i0 + 60, fl)], "sess": m["open"][fl],
                   "next": m["open"][first[sp + 1]] if sp + 1 < len(first) else np.nan,
                   "swing": m["open"][int(m["flat"][min(sidx + 2, len(m["flat"]) - 1)])]}
            return {k: (v - p0) / p0 for k, v in out.items()}
        own = fwd(None, e, r.fill)
        base = {k: [] for k in own}
        for s in ss:
            day = su[m["sid"][first[s]]]
            t0 = (pd.Timestamp(day.date(), tz=tz) + tau).tz_convert("UTC").value
            i0 = int(np.searchsorted(m["t"], t0, "left"))
            if i0 >= len(m["t"]) or m["t"][i0] != t0:
                continue
            f = fwd(None, i0, m["open"][i0])
            for k in base:
                base[k].append(f[k])
        sc = r.fill / r.atr
        cols["xs60_atr"].append((own["60"] - np.nanmean(base["60"])) * sc)
        cols["xs_sess_atr"].append((own["sess"] - np.nanmean(base["sess"])) * sc)
        cols["xs_next_open_atr"].append((own["next"] - np.nanmean(base["next"])) * sc)
        cols["xs_swing_atr"].append((own["swing"] - np.nanmean(base["swing"])) * sc)
    y = x.assign(**cols)
    y["net_R_ex_gaps"] = y.net_R - y.gap_R_w
    y["net_R_drift_adj"] = y.net_R - y.gap_R_drift                   # minus what passive overnight drift would have paid
    y["net_R_ex_excess_gap"] = y.net_R - (y.gap_R_w - y.gap_R_drift)  # as if every gap held had been an average gap
    return y


def market_context(P, sess, years):
    out = {}
    for s, (X, m, _, _) in P.items():
        first, last = session_table(m)
        su = pd.DatetimeIndex(m["su"])
        for y in range(years[0], years[1] + 1):
            ss = [i for i in range(len(first)) if su[m["sid"][first[i]]].year == y]
            if not ss:
                continue
            c0, c1 = m["open"][first[ss[0]]], m["close"][last[ss[-1]]]
            gaps = [(m["open"][first[i + 1]] - m["close"][last[i]]) / m["close"][last[i]] for i in ss if i + 1 < len(first)]
            intr = [(m["close"][last[i]] - m["open"][first[i]]) / m["open"][first[i]] for i in ss]
            out[f"{s}_{y}"] = {"buy_hold_pct": round(100 * (c1 / c0 - 1), 2), "sum_overnight_pct": round(100 * float(np.sum(gaps)), 2),
                               "sum_intraday_pct": round(100 * float(np.sum(intr)), 2)}
    return out


# ===================================================================== criteria (spec §6; frozen in the contract)
def verdict(b):
    p = b["portfolio"]
    c = {"n": p["n"], "exp": p.get("exp_R"), "PF": p.get("PF"), "max_dd": p.get("max_dd_R"),
         "ex_top3": p.get("ex_top3"), "drift_adj_net_R": p.get("drift_adj_net_R"), "xs_sess_atr_mean": p.get("xs_sess_atr_mean"),
         "years_nonneg": p.get("years_nonneg"), "instruments_nonneg": p.get("instruments_nonneg"),
         "net_R_ex_excess_gap": p.get("net_R_ex_excess_gap"), "net_R_ex_gaps": p.get("net_R_ex_gaps")}
    if p["n"] < CR["min_trades"]:
        return {"values": c, "tests": {}, "verdict": "INCONCLUSIVE (sample below minimum)"}
    t = {"S1_exp": p["exp_R"] >= CR["min_exp_R"], "S2_PF": (p["PF"] or 0) >= CR["min_PF"], "S3_DD": p["max_dd_R"] <= CR["max_dd_R"],
         "S4_ex_top3": p["ex_top3"] > 0, "S5_drift_adj": p["drift_adj_net_R"] > 0, "S6_xs_sess": p["xs_sess_atr_mean"] > 0,
         "S7_years": p["years_nonneg"] >= CR["min_years_nonneg"], "S8_instruments": p["instruments_nonneg"]}
    t = {k: bool(v) for k, v in t.items()}
    if p["exp_R"] <= 0 or (p["PF"] or 0) <= 1.0:
        v = "CONTRADICTS"
    elif all(t.values()):
        v = "SUPPORTS" if p["net_R_ex_excess_gap"] > 0 else "SUPPORTS (overnight-continuation dependent)"
    else:
        v = "INCONCLUSIVE"
    return {"values": c, "tests": t, "verdict": v}


def book_summary(x):
    o = E5.full(x)
    if not len(x):
        return o
    top = x.net_R.sort_values(ascending=False)
    yrs = x.groupby("year").net_R.sum()
    ins = x.groupby("instrument").net_R.sum()
    o.update(ex_top1=round(float(top.iloc[1:].sum()), 3), ex_top3=round(float(top.iloc[3:].sum()), 3),
             ex_top5=round(float(top.iloc[5:].sum()), 3), top3_share=round(float(top.iloc[:3].sum() / x.net_R.sum()), 3) if x.net_R.sum() else None,
             years_nonneg=int((yrs >= 0).sum()), instruments_nonneg=bool(len(ins) == 2 and (ins >= 0).all()),
             gap_R_w=round(float(x.gap_R_w.sum()), 3), gap_R_drift=round(float(x.gap_R_drift.sum()), 3),
             net_R_ex_gaps=round(float(x.net_R_ex_gaps.sum()), 3), drift_adj_net_R=round(float(x.net_R_drift_adj.sum()), 3),
             net_R_ex_excess_gap=round(float(x.net_R_ex_excess_gap.sum()), 3),
             xs60_atr_mean=round(float(x.xs60_atr.mean()), 4), xs_sess_atr_mean=round(float(x.xs_sess_atr.mean()), 4),
             xs_next_open_atr_mean=round(float(x.xs_next_open_atr.mean()), 4), xs_swing_atr_mean=round(float(x.xs_swing_atr.mean()), 4),
             xs_sess_ci95=E5.boot_diff(x.xs_sess_atr, np.zeros(1))["ci95"], exp_ci95=E5.boot_diff(x.net_R, np.zeros(1))["ci95"],
             trades_per_year=round(len(x) / max(1, x.year.nunique()), 1),
             win_ci95=[round(float(v), 3) for v in wilson((x.net_R > 0).sum(), len(x))])
    return o


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


# ===================================================================== main
def main(mode, out):
    import b1v2 as B
    import model as F
    from cont import lows5
    out = Path(out)
    if mode not in ("development", "reference"):
        raise SystemExit("mode must be development or reference")
    if mode == "reference" and (out / "execution_record.jsonl").exists():
        raise SystemExit("a reference attempt already exists: no repeated evaluation")
    out.mkdir(parents=True, exist_ok=True)
    rec = {"mode": mode, "start_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "head": E5.git("rev-parse", "HEAD").stdout.strip()}
    chk = integrity(mode)
    log = out / "execution_record.jsonl"
    if not all(chk.values()):
        log.open("a").write(json.dumps({**rec, "integrity": chk, "result": "refused: integrity"}) + "\n")
        raise SystemExit("integrity check failed: " + json.dumps(chk))
    log.open("a").write(json.dumps({**rec, "result": "started"}) + "\n")      # the attempt is recorded before any data
    years = T.PERIODS[mode]
    R, R3, P, FIVE, reserved, sess = T.prepare_period(mode)
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    sym_of = {id(P[s][1]): s for s in P}
    LV = E5.levels(P)
    it, pre, ia, prea = T.intents_t(R, R3, P)
    chk["all_intents_transition"] = all(T.is_transition(P[r["instrument"]][0]["cx"], T.k_of(r["opp"])) for r in it)
    chk["reserved_sessions_in_period"] = int(((reserved.year >= years[0]) & (reserved.year <= years[1])).sum())
    books, legsd, orders = {}, {}, {}
    for bk in ("setup", "portfolio"):
        legs = {}
        with rev.managed("R3", legs, sym_of, refs):
            tr, led = B.replay(R, P, C, it, pre, bk == "portfolio")
        x = attach(P1.diagnostics(tr, P, C), legs, P, R)
        if len(x):
            assert not pd.DatetimeIndex(x.session).isin(reserved).any(), "reserved-session entry"
            assert not x.duplicated(KEY).any() and ((x.fill_ns - x.t) == MIN).all() and (x.fill <= x.limit + 1e-10).all()
            assert ((x.year >= years[0]) & (x.year <= years[1])).all(), "entry outside the period"
        books[bk], legsd[bk], orders[bk] = x, legs, led
        chk.update({f"{bk}_{k}": v for k, v in E5.runner_integrity(x, legs, P).items()})
    if mode == "development":
        prev = pd.read_csv(HERE / "evidence/n/BASE_setup_trades.csv.gz", float_precision="round_trip")
        a0t = set(zip(prev.instrument, prev.opp))
        coh = {(r["instrument"], r["opp"]) for r in it} & a0t
        chk["dev_cohort_in_A0_is_42"] = len(coh) == 42
    res = {"mode": mode, "period": years, "classification": "reference-period confirmation, not independent validation" if mode == "reference" else "development baseline (cohort selected on this data)",
           "head": rec["head"], "eval_script_sha256": sha(Path(__file__)), "checks": chk, "intents": len(it),
           "market_context": market_context(P, sess, years), "books": {}}
    for bk in ("setup", "portfolio"):
        x = E5.enrich(books[bk], P, R, C, LV, "T")
        x = drift(x, legsd[bk], P, sess, years)
        books[bk] = x
        b = book_summary(x)
        res["books"][bk] = b
        x.to_csv(out / f"T_{bk}_trades.csv.gz", index=False)
        orders[bk].to_csv(out / f"T_{bk}_orders.csv.gz", index=False)
    res["decision"] = verdict(res["books"])
    res["objectives_portfolio"] = {k: (res["books"]["portfolio"].get(m), op, th) for k, m, op, th in
                                   (("win", "win", ">=", .65), ("exp", "exp_R", ">=", .30), ("PF", "PF", ">=", 1.75), ("DD", "max_dd_R", "<=", 15))}
    chk_ok = all(v for k, v in chk.items() if isinstance(v, bool))
    (out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    log.open("a").write(json.dumps({**rec, "end_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "checks_ok": chk_ok,
                                    "result": "completed", "verdict": res["decision"]["verdict"]}) + "\n")
    print(json.dumps({"checks_ok": chk_ok, "decision": res["decision"]}, indent=1, default=str))
    return 0 if chk_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
