"""Lab 4 stage 2 on TRAIN only (plan section 12.2): data coverage per symbol and session, split
factors, Setups B and C with the 15m trigger (Lab 3 code) and the 5m trigger (Lab 3b code) on all
nine symbols, counts per setup, trigger, symbol and direction, attrition, episodes and clusters,
MDE at the real counts, earnings-gap proxy counts, cost share of 1R per real share, the weekly rate
against the owner's 2 to 3, and 12 detector-check charts per setup (new symbols only, 6 per trigger).

No exit is simulated and no outcome is computed. One-trade-at-a-time is bounded by holding every
trade to its 2-day time stop (the longest exit A can hold), so that count is a FLOOR; the true count
lies between it and the tradable count. Usage: python scripts/lab4_stage2.py [--no-charts]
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
from lab2.config import ROOT, ns
from lab2.episodes import assign_clusters, assign_episodes, episode_table
from lab2.timestop import TimeStop
from lab3 import charts as ch3
from lab3 import detector as d3
from lab3b import charts as ch5
from lab3b import detector5m as d5
from lab3b.bars5 import build_all5
from lab4 import config as c4
from lab4 import costs, gaps
from lab4.data import load_daily, load_minutes

SKIPS = ["no_next_bar", "no_target", "open_beyond_stop", "open_beyond_target", "target_under_min_r"]
FATES = ["hl_break", "trend_lost", "line_drop", "new_swing_high", "expired", "replaced", "signal", "open_at_end"]
DIRS = ("long", "short")
TRIGGERS = ("15m", "5m")


def dedupe_union(b: pd.DataFrame, c: pd.DataFrame) -> pd.DataFrame:
    """Union of B and C; same symbol, direction and entry bar counted once, as B (Lab 3 Q12, Lab 3b Q10)."""
    key = lambda df: df["symbol"] + "|" + df["direction"] + "|" + df["entry_time"].astype(str)
    if len(b) == 0:
        return c.copy()
    return pd.concat([b, c[~key(c).isin(set(key(b)))]], ignore_index=True)


def coverage(sym, minutes, b, sess, cfg) -> dict:
    rth = b["1m"]
    if len(rth) == 0:
        return {"symbol": sym, "sessions_present": 0}
    present = pd.Index(rth["session"].unique())
    first, last = present.min(), present.max()
    cal = sess.loc[first:]
    exp_min = ((cal["close"] - cal["open"]) / pd.Timedelta(minutes=1)).astype(int)
    got = rth.groupby("session").size().reindex(cal.index, fill_value=0)
    share = got / exp_min
    flag = cfg["session.min_coverage_flag"]
    return {"symbol": sym, "first_session": str(first.date()), "last_session": str(last.date()),
            "calendar_sessions_from_first": len(cal), "sessions_present": int((got > 0).sum()),
            "sessions_missing": int((got == 0).sum()),
            "sessions_below_coverage_flag": int(((share < flag) & (got > 0)).sum()),
            "rth_minutes_present": int(got.sum()), "rth_minutes_expected": int(exp_min.sum()),
            "rth_minute_coverage": round(float(got.sum() / exp_min.sum()), 4),
            "median_session_coverage": round(float(share[got > 0].median()), 4),
            "p05_session_coverage": round(float(share[got > 0].quantile(0.05)), 4),
            "extended_hours_minutes_dropped": int(len(minutes) - len(rth)),
            "low_coverage_15m_bars_share": round(float(b["15m"]["low_coverage"].mean()), 4),
            "low_coverage_5m_bars_share": round(float(b["5m"]["low_coverage"].mean()), 4),
            "weeks_present": round(int((got > 0).sum()) / 5.0, 1)}


def main() -> None:
    c4.check_rules_hash()
    cfg = c4.load()
    L4 = "lab4.lab4"
    new, old = cfg[f"{L4}.symbols_new"], cfg[f"{L4}.symbols_old"]
    nine = new + old
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    weeks = len(sess) / 5.0
    years = (sess.index[-1] - sess.index[0]).days / 365.25
    w = cfg["detector.episode_sessions"]
    out_dir = ROOT / "results"
    c1, c2 = cfg["lab4.stage3.cost_per_side"], cfg["lab4.stage3.cost_per_side_sensitivity"]
    ge = cfg[f"{L4}.earnings_gap"]

    minutes = {s: load_minutes(cfg, s) for s in nine}                  # TRAIN only (lock)
    bars = {s: build_all5(minutes[s], sess, cfg) for s in nine}
    cov = pd.DataFrame([coverage(s, minutes[s], bars[s], sess, cfg) for s in nine])
    F = {s: costs.split_factors(load_daily(cfg, s, "raw"), load_daily(cfg, s, "split")) for s in nine}
    split_info = {s: {"F_first_train_session": float(F[s].iloc[0]), "F_last_train_session": float(F[s].iloc[-1]),
                      "splits_found_in_train": costs.splits_found(F[s])} for s in nine}
    gt = {s: gaps.gap_table(bars[s]["1m"], ge["atr_daily_length"], ge["gap_atr_mult"]) for s in nine}

    q = d5.Params5.from_cfg(cfg)
    rows, raw_sigs, floor_sigs, runs = [], [], [], {}
    for trig in TRIGGERS:
        for setup in ("B", "C"):
            p = d3.Params.from_cfg(cfg, setup)
            for sym in nine:
                b = bars[sym]
                tsb = b["15m"] if trig == "15m" else b["5m"]
                ts = TimeStop(tsb, cfg["lab3.setups.time_stop_sessions"] if trig == "15m"
                              else cfg["lab3b.trigger5m.time_stop_sessions"])
                xfn = lambda s, ts=ts: ts.exit_ns(s["entry_time"])
                for d in DIRS:
                    if trig == "15m":
                        r = d3.run(b["15m"], b["1h"], b["4h"], p, d, sym)
                        rf = d3.run(b["15m"], b["1h"], b["4h"], p, d, sym, exit_ns_fn=xfn)
                    else:
                        r = d5.run(b["5m"], b["15m"], b["1h"], b["4h"], p, q, d, sym)
                        rf = d5.run(b["5m"], b["15m"], b["1h"], b["4h"], p, q, d, sym, exit_ns_fn=xfn)
                    runs[(trig, setup, sym, d)] = r
                    s = pd.DataFrame(r["signals"])
                    sk = s["skip_reason"].value_counts() if len(s) else pd.Series(dtype=int)
                    fates = pd.Series([x["fate"] for x in r["setups"]], dtype=object).value_counts()
                    fl = [dict(x, trigger=trig, time_stop_exit=pd.Timestamp(xfn(x), tz="UTC").tz_convert(cfg["session.tz"]))
                          for x in rf["signals"] if x["skip_reason"] == ""]
                    rows.append({"trigger": trig, "setup": setup, "symbol": sym, "group": "new" if sym in new else "old",
                                 "direction": d, "setups_pending": len(r["setups"]),
                                 **{f"end_{k}": int(fates.get(k, 0)) for k in FATES},
                                 "raw_signals": len(s), **{f"skip_{k}": int(sk.get(k, 0)) for k in SKIPS},
                                 "tradable": int((s["skip_reason"] == "").sum()) if len(s) else 0,
                                 "one_trade_floor": len(fl),
                                 **{f"note_{k}": v for k, v in r["notes"].items() if np.isscalar(v)}})
                    raw_sigs += [dict(x, trigger=trig) for x in r["signals"]]
                    floor_sigs += fl
    att = pd.DataFrame(rows)
    raw = pd.DataFrame(raw_sigs)
    fl = pd.DataFrame(floor_sigs)
    tradable = raw[raw.skip_reason == ""].copy()
    fl["group"] = np.where(fl.symbol.isin(new), "new", "old")

    # tags that need no outcome: earnings-gap proxy (hold part bounded by the time stop), split factor,
    # cost share of 1R per real share
    tg = [gaps.tag(gt[r.symbol], r.entry_time, r.time_stop_exit) for r in fl.itertuples()]
    fl = pd.concat([fl, pd.DataFrame(tg, index=fl.index)], axis=1)
    fl["split_factor"] = np.concatenate([costs.factor_at(F[s], [t]) for s, t in zip(fl.symbol, fl.entry_time)])
    fl["risk_cents_adj"] = 100 * fl["risk_at_open"]
    fl["risk_cents_real"] = fl["risk_cents_adj"] * fl["split_factor"]
    fl["cost_share_1R_1c"] = 2 * 100 * c1 / fl["risk_cents_real"]
    fl["cost_share_1R_2c"] = 2 * 100 * c2 / fl["risk_cents_real"]

    # configurations: per trigger, B, C, B+C; per direction
    def cfgs(df):
        for trig in TRIGGERS:
            x = df[df.trigger == trig]
            yield trig, "B", x[x.setup == "B"]
            yield trig, "C", x[x.setup == "C"]
            yield trig, "B+C", pd.concat([dedupe_union(x[(x.setup == "B") & (x.direction == d)],
                                                      x[(x.setup == "C") & (x.direction == d)]) for d in DIRS],
                                         ignore_index=True)

    lines = {"new (primary)": new, "nine (secondary)": nine, "old four (secondary)": old}
    z = NormalDist().inv_cdf
    a, m_, pw = cfg["lab4.stage3.family_alpha"], cfg[f"{L4}.primary.family_size"], cfg["lab4.stage3.power"]
    ks, kl = z(1 - a / m_) + z(pw), z(1 - a) + z(pw)
    ep_rows, sig_out, counts, yr, gap_rows, cost_rows = [], [], [], [], [], []
    for trig, name, df in cfgs(fl):
        tr_up = list(cfgs(tradable))
        up = [u for t_, n_, u in tr_up if t_ == trig and n_ == name][0]
        for lname, syms in lines.items():
            x = df[df.symbol.isin(syms)]
            if len(x) == 0:
                continue
            e = assign_episodes(x.assign(support=x["trigger_level"].round(6)), sess, w)
            ep = assign_clusters(episode_table(e), w)
            e = e.merge(ep[["episode_id", "cluster_id"]], on="episode_id")
            if lname == "new (primary)":
                sig_out.append(e.assign(config=name))
            for d in DIRS:
                xd, yd = e[e.direction == d], ep[ep.direction == d]
                row = {"line": lname, "trigger": trig, "config": name, "direction": d,
                       "primary_test": lname.startswith("new") and d == "long",
                       "tradable_upper": int(((up.direction == d) & up.symbol.isin(syms)).sum()),
                       "trades_floor": len(xd), "episodes": len(yd), "clusters": int(yd.cluster_id.nunique())}
                for sd in cfg["lab4.stage3.measured_sd_r"]:
                    for col in ("trades_floor", "clusters"):
                        nn = row[col] if row[col] else np.nan
                        row[f"mde_R_sd{sd}_strict_n={col}"] = round(sd * ks / np.sqrt(nn), 2)
                        row[f"mde_R_sd{sd}_loose_n={col}"] = round(sd * kl / np.sqrt(nn), 2)
                row["label_possible_(>=30)"] = row["trades_floor"] >= cfg["lab4.stage3.min_trades_label"]
                ep_rows.append(row)
        for d in DIRS:
            xd = df[df.direction == d]
            counts.append({"trigger": trig, "config": name, "direction": d,
                           **{s: int((xd.symbol == s).sum()) for s in nine},
                           "new_total": int(xd.symbol.isin(new).sum()), "old_total": int(xd.symbol.isin(old).sum()),
                           "nine_total": len(xd)})
            for y, g in xd.groupby("year"):
                yr.append({"trigger": trig, "config": name, "direction": d, "year": y,
                           "new": int(g.symbol.isin(new).sum()), "old": int(g.symbol.isin(old).sum())})
            for grp, gs in (("new", new), ("old", old), ("nine", nine)):
                g = xd[xd.symbol.isin(gs)]
                ga, gh = g.gap_at_entry.astype(str), g.gap_in_hold.astype(str)
                gap_rows.append({"trigger": trig, "config": name, "direction": d, "symbols": grp, "trades_floor": len(g),
                                 "gap_at_entry": int((ga == "True").sum()), "gap_at_entry_na": int((ga == "n/a").sum()),
                                 "gap_in_hold_upper_bound": int((gh == "True").sum()),
                                 "gap_in_hold_na": int((gh == "n/a").sum()),
                                 "either": int(((ga == "True") | (gh == "True")).sum())})
        if name == "B+C":
            for s in nine:
                g = df[(df.symbol == s) & (df.direction == "long")]
                if len(g):
                    cost_rows.append({"trigger": trig, "config": "B+C long", "symbol": s, "trades_floor": len(g),
                                      "median_split_factor": float(g.split_factor.median()),
                                      "median_1R_cents_real": round(float(g.risk_cents_real.median()), 1),
                                      "median_1R_cents_adjusted": round(float(g.risk_cents_adj.median()), 2),
                                      "median_cost_share_1R_1c": round(float(g.cost_share_1R_1c.median()), 4),
                                      "p90_cost_share_1R_1c": round(float(g.cost_share_1R_1c.quantile(0.9)), 4),
                                      "median_cost_share_1R_2c": round(float(g.cost_share_1R_2c.median()), 4),
                                      "flat_1c_per_adjusted_share_median_cost_share": round(
                                          float((2 / g.risk_cents_adj).median()), 4)})
    epi = pd.DataFrame(ep_rows)
    cnt = pd.DataFrame(counts)
    by_year = pd.DataFrame(yr)
    gap_df = pd.DataFrame(gap_rows)
    cost_df = pd.DataFrame(cost_rows)

    # weekly rate against the owner (one-trade floor; tradable upper bound beside)
    rate = []
    allcfg = {(t, n): df for t, n, df in cfgs(fl)}
    allup = {(t, n): df for t, n, df in cfgs(tradable)}
    for trig in TRIGGERS:
        bc, up = allcfg[(trig, "B+C")], allup[(trig, "B+C")]
        for label, sel, usel in ((f"B+C both directions, nine symbols ({trig})", bc, up),
                                 (f"B+C long, nine symbols ({trig})", bc[bc.direction == "long"], up[up.direction == "long"]),
                                 (f"B+C long, new five, primary ({trig})", bc[(bc.direction == "long") & bc.symbol.isin(new)],
                                  up[(up.direction == "long") & up.symbol.isin(new)]),
                                 (f"B+C both directions, new five ({trig})", bc[bc.symbol.isin(new)], up[up.symbol.isin(new)]),
                                 (f"B+C both directions, old four ({trig})", bc[bc.symbol.isin(old)], up[up.symbol.isin(old)])):
            rate.append({"what": label, "one_trade_floor": len(sel), "tradable_upper": len(usel),
                         "per_week_floor": round(len(sel) / weeks, 2), "per_week_upper": round(len(usel) / weeks, 2)})
    rate.append({"what": "Owner", "one_trade_floor": f"{round(2 * weeks)}-{round(3 * weeks)}", "tradable_upper": "",
                 "per_week_floor": "2-3", "per_week_upper": ""})
    rate = pd.DataFrame(rate)
    per_sym_rate = []
    for trig in TRIGGERS:
        bc = allcfg[(trig, "B+C")]
        for s in nine:
            wk = float(cov.set_index("symbol").loc[s, "weeks_present"])
            n_ = int((bc.symbol == s).sum())
            per_sym_rate.append({"trigger": trig, "symbol": s, "weeks_present": wk, "B+C_both_dirs_floor": n_,
                                 "per_week": round(n_ / wk, 2) if wk else np.nan})
    per_sym_rate = pd.DataFrame(per_sym_rate)

    att.to_csv(out_dir / "lab4_attrition.csv", index=False)
    cov.to_csv(out_dir / "lab4_coverage.csv", index=False)
    epi.to_csv(out_dir / "lab4_episodes_mde.csv", index=False)
    cnt.to_csv(out_dir / "lab4_counts.csv", index=False)
    by_year.to_csv(out_dir / "lab4_counts_by_year.csv", index=False)
    rate.to_csv(out_dir / "lab4_rate_vs_owner.csv", index=False)
    per_sym_rate.to_csv(out_dir / "lab4_rate_per_symbol.csv", index=False)
    gap_df.to_csv(out_dir / "lab4_gap_tags.csv", index=False)
    cost_df.to_csv(out_dir / "lab4_cost_share.csv", index=False)
    keep = [c for c in ["config", "trigger", "setup", "symbol", "group", "direction", "pending_time", "touch_time",
                        "signal_time", "entry_time", "time_stop_exit", "trigger_level", "target", "invalidation", "stop",
                        "atr15", "atr5", "entry_open", "risk_at_open", "target_r_at_open", "entry_position_pct",
                        "line_touches", "gap_flag", "consolidation", "trend_1h", "trend_4h", "year", "hour_bucket",
                        "split_factor", "risk_cents_real", "cost_share_1R_1c", "gap_at_entry", "gap_at_entry_atr",
                        "gap_in_hold", "gap_in_hold_max_atr", "timing_vs_15m", "minutes_earlier_vs_15m",
                        "episode_id", "cluster_id"] if c in pd.concat(sig_out).columns]
    pd.concat(sig_out)[keep].to_csv(out_dir / "lab4_signals_train_new.csv", index=False)
    extra = {"years": round(years, 2), "weeks": round(weeks, 1), "sessions": len(sess), "split_factors": split_info,
             "gap_sessions_flagged": {s: int(gt[s]["big"].sum()) for s in nine},
             "gap_sessions_known": {s: int(gt[s]["known"].sum()) for s in nine}}
    (out_dir / "lab4_stage2_extra.json").write_text(json.dumps(extra, indent=1, default=str))

    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 80)
    for t in (cov, cnt, epi[["line", "trigger", "config", "direction", "tradable_upper", "trades_floor", "clusters",
                              "mde_R_sd1.3_strict_n=clusters", "mde_R_sd1.8_loose_n=clusters"]],
              rate, per_sym_rate, gap_df, cost_df):
        print(t.to_string(index=False))
    print(json.dumps(extra, default=str))

    if "--no-charts" in sys.argv:
        return
    rng = np.random.default_rng(cfg["lab4.detector_check.seed"])
    per_trig = cfg["lab4.detector_check.charts_per_setup"] // len(TRIGGERS)
    for setup in ("B", "C"):
        cdir = out_dir / f"lab4_detector_check_{setup}"
        cdir.mkdir(exist_ok=True)
        index, n_ = [], 0
        for trig in TRIGGERS:
            pool = [(sym, d, s) for (t_, st, sym, d), r in runs.items() if t_ == trig and st == setup and sym in new
                    for s in r["signals"] if s["skip_reason"] == ""]
            k = min(per_trig, len(pool))
            pick = sorted(rng.choice(len(pool), size=k, replace=False), key=lambda i: pool[i][2]["signal_time"])
            for i in pick:
                n_ += 1
                sym, d, s = pool[i]
                r = runs[(trig, setup, sym, d)]
                name = f"{n_:02d}_{trig}_{sym}_{d}_{s['signal_time']:%Y%m%d_%H%M}.png"
                if trig == "15m":
                    ch3.render(s, bars[sym]["15m"], bars[sym]["1h"], r["pivots_15m"], r["pivots_1h"], r["sign"],
                               cdir / name, cfg["lab3.detector_check.bars_15m_before"], 70, cfg["lab4.detector_check.dpi"])
                else:
                    ch5.render(s, bars[sym]["5m"], bars[sym]["15m"], r["pivots_15m"], r["sign"], cdir / name,
                               cfg["lab3b.detector_check.bars_5m_before"], cfg["lab4.detector_check.dpi"])
                index.append({"chart": name, "trigger": trig,
                              **{kk: (str(v) if isinstance(v, pd.Timestamp) else v) for kk, v in s.items()
                                 if kk in ("symbol", "direction", "pending_time", "touch_time", "signal_time",
                                           "entry_time", "trigger_level", "stop", "target", "invalidation",
                                           "entry_open", "target_r_at_open", "line_touches", "gap_flag", "trend_4h")}})
            print(f"Setup {setup}, {trig}: {len(pool)} tradable signals on the new symbols; rendered {k}")
        pd.DataFrame(index).to_csv(cdir / "index.csv", index=False)


if __name__ == "__main__":
    main()
