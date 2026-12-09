"""Strategy V4 (rules: strategy/rules_v4.yaml; engine: strategy/engine_v4.py over frozen V2/V3 code).

  python scripts/strategy_v4.py --run    one coordinated workflow, refuses to run twice:
     1. reconcile V2_6, V3_D, V3_E (2016-2021) through the instrumented engine against the stored results
     2. V4_A, V4_B (and V4_C if both promotable) on 2016-2021; promotion test vs unrounded V3_D
     3. freeze the selection; the selected candidate (if any) once on 2022-2024 (previously examined)
     4. export trade, attempt and opportunity records (2016-2021) to results/v4_export/
No holdout, no sealed files, no data after 2024; replay-reserved sessions are excluded from every record."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from scripts import strategy_v2 as S  # noqa: E402
from scripts import strategy_v3 as S3  # noqa: E402
from strategy import engine_v3 as E3  # noqa: E402
from strategy import engine_v4 as E4  # noqa: E402
from strategy import pa  # noqa: E402

ROOT = c5.ROOT
RULES4 = ROOT / "strategy" / "rules_v4.yaml"
LEDGER = ROOT / "results" / "strategy_v4_ledger.json"
OUT = ROOT / "results" / "strategy_v4.json"
EXP = ROOT / "results" / "v4_export"
FROZEN = ROOT / "results" / "strategy_v4_rules.sha256"
FROZEN_FILES = ["strategy/rules_v4.yaml", "strategy/engine_v4.py", "scripts/strategy_v4.py"]
DESIGN, REF = [2016, 2021], [2022, 2024]
CELLS = ["A_long", "B_long"]


def check_frozen():
    for f in (S.FROZEN, S3.FROZEN):
        for line in f.read_text().splitlines():
            h, p = line.split()
            if S.sha(p) != h:
                raise SystemExit(f"Refused: frozen file changed: {p}")


def run_cfg(R, R3, R4, P, reserved, sess, v3, v4, years, log=False):
    cfg = R["configurations"][R3["base"]["config"]]
    trs, ats = [], []
    with E3.applied(R3, v3):
        for sym, d in P.items():
            al = S.allowed_mask(R, d["X"], years, sess, reserved)
            tr, _, at = E4.run(R, R3, R4, d["X"], d["m"], d["opps"], cfg, al, tuple(v4), sym, log_attempts=log)
            if len(tr):
                tr["instrument"] = sym
                trs.append(tr)
            ats.append(at)
    tr = pd.concat(trs, ignore_index=True)
    tr["cell"] = tr["fam"] + np.where(tr["d"] > 0, "_long", "_short")
    tr["grade"] = np.where(tr["gradeA"], "A", "acceptable")
    tr = S.distinct(tr)
    tr = tr[tr["cell"].isin(CELLS)].copy()
    return tr, (pd.concat(ats, ignore_index=True) if log else None)


# ------------------------------------------------------------------ unrounded measures
def _dd(net, order):
    eq = np.r_[0, np.cumsum(net[order])]
    return float(np.max(np.maximum.accumulate(eq) - eq))


def port_taken(R, tr):
    """strategy_v2.portfolio's selection (1 per instrument, 2 in total), returning the taken rows."""
    p = R["portfolio"]
    tr = tr.sort_values("t", kind="stable")
    open_, taken = [], []
    for r in tr.itertuples():
        open_ = [x for x in open_ if x[1] > r.t]
        if sum(x[0] == r.instrument for x in open_) >= p["max_per_instrument"] or len(open_) >= p["max_total"]:
            continue
        open_.append((r.instrument, r.exit_t))
        taken.append(r.Index)
    return tr.loc[taken]


def exact(R, tr):
    net = S.net_R(R, tr, 2.0)
    o = np.argsort(tr["exit_t"].to_numpy(), kind="stable")
    win = net > 0
    yr = S._et(tr["t"]).year
    pt = port_taken(R, tr)
    pn = S.net_R(R, pt, 2.0)
    return {"n": len(tr), "x2": float(net.mean()), "total_x2": float(net.sum()), "pf_x2": float(net[win].sum() / -net[~win].sum()),
            "dd_x2": _dd(net, o), "win": float(win.mean()),
            "by_inst": {k: float(v) for k, v in pd.Series(net).groupby(tr["instrument"].to_numpy()).mean().items()},
            "by_year": {int(k): float(v) for k, v in pd.Series(net).groupby(np.asarray(yr)).mean().items()},
            "total_by_year": {int(k): float(v) for k, v in pd.Series(net).groupby(np.asarray(yr)).sum().items()},
            "n_by_year": {int(k): int(v) for k, v in pd.Series(net).groupby(np.asarray(yr)).size().items()},
            "port_n": len(pt), "port_x2": float(pn.mean()), "port_total_x2": float(pn.sum()),
            "port_dd_x2": _dd(pn, np.argsort(pt["exit_t"].to_numpy(), kind="stable")),
            "dd_days_x2": S3.dd_duration_days(R, tr), "port_dd_days_x2": S3.dd_duration_days(R, pt)}


def promotion(c, b):
    yrs = sorted(b["by_year"])
    gain = {y: c["total_by_year"].get(y, 0) - b["total_by_year"].get(y, 0) for y in yrs}
    yb = max(gain, key=gain.get)
    ex = lambda e: sum(e["total_by_year"].get(y, 0) for y in yrs if y != yb) / max(1, sum(e["n_by_year"].get(y, 0) for y in yrs if y != yb))
    crit = {"x2_gain_ge_0.02": c["x2"] >= b["x2"] + 0.02, "pf_x2_not_lower": c["pf_x2"] >= b["pf_x2"],
            "total_x2_ge_95pct": c["total_x2"] >= 0.95 * b["total_x2"], "dd_x2_not_higher": c["dd_x2"] <= b["dd_x2"],
            "both_instruments_positive": all(c["by_inst"].get(s, -1) > 0 for s in ("SPY", "QQQ")),
            "years_positive_ge_4": sum(c["by_year"].get(y, -1) > 0 for y in yrs) >= 4,
            "years_improved_ge_3": sum(c["by_year"].get(y, -9) > b["by_year"][y] for y in yrs) >= 3,
            "not_one_year": ex(c) > ex(b),
            "portfolio_x2_higher": c["port_x2"] > b["port_x2"], "portfolio_total_ge_95pct": c["port_total_x2"] >= 0.95 * b["port_total_x2"],
            "portfolio_dd_not_higher": c["port_dd_x2"] <= b["port_dd_x2"]}
    return {"criteria": crit, "promotable": bool(all(crit.values())), "largest_gain_year": int(yb),
            "dd_duration_days": {"candidate": c["dd_days_x2"], "V3_D": b["dd_days_x2"], "portfolio_candidate": c["port_dd_days_x2"],
                                 "portfolio_V3_D": b["port_dd_days_x2"]}}


# ------------------------------------------------------------------ export helpers
def opp_table(R, R3, R4, P, reserved, sess):
    rows = []
    for sym, d in P.items():
        X = d["X"]
        cx = X["cx"]
        al = S.allowed_mask(R, X, DESIGN, sess, reserved)
        for o in d["opps"]:
            if o["fam"] not in ("A", "B") or o["d"] != 1 or not al[o["j0"]]:
                continue
            k = int(o["j0"])
            r = {"instrument": sym, "opp": o["id"], "fam": o["fam"], "d": o["d"], "id_j": k, "end": o["end"],
                 "end_j": o["end_j"], "t_end": int(cx["t"].iat[o["end_j"]]) if o["end_j"] is not None else None,
                 "n_rows": len(o["rows"]), "first_row_j": o["rows"][0][0] if o["rows"] else None,
                 "first_row_note": o["rows"][0][3] if o["rows"] else None, "area": o.get("area") or ("correction" if o["fam"] == "B" else None),
                 "area_strength": o.get("strength"), "area_kinds": E4.V.kinds(o.get("kinds", 0)) if o["fam"] == "A" else None,
                 "level": o.get("level"), "leg_px": o.get("leg_px"), "leg_i": o.get("leg_i"),
                 "grade_existing_at_id": (bool(o.get("gradeA")) if o["fam"] == "A" and "gradeA" in o else
                                          (E4.V.grade(o, cx, o["rows"][0][0], "B") if o["rows"] else None)),
                 **E4.features(cx, k, 1, "id_")}
            if o["fam"] == "A":
                r.update({f"id_{x}": v for x, v in E4.setup_features(cx, o, k).items()})
                ok = E4._checks(R, R3, R4, X, o, k, float(o["level"]), 1, True)
                r["obs_strong_break"] = bool(ok["early_candle"] and ok["momentum"] and ok["extension"])
                r["obs_strong_break_fails_displacement"] = bool(r["obs_strong_break"] and not (ok["e20_displacement"] and ok["not_consolidation"]))
            elif o["rows"]:
                r.update({f"first_row_{x}": v for x, v in E4.setup_features(cx, o, o["rows"][0][0]).items()})
            rows.append(r)
    return pd.DataFrame(rows)


def match(R, a, b, na, nb):
    ka = a.assign(key=a["instrument"] + "|" + a["opp"]).set_index("key")
    kb = b.assign(key=b["instrument"] + "|" + b["opp"]).set_index("key")
    keys = ka.index.union(kb.index)
    out = pd.DataFrame(index=keys)
    for tag, k in ((na, ka), (nb, kb)):
        out[f"{tag}_t"] = k["t"].reindex(keys)
        out[f"{tag}_net_2x"] = pd.Series(S.net_R(R, k, 2.0), index=k.index).reindex(keys)
        out[f"{tag}_note"] = k["setup_note"].reindex(keys)
    ina, inb = out[f"{na}_t"].notna(), out[f"{nb}_t"].notna()
    wa = out[f"{na}_net_2x"] > 0
    cat = np.select([ina & ~inb & wa, ina & ~inb & ~wa, ~ina & inb & (out[f"{nb}_net_2x"] > 0), ~ina & inb,
                     ina & inb & (out[f"{nb}_t"] > out[f"{na}_t"]), ina & inb & (out[f"{nb}_t"] < out[f"{na}_t"]),
                     ina & inb & (out[f"{nb}_net_2x"] - out[f"{na}_net_2x"] > 1e-9), ina & inb & (out[f"{nb}_net_2x"] - out[f"{na}_net_2x"] < -1e-9)],
                    ["excluded_winner", "excluded_non_winner", "new_winner", "new_non_winner", "delayed_entry", "earlier_entry",
                     "same_entry_improved", "same_entry_deteriorated"], "same_entry_unchanged")
    out["category"] = cat
    out["pair"] = f"{na}->{nb}"
    return out.reset_index().rename(columns={"index": "key"})


def write(df, name):
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == object:
            df[c] = df[c].map(lambda v: v if v is None or isinstance(v, (str, int, float, bool, np.bool_)) else str(v))
    df.to_parquet(EXP / f"{name}.parquet", index=False)
    df.to_csv(EXP / f"{name}.csv.gz", index=False)
    return {"rows": len(df), "files": [f"{name}.parquet", f"{name}.csv.gz"]}


# ------------------------------------------------------------------ the workflow
def main(dry=False):
    """dry: pipeline check on the already-observed benchmarks only (V3_E as a stand-in candidate); no V4
    configuration runs, nothing is frozen, output goes to a scratch directory given as the next argument."""
    global EXP, OUT, LEDGER
    if dry:
        EXP, OUT, LEDGER = Path(sys.argv[2]), Path(sys.argv[2]) / "out.json", Path(sys.argv[2]) / "ledger.json"
        EXP.mkdir(parents=True, exist_ok=True)
    L = json.loads(LEDGER.read_text()) if LEDGER.exists() else {"stage": "strategy_v4", "log": []}
    if L.get("finished"):
        raise SystemExit("Refused: the V4 workflow already ran.")
    check_frozen()
    L["started"] = pd.Timestamp.now("UTC").isoformat()
    L["rules_sha256"] = {f: S.sha(f) for f in FROZEN_FILES}
    LEDGER.write_text(json.dumps(L, indent=1) + "\n")
    R, c = S.rules(), c5.load()
    R3, R4 = S3.rules3(), yaml.safe_load(RULES4.read_text())
    P, reserved, sess = S.prepare(R, c)
    stored = json.loads(S3.DESIGN.read_text())
    v3d = R4["benchmark"]["v3_changes"]
    cfgs = {"V2_6": ([], []), "V3_D": (v3d, []), "V3_E": (v3d + ["acceptance"], [])}
    want = {"V2_6": stored["cycle1"]["baseline_V2_6"]["key"], "V3_D": stored["cycle1"]["configs"]["V3_D"]["key"],
            "V3_E": stored["cycle2"]["configs"]["V3_E"]["key"]}
    trs, ats, out = {}, {}, {"reconciliation": {}, "configs": {}}
    # 1. reconcile the frozen benchmarks through the instrumented engine
    for k, (v3, v4) in cfgs.items():
        trs[k], ats[k] = run_cfg(R, R3, R4, P, reserved, sess, v3, v4, DESIGN, log=True)
        got = S3.key(R, trs[k])
        out["reconciliation"][k] = {"stored": want[k], "reproduced": got, "match": got == want[k]}
        if got != want[k]:
            LEDGER.write_text(json.dumps({**L, "failed": f"{k} does not reconcile"}, indent=1) + "\n")
            raise SystemExit(f"STOP: {k} does not reconcile: {got} vs {want[k]}")
    dec = S3.decisions(R, trs["V2_6"], trs["V3_D"])
    out["reconciliation"]["V2_6_to_V3_D_decisions"] = {"stored": stored["cycle1"]["configs"]["V3_D"]["decisions"], "reproduced": dec,
                                                       "match": dec == stored["cycle1"]["configs"]["V3_D"]["decisions"]}
    if not out["reconciliation"]["V2_6_to_V3_D_decisions"]["match"]:
        raise SystemExit("STOP: V2_6 -> V3_D decision accounting does not reconcile")
    # 2. V4 configurations (design)
    ex = {"V3_D": exact(R, trs["V3_D"])}
    out["V3_D_thresholds_unrounded"] = ex["V3_D"]
    if dry:
        ex["V3_E"] = exact(R, trs["V3_E"])
        print("dry promotion V3_E vs V3_D", promotion(ex["V3_E"], ex["V3_D"]))
    for name in (() if dry else ("V4_A", "V4_B", "V4_C")):
        v4 = R4["configurations"][name] if name != "V4_C" else ["early_break", "context_recheck"]
        if name == "V4_C" and not (out["configs"]["V4_A"]["promotion"]["promotable"] and out["configs"]["V4_B"]["promotion"]["promotable"]):
            out["configs"]["V4_C"] = {"run": False, "reason": "V4_A and V4_B are not both promotable"}
            continue
        trs[name], ats[name] = run_cfg(R, R3, R4, P, reserved, sess, v3d, v4, DESIGN, log=True)
        ex[name] = exact(R, trs[name])
        pr = promotion(ex[name], ex["V3_D"])
        out["configs"][name] = {"v4_changes": v4, "key": S3.key(R, trs[name]), "exact": ex[name], "promotion": pr,
                                "report": S3.summary(R, trs[name]), "portfolio": S.portfolio(R, trs[name]),
                                "decisions_vs_V3_D": S3.decisions(R, trs["V3_D"], trs[name]),
                                "attempt_results": ats[name]["result"].value_counts().to_dict()}
        L["log"].append({"when": pd.Timestamp.now("UTC").isoformat(), "config": name, "key": out["configs"][name]["key"],
                         "promotable": pr["promotable"]})
        print(name, out["configs"][name]["key"], pr["promotable"], {k: v for k, v in pr["criteria"].items() if not v})
    out["V3_D_report"] = S3.summary(R, trs["V3_D"])
    out["V3_D_portfolio"] = S.portfolio(R, trs["V3_D"])
    # 3. select and freeze
    if out["configs"].get("V4_C", {}).get("promotion", {}).get("promotable"):
        sel = "V4_C"
    else:
        ok = [n for n in ("V4_A", "V4_B") if out["configs"].get(n, {}).get("promotion", {}).get("promotable")]
        sel = max(ok, key=lambda n: ex[n]["x2"]) if ok else "V3_D"
    out["selected"] = sel
    if not dry:
        FROZEN.write_text("".join(f"{S.sha(f)}  {f}\n" for f in FROZEN_FILES))
    L["frozen"] = {"when": pd.Timestamp.now("UTC").isoformat(), "selected": sel, "hashes": {f: S.sha(f) for f in FROZEN_FILES}}
    LEDGER.write_text(json.dumps(L, indent=1, default=str) + "\n")
    if dry:
        pass
    elif sel != "V3_D":
        v4 = out["configs"][sel]["v4_changes"]
        b, _ = run_cfg(R, R3, R4, P, reserved, sess, v3d, [], REF)
        v, _ = run_cfg(R, R3, R4, P, reserved, sess, v3d, v4, REF)
        cfg = R["configurations"]["V2_6"]
        with E3.applied(R3, v3d):
            sims = S.matched_random(R, P, v, cfg)     # V4 changes alter only entries; management is V3_D's
        x2 = S.metrics(R, v, 2.0, False)["expectancy_R"]
        out["reference_2022_2024"] = {"note": "previously examined; not independent", "V3_D": {"key": S3.key(R, b), "exact": exact(R, b)},
                                      sel: {"key": S3.key(R, v), "exact": exact(R, v), "report": S3.summary(R, v), "portfolio": S.portfolio(R, v),
                                            "decisions_vs_V3_D": S3.decisions(R, b, v),
                                            "matched_random_2x": {"mean": float(sims.mean()), "p95": float(np.percentile(sims, 95)),
                                                                  "strategy_percentile": float((sims < x2).mean() * 100)}}}
        print("reference", out["reference_2022_2024"]["V3_D"]["key"], out["reference_2022_2024"][sel]["key"])
    else:
        out["reference_2022_2024"] = {"note": "no V4 candidate promoted; V3_D retained (its 2022-2024 reference is results/strategy_v3.json)"}
    # 4. export (2016-2021, A_long + B_long, replay-reserved sessions excluded)
    EXP.mkdir(exist_ok=True)
    files = {}
    opp = opp_table(R, R3, R4, P, reserved, sess)
    files["opportunities"] = write(opp, "opportunities")
    T = []
    for k, tr in trs.items():
        t = tr.drop(columns=[c for c in ("rej_detail",) if c in tr.columns]).assign(config=k, outcome_type="actual",
                                                                                     net_base=S.net_R(R, tr, 1.0), net_2x=S.net_R(R, tr, 2.0))
        T.append(t)
    files["trades"] = write(pd.concat(T, ignore_index=True), "trades")
    A = pd.concat([a.assign(config=k) for k, a in ats.items()], ignore_index=True)
    A["outcome_type"] = np.where(A["result"] == "executed", "actual (see trades)", np.where(A["hyp_status"] == "hypothetical", "hypothetical", "unavailable"))
    files["attempts"] = write(A, "attempts")
    pairs = [("V2_6", "V3_D"), ("V3_D", "V3_E")] + [("V3_D", n) for n in ("V4_A", "V4_B", "V4_C") if n in trs]
    M = pd.concat([match(R, trs[a], trs[b], "base", "cand").assign(pair=f"{a}->{b}") for a, b in pairs], ignore_index=True)
    files["matched_outcomes"] = write(M, "matched_outcomes")
    st = A.groupby(["config", "instrument", "opp"])["result"].agg(lambda s: ",".join(sorted(set(s)))).rename("attempt_results").reset_index()
    OS = []
    for k, tr in trs.items():
        o2 = opp[["instrument", "opp", "fam", "end"]].merge(st[st["config"] == k].drop(columns="config"), on=["instrument", "opp"], how="left")
        ex_ = set(tr["instrument"] + "|" + tr["opp"])
        o2["executed"] = (o2["instrument"] + "|" + o2["opp"]).isin(ex_)
        o2["final_state"] = np.where(o2["executed"], "executed", np.where(o2["end"].str.startswith("invalid"), "invalidated",
                                     np.where(o2["end"] == "expired", "expired", np.where(o2["end"].str.startswith("rejected"), "rejected_at_identification",
                                     np.where(o2["end"].str.startswith("duplicate"), "duplicate", o2["end"])))))
        o2["never_attempted"] = o2["attempt_results"].isna()
        OS.append(o2.assign(config=k))
    files["opportunity_states"] = write(pd.concat(OS, ignore_index=True), "opportunity_states")
    recon = M[M["pair"] == "V2_6->V3_D"]["category"].value_counts().to_dict()
    out["export"] = {"dir": "results/v4_export", "files": files,
                     "V2_6_to_V3_D_matched_categories": recon,
                     "check_102_54_27": {"excluded_non_winners": recon.get("excluded_non_winner", 0), "excluded_winners": recon.get("excluded_winner", 0),
                                         "delayed_entries": recon.get("delayed_entry", 0)}}
    blk = A[(A["config"] == "V3_D") & (A["result"] != "executed")]
    okc = [c for c in A.columns if c.startswith("ok_")]
    ov = blk[okc].eq(False).apply(lambda r: "+".join(c[3:] for c in okc if r[c]) or "none (qualification/other)", axis=1)
    out["export"]["V3_D_non_executed_attempt_failure_overlaps"] = ov.value_counts().head(25).to_dict()
    OUT.write_text(json.dumps(out, indent=1, default=str) + "\n")
    L["finished"] = pd.Timestamp.now("UTC").isoformat()
    LEDGER.write_text(json.dumps(L, indent=1, default=str) + "\n")
    print(json.dumps({"selected": sel, "check": out["export"]["check_102_54_27"], "files": files}, default=str))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--dry"]:
        main(dry=True)
    elif sys.argv[1:] == ["--run"]:
        main()
    else:
        raise SystemExit(__doc__)
