"""P-MR3 runner (PMR3_SPEC.md). Run from research/asps/source with the consolidated PYTHONPATH plus ../pmr.
  python pmr3_eval.py count       outcome-blind NB event counts 2022-2026
  python pmr3_eval.py evaluate    single run"""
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
import pmr3  # noqa: E402

OUT = HERE / "evidence3"
SYMS = ("SPY", "QQQ")
CONF = (2022, 2026, "2022-01", "2026-12")
DEV = (2016, 2021, "2016-01", "2021-12")
STRESS = {"2022_bear": ("2022-01-03", "2022-10-12"), "2025_spring": ("2025-02-19", "2025-04-21")}


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def build(period):
    import htc
    import htc_eval as HE
    Ts = []
    for s in SYMS:
        I = htc.load(s) if period is DEV else pmr2.stage2_inst(s)
        T = pmr.table(I, HE.d1_simple(I, None))
        T["state"] = pmr3.structure_state(I)
        assert ((T["state"] == "bullish").to_numpy() == T["ctx"].to_numpy()).all()
        T = pmr3.add_next_session(T, I)
        T["cost_pct"] = pmr.COST / T["close"]
        Ts.append(T)
    T = pd.concat(Ts, ignore_index=True)
    keep = (T["year"] >= period[0]) & (T["year"] <= period[1]) & (T["date"] <= "2026-12-18")
    return T, keep.to_numpy()


def nb_counts(T, keep):
    ev = pmr2.events(T) & ~T["ctx"].to_numpy() & keep
    c = T[ev].groupby(["sym", "year"]).size()
    res = {s: {int(y): int(c.get((s, y), 0)) for y in range(CONF[0], CONF[1] + 1)} for s in SYMS}
    n = int(ev.sum())
    g0 = n >= 60 and all(np.mean(list(res[s].values())) >= 8 for s in SYMS)
    return res, n, bool(g0)


def describe(E, period, col="xm"):
    first, last = period[2], period[3]
    o = {"n": int(len(E))}
    if not len(E):
        return o
    for H in (1, 3):
        net = E[f"fwd{H}"] - E["cost"]
        q05, q95 = pmr.month_boot(E, f"{col}{H}", first=first, last=last)
        o[f"h{H}"] = {"mean_fwd": r4(E[f"fwd{H}"].mean()), "mean_excess": r4(E[f"{col}{H}"].mean()),
                      "excess_q05": r4(q05), "excess_q95": r4(q95), "share_net_positive": r4((net > 0).mean()),
                      "overnight_mean": r4(E[f"on{H}"].mean()), "intraday_mean": r4(E[f"in{H}"].mean()),
                      "next_open_mean_fwd": r4(E[f"nextopen{H}"].mean()),
                      "next_open_share_net_positive": r4(((E[f"nextopen{H}"] - E["cost"]) > 0).mean())}
    o["mean_cost_atr"] = r4(E["cost"].mean())
    o["mean_cost_pct"] = r4(E["cost_pct"].mean())
    o["excess_h2_h5"] = [r4(E[f"{col}2"].mean()), r4(E[f"{col}5"].mean())]
    o["mae_q25_50_75_90"] = [r4(x) for x in np.nanquantile(E["mae"], [.25, .5, .75, .9])]
    o["mfe3_q25_50_75_90"] = [r4(x) for x in np.nanquantile(E["mfe3"], [.25, .5, .75, .9])]
    o["mfe1_q25_50_75_90"] = [r4(x) for x in np.nanquantile(E["mfe1"], [.25, .5, .75, .9])]
    o["mae1_q25_50_75_90"] = [r4(x) for x in np.nanquantile(E["mae1"], [.25, .5, .75, .9])]
    o["fwd3_q10_25_50_75_90"] = [r4(x) for x in np.nanquantile(E["fwd3"], [.1, .25, .5, .75, .9])]
    o["by_year"] = {int(y): {"n": int(len(g)), "excess3": r4(g[f"{col}3"].mean())} for y, g in E.groupby("year")}
    o["by_instrument"] = {s: {"n": int(len(g)), "excess3": r4(g[f"{col}3"].mean())} for s, g in E.groupby("sym")}
    o["by_state"] = {s: {"n": int(len(g)), "excess3": r4(g[f"{col}3"].mean()), "excess1": r4(g[f"{col}1"].mean()),
                         "share_net_positive3": r4(((g["fwd3"] - g["cost"]) > 0).mean())} for s, g in E.groupby("state")}
    o["stress"] = {k: {"n": int(len(g)), "mean_fwd3": r4(g["fwd3"].mean()) if len(g) else None,
                       "mean_mae": r4(g["mae"].mean()) if len(g) else None}
                   for k, (a, b) in STRESS.items() for g in [E[(E["date"] >= a) & (E["date"] <= b)]]}
    yrs = period[1] - period[0] + 1
    o["events_per_year_per_instrument"] = r4(len(E) / yrs / 2)
    o["events_per_week_pooled"] = r4(len(E) / (yrs * 52))
    return o


def gate(s):
    h = s["h3"]
    yrs = [v["excess3"] for v in s["by_year"].values() if v["excess3"] is not None]
    return {"G1": bool(h["mean_excess"] >= 2 * s["mean_cost_atr"] and h["excess_q05"] > 0),
            "G2": bool(sum(v > 0 for v in yrs) >= 3 and all(v["excess3"] > 0 for v in s["by_instrument"].values())),
            "G3": bool(h["share_net_positive"] >= 0.60)}


def git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True)


def integrity():
    chk = {}
    for line in (HERE / "pmr3_freeze.sha256").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            h, p = line.split()
            chk[p] = hashlib.sha256((ASPS / p).read_bytes()).hexdigest() == h
    chk["committed_unmodified"] = git("status", "--porcelain", "--", ".").stdout.strip() == ""
    return chk


def main(mode):
    OUT.mkdir(exist_ok=True)
    if mode == "count":
        T, keep = build(CONF)
        c, n, g0 = nb_counts(T, keep)
        st = T[pmr2.events(T) & keep].groupby("state").size().to_dict()
        (OUT / "counts.json").write_text(json.dumps({"nb_counts": c, "n": n, "G0_pass": g0, "p1_events_by_state": st}, indent=1))
        print(json.dumps({"n": n, "G0_pass": g0, "nb_counts": c, "p1_events_by_state": st}))
        return
    if (OUT / "results.json").exists():
        sys.exit("refused: P-MR3 already run")
    head, chk = git("rev-parse", "HEAD").stdout.strip(), integrity()
    if not all(chk.values()):
        sys.exit("integrity failed: " + json.dumps(chk))
    start = dt.datetime.now(dt.timezone.utc).isoformat()
    T, keep = build(CONF)
    c, n, g0 = nb_counts(T, keep)
    out = {"head": head, "integrity": chk, "G0": {"counts": c, "n": n, "pass": g0}}
    NB, BU, nctl = pmr3.frames(T)
    NB, BU = NB[keep[NB.index]], BU[keep[BU.index]]
    if g0:
        s = describe(NB, CONF)
        s["n_matched_controls"] = nctl
        g = gate(s)
        out.update(confirmation=s, gate=g, verdict="CONFIRMED" if all(g.values()) else "CLOSED")
    else:
        out["verdict"] = "INFEASIBLE"
    lo, hi = pmr3.boot_diff(NB, BU, "xs3", CONF[2], CONF[3])
    dm = NB["xs3"].mean() - BU["xs3"].mean()
    out["D"] = {"nb_secondary_excess3": r4(NB["xs3"].mean()), "bullish_secondary_excess3": r4(BU["xs3"].mean()),
                "n_nb": int(len(NB)), "n_bullish": int(len(BU)), "difference": r4(dm), "q05": r4(lo), "q95": r4(hi),
                "result": "REPEATED" if dm > 0 and lo > 0 else "NOT REPEATED"}
    out["confirmation_secondary_control"] = describe(NB, CONF, col="xs")["h3"] if len(NB) else None
    Td, kd = build(DEV)
    NBd, BUd, _ = pmr3.frames(Td)
    NBd = NBd[kd[NBd.index]]
    out["development_reexpressed_not_a_test"] = {"matched": describe(NBd, DEV)["h3"], "secondary": describe(NBd, DEV, col="xs")["h3"],
                                                 "by_state": describe(NBd, DEV)["by_state"], "h1": describe(NBd, DEV)["h1"]}
    NB.to_csv(OUT / "events_nb_2022_2026.csv.gz", index=False)
    if out["verdict"] == "CONFIRMED":
        import htc  # noqa: F401
        tr = pd.concat([pmr2.trades(T, pmr2.stage2_inst(sy), NB) for sy in SYMS], ignore_index=True)
        tr.to_csv(OUT / "trades_nb.csv", index=False)
        out["executable"] = {"n": int(len(tr)), "win_rate": r4((tr["ret"] > 0).mean()), "mean_ret": r4(tr["ret"].mean()),
                             "median_ret": r4(tr["ret"].median()), "worst_ret": r4(tr["ret"].min())}
    (OUT / "results.json").write_text(json.dumps(out, indent=1, default=str))
    (OUT / "execution_record.jsonl").open("a").write(json.dumps({"start_utc": start, "head": head, "result": "completed",
                                                                  "verdict": out["verdict"], "D": out["D"]["result"]}) + "\n")
    print(json.dumps({"verdict": out["verdict"], "gate": out.get("gate"), "D": out["D"]["result"]}))


if __name__ == "__main__":
    main(sys.argv[1])
