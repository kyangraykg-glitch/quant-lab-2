"""Lab 3b stage 2 on TRAIN only: counts per configuration, attrition, episodes, clusters, MDE at the
actual counts, entry timing against the v1.2 15m trigger, cost as a share of 1R, the weekly rate
against the owner's 2 to 3 trades, and 12 detector-check charts per setup.

No exit is simulated and no outcome is computed. One-trade-at-a-time is bounded by holding every
trade to its 2-day time stop (the longest any exit can hold), so that count is a FLOOR; the true
count lies between it and the tradable count. Usage: python scripts/lab3b_stage2.py [--no-charts]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from statistics import NormalDist

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from lab2.calendar import sessions
from lab2.config import ROOT
from lab2.data import load_minutes
from lab2.episodes import assign_clusters, assign_episodes, episode_table
from lab2.timestop import TimeStop
from lab3 import detector as d3
from lab3b import config as c3b
from lab3b import detector5m as d5
from lab3b.bars5 import build_all5
from lab3b.charts import render

SKIPS = ["no_next_bar", "no_target", "open_beyond_stop", "open_beyond_target", "target_under_min_r"]
FATES = ["hl_break", "trend_lost", "line_drop", "new_swing_high", "expired", "replaced", "signal", "open_at_end"]
TRIG = ["trigger_5m_intrabar", "trigger_5m_shared_close", "trigger_15m_without_5m"]


def dedupe_union(b: pd.DataFrame, c: pd.DataFrame) -> pd.DataFrame:
    """Q10: union of B and C; same symbol, direction and entry 5m bar counted once, as B."""
    key = lambda df: df["symbol"] + "|" + df["direction"] + "|" + df["entry_time"].astype(str)
    if len(b) == 0:
        return c.copy()
    return pd.concat([b, c[~key(c).isin(set(key(b)))]], ignore_index=True)


def main() -> None:
    c3b.check_rules_hash()
    cfg = c3b.load()
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    bars = {s: build_all5(load_minutes(cfg, s), sess, cfg) for s in cfg["symbols"]}   # TRAIN only (lock)
    years = (sess.index[-1] - sess.index[0]).days / 365.25
    weeks = len(sess) / 5.0
    w = cfg["detector.episode_sessions"]
    q = d5.Params5.from_cfg(cfg)
    out_dir = ROOT / "results"

    rows, raw_sigs, floor_sigs, runs, setups_all = [], [], [], {}, []
    for setup in ("B", "C"):
        p = d3.Params.from_cfg(cfg, setup)
        for sym, b in bars.items():
            ts = TimeStop(b["5m"], cfg["lab3b.trigger5m.time_stop_sessions"])     # Q7: 5m bar anchor
            for d in ("long", "short"):
                r = d5.run(b["5m"], b["15m"], b["1h"], b["4h"], p, q, d, sym)
                runs[(setup, sym, d)] = r
                rf = d5.run(b["5m"], b["15m"], b["1h"], b["4h"], p, q, d, sym,
                            exit_ns_fn=lambda s: ts.exit_ns(s["entry_time"]))
                s = pd.DataFrame(r["signals"])
                sk = s["skip_reason"].value_counts() if len(s) else pd.Series(dtype=int)
                fates = pd.Series([x["fate"] for x in r["setups"]], dtype=object).value_counts()
                fl = [x for x in rf["signals"] if x["skip_reason"] == ""]
                rows.append({"setup": setup, "symbol": sym, "direction": d, "setups_pending": len(r["setups"]),
                             **{f"end_{k}": int(fates.get(k, 0)) for k in FATES},
                             "raw_signals": len(s), **{f"skip_{k}": int(sk.get(k, 0)) for k in SKIPS},
                             "tradable": int((s["skip_reason"] == "").sum()) if len(s) else 0,
                             "one_trade_floor": len(fl), **{k: r["notes"][k] for k in TRIG}})
                raw_sigs += r["signals"]
                floor_sigs += fl
                setups_all += r["setups"]
    att = pd.DataFrame(rows)
    raw = pd.DataFrame(raw_sigs)
    fl = pd.DataFrame(floor_sigs)
    tradable = raw[raw.skip_reason == ""].copy()

    pooled = {d: dedupe_union(fl[(fl.setup == "B") & (fl.direction == d)], fl[(fl.setup == "C") & (fl.direction == d)])
              for d in ("long", "short")}
    union_all = pd.concat(pooled.values(), ignore_index=True)
    union_tr = pd.concat([dedupe_union(tradable[(tradable.setup == "B") & (tradable.direction == d)],
                                       tradable[(tradable.setup == "C") & (tradable.direction == d)])
                          for d in ("long", "short")], ignore_index=True)

    # episodes and clusters per configuration (level = R for B, L for C)
    ep_rows, sig_out = [], []
    l3 = pd.read_csv(out_dir / "lab3_episodes_mde.csv").set_index(["config", "direction"])
    for name, df, tr in (("B", fl[fl.setup == "B"], tradable[tradable.setup == "B"]),
                         ("C", fl[fl.setup == "C"], tradable[tradable.setup == "C"]), ("B+C", union_all, union_tr)):
        e = assign_episodes(df.assign(support=df["trigger_level"].round(6)), sess, w)
        ep = assign_clusters(episode_table(e), w)
        e = e.merge(ep[["episode_id", "cluster_id"]], on="episode_id")
        for d in ("long", "short"):
            x, y = e[e.direction == d], ep[ep.direction == d]
            ep_rows.append({"config": name, "direction": d, "primary_test": d == "long",
                            "tradable_upper": int((tr.direction == d).sum()), "trades_floor": len(x),
                            "episodes": len(y), "clusters": int(y.cluster_id.nunique()),
                            "floor_4h_aligned": int(x.trend_4h.sum()), "floor_4h_not_aligned": int((~x.trend_4h).sum()),
                            **{f"floor_{s}": int((x.symbol == s).sum()) for s in cfg["symbols"]},
                            "lab3_15m_trades_floor": int(l3.loc[(name, d), "trades_floor"]),
                            "lab3_15m_clusters": int(l3.loc[(name, d), "clusters"])})
        sig_out.append(e.assign(config=name))
    epi = pd.DataFrame(ep_rows)

    # MDE at the actual counts (plan section 7): Lab 3's measured SD, Holm over 6 (strict) and alpha (loose)
    z = NormalDist().inv_cdf
    a, m_, pw = cfg["lab3b.stage3.family_alpha"], cfg["lab3b.primary.family_size"], cfg["lab3b.stage3.power"]
    ks, kl = z(1 - a / m_) + z(pw), z(1 - a) + z(pw)
    for sd in cfg["lab3b.stage3.lab3_measured_sd_r"]:
        for col in ("trades_floor", "clusters"):
            nn = epi[col].replace(0, np.nan)
            epi[f"mde_R_sd{sd}_strict_n={col}"] = (sd * ks / np.sqrt(nn)).round(2)
            epi[f"mde_R_sd{sd}_loose_n={col}"] = (sd * kl / np.sqrt(nn)).round(2)
    epi["label_possible_(>=30)"] = epi["trades_floor"] >= cfg["lab3b.stage3.min_trades_label"]

    yr = []
    for name, df in (("B", fl[fl.setup == "B"]), ("C", fl[fl.setup == "C"]), ("B+C", union_all)):
        for (y, d), g in df.groupby(["year", "direction"]):
            yr.append({"config": name, "year": y, "direction": d, "trades_floor": len(g)})
    by_year = pd.DataFrame(yr).pivot_table(index=["config", "direction"], columns="year", values="trades_floor",
                                           fill_value=0).reset_index()

    # weekly rate against the owner
    lab2_att = pd.read_csv(out_dir / "lab2_attrition_v1_2.csv")
    a_floor = int(lab2_att[lab2_att.variant == "E4"]["after_one_trade_floor"].sum())
    rate = []
    for name, df in (("B long (5m)", fl[(fl.setup == "B") & (fl.direction == "long")]),
                     ("C long (5m)", fl[(fl.setup == "C") & (fl.direction == "long")]),
                     ("B+C long (5m), primary tests", pooled["long"]),
                     ("B+C short (5m), descriptive", pooled["short"]),
                     ("B+C both directions (5m)", union_all)):
        rate.append({"setup": name, "one_trade_floor": len(df), "per_year_floor": round(len(df) / years, 1),
                     "per_week_floor": round(len(df) / weeks, 2)})
    abc = a_floor + len(union_all)
    rate.append({"setup": "A (Lab 2, 15m) + B+C (5m), both directions", "one_trade_floor": abc,
                 "per_year_floor": round(abc / years, 1), "per_week_floor": round(abc / weeks, 2)})
    rate.append({"setup": "Lab 3 A+B+C at 15m (v1.2), for comparison", "one_trade_floor": 299,
                 "per_year_floor": 60.8, "per_week_floor": 1.2})
    rate.append({"setup": "Owner (2 to 3 a week)", "one_trade_floor": f"{round(2 * weeks)}-{round(3 * weeks)}",
                 "per_year_floor": "104-156", "per_week_floor": "2-3"})
    rate = pd.DataFrame(rate)

    # entry timing vs the 15m trigger (Q12) and cost as a share of 1R: descriptive, no outcomes
    l3s = pd.read_csv(out_dir / "lab3_signals_train.csv")
    l3s["risk_c"] = 100 * (l3s.entry_open - l3s.stop).abs()
    tim = []
    for name, df in (("B", fl[fl.setup == "B"]), ("C", fl[fl.setup == "C"]), ("B+C", union_all)):
        for d in ("long", "short"):
            x = df[df.direction == d]
            mins = x.minutes_earlier_vs_15m
            risk_c = 100 * x.risk_at_open
            l3x = l3s[(l3s.direction == d) & (l3s.setup.isin(["B", "C"] if name == "B+C" else [name]))]
            tim.append({"config": name, "direction": d, "trades_floor": len(x),
                        "share_no_15m_trigger": round(float(x.timing_vs_15m.str.startswith("no 15m").mean()), 3),
                        "share_earlier": round(float((x.timing_vs_15m == "earlier").mean()), 3),
                        "share_same_bar": round(float((x.timing_vs_15m == "same").mean()), 3),
                        "share_later": round(float((x.timing_vs_15m == "later").mean()), 3),
                        "median_minutes_earlier": float(mins.median()) if mins.notna().any() else np.nan,
                        "p25_minutes_earlier": float(mins.quantile(0.25)) if mins.notna().any() else np.nan,
                        "p75_minutes_earlier": float(mins.quantile(0.75)) if mins.notna().any() else np.nan,
                        "share_shared_close": round(float(x.shared_close.mean()), 3),
                        "median_1R_cents_5m": round(float(risk_c.median()), 1),
                        "median_1R_cents_lab3_15m": round(float(l3x.risk_c.median()), 1),
                        "median_cost_share_1R_1c": round(float((2 / risk_c).median()), 4),
                        "p90_cost_share_1R_1c": round(float((2 / risk_c).quantile(0.9)), 4),
                        "median_cost_share_1R_2c": round(float((4 / risk_c).median()), 4),
                        "p90_cost_share_1R_2c": round(float((4 / risk_c).quantile(0.9)), 4),
                        "lab3_15m_median_cost_share_1R_1c": round(float((2 / l3x.risk_c).median()), 4),
                        "median_target_r_at_open": round(float(x.target_r_at_open.median()), 2),
                        "median_risk_atr15": round(float((x.risk_at_open / x.atr15).median()), 2)})
    tim = pd.DataFrame(tim)

    att.to_csv(out_dir / "lab3b_attrition.csv", index=False)
    epi.to_csv(out_dir / "lab3b_episodes_mde.csv", index=False)
    by_year.to_csv(out_dir / "lab3b_counts_by_year.csv", index=False)
    rate.to_csv(out_dir / "lab3b_rate_vs_owner.csv", index=False)
    tim.to_csv(out_dir / "lab3b_timing_and_cost_share.csv", index=False)
    keep = ["config", "setup", "symbol", "direction", "pending_time", "touch_time", "signal_time", "entry_time",
            "shared_close", "trigger_level", "level_time", "target", "invalidation", "stop", "stop_extreme", "atr15",
            "atr5", "entry_open", "target_r_at_open", "entry_position_pct", "line_touches", "gap_flag", "gap_touch",
            "gap_trigger", "consolidation", "trend_1h", "trend_4h", "weekday", "signal_slot", "hour_bucket", "year",
            "entry15_time", "minutes_earlier_vs_15m", "timing_vs_15m", "session_no", "episode_id", "cluster_id"]
    pd.concat(sig_out)[keep].to_csv(out_dir / "lab3b_signals_train.csv", index=False)
    pd.DataFrame(setups_all).drop(columns=["start_ns"]).to_csv(out_dir / "lab3b_setups_train.csv", index=False)
    extra = {"years": round(years, 2), "weeks": round(weeks, 1), "sessions": len(sess),
             "trigger_counts": att.groupby(["setup", "direction"])[TRIG].sum().reset_index().to_dict("records")}
    (out_dir / "lab3b_stage2_extra.json").write_text(json.dumps(extra, indent=1, default=str))

    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 80)
    print(att.to_string(index=False)); print(epi.to_string(index=False)); print(by_year.to_string(index=False))
    print(rate.to_string(index=False)); print(tim.to_string(index=False)); print(json.dumps(extra, default=str))

    if "--no-charts" in sys.argv:
        return
    rng = np.random.default_rng(cfg["lab3b.detector_check.seed"])
    for setup in ("B", "C"):
        pool = [(sym, d, s) for (st, sym, d), r in runs.items() if st == setup for s in r["signals"] if s["skip_reason"] == ""]
        k = min(cfg["lab3b.detector_check.charts_per_setup"], len(pool))
        pick = sorted(rng.choice(len(pool), size=k, replace=False), key=lambda i: pool[i][2]["signal_time"])
        cdir = out_dir / f"lab3b_detector_check_{setup}"
        cdir.mkdir(exist_ok=True)
        index = []
        for n_, i in enumerate(pick, 1):
            sym, d, s = pool[i]
            r = runs[(setup, sym, d)]
            name = f"{n_:02d}_{sym}_{d}_{s['signal_time']:%Y%m%d_%H%M}.png"
            render(s, bars[sym]["5m"], bars[sym]["15m"], r["pivots_15m"], r["sign"], cdir / name,
                   cfg["lab3b.detector_check.bars_5m_before"], cfg["lab3b.detector_check.dpi"])
            index.append({"chart": name, **{kk: (str(v) if isinstance(v, pd.Timestamp) else v) for kk, v in s.items()
                                            if kk in ("symbol", "direction", "pending_time", "touch_time", "signal_time",
                                                      "entry_time", "shared_close", "trigger_level", "atr5", "stop",
                                                      "target", "invalidation", "entry_open", "target_r_at_open",
                                                      "line_touches", "gap_flag", "trend_4h", "timing_vs_15m",
                                                      "minutes_earlier_vs_15m")}})
        pd.DataFrame(index).to_csv(cdir / "index.csv", index=False)
        print(f"Setup {setup}: {len(pool)} tradable signals in the pool; rendered {len(index)} charts to {cdir.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
