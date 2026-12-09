"""Strategy v1 stages (rules: strategy/rules_v1.yaml).

  python scripts/strategy_v1.py --design        K1-K4 on 2016-2021 (logged)
  python scripts/strategy_v1.py --refine        K5 (the single refinement cycle) on 2016-2021 (logged)
  python scripts/strategy_v1.py --freeze        select by the declared rule; hash the frozen rules
  python scripts/strategy_v1.py --evaluate      once, 2022-2024, frozen rules; writes results/strategy_v1.json
  python scripts/strategy_v1.py --charts        playbook examples from 2016-2021 (docs/playbook/)
Development data only; replay-reserved sessions excluded; everything is developmental."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from lab5 import data  # noqa: E402
from lab5 import replay_exclusion as rx  # noqa: E402
from lab5 import stats_a2 as sa  # noqa: E402
from strategy import engine as G  # noqa: E402

ROOT = c5.ROOT
RULES = ROOT / "strategy" / "rules_v1.yaml"
LEDGER = ROOT / "results" / "strategy_ledger.json"
DESIGN = ROOT / "results" / "strategy_v1_design.json"
OUT = ROOT / "results" / "strategy_v1.json"
FROZEN = ROOT / "results" / "strategy_v1_rules.sha256"
FROZEN_FILES = ["strategy/rules_v1.yaml", "strategy/engine.py", "scripts/strategy_v1.py"]
CACHE = ROOT / "data" / "cache" / "lab5" / "a2"
WEEK = pd.Timedelta(days=7).value


def rules():
    return yaml.safe_load(RULES.read_text(encoding="utf-8"))


def sha(f):
    return hashlib.sha256((ROOT / f).read_bytes()).hexdigest()


def ledger():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {"stage": "strategy_v1", "log": []}


def save_ledger(L):
    LEDGER.write_text(json.dumps(L, indent=1, default=str) + "\n")


# ------------------------------------------------------------------ data
def prepare(R, c):
    sess = data.dev_sessions(c)
    manifest = json.loads((ROOT / c["replay.manifest"]).read_text(encoding="utf-8"))   # sealed: script only
    reserved = rx.reserved_sessions(manifest, sess.index, c["replay_exclusion.buffer_sessions"])
    out = {}
    for sym in R["instruments"]:
        bars = data.build_bars(c, data.load_minutes(c, sym), sess)
        cx, ev1 = G.context(R, c, bars, sess)
        lev = pd.read_parquet(CACHE / f"events_{sym}_{R['structure']['detector']}.parquet")
        lev = lev[lev["fam"].isin(["SW", "REF"]) & ~lev["placebo"] & ~lev["gap_through"] & ~lev["invalid_at_t"]
                  & lev["ltf_break"].astype(bool) & lev["t1_same_session"].astype(bool)]
        out[sym] = {"bars": bars, "cx": cx, "ev1": ev1, "lev": lev, "m": G.minute_arrays(bars, sess, R)}
    return out, reserved, sess


def period_mask(cand, years, sess, R):
    y = pd.DatetimeIndex(cand["session"]).year
    keep = (y >= years[0]) & (y <= years[1])
    nxt = sess.index[sess.index.year > years[1]]
    if len(nxt):                                       # a swing trade must end inside the period
        cut = sess.index[sess.index.year <= years[1]][-R["session"]["swing_sessions"]:]
        keep &= ~pd.DatetimeIndex(cand["session"]).isin(cut)
    return keep


def run_config(R, P, reserved, sess, kcfg, years, grades=("A", "acceptable")):
    trades, logs = [], []
    for sym, d in P.items():
        cand = G.candidates(R, d["cx"], d["ev1"], d["lev"], kcfg["setups"])
        cand = cand[period_mask(cand, years, sess, R) & ~cand["session"].isin(reserved)]
        cand = cand[cand["d"].isin(kcfg.get("directions", [1, -1]))].reset_index(drop=True)
        tr, lg = G.simulate(R, d["cx"], cand, d["m"], kcfg["mode"], kcfg["management"], grades)
        if len(tr):
            tr["instrument"] = sym
            tr["condition"] = [G.condition(d["cx"], j) for j in tr["j"]]
            trades.append(tr)
        lg["instrument"] = sym
        logs.append(lg)
    return (pd.concat(trades, ignore_index=True) if trades else pd.DataFrame()), pd.concat(logs, ignore_index=True)


# ------------------------------------------------------------------ metrics
def _boot(x, blocks, seed):
    r = sa.block_bootstrap_t(x, blocks, 2000, seed)
    return [round(r["ci"][0], 4), round(r["ci"][1], 4)]


def metrics(R, tr, mult=1.0, boot=True):
    if tr is None or len(tr) == 0:
        return {"n": 0}
    rt = 2 * R["costs"]["per_share_side"] * mult
    net = tr["R"].to_numpy() - rt / tr["risk"].to_numpy()
    usd = tr["pnl"].to_numpy() - rt
    o = np.argsort(tr["exit_t"].to_numpy(), kind="stable")
    eq = np.r_[0, np.cumsum(net[o])]
    win = net > 0
    streak = cur = 0
    for w in win[o]:
        cur = 0 if w else cur + 1
        streak = max(streak, cur)
    months = pd.DatetimeIndex(pd.to_datetime(tr["t"], utc=True)).tz_convert("America/New_York").tz_localize(None).to_period("M")
    span = max(1, (months.max() - months.min()).n + 1)
    out = {"n": int(len(tr)), "win_rate": round(float(win.mean()), 4), "expectancy_R": round(float(net.mean()), 4),
           "expectancy_usd_per_share": round(float(usd.mean()), 4),
           "profit_factor": round(float(net[win].sum() / -net[~win].sum()), 3) if (~win).any() and net[~win].sum() < 0 else None,
           "avg_win_R": round(float(net[win].mean()), 3) if win.any() else None,
           "avg_loss_R": round(float(net[~win].mean()), 3) if (~win).any() else None,
           "avg_target_R": round(float(tr["target_R"].mean()), 3),
           "max_drawdown_R": round(float(np.max(np.maximum.accumulate(eq) - eq)), 2),
           "longest_losing_streak": int(streak), "trades_per_month": round(len(tr) / span, 2), "total_R": round(float(net.sum()), 2)}
    if boot and len(tr) >= 10:
        wk = tr["t"].to_numpy() // WEEK
        out["win_rate_ci95"] = _boot(win.astype(float), wk, 1)
        out["expectancy_ci95"] = _boot(net, wk, 2)
    return out


def report(R, tr, boot=True):
    if len(tr) == 0:
        return {"overall": {"n": 0}}
    rep = {"overall": metrics(R, tr, 1.0, boot),
           "cost_sensitivity": {str(k): metrics(R, tr, k, False)["expectancy_R"] for k in R["costs"]["sensitivity"]},
           "at_2x": metrics(R, tr, 2.0, boot)}
    yr = pd.DatetimeIndex(pd.to_datetime(tr["t"], utc=True)).tz_convert("America/New_York").year
    splits = {"setup": tr["setup"], "grade": tr["grade"], "direction": np.where(tr["d"] > 0, "long", "short"),
              "condition": tr["condition"], "instrument": tr["instrument"], "year": yr.astype(str)}
    for name, col in splits.items():
        col = np.asarray(col)
        rep[f"by_{name}"] = {str(v): metrics(R, tr[col == v], 1.0, False) for v in sorted(np.unique(col))}
    rep["exit_reasons"] = tr["why"].value_counts().to_dict()
    return rep


# ------------------------------------------------------------------ stages
def design(refine=False):
    R, c = rules(), c5.load()
    c5.check_rules_hash()
    L = ledger()
    if L.get("frozen"):
        raise SystemExit("Refused: rules already frozen.")
    P, reserved, sess = prepare(R, c)
    ks = ["K5"] if refine else ["K1", "K2", "K3", "K4"]
    res = json.loads(DESIGN.read_text()) if DESIGN.exists() else {"configs": {}}
    for k in ks:
        kc = R["configurations"][k]
        tr, lg = run_config(R, P, reserved, sess, kc, R["selection"]["design_years"])
        entry = {"config": kc, "combined": report(R, tr)}
        entry["A_only"] = report(R, tr[tr["grade"] == "A"]) if len(tr) else {"overall": {"n": 0}}
        trA, _ = run_config(R, P, reserved, sess, kc, R["selection"]["design_years"], grades=("A",))
        entry["A_only_traded"] = {"overall": metrics(R, trA), "at_2x": metrics(R, trA, 2.0),
                                  "by_setup": {s: metrics(R, trA[trA["setup"] == s], 1.0, False) for s in kc["setups"]} if len(trA) else {}}
        entry["candidates"] = lg.groupby(["setup", "grade"]).size().rename("n").reset_index().to_dict("records")
        entry["skip_reasons"] = lg["reason"].fillna("taken or eligible").value_counts().to_dict()
        res["configs"][k] = entry
        L["log"].append({"when": pd.Timestamp.now("UTC").isoformat(), "stage": "refine" if refine else "design", "config": k,
                         "rules_sha256": sha("strategy/rules_v1.yaml"), "engine_sha256": sha("strategy/engine.py"),
                         "n": entry["combined"]["overall"]["n"], "expectancy_R": entry["combined"]["overall"].get("expectancy_R")})
    DESIGN.write_text(json.dumps(res, indent=1, default=str) + "\n")
    save_ledger(L)
    for k in ks:
        e = res["configs"][k]
        print(k, json.dumps({"all": e["combined"]["overall"], "2x": e["combined"]["at_2x"].get("expectancy_R"),
                             "by_setup": {s: (v["n"], v["win_rate"], v["expectancy_R"]) for s, v in e["combined"]["by_setup"].items()},
                             "A_traded": e["A_only_traded"]["overall"], "A_2x": e["A_only_traded"]["at_2x"].get("expectancy_R")}, default=str))


def select(R, res, P, reserved, sess):
    """Declared rule: drop families (base net < 0 or < 60 trades on 2016-2021), score each config by
    the 2x-cost expectancy of its retained families, then A-only if >= 60 trades and higher at 2x."""
    scored = []
    for k, e in res["configs"].items():
        by = e["combined"]["by_setup"]
        keep = [s for s in e["config"]["setups"] if s in by and by[s]["n"] >= 60 and by[s]["expectancy_R"] >= 0]
        if not keep:
            continue
        kc = dict(e["config"], setups=keep)
        dy = R["selection"]["design_years"]
        both, _ = run_config(R, P, reserved, sess, kc, dy)
        aonly, _ = run_config(R, P, reserved, sess, kc, dy, grades=("A",))
        mb, ma = metrics(R, both, 2.0, False), metrics(R, aonly, 2.0, False)
        scored.append({"config": k, "setups": keep, "x2_combined": mb.get("expectancy_R"), "n_combined": mb["n"],
                       "x2_A_only": ma.get("expectancy_R"), "n_A_only": ma["n"]})
    if not scored:
        return None, scored
    best = max(scored, key=lambda r: r["x2_combined"])
    g = ["A"] if best["n_A_only"] >= 60 and (best["x2_A_only"] or -9) > best["x2_combined"] else ["A", "acceptable"]
    return {"config": best["config"], "setups": best["setups"], "grades": g}, scored


def freeze():
    R = rules()
    L = ledger()
    if L.get("frozen"):
        raise SystemExit("Refused: already frozen.")
    res = json.loads(DESIGN.read_text())
    P, reserved, sess = prepare(R, c5.load())
    ch, scored = select(R, res, P, reserved, sess)
    if ch is None:
        L["frozen"] = {"when": pd.Timestamp.now("UTC").isoformat(), "config": None, "selection_table": scored,
                       "note": "no setup family retained on 2016-2021 (all negative at base cost or under 60 trades)"}
    else:
        L["frozen"] = {"when": pd.Timestamp.now("UTC").isoformat(), **ch, "selection_table": scored}
    FROZEN.write_text("".join(f"{sha(f)}  {f}\n" for f in FROZEN_FILES))
    L["frozen"]["hashes"] = {f: sha(f) for f in FROZEN_FILES}
    save_ledger(L)
    print(json.dumps(L["frozen"], indent=1))


def evaluate():
    L = ledger()
    fz = L.get("frozen")
    if not fz:
        raise SystemExit("Refused: freeze first.")
    if L.get("evaluation"):
        raise SystemExit("Refused: the 2022-2024 evaluation has already run once.")
    if any(sha(f) != h for f, h in fz["hashes"].items()):
        raise SystemExit("Refused: frozen files changed.")
    R, c = rules(), c5.load()
    res = json.loads(DESIGN.read_text())
    out = {"developmental": True, "design": res}
    if fz["config"] is None:
        out["evaluation"] = None
    else:
        L["evaluation"] = {"started": pd.Timestamp.now("UTC").isoformat()}
        save_ledger(L)
        P, reserved, sess = prepare(R, c)
        kc = dict(R["configurations"][fz["config"]], setups=fz["setups"])
        g = tuple(fz.get("grades", ["A", "acceptable"]))
        ev = {}
        for tag, years in (("design_2016_2021", R["selection"]["design_years"]), ("evaluation_2022_2024", R["selection"]["evaluation_years"])):
            tr, lg = run_config(R, P, reserved, sess, kc, years, g)
            ev[tag] = report(R, tr)
            ev[tag]["A_only"] = metrics(R, tr[tr["grade"] == "A"]) if len(tr) else {"n": 0}
            ev[tag]["acceptable_only"] = metrics(R, tr[tr["grade"] == "acceptable"]) if len(tr) else {"n": 0}
        e2 = ev["evaluation_2022_2024"]
        x2 = e2.get("at_2x", {})
        yrs = {y: metrics(R, None) for y in ()}
        trE, _ = run_config(R, P, reserved, sess, kc, R["selection"]["evaluation_years"], g)
        rt2 = 4 * R["costs"]["per_share_side"]
        net2 = trE["R"] - rt2 / trE["risk"] if len(trE) else pd.Series(dtype=float)
        yr = pd.DatetimeIndex(pd.to_datetime(trE["t"], utc=True)).tz_convert("America/New_York").year if len(trE) else []
        by_y = {int(y): float(net2[yr == y].mean()) for y in np.unique(yr)} if len(trE) else {}
        by_i = {s: float(net2[trE["instrument"] == s].mean()) for s in R["instruments"]} if len(trE) else {}
        crit = {"expectancy_2x_positive": x2.get("expectancy_R", -1) > 0,
                "years_positive_2_of_3": sum(v > 0 for v in by_y.values()) >= 2,
                "both_instruments": all(by_i.get(s, -1) > 0 for s in R["instruments"]),
                "bootstrap_lower_bound_above_0": (x2.get("expectancy_ci95") or [-1])[0] > 0}
        out["evaluation"] = {"config": fz["config"], "setups": fz["setups"], "grades": list(g), "results": ev,
                             "at_2x_by_year": by_y, "at_2x_by_instrument": by_i, "criteria": crit,
                             "recommend_forward_validation": bool(all(crit.values()))}
        L["evaluation"].update({"finished": pd.Timestamp.now("UTC").isoformat(), "recommend": out["evaluation"]["recommend_forward_validation"]})
    OUT.write_text(json.dumps(out, indent=1, default=str) + "\n")
    save_ledger(L)
    print(json.dumps({k: v for k, v in (out["evaluation"] or {}).items() if k != "results"}, indent=1, default=str))


def charts():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from lab5 import chartreview as cr
    R, c = rules(), c5.load()
    L = ledger()
    P, reserved, sess = prepare(R, c)
    kc = R["configurations"][(L.get("frozen") or {}).get("config") or "K1"]
    kc = dict(kc, setups=["A", "B", "C"])
    made = []
    for setup in ("A", "B", "C"):
        for sym in R["instruments"]:
            d = P[sym]
            cand = G.candidates(R, d["cx"], d["ev1"], d["lev"], [setup])
            cand = cand[period_mask(cand, R["selection"]["design_years"], sess, R) & ~cand["session"].isin(reserved)].reset_index(drop=True)
            tr, lg = G.simulate(R, d["cx"], cand, d["m"], kc["mode"], kc["management"])
            if not len(tr):
                continue
            picks = {}
            w, l_ = tr[tr["R"] > 0], tr[tr["R"] <= 0]
            if len(w):
                picks["win"] = w.iloc[(w["R"] - w["R"].median()).abs().argmin()]
            if len(l_):
                picks["loss"] = l_.iloc[(l_["R"] - l_["R"].median()).abs().argmin()]
            sk = lg[lg["grade"] == "skip"]
            if len(sk):
                picks["skip"] = sk.iloc[len(sk) // 2]
            for kind, r in picks.items():
                name = f"{setup}_{kind}.png"
                if name in made:
                    continue
                pn = cr.panels(c, d["bars"], int(r["t"]))
                fig = plt.figure(figsize=tuple(c["stage1a.chart.page_in"]))
                side = "long" if r["d"] > 0 else "short"
                if kind == "skip":
                    extra = f" | setup {setup} {side} SKIPPED: {r['reason']}"
                else:
                    extra = f" | setup {setup} {side}, grade {r['grade']}: {kind} {r['R']:+.2f}R ({r['why']})"
                cr.draw_page(fig, c, pn, f"{sym} {pd.Timestamp(int(r['t']), tz='UTC').tz_convert('America/New_York'):%Y-%m-%d %H:%M}", None, extra)
                ax = fig.axes[2]
                if kind != "skip":
                    for v, col, lab in ((r["fill"], "black", "entry"), (r["stop"], "tab:red", "stop"), (r["target"], "tab:green", "target")):
                        ax.axhline(v, color=col, linewidth=1.0)
                        ax.annotate(lab, (0.01, v), xycoords=("axes fraction", "data"), fontsize=8, color=col, va="bottom")
                    lo, hi = ax.get_ylim()
                    ax.set_ylim(min(lo, r["stop"], r["target"]), max(hi, r["stop"], r["target"]))
                ax.plot([0], [d["cx"]["C"].iat[int(r["j"])]], marker="o", color="tab:orange")
                fig.savefig(ROOT / "docs" / "playbook" / name, dpi=110)
                plt.close(fig)
                made.append(name)
    print(made)


if __name__ == "__main__":
    a = sys.argv[1:]
    {"--design": lambda: design(False), "--refine": lambda: design(True), "--freeze": freeze,
     "--evaluate": evaluate, "--charts": charts}[a[0]]()
