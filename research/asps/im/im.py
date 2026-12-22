"""IM (IM_SPEC.md): per-session intraday-momentum table, strategy metrics, account-goal measurements."""
from __future__ import annotations

import numpy as np
import pandas as pd

TZ = "America/New_York"
COST = 0.04
CAPITAL = [500, 500, 1000, 2000, 4000, 8000, 10000, 20000, 40000, 40000, 40000, 40000]


def sessions(I, divs_by_date, state):
    """One row per session with 13 bars; prior close from the previous session's last bar."""
    b = I.b30
    g = b.groupby("s")
    last_close = g["close"].last()
    rows = []
    idx = I.sess.index
    for s, x in g:
        s = int(s)
        if len(x) != 13 or s == 0 or (s - 1) not in last_close.index:
            continue
        x = x.sort_values("start")
        pc = float(last_close[s - 1])
        date = idx[s]
        dv = divs_by_date.get(date, 0.0)
        r1 = (float(x["close"].iloc[0]) + dv - pc) / pc
        o12, c12 = float(x["open"].iloc[12]), float(x["close"].iloc[12])
        h12, l12 = float(x["high"].iloc[12]), float(x["low"].iloc[12])
        o11, c11 = float(x["open"].iloc[11]), float(x["close"].iloc[11])
        rows.append({"sym": I.sym, "s": s, "date": date, "year": date.year, "reserved": bool(I.reserved[s]),
                     "atr": float(I.atr[s - 1]) if np.isfinite(I.atr[s - 1]) else np.nan, "pc": pc,
                     "r1": r1, "o12": o12, "c12": c12, "h12": h12, "l12": l12, "r11": (c11 - o11) / o11,
                     "state": state[s]})
    T = pd.DataFrame(rows)
    T["d"] = np.sign(T["r1"])
    T["r_last"] = (T["c12"] - T["o12"]) / T["o12"]
    T["g"] = T["d"] * T["r_last"]
    T["c"] = COST / T["o12"]
    T["n"] = T["g"] - T["c"]
    up = T["d"] > 0
    T["mfe"] = np.where(up, T["h12"] - T["o12"], T["o12"] - T["l12"]) / T["o12"]
    T["mae"] = np.where(up, T["o12"] - T["l12"], T["h12"] - T["o12"]) / T["o12"]
    T["qualifies"] = ~T["reserved"] & (T["d"] != 0)
    T["entry_ns"] = [pd.Timestamp(f"{d.date()} 15:30", tz=TZ).value for d in T["date"]]
    return T


def month_boot(v, dates, first, last, reps=5000, seed=0):
    months = pd.period_range(first, last, freq="M")
    em = pd.DatetimeIndex(dates).to_period("M")
    v = np.asarray(v, float)
    S = np.array([v[em == m].sum() for m in months])
    N = np.array([(em == m).sum() for m in months])
    idx = np.random.default_rng(seed).integers(0, len(months), size=(reps, len(months)))
    mm = S[idx].sum(1) / np.maximum(N[idx].sum(1), 1)
    return float(np.quantile(mm, .05)), float(np.quantile(mm, .95))


def metrics(n, dates=None):
    n = np.asarray(n, float)
    if not len(n):
        return {"trades": 0}
    pos, neg = n[n > 0], n[n < 0]
    cum = np.cumsum(n)
    dd = float(np.max(np.maximum.accumulate(np.r_[0, cum]) - np.r_[0, cum]))
    streak = mx = 0
    for v in n:
        streak = streak + 1 if v < 0 else 0
        mx = max(mx, streak)
    o = {"trades": int(len(n)), "win_rate": round(float((n > 0).mean()), 4),
         "expectancy_bp": round(float(n.mean() * 1e4), 3), "median_bp": round(float(np.median(n) * 1e4), 3),
         "profit_factor": round(float(pos.sum() / abs(neg.sum())), 3) if len(neg) else None,
         "payoff_ratio": round(float(pos.mean() / abs(neg.mean())), 3) if len(pos) and len(neg) else None,
         "total_return_pct_unit_notional": round(float(cum[-1] * 100), 3),
         "max_drawdown_pct_unit_notional": round(dd * 100, 3), "longest_losing_streak": int(mx)}
    if dates is not None:
        yrs = (pd.Timestamp(max(dates)) - pd.Timestamp(min(dates))).days / 365.25
        o["trades_per_week"] = round(float(len(n) / max(yrs * 52.18, 1e-9)), 3)
    return o


def account(T, start, capital=None, months=12, goal_mult=0.6):
    """Account-goal measurement on one 12-month window. T: qualifying trades (one row per instrument-session).
    capital: None -> owner schedule; number -> constant notional. Returns dict of per-window stats."""
    s0 = pd.Timestamp(start.start_time, tz=TZ).value
    s1 = pd.Timestamp((start + months).start_time, tz=TZ).value
    X = T[(T["entry_ns"] >= s0) & (T["entry_ns"] < s1)].copy()
    X["absr1"] = X["r1"].abs()
    X = X.sort_values(["entry_ns", "absr1"], ascending=[True, False])
    weeks, mon, wk_entries, wk_res, skips = {}, {}, {}, {}, {}
    eq, peak, peak_t, max_dd, max_rec, exposure, trades = 0.0, 0.0, s0, 0.0, 0, 0.0, []

    def skip(r):
        skips[r] = skips.get(r, 0) + 1
    seen = set()
    for _, t in X.iterrows():
        if t["entry_ns"] in seen:
            skip("skip_open")
            continue
        seen.add(t["entry_ns"])
        ts = pd.Timestamp(t["entry_ns"], tz="UTC").tz_convert(TZ)
        w = tuple(ts.isocalendar()[:2])
        k = (ts.year - start.year) * 12 + ts.month - start.month
        cap = CAPITAL[k] if capital is None else capital
        wg, mg = goal_mult * cap, 4 * goal_mult * cap
        if wk_entries.get(w, 0) >= 3:
            skip("skip_week_cap")
            continue
        r = wk_res.get(w, [])
        if weeks.get(w, 0.0) >= wg or (len(r) >= 2 and r[-1] < 0 and r[-2] < 0):
            skip("skip_week_stop")
            continue
        if mon.get(k, 0.0) >= mg:
            skip("skip_month_goal")
            continue
        pnl = cap * t["n"]
        exposure = max(exposure, cap)
        wk_entries[w] = wk_entries.get(w, 0) + 1
        wk_res.setdefault(w, []).append(pnl)
        weeks[w] = weeks.get(w, 0.0) + pnl
        mon[k] = mon.get(k, 0.0) + pnl
        eq += pnl
        trades.append(pnl)
        if eq > peak:
            max_rec = max(max_rec, (t["entry_ns"] - peak_t) // (86400 * 10**9))
            peak, peak_t = eq, t["entry_ns"]
        max_dd = max(max_dd, peak - eq)
    max_rec = max(max_rec, (s1 - peak_t) // (86400 * 10**9)) if eq < peak else max_rec
    # all calendar weeks / months of the window (weeks without trades count as zero P&L)
    allw = pd.date_range(pd.Timestamp(start.start_time), pd.Timestamp((start + months).start_time) - pd.Timedelta(days=1), freq="W-FRI")
    wk_goal = {}
    for d in allw:
        k = (d.year - start.year) * 12 + d.month - start.month
        wk_goal[tuple(d.isocalendar()[:2])] = goal_mult * (CAPITAL[min(k, 11)] if capital is None else capital)
    wp = np.array([weeks.get(w, 0.0) for w in wk_goal])
    wgv = np.array(list(wk_goal.values()))
    mp = np.array([mon.get(k, 0.0) for k in range(months)])
    mgv = np.array([4 * goal_mult * (CAPITAL[k] if capital is None else capital) for k in range(months)])
    best = run = 0
    for v, gl in zip(wp, wgv):
        run = run + 1 if v >= gl else 0
        best = max(best, run)
    return {"weeks": len(wp), "weeks_goal_met": int((wp >= wgv).sum()), "months_goal_met": int((mp >= mgv).sum()),
            "week_pnl": wp.tolist(), "month_pnl": mp.tolist(), "week_shortfall": (wgv - wp)[wp < wgv].tolist(),
            "month_shortfall": (mgv - mp)[mp < mgv].tolist(), "losing_weeks": int((wp < 0).sum()),
            "losing_months": int((mp < 0).sum()), "longest_goal_run_weeks": int(best), "net_pnl": float(eq),
            "max_dd": float(max_dd), "max_recovery_days": int(max_rec), "max_exposure": float(exposure),
            "trades": len(trades), "skips": skips,
            "designated_capital_sum": float(sum(CAPITAL) if capital is None else capital * months)}


def summarize(W, capital=None):
    def q(x):
        x = np.asarray(x, float)
        return [round(float(v), 2) for v in np.quantile(x, [0, .25, .5, .75, 1])] if len(x) else None
    wk = np.concatenate([w["week_pnl"] for w in W])
    mo = np.concatenate([w["month_pnl"] for w in W])
    nw, nm = sum(w["weeks"] for w in W), 12 * len(W)
    max_cap = max(CAPITAL) if capital is None else capital
    sk = {}
    for w in W:
        for k, v in w["skips"].items():
            sk[k] = sk.get(k, 0) + v
    return {"windows": len(W),
            "pct_weeks_goal_met": round(100 * sum(w["weeks_goal_met"] for w in W) / nw, 2),
            "pct_months_goal_met": round(100 * sum(w["months_goal_met"] for w in W) / nm, 2),
            "weekly_net_mean_median": [round(float(wk.mean()), 2), round(float(np.median(wk)), 2)],
            "monthly_net_mean_median": [round(float(mo.mean()), 2), round(float(np.median(mo)), 2)],
            "pct_losing_weeks": round(100 * sum(w["losing_weeks"] for w in W) / nw, 2),
            "pct_losing_months": round(100 * sum(w["losing_months"] for w in W) / nm, 2),
            "week_shortfall_mean": round(float(np.mean(np.concatenate([w["week_shortfall"] for w in W]))), 2),
            "month_shortfall_mean": round(float(np.mean(np.concatenate([w["month_shortfall"] for w in W]))), 2),
            "longest_goal_run_weeks_max": max(w["longest_goal_run_weeks"] for w in W),
            "net_12m_min_q25_median_q75_max": q([w["net_pnl"] for w in W]),
            "return_on_designated_capital_pct_median": round(float(np.median([100 * w["net_pnl"] / max_cap for w in W])), 3),
            "max_dd_usd_median_worst": [round(float(np.median([w["max_dd"] for w in W])), 2), round(float(max(w["max_dd"] for w in W)), 2)],
            "max_dd_pct_of_max_capital_worst": round(100 * max(w["max_dd"] for w in W) / max_cap, 3),
            "max_recovery_days_median_worst": [float(np.median([w["max_recovery_days"] for w in W])), int(max(w["max_recovery_days"] for w in W))],
            "max_exposure": max(w["max_exposure"] for w in W),
            "trades_per_window_median": float(np.median([w["trades"] for w in W])),
            "skips_total": sk}
