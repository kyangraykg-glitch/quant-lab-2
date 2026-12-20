"""Candidate B runner (PMR2_SPEC.md).
  python pmr2_eval.py count stage1     outcome-blind episode counts
  python pmr2_eval.py evaluate         single run: stage 1, then stage 2 only if stage 1 is SUPPORTED
Run from research/asps/source with the consolidated PYTHONPATH plus ../pmr."""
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
import pmr  # noqa: E402
import pmr2  # noqa: E402

OUT = HERE / "evidence2"
SYMS = ("SPY", "QQQ")
STAGES = {"stage1": (range(2016, 2022), "2016-01", "2021-12", 4), "stage2": (range(2022, 2027), "2022-01", "2026-12", 3)}
STRESS = {"2018Q4": ("2018-10-01", "2018-12-24"), "2020_crash": ("2020-02-19", "2020-03-23"),
          "2022_bear": ("2022-01-03", "2022-10-12"), "2025_spring": ("2025-02-19", "2025-04-21")}


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def build(stage):
    import htc
    import htc_eval as HE
    Ts, Is = [], {}
    for s in SYMS:
        I = htc.load(s) if stage == "stage1" else pmr2.stage2_inst(s)
        T = pmr.table(I, HE.d1_simple(I, None))
        Ts.append(T)
        Is[s] = I
    T = pd.concat(Ts, ignore_index=True)
    yrs = STAGES[stage][0]
    T["in_stage"] = T["year"].isin(list(yrs))
    if stage == "stage2":
        T.loc[T["date"] > "2026-12-18", "in_stage"] = False
    return T, Is


def counts(T, stage):
    ev = pmr2.events(T) & T["in_stage"].to_numpy()
    c = T[ev].groupby(["sym", "year"]).size()
    yrs = list(STAGES[stage][0])
    res = {s: {int(y): int(c.get((s, y), 0)) for y in yrs} for s in SYMS}
    g0 = all(np.mean(list(res[s].values())) >= 15 and (stage == "stage2" or min(res[s].values()) >= 8) for s in SYMS)
    return res, bool(g0)


def boot_diff(E, col, first, last, reps=5000, seed=0):
    months = pd.period_range(first, last, freq="M")
    em = pd.DatetimeIndex(E["date"]).to_period("M")
    v, g = E[col].to_numpy(), E["ctx"].to_numpy()
    S = np.array([[v[(em == m) & g].sum(), ((em == m) & g).sum(), v[(em == m) & ~g].sum(), ((em == m) & ~g).sum()] for m in months])
    idx = np.random.default_rng(seed).integers(0, len(months), size=(reps, len(months)))
    a = S[idx].sum(1)
    d = a[:, 0] / np.maximum(a[:, 1], 1) - a[:, 2] / np.maximum(a[:, 3], 1)
    return float(np.quantile(d, .05)), float(np.quantile(d, .95))


def summary(E, first, last, H=pmr.PRIMARY_H):
    net = E[f"fwd{H}"] - E["cost"]
    q05, q95 = pmr.month_boot(E, f"xs{H}", first=first, last=last)
    o = {"n": int(len(E)), "mean_fwd": r4(E[f"fwd{H}"].mean()), "mean_cost": r4(E["cost"].mean()),
         "mean_excess_control": r4(E[f"xs{H}"].mean()), "excess_q05": r4(q05), "excess_q95": r4(q95),
         "mean_excess_drift": r4(E[f"xd{H}"].mean()), "share_net_positive": r4((net > 0).mean()),
         "excess_by_year": {int(y): r4(g[f"xs{H}"].mean()) for y, g in E.groupby("year")},
         "n_by_year": {int(y): int(len(g)) for y, g in E.groupby("year")},
         "excess_by_instrument": {s: r4(g[f"xs{H}"].mean()) for s, g in E.groupby("sym")},
         "overnight_mean": r4(E[f"on{H}"].mean()), "intraday_mean": r4(E[f"in{H}"].mean()),
         "next_open_mean_fwd": r4(E[f"nextopen{H}"].mean()),
         "next_open_share_net_positive": r4(((E[f"nextopen{H}"] - E["cost"]) > 0).mean())}
    o["horizons"] = {h: {"mean_fwd": r4(E[f"fwd{h}"].mean()), "mean_excess_control": r4(E[f"xs{h}"].mean()),
                         "excess_q05": r4(pmr.month_boot(E, f"xs{h}", first=first, last=last)[0]),
                         "share_net_positive": r4(((E[f"fwd{h}"] - E["cost"]) > 0).mean())} for h in pmr.HORIZONS}
    o["mae_quartiles"] = [r4(x) for x in np.nanquantile(E["mae"], [.25, .5, .75, .9])]
    o["mfe3_quartiles"] = [r4(x) for x in np.nanquantile(E["mfe3"], [.25, .5, .75, .9])]
    o["fwd3_quantiles_10_25_50_75_90"] = [r4(x) for x in np.nanquantile(E["fwd3"], [.1, .25, .5, .75, .9])]
    ctx = {}
    for name, g in (("context_true", E[E["ctx"]]), ("context_false", E[~E["ctx"]])):
        ctx[name] = {"n": int(len(g)), "mean_excess": r4(g[f"xs{H}"].mean()),
                     "excess_q05": r4(pmr.month_boot(g, f"xs{H}", first=first, last=last)[0]) if len(g) else None,
                     "share_net_positive": r4(((g[f"fwd{H}"] - g["cost"]) > 0).mean()) if len(g) else None}
    lo, hi = boot_diff(E, f"xs{H}", first, last)
    ctx["difference_true_minus_false"] = {"mean": r4(ctx["context_true"]["mean_excess"] - ctx["context_false"]["mean_excess"]),
                                          "q05": r4(lo), "q95": r4(hi)}
    o["context_diagnostic"] = ctx
    o["stress"] = {k: {"n": int(len(g)), "mean_fwd3": r4(g["fwd3"].mean()) if len(g) else None,
                       "mean_mae": r4(g["mae"].mean()) if len(g) else None}
                   for k, (a, b) in STRESS.items() for g in [E[(E["date"] >= a) & (E["date"] <= b)]]}
    return o


def gate(s, min_years):
    yrs = [v for v in s["excess_by_year"].values() if v is not None]
    return {"G1": bool(s["mean_excess_control"] >= 2 * s["mean_cost"] and s["excess_q05"] > 0),
            "G2": bool(sum(v > 0 for v in yrs) >= min_years and all(v is not None and v > 0 for v in s["excess_by_instrument"].values())),
            "G3": bool(s["share_net_positive"] >= 0.60)}


def git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True)


def integrity():
    chk = {}
    for line in (HERE / "pmr2_freeze.sha256").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            h, p = line.split()
            chk[p] = hashlib.sha256((ASPS / p).read_bytes()).hexdigest() == h
    chk["committed_unmodified"] = git("status", "--porcelain", "--", ".", "../account", "../data_expansion").stdout.strip() == ""
    return chk


def run_stage(stage, out):
    T, Is = build(stage)
    c, g0 = counts(T, stage)
    rec = {"counts": c, "G0_pass": g0}
    if not g0:
        rec["verdict"] = "INFEASIBLE"
        return rec, None
    E, nctl = pmr2.with_excess(T)
    E = E[E["in_stage"]].copy()
    first, last = STAGES[stage][1], STAGES[stage][2]
    s = summary(E, first, last)
    s["n_controls"] = nctl
    g = gate(s, STAGES[stage][3])
    rec.update(summary=s, gate=g)
    ok = all(g.values())
    rec["verdict"] = ("SUPPORTED" if ok else "NOT SUPPORTED") if stage == "stage1" else ("CONFIRMED" if ok else "NOT CONFIRMED")
    E.to_csv(OUT / f"events_{stage}.csv.gz", index=False)
    tr = pd.concat([pmr2.trades(T, Is[sy], E) for sy in SYMS], ignore_index=True)
    tr["stage"] = stage
    return rec, tr


def main(mode, stage=None):
    OUT.mkdir(exist_ok=True)
    if mode == "count":
        T, _ = build(stage)
        c, g0 = counts(T, stage)
        (OUT / f"counts_{stage}.json").write_text(json.dumps({"counts": c, "G0_pass": g0}, indent=1))
        print(json.dumps({"G0_pass": g0, "counts": c}))
        return
    if (OUT / "results.json").exists():
        sys.exit("refused: Candidate B evaluation already run")
    head = git("rev-parse", "HEAD").stdout.strip()
    chk = integrity()
    log = OUT / "execution_record.jsonl"
    start = dt.datetime.now(dt.timezone.utc).isoformat()
    if not all(chk.values()):
        log.open("a").write(json.dumps({"start_utc": start, "head": head, "integrity": chk, "result": "refused"}) + "\n")
        sys.exit("integrity failed: " + json.dumps(chk))
    log.open("a").write(json.dumps({"start_utc": start, "head": head, "result": "started"}) + "\n")
    out = {"head": head, "integrity": chk}
    r1, t1 = run_stage("stage1", OUT)
    out["stage1"] = r1
    trades = [t1] if t1 is not None else []
    if r1["verdict"] == "SUPPORTED":
        r2, t2 = run_stage("stage2", OUT)
        out["stage2"] = r2
        if t2 is not None:
            trades.append(t2)
    else:
        out["stage2"] = {"verdict": "NOT RUN (stage 1 not SUPPORTED)"}
    if trades:
        pd.concat(trades, ignore_index=True).to_csv(OUT / "trades_B.csv", index=False)
    (OUT / "results.json").write_text(json.dumps(out, indent=1, default=str))
    log.open("a").write(json.dumps({"start_utc": start, "head": head, "end_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                                    "result": "completed", "stage1": r1["verdict"], "stage2": out["stage2"]["verdict"]}) + "\n")
    print(json.dumps({"stage1": r1["verdict"], "stage1_gate": r1.get("gate"), "stage2": out["stage2"]["verdict"],
                      "stage2_gate": out["stage2"].get("gate")}))


if __name__ == "__main__":
    main(*sys.argv[1:])
