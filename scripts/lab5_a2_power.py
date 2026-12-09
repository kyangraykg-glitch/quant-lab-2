"""A2 16.10: event counts and the power gate per confirmatory test (counts and blind quantities only:
ATR, plan distances and reward-to-risk known at the event; no outcome). Required events use the
existing formula (lab5/power.py) at the Bonferroni first Holm step of the test's family.

Planning variances: Ledger A, sigma 1.5 ATR15 (config power.planning_sigma_atr); Ledger B, R at first
passage with a driftless path has variance RR (outcomes -1 or RR with P(target) = 1 / (1 + RR)), so sigma
is sqrt(mean RR). Delta tests: margin delta = 2 x mean stress round trip (A in ATR15, B in R). Model
tests: delta = one stress round trip. Q4: risk difference 0.05 at p = 0.5. Q5: AUC change 0.03
(Hanley-McNeil, planning AUC 0.6, model correlation 0.8). Writes results/lab5_a2_power.json."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import allocation as al  # noqa: E402
from lab5 import config as c5  # noqa: E402
from lab5 import data  # noqa: E402
from lab5 import matching as mt  # noqa: E402
from lab5 import power  # noqa: E402
from lab5 import replay_exclusion as rx  # noqa: E402
from scripts.lab5_a2_build import CACHE, KEYS  # noqa: E402
from scripts.lab5_ema_census import states_for  # noqa: E402

OUT = c5.ROOT / "results" / "lab5_a2_power.json"
Z = NormalDist().inv_cdf


def alpha_per_test(cfg, led, fam):
    c = al.counts()[led]
    return cfg[f"ledgers.{led}.holm_split.{fam}"] / c[fam]


def ema_at(cfg, st: dict, ends: np.ndarray) -> pd.DataFrame:
    out = {}
    for tf in ("15m", "1h"):
        d = st[tf]
        e = d["end"].to_numpy().astype("datetime64[ns]").astype("int64")
        k = np.searchsorted(e, ends, "right") - 1
        lab = d["state"].to_numpy()[np.maximum(k, 0)]
        ok = (k >= 0) & ~np.isin(lab, ["warmup", "unavailable"]) & ~d["excluded_primary"].to_numpy()[np.maximum(k, 0)]
        out[f"ema_{tf}"] = np.where(ok, lab, "na")
    return pd.DataFrame(out)


def main() -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    pw, deff, sig_a = cfg["power.target_power"], cfg["power.planning_deff"], cfg["power.planning_sigma_atr"]
    rt = cfg["costs.etf.sides_per_round_trip"] * cfg["costs.etf.stress_per_share_side"]
    sid = cfg["a2.definitions.primary"]
    sess = data.dev_sessions(cfg)
    manifest = json.loads((c5.ROOT / cfg["replay.manifest"]).read_text(encoding="utf-8"))   # sealed: script only
    reserved = rx.reserved_sessions(manifest, sess.index, cfg["replay_exclusion.buffer_sessions"])
    ev, q4 = [], []
    for sym in cfg["instruments.primary"]:
        e = pd.read_parquet(CACHE / f"events_{sym}_{sid}.parquet")
        bars = data.build_bars(cfg, data.load_minutes(cfg, sym), sess)
        st = states_for(cfg, bars, sess)
        e = pd.concat([e.reset_index(drop=True), ema_at(cfg, st, e["end1"].to_numpy())], axis=1)
        ev.append(e)
        d = st["15m"]
        eps = pd.DataFrame(d.attrs["episodes"])
        eps = eps[eps["initial"].notna()]
        i = eps["initial"].astype(int).to_numpy()
        ok = ~d["state"].isin(["warmup", "unavailable"]).to_numpy()[i] & ~d["excluded_primary"].to_numpy()[i]
        ok &= ~pd.DatetimeIndex(bars["15m"]["session"].to_numpy()[i]).isin(reserved)
        q4.append(pd.DataFrame({"instrument": sym, "dir": eps["dir"].to_numpy()[ok]}))
    ev = pd.concat(ev, ignore_index=True)
    q4 = pd.concat(q4, ignore_index=True)
    ev = ev[~ev["gap_through"]]
    lvl = ev[ev["fam"].isin(["SW", "REF"])]
    real, plac = lvl[~lvl["placebo"]], lvl[lvl["placebo"]]
    stre = ev[ev["fam"] == "STR"]

    def matched(evs, pool):
        pr = mt.match(evs, pool, KEYS, cfg["controls.per_event"], cfg["stats.bootstrap.seed"])
        bal = mt.balance(evs, pool, pr, ["atr_pct", "tod_bucket", "year", "state_4h", "regime"]) if len(pr) else {}
        return evs.loc[pr["event"].unique()] if len(pr) else evs.iloc[0:0], bal

    def cost_a(e):
        return rt / e["atr15"].to_numpy()

    def cost_b(e):
        return rt / (e["risk_atr15"].to_numpy() * e["atr15"].to_numpy())

    def rr(e):
        return np.abs(e["target"].to_numpy() - e["close"].to_numpy()) / (e["risk_atr15"].to_numpy() * e["atr15"].to_numpy())

    def need(a, sigma, delta, factor=1.0):
        return math.ceil(factor * power.events_required(a, pw, sigma, delta, deff))

    rows = []

    def delta_test(base, ledger, evs, pool, B=False):
        if B:
            evs, pool = evs[~evs["invalid_at_t"]], pool[~pool["invalid_at_t"]]
        m, bal = matched(evs, pool)
        for fam, var, sub in (("P", "pooled", m), ("I", "SPY", m[m.instrument == "SPY"]), ("I", "QQQ", m[m.instrument == "QQQ"])):
            if not len(sub):
                rows.append({"test": f"{base}:{var}", "n": 0, "required": None, "powered": False}); continue
            c = cost_b(sub) if B else cost_a(sub)
            sigma = math.sqrt(float(np.mean(rr(sub)))) if B else sig_a
            delta = cfg["power.delta_cost_multiple"] * float(np.mean(c))
            req = need(alpha_per_test(cfg, ledger, fam), sigma * math.sqrt(1 + 1 / cfg["controls.per_event"]), delta)
            rows.append({"test": f"{base}:{var}", "n_events": int(len(evs) if var == "pooled" else (evs.instrument == var).sum()),
                         "n": int(len(sub)), "required": req, "powered": len(sub) >= req,
                         "margin": round(delta, 4), "units": "R" if B else "ATR15",
                         "balance_smd": {k: round(v, 3) for k, v in bal.items()} if var == "pooled" else None})

    def ctx_test(base, ledger, evs, col, B=False):
        if B:
            evs = evs[~evs["invalid_at_t"]]
        w, c_ = evs[evs[col] == "with"], evs[evs[col] == "counter"]
        for fam, var in (("P", "pooled"), ("I", "SPY"), ("I", "QQQ")):
            ww = w if var == "pooled" else w[w.instrument == var]
            cc = c_ if var == "pooled" else c_[c_.instrument == var]
            allx = pd.concat([ww, cc])
            c = cost_b(allx) if B else cost_a(allx)
            sigma = math.sqrt(float(np.mean(rr(allx)))) if B else sig_a
            req = need(alpha_per_test(cfg, ledger, fam), sigma, cfg["power.delta_cost_multiple"] * float(np.mean(c)), 2.0)
            n = 2 * min(len(ww), len(cc))
            rows.append({"test": f"{base}:{var}", "n_with": int(len(ww)), "n_counter": int(len(cc)), "n": n,
                         "required": req, "powered": n >= req})

    def model_test(base, ledger, evs, need_ema, B=False):
        evs = evs[evs["t1_same_session"]] if not B else evs[~evs["invalid_at_t"]]
        if need_ema:
            evs = evs[(evs["ema_15m"] != "na") & (evs["ema_1h"] != "na")]
        evs = evs[evs["year"] >= min(cfg["a2.models.walk_forward_test_years"])]   # scored out of fold
        c = cost_b(evs) if B else cost_a(evs)
        sigma = math.sqrt(float(np.mean(rr(evs)))) if B else sig_a
        req = need(alpha_per_test(cfg, ledger, "P"), sigma, float(np.mean(c)))
        rows.append({"test": f"{base}:pooled", "n": int(len(evs)), "required": req, "powered": len(evs) >= req,
                     "margin": round(float(np.mean(c)), 4), "units": "R" if B else "ATR15"})

    for led, B in (("A", False), ("B", True)):
        for k, fam in enumerate(("SW", "REF"), 1):
            delta_test(f"{led}0{k}-LVL-{fam}", led, real[real.fam == fam], plac[plac.fam == fam], B)
    maj, inn = stre[stre.src == "major"], stre[stre.src == "internal"]
    delta_test("A03-STR-EXT", "A", maj[maj.kind == "BRK"], inn[inn.kind == "BRK"])
    delta_test("A04-STR-BOS", "A", maj[maj.kind == "BOS"], maj[maj.kind == "BOS_near"])
    delta_test("A05-STR-CHOCH", "A", maj[maj.kind == "CHoCH"], maj[maj.kind == "CHoCH_near"])
    ctx_test("A06-CTX-TREND", "A", real, "ctx_1h")
    model_test("A07-M1-M0", "A", real, False)
    model_test("A08-EMA-M2-M0", "A", real, True)
    a = alpha_per_test(cfg, "A", "P")
    req = math.ceil(deff * (Z(1 - a / 2) + Z(pw)) ** 2 * 0.25 * (1 + 1 / cfg["controls.per_event"]) / cfg["a2.q4.margin_risk_difference"] ** 2)
    rows.append({"test": "A09-EMA-Q4:pooled", "n": int(len(q4)), "required": req, "powered": len(q4) >= req,
                 "margin": cfg["a2.q4.margin_risk_difference"], "units": "risk difference"})
    delta_test("B03-STR-EXT", "B", maj[maj.kind == "BRK"], inn[inn.kind == "BRK"], True)
    delta_test("B04-STR-CHOCH", "B", maj[maj.kind == "CHoCH"], maj[maj.kind == "CHoCH_near"], True)
    ctx_test("B05-CTX-TREND", "B", real, "ctx_4h", True)
    model_test("B06-M1-M0", "B", real, False, True)
    # Q5: AUC change 0.03 (Hanley-McNeil variance at AUC 0.6, correlation 0.8 between the two models)
    q5 = real[~real["invalid_at_t"] & (real["ema_15m"] != "na") & (real["ema_1h"] != "na")]
    q5 = q5[q5["year"] >= min(cfg["a2.models.walk_forward_test_years"])]
    A, rho, a = 0.6, 0.8, alpha_per_test(cfg, "B", "P")
    q1, q2 = A / (2 - A), 2 * A * A / (1 + A)
    reqq = None
    for n in range(200, 200000, 50):
        n1 = n0 = n / 2
        v = (A * (1 - A) + (n1 - 1) * (q1 - A * A) + (n0 - 1) * (q2 - A * A)) / (n1 * n0)
        if cfg["a2.q5.margin_auc"] / math.sqrt(2 * (1 - rho) * v * deff) >= Z(1 - a / 2) + Z(pw):
            reqq = n; break
    rows.append({"test": "B07-EMA-Q5:pooled", "n": int(len(q5)), "required": reqq, "powered": reqq is not None and len(q5) >= reqq,
                 "margin": cfg["a2.q5.margin_auc"], "units": "AUC", "note": "resolved events only at the run; n is the upper bound"})
    out = {"definition": sid, "note": "Counts and blind quantities only. 'powered' = confirmatory; otherwise failed gate "
           "(estimation only). Reserved slots A10/B08 are unnamed and not gated.",
           "excluded": {"gap_through_touches": int(lvl["gap_through"].sum()) if "gap_through" in lvl else None},
           "tests": rows, "powered": sum(r["powered"] for r in rows), "gated": len(rows)}
    OUT.write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")
    for r in rows:
        print(r["test"], r["n"], r["required"], r["powered"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
