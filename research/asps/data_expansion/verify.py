"""Data-quality verification of the expanded dataset. Measures data only: no setups, no strategy
outcomes, no forward returns conditioned on any pattern. Writes evidence/verification.json and tables."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import bars as B
import gate

HERE = Path(__file__).resolve().parent
EV = HERE / "evidence"
MIN_CACHE = HERE.parent / "dev/data/cache/lab5"
RESERVED = HERE.parent / "dev/replay_reserved_sessions_2016_2021.csv"


def minutes(sym):
    ps = sorted(MIN_CACHE.glob(f"{sym}_sip_split_1m_*.csv.gz"))
    x = pd.concat([pd.read_csv(p, index_col="start") for p in ps])
    x.index = pd.to_datetime(x.index, utc=True).tz_convert(B.TZ)
    return x[~x.index.duplicated()].sort_index()


def minute_to_30(x, sess):
    t, o, c = B._ns(x.index), B._ns(sess["open"]), B._ns(sess["close"])
    pos = np.searchsorted(o, t, side="right") - 1
    ok = pos >= 0
    ok[ok] &= t[ok] < c[pos[ok]]
    p = pos[ok]
    k = (t[ok] - o[p]) // B.STEP.value
    start = pd.DatetimeIndex(o[p] + k * B.STEP.value, tz="UTC").tz_convert(B.TZ)
    d = x.loc[ok, ["open", "high", "low", "close", "volume"]].copy()
    d.index = start
    d.index.name = "start30"
    out = d.groupby(level=0).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                  close=("close", "last"), volume=("volume", "sum"))
    out.index.name = "start"
    return out


def check_symbol(sym, sess, ca_splits):
    out = {}
    for adj in ("raw", "split"):
        x = B.load30(sym, adj)
        r = B.rth30(x, sess)
        exp = B.expected_slots(sess)
        have = r.groupby("session").size().reindex(sess.index, fill_value=0)
        ohlc_bad = int(((x["low"] > x[["open", "close"]].min(axis=1) + 1e-9) |
                        (x["high"] < x[["open", "close"]].max(axis=1) - 1e-9) | (x[["open", "high", "low", "close"]] <= 0).any(axis=1)
                        | (x["volume"] < 0)).sum())
        out[adj] = {
            "bars_all_hours": int(len(x)), "bars_rth": int(len(r)),
            "duplicates": int(x.index.duplicated().sum()),
            "first_bar": str(x.index.min()), "last_bar": str(x.index.max()),
            "outside_window": int(((x.index < gate.window()[0]) | (x.index > gate.window()[1])).sum()),
            "misaligned_rth_bars": int((~r["aligned"]).sum()),
            "sessions": int(len(sess)), "sessions_missing": int((have == 0).sum()),
            "rth_slots_expected": int(exp.sum()), "rth_slots_missing": int((exp - have).clip(lower=0).sum()),
            "sessions_incomplete": int((have < exp).sum()),
            "early_close_sessions": int(sess["early_close"].sum()),
            "early_close_bars_after_close_in_rth": int(r.loc[r["session"].isin(sess.index[sess["early_close"]]), "end"]
                                                       .gt(r.loc[r["session"].isin(sess.index[sess["early_close"]]), "session"].map(sess["close"])).sum()),
            "ohlc_invalid": ohlc_bad,
        }
    # split consistency: raw/split daily close ratio
    draw = B.aggregate(B.rth30(B.load30(sym, "raw"), sess), sess, None)
    dspl = B.aggregate(B.rth30(B.load30(sym, "split"), sess), sess, None)
    ratio = (draw["close"].values / dspl["close"].values)
    steps = np.flatnonzero(np.abs(np.diff(ratio)) > 1e-3 * ratio[1:])
    out["split_check"] = {"ratio_min": float(ratio.min()), "ratio_max": float(ratio.max()),
                          "ratio_steps": [str(draw["session"].iloc[i + 1].date()) for i in steps],
                          "corporate_action_splits": ca_splits.get(sym, [])}
    # largest raw overnight gaps (for corporate-action cross-check)
    g = (draw["open"].values[1:] / draw["close"].values[:-1] - 1)
    idx = np.argsort(-np.abs(g))[:3]
    out["largest_overnight_gaps_raw"] = [{"session": str(draw["session"].iloc[i + 1].date()), "gap": round(float(g[i]), 4)} for i in idx]
    return out, draw, dspl


def minute_consistency(sym, sess):
    m30 = minute_to_30(minutes(sym), sess)
    r = B.rth30(B.load30(sym, "split"), sess)[["open", "high", "low", "close", "volume"]]
    j = r.join(m30, rsuffix="_m", how="outer")
    both = j.dropna()
    res = {"bars_30m": int(len(r)), "bars_from_minutes": int(len(m30)), "matched": int(len(both)),
           "only_30m": int(j["open_m"].isna().sum()), "only_minutes": int(j["open"].isna().sum())}
    for c in ("open", "high", "low", "close"):
        d = (both[c] - both[c + "_m"]).abs()
        res[f"{c}_exact_share"] = round(float((d < 0.005).mean()), 5)
        res[f"{c}_max_abs_diff"] = round(float(d.max()), 4)
    res["volume_ratio_median"] = round(float((both["volume"] / both["volume_m"]).median()), 4)
    d30 = B.aggregate(B.rth30(B.load30(sym, "split"), sess), sess, None).set_index("session")
    dm = m30.copy()
    dm["session"] = dm.index.normalize().tz_localize(None)
    dd = dm.groupby("session").agg(high=("high", "max"), low=("low", "min"), close=("close", "last"))
    jj = d30.join(dd, rsuffix="_m", how="inner")
    for c in ("high", "low", "close"):
        res[f"daily_{c}_exact_share"] = round(float(((jj[c] - jj[c + "_m"]).abs() < 0.005).mean()), 5)
    return res


def causal_check(sym, sess, n=40, seed=0):
    """Bars built from data truncated at a cut equal the full-data bars that had ended by the cut."""
    x = B.load30(sym, "split")
    full = {tf: B.aggregate(B.rth30(x, sess), sess, m) for tf, m in (("1h", 60), ("4h", 240), ("1d", None))}
    rng = np.random.default_rng(seed)
    rth_ends = B.rth30(x, sess)["end"]
    cuts = list(rng.choice(rth_ends.to_numpy(), n, replace=False))
    bad = 0
    for cut in cuts:
        cut = pd.Timestamp(cut)
        xt = x[x.index + B.STEP <= cut]
        for tf, m in (("1h", 60), ("4h", 240), ("1d", None)):
            a = B.closed(B.aggregate(B.rth30(xt, sess), sess, m), cut)
            b = B.closed(full[tf], cut)
            a, b = a[a["complete"]], b[b["complete"]]
            cols = ["open", "high", "low", "close", "volume"]
            if len(a) != len(b) or not np.array_equal(a[cols].to_numpy(), b[cols].to_numpy()):
                bad += 1
    return {"cuts": n, "timeframes": 3, "mismatches": bad}


def main():
    a = gate.allocation()
    sess = B.sessions()
    ca = B.corporate_actions()
    kinds = {k: len(v) for k, v in ca.items() if isinstance(v, list)}
    ca_splits = {}
    for k in ("forward_splits", "reverse_splits", "unit_splits"):
        for r in ca.get(k, []):
            ca_splits.setdefault(r.get("symbol"), []).append({"type": k, "ex_date": r.get("ex_date")})
    res = {"sessions": int(len(sess)), "early_close_sessions": int(sess["early_close"].sum()),
           "corporate_action_records": kinds, "symbols": {}, "minute_consistency": {}, "causal": {}}
    divs = {}
    for sym in a["enabled_downloads"]["symbols"]:
        r, draw, _ = check_symbol(sym, sess, ca_splits)
        d = B.dividends(sym)
        divs[sym] = d.assign(year=d["ex_date"].dt.year).groupby("year").size().to_dict() if len(d) else {}
        r["dividends_per_year"] = {int(k): int(v) for k, v in divs[sym].items()}
        r["dividend_ex_dates_off_calendar"] = int((~d["ex_date"].isin(sess.index)).sum()) if len(d) else 0
        res["symbols"][sym] = r
    for k in ("spin_offs", "name_changes", "stock_mergers", "cash_mergers", "stock_and_cash_mergers", "stock_dividends",
              "redemptions", "worthless_removals", "rights_distributions"):
        if ca.get(k):
            res[f"records_{k}"] = ca[k]
    for sym in ("SPY", "QQQ", "IWM"):
        res["minute_consistency"][sym] = minute_consistency(sym, sess)
    for sym in ("SPY", "XLF", "XLU"):
        res["causal"][sym] = causal_check(sym, sess)
    res["reserved_sessions"] = int(len(pd.read_csv(RESERVED)))
    EV.mkdir(exist_ok=True)
    (EV / "verification.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k != "symbols"}, indent=1, default=str)[:4000])
    for s, r in res["symbols"].items():
        print(s, {k: r["split"][k] for k in ("bars_rth", "duplicates", "sessions_missing", "rth_slots_missing",
                                             "misaligned_rth_bars", "ohlc_invalid", "outside_window")},
              r["split_check"]["ratio_steps"], r["largest_overnight_gaps_raw"][:2], r["dividends_per_year"])


if __name__ == "__main__":
    main()
