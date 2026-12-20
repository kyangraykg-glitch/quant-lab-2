"""$500 account-growth simulation (ACCOUNT_SIM_SPEC.md). Pure functions; no data access here."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

TZ = "America/New_York"
CAPITAL = [500, 500, 1000, 2000, 4000, 8000, 10000, 20000, 40000, 40000, 40000, 40000]
LADDER = [500, 1000, 2000, 4000, 8000, 10000, 20000, 40000]
WEEKLY = [0.6 * c for c in CAPITAL]
MONTHLY = [4 * w for w in WEEKLY]
TARGET = 250_000.0
START = 500.0
OPT_TGT, OPT_STP, OPT_SLIP = 1.30, 0.80, 0.01


def capital(k, equity):
    """k = account month index 0..11."""
    if equity <= 0:
        return 0.0
    if equity < LADDER[0]:
        return float(equity)
    lvl = max(x for x in LADDER if x <= min(CAPITAL[k], equity))
    return float(lvl)


def option_exit(bars, entry_ns, exit_ns, session_end_ns):
    """bars: DataFrame indexed by UTC ns (int) with open/high/low/close. Returns (E, X, reason) or (None, None, reason)."""
    b = bars[(bars.index >= entry_ns)]
    first = b[b.index < entry_ns + 30 * 60 * 10**9]
    if first.empty:
        return None, None, "no_option_fill"
    E = float(first["open"].iloc[0]) * (1 + OPT_SLIP)
    tgt, stp = OPT_TGT * E, OPT_STP * E
    scan = b[b.index < exit_ns]
    for _, r in scan.iterrows():
        if r["low"] <= stp:
            return E, min(float(r["open"]), stp), "stop"
        if r["high"] >= tgt:
            return E, max(float(r["open"]), tgt), "target"
    after = b[(b.index >= exit_ns) & (b.index < session_end_ns)]
    if not after.empty:
        return E, float(after["open"].iloc[0]) * (1 - OPT_SLIP), "time"
    last = b[b.index < session_end_ns]
    return E, float(last["close"].iloc[-1]) * (1 - OPT_SLIP), "time_last_bar"


@dataclass
class Result:
    end_equity: float = START
    peak: float = START
    max_dd: float = 0.0
    max_dd_pct: float = 0.0
    trades: int = 0
    wins: int = 0
    skips: dict = field(default_factory=dict)
    week_pnl: dict = field(default_factory=dict)
    week_goal: dict = field(default_factory=dict)
    month_pnl: dict = field(default_factory=dict)
    entries_by_week: dict = field(default_factory=dict)
    reached_target: bool = False


def _week(ns):
    t = pd.Timestamp(ns, tz="UTC").tz_convert(TZ)
    iso = t.isocalendar()
    return (int(iso[0]), int(iso[1]))


def _month_index(ns, start):
    t = pd.Timestamp(ns, tz="UTC").tz_convert(TZ)
    return (t.year - start.year) * 12 + (t.month - start.month)


def simulate(trades, start, version, months=12):
    """trades: DataFrame with entry_ns, exit_ns, ret, win, and for version O: opt_E, opt_X (NaN if unavailable),
    opt_reason. start: pd.Period('YYYY-MM'). Returns Result."""
    s0 = pd.Timestamp(start.start_time, tz=TZ).value
    s1 = pd.Timestamp((start + months).start_time, tz=TZ).value
    T = trades[(trades["entry_ns"] >= s0) & (trades["entry_ns"] < s1)].sort_values(["entry_ns", "prio"])
    R = Result()
    eq = START
    pos = None                                   # (exit_ns, pnl)
    week_results = {}

    def skip(r):
        R.skips[r] = R.skips.get(r, 0) + 1

    def realize():
        nonlocal eq, pos
        ex, pnl = pos
        eq += pnl
        w, k = _week(ex), _month_index(ex, start)
        R.week_pnl[w] = R.week_pnl.get(w, 0.0) + pnl
        R.week_goal[w] = WEEKLY[min(k, 11)]
        R.month_pnl[k] = R.month_pnl.get(k, 0.0) + pnl
        week_results.setdefault(w, []).append(pnl)
        R.peak = max(R.peak, eq)
        R.max_dd = max(R.max_dd, R.peak - eq)
        R.max_dd_pct = max(R.max_dd_pct, (R.peak - eq) / R.peak)
        if eq >= TARGET:
            R.reached_target = True
        pos = None

    for _, t in T.iterrows():
        if pos is not None and pos[0] <= t["entry_ns"]:
            realize()
        if eq <= 0:
            skip("account_depleted")
            continue
        if pos is not None:
            skip("skip_open")
            continue
        w, k = _week(t["entry_ns"]), _month_index(t["entry_ns"], start)
        if R.entries_by_week.get(w, 0) >= 3:
            skip("skip_week_cap")
            continue
        wr = week_results.get(w, [])
        if R.week_pnl.get(w, 0.0) >= WEEKLY[k] or (len(wr) >= 2 and wr[-1] < 0 and wr[-2] < 0):
            skip("skip_week_stop")
            continue
        if R.month_pnl.get(k, 0.0) >= MONTHLY[k]:
            skip("skip_month_goal")
            continue
        cap = capital(k, eq)
        if version == "U":
            pnl = cap * t["ret"]
        elif version == "H":
            pnl = cap * (0.30 if t["win"] else -0.20)
        else:
            if not np.isfinite(t.get("opt_E", np.nan)):
                skip(str(t.get("opt_reason", "no_option_data")))
                continue
            n = int(cap // (100 * t["opt_E"]))
            if n == 0:
                skip("unaffordable")
                continue
            pnl = n * 100 * (t["opt_X"] - t["opt_E"])
        R.entries_by_week[w] = R.entries_by_week.get(w, 0) + 1
        R.trades += 1
        R.wins += int(pnl > 0)
        pos = (t["exit_ns"], pnl)
    if pos is not None:
        realize()
    R.end_equity = eq
    return R


def windows(first, last_start):
    return list(pd.period_range(first, last_start, freq="M"))


def summarize(results, n_weeks_per_window=52):
    eqs = np.array([r.end_equity for r in results])
    wk_met = [sum(v >= r.week_goal[w] for w, v in r.week_pnl.items()) for r in results]
    wk_tr = [len(r.entries_by_week) for r in results]
    mo_met = [sum(v >= MONTHLY[min(k, 11)] for k, v in r.month_pnl.items()) for r in results]
    skips = {}
    for r in results:
        for k, v in r.skips.items():
            skips[k] = skips.get(k, 0) + v
    tr = np.array([r.trades for r in results])

    def q(x):
        return [round(float(v), 2) for v in np.quantile(x, [0, .25, .5, .75, 1])]
    return {"windows": len(results), "end_equity_min_q25_median_q75_max": q(eqs),
            "windows_reaching_250k": int(sum(r.reached_target for r in results)),
            "windows_ending_below_500": int((eqs < START).sum()),
            "max_dd_usd_median_max": [round(float(np.median([r.max_dd for r in results])), 2), round(float(max(r.max_dd for r in results)), 2)],
            "max_dd_pct_median_max": [round(float(np.median([r.max_dd_pct for r in results])), 4), round(float(max(r.max_dd_pct for r in results)), 4)],
            "trades_per_window_median": float(np.median(tr)), "trades_per_week_mean": round(float(tr.mean() / n_weeks_per_window), 3),
            "weeks_traded_median": float(np.median(wk_tr)),
            "weeks_meeting_weekly_goal_median": float(np.median(wk_met)),
            "share_of_weeks_meeting_weekly_goal": round(float(sum(wk_met) / (len(results) * n_weeks_per_window)), 4),
            "months_meeting_monthly_goal_median_of_12": float(np.median(mo_met)),
            "trade_win_rate_in_account": round(float(sum(r.wins for r in results) / max(tr.sum(), 1)), 4),
            "skips_total": skips}
