"""Coarsened exact matching of events to controls (rules section 7, A2 16.4). Outcome-blind: uses
only keys known at the event time. Each event gets `per_event` controls drawn with replacement from
its cell; an event with no control in its cell is unmatched (counted, not tested)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def smd(a: np.ndarray, b: np.ndarray) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    s = np.sqrt((np.nanvar(a) + np.nanvar(b)) / 2)
    return float(abs(np.nanmean(a) - np.nanmean(b)) / s) if s > 0 else 0.0


def match(events: pd.DataFrame, pool: pd.DataFrame, keys: list[str], per_event: int, seed: int) -> pd.DataFrame:
    """Rows (event_index, control_index), per_event per matched event."""
    rng = np.random.default_rng(seed)
    cells = pool.groupby(keys, sort=False).indices
    out = []
    for i, k in zip(events.index, map(tuple, events[keys].to_numpy())):
        c = cells.get(k if len(keys) > 1 else k[0])
        if c is None or len(c) == 0:
            continue
        pick = pool.index[rng.choice(c, per_event, replace=True)]
        out.extend((i, p) for p in pick)
    return pd.DataFrame(out, columns=["event", "control"])


def balance(events: pd.DataFrame, pool: pd.DataFrame, pairs: pd.DataFrame, covariates: list[str]) -> dict:
    ev = events.loc[pairs["event"].unique()]
    ct = pool.loc[pairs["control"]]
    return {c: smd(ev[c], ct[c]) for c in covariates}
