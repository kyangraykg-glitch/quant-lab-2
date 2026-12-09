"""Strategy V3 cycles (rules: strategy/rules_v3.yaml; engine: strategy/engine_v3.py over frozen engine_v2).

  python scripts/strategy_v3.py --cycle1      V3-A..D on 2016-2021 vs the V2_6 baseline; select by the declared rule
  python scripts/strategy_v3.py --diagnose    cycle-2 price-action diagnostics on the cycle-1 benchmark (2016-2021 only)
  python scripts/strategy_v3.py --cycle2      the declared cycle-2 configurations on 2016-2021; select and freeze
  python scripts/strategy_v3.py --reference   once, after freezing: 2022-2024 (previously examined), portfolio, random benchmark
Design years only until --reference. No holdout, no sealed files, no data after 2024."""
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
from strategy import engine_v3 as E3  # noqa: E402

ROOT = c5.ROOT
RULES3 = ROOT / "strategy" / "rules_v3.yaml"
LEDGER = ROOT / "results" / "strategy_v3_ledger.json"
DESIGN = ROOT / "results" / "strategy_v3_design.json"
OUT = ROOT / "results" / "strategy_v3.json"
FROZEN_FILES = ["strategy/rules_v3.yaml", "strategy/engine_v3.py", "strategy/pa.py", "scripts/strategy_v3.py"]


def rules3():
    return yaml.safe_load(RULES3.read_text(encoding="utf-8"))


def ledger():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {"stage": "strategy_v3", "log": []}


def save(path, obj):
    path.write_text(json.dumps(obj, indent=1, default=str) + "\n")


def check_v2_frozen():
    for line in S.FROZEN.read_text().splitlines():
        h, f = line.split()
        if S.sha(f) != h:
            raise SystemExit(f"Refused: frozen V2 file changed: {f}")


def setup():
    check_v2_frozen()
    R, c = S.rules(), c5.load()
    P, reserved, sess = S.prepare(R, c)
    return R, rules3(), P, reserved, sess


def run(R, R3, P, reserved, sess, changes, years):
    cfg = R["configurations"][R3["base"]["config"]]
    with E3.applied(R3, changes):
        tr, lg = S.run_config(R, P, reserved, sess, cfg, years)
    d = S.distinct(tr)
    d = d[d["cell"].isin(R3["base"]["cells"])].copy()
    lg = lg[lg["fam"].isin([c.split("_")[0] for c in R3["base"]["cells"]]) & (lg["d"] > 0)]
    return d, lg


def dd_duration_days(R, tr, mult=2.0):
    o = tr.sort_values("exit_t")
    eq = np.cumsum(S.net_R(R, o, mult))
    pk = np.maximum.accumulate(np.r_[0, eq])[1:]
    t = pd.to_datetime(o["exit_t"].to_numpy(), utc=True)
    longest, start = 0, None
    for i in range(len(eq)):
        if eq[i] < pk[i]:
            start = start if start is not None else (t[i - 1] if i else t[i])
            longest = max(longest, (t[i] - start).days)
        else:
            start = None
    return int(longest)


def summary(R, tr, boot=True):
    rep = S.report(R, tr, boot)
    rep["at_2x"]["max_drawdown_duration_days"] = dd_duration_days(R, tr) if len(tr) else None
    return rep


def key(R, tr):
    m1, m2 = S.metrics(R, tr, 1.0, False), S.metrics(R, tr, 2.0, False)
    return {"n": m1["n"], "win_rate": m1["win_rate"], "x2": m2["expectancy_R"], "total_x2": m2["total_R"],
            "pf_base": m1["profit_factor"], "pf_x2": m2["profit_factor"], "dd_x2": m2["max_drawdown_R"]}


def decisions(R, base, var):
    """Trading-decision accounting, matched by opportunity id (one entry per opportunity in both)."""
    b = base.set_index(base["instrument"] + "|" + base["opp"])
    v = var.set_index(var["instrument"] + "|" + var["opp"])
    assert b.index.is_unique and v.index.is_unique
    nb, nv = pd.Series(S.net_R(R, base, 2.0), index=b.index), pd.Series(S.net_R(R, var, 2.0), index=v.index)
    gone, new, both = b.index.difference(v.index), v.index.difference(b.index), b.index.intersection(v.index)
    same_t = both[(b.loc[both, "t"] == v.loc[both, "t"]).to_numpy()]
    later = both[(v.loc[both, "t"] > b.loc[both, "t"]).to_numpy()]
    chg = nv[same_t] - nb[same_t]
    r = lambda s: round(float(s.sum()), 2)
    return {"removed": {"n": len(gone), "losers_avoided": int((nb[gone] <= 0).sum()), "winners_excluded": int((nb[gone] > 0).sum()),
                        "net_R_removed_x2": r(nb[gone])},
            "same_entry": {"n": len(same_t), "improved": int((chg > 1e-9).sum()), "deteriorated": int((chg < -1e-9).sum()),
                           "net_change_R_x2": r(chg), "loss_to_win": int(((nb[same_t] <= 0) & (nv[same_t] > 0)).sum()),
                           "win_to_loss": int(((nb[same_t] > 0) & (nv[same_t] <= 0)).sum())},
            "delayed_entry": {"n": len(later), "base_net_R_x2": r(nb[later]), "delayed_net_R_x2": r(nv[later]),
                              "base_win": round(float((nb[later] > 0).mean()), 3) if len(later) else None,
                              "delayed_win": round(float((nv[later] > 0).mean()), 3) if len(later) else None,
                              "median_minutes_later": float(((v.loc[later, "t"] - b.loc[later, "t"]) / 6e10).median()) if len(later) else None},
            "newly_qualified": {"n": len(new), "win": round(float((nv[new] > 0).mean()), 3) if len(new) else None, "net_R_x2": r(nv[new])}}


def justified(k, b, R3):
    return bool(k["x2"] >= b["x2"] + 0.010 and k["total_x2"] >= b["total_x2"] and (k["pf_base"] or 0) >= (b["pf_base"] or 0)
                and k["dd_x2"] <= 1.10 * b["dd_x2"])


def choose(cands, gap=0.01, wr=0.03):
    if not cands:
        return None
    best = max(cands, key=lambda c: c[1]["x2"])
    alt = [c for c in cands if c[1]["x2"] >= best[1]["x2"] - gap and c[1]["win_rate"] >= best[1]["win_rate"] + wr]
    return max(alt, key=lambda c: c[1]["win_rate"]) if alt else best


def log(L, stage, name, changes, k):
    L["log"].append({"when": pd.Timestamp.now("UTC").isoformat(), "stage": stage, "config": name, "changes": changes,
                     "rules_v3_sha256": S.sha("strategy/rules_v3.yaml"), "engine_v3_sha256": S.sha("strategy/engine_v3.py"),
                     "pa_sha256": S.sha("strategy/pa.py"), **k})


# ------------------------------------------------------------------ cycle 1
def cycle1():
    L = ledger()
    if L.get("cycle1"):
        raise SystemExit("Refused: cycle 1 already ran.")
    R, R3, P, reserved, sess = setup()
    yrs = R3["cycle1"]["design_years"]
    base, blg = run(R, R3, P, reserved, sess, [], yrs)
    kb = key(R, base)
    ref = json.loads(S.DESIGN.read_text())["configs"]["V2_6"]["report"]["by_cell"]
    assert sum(ref[c]["n"] for c in R3["base"]["cells"]) == kb["n"], "V2_6 baseline does not reproduce"
    out = {"baseline_V2_6": {"key": kb, "report": summary(R, base)}, "configs": {}}
    log(L, "cycle1", "V2_6_baseline", [], kb)
    trs = {"V2_6": base}
    for name in ("V3_A", "V3_B", "V3_C"):
        ch = R3["cycle1"]["configurations"][name]
        tr, lg = run(R, R3, P, reserved, sess, ch, yrs)
        k = key(R, tr)
        trs[name] = tr
        out["configs"][name] = {"changes": ch, "key": k, "justified": justified(k, kb, R3), "decisions": decisions(R, base, tr),
                                "report": summary(R, tr), "funnel_incomplete": lg["incomplete"].value_counts().to_dict()}
        log(L, "cycle1", name, ch, k)
        print(name, k, out["configs"][name]["justified"])
    ok = [n for n in ("V3_A", "V3_B", "V3_C") if out["configs"][n]["justified"]]
    if len(ok) >= 2:
        ch = sum((R3["cycle1"]["configurations"][n] for n in ok), [])
        tr, lg = run(R, R3, P, reserved, sess, ch, yrs)
        k = key(R, tr)
        trs["V3_D"] = tr
        beats = all(k["x2"] > out["configs"][n]["key"]["x2"] for n in ok)
        out["configs"]["V3_D"] = {"changes": ch, "key": k, "justified": justified(k, kb, R3) and beats, "decisions": decisions(R, base, tr),
                                  "report": summary(R, tr)}
        log(L, "cycle1", "V3_D", ch, k)
        print("V3_D", k, out["configs"]["V3_D"]["justified"])
    else:
        out["configs"]["V3_D"] = {"run": False, "reason": f"justified individual changes: {ok} (fewer than two)"}
    c = choose([(n, v["key"]) for n, v in out["configs"].items() if v.get("justified")])
    out["selected"] = {"benchmark": c[0] if c else "V2_6", "changes": out["configs"][c[0]]["changes"] if c else []}
    L["cycle1"] = {"when": pd.Timestamp.now("UTC").isoformat(), **out["selected"]}
    save(DESIGN, {"cycle1": out})
    save(LEDGER, L)
    print(json.dumps(out["selected"]))


# ------------------------------------------------------------------ cycle 2 diagnostics (design only)
def _features(R, P, tr):
    from strategy import pa
    rows = {}
    for sym, g in tr.groupby("instrument"):
        X, m = P[sym]["X"], P[sym]["m"]
        cx = X["cx"]
        byid = {o["id"]: o for o in P[sym]["opps"]}
        t15 = cx["t"].to_numpy()
        for i, r in g.iterrows():
            o, q, d = byid[r.opp], int(r.jd), int(r.d)
            f = {f"trig_{k}": v for k, v in pa.candle(cx, q, d).items()}
            if r.fam == "A":
                a = pa.acceptance(cx, o, q)
                f.update({"acc_back_inside": a["closes_back_inside"], "acc_min_beyond_atr": a["min_close_beyond_atr"],
                          "acc_bars": a["bars_since_break"], **{f"break_{k}": v for k, v in a["break_bar"].items()}})
            else:
                c = pa.correction(cx, o, q) or {}
                f.update({f"corr_{k}": v for k, v in c.items()})
            if r.why == "deterioration":
                k = min(int(np.searchsorted(t15, m["t"][int(r.xi)], "right")) - 1, len(cx) - 1)
                k = k if t15[k] < m["t"][int(r.xi)] or k == 0 else k - 1
                f.update({f"exit_{k2}": v for k2, v in pa.candle(cx, k, d).items()})
                f["exit_close_vs_fill_R"] = float((cx["C"].iat[k] - r.fill) * d / r.risk)
                f["exit_close_vs_I_atr"] = float((cx["C"].iat[k] - r.I) * d / cx["A"].iat[k])
            rows[i] = f
    return tr.join(pd.DataFrame.from_dict(rows, orient="index"))


def diagnose():
    L = ledger()
    if not L.get("cycle1") or L.get("cycle2_diagnostics"):
        raise SystemExit("Refused: needs cycle 1, runs once.")
    R, R3, P, reserved, sess = setup()
    tr, _ = run(R, R3, P, reserved, sess, L["cycle1"]["changes"], R3["cycle1"]["design_years"])
    tr = _features(R, P, tr)
    tr["net"] = S.net_R(R, tr, 2.0)
    tr["grp"] = np.where(tr.net > 0, "win", np.where(tr.mfe_R < 0.2, "immediate_loss", "other_loss"))

    def grp(g, col, bins):
        x = pd.cut(g[col], bins)
        return {str(k): {"n": int(len(v)), "win": round(v.net.gt(0).mean(), 3), "net2x": round(v.net.mean(), 3),
                         "immediate_loss_share": round((v.grp == "immediate_loss").mean(), 3)} for k, v in g.groupby(x, observed=True)}
    A, B, D = tr[tr.fam == "A"], tr[tr.fam == "B"], tr[tr.why == "deterioration"]
    out = {"n": len(tr), "groups": tr.grp.value_counts().to_dict(),
           "group_medians": tr.groupby("grp")[[c for c in tr.columns if c.startswith(("trig_", "acc_", "break_", "corr_"))]].median().round(3).to_dict("index"),
           "trigger": {c: grp(tr, f"trig_{c}", b) for c, b in (("body", [-1.01, 0, .3, .6, 1.01]), ("close_loc", [-.01, .5, .75, 1.01]),
                                                                ("range_atr", [0, .5, 1, 1.5, 99]), ("adverse_wick", [-.01, .1, .25, 1.01]))},
           "A_acceptance": {"back_inside": grp(A, "acc_back_inside", [-1, 0, 1, 99]), "min_beyond_atr": grp(A, "acc_min_beyond_atr", [-9, 0, .15, .3, 9]),
                            "break_body": grp(A, "break_body", [-1.01, .3, .6, 1.01]), "break_close_loc": grp(A, "break_close_loc", [-.01, .5, .75, 1.01])},
           "B_correction": {"retrace": grp(B, "corr_retrace", [0, .382, .5, .618, 1, 99]), "recovery": grp(B, "corr_recovery", [-9, .5, .75, 1, 99]),
                            "corr_bars": grp(B, "corr_corr_bars", [0, 3, 6, 12, 99])},
           "exits": {"n": len(D), "later_1R_before_stop": round(float(D["p1.0_after_exit"].mean()), 3) if len(D) else None}}
    for c, b in (("exit_body", [-1.01, -.6, -.3, 1.01]), ("exit_range_atr", [0, .75, 1.25, 99]), ("exit_close_vs_fill_R", [-9, -.5, 0, 9]),
                 ("exit_close_vs_I_atr", [-9, 0, .5, 9])):
        x = pd.cut(D[c], b)
        out["exits"][c] = {str(k): {"n": int(len(v)), "exit_net2x": round(v.net.mean(), 3), "later_1R_share": round(float(v["p1.0_after_exit"].mean()), 3)}
                           for k, v in D.groupby(x, observed=True)}
    L["cycle2_diagnostics"] = {"when": pd.Timestamp.now("UTC").isoformat(), "n": len(tr)}
    save(ROOT / "results" / "strategy_v3_cycle2_diagnostics.json", out)
    save(LEDGER, L)
    print(json.dumps(out, default=str))


# ------------------------------------------------------------------ cycle 2, freeze
FROZEN = ROOT / "results" / "strategy_v3_rules.sha256"


def cycle2():
    L = ledger()
    if not L.get("cycle2_diagnostics") or L.get("cycle2"):
        raise SystemExit("Refused: needs the cycle-2 diagnostics; runs once.")
    R, R3, P, reserved, sess = setup()
    yrs = R3["cycle1"]["design_years"]
    bch = L["cycle1"]["changes"]
    base, _ = run(R, R3, P, reserved, sess, bch, yrs)
    kb = key(R, base)
    res = json.loads(DESIGN.read_text())
    assert kb == res["cycle1"]["configs"][L["cycle1"]["benchmark"]]["key"], "V3_D benchmark does not reproduce"
    out = {"benchmark": L["cycle1"]["benchmark"], "configs": {}}
    pick = None
    for name, ch in R3["cycle2"]["configurations"].items():
        tr, lg = run(R, R3, P, reserved, sess, ch, yrs)
        k = key(R, tr)
        ok = justified(k, kb, R3)
        out["configs"][name] = {"changes": ch, "key": k, "justified": ok, "decisions": decisions(R, base, tr), "report": summary(R, tr),
                                "funnel_incomplete": lg["incomplete"].value_counts().to_dict(),
                                "rejections": pd.Series(sum(lg["rejections"].tolist(), [])).value_counts().to_dict()}
        log(L, "cycle2", name, ch, k)
        print(name, k, ok)
        pick = (name, ch) if ok else pick
    fz = pick or (L["cycle1"]["benchmark"], bch)
    out["frozen"] = {"config": fz[0], "changes": fz[1]}
    res["cycle2"] = out
    save(DESIGN, res)
    FROZEN.write_text("".join(f"{S.sha(f)}  {f}\n" for f in FROZEN_FILES))
    L["cycle2"] = {"when": pd.Timestamp.now("UTC").isoformat(), **out["frozen"]}
    L["frozen"] = {"when": pd.Timestamp.now("UTC").isoformat(), **out["frozen"], "hashes": {f: S.sha(f) for f in FROZEN_FILES}}
    save(LEDGER, L)
    print(json.dumps(out["frozen"]))


# ------------------------------------------------------------------ reference (once, after freezing)
def reference():
    L = ledger()
    fz = L.get("frozen")
    if not fz or L.get("reference"):
        raise SystemExit("Refused: freeze first; the reference run happens once.")
    if any(S.sha(f) != h for f, h in fz["hashes"].items()):
        raise SystemExit("Refused: frozen V3 files changed.")
    L["reference"] = {"started": pd.Timestamp.now("UTC").isoformat()}
    save(LEDGER, L)
    R, R3, P, reserved, sess = setup()
    cfg = R["configurations"][R3["base"]["config"]]
    out = {"frozen": fz, "note": "2022-2024 was examined before (V2 evaluation); not out-of-sample", "periods": {}}
    for tag, yrs in (("design_2016_2021", [2016, 2021]), ("reference_2022_2024", [2022, 2024])):
        b, _ = run(R, R3, P, reserved, sess, [], yrs)
        v, _ = run(R, R3, P, reserved, sess, fz["changes"], yrs)
        with E3.applied(R3, fz["changes"]):
            sims = S.matched_random(R, P, v, cfg)
        x2 = S.metrics(R, v, 2.0, False)["expectancy_R"]
        n2 = pd.Series(S.net_R(R, v, 2.0), index=v.index)
        out["periods"][tag] = {"V2_6": {"key": key(R, b), "report": summary(R, b), "portfolio": S.portfolio(R, b)},
                               fz["config"]: {"key": key(R, v), "report": summary(R, v), "portfolio": S.portfolio(R, v),
                                              "decisions_vs_V2_6": decisions(R, b, v),
                                              "x2_by_year": {int(k): round(x, 4) for k, x in n2.groupby(S._et(v["t"]).year).mean().items()},
                                              "x2_by_instrument": {k: round(x, 4) for k, x in n2.groupby(v["instrument"]).mean().items()},
                                              "matched_random_2x": {"mean": round(float(sims.mean()), 4), "p95": round(float(np.percentile(sims, 95)), 4),
                                                                    "strategy_percentile": round(float((sims < x2).mean() * 100), 1)}}}
        print(tag, "V2_6", key(R, b), fz["config"], key(R, v), out["periods"][tag][fz["config"]]["matched_random_2x"])
    save(OUT, out)
    L["reference"]["finished"] = pd.Timestamp.now("UTC").isoformat()
    save(LEDGER, L)


if __name__ == "__main__":
    {"--cycle1": cycle1, "--diagnose": diagnose, "--cycle2": cycle2, "--reference": reference}[sys.argv[1]]()
