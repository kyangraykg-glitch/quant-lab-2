"""Strategy V2 stages (rules: strategy/rules_v2.yaml, engine: strategy/engine_v2.py).

  python scripts/strategy_v2.py --verify     decision-time charts from 2016-2021, before any outcome (docs/playbook_v2/verify_*)
  python scripts/strategy_v2.py --design     V2_1-V2_5 on 2016-2021 (logged)
  python scripts/strategy_v2.py --refine     V2_6, the single refinement, on 2016-2021 (logged)
  python scripts/strategy_v2.py --freeze     select by the declared rule; hash the frozen files
  python scripts/strategy_v2.py --evaluate   once: 2022-2024 with the frozen rules, portfolio level, benchmarks
  python scripts/strategy_v2.py --charts     winning, losing and skipped examples from 2016-2021 (docs/playbook_v2/)
Development data only; replay-reserved sessions excluded; every year is developmental."""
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
from strategy import engine_v2 as V  # noqa: E402

ROOT = c5.ROOT
RULES = ROOT / "strategy" / "rules_v2.yaml"
LEDGER = ROOT / "results" / "strategy_v2_ledger.json"
DESIGN = ROOT / "results" / "strategy_v2_design.json"
OUT = ROOT / "results" / "strategy_v2.json"
FROZEN = ROOT / "results" / "strategy_v2_rules.sha256"
FROZEN_FILES = ["strategy/rules_v2.yaml", "strategy/engine_v2.py", "strategy/engine.py", "scripts/strategy_v2.py"]
PB = ROOT / "docs" / "playbook_v2"
WEEK = pd.Timedelta(days=7).value
TZ = "America/New_York"


def rules():
    return yaml.safe_load(RULES.read_text(encoding="utf-8"))


def sha(f):
    return hashlib.sha256((ROOT / f).read_bytes()).hexdigest()


def ledger():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {"stage": "strategy_v2", "log": []}


def save_ledger(L):
    LEDGER.write_text(json.dumps(L, indent=1, default=str) + "\n")


def _et(t):
    return pd.DatetimeIndex(pd.to_datetime(np.asarray(t), utc=True)).tz_convert(TZ)


# ------------------------------------------------------------------ data
def prepare(R, c):
    sess = data.dev_sessions(c)
    manifest = json.loads((ROOT / c["replay.manifest"]).read_text(encoding="utf-8"))   # sealed: script only
    reserved = rx.reserved_sessions(manifest, sess.index, c["replay_exclusion.buffer_sessions"])
    P = {}
    for sym in R["instruments"]:
        bars = data.build_bars(c, data.load_minutes(c, sym), sess)
        X = V.context(R, c, bars, sess)
        P[sym] = {"bars": bars, "X": X, "opps": V.opportunities(R, X), "m": G.minute_arrays(bars, sess, R)}
    return P, reserved, sess


def allowed_mask(R, X, years, sess, reserved):
    s = pd.DatetimeIndex(X["cx"]["session"])
    keep = (s.year >= years[0]) & (s.year <= years[1]) & ~s.isin(reserved)
    if (sess.index.year > years[1]).any():                     # a swing trade must end inside the period
        cut = sess.index[sess.index.year <= years[1]][-R["session"]["swing_sessions"]:]
        keep &= ~s.isin(cut)
    return np.asarray(keep)


def run_config(R, P, reserved, sess, cfg, years):
    trs, lgs = [], []
    for sym, d in P.items():
        tr, lg = V.run(R, d["X"], d["m"], d["opps"], cfg, allowed_mask(R, d["X"], years, sess, reserved))
        if len(tr):
            tr["instrument"] = sym
            trs.append(tr)
        lg["instrument"] = sym
        lgs.append(lg)
    tr = pd.concat(trs, ignore_index=True) if trs else pd.DataFrame()
    if len(tr):
        tr["cell"] = tr["fam"] + np.where(tr["d"] > 0, "_long", "_short")
        tr["grade"] = np.where(tr["gradeA"], "A", "acceptable")
    return tr, pd.concat(lgs, ignore_index=True)


# ------------------------------------------------------------------ metrics
def net_R(R, tr, mult=1.0):
    c = R["costs"]["per_share_side"]
    return tr["R"].to_numpy() - (2 * c + tr["extra_cost"].to_numpy()) * mult / tr["risk"].to_numpy()


def ess(x, wk):
    """Effective sample size under week clusters (one-way ANOVA intraclass correlation)."""
    df = pd.DataFrame({"x": x, "g": wk})
    g = df.groupby("g")["x"]
    k, n = g.ngroups, len(df)
    if k < 2 or n <= k:
        return float(n)
    m0 = (n - (g.size() ** 2).sum() / n) / (k - 1)
    msb = (g.size() * (g.mean() - df["x"].mean()) ** 2).sum() / (k - 1)
    msw = ((df["x"] - g.transform("mean")) ** 2).sum() / (n - k)
    icc = max(0.0, (msb - msw) / (msb + (m0 - 1) * msw)) if (msb + (m0 - 1) * msw) > 0 else 0.0
    deff = 1 + (n / k - 1) * icc
    return round(n / deff, 1)


def metrics(R, tr, mult=1.0, boot=True):
    if tr is None or len(tr) == 0:
        return {"n": 0}
    net = net_R(R, tr, mult)
    o = np.argsort(tr["exit_t"].to_numpy(), kind="stable")
    eq = np.r_[0, np.cumsum(net[o])]
    win = net > 0
    streak = cur = 0
    for w in win[o]:
        cur = 0 if w else cur + 1
        streak = max(streak, cur)
    mon = _et(tr["t"]).tz_localize(None).to_period("M")
    span = max(1, (mon.max() - mon.min()).n + 1)
    bym = pd.Series(net).groupby(np.asarray(mon)).sum()
    loss = net[~win]
    out = {"n": int(len(tr)), "win_rate": round(float(win.mean()), 4), "expectancy_R": round(float(net.mean()), 4),
           "profit_factor": round(float(net[win].sum() / -loss.sum()), 3) if len(loss) and loss.sum() < 0 else None,
           "avg_win_R": round(float(net[win].mean()), 3) if win.any() else None,
           "avg_loss_R": round(float(loss.mean()), 3) if len(loss) else None,
           "win_loss_ratio": round(float(net[win].mean() / -loss.mean()), 3) if win.any() and len(loss) and loss.mean() < 0 else None,
           "avg_target_R": round(float(tr["target_R"].mean()), 3),
           "max_drawdown_R": round(float(np.max(np.maximum.accumulate(eq) - eq)), 2),
           "longest_losing_streak": int(streak), "trades_per_month": round(len(tr) / span, 2),
           "months_positive_share": round(float((bym > 0).mean()), 3), "total_R": round(float(net.sum()), 2)}
    if boot and len(tr) >= 10:
        wk = tr["t"].to_numpy() // WEEK
        out["win_rate_ci95"] = [round(v, 4) for v in sa.block_bootstrap_t(win.astype(float), wk, 2000, 1)["ci"]]
        out["expectancy_ci95"] = [round(v, 4) for v in sa.block_bootstrap_t(net, wk, 2000, 2)["ci"]]
        out["ess_weeks"] = ess(net, wk)
        out["weeks"] = int(len(np.unique(wk)))
    return out


def diagnostics(R, tr):
    if len(tr) == 0:
        return {}
    net = net_R(R, tr)
    lose = net <= 0
    out = {"median_mfe_R": round(float(tr["mfe_R"].median()), 3), "median_mae_R": round(float(tr["mae_R"].median()), 3),
           "median_surrendered_R": round(float((tr["mfe_R"] - tr["R"]).median()), 3),
           "losers_with_mfe_ge_1R_share": round(float((tr.loc[lose, "mfe_R"] >= 1).mean()), 3) if lose.any() else None,
           "losers_with_mfe_ge_0.5R_share": round(float((tr.loc[lose, "mfe_R"] >= 0.5).mean()), 3) if lose.any() else None,
           "structural_target_before_stop": round(float(tr["path_target_before_stop"].mean()), 3),
           "path_stopped_within_horizon": round(float(tr["path_stopped"].mean()), 3)}
    for th in (0.5, 1.0, 1.5, 2.0):
        hit = tr[f"p{th}_before_stop"]
        out[f"reach_{th}R_before_stop"] = round(float(hit.mean()), 3)
        out[f"reach_{th}R_only_after_exit"] = round(float(tr[f"p{th}_after_exit"].mean()), 3)
        mins = tr.loc[hit, f"p{th}_min"].astype(float)
        out[f"median_minutes_to_{th}R"] = float(mins.median()) if len(mins) else None
    if tr["cf_opposing_only_R"].notna().any():
        cf = tr["cf_opposing_only_R"].to_numpy(float) - (2 * R["costs"]["per_share_side"]) / tr["risk"].to_numpy()
        out["exit_comparison"] = {"deterioration_rule_net_R": round(float(net.mean()), 4),
                                  "opposing_alignment_only_net_R": round(float(np.nanmean(cf)), 4),
                                  "note": "counterfactual on the same entries; diagnostic, not a configuration"}
    out["exit_reasons"] = tr["why"].value_counts().to_dict()
    out["exit_15m_state"] = tr["exit_st15"].value_counts().to_dict()
    return out


def report(R, tr, boot=True):
    if len(tr) == 0:
        return {"overall": {"n": 0}}
    rep = {"overall": metrics(R, tr, 1.0, boot), "at_2x": metrics(R, tr, 2.0, boot),
           "cost_sensitivity": {str(k): metrics(R, tr, k, False)["expectancy_R"] for k in R["costs"]["sensitivity"]},
           "diagnostics": diagnostics(R, tr)}
    yr = _et(tr["t"]).year
    vol = tr["atr"] / tr.groupby("instrument")["atr"].transform("median")
    splits = {"cell": tr["cell"], "family": tr["fam"], "direction": np.where(tr["d"] > 0, "long", "short"),
              "grade": tr["grade"], "mode": tr["mode"], "instrument": tr["instrument"], "condition": tr["condition"],
              "volatility": np.where(vol > 1, "above median ATR15", "below median ATR15"), "year": yr.astype(str),
              "entry_no": tr["entry_no"].astype(str), "area": tr["area"]}
    for name, col in splits.items():
        col = np.asarray(col)
        rep[f"by_{name}"] = {str(v): {**metrics(R, tr[col == v], 1.0, False), "x2": metrics(R, tr[col == v], 2.0, False)["expectancy_R"]}
                             for v in sorted(np.unique(col))}
    rep["cell_diagnostics"] = {c: diagnostics(R, g) for c, g in tr.groupby("cell")}
    return rep


def funnel(lg, tr):
    out = {}
    for f in ("A", "B", "C"):
        g = lg[lg["fam"] == f]
        rej = pd.Series(sum(g["rejections"].tolist(), [])).value_counts().to_dict() if len(g) else {}
        out[f if f != "C" else "C+D"] = {
            "identified": int(len(g)), "ended": g["end"].value_counts().to_dict(), "armed": int(g["armed"].sum()),
            "with_entry": int((g["entries"] > 0).sum()), "entries": int(g["entries"].sum()),
            "rejected_attempts": rej, "never_triggered_last_reason": g.loc[g["entries"] == 0, "incomplete"].value_counts().to_dict()}
    if len(tr):
        out["duplicates_flagged"] = tr.groupby("fam")["duplicate"].sum().astype(int).to_dict()
        out["re_entries"] = int((tr["entry_no"] > 1).sum())
    return out


def distinct(tr):
    return tr[~tr["duplicate"]] if len(tr) else tr


def summarize(R, tr, lg, boot=True):
    d = distinct(tr)
    return {"report": report(R, d, boot), "funnel": funnel(lg, tr)}


# ------------------------------------------------------------------ stages
def verify():
    """Decision-time charts (no outcome drawn or computed beyond the decision) for each family and direction."""
    R, c = rules(), c5.load()
    L = ledger()
    if L.get("log"):
        raise SystemExit("Refused: verification charts come before outcome tests.")
    P, reserved, sess = prepare(R, c)
    PB.mkdir(parents=True, exist_ok=True)
    made = []
    cfg = R["configurations"]["V2_1"]
    for sym in R["instruments"]:
        d = P[sym]
        al = allowed_mask(R, d["X"], R["selection"]["design_years"], sess, reserved)
        for fam in ("A", "B", "C"):
            for dd in (1, -1):
                ops = [o for o in d["opps"] if o["fam"] == fam and o["d"] == dd and al[o["j0"]] and o["rows"]]
                if not ops:
                    continue
                det = None
                for o in ops[len(ops) // 3:]:
                    det = _decision(R, d["X"], d["m"], o, cfg)
                    if det is not None:
                        break
                if det is None:
                    continue
                name = f"verify_{sym}_{fam}_{'long' if dd > 0 else 'short'}.png"
                draw(R, c, d, det, PB / name, outcome=None)
                made.append(name)
    L["verify_charts"] = {"when": pd.Timestamp.now("UTC").isoformat(), "files": made}
    save_ledger(L)
    print(made)


def _decision(R, X, m, o, cfg):
    """First decision of an opportunity (entry or rejection), decision-time information only."""
    for (j, T, I, note) in o["rows"]:
        if j + 1 >= len(X["cx"]):
            break
        trig, why = V._trigger(R, X, j, T, o["d"], cfg["entry"])
        if trig is None:
            continue
        fam = V.classify_cd(X["cx"], trig[4], o["d"]) if o["fam"] == "C" else o["fam"]
        ent, rej = V.qualify(R, X, m, {**o, "fam": fam}, trig, I, cfg["mode"], None)
        return {"o": o, "fam": fam, "j": j, "T": T, "I": I, "note": note, "trig": trig, "ent": ent, "rej": rej}
    return None


def draw(R, c, d, det, path, outcome=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from lab5 import chartreview as cr
    X, bars = d["X"], d["bars"]
    cx = X["cx"]
    t = int(det["trig"][0])
    pn = cr.panels(c, bars, t)
    fig = plt.figure(figsize=(14, 9.5 if outcome is None else 12.5))
    rows = 2 if outcome is None else 3
    o, ent = det["o"], det["ent"]
    side = "long" if o["d"] > 0 else "short"
    zj = det["trig"][3]
    zones = X["zones"][zj]
    e1, _ = V._ema3(bars["1h"], data.dev_sessions(c), R["ema"]["periods"], 100)
    ema_src = {"15m": np.c_[cx["e5"], cx["e9"], cx["e20"]], "5m": np.c_[X["x5"]["e5"], X["x5"]["e9"], X["x5"]["e20"]], "1h": e1}
    for k, tf in enumerate(("4h", "1h", "15m", "5m")):
        ax = fig.add_subplot(rows, 2, k + 1)
        b = pn[tf]
        cr._candles(ax, b, 8)
        if tf in ema_src:
            ix = bars[tf].index.get_indexer(b.index)
            for col, lab, cc in zip(range(3), ("EMA5", "EMA9", "EMA20"), ("tab:orange", "tab:purple", "tab:blue")):
                ax.plot(b["bar"], ema_src[tf][ix, col], color=cc, linewidth=0.9, label=lab)
        lo, hi = b["low"].min(), b["high"].max()
        for z in zones:
            if z[1] >= lo - (hi - lo) * 0.2 and z[0] <= hi + (hi - lo) * 0.2:
                ax.axhspan(z[0] - 1e-3, z[1] + 1e-3, color="tab:red" if z[2] >= 2 else "grey", alpha=0.25 if z[2] >= 2 else 0.12)
                if tf in ("15m", "1h"):
                    ax.annotate(f"{V.kinds(z[3])} s{z[2]:.0f}", (0.01, z[1]), xycoords=("axes fraction", "data"), fontsize=6)
        lines = [(det["T"], "black", "T trigger"), (det["I"], "tab:brown", "I invalidation")]
        if ent:
            r = ent["risk"]
            lines += [(ent["stop"], "tab:red", "stop"), (ent["target"], "tab:green", f"target {ent['target_R']:.2f}R"),
                      (ent["fill"] + o["d"] * R["management"]["early_threshold_R"] * r, "tab:olive", "+1R early threshold")]
        if tf == "15m":
            ix = bars["15m"].index.get_indexer(b.index)
            for dd, cc in ((1, "tab:cyan"), (-1, "tab:pink")):
                ax.plot(b["bar"], X["tl"][dd][ix], color=cc, linewidth=1.2, label="1h trendline")
        if tf in ("15m", "5m"):
            for v, cc, lab in lines:
                ax.axhline(v, color=cc, linewidth=0.9, linestyle="--")
                ax.annotate(lab, (0.99, v), xycoords=("axes fraction", "data"), fontsize=7, color=cc, ha="right", va="bottom")
            ys = [v for v, _, _ in lines] + [lo, hi]
            ax.set_ylim(min(ys) - (hi - lo) * 0.05, max(ys) + (hi - lo) * 0.05)
        else:
            ax.set_ylim(lo - (hi - lo) * 0.05, hi + (hi - lo) * 0.05)
        ax.set_xlim(b["bar"].min() - 1, 2)
        ax.set_title(f"{tf} (closed bars only; 0 = last closed bar at the decision)", fontsize=9)
        ax.grid(alpha=0.3)
        if tf == "15m":
            ax.legend(fontsize=6, loc="upper left")
    et = pd.Timestamp(t, tz="UTC").tz_convert(TZ)
    why = "QUALIFIED" if ent else f"SKIPPED: {det['rej']}"
    info = (f"{det['fam']} {R['families'][det['fam']]['name']} {side} | {det['note']} | area {o.get('area') or V.kinds(o.get('kinds', 0))} "
            f"strength {o.get('strength')} | 1h {cx['st1h'].iat[det['j']]} EMA1h {cx['ema1h'].iat[det['j']]} | 15m EMA {cx['st15'].iat[det['j']]}")
    fig.suptitle(f"{d['X']['cx']['session'].iat[zj].date()} decision {et:%H:%M} ET | {why}\n{info}", fontsize=10)
    if outcome is not None:
        ax = fig.add_subplot(rows, 1, 3)
        m = d["m"]
        e, xi = outcome["e"], outcome["xi"]
        b15 = bars["15m"]
        endns = V._ns(b15["end"])
        k0 = int(np.searchsorted(endns, t, "left"))
        k1 = min(len(b15) - 1, int(np.searchsorted(endns, m["t"][xi], "right")) + 4)
        bb = b15.iloc[max(0, k0 - 20):k1 + 1].copy()
        bb["bar"] = np.arange(len(bb)) - (k0 - max(0, k0 - 20))
        cr._candles(ax, bb, 8)
        ax.axvspan(0.5, bb["bar"].max() + 1, color="yellow", alpha=0.08)
        for v, cc, lab in ((ent["stop"], "tab:red", "stop"), (ent["target"], "tab:green", "target"), (ent["fill"], "black", "fill")):
            ax.axhline(v, color=cc, linewidth=0.8, linestyle="--")
        xb = int(np.searchsorted(endns, m["t"][xi], "right")) - k0
        ax.plot([xb], [outcome["exit"]], marker="X", color="tab:red", markersize=9)
        ax.set_title(f"AFTER the decision (outcome, shaded): exit {outcome['why']} at {outcome['R']:+.2f}R gross; "
                     f"MFE {outcome['mfe_R']:.2f}R, MAE {outcome['mae_R']:.2f}R", fontsize=9)
        ax.grid(alpha=0.3)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(path, dpi=100)
    plt.close(fig)


def design(refine=False):
    R, c = rules(), c5.load()
    c5.check_rules_hash()
    L = ledger()
    if L.get("frozen"):
        raise SystemExit("Refused: rules already frozen.")
    if not L.get("verify_charts"):
        raise SystemExit("Refused: run --verify first.")
    P, reserved, sess = prepare(R, c)
    ks = ["V2_6"] if refine else ["V2_1", "V2_2", "V2_3", "V2_4", "V2_5"]
    res = json.loads(DESIGN.read_text()) if DESIGN.exists() else {"configs": {}}
    for k in ks:
        cfg = R["configurations"][k]
        tr, lg = run_config(R, P, reserved, sess, cfg, R["selection"]["design_years"])
        res["configs"][k] = {"config": cfg, **summarize(R, tr, lg)}
        L["log"].append({"when": pd.Timestamp.now("UTC").isoformat(), "stage": "refine" if refine else "design", "config": k,
                         "rules_sha256": sha("strategy/rules_v2.yaml"), "engine_sha256": sha("strategy/engine_v2.py"),
                         "n": res["configs"][k]["report"]["overall"]["n"]})
        o = res["configs"][k]["report"]
        print(k, json.dumps({"all": o["overall"], "2x": o["at_2x"].get("expectancy_R"),
                             "cells": {s: (v["n"], v["win_rate"], v["expectancy_R"], v["x2"]) for s, v in o["by_cell"].items()}}, default=str))
    DESIGN.write_text(json.dumps(res, indent=1, default=str) + "\n")
    save_ledger(L)


def retained(R, rep):
    return [s for s, v in rep["by_cell"].items() if v["n"] >= 50 and v["expectancy_R"] > 0]


def select(R, res, P, reserved, sess):
    scored = []
    for k, e in res["configs"].items():
        keep = retained(R, e["report"])
        if not keep:
            scored.append({"config": k, "cells": [], "eligible": False})
            continue
        tr, _ = run_config(R, P, reserved, sess, e["config"], R["selection"]["design_years"])
        tr = distinct(tr)
        tr = tr[tr["cell"].isin(keep)]
        m1, m2 = metrics(R, tr, 1.0, False), metrics(R, tr, 2.0, False)
        scored.append({"config": k, "cells": keep, "n": m1["n"], "x2": m2["expectancy_R"], "base_pf": m1["profit_factor"],
                       "win_rate": m1["win_rate"], "eligible": bool(m2["expectancy_R"] > 0 and (m1["profit_factor"] or 0) >= 1.2)})
    el = [s for s in scored if s["eligible"]]
    if not el:
        return None, scored
    best = max(el, key=lambda s: s["x2"])
    alt = [s for s in el if s["x2"] >= best["x2"] - 0.03 and s["win_rate"] >= best["win_rate"] + 0.05]
    if alt:
        best = max(alt, key=lambda s: s["win_rate"])
    return {"config": best["config"], "cells": best["cells"]}, scored


def freeze():
    R = rules()
    L = ledger()
    if L.get("frozen"):
        raise SystemExit("Refused: already frozen.")
    res = json.loads(DESIGN.read_text())
    P, reserved, sess = prepare(R, c5.load())
    ch, scored = select(R, res, P, reserved, sess)
    L["frozen"] = {"when": pd.Timestamp.now("UTC").isoformat(), **(ch or {"config": None}), "selection_table": scored,
                   "hashes": {f: sha(f) for f in FROZEN_FILES}}
    FROZEN.write_text("".join(f"{sha(f)}  {f}\n" for f in FROZEN_FILES))
    save_ledger(L)
    print(json.dumps(L["frozen"], indent=1, default=str))


def portfolio(R, tr):
    """Executable layer: chronological, at most one position per instrument and two in total, 1R each."""
    p = R["portfolio"]
    tr = tr.sort_values("t", kind="stable")
    open_, taken, skipped = [], [], 0
    for r in tr.itertuples():
        open_ = [x for x in open_ if x[1] > r.t]
        if sum(x[0] == r.instrument for x in open_) >= p["max_per_instrument"] or len(open_) >= p["max_total"]:
            skipped += 1
            continue
        open_.append((r.instrument, r.exit_t))
        taken.append(r.Index)
    pt = tr.loc[taken]
    both = 0
    iv = pt[["t", "exit_t", "instrument"]].to_numpy()
    for i in range(len(iv)):
        both += any(iv[k][2] != iv[i][2] and iv[k][0] < iv[i][1] and iv[i][0] < iv[k][1] for k in range(max(0, i - 5), i))
    wk = pd.DataFrame({"w": pt["t"] // WEEK, "s": pt["instrument"], "r": net_R(R, pt, 2.0)}).pivot_table(index="w", columns="s", values="r", aggfunc="sum")
    corr = float(wk.dropna().corr().iloc[0, 1]) if wk.shape[1] == 2 and len(wk.dropna()) > 10 else None
    return {"taken": metrics(R, pt), "taken_at_2x": metrics(R, pt, 2.0), "skipped_by_limits": int(skipped),
            "trades_overlapping_other_instrument": int(both), "weekly_R_correlation_SPY_QQQ_2x": corr}


def matched_random(R, P, tr, cfg, reps=100, seed=20261212):
    """Each trade's entry moved to a random eligible 15m close of the same instrument and month, same
    direction, risk in ATR15, target in R, mode and management. Net at 2x cost."""
    rng = np.random.default_rng(seed)
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    h1, m1 = map(int, R["session"]["decision_window"][1].split(":"))
    pools = {}
    for sym, d in P.items():
        cx = d["X"]["cx"]
        mon = pd.DatetimeIndex(cx["session"]).to_period("M")
        ok = ((cx["tod"] >= h0 * 60 + m0) & (cx["tod"] <= h1 * 60 + m1) & ~cx["last"] & cx["A"].notna()).to_numpy()
        for mo in np.unique(mon[ok]):
            pools[(sym, mo)] = np.flatnonzero(ok & (mon == mo))
    c2 = 4 * R["costs"]["per_share_side"]
    sims = []
    for _ in range(reps):
        vals = []
        for r in tr.itertuples():
            d = P[r.instrument]
            X, m = d["X"], d["m"]
            j = int(rng.choice(pools[(r.instrument, pd.Timestamp(r.session).to_period("M"))]))
            a = X["cx"]["A"].iat[j]
            t = int(X["cx"]["t"].iat[j])
            e = int(np.searchsorted(m["t"], t, "left"))
            fill = m["open"][e]
            risk = r.risk / r.atr * a
            ent = {"e": e, "fill": fill, "stop": fill - r.d * risk, "risk": risk, "target": fill + r.d * r.target_R * risk, "mode": r.mode}
            s = V.simulate(R, X, m, ent, r.d, cfg["management"])
            if s is not None:
                vals.append(s["R"] - (c2 + 2 * s["extra_cost"]) / risk)
        sims.append(float(np.mean(vals)))
    return np.array(sims)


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
    out = {"developmental": True, "design": json.loads(DESIGN.read_text()), "frozen": fz}
    if fz["config"] is None:
        out["evaluation"] = None
        OUT.write_text(json.dumps(out, indent=1, default=str) + "\n")
        print("No eligible configuration: V2 fails.")
        return
    L["evaluation"] = {"started": pd.Timestamp.now("UTC").isoformat()}
    save_ledger(L)
    P, reserved, sess = prepare(R, c)
    cfg = R["configurations"][fz["config"]]
    ev = {}
    for tag, years in (("design_2016_2021", R["selection"]["design_years"]), ("evaluation_2022_2024", R["selection"]["evaluation_years"])):
        tr, lg = run_config(R, P, reserved, sess, cfg, years)
        all_cells = summarize(R, tr, lg)
        d = distinct(tr)
        d = d[d["cell"].isin(fz["cells"])]
        sims = matched_random(R, P, d, cfg)
        x2 = metrics(R, d, 2.0, False)["expectancy_R"]
        ev[tag] = {"frozen_cells": report(R, d), "all_cells_setup_level": all_cells, "portfolio": portfolio(R, d),
                   "matched_random_2x": {"mean": round(float(sims.mean()), 4), "p95": round(float(np.percentile(sims, 95)), 4),
                                         "strategy_percentile": round(float((sims < x2).mean() * 100), 1)}}
        if tag.startswith("evaluation"):
            n2 = pd.Series(net_R(R, d, 2.0), index=d.index)
            by_y = n2.groupby(_et(d["t"]).year).mean().to_dict()
            by_i = n2.groupby(d["instrument"]).mean().to_dict()
            rep = ev[tag]["frozen_cells"]
            crit = {"x2_expectancy_positive": rep["at_2x"]["expectancy_R"] > 0,
                    "bootstrap_lower_bound_above_0": rep["at_2x"].get("expectancy_ci95", [-1])[0] > 0,
                    "base_profit_factor_ge_1.3": (rep["overall"]["profit_factor"] or 0) >= 1.3,
                    "years_positive_2_of_3": sum(v > 0 for v in by_y.values()) >= 2,
                    "both_instruments": all(by_i.get(s, -1) > 0 for s in R["instruments"]),
                    "matched_random_90th": ev[tag]["matched_random_2x"]["strategy_percentile"] >= 90}
            ev[tag].update({"x2_by_year": {int(k): round(v, 4) for k, v in by_y.items()},
                            "x2_by_instrument": {k: round(v, 4) for k, v in by_i.items()}, "criteria": crit,
                            "recommend_independent_validation": bool(all(crit.values()))})
    v1 = json.loads((ROOT / "results" / "strategy_v1.json").read_text())["evaluation"]["results"]
    out["evaluation"] = {"config": fz["config"], "cells": fz["cells"], "results": ev,
                         "v1_benchmark": {k: {"overall": v["overall"], "x2": v["at_2x"]["expectancy_R"]} for k, v in v1.items()}}
    L["evaluation"].update({"finished": pd.Timestamp.now("UTC").isoformat(),
                            "recommend": ev["evaluation_2022_2024"]["recommend_independent_validation"]})
    OUT.write_text(json.dumps(out, indent=1, default=str) + "\n")
    save_ledger(L)
    e = ev["evaluation_2022_2024"]
    print(json.dumps({"overall": e["frozen_cells"]["overall"], "x2": e["frozen_cells"]["at_2x"], "criteria": e["criteria"],
                      "random": e["matched_random_2x"], "portfolio": e["portfolio"]["taken"]}, indent=1, default=str))


def charts():
    R, c = rules(), c5.load()
    L = ledger()
    fz = L["frozen"]
    P, reserved, sess = prepare(R, c)
    cfg = R["configurations"][fz["config"]]
    made = []
    for sym in R["instruments"]:
        d = P[sym]
        al = allowed_mask(R, d["X"], R["selection"]["design_years"], sess, reserved)
        tr, lg = V.run(R, d["X"], d["m"], d["opps"], cfg, al)
        tr = tr[~tr["duplicate"]]
        tr["cell"] = tr["fam"] + np.where(tr["d"] > 0, "_long", "_short")
        tr = tr[tr["cell"].isin(fz["cells"])]
        byid = {o["id"]: o for o in d["opps"]}
        for kind in ("win", "loss"):
            g = tr[(tr["R"] > 0) if kind == "win" else (tr["R"] <= 0)]
            for cell, gg in g.groupby("cell"):
                r = gg.iloc[(gg["R"] - gg["R"].median()).abs().argmin()]
                o = byid[r["opp"]]
                det = {"o": o, "fam": r["fam"], "j": int(r["j"]), "T": r["T"], "I": r["I"], "note": r["setup_note"],
                       "trig": (int(r["t"]), r["trigger_close"], r["atr"], int(r["zj"]), int(r["jd"])), "ent": r.to_dict(), "rej": None}
                name = f"{sym}_{cell}_{kind}.png"
                draw(R, c, d, det, PB / name, outcome=r.to_dict())
                made.append(name)
        rej = [(rd, rec) for rec in lg.to_dict("records") for rd in (rec.get("rej_detail") or []) if isinstance(rec.get("rej_detail"), list)]
        seen = set()
        for rd, rec in rej[::max(1, len(rej) // 12)]:
            if rd["reason"] in seen:
                continue
            seen.add(rd["reason"])
            o = byid[rec["id"]]
            trig, _ = V._trigger(R, d["X"], rd["j"], rd["T"], o["d"], cfg["entry"])
            if trig is None:
                continue
            det = {"o": o, "fam": rd["fam"], "j": rd["j"], "T": rd["T"], "I": rd["I"], "note": "", "trig": trig, "ent": None, "rej": rd["reason"]}
            name = f"{sym}_skip_{len(seen)}.png"
            draw(R, c, d, det, PB / name)
            made.append(name)
    print(made)


if __name__ == "__main__":
    a = sys.argv[1:]
    {"--verify": verify, "--design": lambda: design(False), "--refine": lambda: design(True), "--freeze": freeze,
     "--evaluate": evaluate, "--charts": charts}[a[0]]()
