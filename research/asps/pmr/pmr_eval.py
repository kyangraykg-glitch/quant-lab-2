"""P-MR event study runner (PMR_PREMISE_SPEC.md).
  python pmr_eval.py feasibility     outcome-blind episode counts (G0)
  python pmr_eval.py evaluate        the single evaluation; refuses a second run, changed checksums or uncommitted files
Run from research/asps/pmr with PYTHONPATH=../htc:../data_expansion."""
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

OUT = HERE / "evidence"
SYMS = ("SPY", "QQQ")
YEARS = list(range(2016, 2022))
STRESS = {"2018Q4": ("2018-10-01", "2018-12-24"), "2020_crash": ("2020-02-19", "2020-03-23")}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True)


def tables():
    import htc
    import htc_eval as E
    out = {}
    for s in SYMS:
        I = htc.load(s)
        out[s] = pmr.table(I, E.d1_simple(I, None))
    T = pd.concat(out.values(), ignore_index=True)
    if T["date"].min().year != 2016 or T["date"].max().year != 2021:
        raise ValueError("development data only (2016-2021)")
    return T


def counts(T):
    res = {}
    for name in pmr.DEFS:
        ev = pmr.events(T, name) & T["complete"].to_numpy()
        c = T[ev].groupby(["sym", "year"]).size()
        res[name] = {s: {int(y): int(c.get((s, y), 0)) for y in YEARS} for s in SYMS}
    p1 = res["P1"]
    g0 = all(np.mean(list(p1[s].values())) >= 15 and min(p1[s].values()) >= 8 for s in SYMS)
    return res, g0


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def summary(E, H=pmr.PRIMARY_H):
    if len(E) == 0:
        return {"n": 0}
    net = E[f"fwd{H}"] - E["cost"]
    q05, q95 = pmr.month_boot(E, f"xs{H}")
    o = {"n": int(len(E)), "mean_fwd": r4(E[f"fwd{H}"].mean()), "mean_cost": r4(E["cost"].mean()),
         "mean_excess_control": r4(E[f"xs{H}"].mean()), "excess_q05": r4(q05), "excess_q95": r4(q95),
         "mean_excess_drift": r4(E[f"xd{H}"].mean()), "share_net_positive": r4((net > 0).mean()),
         "share_fwd_positive": r4((E[f"fwd{H}"] > 0).mean()),
         "excess_by_year": {int(y): r4(g[f"xs{H}"].mean()) for y, g in E.groupby("year")},
         "n_by_year": {int(y): int(len(g)) for y, g in E.groupby("year")},
         "excess_by_instrument": {s: r4(g[f"xs{H}"].mean()) for s, g in E.groupby("sym")},
         "share_net_positive_by_instrument": {s: r4(((g[f"fwd{H}"] - g["cost"]) > 0).mean()) for s, g in E.groupby("sym")},
         "overnight_mean": r4(E[f"on{H}"].mean()), "intraday_mean": r4(E[f"in{H}"].mean()),
         "next_open_mean_fwd": r4(E[f"nextopen{H}"].mean())}
    o["horizons"] = {h: {"mean_fwd": r4(E[f"fwd{h}"].mean()), "mean_excess_control": r4(E[f"xs{h}"].mean()),
                         "share_net_positive": r4(((E[f"fwd{h}"] - E["cost"]) > 0).mean()),
                         "excess_q05": r4(pmr.month_boot(E, f"xs{h}")[0])} for h in pmr.HORIZONS}
    o["mae_quartiles"] = [r4(x) for x in np.nanquantile(E["mae"], [.25, .5, .75, .9])]
    o["mfe3_quartiles"] = [r4(x) for x in np.nanquantile(E["mfe3"], [.25, .5, .75, .9])]
    o["fwd3_quartiles"] = [r4(x) for x in np.nanquantile(E["fwd3"], [.1, .25, .5, .75, .9])]
    o["stress"] = {}
    for k, (a, b) in STRESS.items():
        g = E[(E["date"] >= a) & (E["date"] <= b)]
        o["stress"][k] = {"n": int(len(g)), "mean_fwd3": r4(g["fwd3"].mean()) if len(g) else None,
                          "mean_mae": r4(g["mae"].mean()) if len(g) else None}
    return o


def gate(s):
    yrs = [v for v in s["excess_by_year"].values() if v is not None]
    g1 = s["mean_excess_control"] >= 2 * s["mean_cost"] and s["excess_q05"] > 0
    g2 = sum(v > 0 for v in yrs) >= 4 and all(v is not None and v > 0 for v in s["excess_by_instrument"].values())
    g3 = s["share_net_positive"] >= 0.60
    return {"G1": bool(g1), "G2": bool(g2), "G3": bool(g3)}


def integrity():
    chk = {}
    for line in (HERE / "pmr_freeze.sha256").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            h, p = line.split()
            chk[p] = sha(ASPS / p) == h
    chk["committed_unmodified"] = git("status", "--porcelain", "--", ".").stdout.strip() == ""
    return chk


def main(mode):
    OUT.mkdir(exist_ok=True)
    if mode == "feasibility":
        T = tables()
        res, g0 = counts(T)
        (OUT / "feasibility.json").write_text(json.dumps({"counts_complete_episodes": res, "G0_pass": g0}, indent=1))
        print(json.dumps({"G0_pass": g0, "P1": res["P1"]}, indent=1))
        return
    if mode != "evaluate":
        sys.exit("mode: feasibility | evaluate")
    if (OUT / "results.json").exists():
        sys.exit("refused: P-MR evaluation already run (single run)")
    rec = {"start_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "head": git("rev-parse", "HEAD").stdout.strip()}
    chk = integrity()
    log = OUT / "execution_record.jsonl"
    if not all(chk.values()):
        log.open("a").write(json.dumps({**rec, "integrity": chk, "result": "refused"}) + "\n")
        sys.exit("integrity failed: " + json.dumps(chk))
    log.open("a").write(json.dumps({**rec, "result": "started"}) + "\n")
    T = tables()
    res, g0 = counts(T)
    out = {"head": rec["head"], "integrity": chk, "G0_pass": g0, "counts": res, "definitions": {}}
    if g0:
        for name in pmr.DEFS:
            E, nctl = pmr.with_excess(T, name)
            s = summary(E)
            s["n_controls"] = nctl
            out["definitions"][name] = {"summary": s, "gate": gate(s)}
            E.to_csv(OUT / f"events_{name}.csv.gz", index=False)
        g = out["definitions"]["P1"]["gate"]
        out["verdict"] = "SUPPORTED" if all(g.values()) else "NOT SUPPORTED"
    else:
        out["verdict"] = "INFEASIBLE"
    (OUT / "results.json").write_text(json.dumps(out, indent=1, default=str))
    log.open("a").write(json.dumps({**rec, "end_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                                    "result": "completed", "verdict": out["verdict"]}) + "\n")
    print(json.dumps({"verdict": out["verdict"], "P1_gate": out["definitions"].get("P1", {}).get("gate")}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
