"""V2_6 contemporary evaluation (SPECIFICATION.md, protocol.json). Reads local files only; no data provider is contacted.
  python run.py checks     original-fill identity checks (known results only)
  python run.py evaluate   the single evaluation; refuses without passed checks or if results exist
No strategy logic lives here: V2_6 is the frozen engine, fills are consolidated/v3x.py with no V3 change."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
REPO = ASPS.parent.parent
for q in ("consolidated", "data_expansion", "htc", "b1v3", "b1v2", "capped_entry", "execution_foundation", ".", "source"):
    sys.path.insert(0, str((ASPS / q).resolve()))
os.chdir(ASPS / "source")
import periods as PD  # noqa: E402
import run_all as RA  # noqa: E402
import runners as RN  # noqa: E402
import v3x  # noqa: E402

PR = json.loads((HERE / "protocol.json").read_text())
OUT = HERE / "evidence"
NAMES = {"D": "development", "R": "reference", "C": "recent"}
MIN = v3x.MIN
CH = PR["strategy"]["changes"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def integrity():
    chk = {k: v for k, v in RA.integrity().items()}
    for line in (HERE / "FREEZE.sha256").read_text().splitlines():
        h, p = line.split()
        chk[f"this:{p}"] = sha(HERE / p) == h
    st = subprocess.run(["git", "status", "--porcelain", "--", "*.py", "*.json", "*.md", "*.yaml", "*.sha256"], cwd=HERE,
                        capture_output=True, text=True).stdout
    chk["code_committed"] = not [x for x in st.splitlines() if "evidence/" not in x]
    return chk


def load(p):
    """Inputs as in the consolidated evaluation; D is restricted to entries from 2019 (2016-2018 warm-up only)."""
    R, R3, P, _, reserved, sess, n = PD.prepare(NAMES[p], v3_mask=(p == "R"))
    ys = PR["periods"][p]
    for s, (X, m, o, mask) in P.items():
        d = pd.DatetimeIndex(X["cx"]["session"])
        mask = mask & (d.year >= ys[0]) & (d.year <= ys[-1])
        assert not d[mask].isin(reserved).any()
        P[s] = (X, m, o, np.asarray(mask))
    return R, R3, P, reserved, sess, n


# ------------------------------------------------------------------ checks
def check_period(p):
    from scripts import strategy_v2 as S
    R, R3, P, reserved, sess, _ = load(p)
    out = {}
    if p == "C":
        orig = None
    else:
        orig = v3x.run(R, R3, P, CH, None)
        hist = v3x.run(R, R3, P, CH, v3x.HIST)
        a, b = (z.sort_values(["instrument", "t", "opp"]).reset_index(drop=True) for z in (orig, hist))
        out["hist_layer_equals_original"] = bool(len(a) == len(b) and (a.opp == b.opp).all() and np.allclose(a.R, b.R, atol=1e-9))
    if p == "D":
        t = pd.read_parquet(REPO / "results/v4_export/trades.parquet")
        t = t[t.config == "V2_6"]
        j0 = {(s, o["id"]): P[s][0]["cx"]["session"].iat[o["j0"]] for s in P for o in P[s][2]}
        j = pd.Series([j0.get(k) for k in zip(t.instrument, t.opp)], index=t.index)
        out["saved_ids_unknown"] = int(j.isna().sum())
        t = t[pd.to_datetime(j) >= pd.Timestamp("2019-01-02")]
        a = orig.sort_values(["instrument", "t", "opp"]).reset_index(drop=True)
        b = t.sort_values(["instrument", "t", "opp"]).reset_index(drop=True)
        out["n_rerun"], out["n_saved"] = len(a), len(b)
        out["equals_saved"] = bool(len(a) == len(b) and out["saved_ids_unknown"] == 0 and (a.opp.values == b.opp.values).all()
                                   and np.allclose(a[["fill", "stop", "R"]], b[["fill", "stop", "R"]], atol=1e-9, rtol=0))
    if p == "R":
        for bk, tr in (("R_setup", orig), ("R_portfolio", v3x.portfolio(R, orig))):
            m, w = S.metrics(R, tr, 2.0, False), PR["identity"][bk]
            out[bk] = {"n": m["n"], "total_R": m["total_R"]}
            out[f"{bk}_equals_published"] = bool(m["n"] == w["n"] and abs(m["total_R"] - w["total_R"]) < PR["identity"]["tolerance_R"])
    if p in "RC":
        led = pd.read_csv(ASPS / f"consolidated/evidence/trades_V3_D_corrected_setup_P{2 if p == 'R' else 3}.csv.gz")
        bad = 0
        for r in led.itertuples():
            m = P[r.instrument][1]
            i = int(np.searchsorted(m["t"], r.entry_ns))
            bad += not (i < len(m["t"]) and m["t"][i] == r.entry_ns and abs(m["open"][i] + .02 - r.fill) < 1e-6)
        out["ledger_prices"], out["ledger_prices_match"] = len(led), bad == 0
    return p, out


def checks():
    chk = integrity()
    if not all(chk.values()):
        sys.exit("integrity failed: " + str([k for k, v in chk.items() if not v]))
    files = {}
    for line in (ASPS / "dev/SHA256SUMS").read_text().splitlines():
        h, f = line.split()
        if "split_1m" in f:
            files[Path(f).name] = sha(ASPS / "dev" / f) == h
    with ProcessPoolExecutor(3) as ex:
        res = dict(ex.map(check_period, "DRC"))
    must = [res["D"]["hist_layer_equals_original"], res["D"]["equals_saved"], res["R"]["hist_layer_equals_original"],
            res["R"]["R_setup_equals_published"], res["R"]["R_portfolio_equals_published"], res["R"]["ledger_prices_match"],
            res["C"]["ledger_prices_match"]]
    res["file_checksums_match"] = f"{sum(files.values())} of {len(files)}"
    res["passed"] = bool(all(must))
    OUT.mkdir(exist_ok=True)
    (OUT / "checks.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


# ------------------------------------------------------------------ corrected trades and matched entries
def standard(R, tr, P, bk):
    x = RN.v3_std(R, tr, "V2_6", bk, P)
    for c in ("opp", "fam", "setup_note", "t"):
        x[c] = tr[c].to_numpy()
    rk = R["risk"]
    raw = tr["fill"] - (tr["I"] - rk["stop_buffer_atr"] * tr["atr"])            # fill = plan price under corrected execution
    x["widened"] = (raw < np.maximum(rk["stop_floor_atr"] * tr["atr"], rk["stop_floor_usd"]) - 1e-12).to_numpy()
    x["overnight"] = tr["sessions_crossed"].to_numpy() > 0
    gap = []                                                                   # sensitivity: +1R gap at the open - 0.02
    for r in tr.itertuples():
        if r.why in ("early_gap", "target_gap"):
            gap.append((P[r.instrument][1]["open"][r.xi] - v3x.CORR.exit_slip - r.fill_exec) / r.risk - r.R)
        else:
            gap.append(0.0)
    x["stress_R_gap_open"] = x["stress_R"] + np.array(gap, dtype=float)
    return x


def matched(R, P, tr, p):
    """[draw x trade] stressed R and overnight flags of random entries under the corrected execution."""
    from strategy import engine_v2 as V
    sim = v3x.make_simulate(V, v3x.CORR)
    q = PR["matched"]
    rng = np.random.default_rng([q["seed"], "DRC".index(p)])
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    h1, m1 = map(int, R["session"]["decision_window"][1].split(":"))
    c2 = 4 * R["costs"]["per_share_side"]
    pools = {}
    for s, (X, m, _, mask) in P.items():
        cx = X["cx"]
        mon = pd.DatetimeIndex(cx["session"]).to_period("M")
        ok = mask & ((cx["tod"] >= h0 * 60 + m0) & (cx["tod"] <= h1 * 60 + m1) & ~cx["last"] & cx["A"].notna()).to_numpy()
        for mo in np.unique(mon[ok]):
            pools[(s, mo)] = np.flatnonzero(ok & (mon == mo))
    out = np.full((q["draws"], len(tr)), np.nan)
    on = np.zeros(out.shape, bool)
    for k, r in enumerate(tr.itertuples()):
        X, m, _, _ = P[r.instrument]
        cx = X["cx"]
        pool = pools[(r.instrument, pd.Timestamp(r.session).to_period("M"))]
        got = tries = 0
        while got < q["draws"]:
            tries += 1
            if tries > q["draws"] + q["max_redraws"]:
                raise RuntimeError("matched entries: too many redraws")
            j = int(rng.choice(pool))
            due = int(cx["t"].iat[j]) + v3x.CORR.latency_min * MIN
            e = int(np.searchsorted(m["t"], due, "left"))
            if e >= len(m["t"]) or m["t"][e] != due or e >= m["flat"][m["sid"][e]]:
                continue
            plan = cx["C"].iat[j] + v3x.CORR.anchor_tol
            risk = r.risk / r.atr * cx["A"].iat[j]
            s = sim(R, X, m, {"e": e, "fill": plan, "fill_exec": m["open"][e] + v3x.CORR.entry_slip, "stop": plan - risk,
                              "risk": risk, "target": plan + r.target_R * risk, "mode": r.mode}, 1, "M_B")
            if s is None:
                continue
            out[got, k], on[got, k] = s["R"] - c2 / risk, s["sessions_crossed"] > 0
            got += 1
    return out, on


def period(p):
    R, R3, P, reserved, sess, n_res = load(p)
    st = v3x.run(R, R3, P, CH, v3x.CORR)
    assert not pd.DatetimeIndex(st["session"]).isin(reserved).any()
    assert set(pd.DatetimeIndex(st["session"]).year) <= set(PR["periods"][p])
    M, on = matched(R, P, st, p)
    x = standard(R, st, P, "setup")
    htc = pd.read_csv(ASPS / f"consolidated/evidence/trades_HTC-A_frozen_portfolio_P{'DRC'.index(p) + 1}.csv.gz")
    x["in_portfolio"] = st.index.isin(v3x.portfolio(R, st).index)
    x["htc_same"] = [bool(((htc.instrument == s) & (htc.entry_ns <= t) & (htc.exit_ns > t)).any()) for s, t in zip(x.instrument, x.t)]
    x["htc_any"] = [bool(((htc.entry_ns <= t) & (htc.exit_ns > t)).any()) for t in x.t]
    x["in_combined"] = st.index.isin(v3x.portfolio(R, st[~x["htc_same"].to_numpy()]).index)
    x["period"] = p
    return x, M, on, int(n_res)


# ------------------------------------------------------------------ metrics
def met(t, span, col="stress_R"):
    if len(t) == 0:
        return {"n": 0}
    u = t.assign(stress_R=t[col])
    v = u["stress_R"].to_numpy()
    dd, days, since = RA.drawdown(u)
    end = min(pd.Timestamp(span[1]), pd.Timestamp(PR["last_session"]))
    mo = (end - pd.Timestamp(span[0])).days / 30.4375
    q05, _ = RA.bootstrap(u, span, PR["bootstrap"]["reps"], PR["bootstrap"]["seed"])
    return {"n": len(v), "small": len(v) < PR["small_group_n"], "win": float((v > 0).mean()), "exp": float(v.mean()),
            "exp_gross": float(u.gross_R.mean()), "pf": RA.pf(v), "total": float(v.sum()), "max_dd": dd, "dd_longest_days": days,
            "dd_open_since": None if since is None else str(since.date()), "avg_win": float(v[v > 0].mean()) if (v > 0).any() else None,
            "avg_loss": float(v[v <= 0].mean()) if (v <= 0).any() else None, "per_month": len(v) / mo, "boot_q05": q05}


def bench(t, M, on, idx, sel_on=None):
    """V2_6 against the matched draw-books on the same trades. sel_on: against the draws of the whole group that ended with
    that overnight outcome (M, on already restricted to the group)."""
    if sel_on is None:
        D = M[:, idx]
    else:
        D = np.where(on == sel_on, M, np.nan)
    b = np.nanmean(D, axis=1)
    v = float(t["stress_R"].mean())
    return {"matched_mean": float(b.mean()), "matched_p95": float(np.percentile(b, 95)), "excess": v - float(b.mean()),
            "percentile": float((b < v).mean() * 100)}


def monthly(t):
    e = RA.ts(t["exit_ns"]).tz_localize(None).to_period("M")
    return t["stress_R"].groupby(np.asarray(e)).sum().reindex(pd.period_range("2019-01", "2026-12", freq="M"), fill_value=0.0)


def concurrency(t):
    ev = sorted([(a, 1, s) for a, s in zip(t.entry_ns, t.instrument)] + [(b, -1, s) for b, s in zip(t.exit_ns, t.instrument)],
                key=lambda z: (z[0], z[1]))
    tot, inst, mx, over3, double = 0, {}, 0, 0, 0
    for _, d, s in ev:
        tot += d
        inst[s] = inst.get(s, 0) + d
        mx = max(mx, tot)
        over3 += d > 0 and tot > 3
        double += d > 0 and inst[s] > 1
    return {"max_open_R": mx, "entries_making_over_3R": int(over3), "entries_doubling_instrument": int(double)}


def summarize(x, M, on):
    sp = PR["spans"]
    groups = {"D": "D", "R": "R", "C": "C", "RC": "RC", "ALL": "DRC"}
    res = {}
    for bk, base in (("setup", np.ones(len(x), bool)), ("portfolio", x.in_portfolio.to_numpy())):
        B = {}
        for g, ps in groups.items():
            k = base & x.period.isin(list(ps)).to_numpy()
            t = x[k]
            B[g] = {**met(t, sp[g]), "exp_gap_open": float(t.stress_R_gap_open.mean()), **bench(t, M, on, k)}
            sub = {}
            for name, f in (("breakout", x.fam == "A"), ("continuation", x.fam == "B"), ("SPY", x.instrument == "SPY"),
                            ("QQQ", x.instrument == "QQQ"), ("widened", x.widened), ("not_widened", ~x.widened)):
                kk = k & f.to_numpy()
                if kk.any():
                    sub[name] = {**met(x[kk], sp[g]), **bench(x[kk], M, on, kk)}
            for name, f in (("same_session", False), ("overnight", True)):
                kk = k & (x.overnight.to_numpy() == f)
                if kk.any():
                    sub[name] = {**met(x[kk], sp[g]), "exp_gap_open": float(x[kk].stress_R_gap_open.mean()),
                                 **bench(x[kk], M[:, k], on[:, k], None, f)}
            B[g]["splits"] = sub
        t = x[base]
        B["years"] = {int(y): {"n": len(z), "exp": float(z.stress_R.mean()), "total": float(z.stress_R.sum()), "win": float((z.stress_R > 0).mean())}
                      for y, z in t.groupby("year")}
        B["exit_reasons"] = t.exit_reason.value_counts().to_dict()
        B["losses_beyond_plan"] = int((t.stress_R < -PR["loss_beyond_plan_R"]).sum())
        res[bk] = B
    h = pd.concat([pd.read_csv(ASPS / f"consolidated/evidence/trades_HTC-A_frozen_portfolio_P{i}.csv.gz") for i in (1, 2, 3)])
    h = h[h.year >= 2019]
    pf, cb = x[x.in_portfolio], x[x.in_combined]
    mh, mv, mc = monthly(h), monthly(pf), monthly(cb)
    comb = pd.concat([h, cb], ignore_index=True)
    ratio = lambda s: float(s.mean() / s.std(ddof=1))  # noqa: E731
    res["htc"] = {"monthly_corr": float(mh.corr(mv)), "ratio_htc": ratio(mh), "ratio_combined": ratio(mh + mc), "ratio_v26": ratio(mv),
                  "htc_alone": met(h, sp["ALL"]), "combined": met(comb, sp["ALL"]), "v26_trades_in_combined": len(cb),
                  "v26_entries_while_htc_same_instrument": float(pf.htc_same.mean()), "v26_entries_while_htc_any": float(pf.htc_any.mean()),
                  "concurrency": concurrency(comb)}
    return res


def retention(res):
    q, b, y = PR["retention"], res["portfolio"], res["portfolio"]["years"]
    A, C = b["ALL"], b["C"]
    H = res["htc"]
    yp = sum(y.get(k, {"total": 0})["total"] > 0 for k in range(2019, 2027))
    inst = [A["splits"].get(s, {"total": -1})["total"] for s in ("SPY", "QQQ")]
    return {"1 contemporary expectancy": C["exp"] >= q["exp_C_min"] and C["n"] >= q["n_C_min"],
            "2 contemporary profit factor": (C["pf"] or 0) >= q["pf_C_min"],
            "3 earlier periods": b["D"]["exp"] > q["exp_D_above"] and b["R"]["exp"] > q["exp_R_above"],
            "4 reliable profitability": b["RC"]["boot_q05"] > q["boot_RC_q05_above"],
            "5 consistency": yp >= q["years_positive_min"] and all(v > q["both_instruments_total_above"] for v in inst),
            "6 drawdown": A["max_dd"] <= q["max_dd_ALL"], "7 win rate": A["win"] >= q["win_ALL_min"],
            "8 matched entries": A["excess"] >= q["matched_excess_ALL_min"] and A["percentile"] > q["matched_percentile_ALL_above"]
            and C["excess"] > q["matched_excess_C_above"],
            "9 improvement over HTC-A": H["monthly_corr"] <= q["htc_monthly_corr_max"] and H["ratio_combined"] > H["ratio_htc"]}


def objectives(b):
    out = {}
    for g, n in (("ALL", 8), ("C", 2)):
        m = b[g]
        yrs = [b["years"].get(k, {"total": 0})["total"] > 0 for k in (range(2019, 2027) if g == "ALL" else (2025, 2026))]
        out[g] = {"expectancy": m["exp"] >= .30, "win_50": m["win"] >= .50, "win_65_75": .65 <= m["win"] <= .75, "pf_1.75": (m["pf"] or 0) >= 1.75,
                  "drawdown_15R": m["max_dd"] <= 15, "consistency": sum(yrs) >= 2 / 3 * n and all(
                      m["splits"].get(s, {"total": -1})["total"] >= 0 for s in ("SPY", "QQQ")), "frequency": m["per_month"] * 12 >= 6}
    return out


def evaluate(out=OUT, gate=True):
    if gate:
        chk = integrity()
        if not all(chk.values()):
            sys.exit("integrity failed: " + str([k for k, v in chk.items() if not v]))
        if not json.loads((out / "checks.json").read_text())["passed"]:
            sys.exit("refused: checks not passed")
        if (out / "results.json").exists():
            sys.exit("refused: already run")
    out.mkdir(exist_ok=True)
    with (out / "execution_record.jsonl").open("a") as f:
        f.write(json.dumps({"utc": pd.Timestamp.now(tz="UTC").isoformat(), "event": "evaluation started"}) + "\n")
    if gate:
        with ProcessPoolExecutor(3) as ex:
            parts = list(ex.map(period, "DRC"))
    else:
        parts = [period(p) for p in "DRC"]
    x = pd.concat([a[0] for a in parts], ignore_index=True)
    M, on = np.concatenate([a[1] for a in parts], axis=1), np.concatenate([a[2] for a in parts], axis=1)
    res = summarize(x, M, on)
    res["reserved_sessions"] = {p: a[3] for p, a in zip("DRC", parts)}
    res["retention"] = {k: bool(v) for k, v in retention(res).items()}
    res["retained"] = all(res["retention"].values())
    res["objectives"] = objectives(res["portfolio"])
    x.drop(columns=["candidate", "book"]).to_csv(out / "trades_V2_6_corrected.csv.gz", index=False)
    (out / "results.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item()))
    with (out / "execution_record.jsonl").open("a") as f:
        f.write(json.dumps({"utc": pd.Timestamp.now(tz="UTC").isoformat(), "event": "evaluation completed"}) + "\n")
    print(json.dumps(res["retention"], indent=1), "\nretained:", res["retained"])
    return res


if __name__ == "__main__":
    {"checks": checks, "evaluate": evaluate}[sys.argv[1]]()
