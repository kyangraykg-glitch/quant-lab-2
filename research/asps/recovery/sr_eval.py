"""SR runner (SR_SPEC.md).
  verify     real-data causality and mechanics checks; no result printed or stored
  count      outcome-blind feasibility: counts only
  evaluate   the single frozen development run"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
for d in ("stocks", "htc", "data_expansion", "earnings", "recovery"):
    sys.path.insert(0, str(ASPS / d))
import erc  # noqa: E402
import htc  # noqa: E402
import htcx  # noqa: E402
import sr  # noqa: E402

P, OUT, FREEZE = sr.P, HERE / "evidence", HERE / "sr_freeze.sha256"
TZ = "America/New_York"
START = pd.Timestamp(P["signal_start"], tz=TZ).value
WEEKS = (pd.Timestamp("2021-12-31") - pd.Timestamp(P["signal_start"])).days / 7
STOCKS = [x["symbol"] for x in json.loads((ASPS / "stocks/universe.json").read_text())["universe"]]
ETF = ["SPY", "QQQ"]
FEAT = ["bounce", "depth", "since_low", "vol", "d20"]
_CA = None


# ===================================================================== per-instrument work (parallel)
def inst(sym, side):
    global _CA
    if sym in ETF:
        I = htc.load(sym)
        if I.divs:
            raise AssertionError("ETF dividends are excluded by specification")
    else:
        _CA = _CA or (htcx.corp_actions("dev"), htcx.daily_ratio("dev"))
        I, _ = htcx.make(sym, 2016, 2021, "dev", *_CA)
    return sr.prepare(sr.mirror(I) if side == "bear" else I)


def job(a):
    sym, side = a
    I = inst(sym, side)
    ev, rd = sr.scan(I)
    yr = I.sess.index.year.to_numpy()
    slot = I.b30.groupby("s").cumcount().to_numpy()
    rows, status = [], {}
    for r in ev.to_dict("records"):
        r.update(sym=sym, side=side, year=int(yr[r["s"]]), slot=int(slot[r["j"]]))
        if r["trig_end"] < START:
            continue
        r["status"] = sr.blocked(I, r)
        if r["kind"] == "recovery":
            if not r["status"] and r["since_low"] > P["low_age_max_sessions"]:
                r["status"] = "low_too_old"
            if not r["status"]:
                r = {**sr.plan(I, r), **sr.tags(I, r)}
            status[r["status"]] = status.get(r["status"], 0) + 1
        rows.append(r)
    rd = rd.assign(sym=sym, year=yr[rd["s"]], slot=slot[rd["j"]]) if len(rd) else rd
    if len(rd):
        rd = rd[(rd["trig_end"] >= START) & np.array([not sr.blocked(I, {"s": s}) for s in rd["s"]])]
    status["declines_without_K"] = I._single_leg
    return sym, pd.DataFrame(rows), rd, status


def collect(syms, side, ex):
    ev, rd, st = [], [], {}
    for sym, e, r, s in ex.map(job, [(s, side) for s in syms]):
        ev.append(e)
        rd.append(r)
        for k, v in s.items():
            st[k] = st.get(k, 0) + v
    return pd.concat(ev, ignore_index=True), pd.concat(rd, ignore_index=True), st


# ===================================================================== controls
def match(tr, pool, sd):
    """Nearest pool bars: same year, every feature within the caliper, not the same stock within 5 sessions, one per decline low."""
    q = pool.get(tr["year"])
    if q is None:
        return []
    z = np.abs(q["X"] - np.array([tr[f] for f in FEAT])) / sd
    ok = (z <= P["control_caliper_sd"]).all(1) & ~((q["sym"] == tr["sym"]) & (np.abs(q["s"] - tr["s"]) <= P["control_gap_sessions"]))
    ix = np.flatnonzero(ok)
    out, seen = [], set()
    for i in ix[np.argsort((z[ix] ** 2).sum(1), kind="stable")]:
        k = (q["sym"][i], q["Lj"][i])
        if k not in seen:
            seen.add(k)
            out.append(i)
            if len(out) == P["control_draws"]:
                break
    return [(q["sym"][i], int(q["j"][i]), float(q["atr"][i]), float(q["leg"][i]), int(q["slot"][i]), q["X"][i].tolist()) for i in out]


def mkpool(d):
    return {int(y): {**{k: g[k].to_numpy() for k in ("sym", "s", "j", "Lj", "atr", "leg", "slot")}, "X": g[FEAT].to_numpy(float)} for y, g in d.groupby("year")}


def sims(a):
    """Run a list of (trade id, kind, j, atr, geo) for one instrument."""
    sym, side, todo = a
    I = inst(sym, side)
    b = I.b30
    t1, s_ = b["t1"].to_numpy(), b["s"].to_numpy()
    earn = earnings_sessions(sym, I)
    res = []
    for tid, kind, j, atr, geo in todo:
        if j + 1 >= len(b) or (kind != "trade" and int(s_[j + 1]) in I.disc):
            continue
        J = I
        if kind == "earn":
            es = int(s_[j + 1])
            J = sr.dataclasses.replace(I, disc=sorted(set(I.disc) | {x for x in earn if x > es}))
        t = sr.run(J, dict(entry_after=t1[j], atr=atr), geo, stock=sym not in ETF)
        if t:
            res.append({**{k: t[k] for k in KEEP}, "id": tid, "ckind": kind, "csym": sym, "cs": int(s_[j]), "stops_hist": t["stops_hist"] if kind in ("trade", "late") else None})
    return res


KEEP = ["R", "R_gross", "R_base", "cost_R", "div_R", "fill", "risk", "entry_time", "exit_time", "entry_s", "exit_s", "exit_reason", "t1_hit", "t1_time",
        "hold_sessions", "overnight_R", "intraday_R", "mfe_R", "mae_R", "ambiguous_exit", "t1_leg_R", "runner_leg_R"]


def earnings_sessions(sym, I):
    p = erc.AV / f"AV_{sym}.json"
    if not p.exists():
        return []
    q = erc.load_events(sym)
    if q is None:
        return []
    ix = I.sess.index
    out = []
    for r in q.itertuples():
        i = int(ix.searchsorted(r.report, side="right" if r.time == "post-market" else "left"))   # unknown time: the earlier session
        if i < len(ix) and r.report >= ix[0]:
            out.append(i)
    return out


def execute(T, side, ex, bounce=None, ready=None, kinds=("trade", "late", "drift", "earn")):
    """Simulate trades, the late entry, matched controls. Returns trades and a long control table."""
    T = T.reset_index(drop=True)
    T["id"] = T.index
    todo = {}
    add = lambda sym, *x: todo.setdefault(sym, []).append(x)       # noqa: E731
    geo = [tuple(x) for x in T[["risk_atr", "T1_R", "T2_R"]].to_numpy(float)]
    rng = np.random.default_rng(P["seed"])
    meta = {}
    if ready is not None:
        sd = T[FEAT].std().to_numpy(float)
        for name, src in (("ready", mkpool(ready)), ("bounce", mkpool(bounce))):
            for t in T.to_dict("records"):
                for sym, j, atr, leg, slot, x in match(t, src, sd):
                    add(sym, t["id"], name, j, atr, geo[t["id"]])
                    meta[(t["id"], name, sym, j)] = (leg, slot, *x)
    for t in T.to_dict("records"):
        add(t["sym"], t["id"], "trade", int(t["j"]), t["atr"], geo[t["id"]])
        if "earn" in kinds:
            add(t["sym"], t["id"], "earn", int(t["j"]), t["atr"], geo[t["id"]])
    dr = ex.map(draws, [(sym, side, g[["id", "year", "slot"]].to_records(index=False).tolist(), int(rng.integers(1 << 31))) for sym, g in T.groupby("sym")])
    for sym, rows in dr:
        for tid, j, atr in rows:
            add(sym, tid, "drift", j, atr, geo[tid])
    late = ex.map(late_plans, [(sym, side, g.to_dict("records")) for sym, g in T.groupby("sym")])
    for sym, rows in late:
        for tid, j, atr, g in rows:
            add(sym, tid, "late", j, atr, g)
    X = pd.DataFrame([r for part in ex.map(sims, [(s, side, v) for s, v in todo.items()]) for r in part])
    tr = T.drop(columns=["fill", "risk"]).merge(X[X["ckind"] == "trade"].drop(columns=["ckind", "csym", "cs"]), on="id", validate="one_to_one")
    return tr, X[X["ckind"] != "trade"].reset_index(drop=True), meta


def draws(a):
    sym, side, rows, seed = a
    I = inst(sym, side)
    s_ = I.b30["s"].to_numpy()
    slot = I.b30.groupby("s").cumcount().to_numpy()
    yr = I.sess.index.year.to_numpy()[s_]
    A = np.r_[np.nan, I.atr[:-1]][s_]
    ok = np.isfinite(A) & (I.b30["t1"].to_numpy() >= START) & np.array([not sr.blocked(I, {"s": s}) for s in s_])
    rng = np.random.default_rng(seed)
    out = []
    for tid, y, sl in rows:
        pool = np.flatnonzero(ok & (yr == y) & (slot == sl))
        if len(pool):
            out += [(tid, int(j), float(A[j])) for j in rng.choice(pool, P["control_draws"], replace=len(pool) < P["control_draws"])]
    return sym, out


def late_plans(a):
    sym, side, rows = a
    I = inst(sym, side)
    out = []
    for r in rows:
        p = sr.plan(I, r, late=1)
        if p["status"] == "ok":
            out.append((r["id"], int(r["j"]) + 1, r["atr"], (p["risk_atr"], p["T1_R"], p["T2_R"])))
    return sym, out


# ===================================================================== statistics
def boot(x, entry_time, freq, q=0.05):
    m = pd.to_datetime(entry_time, utc=True).dt.tz_convert(TZ).dt.tz_localize(None).dt.to_period(freq)
    g = pd.DataFrame({"x": np.asarray(x), "m": m.to_numpy()}).groupby("m")["x"].agg(["sum", "size"]).to_numpy(float)
    i = np.random.default_rng(P["seed"]).integers(0, len(g), (P["boot_reps"], len(g)))
    v = g[i].sum(1)
    return [round(float(z), 4) for z in np.quantile(v[:, 0] / v[:, 1], [q, 1 - q])]


def stats(t):
    if not len(t):
        return {"n": 0}
    t = t.sort_values("exit_time", kind="stable")
    r = t["R"].to_numpy()
    eq = np.r_[0.0, r.cumsum()]
    y = t.groupby("year")["R"].sum().reindex(P["years"], fill_value=0.0)
    g = t.groupby("sym")["R"].agg(["size", "sum"])
    g5 = g[g["size"] >= P["stock_min_trades"]]
    L = -r[r <= 0].sum()
    return {"n": len(r), "per_week": len(r) / WEEKS, "win": float((r > 0).mean()), "exp": float(r.mean()), "pf": float(r[r > 0].sum() / L) if L > 0 else np.inf,
            "net": float(r.sum()), "max_dd": float((np.maximum.accumulate(eq) - eq).max()), "avg_win": float(r[r > 0].mean()) if (r > 0).any() else 0.0,
            "avg_loss": float(r[r <= 0].mean()) if (r <= 0).any() else 0.0, "gross": float(t["R_gross"].mean()), "cost": float(t["cost_R"].mean()),
            "years_positive": int((y > 0).sum()), "per_year": {int(k): round(float(v), 2) for k, v in y.items()},
            "stocks_positive_share": float((g5["sum"] > 0).mean()) if len(g5) else np.nan, "ex_top5": float(np.sort(r)[:-5].sum()) if len(r) > 5 else np.nan}


def book(T, rng):
    """One position per instrument, open risk <= 3R; same-minute ties in random order."""
    t = T.iloc[rng.permutation(len(T))].sort_values("entry_time", kind="stable")
    live, keep = [], []
    for r in t.to_dict("records"):
        now = r["entry_time"]
        live = [x for x in live if x["exit_time"] > now]
        if any(x["sym"] == r["sym"] for x in live) or sum(htc.open_risk_at(x, now) for x in live) + 1.0 > P["open_risk_cap_R"] + 1e-9:
            continue
        live.append(r)
        keep.append(r["id"])
    return T[T["id"].isin(keep)]


def portfolio(T):
    if not len(T):
        return {"n": 0}, T
    rng = np.random.default_rng(P["seed"])
    S = [stats(book(T, rng)) for _ in range(P["orderings"])]
    med = {k: float(np.nanmedian([s[k] for s in S])) for k in S[0] if k != "per_year"}
    med["per_year"] = {y: round(float(np.median([s["per_year"][y] for s in S])), 2) for y in P["years"]}
    med["exp_range"] = [round(float(z), 4) for z in np.quantile([s["exp"] for s in S], [0.05, 0.95])]
    return med, book(T, np.random.default_rng(P["seed"]))


def excess(tr, C, kind):
    c = C[C["ckind"] == kind]
    if not len(c):
        return {"matched": 0}, None
    g = c.groupby("id")[["R", "R_gross", "overnight_R", "intraday_R", "hold_sessions"]].mean().add_prefix("c_")
    g["n_ctl"] = c.groupby("id").size()
    m = tr.merge(g, left_on="id", right_index=True)
    x = m["R"] - m["c_R"]
    use = c.groupby(["csym", "cs"]).size()
    return {"matched": len(m), "unmatched": len(tr) - len(m), "controls": len(c), "median_per_trade": float(m["n_ctl"].median()), "max_reuse": int(use.max()),
            "trade_R": float(m["R"].mean()), "control_R": float(m["c_R"].mean()), "excess": float(x.mean()), "month_5_95": boot(x, m["entry_time"], "M"),
            "quarter_5_95": boot(x, m["entry_time"], "Q"), "gross_excess": float((m["R_gross"] - m["c_R_gross"]).mean()),
            "overnight_excess": float((m["overnight_R"] - m["c_overnight_R"]).mean()), "intraday_excess": float((m["intraday_R"] - m["c_intraday_R"]).mean()),
            "nights_trade_control": [float(m["hold_sessions"].mean()), float(m["c_hold_sessions"].mean())],
            "by_year": {int(y): round(float(v), 3) for y, v in x.groupby(m["year"]).mean().items()}}, x.set_axis(m["id"])


def decide(pf, rdy, drf, late_exp, n):
    f = P["final"]
    d = {"directional": rdy["excess"] >= P["directional_min_R"] and drf["excess"] > 0, "supported": rdy["month_5_95"][0] > 0,
         "exp": pf["exp"] >= f["exp"], "pf": pf["pf"] >= f["pf"], "win": pf["win"] >= f["win"], "dd_preferred": pf["max_dd"] <= f["max_dd"],
         "years": pf["years_positive"] >= f["years_positive"], "stocks": pf["stocks_positive_share"] >= f["stocks_positive_share"],
         "late_entry": late_exp > 0, "frequency": pf["per_week"] >= f["trades_per_week"]}
    d = {k: bool(v) for k, v in d.items()}
    core = all(d[k] for k in ("directional", "supported", "exp", "pf", "win", "years", "stocks", "late_entry"))
    if n < P["feasibility_min_long_setups"]:
        c = "INFEASIBLE"
    elif not d["directional"] or pf["exp"] <= 0:
        c = "UNSUCCESSFUL"
    elif core and d["frequency"]:
        c = "ACCEPTED FOR VALIDATION"
    elif core:
        c = "PROFITABLE, LOW FREQUENCY"
    else:
        c = "PROMISING" + ("" if d["supported"] else " (unproven)")
    return d, c


def describe(tr, x):
    """Pre-registered descriptives; they cannot change the class."""
    z = tr.assign(x=tr["id"].map(x) if x is not None else np.nan)
    f = lambda g: {"n": len(g), "R": round(float(g["R"].mean()), 3), "win": round(float((g["R"] > 0).mean()), 3), "excess": round(float(g["x"].mean()), 3)}  # noqa: E731
    out = {k: {str(v): f(g) for v, g in z.groupby(k)} for k in ("at_area", "higher_low", "leg_shrink", "ema_up", "obstacle", "t1_is_PH", "year")}
    out["attempt"] = {k: f(g) for k, g in z.groupby(np.where(z["attempt"] > 0, "later", "first"))}
    for k in ("ext_atr", "tl_lead", "risk_atr", "depth", "since_low", "vol", "ema_d20"):
        out[k + "_terciles"] = {str(i): f(g) for i, g in z.groupby(pd.qcut(z[k].rank(method="first"), 3, labels=False))}
    out["exit"] = {k: f(g) for k, g in z.groupby("exit_reason")}
    out["t1_rate"], out["hold_median"] = float(z["t1_hit"].mean()), float(z["hold_sessions"].median())
    out["overnight_R"], out["intraday_R"] = float(z["overnight_R"].mean()), float(z["intraday_R"].mean())
    out["mfe_mae_median"] = [float(z["mfe_R"].median()), float(z["mae_R"].median())]
    out["t1_leg_runner_leg"] = [float(z["t1_leg_R"].mean()), float(z["runner_leg_R"].mean())]
    out["T1_R_risk_atr_median"] = [float(z["T1_R"].median()), float(z["risk_atr"].median())]
    out["breakeven_T1_rate"] = float((1 / (1 + z["T1_R"])).mean())
    out["ambiguous"] = float(z["ambiguous_exit"].mean())
    return out


# ===================================================================== modes
def setups(syms, side, ex):
    ev, rd, st = collect(syms, side, ex)
    T = ev[(ev["kind"] == "recovery") & (ev["status"] == "ok")]
    return T, ev[(ev["kind"] == "bounce") & (ev["status"] == "")], rd, st


def freq(T):
    wk = pd.to_datetime(T["trig_end"], utc=True).dt.tz_convert(TZ).dt.tz_localize(None).dt.to_period("W")
    n = wk.value_counts()
    return {"setups": len(T), "per_week": round(len(T) / WEEKS, 3), "per_year": {int(k): int(v) for k, v in T.groupby("year").size().items()},
            "clusters_5_sessions": int(htc.clusters(T["es"].to_numpy()).max() + 1) if len(T) else 0, "weeks_with_a_setup_share": round(len(n) / WEEKS, 3),
            "busiest_week": int(n.max()) if len(n) else 0, "top_10_weeks_share": round(float(n.head(10).sum() / len(T)), 3) if len(T) else None,
            "stocks_with_a_setup": int(T["sym"].nunique())}


def nonoverlap(x):
    n, busy = 0, -1
    for e, q in zip(x["entry_time"], x["exit_time"]):
        if e >= busy:
            n, busy = n + 1, q
    return n


def count(ex):
    out = {}
    for name, syms, side in (("bull", STOCKS, "bull"), ("bear", STOCKS, "bear"), ("etf_bull", ETF, "bull")):
        T, bn, rd, st = setups(syms, side, ex)
        out[name] = {**freq(T), "funnel": st, "risk_atr_T1_R_medians": [round(float(T[k].median()), 2) for k in ("risk_atr", "T1_R")] if len(T) else None}
        if name != "etf_bull" and len(T):
            sd = T[FEAT].std().to_numpy(float)
            for k, src in (("ready", mkpool(rd)), ("bounce", mkpool(bn))):
                m = [len(match(t, src, sd)) for t in T.to_dict("records")]
                out[name][k + "_controls"] = {"unmatched": int(np.sum(np.array(m) == 0)), "median": float(np.median(m))}
        tr = T.reset_index(drop=True).assign(id=range(len(T)))
        X = pd.DataFrame([r for part in ex.map(sims, [(s, side, [(r["id"], "trade", int(r["j"]), r["atr"], (r["risk_atr"], r["T1_R"], r["T2_R"])) for r in g.to_dict("records")])
                                                      for s, g in tr.groupby("sym")]) for r in part])
        X = X[["id", "csym", "entry_time", "exit_time", "t1_time", "stops_hist", "fill", "risk"]].rename(columns={"csym": "sym"})   # no result column
        g = X.sort_values("entry_time").groupby("sym")
        out[name]["non_overlapping_setups"] = int(sum(nonoverlap(x) for _, x in g))
        out[name]["portfolio_trades_per_week"] = round(len(book(X, np.random.default_rng(0))) / WEEKS, 3)
    out["feasible"] = out["bull"]["setups"] >= P["feasibility_min_long_setups"]
    return out


def side_result(syms, side, ex, etf=False):
    T, bn, rd, st = setups(syms, side, ex)
    tr, C, meta = execute(T, side, ex, None if etf else bn, None if etf else rd)
    pf, _ = portfolio(tr)
    L = C[C["ckind"] == "late"].merge(tr[["id", "sym", "year"]], on="id")
    lp, _ = portfolio(L)
    res = {"frequency": freq(T), "funnel": st, "setup_book": {**stats(tr), "exp_5_95": boot(tr["R"], tr["entry_time"], "M")}, "portfolio": pf, "late_entry_portfolio": lp}
    xs = {}
    for k in ("ready", "bounce", "drift"):
        res[k + "_control"], xs[k] = excess(tr, C, k)
    E = C[C["ckind"] == "earn"].merge(tr[["id", "sym", "year", "R"]], on="id", suffixes=("", "_trade"))
    E = E[np.array([(erc.AV / f"AV_{s}.json").exists() and erc.load_events(s) is not None for s in E["sym"]], bool)]
    if len(E):
        res["earnings_sensitivity_27"] = {"n": len(E), "base": float(E["R_trade"].mean()), "flat_before_reports": float(E["R"].mean()), "changed": int((E["R"] != E["R_trade"]).sum())}
    if meta:
        z = pd.DataFrame([(*k, *v) for k, v in meta.items()], columns=["id", "kind", "sym", "j", "leg", "slot", *FEAT])
        sd = tr[FEAT].std()
        for k, g in z.groupby("kind"):                              # mean trade minus control: the caliper features in SD, the rest raw
            gap = tr.set_index("id")[["leg", "slot", *FEAT]] - g.groupby("id")[["leg", "slot", *FEAT]].mean()
            res[f"balance_{k}"] = {**{f: round(float(gap[f].mean()), 3) for f in ("leg", "slot")}, **{f: round(float(gap[f].mean() / sd[f]), 3) for f in FEAT}}
        res["checks"], res["class"] = decide(pf, res["ready_control"], res["drift_control"], lp.get("exp", -1), len(T))
        res["descriptive"] = describe(tr, xs["ready"])
        res["per_stock"] = {s: [len(g), round(float(g["R"].sum()), 2)] for s, g in tr.groupby("sym")}
    return res, tr, C


sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731
FROZEN = ["recovery/SR_SPEC.md", "recovery/sr_contract.json", "recovery/sr.py", "recovery/sr_eval.py", "recovery/test_sr.py", "htc/htc.py", "htc/htc_contract.json",
          "stocks/htcx.py", "stocks/universe.json", "data_expansion/bars.py", "data_expansion/discontinuities.json", "earnings/erc.py", "dev/replay_reserved_sessions_2016_2021.csv"]


def data_files():
    D = ASPS / "dev/data/cache"
    return sorted([p for p in (D / "stocks").rglob("*") if p.is_file()] + list((D / "dx").glob("*raw_30m*")))


def freeze():
    FREEZE.write_text("".join(f"{sha(ASPS / f)}  {f}\n" for f in FROZEN) + "".join(f"{sha(p)}  {p.relative_to(ASPS)}\n" for p in data_files()))


def check_freeze():
    want = dict(reversed(x.split("  ", 1)) for x in FREEZE.read_text().splitlines())
    have = {**{f: sha(ASPS / f) for f in FROZEN}, **{str(p.relative_to(ASPS)): sha(p) for p in data_files()}}
    dirty = subprocess.run(["git", "status", "--porcelain", "--", str(HERE)], capture_output=True, text=True, cwd=HERE).stdout.strip()
    if want != have or dirty:
        sys.exit("refused: freeze mismatch or uncommitted changes")


def verify(ex):
    """Prefix invariance on real data: rebuild with later sessions removed; events before the cut must not change."""
    bad = n = 0
    for a, b in ex.map(prefix, [(s, side) for s in STOCKS[::4] for side in ("bull", "bear")]):
        bad += a
        n += b
    print(json.dumps({"events_compared": n, "changed": bad}))


def prefix(a):
    sym, side = a
    I = inst(sym, side)
    cols = ["j", "s", "PH", "L", "Lj", "K", "Kj", "brk", "stop", "kind", "bounce", "d20", "attempt"]
    bad = n = 0
    full = sr.scan(I)[0]
    for cut in (300, 700, 1100, 1400):
        if cut >= int(I.b30["s"].max()):
            continue
        J = sr.prepare(cutoff(I, cut))
        x = sr.scan(J)[0]
        y = full[full["s"] <= cut].reset_index(drop=True)
        n += len(y)
        bad += int(len(x) != len(y) or (len(y) > 0 and not x[cols].equals(y[cols])))
        for r, q in zip(x.to_dict("records"), y.to_dict("records")):
            if r["kind"] == "recovery" and r["s"] < cut:
                p1, p2 = sr.plan(J, r), sr.plan(I, q)
                bad += int(p1["status"] != p2["status"] or p1.get("T1") != p2.get("T1") or sr.tags(J, r) != sr.tags(I, q))
    return bad, n


def cutoff(I, cut):
    d = I.d.copy()
    d.iloc[cut + 1:] = np.nan
    atr = I.atr.copy()
    atr[cut + 1:] = np.nan
    return sr.dataclasses.replace(I, b30=I.b30[I.b30["s"] <= cut].reset_index(drop=True), d=d, atr=atr, tf={k: v[v["s"] <= cut].reset_index(drop=True) for k, v in I.tf.items()})


def main(mode):
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        if mode == "verify":
            return verify(ex)
        if mode == "freeze":
            return freeze()
        if mode == "count":
            c = count(ex)
            (OUT / "counts.json").write_text(json.dumps(c, indent=1))
            return print(json.dumps(c, indent=1))
        if mode != "evaluate":
            sys.exit("mode?")
        check_freeze()
        rec = OUT / "execution_record.jsonl"
        if rec.exists():
            sys.exit("refused: the single run has already started")
        if not json.loads((OUT / "counts.json").read_text())["feasible"]:
            sys.exit("refused: infeasible")
        head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=HERE).stdout.strip()
        rec.write_text(json.dumps({"event": "started", "utc": dt.datetime.now(dt.timezone.utc).isoformat(), "head": head}) + "\n")
        out = {"head": head}
        for name, syms, side in (("bull", STOCKS, "bull"), ("bear", STOCKS, "bear"), ("etf_bull", ETF, "bull")):
            out[name], tr, C = side_result(syms, side, ex, etf=name == "etf_bull")
            (OUT / "results.json").write_text(json.dumps(out, indent=1, default=float))
            tr.drop(columns=["stops_hist"]).to_csv(OUT / f"trades_{name}.csv.gz", index=False)
            C.drop(columns=["stops_hist"]).to_csv(OUT / f"controls_{name}.csv.gz", index=False)
        with rec.open("a") as f:
            f.write(json.dumps({"event": "completed", "utc": dt.datetime.now(dt.timezone.utc).isoformat(), "bull": out["bull"]["class"], "bear": out["bear"]["class"]}) + "\n")
        print(json.dumps({k: v for k, v in out.items()}, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1])
