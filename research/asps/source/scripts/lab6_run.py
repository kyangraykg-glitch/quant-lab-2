"""Lab 6: Phase D (discovery) and, only if its frozen gate passes, Phase S (minimal strategy).
Rules: docs/rules_lab6.md; parameters: config/lab6.yaml. Exploratory (2016-2024 already examined).

  python scripts/lab6_run.py --freeze   record the spec hashes (refused once a run exists)
  python scripts/lab6_run.py            the single run (refused if the spec changed or a run exists)

Writes results/lab6_results.json, results/lab6_ledger.json and, if a variant passes,
results/lab6_candidate.json."""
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
from lab6 import features as F  # noqa: E402

ROOT = c5.ROOT
SPEC_FILES = ["config/lab6.yaml", "docs/rules_lab6.md", "lab6/features.py", "scripts/lab6_run.py"]
SPEC = ROOT / "results" / "lab6_spec.sha256"
LEDGER = ROOT / "results" / "lab6_ledger.json"
OUT = ROOT / "results" / "lab6_results.json"
CAND = ROOT / "results" / "lab6_candidate.json"
HZ = ["H1", "H2", "H3"]
WEEK = pd.Timedelta(days=7).value


def sha(f):
    return hashlib.sha256((ROOT / f).read_bytes()).hexdigest()


def load_c6():
    return yaml.safe_load((ROOT / "config" / "lab6.yaml").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ panel
def build(c6, cfg):
    sess = data.dev_sessions(cfg)
    reserved = pd.DatetimeIndex([])
    if c6["data"]["exclude_replay_reserved"]:
        manifest = json.loads((ROOT / cfg["replay.manifest"]).read_text(encoding="utf-8"))   # sealed: script only
        reserved = rx.reserved_sessions(manifest, sess.index, cfg["replay_exclusion.buffer_sessions"])
    parts, m1 = [], {}
    for sym in c6["data"]["instruments"]:
        bars = data.build_bars(cfg, data.load_minutes(cfg, sym), sess)
        p = F.features(c6, cfg, sym, bars, sess)
        p = p.join(F.labels(c6, bars, p))
        p = p[~p["session"].isin(reserved) & ~p["last_of_session"]]
        p = p.dropna(subset=F.BASE + F.FEATS)
        parts.append(p)
        m = bars["1m"]
        m1[sym] = {k: m[k].to_numpy(float) for k in ("open", "high", "low", "close")}
        m1[sym]["t"] = F._ns(m.index)
    P = pd.concat(parts, ignore_index=True)
    P["year"] = pd.DatetimeIndex(pd.to_datetime(P["t"], utc=True)).tz_convert(cfg["lock.tz"]).year
    P["week"] = (P["t"] - P["t"].min()) // WEEK
    return P, m1, {"reserved_sessions_excluded": int(len(reserved))}


# ------------------------------------------------------------------ models
def wf(c6, P, cols, ycol, endcol):
    mc = c6["model"]
    X, y = P[cols].to_numpy(float), P[ycol].to_numpy(float)
    yr, t, lend = P["year"].to_numpy(), P["t"].to_numpy(), P[endcol].to_numpy()
    pred, lo, hi = (np.full(len(y), np.nan) for _ in range(3))
    for ty in mc["test_years"]:
        te = yr == ty
        if not te.any():
            continue
        tr = (yr < ty) & (lend < t[te].min())
        ql, qh = np.quantile(X[tr], mc["winsor_features"], axis=0)
        Xtr, Xte = np.clip(X[tr], ql, qh), np.clip(X[te], ql, qh)
        a, b = np.quantile(y[tr], mc["winsor_label"])
        ytr = np.clip(y[tr], a, b)
        lams = [l * tr.sum() for l in mc["lambda_per_obs"]]
        lam = sa._inner_lambda(Xtr, ytr, yr[tr], lams, mc["inner_folds"])
        f = sa._ridge(Xtr, ytr, lam)
        pin = f(Xtr)
        pred[te] = f(Xte)
        lo[te], hi[te] = np.quantile(pin, mc["decile"]), np.quantile(pin, 1 - mc["decile"])
    return pred, lo, hi


def yr_rank(v, yr):
    return pd.Series(v).groupby(yr).rank(pct=True).to_numpy()


def _corr_from(S):
    n, sx, sy, sxy, sxx, syy = S
    return (n * sxy - sx * sy) / np.sqrt((n * sxx - sx ** 2) * (n * syy - sy ** 2))


def _sums(x, y, g, W):
    cols = [np.ones_like(x), x, y, x * y, x * x, y * y]
    return np.stack([np.bincount(g, weights=c, minlength=W) for c in cols])          # (6, W)


def dic_boot(rF, rB, ry, blocks, reps, seed, alpha):
    """Delta IC (Pearson on ranks) and its block-bootstrap percentile interval."""
    g = pd.factorize(blocks)[0]
    W = g.max() + 1
    sF, sB = _sums(rF, ry, g, W), _sums(rB, ry, g, W)
    obs = _corr_from(sF.sum(1)) - _corr_from(sB.sum(1))
    rng = np.random.default_rng(seed)
    cnt = np.stack([np.bincount(rng.integers(0, W, W), minlength=W) for _ in range(reps)]).astype(float)
    bF, bB = cnt @ sF.T, cnt @ sB.T                                                    # (reps, 6)
    d = _corr_from(bF.T) - _corr_from(bB.T)
    return float(obs), [float(np.quantile(d, alpha / 2)), float(np.quantile(d, 1 - alpha / 2))]


def ic(r1, ry):
    return float(np.corrcoef(r1, ry)[0, 1])


def boot_diff(y, a_mask, b_mask, blocks, reps, seed):
    """mean(y | a) - mean(y | b), 95% block-bootstrap percentile interval."""
    g = pd.factorize(blocks)[0]
    W = g.max() + 1
    S = np.stack([np.bincount(g, weights=w, minlength=W) for w in (y * a_mask, a_mask * 1.0, y * b_mask, b_mask * 1.0)])
    rng = np.random.default_rng(seed)
    cnt = np.stack([np.bincount(rng.integers(0, W, W), minlength=W) for _ in range(reps)]).astype(float)
    B = cnt @ S.T
    d = B[:, 0] / B[:, 1] - B[:, 2] / B[:, 3]
    tot = S.sum(1)
    return float(tot[0] / tot[1] - tot[2] / tot[3]), [float(np.nanquantile(d, 0.025)), float(np.nanquantile(d, 0.975))]


def spread(y, pred, lo, hi):
    L, S = pred >= hi, pred <= lo
    if not L.any() or not S.any():
        return float("nan"), L, S
    return float(0.5 * (y[L].mean() - y[S].mean())), L, S


# ------------------------------------------------------------------ Phase D
def phase_d(c6, P):
    g = c6["gate"]
    alpha = g["family_alpha"] / g["n_horizons"]
    out, preds = {}, {}
    for h in HZ:
        D = P[P[f"y_{h}"].notna()].reset_index(drop=True)
        D = D[D["year"] <= max(c6["model"]["test_years"])]
        y, end = f"y_{h}", f"end_{h}"
        pB, loB, hiB = wf(c6, D, F.BASE, y, end)
        pF, loF, hiF = wf(c6, D, F.BASE + F.FEATS, y, end)
        oos = ~np.isnan(pF)
        O = D[oos].reset_index(drop=True)
        pB, loB, hiB, pF, loF, hiF = (v[oos] for v in (pB, loB, hiB, pF, loF, hiF))
        yy, yrs = O[y].to_numpy(float), O["year"].to_numpy()
        blocks = O["week"].to_numpy() // g["block_weeks"][h]
        rF, rB, ry = yr_rank(pF, yrs), yr_rank(pB, yrs), yr_rank(yy, yrs)
        d, ci = dic_boot(rF, rB, ry, blocks, g["boot_reps"], g["seed"], alpha)
        by_year = {int(k): ic(rF[yrs == k], ry[yrs == k]) - ic(rB[yrs == k], ry[yrs == k]) for k in np.unique(yrs)}
        inst = O["instrument"].to_numpy()
        by_inst = {s: ic(rF[inst == s], ry[inst == s]) - ic(rB[inst == s], ry[inst == s]) for s in np.unique(inst)}
        GF, LF, SF = spread(yy, pF, loF, hiF)
        GB, _, _ = spread(yy, pB, loB, hiB)
        cbar = float(O["cost_stress"].to_numpy()[LF | SF].mean())
        a = d > 0 and ci[0] > 0
        b = sum(v > 0 for v in by_year.values()) >= g["min_years_positive"] and all(v > 0 for v in by_inst.values())
        c = (GF - GB) >= g["cost_multiple"] * cbar and GF >= g["cost_multiple"] * cbar
        allm = np.ones(len(yy), bool)
        long_side = boot_diff(yy, LF, allm, blocks, g["boot_reps"], g["seed"] + 1)
        short_side = boot_diff(yy, allm, SF, blocks, g["boot_reps"], g["seed"] + 2)
        # one-bar delay: same predictions, delayed labels
        dm = O[f"y_{h}_d"].notna().to_numpy()
        yd = O[f"y_{h}_d"].to_numpy(float)[dm]
        rFd, rBd, ryd = yr_rank(pF[dm], yrs[dm]), yr_rank(pB[dm], yrs[dm]), yr_rank(yd, yrs[dm])
        dd, cid = dic_boot(rFd, rBd, ryd, blocks[dm], g["boot_reps"], g["seed"] + 3, 0.05)
        GFd, _, _ = spread(yd, pF[dm], loF[dm], hiF[dm])
        GBd, _, _ = spread(yd, pB[dm], loB[dm], hiB[dm])
        # per-feature descriptive estimates (baseline + one feature)
        per = {}
        for k, fcol in enumerate(F.FEATS):
            pf, _, _ = wf(c6, D, F.BASE + [fcol], y, end)
            rf = yr_rank(pf[oos], yrs)
            dv, cv = dic_boot(rf, rB, ry, blocks, g["boot_reps"], g["seed"] + 10 + k, 0.05)
            per[fcol] = {"dIC": dv, "ci95": cv}
        out[h] = {"n_oos": int(len(O)), "n_weeks": int(len(np.unique(O["week"]))),
                  "IC_F": ic(rF, ry), "IC_B": ic(rB, ry), "dIC": d, "ci": ci, "ci_level": 1 - alpha,
                  "dIC_by_year": by_year, "dIC_by_instrument": by_inst,
                  "G_F": GF, "G_B": GB, "G_F_minus_G_B": GF - GB, "cbar_stress": cbar, "n_long": int(LF.sum()), "n_short": int(SF.sum()),
                  "long_side_F": long_side, "short_side_F": short_side, "mean_y_all": float(yy.mean()),
                  "delay": {"dIC": dd, "ci95": cid, "G_F": GFd, "G_B": GBd},
                  "per_feature": per,
                  "gate": {"a_interval_above_0": bool(a), "b_years_and_instruments": bool(b), "c_spread_vs_cost": bool(c),
                           "pass": bool(a and b and c)}}
        preds[h] = (O, pF, loF, hiF, pB, loB, hiB)
    return out, preds


# ------------------------------------------------------------------ Phase S
def _run(c6, O, sig, h, m1, res_v):
    """sig: +1/-1/0 per row; res_v[d] = (R gross, exit time) per row. One open position per
    instrument; a signal while a position is open is ignored."""
    t, inst = O["t"].to_numpy(), O["instrument"].to_numpy()
    rows = []
    for sym in np.unique(inst):
        idx = np.flatnonzero((inst == sym) & (sig != 0))
        idx = idx[np.argsort(t[idx], kind="stable")]
        busy = -1
        for i in idx:
            if t[i] < busy:
                continue
            d = int(sig[i])
            R, xt = res_v[d][0][i], res_v[d][1][i]
            busy = xt
            rows.append((i, d, R, xt))
    return pd.DataFrame(rows, columns=["i", "d", "R", "xt"])


def metrics(c6, O, tr, cost="stress"):
    if not len(tr):
        return {"n": 0}
    i = tr["i"].to_numpy()
    c = O[f"cost_{cost}"].to_numpy()[i]
    net = tr["R"].to_numpy() - c
    order = np.argsort(tr["xt"].to_numpy(), kind="stable")
    eq = np.cumsum(net[order])
    dd = float(np.max(np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]))
    yrs, inst = O["year"].to_numpy()[i], O["instrument"].to_numpy()[i]
    wins, losses = net[net > 0].sum(), -net[net < 0].sum()
    return {"n": int(len(net)), "expectancy": float(net.mean()), "total_R": float(net.sum()),
            "profit_factor": float(wins / losses) if losses > 0 else float("inf"), "max_drawdown_R": dd,
            "by_year": {int(k): float(net[yrs == k].sum()) for k in np.unique(yrs)},
            "trades_by_year": {int(k): int((yrs == k).sum()) for k in np.unique(yrs)},
            "by_instrument": {s: float(net[inst == s].sum()) for s in np.unique(inst)},
            "effective_weeks": int(len(np.unique(O["week"].to_numpy()[i]))),
            "long": {"n": int((tr["d"] > 0).sum()), "expectancy": float(net[tr["d"].to_numpy() > 0].mean()) if (tr["d"] > 0).any() else None},
            "short": {"n": int((tr["d"] < 0).sum()), "expectancy": float(net[tr["d"].to_numpy() < 0].mean()) if (tr["d"] < 0).any() else None}}


def phase_s(c6, cfg, h, pred_pack, m1):
    s = c6["strategy"]
    O, pF, loF, hiF, pB, loB, hiB = pred_pack
    O = O.reset_index(drop=True)
    # exit outcomes for every OOS row and both directions, per variant
    res = {}
    e, x = O["entry"].to_numpy(int), O[f"x_{h}"].to_numpy(int)
    A, inst = O["atr"].to_numpy(float), O["instrument"].to_numpy()
    ttab = {sym: m1[sym]["t"] for sym in m1}
    for v in s["variants"]:
        res[v] = {}
        for d in (1, -1):
            R, xt = np.empty(len(O)), np.empty(len(O), np.int64)
            for k in range(len(O)):
                mm = m1[inst[k]]
                if v == "V2_time":
                    R[k], xi = d * (mm["close"][x[k]] - mm["open"][e[k]]) / A[k], x[k]
                else:
                    R[k], xi = F.sim_v1(mm, e[k], x[k], d, A[k], s["stop_atr"], s["target_atr"])
                xt[k] = ttab[inst[k]][xi] + pd.Timedelta(minutes=1).value
            res[v][d] = (R, xt)
    sigF = np.where(pF >= hiF, 1, np.where(pF <= loF, -1, 0))
    sigB = np.where(pB >= hiB, 1, np.where(pB <= loB, -1, 0))
    strata = O["instrument"].astype(str) + "|" + O["year"].astype(str) + "|" + O["tod_bucket"].astype(str)
    rng = np.random.default_rng(s["seed"])
    out = {}
    for v in s["variants"]:
        tr = _run(c6, O, sigF, h, m1, res[v])
        mS, mB = metrics(c6, O, tr, "stress"), metrics(c6, O, tr, "base")
        gross = float(tr["R"].mean()) if len(tr) else float("nan")
        inv_a = (1 / O["atr"].to_numpy()[tr["i"].to_numpy()]).mean() if len(tr) else float("nan")
        base = metrics(c6, O, _run(c6, O, sigB, h, m1, res[v]), "stress")
        rnd = []
        groups = {}
        for k, (st_, sg) in enumerate(zip(strata, sigF)):
            groups.setdefault(st_, []).append(k)
        groups = {k: np.array(vv) for k, vv in groups.items()}
        need = pd.DataFrame({"st": strata, "sg": sigF})[sigF != 0].value_counts().to_dict()
        for _ in range(s["random_runs"]):
            rs = np.zeros(len(O), int)
            for (st_, sg), cnt in need.items():
                pool = groups[st_]
                pool = pool[rs[pool] == 0]
                pick = rng.choice(pool, size=min(cnt, len(pool)), replace=False)
                rs[pick] = sg
            mr = metrics(c6, O, _run(c6, O, rs, h, m1, res[v]), "stress")
            rnd.append(mr.get("expectancy", np.nan))
        rnd = np.array(rnd)
        crit = {"expectancy_gt_0": mS.get("expectancy", -1) > 0,
                "profit_factor": mS.get("profit_factor", 0) >= s["min_profit_factor"],
                "years_positive": sum(val > 0 for val in mS.get("by_year", {}).values()) >= s["min_years_positive"],
                "both_instruments": len(mS.get("by_instrument", {})) == 2 and all(val > 0 for val in mS["by_instrument"].values()),
                "beats_random": mS.get("expectancy", -1) > float(np.nanpercentile(rnd, s["random_pct"])),
                "max_drawdown": mS.get("max_drawdown_R", 1e9) <= s["max_drawdown_R"],
                "min_trades": mS.get("n", 0) >= s["min_trades"],
                "min_effective_weeks": mS.get("effective_weeks", 0) >= s["min_effective_weeks"]}
        out[v] = {"stress": mS, "base": {k: mB[k] for k in ("expectancy", "total_R", "profit_factor", "max_drawdown_R")} if mB["n"] else {},
                  "gross_expectancy": gross,
                  "breakeven_cost_per_share_side": float(gross / inv_a / 2) if len(tr) else None,
                  "random": {"mean": float(np.nanmean(rnd)), "p95": float(np.nanpercentile(rnd, s["random_pct"])),
                             "strategy_percentile": float((rnd < mS.get("expectancy", -1)).mean() * 100)},
                  "baseline_model_strategy": {k: base.get(k) for k in ("n", "expectancy", "profit_factor", "max_drawdown_R")},
                  "trades_per_year": float(mS.get("n", 0) / len(c6["model"]["test_years"])),
                  "criteria": {k: bool(val) for k, val in crit.items()}, "pass": bool(all(crit.values()))}
    return out


# ------------------------------------------------------------------ main
def freeze():
    if LEDGER.exists() and json.loads(LEDGER.read_text()).get("phase_d"):
        raise SystemExit("Refused: Lab 6 has already run.")
    SPEC.write_text("".join(f"{sha(f)}  {f}\n" for f in SPEC_FILES), encoding="utf-8")
    print(SPEC.read_text())


def check_spec():
    want = dict(reversed(l.split("  ", 1)) for l in SPEC.read_text().splitlines() if l.strip())
    bad = [f for f in SPEC_FILES if want.get(f) != sha(f)]
    if bad:
        raise SystemExit(f"Refused: Lab 6 spec changed: {bad}")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    c5.check_rules_hash()
    if "--freeze" in argv:
        freeze()
        return 0
    check_spec()
    led = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}
    if led.get("phase_d"):
        raise SystemExit("Refused: Phase D has already been run once.")
    cfg, c6 = c5.load(), load_c6()
    led["spec_sha256"] = hashlib.sha256(SPEC.read_bytes()).hexdigest()
    led["phase_d"] = {"started": pd.Timestamp.now("UTC").isoformat()}
    LEDGER.write_text(json.dumps(led, indent=1) + "\n")
    P, m1, info = build(c6, cfg)
    D, preds = phase_d(c6, P)
    passing = [h for h in HZ if D[h]["gate"]["pass"]]
    res = {"exploratory": True, "panel": {"rows": int(len(P)), **info}, "phase_d": D, "passing_horizons": passing}
    led["phase_d"].update({"finished": pd.Timestamp.now("UTC").isoformat(), "passing_horizons": passing})
    if passing:
        h = max(passing, key=lambda k: D[k]["ci"][0])
        led["phase_s"] = {"started": pd.Timestamp.now("UTC").isoformat(), "horizon": h}
        S = phase_s(c6, cfg, h, preds[h], m1)
        res["phase_s"] = {"horizon": h, "selection_biased_same_data": True, "variants": S}
        ok = [v for v in S if S[v]["pass"]]
        led["phase_s"].update({"finished": pd.Timestamp.now("UTC").isoformat(), "passing_variants": ok})
        if ok:
            v = max(ok, key=lambda k: S[k]["stress"]["expectancy"])
            cand = {"frozen": str(pd.Timestamp.now("UTC").date()), "horizon": h, "variant": v,
                    "rules": "docs/rules_lab6.md section 5", "spec_sha256": led["spec_sha256"],
                    "development_result": S[v], "status": "candidate; independent fresh-data validation required"}
            CAND.write_text(json.dumps(cand, indent=1, default=str) + "\n")
            led["candidate"] = {"file": "results/lab6_candidate.json", "sha256": hashlib.sha256(CAND.read_bytes()).hexdigest()}
    OUT.write_text(json.dumps(res, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x)) + "\n")
    LEDGER.write_text(json.dumps(led, indent=1) + "\n")
    print(json.dumps({h: {k: D[h][k] for k in ("dIC", "ci", "G_F", "G_B", "cbar_stress", "gate")} for h in HZ}, indent=1, default=str))
    if "phase_s" in res:
        print(json.dumps({v: {"pass": x["pass"], "criteria": x["criteria"]} for v, x in res["phase_s"]["variants"].items()}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
