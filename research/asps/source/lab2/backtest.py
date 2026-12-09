"""Stage 4: trades with real exits, one-trade-at-a-time, matched random benchmark.

Everything runs in long space per (symbol, direction) via mirrored prices, like the detector.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import detector
from .config import ns
from .exits import KINDS, REASONS, simulate, simulate_many
from .indicators import atr
from .timestop import TimeStop


@dataclass
class Book:
    symbol: str
    direction: str
    sign: float
    b15: pd.DataFrame        # real (unmirrored) bars
    b1h: pd.DataFrame
    b4h: pd.DataFrame
    mo: np.ndarray           # mirrored minute arrays
    mh: np.ndarray
    ml: np.ndarray
    mc: np.ndarray
    m_start: np.ndarray
    m15: np.ndarray
    b_open: np.ndarray       # mirrored 15m arrays
    b_close: np.ndarray
    b_low: np.ndarray
    b_m0: np.ndarray
    b_m1: np.ndarray
    b_start: np.ndarray
    b_end: np.ndarray
    atr15: np.ndarray
    ts_m: np.ndarray         # per entry bar: time-stop minute and mode
    ts_mode: np.ndarray
    first_of_session: np.ndarray


def make_book(bars: dict, symbol: str, direction: str, time_stop_sessions: int, atr_len: int) -> Book:
    sign = 1.0 if direction == "long" else -1.0
    b15 = bars["15m"]
    m = bars["1m"]
    m_start = ns(m.index)
    b_start, b_end = ns(b15.index), ns(b15["end"])
    m15 = np.searchsorted(b_start, m_start, side="right") - 1
    b_m0 = np.searchsorted(m_start, b_start, side="left")
    b_m1 = np.searchsorted(m_start, b_end, side="left")
    if direction == "long":
        mo, mh, ml, mc = (m[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        bo, bc, bl = (b15[k].to_numpy(float) for k in ("open", "close", "low"))
    else:
        mo, mh, ml, mc = -m["open"].to_numpy(float), -m["low"].to_numpy(float), -m["high"].to_numpy(float), -m["close"].to_numpy(float)
        bo, bc, bl = -b15["open"].to_numpy(float), -b15["close"].to_numpy(float), -b15["high"].to_numpy(float)
    ts = TimeStop(b15, time_stop_sessions)
    ts_m = np.empty(len(b15), np.int64)
    ts_mode = np.empty(len(b15), np.int64)
    starts = set(b_start.tolist())
    for j in range(len(b15)):
        x = ts.exit_ns(b15.index[j])
        if x in starts:
            ts_m[j] = int(np.searchsorted(m_start, x, side="left")); ts_mode[j] = 0
        else:  # session end (early close or end of data): close of the last minute before x
            ts_m[j] = int(np.searchsorted(m_start, x, side="left")); ts_mode[j] = 1
    first = b15["session"].ne(b15["session"].shift()).to_numpy()
    return Book(symbol, direction, sign, b15, bars["1h"], bars["4h"], mo, mh, ml, mc, m_start, m15,
                bo, bc, bl, b_m0, b_m1, b_start, b_end, atr(b15, atr_len), ts_m, ts_mode, first)


def _sim(book: Book, j: int, E: float, stop: float, T: float, kind: int):
    return simulate(book.mo, book.mh, book.ml, book.mc, book.m15, book.b_close, book.b_low, book.b_m0,
                    book.b_m1, book.b_m0[j], E, stop, T, kind, book.ts_m[j], book.ts_mode[j])


def run_config(book: Book, params: detector.Params, exit_kind: str, cost: float, depth_d: float):
    """Detector with one-trade-at-a-time on the real exits. Returns a list of trade dicts."""
    k = KINDS[exit_kind]
    out = {}

    def exit_fn(sig):
        j = sig["signal_bar"] + 1
        s = book.sign
        E, st, T = s * sig["entry_open"], s * sig["stop"], s * sig["target"]
        pnl, lm, ac, reason, mfe, mae, fe = _sim(book, j, E, st, T, k)
        exit_ns = int(book.m_start[lm]) + (60_000_000_000 if ac else 0)
        out[sig["signal_bar"]] = (pnl, lm, ac, reason, mfe, mae, exit_ns)
        return exit_ns

    r = detector.run(book.b15, book.b1h, book.b4h, params, book.direction, book.symbol, exit_ns_fn=exit_fn)
    trades = []
    s = book.sign
    for sig in r["signals"]:
        if sig["skip_reason"] != "":
            continue
        pnl, lm, ac, reason, mfe, mae, exit_ns = out[sig["signal_bar"]]
        E, st, T, HL = s * sig["entry_open"], s * sig["stop"], s * sig["target"], s * sig["invalidation"]
        R = E - st
        t = sig["signal_bar"]
        i_arm = int(np.searchsorted(book.b_end, ns([sig["arm_time"]])[0]))
        S = s * sig["support"]
        gap_arm = bool(book.first_of_session[i_arm] and book.b_open[i_arm] <= S - depth_d * sig["atr_at_arm"])
        gap_trig = bool(book.first_of_session[t] and book.b_open[t] >= S + sig["buffer"])
        exit_px = s * (E + pnl)  # average exit price per share (real prices)
        trades.append({
            **{k2: sig[k2] for k2 in ("symbol", "direction", "dip_time", "arm_time", "signal_time", "entry_time",
                                      "support", "target", "invalidation", "stop", "atr15", "depth", "depth_bucket",
                                      "weekday", "signal_slot", "hour_bucket", "year", "trend_1h", "trend_4h")},
            "entry": sig["entry_open"], "exit_price_avg": exit_px,
            "exit_time": pd.Timestamp(exit_ns, tz="UTC").tz_convert(book.b15.index.tz),
            "exit_reason": REASONS[int(reason)], "risk_usd": R,
            "gross_r": pnl / R, "net_r": (pnl - 2 * cost) / R, "cost_r": 2 * cost / R,
            "mfe_r": mfe / R, "mae_r": mae / R, "giveback_r": mfe / R - pnl / R,
            "target_r": (T - E) / R,
            "hold_minutes": (exit_ns - ns([sig["entry_time"]])[0]) / 60e9,
            "entry_position_pct": 100.0 * (E - HL) / (T - HL),
            "gap_arm": gap_arm, "gap_trigger": gap_trig, "gap_flag": gap_arm or gap_trig,
            "signal_bar": t, "trend_state": bool(sig["trend_1h"] and sig["trend_4h"]),
        })
    return trades, r


def pool_keys(book: Book, state: pd.DataFrame) -> pd.DataFrame:
    """Per 15m signal bar: matching keys for the random benchmark."""
    end = book.b15["end"]
    so = book.b15["end"].dt.normalize() + pd.Timedelta(hours=9, minutes=30)
    hb = ((end - pd.Timedelta(minutes=1) - so) // pd.Timedelta(hours=1)).astype(int)
    trend = (state["trend_1h"].to_numpy() & state["trend_4h"].to_numpy())
    ok = np.isfinite(book.atr15) & (np.arange(len(end)) + 1 < len(end))
    return pd.DataFrame({"bar": np.arange(len(end)), "hour": hb.to_numpy(), "year": end.dt.year.to_numpy(),
                         "trend": trend, "ok": ok})


def random_benchmark(book: Book, keys: pd.DataFrame, trades: list, exit_kind: str, cost: float,
                     draws: int, rng: np.random.Generator):
    """For each trade: `draws` matched random entries. Returns (gross_r, net_r) arrays (n_trades, draws)."""
    k = KINDS[exit_kind]
    kk = keys[keys["ok"]]
    groups = {key: g["bar"].to_numpy() for key, g in kk.groupby(["hour", "year", "trend"])}
    n = len(trades)
    G = np.full((n, draws), np.nan); N = np.full((n, draws), np.nan)
    for i, tr in enumerate(trades):
        t = tr["signal_bar"]
        key = (int(keys["hour"].iloc[t]), int(keys["year"].iloc[t]), bool(tr["trend_state"]))
        pool = groups.get(key)
        if pool is None or len(pool) == 0:
            continue
        bars = rng.choice(pool, size=draws, replace=True)
        j = bars + 1
        E = book.b_open[j]
        kstop = tr["risk_usd"] / tr["atr15"]
        Rr = kstop * book.atr15[bars]
        st = E - Rr
        T = E + tr["target_r"] * Rr
        pnl, *_ = simulate_many(book.mo, book.mh, book.ml, book.mc, book.m15, book.b_close, book.b_low,
                                book.b_m0, book.b_m1, book.b_m0[j], E, st, T, k, book.ts_m[j], book.ts_mode[j])
        G[i] = pnl / Rr
        N[i] = (pnl - 2 * cost) / Rr
    return G, N
