"""Episodes, SPY/QQQ clusters and count-based effective sample size (docs/rules.md 5.1).

Counts only: nothing here looks at outcomes."""
from __future__ import annotations

import numpy as np
import pandas as pd


def session_ordinal(times: pd.Series, sess: pd.DataFrame) -> np.ndarray:
    days = pd.DatetimeIndex(pd.to_datetime(times).dt.tz_convert(sess["open"].dt.tz).dt.date)
    pos = sess.index.get_indexer(days)
    if (pos < 0).any():
        raise ValueError("signal outside the session calendar")
    return pos


def assign_episodes(sig: pd.DataFrame, sess: pd.DataFrame, window: int) -> pd.DataFrame:
    """Add episode_id per (symbol, direction, support): a signal joins the open episode on its
    level if its session is at most `window` sessions after that episode's first signal."""
    df = sig.sort_values("signal_time").copy()
    df["session_no"] = session_ordinal(df["signal_time"], sess)
    ids, open_ep, next_id = [], {}, 0
    for sym, d, s, k in zip(df["symbol"], df["direction"], df["support"], df["session_no"]):
        key = (sym, d, round(float(s), 6))
        ep = open_ep.get(key)
        if ep is None or k - ep[1] > window:
            ep = (next_id, k)
            open_ep[key] = ep
            next_id += 1
        ids.append(ep[0])
    df["episode_id"] = ids
    return df


def episode_table(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("episode_id")
    return pd.DataFrame({"symbol": g["symbol"].first(), "direction": g["direction"].first(),
                         "support": g["support"].first(), "first_session": g["session_no"].min(),
                         "last_session": g["session_no"].max(), "signals": g.size(),
                         "first_signal": g["signal_time"].min()}).reset_index()


def assign_clusters(ep: pd.DataFrame, window: int) -> pd.DataFrame:
    """Join episodes of the same direction (any symbol) whose session spans overlap or lie
    within `window` sessions, chaining in time order."""
    ep = ep.sort_values(["direction", "first_session", "last_session"]).copy()
    cid, out, cur_end, cur_dir, next_id = -1, [], None, None, 0
    for d, a, b in zip(ep["direction"], ep["first_session"], ep["last_session"]):
        if d != cur_dir or a - cur_end > window:
            cid, cur_dir, cur_end = next_id, d, b
            next_id += 1
        else:
            cur_end = max(cur_end, b)
        out.append(cid)
    ep["cluster_id"] = out
    return ep


def summary(df: pd.DataFrame, ep: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for d in ("long", "short"):
        e = ep[ep["direction"] == d]
        s = df[df["direction"] == d]
        row = {"direction": d, "tradable_signals": len(s), "episodes": len(e),
               "clusters_all_symbols": int(e["cluster_id"].nunique()),
               "mean_signals_per_episode": round(len(s) / len(e), 2) if len(e) else np.nan,
               "max_signals_per_episode": int(e["signals"].max()) if len(e) else 0}
        for sym in sorted(df["symbol"].unique()):
            row[f"signals_{sym}"] = int((s["symbol"] == sym).sum())
            row[f"episodes_{sym}"] = int((e["symbol"] == sym).sum())
        rows.append(row)
    return pd.DataFrame(rows)
