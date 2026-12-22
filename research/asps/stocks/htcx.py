"""HTCX (HTCX_SPEC.md): stock instruments for frozen HTC-A, distinctness measures, account-goal overlay.
No HTC rule is defined or changed here."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
CACHE = ASPS / "dev/data/cache/stocks"
TZ = "America/New_York"
CAPITAL = [500, 500, 1000, 2000, 4000, 8000, 10000, 20000, 40000, 40000, 40000, 40000]
SPECIAL_DIV = 0.05
RATIO_JUMP = 0.01


# ===================================================================== data
def load30(sym, y0, y1):
    # bars30_fix holds provider-gap re-requests (BABA 2017: the asof-mapped request ended 2017-06-23; evidence log)
    ps = [(CACHE / "bars30_fix" / f"{sym}_raw_30m_{y}.parquet") if (CACHE / "bars30_fix" / f"{sym}_raw_30m_{y}.parquet").exists()
          else (CACHE / "bars30" / f"{sym}_raw_30m_{y}.parquet") for y in range(y0, y1 + 1)]
    xs = [pd.read_parquet(p) for p in ps if p.exists()]
    xs = [x for x in xs if len(x)]
    if not xs:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    x = pd.concat(xs).sort_index()
    x.index = pd.DatetimeIndex(x.index).tz_convert(TZ)
    return x[~x.index.duplicated()]


def sane(x):
    ok = (x["high"] >= x[["open", "close"]].max(axis=1)) & (x["low"] <= x[["open", "close"]].min(axis=1)) & \
         (x[["open", "high", "low", "close"]] > 0).all(axis=1) & (x["volume"] > 0)
    return x[ok], int((~ok).sum())


def corp_actions(tag):
    raw = json.loads((CACHE / f"corporate_actions_{tag}.json").read_text())
    alias = {"META": "FB", "BKNG": "PCLN"}
    rows = []
    for typ, recs in raw.items():
        for r in recs:
            sym = r.get("symbol") or r.get("source_symbol") or r.get("old_symbol") or r.get("acquiree_symbol")
            sym = alias.get(sym, sym)
            ex = r.get("ex_date") or r.get("effective_date") or r.get("process_date")
            rows.append({"type": typ, "symbol": sym, "ex_date": pd.Timestamp(ex) if ex else pd.NaT,
                         "rate": float(r["rate"]) if r.get("rate") not in (None, "") else np.nan,
                         "special": bool(r.get("special", False)), "foreign": bool(r.get("foreign", False))})
    return pd.DataFrame(rows, columns=["type", "symbol", "ex_date", "rate", "special", "foreign"])


def daily_ratio(tag):
    r = pd.read_parquet(CACHE / f"daily_raw_{tag}.parquet")
    s = pd.read_parquet(CACHE / f"daily_split_{tag}.parquet")
    for d in (r, s):
        d["date"] = pd.DatetimeIndex(pd.to_datetime(d["timestamp"], utc=True).dt.tz_convert(TZ).dt.date)
    m = r.merge(s, on=["symbol", "date"], suffixes=("_r", "_s"))
    m["ratio"] = m["close_r"] / m["close_s"]
    return m[["symbol", "date", "ratio", "close_r"]].sort_values(["symbol", "date"])


def events(sym, CA, R, sess):
    """Discontinuity sessions and dividend credits for one symbol (UNIVERSE_SPEC.md §3)."""
    pos = {t: i for i, t in enumerate(sess.index)}
    c = CA[CA["symbol"] == sym]
    rs = R[R["symbol"] == sym].set_index("date")
    split_types = {"forward_splits", "reverse_splits", "unit_splits", "stock_dividends"}
    disc, why, divs = set(), {}, {}
    for _, e in c.iterrows():
        if pd.isna(e["ex_date"]):
            continue
        t = pd.Timestamp(e["ex_date"].date())
        if t not in pos:
            continue
        if e["type"] in split_types or e["type"] == "spin_offs":
            disc.add(pos[t]); why[pos[t]] = e["type"]
        elif e["type"] == "cash_dividends" and np.isfinite(e["rate"]):
            prev = rs["close_r"][rs.index < t]
            px = float(prev.iloc[-1]) if len(prev) else np.nan
            if e["special"] and np.isfinite(px) and e["rate"] / px > SPECIAL_DIV:
                disc.add(pos[t]); why[pos[t]] = "special_dividend_gt_5pct"
            else:
                divs[pos[t]] = divs.get(pos[t], 0.0) + float(e["rate"])
    # raw/split ratio jumps
    known = {pd.Timestamp(sess.index[i]) for i in disc}
    unexplained = []
    if len(rs):
        q = rs["ratio"]
        jump = (q / q.shift(1) - 1).abs() > RATIO_JUMP
        for t in q.index[jump.fillna(False).to_numpy()]:
            t = pd.Timestamp(t)
            if t in pos and t not in known:
                disc.add(pos[t]); why[pos[t]] = "unexplained_ratio_jump"; unexplained.append(str(t.date()))
    return sorted(disc), why, divs, unexplained


def make(sym, y0, y1, tag, CA, R, first=None, last=None):
    import bars as B
    import htc
    sess = B.sessions(first or f"{y0}-01-04", last or f"{y1}-12-31")
    x, dropped = sane(load30(sym, y0, y1))
    r = B.rth30(x, sess)
    sidx = pd.Series(np.arange(len(sess)), index=sess.index)
    b30 = pd.DataFrame({"start": r.index, "end": r["end"].to_numpy(), "open": r["open"].to_numpy(),
                        "high": r["high"].to_numpy(), "low": r["low"].to_numpy(), "close": r["close"].to_numpy(),
                        "s": sidx.reindex(r["session"]).to_numpy()})
    disc, why, divs, unexpl = events(sym, CA, R, sess)
    I = htc.make_inst(sym, sess, b30, divs=divs, disc=disc)
    exp = B.expected_slots(sess)
    have = b30.groupby("s").size().reindex(range(len(sess)), fill_value=0).to_numpy()
    yrs = sess.index.year
    cov = {int(y): {"slots_share": round(float(have[yrs == y].sum() / max(exp.to_numpy()[yrs == y].sum(), 1)), 4),
                    "missing_sessions": int(((have == 0) & (yrs == y)).sum())} for y in sorted(set(yrs))}
    last_bar = str(pd.Timestamp(b30["start"].max()).date()) if len(b30) else None
    integ = {"rows_insane_dropped": dropped, "coverage": cov, "discontinuities": {str(sess.index[k].date()): v for k, v in why.items()},
             "unexplained_ratio_jumps": unexpl, "dividends": len(divs), "last_bar": last_bar}
    return I, integ


# ===================================================================== distinctness
def eff_n(C):
    lam = np.linalg.eigvalsh(np.nan_to_num(C, nan=0.0) + np.eye(len(C)) * 0)
    lam = np.clip(lam, 0, None)
    return float(lam.sum() ** 2 / (lam ** 2).sum())


def daily_corr(insts, first="2016-02-01"):
    ret = {}
    for s, I in insts.items():
        d = I.d["close"]
        d.index = I.sess.index
        ret[s] = np.log(d).diff()[first:]
    X = pd.DataFrame(ret)
    C = X.corr(min_periods=250).to_numpy()
    iu = np.triu_indices(len(C), 1)
    return {"median_pairwise": round(float(np.nanmedian(C[iu])), 3), "effective_n": round(eff_n(C), 2), "n": len(C)}


def clustering(P, insts, ref=None, window=5):
    """P: portfolio trades. Session numbers are aligned across instruments (shared XNYS session index)."""
    import htc
    es = P["entry_s"].to_numpy()
    lab = htc.clusters(es, window)
    sym = P["sym"].to_numpy()
    near = np.array([np.any((np.abs(es - es[i]) <= window) & (sym != sym[i])) for i in range(len(es))]) if len(es) else np.array([])
    out = {"trades": int(len(es)), "clusters": int(lab.max() + 1) if len(es) else 0,
           "trades_per_cluster": round(float(len(es) / (lab.max() + 1)), 3) if len(es) else None,
           "share_entries_near_other_instrument": round(float(near.mean()), 3) if len(es) else None}
    yrs = P["year"].to_numpy()
    out["clusters_per_year"] = {int(y): int(len(set(lab[yrs == y]))) for y in sorted(set(yrs))}
    if ref is not None and len(ref) and len(es):
        rs = ref["entry_s"].to_numpy()
        out["share_near_spy_qqq_entry"] = round(float(np.mean([np.any(np.abs(rs - e) <= window) for e in es])), 3)
    if len(es):
        m = pd.to_datetime(P["entry_time"], utc=True).dt.tz_convert(TZ).dt.to_period("M")
        M = P.assign(m=m).pivot_table(index="m", columns="sym", values="R", aggfunc="sum")
        C = M.corr(min_periods=6).to_numpy()
        iu = np.triu_indices(len(C), 1)
        out["mean_pairwise_monthly_R_corr"] = round(float(np.nanmean(C[iu])), 3) if len(iu[0]) else None
    return out


# ===================================================================== account-goal overlay
def week_key(ts):
    return tuple(ts.isocalendar()[:2])


def overlay(T, start, capital=None, months=12, goal_mult=0.6):
    """One 12-month window. T: setup-book trades with entry_time/exit_time (UTC ns), R, risk, fill, sym."""
    s0 = pd.Timestamp(start.start_time, tz=TZ).value
    s1 = pd.Timestamp((start + months).start_time, tz=TZ).value
    X = T[(T["entry_time"] >= s0) & (T["entry_time"] < s1)].sort_values(["entry_time", "sym"])

    def mon(ns):
        t = pd.Timestamp(ns, tz="UTC").tz_convert(TZ)
        return min((t.year - start.year) * 12 + t.month - start.month, months - 1)

    def cap_of(k):
        return CAPITAL[k] if capital is None else capital
    closed, skips, wk_n = [], {}, {}
    busy_until, exposure, risks = -1, 0.0, []
    for _, t in X.iterrows():
        e = int(t["entry_time"])
        if e < busy_until:
            skips["skip_position_open"] = skips.get("skip_position_open", 0) + 1
            continue
        ts = pd.Timestamp(e, tz="UTC").tz_convert(TZ)
        w, k = week_key(ts), mon(e)
        cap = cap_of(k)
        done = [c for c in closed if c["exit"] <= e]
        wk = [c for c in done if c["week"] == w]
        if wk_n.get(w, 0) >= 3:
            reason = "skip_week_cap"
        elif sum(c["pnl"] for c in wk) >= goal_mult * cap:
            reason = "skip_week_goal"
        elif len(wk) >= 2 and wk[-1]["pnl"] < 0 and wk[-2]["pnl"] < 0:
            reason = "skip_two_losses"
        elif sum(c["pnl"] for c in done if c["month"] == k) >= 4 * goal_mult * cap:
            reason = "skip_month_goal"
        else:
            reason = None
        if reason:
            skips[reason] = skips.get(reason, 0) + 1
            continue
        ret = float(t["R"] * t["risk"] / t["fill"])
        x = int(t["exit_time"])
        xt = pd.Timestamp(x, tz="UTC").tz_convert(TZ)
        closed.append({"exit": x, "week": week_key(xt) if x < s1 else None, "month": mon(x), "pnl": cap * ret})
        wk_n[w] = wk_n.get(w, 0) + 1
        busy_until = x
        exposure = max(exposure, cap)
        risks.append(cap * float(t["risk"] / t["fill"]))
    # equity path in exit order
    closed.sort(key=lambda c: c["exit"])
    eq = peak = dd = 0.0
    peak_t, rec = s0, 0
    for c in closed:
        eq += c["pnl"]
        if eq >= peak:
            rec = max(rec, (c["exit"] - peak_t) // (86400 * 10**9))
            peak, peak_t = eq, c["exit"]
        dd = max(dd, peak - eq)
    if eq < peak:
        rec = max(rec, (s1 - peak_t) // (86400 * 10**9))
    allw = pd.date_range(pd.Timestamp(start.start_time), pd.Timestamp((start + months).start_time) - pd.Timedelta(days=1), freq="W-FRI")
    wks = {}
    for d in allw:
        k = min((d.year - start.year) * 12 + d.month - start.month, months - 1)
        wks[week_key(d)] = goal_mult * cap_of(k)
    last_w = list(wks)[-1]
    wp = {w: 0.0 for w in wks}
    for c in closed:
        wp[c["week"] if c["week"] in wp else last_w] += c["pnl"]
    wpv, wgv = np.array(list(wp.values())), np.array(list(wks.values()))
    mp = np.zeros(months)
    for c in closed:
        mp[c["month"]] += c["pnl"]
    mgv = np.array([4 * goal_mult * cap_of(k) for k in range(months)])
    best = run = 0
    for v, g in zip(wpv, wgv):
        run = run + 1 if v >= g else 0
        best = max(best, run)
    return {"weeks": len(wpv), "weeks_goal_met": int((wpv >= wgv).sum()), "months_goal_met": int((mp >= mgv).sum()),
            "week_pnl": wpv.tolist(), "month_pnl": mp.tolist(), "week_shortfall": (wgv - wpv)[wpv < wgv].tolist(),
            "month_shortfall": (mgv - mp)[mp < mgv].tolist(), "losing_weeks": int((wpv < 0).sum()),
            "losing_months": int((mp < 0).sum()), "longest_goal_run_weeks": int(best), "net_pnl": float(eq),
            "max_dd": float(dd), "max_recovery_days": int(rec), "max_exposure": float(exposure), "trades": len(closed),
            "skips": skips, "mean_dollar_risk": float(np.mean(risks)) if risks else 0.0}
