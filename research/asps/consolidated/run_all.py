"""Consolidated evaluation of six frozen candidates (protocol.json, protocol_addendum.json). Single run.
  python ../consolidated/run_all.py        (from research/asps/source; PYTHONPATH as in periods.py plus ../sss_v1)
Refuses if evidence/results.json exists, if the frozen checksums differ, or if the script is not committed unmodified."""
from __future__ import annotations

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
import periods as PD  # noqa: E402
import runners as RN  # noqa: E402

OUT = HERE / "evidence"
PROTO = json.loads((HERE / "protocol.json").read_text())
CANDS = ["HTC-A", "HTC-B", "V3_D", "V3_E", "B1 R3", "B1 T"]
PERIOD_KEYS = {"P1": "development", "P2": "reference", "P3": "recent"}
YEARS = {"P1": list(range(2016, 2022)), "P2": [2022, 2023, 2024], "P3": [2025, 2026],
         "P4": list(range(2022, 2027)), "P5": list(range(2016, 2027))}
SPAN = {"P1": ("2016-01-01", "2021-12-31"), "P2": ("2022-01-01", "2024-12-31"), "P3": ("2025-01-01", "2026-12-18"),
        "P4": ("2022-01-01", "2026-12-18"), "P5": ("2016-01-01", "2026-12-18")}
TZ = "America/New_York"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True)


def integrity():
    chk = {}
    for line in (HERE / "consolidated_freeze.sha256").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            h, p = line.split()
            chk[f"frozen:{p}"] = sha(ASPS / p) == h
    chk["committed_unmodified"] = git("status", "--porcelain", "--", ".").stdout.strip() == ""
    return chk


# ===================================================================== metrics
def r4(x):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 4)


def pf(v):
    w, l = v[v > 0].sum(), -v[v <= 0].sum()
    return float(w / l) if l > 0 else (float("inf") if w > 0 else None)


def ts(ns):
    return pd.DatetimeIndex(pd.to_datetime(np.asarray(ns, dtype="int64"), utc=True)).tz_convert(TZ)


def drawdown(t):
    o = t.sort_values("exit_ns")
    eq = np.cumsum(o["stress_R"].to_numpy())
    pk = np.maximum.accumulate(np.r_[0.0, eq])
    dd = float(np.max(pk - np.r_[0.0, eq])) if len(eq) else 0.0
    tt = ts(o["exit_ns"]).tz_localize(None).normalize()
    longest, start, peak = 0, None, 0.0
    for i in range(len(eq)):
        if eq[i] < peak - 1e-12:
            start = start if start is not None else (tt[i - 1] if i > 0 else tt[0])
        else:
            if start is not None:
                longest = max(longest, (tt[i] - start).days)
            start, peak = None, eq[i]
    return dd, longest, start


def bootstrap(t, span, reps=5000, seed=0):
    if len(t) == 0:
        return None, None
    months = pd.period_range(span[0], span[1], freq="M")
    em = ts(t["entry_ns"]).tz_localize(None).to_period("M")
    groups = [t["stress_R"].to_numpy()[em == mo] for mo in months]
    sums = np.array([g.sum() for g in groups])
    cnts = np.array([len(g) for g in groups])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(months), size=(reps, len(months)))
    n = cnts[idx].sum(1)
    m = np.where(n > 0, sums[idx].sum(1) / np.maximum(n, 1), 0.0)
    return float(np.quantile(m, .05)), float(np.quantile(m, .10))


def session_pos(sess_dates, ns):
    """Trading-time position in sessions: index of the session + fraction of the 390-minute day elapsed."""
    t = ts(ns)
    d = t.tz_localize(None).normalize()
    i = np.searchsorted(sess_dates, d.values)
    frac = np.clip(((t.hour * 60 + t.minute) - 570) / 390.0, 0, 1)
    return i + np.asarray(frac)


def metrics(t, period, ctx):
    yrs, span = YEARS[period], SPAN[period]
    if len(t) == 0:
        return {"n": 0}
    v = t["stress_R"].to_numpy()
    g, b = t["gross_R"].to_numpy(), t["base_R"].to_numpy()
    dd, dur, open_since = drawdown(t)
    q05, q10 = bootstrap(t, span)
    srt = np.sort(v)[::-1]
    total = v.sum()
    yr = t.groupby("year")["stress_R"].sum().reindex(yrs, fill_value=0.0)
    yc = t.groupby("year").size().reindex(yrs, fill_value=0)
    inst = t.groupby("instrument")["stress_R"].sum()
    nyears = (pd.Timestamp(span[1]) - pd.Timestamp(span[0])).days / 365.25
    on, intra = t["overnight_R"].to_numpy(), t["intraday_R"].to_numpy()
    cost = g - v
    mu = ctx["mu"]
    drift = np.array([mu.get((s, int(y)), 0.0) for s, y in zip(t["instrument"], t["year"])])
    held = session_pos(ctx["sess"], t["exit_ns"]) - session_pos(ctx["sess"], t["entry_ns"])
    drift_R = drift * t["fill"].to_numpy() * held / t["risk"].to_numpy()
    o = {"n": int(len(v)), "win": r4((v > 0).mean()), "exp_gross": r4(g.mean()), "exp_base": r4(b.mean()),
         "exp_stress": r4(v.mean()), "pf_stress": r4(pf(v)), "pf_base": r4(pf(b)), "pf_gross": r4(pf(g)),
         "total_stress": r4(total), "total_base": r4(b.sum()), "total_gross": r4(g.sum()),
         "max_dd": r4(dd), "dd_longest_days": int(dur), "dd_open_at_end_since": None if open_since is None else str(open_since.date()),
         "avg_win": r4(v[v > 0].mean()) if (v > 0).any() else None, "avg_loss": r4(v[v <= 0].mean()) if (v <= 0).any() else None,
         "trades_per_year": r4(len(v) / nyears),
         "per_year_R": {int(k): r4(x) for k, x in yr.items()}, "per_year_n": {int(k): int(x) for k, x in yc.items()},
         "years_positive": int((yr > 0).sum()), "years": len(yrs), "years_positive_share": r4((yr > 0).mean()),
         "per_instrument_R": {k: r4(x) for k, x in inst.items()},
         "per_instrument_n": {k: int(x) for k, x in t.groupby("instrument").size().items()},
         "overnight_gross_R": r4(np.nansum(on)), "intraday_gross_R": r4(np.nansum(intra)),
         "overnight_share_of_gross": r4(np.nansum(on) / g.sum()) if g.sum() > 0 else None,
         "top1_share": r4(srt[:1].sum() / total) if total > 0 else None, "top3_share": r4(srt[:3].sum() / total) if total > 0 else None,
         "top5_share": r4(srt[:5].sum() / total) if total > 0 else None,
         "ex_top1": r4(srt[1:].sum()), "ex_top3": r4(srt[3:].sum()), "ex_top5": r4(srt[5:].sum()),
         "boot_q05": r4(q05), "boot_q10": r4(q10),
         "cost_per_trade_R": r4(cost.mean()), "cost_share_of_gross": r4(cost.sum() / g.sum()) if g.sum() > 0 else None,
         "drift_R_total": r4(drift_R.sum()), "drift_adj_total": r4(total - drift_R.sum()), "drift_adj_exp": r4((v - drift_R).mean()),
         "mfe_med": r4(np.nanmedian(t["mfe_R"])), "mae_med": r4(np.nanmedian(t["mae_R"])),
         "hold_min_med": r4(np.nanmedian(t["hold_min"])), "data_end_trades": int(t["data_end"].fillna(False).astype(bool).sum()),
         "data_end_R": r4(t.loc[t["data_end"].fillna(False).astype(bool), "stress_R"].sum()),
         "exit_reasons": {str(k): int(x) for k, x in t["exit_reason"].value_counts().items()}}
    if t["div_R"].notna().any():
        o["exp_stress_ex_div"] = r4((v - t["div_R"].fillna(0).to_numpy()).mean())
        o["div_R_total"] = r4(t["div_R"].sum())
    if t["fill_vs_plan_R"].notna().any():
        o["fill_vs_plan_R_mean"] = r4(t["fill_vs_plan_R"].mean())
    return o


def market_context(P, sess, years):
    """Per instrument: daily RTH closes from the minute arrays -> mean daily close-to-close return by year (drift),
    period buy-and-hold return and mean daily range %."""
    mu, ctx = {}, {}
    for s, (X, m, _, _) in P.items():
        sid = m["sid"]
        last = np.r_[sid[1:] != sid[:-1], True]
        df = pd.DataFrame({"sid": sid, "h": m["high"], "l": m["low"], "c": m["close"]})
        d = df.groupby("sid").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        d.index = pd.DatetimeIndex(sess.index[d.index.to_numpy()])
        r = d["c"].pct_change()
        for y, x in r.groupby(d.index.year):
            mu[(s, int(y))] = float(x.mean())
        dy = d[(d.index.year >= years[0]) & (d.index.year <= years[-1])]
        prev = d["c"].shift(1).reindex(dy.index)
        ctx[s] = {"buy_hold_return": r4(dy["c"].iloc[-1] / prev.iloc[0] - 1), "mean_daily_range_pct": r4(((dy["h"] - dy["l"]) / dy["c"]).mean() * 100),
                  "sessions": int(len(dy))}
        del last
    return mu, ctx


# ===================================================================== objectives, classification, ranking
def objectives(m):
    if m.get("n", 0) == 0:
        return {k: False for k in ("O1", "O2", "O3", "O4", "O5", "O6")}
    inst_ok = len(m["per_instrument_R"]) == 2 and all(x >= 0 for x in m["per_instrument_R"].values())
    return {"O1": m["win"] >= .50, "O1_preferred_65_75": .65 <= m["win"] <= .75, "O2": m["exp_stress"] >= .30,
            "O3": (m["pf_stress"] or 0) >= 1.75, "O3_preferred_2": (m["pf_stress"] or 0) >= 2.0, "O4": m["max_dd"] <= 15,
            "O5": m["years_positive"] >= (2 / 3) * m["years"] and inst_ok, "O6": m["trades_per_year"] >= 6}


def classify(M):
    p5, p4, p3 = M["P5"], M["P4"], M["P3"]
    ob = objectives(p5)
    if p5.get("n", 0) == 0:
        return "REMAIN_CLOSED", ob
    fin = (all(ob[k] for k in ("O1", "O2", "O3", "O4", "O5", "O6")) and p5["ex_top5"] > 0 and (p5["boot_q05"] or -1) > 0
           and p3.get("n", 0) >= 8 and p3["exp_stress"] > 0 and (p3["pf_stress"] or 0) >= 1.30)
    if fin:
        return "FINALIZATION", ob
    p3_ok = p3.get("n", 0) < 8 or p3["exp_stress"] > 0
    pot = (p5["exp_stress"] >= .15 and (p5["pf_stress"] or 0) >= 1.35 and p5["ex_top5"] > 0 and (p5["boot_q10"] or -1) > 0
           and p4.get("n", 0) > 0 and p4["exp_stress"] > 0 and p3_ok)
    return ("MEANINGFUL_POTENTIAL" if pot else "REMAIN_CLOSED"), ob


def rank(vals, higher=True):
    s = pd.Series(vals, dtype=float).fillna(-np.inf if higher else np.inf)
    return s.rank(ascending=not higher, method="min")


def ranking(primary):
    man = PROTO["ranking"]["manual_reproducibility_score_fixed_before_results"]
    p5 = {c: primary[c]["P5"] for c in CANDS}
    p4 = {c: primary[c]["P4"] for c in CANDS}
    p3 = {c: primary[c]["P3"] for c in CANDS}
    rel = rank({c: (p5[c].get("boot_q10") if p5[c].get("boot_q10") is not None else -9) * 1000 + (p5[c].get("years_positive_share") or 0) for c in CANDS})
    prof_score = (rank({c: p5[c].get("exp_stress") for c in CANDS}) + rank({c: p5[c].get("pf_stress") for c in CANDS})) / 2
    prof = rank(prof_score.to_dict(), higher=False)
    con = rank({c: (p4[c].get("exp_stress") or -9) * 1000 + (p3[c].get("exp_stress") or -9) for c in CANDS})
    use_score = (rank({c: p5[c].get("trades_per_year") for c in CANDS})
                 + rank({c: p5[c].get("cost_share_of_gross") if p5[c].get("cost_share_of_gross") is not None else 9 for c in CANDS}, higher=False)
                 + rank({c: man[c] for c in CANDS})) / 3
    use = rank(use_score.to_dict(), higher=False)
    overall = (rel + prof + con + use) / 4
    order = sorted(CANDS, key=lambda c: (overall[c], rel[c]))
    return {"order": order, "dimensions": {c: {"reliability": int(rel[c]), "profitability": int(prof[c]), "profitability_score": r4(prof_score[c]),
                                                "contemporary": int(con[c]), "usability": int(use[c]), "usability_score": r4(use_score[c]),
                                                "overall_mean_rank": r4(overall[c])} for c in CANDS}}


# ===================================================================== main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "results.json").exists():
        sys.exit("refused: the consolidated evaluation has already run (single run)")
    rec = {"start_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "head": git("rev-parse", "HEAD").stdout.strip()}
    chk = integrity()
    log = OUT / "execution_record.jsonl"
    if not all(chk.values()):
        log.open("a").write(json.dumps({**rec, "integrity": chk, "result": "refused: integrity"}) + "\n")
        sys.exit("integrity check failed: " + json.dumps(chk))
    log.open("a").write(json.dumps({**rec, "result": "started"}) + "\n")
    import v3x
    tables = {}           # (cand, variant, book, period) -> standardized trades
    extra = {"checks": chk, "status_counts": {}, "market": {}, "reserved_sessions_in_period": {}, "htc_integrity": {}}
    drift_ctx = {}
    for P_, per in PERIOD_KEYS.items():
        years = RN.YEARS[per]
        # ---------------- B1 (frozen prepare construction)
        R, R3, P, FIVE, reserved, sess, n_res = PD.prepare(per)
        extra["reserved_sessions_in_period"][P_] = n_res
        mu, mctx = market_context(P, sess, years)
        extra["market"][P_] = mctx
        drift_ctx[P_] = {"mu": mu, "sess": sess.index.values}
        for name, which in (("B1 R3", "R3"), ("B1 T", "T")):
            books, c = RN.b1_books(R, R3, P, FIVE, reserved, years, which)
            extra["checks"].update({f"{P_}_{name}_{k}": bool(v) for k, v in c.items()})
            for bk, x in books.items():
                tables[(name, "frozen", bk, P_)] = RN.b1_std(x, name, bk)
        # ---------------- V3 (P2: the frozen V3 reference mask; P1/P3 as prepared)
        minute = {s: (P[s][1]["t"], P[s][1]["open"]) for s in P}
        if per == "reference":
            del P, FIVE
            R, R3, P, _, _, _, _ = PD.prepare(per, v3_mask=True)
        for name in ("V3_D", "V3_E"):
            for var, X in (("historical", v3x.HIST), ("corrected", v3x.CORR)):
                books = RN.v3_books(R, R3, P, name, X)
                for bk, x in books.items():
                    tables[(name, var, bk, P_)] = RN.v3_std(R, x, name, bk, P)
        del P
        # ---------------- HTC
        insts = {}
        for s in PD.SYMS:
            insts[s], integ = PD.htc_inst(s, per)
            extra["htc_integrity"][f"{P_}_{s}"] = integ

        def mopen(sym, ns, _m=minute):
            t, o = _m[sym]
            i = int(np.searchsorted(t, ns))
            return float(o[i]) if i < len(t) and t[i] == ns else np.nan
        for name, mg in (("HTC-A", "A"), ("HTC-B", "B")):
            books, status = RN.htc_books(insts, mg, years)
            extra["status_counts"][f"{P_}_{name}"] = status
            for bk, T in books.items():
                tables[(name, "frozen", bk, P_)] = RN.htc_std(T, name, bk)
                L = RN.htc_latency(T, mopen)
                lat = RN.htc_std(T, name, bk)
                if len(L):
                    lat["stress_R"] = L["R_lat"].to_numpy()
                    lat = lat[np.isfinite(lat["stress_R"])]
                tables[(name, "latency_1min", bk, P_)] = lat
        print(P_, "done", flush=True)
    # combined periods
    keys = sorted({(c, v, b) for (c, v, b, _) in tables})
    for c, v, b in keys:
        tables[(c, v, b, "P4")] = pd.concat([tables[(c, v, b, p)] for p in ("P2", "P3")], ignore_index=True)
        tables[(c, v, b, "P5")] = pd.concat([tables[(c, v, b, p)] for p in ("P1", "P2", "P3")], ignore_index=True)
    mu_all = drift_ctx["P3"]["mu"]          # the P3 inputs hold 2016-2026 closes (same files as P1/P2)
    sess_all = drift_ctx["P3"]["sess"]
    M = {}
    for (c, v, b, p), t in tables.items():
        M.setdefault(c, {}).setdefault(v, {}).setdefault(b, {})[p] = metrics(t, p, {"mu": mu_all, "sess": sess_all})
        t.to_csv(OUT / f"trades_{c.replace(' ', '_')}_{v}_{b}_{p}.csv.gz", index=False) if p in ("P1", "P2", "P3") else None
    primary = {c: M[c]["corrected" if c.startswith("V3") else "frozen"]["portfolio"] for c in CANDS}
    cls = {}
    for c in CANDS:
        k, ob = classify(primary[c])
        cls[c] = {"classification": k, "objectives_P5": ob, "objectives_P4": objectives(primary[c]["P4"]),
                  "objectives_P3": objectives(primary[c]["P3"])}
    res = {"protocol_sha256": sha(HERE / "protocol.json"), "addendum_sha256": sha(HERE / "protocol_addendum.json"),
           "head": rec["head"], "metrics": M, "classification": cls, "ranking": ranking(primary), **extra}
    (OUT / "results.json").write_text(json.dumps(res, indent=1, default=str))
    ok = all(v for v in extra["checks"].values() if isinstance(v, bool))
    log.open("a").write(json.dumps({**rec, "end_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "checks_ok": ok,
                                    "result": "completed"}) + "\n")
    print(json.dumps({"checks_ok": ok, "classification": {c: cls[c]["classification"] for c in CANDS},
                      "ranking": res["ranking"]["order"]}, indent=1))


if __name__ == "__main__":
    main()
