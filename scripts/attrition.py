"""v1.2 attrition table and minimum detectable effect. Counts only: no exit is simulated and no
outcome is computed. One-trade-at-a-time is bounded by holding every trade to its time stop
(the longest any exit variant can hold), so that column is a FLOOR; the true count lies between
it and the column before."""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from statistics import NormalDist

import numpy as np
import pandas as pd

from lab2 import detector
from lab2.bars import build_all
from lab2.calendar import sessions
from lab2.config import ROOT, Config
from lab2.data import load_minutes
from lab2.episodes import assign_clusters, assign_episodes, episode_table
from lab2.timestop import TimeStop


def main() -> None:
    cfg = Config.load()
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    bars = {s: build_all(load_minutes(cfg, s), sess, cfg) for s in cfg["symbols"]}
    w = cfg["detector.episode_sessions"]
    rows, blocked_all = [], {}
    for v in cfg["detector.entry_variants"]:
        p12 = detector.Params.from_cfg(cfg, v)
        p11 = replace(p12, arm_depth_atr=0.0, min_target_r=0.0)
        for sym, b in bars.items():
            ts = TimeStop(b["15m"], cfg["detector.time_stop_sessions"])
            for d in ("long", "short"):
                run = lambda p, fn=None: detector.run(b["15m"], b["1h"], b["4h"], p, d, sym, exit_ns_fn=fn)
                s11 = run(p11)["signals"]
                s12 = run(p12)["signals"]
                fill = [s for s in s12 if s["skip_reason"] in ("", "target_under_min_r")]
                tgt = [s for s in s12 if s["skip_reason"] == ""]
                blk = [s for s in run(p12, lambda s: ts.exit_ns(s["entry_time"]))["signals"] if s["skip_reason"] == ""]
                blocked_all.setdefault(v, []).extend(blk)
                rows.append({"variant": v, "symbol": sym, "direction": d, "raw_v1_1": len(s11),
                             "after_dip_1atr": len(s12), "after_fill_checks": len(fill),
                             "after_min_1r": len(tgt), "after_one_trade_floor": len(blk)})
    df = pd.DataFrame(rows)
    # episodes and SPY/QQQ clusters on the one-trade-at-a-time list
    ep_rows = []
    for v, sig in blocked_all.items():
        s = pd.DataFrame(sig)
        e = assign_clusters(episode_table(assign_episodes(s, sess, w)), w)
        for d in ("long", "short"):
            for sym in cfg["symbols"]:
                ep_rows.append({"variant": v, "symbol": sym, "direction": d,
                                "episodes": int(((e.direction == d) & (e.symbol == sym)).sum())})
            ep_rows.append({"variant": v, "symbol": "POOLED_CLUSTERS", "direction": d,
                            "episodes": int(e[e.direction == d]["cluster_id"].nunique())})
    ep = pd.DataFrame(ep_rows)
    df = df.merge(ep[ep.symbol != "POOLED_CLUSTERS"], on=["variant", "symbol", "direction"])
    df.to_csv(ROOT / "results" / "lab2_attrition_v1_2.csv", index=False)

    # minimum detectable effect per test (tests pool SPY and QQQ)
    z = NormalDist().inv_cdf
    a, m, pw, sd = cfg["power.family_alpha"], cfg["power.family_size"], cfg["power.power"], cfg["power.assumed_sd_r"]
    k_strict, k_loose = z(1 - a / m) + z(pw), z(1 - a) + z(pw)
    pooled = df.groupby(["variant", "direction"])[["after_min_1r", "after_one_trade_floor", "episodes"]].sum().reset_index()
    cl = ep[ep.symbol == "POOLED_CLUSTERS"][["variant", "direction", "episodes"]].rename(columns={"episodes": "clusters"})
    pooled = pooled.merge(cl, on=["variant", "direction"])
    for col in ("after_one_trade_floor", "clusters"):
        n = pooled[col].replace(0, np.nan)
        pooled[f"mde_sd_strict_n={col}"] = (k_strict / np.sqrt(n)).round(2)
        pooled[f"mde_sd_loose_n={col}"] = (k_loose / np.sqrt(n)).round(2)
        pooled[f"mde_R_strict_n={col}"] = (sd * k_strict / np.sqrt(n)).round(2)
        pooled[f"mde_R_loose_n={col}"] = (sd * k_loose / np.sqrt(n)).round(2)
    pooled.to_csv(ROOT / "results" / "lab2_mde_v1_2.csv", index=False)
    pd.set_option("display.width", 250)
    print(df.to_string(index=False))
    print(pooled.to_string(index=False))
    print("z strict", round(k_strict, 3), "z loose", round(k_loose, 3))


if __name__ == "__main__":
    main()
