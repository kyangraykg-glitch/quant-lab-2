"""Q62 causality check: cut the 1-minute data at t (minutes closed by t), rebuild every bar and ATR,
rerun the detectors and the state walk, and compare with the full-data results known at t.
A partly formed bar at the cut is dropped, as no chart or detector may use it."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab2.config import ns

from . import data as d5
from . import structure as st
from .structure import state as stt

ROLES = st.ROLES


def cut_minutes(minutes_utc: pd.DataFrame, t_ns: int, minute_ns: int) -> pd.DataFrame:
    return minutes_utc[ns(minutes_utc.index) + minute_ns <= t_ns]


def closed_only(bars: dict, t_ns: int) -> dict:
    out = {"1m": bars["1m"]}
    for tf, b in bars.items():
        if tf != "1m":
            out[tf] = b[ns(b["end"]) <= t_ns]
    return out


def candidate_ts(cfg, bars: dict, n: int, seed: int) -> np.ndarray:
    """n random 15m closes with a closed 4h bar before them."""
    ends = ns(bars["15m"]["end"])
    first4 = ns(bars["4h"]["end"])[cfg["atr.threshold.length"]]
    pool = ends[ends > first4]
    return np.sort(np.random.default_rng(seed).choice(pool, size=n, replace=False))


def _same(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    cols = ["type", "price", "e", "c", "atr_c"]
    if len(a) != len(b):
        return False
    return all(np.allclose(a[c].to_numpy(float), b[c].to_numpy(float), equal_nan=True, rtol=1e-12, atol=1e-9)
               for c in cols)


def check_one(cfg, minutes_utc, sess, full_bars, full_raw, full_tls, t_ns: int) -> list[str]:
    """Differences (empty list = causal at t)."""
    minute_ns = int(pd.Timedelta(minutes=cfg["data.timeframe_min"]).value)
    cut = cut_minutes(minutes_utc, t_ns, minute_ns)
    bars = closed_only(d5.build_bars(cfg, cut, sess), t_ns)
    bad = []
    for tf in full_bars:
        if tf == "1m":
            continue
        fb = full_bars[tf][ns(full_bars[tf]["end"]) <= t_ns]
        if len(fb) != len(bars[tf]) or not np.allclose(fb["atr"].to_numpy(float), bars[tf]["atr"].to_numpy(float),
                                                       equal_nan=True):
            bad.append(f"bars/atr {tf}")
    reading = cfg["structure.trend_default"]
    for sid in st.IDS:
        raw = st.detect(cfg, bars, sid)
        for role in ROLES:
            f = full_raw[sid][role]
            f = f[f["c"].to_numpy() <= t_ns].reset_index(drop=True)
            if not _same(raw[role].reset_index(drop=True), f):
                bad.append(f"{sid} raw {role}")
            if not _same(st.swings_at(raw, t_ns)[role], st.swings_at(full_raw[sid], t_ns)[role]):
                bad.append(f"{sid} alternated {role}")
        tl, _ = stt.timeline(raw["major"], bars["15m"], cfg["events.break_buffer_atr"], reading)
        a, b = stt.at(tl, t_ns), stt.at(full_tls[sid][0], t_ns)
        if a["state"] != b["state"] or a["prot_type"] != b["prot_type"] or not (
                a["prot_price"] == b["prot_price"] or (np.isnan(a["prot_price"]) and np.isnan(b["prot_price"]))):
            bad.append(f"{sid} state")
    return bad


def full_run(cfg, bars: dict) -> tuple[dict, dict]:
    raw = st.detect_all(cfg, bars)
    reading = cfg["structure.trend_default"]
    tls = {sid: stt.timeline(raw[sid]["major"], bars["15m"], cfg["events.break_buffer_atr"], reading) for sid in st.IDS}
    return raw, tls
