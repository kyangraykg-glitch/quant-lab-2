"""Replay-discovery exclusion (Revision 3 decision 8). Given the replay manifest, the sessions of
every drawn episode (official, practice, reserve) and `buffer` sessions before and after each are
reserved for discovery. Event generators drop any event whose decision time falls in a reserved
session, so no confirmatory event uses a replay session in its lookback or outcome window."""
from __future__ import annotations

import numpy as np
import pandas as pd


def reserved_sessions(manifest: dict, sessions: pd.DatetimeIndex, buffer: int) -> pd.DatetimeIndex:
    """`sessions`: the ordered calendar of regular sessions. Each manifest episode lists its first
    and last session (YYYY-MM-DD)."""
    idx = pd.DatetimeIndex(sessions)
    keep = np.zeros(len(idx), bool)
    for ep in episodes(manifest):
        a = idx.get_loc(pd.Timestamp(ep["first_session"]))
        b = idx.get_loc(pd.Timestamp(ep["last_session"]))
        keep[max(0, a - buffer):min(len(idx), b + buffer + 1)] = True
    return idx[keep]


def episodes(manifest: dict) -> list[dict]:
    out = []
    for group in ("practice", "official", "reserve"):
        out.extend(manifest.get(group, []))
    return out


def exclude_events(events: pd.DataFrame, manifest: dict, sessions: pd.DatetimeIndex, buffer: int,
                   session_col: str = "session") -> pd.DataFrame:
    res = reserved_sessions(manifest, sessions, buffer)
    return events[~pd.DatetimeIndex(events[session_col]).isin(res)]


def excluded_fraction(manifest: dict, sessions: pd.DatetimeIndex, buffer: int) -> float:
    return len(reserved_sessions(manifest, sessions, buffer)) / len(sessions)
