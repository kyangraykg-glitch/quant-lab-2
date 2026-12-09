"""Cost per real share (rules_lab4 section 4, Q1). The split factor F(d) = raw close / split-adjusted
close of Alpaca daily bars, snapped to the nearest whole ratio. Cost per adjusted share per side =
c / F(d of the fill). F enters only the cost: no detector, skip rule, stop, target or exit uses it."""
from __future__ import annotations

import numpy as np
import pandas as pd

SNAP_TOL = 0.01          # a ratio more than 1% away from a whole number is an error, not rounded


def split_factors(raw: pd.DataFrame, split: pd.DataFrame) -> pd.Series:
    """F per session (index = session date). Refuses a ratio that is not close to a whole number."""
    j = raw[["close"]].join(split[["close"]], lsuffix="_raw", rsuffix="_split", how="inner")
    ratio = j["close_raw"] / j["close_split"]
    snapped = np.maximum(1.0, np.round(ratio))
    bad = (np.abs(ratio - snapped) / snapped) > SNAP_TOL
    if bad.any():
        raise SystemExit(f"split factor not a whole ratio on {int(bad.sum())} sessions, e.g. {ratio[bad].head(3).to_dict()}")
    return pd.Series(snapped.to_numpy(), index=j.index, name="F")


def splits_found(F: pd.Series) -> list[dict]:
    """Sessions where F changes: a split happened between the two sessions."""
    ch = F.ne(F.shift()) & F.shift().notna()
    return [{"first_session_after": str(d.date()), "F_before": float(F.shift()[d]), "F_after": float(F[d]),
             "split_ratio": float(F.shift()[d] / F[d])} for d in F.index[ch]]


def factor_at(F: pd.Series, times) -> np.ndarray:
    """F on the session of each fill time (tz-aware). A session missing from the daily bars takes
    the last known F (splits are between sessions, so F is constant inside a session)."""
    t = pd.DatetimeIndex(times)
    days = pd.DatetimeIndex(t.tz_localize(None).normalize()).as_unit("ns")
    s = F.copy(); s.index = pd.DatetimeIndex(s.index).as_unit("ns")
    pos = np.searchsorted(s.index.asi8, days.asi8, side="right") - 1
    return np.where(pos >= 0, s.to_numpy()[np.maximum(pos, 0)], s.to_numpy()[0])


def cost_per_adj_share(cents_per_real_share: float, F) -> np.ndarray:
    return cents_per_real_share / np.asarray(F, float)
