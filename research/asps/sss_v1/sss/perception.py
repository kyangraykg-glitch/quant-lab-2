"""Perception (spec section 2): regular-session anchored bars, ATR14 Wilder, S2 swings (k = 2 own-timeframe
ATR) on 1H/4H, strict-left / inclusive-right n = 2 fractals on 5m/15m, EMA 5/9/20 with the inherited
warm-up and invalid-bar exclusion, prior day/week levels. Every function is reused from the pinned
inherited modules; this file only adapts their outputs into reference records with separate extreme,
confirmation and availability times."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import inherited as INH  # noqa: F401  (puts the inherited packages on sys.path)
from lab2 import bars as LB
from lab2.indicators import atr as wilder_atr
from lab5.ema.core import emas
from lab5.structure import s2 as S2
from lab5.structure.common import fractal_idx, records, finish

from .types import StructuralReference

MIN = 60 * 10**9


def ns(x) -> np.ndarray:
    return pd.DatetimeIndex(x).as_unit("ns").asi8


@dataclass
class TF:
    """One timeframe's completed bars as arrays (raw prices)."""
    name: str
    start: np.ndarray
    end: np.ndarray
    O: np.ndarray
    H: np.ndarray
    L: np.ndarray
    C: np.ndarray
    A: np.ndarray            # ATR14 Wilder of this timeframe
    valid: np.ndarray        # coverage >= inherited min_coverage_flag
    short: np.ndarray        # shortened final bar (early close or session end) - explicit
    session: np.ndarray      # session ordinal
    last_of_session: np.ndarray
    gap_before: np.ndarray = None   # the immediately preceding grid bar is absent (fully missing minutes)


@dataclass
class Market:
    instrument: str
    sess: pd.DataFrame
    tf: dict                 # name -> TF
    m1: dict                 # 1-minute arrays for execution
    swings: dict             # tf -> list[StructuralReference] in confirmation order
    ema: dict                # tf -> dict(e5,e9,e20,known)
    levels: list             # PD/PW StructuralReference (avail at session open)
    cfg: dict


def gap_before(b, sess, minutes):
    """The inherited aggregation emits no row for a bar with no minutes at all, so a missing observation is
    invisible to `low_coverage`. Flag bars whose immediate predecessor on the exchange-session grid is absent
    (within the session: slot k-1; at a session's first slot: the last slot of the previous calendar
    session). Used to block decisions and to exclude EMA knownness, never to alter inherited values."""
    tf = minutes * MIN
    sid = pd.Index(sess.index).get_indexer(pd.DatetimeIndex(b["session"]))
    o = ns(sess["open"])
    cl = ns(sess["close"])
    k = (ns(b.index) - o[sid]) // tf
    last_k = (cl - o - 1) // tf
    present = set(zip(sid.tolist(), k.tolist()))
    out = np.zeros(len(b), bool)
    for i, (si, ki) in enumerate(zip(sid.tolist(), k.tolist())):
        if ki > 0:
            out[i] = (si, ki - 1) not in present
        elif si > 0:
            out[i] = (si - 1, int(last_k[si - 1])) not in present
    return out


def _tf(name, b, sess, minutes):
    s = pd.Index(sess.index).get_indexer(pd.DatetimeIndex(b["session"]))
    return TF(name, ns(b.index), ns(b["end"]), *(b[k].to_numpy(float) for k in ("open", "high", "low", "close")),
              b["atr"].to_numpy(float), ~b["low_coverage"].to_numpy(bool), b["short_bar"].to_numpy(bool), s,
              b["last_of_session"].to_numpy(bool), gap_before(b, sess, minutes))


def _ema(b, sess, cfg, inh, gap=None):
    """Inherited EMA recursion (lab5.ema.core.emas) with the inherited restart on a missing exchange session,
    100-bar warm-up and 20-bar invalid-bar exclusion. `known` is False whenever the value is unknown; it
    never defaults to neutral."""
    valid = ~b["low_coverage"].to_numpy(bool)
    pos = pd.Index(sess.index).get_indexer(pd.DatetimeIndex(b["session"]))
    restart = np.r_[True, np.diff(pos) > 1] if len(pos) else np.zeros(0, bool)
    e = emas(b["close"].to_numpy(float), valid, restart, cfg["perception"]["ema_periods"])
    n = len(valid)
    known = np.zeros(n, bool)
    seg = np.cumsum(restart)
    cnt, ex = 0, 0
    for i in range(n):
        if restart[i]:
            cnt = 0
        if valid[i]:
            cnt += 1
        else:
            ex = inh["ema_invalid_bar_exclusion"] + 1
        if gap is not None and gap[i] and not restart[i]:
            ex = max(ex, inh["ema_invalid_bar_exclusion"])   # a missing bar is an invalid observation
        known[i] = valid[i] and cnt > inh["ema_warmup_bars"] and ex == 0 and np.isfinite(e[i]).all()
        ex = max(0, ex - 1)
    return {"e5": e[:, 0], "e9": e[:, 1], "e20": e[:, 2], "known": known, "segment": seg}


def _swing_refs(df, tf, kind):
    out = []
    for r in df.itertuples(index=False):
        rid = f"{tf}|{'H' if r.type == 1 else 'L'}|{int(r.ext_start)}|{int(r.c)}"
        out.append(StructuralReference(rid, kind, tf, int(r.type), float(r.price), int(r.ext_idx), int(r.e),
                                       int(r.c_idx), int(r.c)))
    return out


def _fractals(b, minutes, n, tf):
    hi, lo = fractal_idx(b, n)
    df = pd.concat([records(b, 1, hi, hi + n), records(b, -1, lo, lo + n)], ignore_index=True)
    df = finish(df, minutes)
    return _swing_refs(df, tf, f"swing_{tf}")


def _levels(rth, sess):
    """Prior-day and prior-week high/low, known at the session open (same construction as the inherited
    lab5.events.session_frame: previous session; previous calendar week)."""
    d = rth.groupby("session").agg(high=("high", "max"), low=("low", "min"))
    d.index = pd.DatetimeIndex(d.index)
    wk = d.index.to_period("W")
    w = d.groupby(wk).agg(wh=("high", "max"), wl=("low", "min")).shift(1)
    pdh, pdl = d["high"].shift(1), d["low"].shift(1)
    pwh, pwl = w.loc[wk, "wh"].to_numpy(), w.loc[wk, "wl"].to_numpy()
    opens = ns(sess["open"].reindex(d.index))
    out = []
    for i, s in enumerate(d.index):
        sid = str(s.date())
        for kind, side, px in (("PD", 1, pdh.iat[i]), ("PD", -1, pdl.iat[i]), ("PW", 1, pwh[i]), ("PW", -1, pwl[i])):
            if np.isfinite(px):
                out.append(StructuralReference(f"{kind}|{'H' if side == 1 else 'L'}|{sid}", kind, "1d", side,
                                               float(px), -1, int(opens[i]), -1, int(opens[i])))
    return out


def build(instrument: str, minutes_utc: pd.DataFrame, sess: pd.DataFrame, cfg: dict | None = None) -> Market:
    cfg = cfg or INH.load_config()
    inh = INH.resolve()
    rth = LB.rth_minutes(minutes_utc, sess)
    cov = inh["min_coverage_flag"]
    raw = {"1m": rth}
    for name, m in cfg["bars_minutes"].items():
        b = LB.aggregate(rth, sess, m, cov)
        b["atr"] = wilder_atr(b, cfg["perception"]["atr_length"])
        raw[name] = b
    tfs = {k: _tf(k, raw[k], sess, m) for k, m in cfg["bars_minutes"].items()}
    swings = {}
    k = cfg["perception"]["s2_k_atr"]
    for name in cfg["perception"]["s2_timeframes"]:
        swings[name] = _swing_refs(S2.zigzag(raw, name, k), name, f"swing_{name}")
    for name in cfg["perception"]["fractal_timeframes"]:
        swings[name] = _fractals(raw[name], rth, cfg["perception"]["fractal_n"], name)
    ema = {name: _ema(raw[name], sess, cfg, inh, tfs[name].gap_before) for name in cfg["perception"]["ema_timeframes"]}
    t = ns(rth.index)
    sid = pd.Index(sess.index).get_indexer(pd.DatetimeIndex(rth["session"]))
    close_ns = ns(sess["close"])
    flat = cfg["execution"]["flat_minutes_before_close"] * MIN
    m1 = {"t": t, "open": rth["open"].to_numpy(float), "high": rth["high"].to_numpy(float),
          "low": rth["low"].to_numpy(float), "close": rth["close"].to_numpy(float), "sid": sid,
          "sess_close": close_ns, "sess_open": ns(sess["open"]), "flat_ns": close_ns - flat}
    return Market(instrument, sess, tfs, m1, swings, ema, _levels(rth, sess), cfg)


def raw_bars(minutes_utc, sess, cfg=None):
    """The inherited bar dictionary (for reproduction tests)."""
    cfg = cfg or INH.load_config()
    inh = INH.resolve()
    rth = LB.rth_minutes(minutes_utc, sess)
    out = {"1m": rth}
    for name, m in cfg["bars_minutes"].items():
        b = LB.aggregate(rth, sess, m, inh["min_coverage_flag"])
        b["atr"] = wilder_atr(b, cfg["perception"]["atr_length"])
        out[name] = b
    return out
