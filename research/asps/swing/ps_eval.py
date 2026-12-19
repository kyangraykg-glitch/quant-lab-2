"""Protocol S runner (SWING_PS_SPEC.md). Run from research/asps/source.

  python ../swing/ps_eval.py feasibility ../swing/evidence/feasibility   outcome-blind counts only (spec 7, step 1)
  python ../swing/ps_eval.py evaluate    ../swing/evidence/evaluation    the one authorized measurement (step 2)

Both modes verify the frozen checksums. evaluate also requires: this script matches its committed checksum and is
unmodified, the owner authorization exists, the committed feasibility result passed, and no earlier attempt exists."""
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ps  # noqa: E402

C = json.loads((HERE / "ps_contract.json").read_text())
CR = C["criteria"]
H = "r10"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True)


def integrity(mode):
    chk = {}
    for line in (HERE / "ps_freeze.sha256").read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        h, p = line.split()
        chk[f"frozen:{p}"] = sha(ps.ASPS / p) == h
    if mode == "evaluate":
        chk["eval_script_matches_committed_checksum"] = sha(__file__) == (HERE / "ps_eval.sha256").read_text().split()[0]
        chk["eval_script_committed_unmodified"] = git("status", "--porcelain", "--", "ps_eval.py", "ps_eval.sha256", "ps.py").stdout.strip() == ""
        chk["owner_authorization_present"] = (HERE / "ps_authorization.json").exists()
        f = HERE / "evidence/feasibility/feasibility.json"
        chk["feasibility_committed_and_passed"] = f.exists() and json.loads(f.read_text())["passed"] and \
            git("status", "--porcelain", "--", str(f)).stdout.strip() == ""
    return chk


def load_all():
    sess = ps.sessions()
    res = ps.reserved()
    out = {}
    for s in ps.SYMS:
        D = ps.build_daily(s, ps.load_minutes(s), sess)
        ev, st, atr = ps.scan(D, res)
        out[s] = (D, ev, st, atr)
    return out, sess


def full_window(D, i, k=10):
    return i + k < len(D.d)


def feasibility(data):
    rows = []
    for s, (D, ev, st, atr) in data.items():
        for r in ev.itertuples():
            rows.append({"instrument": s, "year": r.session.year, "full10": full_window(D, r.i)})
    e = pd.DataFrame(rows)
    q = e[e.full10] if len(e) else e
    per_sym = {s: int((q.instrument == s).sum()) if len(q) else 0 for s in ps.SYMS}
    years = sorted(q.year.unique().tolist()) if len(q) else []
    f = CR["feasibility"]
    passed = len(q) >= f["min_events"] and min(per_sym.values()) >= f["min_per_instrument"] and len(years) >= f["min_years"]
    return {"events_with_10_session_window": int(len(q)), "events_any": int(len(e)), "per_instrument": per_sym,
            "per_year": {int(y): int((q.year == y).sum()) for y in years}, "years_with_events": len(years),
            "pullback_state_sessions": {s: int(data[s][2].pullback.sum()) for s in data},
            "uptrend_context_sessions": {s: int(data[s][2].ctx.sum()) for s in data},
            "thresholds": f, "passed": bool(passed)}


def measure(data):
    ev_rows, ctl_rows = [], []
    for s, (D, ev, st, atr) in data.items():
        evi = set(ev.i.tolist()) if len(ev) else set()
        rv = np.log(D.d.close).diff().rolling(20).std().to_numpy()
        for r in ev.itertuples():
            if not full_window(D, r.i):
                continue
            f = ps.forward(D, r.i, r.atr_t)
            fc = ps.forward(D, r.i, r.atr_t, "close")
            w1, w2, R = ps.race(D, r.i, f["entry"], r.invalidation)
            ev_rows.append({**r._asdict(), **f, "r10_close_entry": fc["r10"], "race1": w1, "race2": w2,
                            "risk_atr": R / r.atr_t, "rv20": rv[r.i], "year": r.session.year})
        for z in st.itertuples():
            i = z.i
            if z.reserved or i in evi or not full_window(D, i) or np.isnan(atr[i]) or z.post_event:
                continue
            f = ps.forward(D, i, atr[i])
            ctl_rows.append({"instrument": s, "i": i, "session": z.session, "year": z.session.year, "C1": z.ctx,
                             "C2": z.pullback and not z.event, "atr": atr[i], "rv20": rv[i], **f})
    return pd.DataFrame(ev_rows), pd.DataFrame(ctl_rows)


def add_excess(E, K, grp, tag):
    for k in ps.HORIZONS:
        col = f"r{k}"
        m = K.groupby(["instrument", "year"])[col].mean().rename(f"m_{tag}_{k}")
        E = E.join(m, on=["instrument", "year"])
        E[f"x{tag}_{k}"] = E[col] - E[f"m_{tag}_{k}"]
    for comp in ("on10", "id10"):
        m = K.groupby(["instrument", "year"])[comp].mean().rename(f"m_{tag}_{comp}")
        E = E.join(m, on=["instrument", "year"])
        E[f"x{tag}_{comp}"] = E[comp] - E[f"m_{tag}_{comp}"]
    return E


def blocks(sess, kind):
    s = pd.DatetimeIndex(sess)
    return (s.year * 10 + ((s.month - 1) // (2 if kind == "bimonthly" else 3))).to_numpy()


def race_controls(data, K, m_risk):
    out = []
    for s, (D, ev, st, atr) in data.items():
        for z in K[(K.instrument == s) & K.C1].itertuples():
            inv = z.entry - m_risk * z.atr
            w1, w2, _ = ps.race(D, z.i, z.entry, inv)
            out.append((w1, w2))
    a = np.array(out, float)
    return {"p_plus1R_first": float(np.nanmean(a[:, 0])), "p_plus2R_first": float(np.nanmean(a[:, 1])),
            "timeouts_1R": int(np.isnan(a[:, 0]).sum()), "n": len(a)}


def exposure_book(data, E, cost=ps.COST_PS):
    """Non-overlapping 10-session holds per instrument from the next open; equal 1/3 sleeves vs buy-and-hold."""
    sl, bh = [], []
    for s, (D, ev, st, atr) in data.items():
        d = D.d
        o, c = d.open.to_numpy(), d.close.to_numpy()
        r = np.zeros(len(d))
        inpos = np.zeros(len(d), bool)
        busy = -1
        for t in sorted(E[E.instrument == s].i):
            if t + 1 <= busy:
                continue
            a, b = t + 1, t + 10
            r[a] += (c[a] - cost / 2) / o[a] - 1
            for m in range(a + 1, b + 1):
                r[m] += c[m] / c[m - 1] - 1
            r[b] -= cost / 2 / c[b]
            inpos[a:b + 1] = True
            busy = b
        sl.append(pd.Series(r, d.index))
        bh.append(pd.Series(np.r_[0, c[1:] / c[:-1] - 1], d.index))
        sl[-1].attrs["inpos"] = inpos.mean()
    start = E.session.min()
    S = pd.concat(sl, axis=1).mean(axis=1)[start:]
    B = pd.concat(bh, axis=1).mean(axis=1)[start:]

    def stats(x):
        eq = (1 + x).cumprod()
        dd = float((eq / eq.cummax() - 1).min())
        return {"total_pct": round(100 * (eq.iloc[-1] - 1), 2), "ann_vol_pct": round(100 * x.std() * np.sqrt(252), 2),
                "sharpe": round(float(x.mean() / x.std() * np.sqrt(252)), 3) if x.std() > 0 else None,
                "max_dd_pct": round(100 * dd, 2)}
    tim = float(np.mean([s_.attrs["inpos"] for s_ in sl]))
    return {"strategy": stats(S), "buy_hold": stats(B), "time_in_market": round(tim, 3),
            "return_per_exposure_day_bp": round(1e4 * S.sum() / max(1, tim * len(S)), 2),
            "buy_hold_return_per_day_bp": round(1e4 * B.mean(), 2)}


def verdict(E):
    x = E["xC1_10"]
    ci = ps.block_ci(x, blocks(E.session, "bimonthly"))
    top = x.sort_values(ascending=False)
    k = int(np.ceil(0.05 * len(x)))
    yrs = E.groupby("year")["xC1_10"].mean()
    ins = E.groupby("instrument")["xC1_10"].mean()
    v = {"n": int(len(E)), "excess10_vs_C1": float(x.mean()), "ci95": ci, "excess10_vs_C2": float(E["xC2_10"].mean()),
         "excess5_vs_C1": float(E["xC1_5"].mean()), "years_positive": int((yrs > 0).sum()),
         "instruments_positive": int((ins > 0).sum()), "excess_without_top5pct": float(top.iloc[k:].mean())}
    t = {"T1_excess_ge_hurdle": v["excess10_vs_C1"] >= CR["hurdle_atr"], "T2_ci_lower_gt_0": ci[0] > 0,
         "T3_vs_C2_gt_0": v["excess10_vs_C2"] > 0, "T4_excess5_gt_0": v["excess5_vs_C1"] > 0,
         "T5_years": v["years_positive"] >= CR["min_years_positive"], "T6_instruments": v["instruments_positive"] == 3,
         "T7_ex_top5pct_gt_0": v["excess_without_top5pct"] > 0}
    t = {a: bool(b) for a, b in t.items()}
    if all(t.values()):
        out = "SUPPORTED"
    elif v["excess10_vs_C1"] <= 0 and ci[1] < CR["hurdle_atr"]:
        out = "CONTRADICTED"
    else:
        out = "INSUFFICIENT EVIDENCE"
    return {"values": v, "tests": t, "verdict": out}


def describe(E, K):
    o = {}
    for k in ps.HORIZONS:
        bk = "quarterly" if k == 20 else "bimonthly"
        for tag in ("C0", "C1", "C2"):
            col = f"x{tag}_{k}"
            if col in E and E[col].notna().any():
                y = E[E[col].notna()]
                o[f"excess{k}_vs_{tag}"] = {"mean": round(float(y[col].mean()), 4), "ci95": [round(c, 4) for c in ps.block_ci(y[col], blocks(y.session, bk))],
                                            "n": int(len(y))}
        o[f"event_r{k}_mean"] = round(float(E[f"r{k}"].mean()), 4)
        o[f"event_win{k}"] = round(float((E[f"r{k}"] > 0).mean()), 3)
        o[f"C1_win{k}"] = round(float((K[K.C1][f"r{k}"] > 0).mean()), 3)
    o["excess10_vs_C1_quarterly_blocks_ci95"] = ps.block_ci(E.xC1_10, blocks(E.session, "quarterly"))
    o["overnight_vs_intraday_excess10_vs_C1"] = {"overnight": round(float(E.xC1_on10.mean()), 4), "intraday": round(float(E.xC1_id10.mean()), 4)}
    o["gap_at_entry_atr"] = {"events_mean": round(float(E.gap_atr.mean()), 4), "C1_mean": round(float(K[K.C1].gap_atr.mean()), 4)}
    o["close_entry_r10_mean"] = round(float(E.r10_close_entry.mean()), 4)
    o["by_year"] = {int(y): {"n": int(len(g)), "excess10_vs_C1": round(float(g.xC1_10.mean()), 4)} for y, g in E.groupby("year")}
    o["by_instrument"] = {s: {"n": int(len(g)), "excess10_vs_C1": round(float(g.xC1_10.mean()), 4)} for s, g in E.groupby("instrument")}
    o["race"] = {"events_p_plus1R_first": round(float(np.nanmean(E.race1)), 3), "events_p_plus2R_first": round(float(np.nanmean(E.race2)), 3),
                 "events_timeouts_1R": int(E.race1.isna().sum()), "risk_atr_median": round(float(E.risk_atr.median()), 3)}
    q = K[K.C1].copy()
    cuts = q.groupby("instrument").rv20.quantile([1 / 3, 2 / 3]).unstack()
    def terc(r):
        a, b = cuts.loc[r.instrument]
        return 0 if r.rv20 <= a else (1 if r.rv20 <= b else 2)
    q["terc"] = q.apply(terc, axis=1)
    Ev = E.copy()
    Ev["terc"] = Ev.apply(terc, axis=1)
    mt = q.groupby(["instrument", "terc"]).r10.mean().rename("m")
    Ev = Ev.join(mt, on=["instrument", "terc"])
    o["excess10_vs_C1_by_vol_tercile"] = {int(t): {"n": int(len(g)), "excess": round(float((g.r10 - g.m).mean()), 4)} for t, g in Ev.groupby("terc")}
    o["controls_n"] = {"C0": int(len(K)), "C1": int(K.C1.sum()), "C2": int(K.C2.sum())}
    o["event_features"] = {k: round(float(E[k].median()), 3) for k in ("depth_atr", "sess_h_to_t", "sess_l_to_t", "n_areas_touched")}
    o["area_is_swing_low_share"] = round(float(E.area_is_swing_low.mean()), 3)
    return o


def main(mode, out):
    out = Path(out)
    if mode not in ("feasibility", "evaluate"):
        raise SystemExit("mode must be feasibility or evaluate")
    log = out / "execution_record.jsonl"
    if log.exists():
        raise SystemExit("an attempt already exists in this directory: no repeated run")
    out.mkdir(parents=True, exist_ok=True)
    rec = {"mode": mode, "start_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "head": git("rev-parse", "HEAD").stdout.strip()}
    chk = integrity(mode)
    if not all(chk.values()):
        log.open("a").write(json.dumps({**rec, "integrity": chk, "result": "refused: integrity"}) + "\n")
        raise SystemExit("integrity check failed: " + json.dumps(chk))
    log.open("a").write(json.dumps({**rec, "result": "started"}) + "\n")
    data, sess = load_all()
    if mode == "feasibility":
        res = {"mode": mode, "checks": chk, **feasibility(data)}
        for s, (D, ev, st, atr) in data.items():   # recognition record only: no prices after the event
            ev.drop(columns=["close"]).to_csv(out / f"{s}_events.csv", index=False)
    else:
        E, K = measure(data)
        E = add_excess(E, K, None, "C0")
        E = add_excess(E, K[K.C1], None, "C1")
        E = add_excess(E, K[K.C2], None, "C2")
        m_risk = float(E.risk_atr.median())
        res = {"mode": mode, "checks": chk, "decision": verdict(E), "describe": describe(E, K),
               "race_C1": race_controls(data, K, m_risk), "exposure_book": exposure_book(data, E)}
        E.to_csv(out / "events_measured.csv.gz", index=False)
        K.to_csv(out / "controls_measured.csv.gz", index=False)
    (out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    log.open("a").write(json.dumps({**rec, "end_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "result": "completed",
                                    "summary": res.get("passed", res.get("decision", {}).get("verdict"))}) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k in ("passed", "events_with_10_session_window", "per_instrument", "per_year", "decision")}, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
