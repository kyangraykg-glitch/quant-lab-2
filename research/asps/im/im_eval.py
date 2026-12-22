"""IM runner (IM_SPEC.md). Run from research/asps/source with the consolidated PYTHONPATH plus ../pmr:../im.
  python im_eval.py count       G0 counts only
  python im_eval.py evaluate    single run"""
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
import im  # noqa: E402

OUT = HERE / "evidence"
SYMS = ("SPY", "QQQ")
STAGES = {"stage1": (2016, 2021, "2016-01", "2021-12", 4, "2021-01"),
          "stage2": (2022, 2026, "2022-01", "2026-12", 3, "2025-12")}


def r(x, k=4):
    return None if x is None or not np.isfinite(x) else round(float(x), k)


def state_of(I):
    import pmr3
    return pmr3.structure_state(I)


def build(stage):
    import htc
    parts = []
    for s in SYMS:
        if stage == "stage1":
            I = htc.load(s)
            dv = {I.sess.index[k]: v for k, v in I.divs.items()}
            parts.append(im.sessions(I, dv, state_of(I)))
        else:
            import periods as PD
            import pmr2
            J = pmr2.stage2_inst(s)
            dv = {J.sess.index[k]: v for k, v in J.divs.items()}
            Ir, _ = PD.htc_inst(s, "reference")
            In, _ = PD.htc_inst(s, "recent")
            a = im.sessions(Ir, dv, state_of(Ir))
            b = im.sessions(In, dv, state_of(In))
            parts += [a[a["date"] <= "2024-12-31"], b[b["date"] >= "2025-01-01"]]
    T = pd.concat(parts, ignore_index=True)
    y0, y1 = STAGES[stage][:2]
    T = T[(T["year"] >= y0) & (T["year"] <= y1) & (T["date"] <= "2026-12-18")].reset_index(drop=True)
    return T


def counts(T, stage):
    Q = T[T["qualifies"]]
    c = Q.groupby(["sym", "year"]).size()
    y0, y1 = STAGES[stage][:2]
    res = {s: {int(y): int(c.get((s, y), 0)) for y in range(y0, y1 + 1)} for s in SYMS}
    g0 = all(v >= 150 for s in SYMS for v in res[s].values())
    return res, bool(g0)


def premise(Q, stage):
    y0, y1, first, last, min_years, _ = STAGES[stage]
    q05, q95 = im.month_boot(Q["n"], Q["date"], first, last)
    by_year = {int(y): r(g["n"].mean() * 1e4, 3) for y, g in Q.groupby("year")}
    by_inst = {s: r(g["n"].mean() * 1e4, 3) for s, g in Q.groupby("sym")}
    s = {"n_sessions": int(len(Q)), "mean_g_bp": r(Q["g"].mean() * 1e4, 3), "mean_cost_bp": r(Q["c"].mean() * 1e4, 3),
         "mean_net_bp": r(Q["n"].mean() * 1e4, 3), "net_q05_bp": r(q05 * 1e4, 3), "net_q95_bp": r(q95 * 1e4, 3),
         "share_net_positive": r((Q["n"] > 0).mean()), "mean_g_minus_long_drift_bp": r((Q["g"] - Q["r_last"]).mean() * 1e4, 3),
         "long_drift_last_half_hour_bp": r(Q["r_last"].mean() * 1e4, 3), "mean_abs_last_half_hour_bp": r(Q["r_last"].abs().mean() * 1e4, 3),
         "net_bp_by_year": by_year, "net_bp_by_instrument": by_inst,
         "long": {"n": int((Q["d"] > 0).sum()), "net_bp": r(Q.loc[Q["d"] > 0, "n"].mean() * 1e4, 3)},
         "short": {"n": int((Q["d"] < 0).sum()), "net_bp": r(Q.loc[Q["d"] < 0, "n"].mean() * 1e4, 3)},
         "mfe_bp_q50_q90": [r(np.quantile(Q["mfe"], .5) * 1e4, 2), r(np.quantile(Q["mfe"], .9) * 1e4, 2)],
         "mae_bp_q50_q90": [r(np.quantile(Q["mae"], .5) * 1e4, 2), r(np.quantile(Q["mae"], .9) * 1e4, 2)]}
    Q = Q.copy()
    Q["t_r1"] = Q.groupby(["sym", "year"])["r1"].transform(lambda x: pd.qcut(x.abs().rank(method="first"), 3, labels=False))
    Q["t_atr"] = Q.groupby(["sym", "year"])["atr"].transform(lambda x: pd.qcut(x.rank(method="first"), 3, labels=False))
    s["descriptive"] = {"abs_r1_tercile_net_bp": {int(k): r(g["n"].mean() * 1e4, 3) for k, g in Q.groupby("t_r1")},
                        "atr_tercile_net_bp": {int(k): r(g["n"].mean() * 1e4, 3) for k, g in Q.groupby("t_atr")},
                        "state_net_bp": {k: r(g["n"].mean() * 1e4, 3) for k, g in Q.groupby("state")},
                        "bar11_same_sign_as_r1_share": r((np.sign(Q["r11"]) == Q["d"]).mean())}
    yrs = [v for v in by_year.values() if v is not None]
    gate = {"G1": bool(s["mean_g_bp"] >= 2 * s["mean_cost_bp"] and q05 > 0),
            "G2": bool(sum(v > 0 for v in yrs) >= min_years and all(v is not None and v > 0 for v in by_inst.values())),
            "G3": bool(s["share_net_positive"] >= 0.50),
            "G4": bool(s["mean_g_minus_long_drift_bp"] > 0)}
    return s, gate


def account_block(Q, stage):
    first, last_start = STAGES[stage][2], STAGES[stage][5]
    wins = list(pd.period_range(first, last_start, freq="M"))
    Wsch = [im.account(Q, w) for w in wins]
    Wk = [im.account(Q, w, capital=10_000.0) for w in wins]
    sch, k10 = im.summarize(Wsch), im.summarize(Wk, capital=10_000.0)
    mean_w = np.mean(np.concatenate([w["week_pnl"] for w in Wk])) / 10_000.0
    med_w = np.median(np.concatenate([w["week_pnl"] for w in Wk])) / 10_000.0
    mean_m = np.mean(np.concatenate([w["month_pnl"] for w in Wk])) / 10_000.0
    dd_unit = max(w["max_dd"] for w in Wk) / 10_000.0
    req = {}
    for label, m in (("mean_week", mean_w), ("median_week", med_w), ("mean_month", mean_m / 4)):
        if m > 0:
            mult = 0.6 / m
            req[label] = {"notional_per_1_designated": r(mult, 2),
                          "by_month_capital": {str(c): r(c * mult, 0) for c in sorted(set(im.CAPITAL))},
                          "implied_worst_dd_as_pct_of_notional": r(dd_unit * 100, 3),
                          "implied_worst_dd_usd_at_month9": r(40000 * mult * dd_unit, 0)}
        else:
            req[label] = "not attainable: non-positive mean or median net per week"
    return {"schedule": sch, "constant_10k": k10,
            "weekly_net_return_on_notional_mean_median_pct": [r(mean_w * 100, 4), r(med_w * 100, 4)],
            "capital_required_for_goals": req,
            "unrestricted_setup_total_pct_unit_notional": r(Q["n"].sum() * 100, 3)}


def git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True)


def integrity():
    chk = {}
    for line in (HERE / "im_freeze.sha256").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            h, p = line.split()
            chk[p] = hashlib.sha256((ASPS / p).read_bytes()).hexdigest() == h
    chk["committed_unmodified"] = git("status", "--porcelain", "--", ".").stdout.strip() == ""
    return chk


def run_stage(stage):
    T = build(stage)
    c, g0 = counts(T, stage)
    out = {"counts": c, "G0_pass": g0}
    if not g0:
        out["verdict"] = "INFEASIBLE"
        return out, T
    Q = T[T["qualifies"]].reset_index(drop=True)
    s, g = premise(Q, stage)
    out.update(premise=s, gate=g, setup_metrics=im.metrics(Q.sort_values("entry_ns")["n"], Q["date"]),
               setup_by_direction={"long": im.metrics(Q.loc[Q["d"] > 0].sort_values("entry_ns")["n"]),
                                   "short": im.metrics(Q.loc[Q["d"] < 0].sort_values("entry_ns")["n"])})
    ok = all(g.values())
    out["verdict"] = ("SUPPORTED" if ok else "NOT SUPPORTED") if stage == "stage1" else ("CONFIRMED" if ok else "NOT CONFIRMED")
    if ok:
        out["account"] = account_block(Q, stage)
    Q.to_csv(OUT / f"sessions_{stage}.csv.gz", index=False)
    return out, T


def main(mode):
    OUT.mkdir(exist_ok=True)
    if mode == "count":
        res = {}
        for st in ("stage1",):
            T = build(st)
            res[st] = dict(zip(("counts", "G0_pass"), counts(T, st)))
        (OUT / "counts.json").write_text(json.dumps(res, indent=1))
        print(json.dumps(res))
        return
    if (OUT / "results.json").exists():
        sys.exit("refused: IM already run")
    head, chk = git("rev-parse", "HEAD").stdout.strip(), integrity()
    if not all(chk.values()):
        sys.exit("integrity failed: " + json.dumps(chk))
    start = dt.datetime.now(dt.timezone.utc).isoformat()
    out = {"head": head, "integrity": chk}
    out["stage1"], _ = run_stage("stage1")
    if out["stage1"]["verdict"] == "SUPPORTED":
        out["stage2"], _ = run_stage("stage2")
    else:
        out["stage2"] = {"verdict": "NOT RUN (stage 1 not SUPPORTED)"}
    (OUT / "results.json").write_text(json.dumps(out, indent=1, default=str))
    (OUT / "execution_record.jsonl").open("a").write(json.dumps({"start_utc": start, "head": head, "result": "completed",
                                                                  "stage1": out["stage1"]["verdict"], "stage2": out["stage2"]["verdict"]}) + "\n")
    print(json.dumps({"stage1": out["stage1"]["verdict"], "gate1": out["stage1"].get("gate"),
                      "stage2": out["stage2"]["verdict"], "gate2": out["stage2"].get("gate")}))


if __name__ == "__main__":
    main(sys.argv[1])
