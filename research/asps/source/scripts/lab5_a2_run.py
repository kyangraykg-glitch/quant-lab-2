"""A2 development outcome analysis, run once (owner approval 2026-12-09).

  python scripts/lab5_a2_run.py --open-lock   writes the outcome-guard spec (frozen stage-2 spec plus
                                              this runner's hash); refuses if any frozen file changed
  python scripts/lab5_a2_run.py               the single run; refuses a second run (ledger flag)

Confirmatory: the 6 tests that passed the power gate, Holm within each ledger's pooled family over
its confirmatory tests, intervals at the Bonferroni level of that family. Everything else is an
estimate with a 95% interval, never confirmatory. Writes results/lab5_a2_results.json."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import analysis_a2 as an  # noqa: E402
from lab5 import config as c5  # noqa: E402
from lab5 import data  # noqa: E402
from lab5 import ledgers as lg  # noqa: E402
from lab5 import matching as mt  # noqa: E402
from lab5 import replay_exclusion as rx  # noqa: E402
from lab5 import stats_a2 as sa  # noqa: E402
from lab5 import structure as st  # noqa: E402
from scripts.lab5_a2_build import CACHE, KEYS  # noqa: E402
from scripts.lab5_ema_census import states_for  # noqa: E402

ROOT = c5.ROOT
SPEC = ROOT / "results" / "lab5_stage2_spec.json"
OUT = ROOT / "results" / "lab5_a2_results.json"
LEDGER = ROOT / "results" / "lab5_ledger.json"
RUNNER = ["lab5/analysis_a2.py", "scripts/lab5_a2_run.py"]
Z = NormalDist().inv_cdf
CONF = {"A": ["A02-LVL-REF", "A06-CTX-TREND", "A09-EMA-Q4"], "B": ["B01-LVL-SW", "B02-LVL-REF", "B05-CTX-TREND"]}
EMA_STATES = ("transition", "weakening", "established", "aligned", "consolidation")


def sha(f):
    return hashlib.sha256((ROOT / f).read_bytes()).hexdigest()


def open_lock(cfg):
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    bad = [f for f, h in spec["files"].items() if sha(f) != h]
    if bad or hashlib.sha256(SPEC.read_bytes()).hexdigest() != (ROOT / "results/lab5_stage2_spec.sha256").read_text().split()[0]:
        raise SystemExit(f"Refused: frozen files changed since the spec: {bad}")
    spec["runner"] = {f: sha(f) for f in RUNNER}
    p = ROOT / cfg["lock.frozen_spec"]
    p.write_text(json.dumps(spec, indent=1) + "\n", encoding="utf-8")
    (ROOT / cfg["lock.frozen_hash"]).write_text(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {cfg['lock.frozen_spec']}\n")
    print("outcome guard spec written:", cfg["lock.frozen_spec"])


# ------------------------------------------------------------------ data
def load(cfg, sess, reserved):
    rt = {k: cfg["costs.etf.sides_per_round_trip"] * cfg[f"costs.etf.{k}_per_share_side"] for k in ("base", "stress")}
    evs, q4, majors = [], [], {}
    for sym in cfg["instruments.primary"]:
        bars = data.build_bars(cfg, data.load_minutes(cfg, sym), sess)
        stt = states_for(cfg, bars, sess)
        for sid in (cfg[f"a2.definitions.{k}"] for k in ("primary", "robust1", "robust2")):
            e = pd.read_parquet(CACHE / f"events_{sym}_{sid}.parquet").reset_index(drop=True)
            e.index = [f"{sym}:{sid}:{i}" for i in range(len(e))]
            e = e[~e["gap_through"]]
            j, d = e["j"].to_numpy(), e["d"].to_numpy()
            e["o60"] = an.o60(cfg, bars["15m"], j, d, "real")
            lv = e["fam"].isin(["SW", "REF", "STR"]) & ~e["invalid_at_t"]
            ps = an.passage(cfg, bars["1m"], e.loc[lv, "end"].to_numpy(), e.loc[lv, "d"].to_numpy(),
                            e.loc[lv, "stop"].to_numpy(), e.loc[lv, "target"].to_numpy(), "real")
            ps.index = e.index[lv]
            e = e.join(ps)
            for c in ("base", "stress"):
                e[f"cost_{c}_atr"] = rt[c] / e["atr15"]
                e[f"cost_{c}_R"] = rt[c] / e["risk"]                     # risk from the actual fill
            if sid == cfg["a2.definitions.primary"]:
                e = e.join(ema_feats(stt, e["end1"].to_numpy(), e["d"].to_numpy(), e.index))
                # model outcomes from t1 (after the lower-timeframe window)
                e["o60_t1"] = an.o60(cfg, bars["15m"], np.minimum(e["j1"].to_numpy(), len(bars["15m"]) - 1), d, "real")
                lvr = e["fam"].isin(["SW", "REF"]) & ~e["placebo"] & ~e["invalid_at_t"]
                p1 = an.passage(cfg, bars["1m"], e.loc[lvr, "end1"].to_numpy(), e.loc[lvr, "d"].to_numpy(),
                                e.loc[lvr, "stop"].to_numpy(), e.loc[lvr, "target"].to_numpy(), "real")
                p1.index = e.index[lvr]
                e = e.join(p1.add_suffix("_t1"))
                e["cost_stress_R_t1"] = rt["stress"] / e["risk_t1"]
                rows, mj = q4_events(cfg, sym, bars, stt, st.detect(cfg, bars, sid)["major"], reserved)
                q4.append(rows); majors[sym] = mj
            evs.append(e)
    return pd.concat(evs), pd.concat(q4), majors


def ema_feats(stt, ends, d, index):
    cols = {}
    dirs = {}
    for tf in ("15m", "1h"):
        s = stt[tf]
        e = pd.DatetimeIndex(s["end"]).as_unit("ns").asi8
        k = np.maximum(np.searchsorted(e, ends, "right") - 1, 0)
        lab = s["state"].to_numpy()[k]
        ok = ~np.isin(lab, ["warmup", "unavailable"]) & ~s["excluded_primary"].to_numpy()[k]
        rel = np.sign(s["dir"].to_numpy()[k] * d)
        dirs[tf] = np.where(ok, s["dir"].to_numpy()[k], 0)
        cols[f"ema_{tf}_na"] = (~ok).astype(float)
        for x in EMA_STATES:
            if x == "consolidation":
                cols[f"ema_{tf}_{x}"] = (ok & (lab == x)).astype(float)
            else:
                cols[f"ema_{tf}_{x}_with"] = (ok & (lab == x) & (rel > 0)).astype(float)
                cols[f"ema_{tf}_{x}_against"] = (ok & (lab == x) & (rel < 0)).astype(float)
    cols["ema_opposing"] = ((dirs["15m"] * dirs["1h"]) < 0).astype(float)
    return pd.DataFrame(cols, index=index)


def q4_events(cfg, sym, bars, stt, major, reserved):
    """15m EMA initial transitions and matched non-transition 15m closes; hit = a confirmed 1h swing in
    the transition's direction (bull: swing low) with confirmation after t and within the next 4
    completed 1h bars. Pivots confirmed at or before t do not count."""
    b15, b1 = bars["15m"], bars["1h"]
    s = stt["15m"]
    end = pd.DatetimeIndex(b15["end"]).as_unit("ns").asi8
    e1 = pd.DatetimeIndex(b1["end"]).as_unit("ns").asi8
    ok = ~s["state"].isin(["warmup", "unavailable"]).to_numpy() & ~s["excluded_primary"].to_numpy()
    ok &= ~pd.DatetimeIndex(b15["session"]).isin(reserved)
    eps = pd.DataFrame(s.attrs["episodes"])
    eps = eps[eps["initial"].notna()]
    ti = eps["initial"].astype(int).to_numpy()
    keep = ok[ti]
    ti, dirs = ti[keep], eps["dir"].to_numpy()[keep]
    is_tr = np.zeros(len(end), bool); is_tr[ti] = True
    ci = np.flatnonzero(ok & ~is_tr)
    rows = pd.DataFrame({"j": np.r_[ti, ci], "d": np.r_[dirs, np.zeros(len(ci), int)], "event": np.r_[np.ones(len(ti)), np.zeros(len(ci))]})
    t = end[rows["j"]]
    w = cfg["a2.q4.window_1h_bars"]
    k = np.searchsorted(e1, t, "right") + w - 1
    rows["w_end"] = np.where(k < len(e1), e1[np.minimum(k, len(e1) - 1)], np.iinfo(np.int64).max)
    rows = rows[k < len(e1)]
    tt = pd.to_datetime(end[rows["j"]], utc=True).tz_convert(cfg["lock.tz"])
    rows["instrument"] = sym
    rows["tod_bucket"] = ((tt.hour * 60 + tt.minute) - 570) // cfg["controls.tod_bucket_min"]
    rows["year"] = tt.year
    rows["year_band"] = (tt.year - cfg["a2.matching.first_year"]) // cfg["a2.matching.year_band"]
    rows["session"] = pd.DatetimeIndex(b15["session"].to_numpy()[rows["j"]])
    atr = b15["atr"].to_numpy(float)
    nlb = cfg["controls.atr_pct_lookback_sessions"] * 26
    rows["atr_bin"] = [min(int((atr[max(0, a - nlb):a] < atr[a]).mean() * 100) // cfg["controls.atr_pct_bin"], 4) for a in rows["j"]]
    rows["t"] = end[rows["j"]]
    rows.index = [f"{sym}:q4:{i}" for i in range(len(rows))]
    return rows, (major["c"].to_numpy(), major["type"].to_numpy(), major["e"].to_numpy())


def q4_hits(cfg, rows, major, d):
    an.guard(cfg, "real")
    c, typ, ex = major
    order = np.argsort(c)
    c, typ, ex = c[order], typ[order], ex[order]
    t, we = rows["t"].to_numpy(), rows["w_end"].to_numpy()
    hit = np.zeros(len(rows)); new = np.zeros(len(rows))
    for i in range(len(rows)):
        a, z = np.searchsorted(c, t[i], "right"), np.searchsorted(c, we[i], "right")
        m = typ[a:z] == -d[i]                                  # bullish -> swing low (type -1)
        if m.any():
            hit[i] = 1
            new[i] = float(np.any(ex[a:z][m] > t[i]))
    return hit, new


# ------------------------------------------------------------------ test helpers
def boot(cfg, x, blocks, alpha):
    r = sa.block_bootstrap_t(np.asarray(x, float), blocks, cfg["stats.bootstrap.reps"], cfg["stats.bootstrap.seed"], alpha)
    r["mde"] = (Z(1 - alpha / 2) + Z(cfg["power.target_power"])) * r["se"]
    return r


def matched_delta(cfg, evs, pool, y):
    pr = mt.match(evs, pool, KEYS, cfg["controls.per_event"], cfg["stats.bootstrap.seed"])
    yc = pool[y]
    pr = pr[yc.reindex(pr["control"]).notna().to_numpy()]
    dl = an.delta(pr, evs[y], yc)
    return dl, pr


def summarise(cfg, name, evs, pool, y, cost_col, B, alpha, powered=None, extra=None):
    dl, pr = matched_delta(cfg, evs, pool, y)
    if len(dl) < 2:
        return {"test": name, "n_events": int(len(dl)), "note": "too few matched events"}
    ev = evs.loc[dl.index]
    blocks = an.week_block(ev["session"], 2 if B else 1)
    r = boot(cfg, dl.to_numpy(), blocks, alpha)
    M = cfg["power.delta_cost_multiple"] * float(ev[cost_col].mean())
    gross = float(ev[y].mean())
    base = ev[cost_col.replace("stress", "base")]
    out = {"test": name, "n_events": int(len(dl)), "n_controls": int(len(pr)), "n_unique_controls": int(pr["control"].nunique()),
           "delta": r["mean"], "ci": r["ci"], "ci_level": 1 - alpha, "p_raw": r["p"], "se": r["se"], "mde": r["mde"],
           "margin": M, "units": "R" if B else "ATR15",
           "gross_event_mean": gross, "control_mean": float(gross - r["mean"]),
           "V_base": float((ev[y] - base).mean()), "V_2x_base": float((ev[y] - 2 * base).mean())}
    if B:
        out["status_counts"] = ev["status"].value_counts().to_dict()
        out["mfe_R_median"], out["mae_R_median"] = float(ev["mfe_R"].median()), float(ev["mae_R"].median())
        out["unresolved_share"] = float((ev["status"] == "unresolved").mean())
    if extra:
        out.update(extra(ev, dl))
    return out, dl, ev


def split_est(cfg, dl, ev, col, vals, B):
    o = {}
    for v in vals:
        m = (ev[col] == v).to_numpy()
        if m.sum() > 10:
            r = boot(cfg, dl.to_numpy()[m], an.week_block(ev["session"][m], 2 if B else 1), 0.05)
            o[str(v)] = {"n": int(m.sum()), "delta": r["mean"], "ci95": r["ci"]}
    return o


def by_year(dl, ev):
    return {int(y): round(float(dl[ev["year"] == y].mean()), 4) for y in sorted(ev["year"].unique())}


def ctx_test(cfg, dl, ev, col, B, alpha, cost_col):
    w, c = (ev[col] == "with").to_numpy(), (ev[col] == "counter").to_numpy()
    m = w | c
    n, nw, nc = m.sum(), w.sum(), c.sum()
    x = np.where(w, dl.to_numpy() * n / nw, -dl.to_numpy() * n / nc)[m]       # mean(x) = mean_with - mean_counter
    r = boot(cfg, x, an.week_block(ev["session"][m], 2 if B else 1), alpha)
    M = cfg["power.delta_cost_multiple"] * float(ev.loc[m, cost_col].mean())
    return {"n_with": int(nw), "n_counter": int(nc), "delta_with_minus_counter": r["mean"], "ci": r["ci"], "ci_level": 1 - alpha,
            "p_raw": r["p"], "se": r["se"], "mde": r["mde"], "margin": M, "units": "R" if B else "ATR15",
            "with_mean": float(dl.to_numpy()[w].mean()), "counter_mean": float(dl.to_numpy()[c].mean())}


# ------------------------------------------------------------------ models (estimation only)
def design(e, which):
    f = pd.DataFrame(index=e.index)
    f["ref"] = (e["fam"] == "REF").astype(float); f["d"] = e["d"]; f["zone"] = e["zone_size"]
    f["age"] = np.log1p(e["age_bars"]); f["tod"] = e["tod_bucket"]; f["atrp"] = e["atr_pct"]
    f["qqq"] = (e["instrument"] == "QQQ").astype(float); f["ext"] = e["external"].astype(float)
    f["prot"] = e["protected"].astype(float); f["gap"] = e["gap_state"] * e["d"]; f["reg"] = e["regime"] * e["d"]
    if which in ("M1", "M3"):
        f["ltf"] = e["ltf_break"].astype(float); f["with1h"] = (e["ctx_1h"] == "with").astype(float)
        f["counter1h"] = (e["ctx_1h"] == "counter").astype(float); f["rev"] = e["reversal_1h"].astype(float)
        f["s4"] = e["state_4h"] * e["d"]
    if which in ("M2", "M3"):
        for c in [c for c in e.columns if c.startswith("ema_")]:
            f[c] = e[c]
    return f.to_numpy(float)


def models(cfg, e, y, cost, B):
    yrs = cfg["a2.models.walk_forward_test_years"]
    rank = pd.factorize(pd.DatetimeIndex(e["session"]), sort=True)[0]
    year = e["year"].to_numpy()
    yy, cc = e[y].to_numpy(float), e[cost].to_numpy(float)
    preds = {m: sa.walk_forward(design(e, m), yy, year, rank, yrs, cfg["a2.models.purge_sessions"],
                                cfg["a2.models.ridge_alphas"], cfg["a2.models.inner_folds"]) for m in ("M0", "M1", "M2", "M3")}
    ok = ~np.isnan(preds["M0"])
    net = {m: sa.policy_net(preds[m][ok], yy[ok], cc[ok]) for m in preds}
    sess = rank[ok]
    out = {"n_scored": int(ok.sum()), "units": "R" if B else "ATR15",
           "net_per_event": {m: float(v.mean()) for m, v in net.items()},
           "trade_share": {m: float((preds[m][ok] > cc[ok]).mean()) for m in preds}}
    for m in ("M1", "M2", "M3"):
        dv = net[m] - net["M0"]
        out[f"{m}_minus_M0"] = {"mean": float(dv.mean()), "ci95": sa.cluster_ci(lambda ix: dv[ix].mean(), sess,
                                cfg["a2.models.cluster_bootstrap_reps"], cfg["stats.bootstrap.seed"]),
                                "by_year": {int(t): round(float(dv[year[ok] == t].mean()), 4) for t in yrs}}
    out["margin_one_stress_round_trip"] = float(cc[ok].mean())
    return out


def q5(cfg, e):
    r = e[e["status_t1"].isin(["stop", "target"]) & ~e["ambiguous_t1"].astype(bool)]
    y = (r["status_t1"] == "target").to_numpy(float)
    yrs = cfg["a2.models.walk_forward_test_years"]
    rank = pd.factorize(pd.DatetimeIndex(r["session"]), sort=True)[0]
    year = r["year"].to_numpy()
    p1 = sa.walk_forward(design(r, "M1"), y, year, rank, yrs, cfg["a2.models.purge_sessions"], cfg["a2.models.ridge_alphas"], 3)
    p3 = sa.walk_forward(design(r, "M3"), y, year, rank, yrs, cfg["a2.models.purge_sessions"], cfg["a2.models.ridge_alphas"], 3)
    ok = ~np.isnan(p1)
    yy, a1, a3 = y[ok].astype(bool), p1[ok], p3[ok]
    d = sa.auc(yy, a3) - sa.auc(yy, a1)
    ci = sa.cluster_ci(lambda ix: sa.auc(yy[ix], a3[ix]) - sa.auc(yy[ix], a1[ix]), rank[ok],
                       cfg["a2.models.cluster_bootstrap_reps"], cfg["stats.bootstrap.seed"])
    return {"n_resolved_scored": int(ok.sum()), "unresolved_or_ambiguous_excluded": int(len(e) - len(r)),
            "auc_structure": sa.auc(yy, a1), "auc_structure_plus_ema": sa.auc(yy, a3), "delta_auc": d, "ci95": ci,
            "margin": cfg["a2.q5.margin_auc"], "target_rate": float(yy.mean())}


# ------------------------------------------------------------------ analysis
def analyse(cfg, ev, q4, majors) -> dict:
    sid0, sid1, sid2 = (cfg[f"a2.definitions.{k}"] for k in ("primary", "robust1", "robust2"))
    fa = {k: cfg[f"ledgers.{k}.holm_split.P"] for k in "AB"}
    alpha_conf = {k: fa[k] / len(CONF[k]) for k in "AB"}
    res = {"confirmatory": {}, "tier2": {}, "estimates": {}, "descriptive": {}}
    keep = {}

    def lvl(sid, fam, B, placebo):
        e = ev[(ev["definition"] == sid) & (ev["fam"] == fam) & (ev["placebo"] == placebo)]
        if B:
            e = e[~e["invalid_at_t"] & e["status"].isin(["stop", "target", "unresolved"]) & ~e["ambiguous"].fillna(False).astype(bool)]
        return e

    def run_level(sid, fam, B, alpha, name):
        y, cc = ("R", "cost_stress_R") if B else ("o60", "cost_stress_atr")
        return summarise(cfg, name, lvl(sid, fam, B, False), lvl(sid, fam, B, True), y, cc, B, alpha)

    # level tests (confirmatory: A02, B01, B02; estimate: A01)
    for name, fam, B in (("A01-LVL-SW", "SW", False), ("A02-LVL-REF", "REF", False), ("B01-LVL-SW", "SW", True), ("B02-LVL-REF", "REF", True)):
        led_k = name[0]
        conf = name in CONF[led_k]
        out, dl, e = run_level(sid0, fam, B, alpha_conf[led_k] if conf else 0.05, name)
        out["by_instrument"] = split_est(cfg, dl, e, "instrument", ["SPY", "QQQ"], B)
        out["by_direction"] = split_est(cfg, dl, e, "d", [1, -1], B)
        out["by_year"] = by_year(dl, e)
        (res["confirmatory"] if conf else res["estimates"])[name] = out
        keep[name] = (dl, e)
        if conf:                                               # Tier 2: robust definitions and regime
            for tag, sid in (("robust1", sid1), ("robust2", sid2)):
                o2, _, _ = run_level(sid, fam, B, 0.05, f"{name}:{tag}")
                res["tier2"][f"{name}:{tag}"] = {k: o2[k] for k in ("n_events", "delta", "ci", "p_raw")}
            up, dn = (e["regime"] == 1).to_numpy(), (e["regime"] == -1).to_numpy()
            m = up | dn
            x = np.where(up, dl.to_numpy() * m.sum() / up.sum(), -dl.to_numpy() * m.sum() / dn.sum())[m]
            r = boot(cfg, x, an.week_block(e["session"][m], 2 if B else 1), 0.05)
            res["tier2"][f"{name}:regime"] = {"n_events": int(m.sum()), "delta": r["mean"], "ci": r["ci"], "p_raw": r["p"]}
    # context tests (confirmatory: A06, B05)
    for name, B, col in (("A06-CTX-TREND", False, "ctx_1h"), ("B05-CTX-TREND", True, "ctx_4h")):
        a, b = keep["A01-LVL-SW" if not B else "B01-LVL-SW"], keep["A02-LVL-REF" if not B else "B02-LVL-REF"]
        dl, e = pd.concat([a[0], b[0]]), pd.concat([a[1], b[1]])
        out = ctx_test(cfg, dl, e, col, B, alpha_conf[name[0]], "cost_stress_R" if B else "cost_stress_atr")
        out["n_events"] = out["n_with"] + out["n_counter"]
        res["confirmatory"][name] = out
    # Q4 (confirmatory: A09): each control is evaluated in its event's direction
    parts = []
    for sym in cfg["instruments.primary"]:
        part = q4[q4["instrument"] == sym]
        evp, pool = part[part["event"] == 1], part[part["event"] == 0]
        pr = mt.match(evp, pool, ["instrument", "tod_bucket", "year_band", "atr_bin"], cfg["controls.per_event"],
                      cfg["stats.bootstrap.seed"])
        hit_e, new_e = q4_hits(cfg, evp, majors[sym], evp["d"].to_numpy())
        cdir = evp["d"].reindex(pr["event"]).to_numpy()
        hit_c, _ = q4_hits(cfg, pool.loc[pr["control"]], majors[sym], cdir)
        ce = pd.Series(hit_c).groupby(pr["event"].to_numpy()).mean()
        he = pd.Series(hit_e, index=evp.index).reindex(ce.index)
        parts.append(pd.DataFrame({"delta": he - ce.to_numpy(), "hit": he, "ctrl": ce.to_numpy(),
                                   "new": pd.Series(new_e, index=evp.index).reindex(ce.index)}).join(evp))
    q = pd.concat(parts)
    r = boot(cfg, q["delta"].to_numpy(), an.week_block(q["session"]), alpha_conf["A"])
    res["confirmatory"]["A09-EMA-Q4"] = {
        "n_events": int(len(q)), "n_controls": int(len(q)) * cfg["controls.per_event"], "delta": r["mean"], "ci": r["ci"],
        "ci_level": 1 - alpha_conf["A"], "p_raw": r["p"], "se": r["se"], "mde": r["mde"],
        "margin": cfg["a2.q4.margin_risk_difference"], "units": "risk difference",
        "event_hit_rate": float(q["hit"].mean()), "control_hit_rate": float(q["ctrl"].mean()),
        "new_extreme_share_of_event_hits": float(q.loc[q["hit"] == 1, "new"].mean()),
        "by_direction": split_est(cfg, q["delta"], q, "d", [1, -1], False),
        "by_instrument": split_est(cfg, q["delta"], q, "instrument", ["SPY", "QQQ"], False),
        "by_year": by_year(q["delta"], q), "economic": "not applicable (structural timing, no trade)"}
    # Holm within each ledger's pooled family over its confirmatory tests; verdicts
    for k in "AB":
        ps = {t: res["confirmatory"][t]["p_raw"] for t in CONF[k]}
        adj = an.holm_adjusted(ps)
        for t in CONF[k]:
            o = res["confirmatory"][t]
            est = o.get("delta", o.get("delta_with_minus_counter"))
            o["p_holm"] = adj[t]
            o["passed"] = adj[t] < fa[k]
            o["verdict"] = an.verdict(True, o["passed"], o["ci"][0], o["ci"][1], est, o["margin"])
    t2p = {k: v["p_raw"] for k, v in res["tier2"].items()}
    by = lg.benjamini_yekutieli(np.array(list(t2p.values())), cfg["ledgers.exploratory_fdr"])
    for (k, _), rej in zip(t2p.items(), by):
        res["tier2"][k]["by_fdr_pass"] = bool(rej)
    # estimates: structure tests, models, Q5
    maj = ev[(ev["definition"] == sid0) & (ev["fam"] == "STR") & (ev["src"] == "major")]
    inn = ev[(ev["definition"] == sid0) & (ev["fam"] == "STR") & (ev["src"] == "internal")]
    for name, a, b, B in (("A03-STR-EXT", maj[maj.kind == "BRK"], inn[inn.kind == "BRK"], False),
                          ("A04-STR-BOS", maj[maj.kind == "BOS"], maj[maj.kind == "BOS_near"], False),
                          ("A05-STR-CHOCH", maj[maj.kind == "CHoCH"], maj[maj.kind == "CHoCH_near"], False),
                          ("B03-STR-EXT", maj[maj.kind == "BRK"], inn[inn.kind == "BRK"], True),
                          ("B04-STR-CHOCH", maj[maj.kind == "CHoCH"], maj[maj.kind == "CHoCH_near"], True)):
        if B:
            f = lambda x: x[~x["invalid_at_t"] & x["status"].isin(["stop", "target", "unresolved"]) & ~x["ambiguous"].fillna(False).astype(bool)]
            a, b = f(a), f(b)
        o = summarise(cfg, name, a, b, "R" if B else "o60", "cost_stress_R" if B else "cost_stress_atr", B, 0.05)
        res["estimates"][name] = o[0] if isinstance(o, tuple) else o
    real = ev[(ev["definition"] == sid0) & ev["fam"].isin(["SW", "REF"]) & ~ev["placebo"]]
    ea = real[real["t1_same_session"] & real["o60_t1"].notna()]
    eb = real[real["status_t1"].isin(["stop", "target", "unresolved"]) & ~real["ambiguous_t1"].fillna(False).astype(bool)]
    res["estimates"]["models_A_60min"] = models(cfg, ea, "o60_t1", "cost_stress_atr", False)
    res["estimates"]["models_B_5session"] = models(cfg, eb, "R_t1", "cost_stress_R_t1", True)
    res["estimates"]["B07-EMA-Q5"] = q5(cfg, real[~real["invalid_at_t"] & real["status_t1"].notna()])
    res["descriptive"]["note"] = ("Estimates are not confirmatory, whatever their size. Swing vs reference, SPY vs QQQ, "
                                  "bullish vs bearish and intraday vs multi-session splits are in each test's entries.")
    return res


# ------------------------------------------------------------------ main
def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    c5.check_rules_hash()
    cfg = c5.load()
    if "--open-lock" in argv:
        open_lock(cfg)
        return 0
    led = json.loads(LEDGER.read_text(encoding="utf-8"))
    a2 = led["amendment_a2"]
    if a2.get("outcome_run"):
        raise SystemExit("Refused: the A2 development outcome run has already been made once.")
    fz = json.loads((ROOT / cfg["lock.frozen_spec"]).read_text(encoding="utf-8"))
    if any(sha(f) != h for f, h in {**fz["files"], **fz["runner"]}.items()):
        raise SystemExit("Refused: a frozen file or the runner changed since the lock was opened.")
    a2["outcome_run"] = {"started": pd.Timestamp.now("UTC").isoformat(), "spec_sha256": (ROOT / cfg["lock.frozen_hash"]).read_text().split()[0]}
    LEDGER.write_text(json.dumps(led, indent=1) + "\n", encoding="utf-8")

    sess = data.dev_sessions(cfg)
    manifest = json.loads((ROOT / cfg["replay.manifest"]).read_text(encoding="utf-8"))   # sealed: script only
    reserved = rx.reserved_sessions(manifest, sess.index, cfg["replay_exclusion.buffer_sessions"])
    ev, q4, majors = load(cfg, sess, reserved)
    res = analyse(cfg, ev, q4, majors)
    OUT.write_text(json.dumps(res, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x)) + "\n", encoding="utf-8")
    led = json.loads(LEDGER.read_text(encoding="utf-8"))
    led["amendment_a2"]["outcome_run"]["finished"] = pd.Timestamp.now("UTC").isoformat()
    led["amendment_a2"]["outcome_run"]["results"] = "results/lab5_a2_results.json"
    led["amendment_a2"]["outcome_run"]["verdicts"] = {t: res["confirmatory"][t]["verdict"] for t in sum(CONF.values(), [])}
    LEDGER.write_text(json.dumps(led, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({t: {k: res["confirmatory"][t].get(k) for k in ("n_events", "delta", "delta_with_minus_counter", "ci", "p_raw", "p_holm", "margin", "verdict")}
                      for t in res["confirmatory"]}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
