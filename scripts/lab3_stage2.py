"""Lab 3 stage 2 on TRAIN only: counts, attrition, episodes, clusters, MDE at the actual counts,
the comparison with the owner's 2 to 3 trades a week, and 12 detector-check charts per setup.

No exit is simulated and no outcome is computed. One-trade-at-a-time is bounded by holding every
trade to its 2-day time stop (the longest any exit can hold), so that count is a FLOOR; the true
count lies between it and the tradable count. Usage: python scripts/lab3_stage2.py [--no-charts]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from statistics import NormalDist

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from lab2.bars import build_all
from lab2.calendar import sessions
from lab2.config import ROOT
from lab2.data import load_minutes
from lab2.episodes import assign_clusters, assign_episodes, episode_table
from lab2.timestop import TimeStop
from lab3 import config as l3config
from lab3 import detector
from lab3.charts import render

SKIPS = ["no_next_bar", "no_target", "open_beyond_stop", "open_beyond_target", "target_under_min_r"]
FATES = ["hl_break", "trend_lost", "line_drop", "new_swing_high", "expired", "replaced", "signal", "open_at_end"]


def dedupe_union(b: pd.DataFrame, c: pd.DataFrame) -> pd.DataFrame:
    """Q12: union of B and C; same symbol, direction and entry bar counted once, as B."""
    key = lambda df: df["symbol"] + "|" + df["direction"] + "|" + df["entry_time"].astype(str)
    if len(b) == 0:
        return c.copy()
    return pd.concat([b, c[~key(c).isin(set(key(b)))]], ignore_index=True)


def main() -> None:
    l3config.check_rules_hash()
    cfg = l3config.load()
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    bars = {s: build_all(load_minutes(cfg, s), sess, cfg) for s in cfg["symbols"]}   # TRAIN only (lock)
    years = (sess.index[-1] - sess.index[0]).days / 365.25
    weeks = len(sess) / 5.0
    w = cfg["detector.episode_sessions"]
    out_dir = ROOT / "results"

    rows, raw_sigs, floor_sigs, runs, setups_all, notes_all = [], [], [], {}, [], []
    for setup in ("B", "C"):
        p = detector.Params.from_cfg(cfg, setup)
        for sym, b in bars.items():
            ts = TimeStop(b["15m"], cfg["detector.time_stop_sessions"])
            for d in ("long", "short"):
                r = detector.run(b["15m"], b["1h"], b["4h"], p, d, sym)
                runs[(setup, sym, d)] = r
                rf = detector.run(b["15m"], b["1h"], b["4h"], p, d, sym, exit_ns_fn=lambda s: ts.exit_ns(s["entry_time"]))
                s = pd.DataFrame(r["signals"])
                sk = s["skip_reason"].value_counts() if len(s) else pd.Series(dtype=int)
                fates = pd.Series([x["fate"] for x in r["setups"]], dtype=object).value_counts()
                fl = [x for x in rf["signals"] if x["skip_reason"] == ""]
                rows.append({"setup": setup, "symbol": sym, "direction": d, "setups_pending": len(r["setups"]),
                             **{f"end_{k}": int(fates.get(k, 0)) for k in FATES},
                             "raw_signals": len(s), **{f"skip_{k}": int(sk.get(k, 0)) for k in SKIPS},
                             "tradable": int((s["skip_reason"] == "").sum()) if len(s) else 0,
                             "one_trade_floor": len(fl), **{f"note_{k}": v for k, v in r["notes"].items()}})
                raw_sigs += r["signals"]
                floor_sigs += fl
                setups_all += r["setups"]
    att = pd.DataFrame(rows)
    raw = pd.DataFrame(raw_sigs)
    fl = pd.DataFrame(floor_sigs)
    tradable = raw[raw.skip_reason == ""].copy()

    # pooled B and C (Q12) on the floor lists
    pooled = {}
    for d in ("long", "short"):
        pooled[d] = dedupe_union(fl[(fl.setup == "B") & (fl.direction == d)], fl[(fl.setup == "C") & (fl.direction == d)])
    union_all = pd.concat(pooled.values(), ignore_index=True)

    # episodes and clusters (level = R for B, L for C) per configuration and direction
    ep_rows, sig_out = [], []
    for name, df in (("B", fl[fl.setup == "B"]), ("C", fl[fl.setup == "C"]), ("B+C", union_all)):
        if len(df) == 0:
            continue
        e = assign_episodes(df.assign(support=df["trigger_level"].round(6)), sess, w)
        ep = assign_clusters(episode_table(e), w)
        e = e.merge(ep[["episode_id", "cluster_id"]], on="episode_id")
        for d in ("long", "short"):
            x, y = e[e.direction == d], ep[ep.direction == d]
            ep_rows.append({"config": name, "direction": d, "trades_floor": len(x), "episodes": len(y),
                            "clusters": int(y.cluster_id.nunique()),
                            **{f"floor_{s}": int((x.symbol == s).sum()) for s in cfg["symbols"]}})
        if name != "B+C":
            sig_out.append(e)
    epi = pd.DataFrame(ep_rows)

    # MDE at the actual counts (plan section 6): SD 1.7R and 2.2R, strict and loose
    z = NormalDist().inv_cdf
    a, m, pw = cfg["lab3.stage3.family_alpha"], cfg["lab3.stage3.family_size"], cfg["lab3.stage3.power"]
    ks, kl = z(1 - a / m) + z(pw), z(1 - a) + z(pw)
    for sd in cfg["lab3.stage3.lab2_measured_sd_r"]:
        for col in ("trades_floor", "clusters"):
            nn = epi[col].replace(0, np.nan)
            epi[f"mde_R_sd{sd}_strict_n={col}"] = (sd * ks / np.sqrt(nn)).round(2)
            epi[f"mde_R_sd{sd}_loose_n={col}"] = (sd * kl / np.sqrt(nn)).round(2)
    epi["label_possible_(>=30)"] = epi["trades_floor"] >= cfg["lab3.stage3.min_trades_label"]

    # per year (descriptive)
    yr = []
    for name, df in (("B", fl[fl.setup == "B"]), ("C", fl[fl.setup == "C"]), ("B+C", union_all)):
        for (y, d), g in df.groupby(["year", "direction"]):
            yr.append({"config": name, "year": y, "direction": d, "trades_floor": len(g)})
    by_year = pd.DataFrame(yr).pivot_table(index=["config", "direction"], columns="year", values="trades_floor",
                                           fill_value=0).reset_index()

    # comparison with the owner's 2 to 3 trades a week (all three setups)
    lab2_att = pd.read_csv(out_dir / "lab2_attrition_v1_2.csv")
    a_floor = int(lab2_att[lab2_att.variant == "E4"]["after_one_trade_floor"].sum())
    rate = []
    for name, n_tr, n_fl in (("A (Lab 2 E4, v1.2)", int(lab2_att[lab2_att.variant == "E4"]["after_min_1r"].sum()), a_floor),
                             ("B", int((tradable.setup == "B").sum()), int((fl.setup == "B").sum())),
                             ("C", int((tradable.setup == "C").sum()), int((fl.setup == "C").sum())),
                             ("B+C (Q12 union)", None, len(union_all))):
        rate.append({"setup": name, "tradable_signals": n_tr, "one_trade_floor": n_fl,
                     "per_year_floor": round(n_fl / years, 1), "per_week_floor": round(n_fl / weeks, 2)})
    abc = a_floor + len(union_all)
    rate.append({"setup": "A+B+C", "tradable_signals": None, "one_trade_floor": abc,
                 "per_year_floor": round(abc / years, 1), "per_week_floor": round(abc / weeks, 2)})
    rate.append({"setup": "Owner (2 to 3 a week)", "tradable_signals": None,
                 "one_trade_floor": f"{round(2 * weeks)}-{round(3 * weeks)}",
                 "per_year_floor": "104-156", "per_week_floor": "2-3"})
    rate = pd.DataFrame(rate)

    att.to_csv(out_dir / "lab3_attrition.csv", index=False)
    epi.to_csv(out_dir / "lab3_episodes_mde.csv", index=False)
    by_year.to_csv(out_dir / "lab3_counts_by_year.csv", index=False)
    rate.to_csv(out_dir / "lab3_rate_vs_owner.csv", index=False)
    keep = [c for c in ["setup", "symbol", "direction", "pending_time", "touch_time", "signal_time", "entry_time",
                        "trigger_level", "level_time", "target", "invalidation", "stop", "stop_extreme", "atr15",
                        "entry_open", "target_r_at_open", "entry_position_pct", "line_touches", "gap_flag",
                        "gap_touch", "gap_trigger", "consolidation", "weekday", "signal_slot", "hour_bucket", "year",
                        "session_no", "episode_id", "cluster_id"]]
    pd.concat(sig_out)[keep].to_csv(out_dir / "lab3_signals_train.csv", index=False)
    pd.DataFrame(setups_all).drop(columns=["start_ns"]).to_csv(out_dir / "lab3_setups_train.csv", index=False)

    # descriptive extras for the report (no outcomes)
    extra = {"years": round(years, 2), "weeks": round(weeks, 1), "sessions": len(sess),
             "tradable_by_tag": {}}
    for s in ("B", "C"):
        g = fl[fl.setup == s]
        extra["tradable_by_tag"][s] = {
            "gap_flag": int(g.gap_flag.sum()), "consolidation": int(g.consolidation.sum()),
            "median_target_r_at_open": float(g.target_r_at_open.median()) if len(g) else None,
            "median_risk_atr15": float((g.risk_at_open / g.atr15).median()) if len(g) else None,
            "line_touches": g.line_touches.value_counts().sort_index().to_dict() if s == "B" else None}
    (out_dir / "lab3_stage2_extra.json").write_text(json.dumps(extra, indent=1, default=str))

    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60)
    print(att.to_string(index=False)); print(epi.to_string(index=False)); print(by_year.to_string(index=False))
    print(rate.to_string(index=False)); print(json.dumps(extra, default=str))

    if "--no-charts" in sys.argv:
        return
    rng = np.random.default_rng(cfg["lab3.detector_check.seed"])
    for setup in ("B", "C"):
        pool = [(sym, d, s) for (st, sym, d), r in runs.items() if st == setup for s in r["signals"] if s["skip_reason"] == ""]
        k = min(cfg["lab3.detector_check.charts_per_setup"], len(pool))
        pick = sorted(rng.choice(len(pool), size=k, replace=False), key=lambda i: pool[i][2]["signal_time"])
        cdir = out_dir / f"lab3_detector_check_{setup}"
        cdir.mkdir(exist_ok=True)
        index = []
        for n_, i in enumerate(pick, 1):
            sym, d, s = pool[i]
            r = runs[(setup, sym, d)]
            name = f"{n_:02d}_{sym}_{d}_{s['signal_time']:%Y%m%d_%H%M}.png"
            render(s, bars[sym]["15m"], bars[sym]["1h"], r["pivots_15m"], r["pivots_1h"], r["sign"], cdir / name,
                   cfg["lab3.detector_check.bars_15m_before"], 70, cfg["lab3.detector_check.dpi"])
            index.append({"chart": name, **{kk: (str(v) if isinstance(v, pd.Timestamp) else v) for kk, v in s.items()
                                            if kk in ("symbol", "direction", "pending_time", "touch_time", "signal_time",
                                                      "entry_time", "trigger_level", "stop", "target", "invalidation",
                                                      "entry_open", "target_r_at_open", "line_touches", "gap_flag")}})
        pd.DataFrame(index).to_csv(cdir / "index.csv", index=False)
        print(f"Setup {setup}: {len(pool)} tradable signals in the pool; rendered {len(index)} charts to {cdir.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
