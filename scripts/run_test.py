"""The single TEST run of the frozen spec (results/frozen_spec.yaml). Plan section 18.

Usage: python scripts/run_test.py --unlock-test
Checks the rules v1.2 hash and the frozen-spec hash, loads TRAIN (warm-up only) plus TEST
minutes through the TEST lock, records the run in results/test_ledger.json BEFORE computing
anything (a second run is refused), runs only the frozen spec, and writes
results/lab2_test.json and results/lab2_trades_test.csv. Nothing is tuned here.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
import yaml

from lab2 import backtest, detector, stats
from lab2.bars import build_all
from lab2.calendar import sessions
from lab2.config import ROOT, Config, ns
from lab2.data import load_minutes_with_test
from lab2.episodes import assign_clusters, assign_episodes, episode_table

Z_SINGLE = 2.486   # one-sided alpha 0.05 (1.645) + 80 percent power (0.842): MDE for one test


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_hashes(cfg: Config) -> dict:
    want = {l.split()[1]: l.split()[0] for l in (ROOT / "results" / "rules_v1_2.sha256").read_text().splitlines()}
    got_rules = sha(ROOT / "docs" / "rules.md")
    det = yaml.safe_load((ROOT / "config" / "lab2.yaml").read_text())["detector"]
    got_det = hashlib.sha256(json.dumps(det, sort_keys=True).encode()).hexdigest()
    if got_rules != want["docs/rules.md"] or got_det != want["config/lab2.yaml:detector"]:
        raise SystemExit("Rules v1.2 hash mismatch: refused.")
    spec_path = ROOT / cfg["test_lock.frozen_spec"]
    got_spec = sha(spec_path)
    if got_spec != (ROOT / cfg["test_lock.frozen_hash"]).read_text().split()[0]:
        raise SystemExit("Frozen spec hash mismatch: refused.")
    spec = yaml.safe_load(spec_path.read_text())
    if spec["rules"]["docs/rules.md"] != got_rules or spec["rules"]["config/lab2.yaml:detector"] != got_det:
        raise SystemExit("Frozen spec names different rules: refused.")
    return {"rules_md": got_rules, "detector": got_det, "spec_sha256": got_spec, "spec": spec}


def describe(g: pd.DataFrame, sess: pd.DataFrame, cfg: Config, with_label: bool) -> dict:
    """Same statistics as stage 4 (plan 16.4, 17.2) for one pooled trade frame."""
    g = g.sort_values("exit_time").reset_index(drop=True)
    n = len(g)
    out = {"trades": n}
    if n == 0:
        out["label"] = "inconclusive on sample size" if with_label else None
        return out
    wins = int((g.net_r > 0).sum())
    lo, hi = stats.clopper_pearson(wins, n)
    pos, neg = g.net_r[g.net_r > 0], g.net_r[g.net_r <= 0]
    w = cfg["detector.episode_sessions"]
    ep = assign_clusters(episode_table(assign_episodes(g, sess, w)), w)
    out.update({
        "clusters": int(ep.cluster_id.nunique()), "episodes": int(len(ep)),
        "wins": wins, "win_rate": wins / n, "win_rate_ci95_exact": [lo, hi],
        "mean_net_r": float(g.net_r.mean()), "mean_gross_r": float(g.gross_r.mean()),
        "median_net_r": float(g.net_r.median()), "total_net_r": float(g.net_r.sum()),
        "sd_net_r": float(g.net_r.std(ddof=1)) if n > 1 else None,
        "avg_win_r": float(pos.mean()) if len(pos) else None, "avg_loss_r": float(neg.mean()) if len(neg) else None,
        "profit_factor": float(pos.sum() / -neg.sum()) if len(neg) and neg.sum() < 0 else None,
        "max_drawdown_r": stats.max_drawdown(g.net_r.to_numpy()),
        "longest_losing_streak": stats.longest_losing_streak(g.net_r.to_numpy()),
        "avg_hold_hours": float(g.hold_minutes.mean() / 60),
        "mean_mfe_r": float(g.mfe_r.mean()), "mean_mae_r": float(g.mae_r.mean()),
        "mean_giveback_r": float(g.giveback_r.mean()),
        "exit_reasons": g.exit_reason.value_counts().to_dict(),
        "per_symbol": {s: {"trades": int(len(x)), "mean_net_r": float(x.net_r.mean())} for s, x in g.groupby("symbol")},
        "by_year": {str(y): {"trades": int(len(x)), "mean_net_r": float(x.net_r.mean()),
                             "mean_excess_r": float(x.excess_r.mean())} for y, x in g.groupby("year")},
        "random_mean_net_r": float(g.rand_mean_net_r.mean()), "mean_excess_r": float(g.excess_r.mean()),
        "trades_without_random_match": int(g.rand_mean_net_r.isna().sum()),
    })
    blocks = stats.week_ids(g.signal_time)
    bd = stats.block_bootstrap_means({"net": g.net_r.to_numpy(), "excess": g.excess_r.fillna(0).to_numpy()},
                                     blocks, cfg["stage4.bootstrap_reps"], cfg["stage4.bootstrap_seed"])
    nb = stats.boot_summary(out["mean_net_r"], bd["net"])
    out["mean_net_r_ci95"] = nb["ci95"]
    out["mde_r_trades"] = Z_SINGLE * nb["se"]
    out["mde_r_clusters"] = Z_SINGLE * nb["se"] * np.sqrt(n / max(out["clusters"], 1))
    if n >= cfg["stage4.min_trades_benchmark_ci"]:
        ex = stats.boot_summary(out["mean_excess_r"], bd["excess"])
        out["mean_excess_r_ci95"] = ex["ci95"]
        out["excess_p_one_sided_information_only"] = ex["p_one_sided"]
    if with_label:
        if n < cfg["stage4.min_trades_label"]:
            out["label"] = "inconclusive on sample size"
        elif out["mean_net_r"] <= 0 or out["mean_excess_r"] <= 0:
            out["label"] = "no edge found on TEST"
        else:
            out["label"] = "lead supported on TEST (exploratory, not proof)"
    return out


def main() -> None:
    t0 = time.time()
    cfg = Config.load()
    h = verify_hashes(cfg)
    spec = h["spec"]["spec"]
    print("rules v1.2 hash OK; frozen spec hash OK:", h["spec_sha256"])
    unlock = "--unlock-test" in sys.argv
    tz = cfg["session.tz"]
    sess = sessions(cfg["periods.train_start"], cfg["periods.test_end"], cfg["session.calendar"], tz)
    minutes = {s: load_minutes_with_test(cfg, s, unlock) for s in spec["symbols"]}   # TEST lock checked here

    ledger_p = ROOT / cfg["test_lock.ledger"]
    ledger = json.loads(ledger_p.read_text()) if ledger_p.exists() else {"runs": []}
    if any(r.get("spec_sha256") == h["spec_sha256"] for r in ledger["runs"]):
        raise SystemExit("This frozen spec already has a TEST run in the ledger: refused.")
    entry = {"spec": spec["name"], "spec_sha256": h["spec_sha256"], "rules_md_sha256": h["rules_md"],
             "detector_sha256": h["detector"], "started_utc": pd.Timestamp.now(tz="UTC").isoformat(),
             "status": "started"}
    ledger["runs"].append(entry)
    ledger_p.write_text(json.dumps(ledger, indent=1))

    test0 = pd.Timestamp(cfg["periods.test_start"])
    c = cfg["stage4.cost_per_side"]
    p = detector.Params.from_cfg(cfg, spec["entry_variant"])
    rng = np.random.default_rng(cfg["stage4.random_seed"])
    rows, set_mats = [], []
    for s in spec["symbols"]:
        bars = build_all(minutes[s], sess, cfg)
        bk = backtest.make_book(bars, s, spec["direction"], cfg["detector.time_stop_sessions"], cfg["atr.length"])
        tr, r = backtest.run_config(bk, p, spec["exit_variant"], c, cfg["detector.arm_depth_atr"])
        in_test = pd.DatetimeIndex(bk.b15["session"]).normalize() >= test0
        tr = [t for t in tr if in_test[t["signal_bar"]]]
        keys = backtest.pool_keys(bk, r["state"])
        keys["ok"] = keys["ok"].to_numpy() & in_test          # random pool: TEST bars only
        G, N = backtest.random_benchmark(bk, keys, tr, spec["exit_variant"], c, cfg["stage4.random_draws"], rng)
        for i, t in enumerate(tr):
            fin = np.isfinite(N[i]).any()
            t.update({"config": spec["config"], "exit_variant": spec["exit_variant"], "entry_variant": spec["entry_variant"],
                      "rand_mean_net_r": float(np.nanmean(N[i])) if fin else np.nan,
                      "rand_mean_gross_r": float(np.nanmean(G[i])) if fin else np.nan,
                      "period": "TEST"})
        if len(tr):
            set_mats.append(N)
        rows += tr
        print(s, len(tr), "TEST trades", round(time.time() - t0), "s", flush=True)
    df = pd.DataFrame(rows)
    df["excess_r"] = df["net_r"] - df["rand_mean_net_r"]
    test_res = describe(df, sess, cfg, with_label=True)
    if set_mats:
        M = np.vstack(set_mats)
        test_res["percentile_vs_random_draw_sets"] = float((np.nanmean(M, axis=0) < df.net_r.mean()).mean() * 100)

    tr_train = pd.read_csv(ROOT / "results" / "lab2_trades_train.csv")
    tr_train = tr_train[(tr_train.config == spec["config"]) & (tr_train.direction == spec["direction"])].copy()
    for col in ("signal_time", "exit_time", "entry_time", "dip_time", "arm_time"):
        tr_train[col] = pd.to_datetime(tr_train[col], utc=True).dt.tz_convert(tz)
    tr_train["period"] = "TRAIN"
    pooled = pd.concat([tr_train, df], ignore_index=True)
    pooled_res = describe(pooled, sess, cfg, with_label=False)

    out = {
        "note": "Single TEST run of the frozen spec (plan section 18). TEST 2020-12-05 to 2026-12-04; TRAIN minutes "
                "used as warm-up only. Nothing was tuned. TEST is about as short as TRAIN: it can support or weaken "
                "the lead, it cannot prove an edge.",
        "spec": spec, "hashes": {k: v for k, v in h.items() if k != "spec"},
        "test": test_res,
        "secondary_pooled_train_plus_test_information_only": pooled_res,
        "running_test_count": "456 TRAIN tests plus this 1 TEST run",
        "runtime_s": round(time.time() - t0),
    }
    (ROOT / "results" / "lab2_test.json").write_text(json.dumps(out, indent=1, default=str))
    df.to_csv(ROOT / "results" / "lab2_trades_test.csv", index=False)
    entry.update({"status": "completed", "finished_utc": pd.Timestamp.now(tz="UTC").isoformat(),
                  "trades": test_res["trades"], "label": test_res.get("label")})
    ledger_p.write_text(json.dumps(ledger, indent=1))
    print(json.dumps({"test": test_res, "pooled": pooled_res}, indent=1, default=str))


if __name__ == "__main__":
    main()
