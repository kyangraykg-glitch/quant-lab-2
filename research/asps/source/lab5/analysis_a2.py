"""A2 outcome analysis functions (rules 16). Every outcome function calls outcomes.guard first, so on
real data nothing runs before the frozen spec and its hash exist (config lock.frozen_spec).

Execution: an event is known at its 15m close t. Ledger A measures from that close (the touch bar's
close, never the level price). Ledger B enters at the open of the first 1m bar after the decision
time and reprices the risk from that fill; an entry already beyond the stop or the target is not
taken (counted)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .outcomes import guard


# ------------------------------------------------------------------ outcomes
def o60(cfg, bars15: pd.DataFrame, j: np.ndarray, d: np.ndarray, data_kind: str) -> np.ndarray:
    """d x (close 4 bars later, cut at the session's last bar) - close at j, over ATR15 at j. NaN when
    j is the session's last bar (no window)."""
    guard(cfg, data_kind)
    close, atr = bars15["close"].to_numpy(float), bars15["atr"].to_numpy(float)
    sess = pd.factorize(bars15["session"])[0]
    last = pd.Series(np.arange(len(sess))).groupby(sess).transform("max").to_numpy()
    k = np.minimum(j + cfg["outcomes.primary_horizon_min"] // 15, last[j])
    out = d * (close[k] - close[j]) / atr[j]
    return np.where(k > j, out, np.nan)


def passage(cfg, m1: pd.DataFrame, t_ns: np.ndarray, d: np.ndarray, stop: np.ndarray, target: np.ndarray,
            data_kind: str, max_sessions: int | None = None) -> pd.DataFrame:
    """First passage on 1m bars (same rules as outcomes.first_passage, vectorised per event). Entry at
    the open of the first 1m bar starting at or after t. R uses the risk from the fill."""
    guard(cfg, data_kind)
    ms = max_sessions or cfg["a2.multi_session.max_sessions"]
    st = m1.index.as_unit("ns").asi8
    o, h, l, c = (m1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    sess = pd.factorize(m1["session"])[0]
    s_end = pd.Series(np.arange(len(sess))).groupby(sess).max().to_numpy()
    rows = []
    for t, dd, sp, tg in zip(t_ns, d, stop, target):
        i = int(np.searchsorted(st, t, "left"))
        if i >= len(o):
            rows.append(("no_entry", np.nan, False, False, np.nan, np.nan, np.nan, np.nan)); continue
        e = o[i]
        risk = (e - sp) * dd
        if risk <= 0 or (tg - e) * dd <= 0:
            rows.append(("entry_beyond", np.nan, False, False, np.nan, np.nan, np.nan, np.nan)); continue
        z = s_end[min(sess[i] + ms - 1, sess[-1])] + 1
        oo, hh, ll = o[i:z], h[i:z], l[i:z]
        if dd == 1:
            so, to_, sb, tb = oo <= sp, oo >= tg, ll <= sp, hh >= tg
            fav, adv = hh - e, e - ll
        else:
            so, to_, sb, tb = oo >= sp, oo <= tg, hh >= sp, ll <= tg
            fav, adv = e - ll, hh - e
        so[0] = to_[0] = False                                   # the entry bar's open is the fill
        hit = so | to_ | sb | tb
        if not hit.any():
            r = (c[z - 1] - e) * dd / risk
            rows.append(("unresolved", r, False, False, np.max(fav) / risk, np.max(adv) / risk, z - i, risk)); continue
        k = int(np.argmax(hit))
        if so[k] or to_[k]:
            fill, stat, gap, amb = oo[k], "stop" if so[k] else "target", True, False
        elif sb[k] and tb[k]:
            fill, stat, gap, amb = sp, "stop", False, True
        elif sb[k]:
            fill, stat, gap, amb = sp, "stop", False, False
        else:
            fill, stat, gap, amb = tg, "target", False, False
        rows.append((stat, (fill - e) * dd / risk, gap, amb, np.max(fav[:k + 1]) / risk, np.max(adv[:k + 1]) / risk, k + 1, risk))
    return pd.DataFrame(rows, columns=["status", "R", "gap", "ambiguous", "mfe_R", "mae_R", "minutes", "risk"])


# ------------------------------------------------------------------ tests and verdicts
def delta(pairs: pd.DataFrame, y_event: pd.Series, y_ctrl: pd.Series) -> pd.Series:
    """Per matched event: its outcome minus the mean of its controls (controls with NaN dropped)."""
    p = pairs.assign(yc=y_ctrl.reindex(pairs["control"]).to_numpy())
    m = p.groupby("event")["yc"].mean()
    return (y_event.reindex(m.index) - m).dropna()


def holm_adjusted(p: dict[str, float]) -> dict[str, float]:
    ks = sorted(p, key=p.get)
    m, run, out = len(ks), 0.0, {}
    for i, k in enumerate(ks):
        run = max(run, min(1.0, (m - i) * p[k]))
        out[k] = run
    return out


def verdict(powered: bool, passed: bool, lo: float, hi: float, est: float, M: float) -> str:
    """Rules 16.9, first match wins."""
    if not powered:
        return "failed gate"
    if hi <= -M:
        return "meaningful harm"
    if passed and est > 0 and lo >= M:
        return "supported"
    if passed and est > 0:
        return "detectable, below margin"
    if -M < lo and hi < M:
        return "not supported (negligible)"
    return "inconclusive" + (" (reverse-sign)" if passed and est < 0 else "")


def week_block(sessions, weeks: int = 1) -> np.ndarray:
    s = pd.DatetimeIndex(sessions)
    return ((s - pd.Timestamp("2016-01-04")).days // (7 * weeks)).to_numpy()
