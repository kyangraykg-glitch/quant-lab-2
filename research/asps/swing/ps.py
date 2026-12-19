"""Protocol S: direction-first measurement of the daily swing premise P-S (SWING_PS_SPEC.md; contract ps_contract.json).

No trading rules: recognition of P-S events at the daily close, matched controls, forward returns, path races and
a descriptive exposure book. Daily bars are built from regular-session 1-minute bars. Every recognition input at
session t uses only sessions <= t; the trend context and the areas are fixed at the correction-start session h < t.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
DEV = ASPS / "dev"
SYMS = ("SPY", "QQQ", "IWM")
YEARS = (2016, 2021)

# frozen definition constants (spec section 3)
ATR_N = 14
EMA_FAST, EMA_SLOW = 9, 20
FRACTAL = 2
HIGH_LOOKBACK = 20          # h: session whose high is the highest of the last 20 sessions
MIN_SESS_H_TO_T = 3         # t - h >= 3
MIN_DEPTH_ATR = 1.5         # H - L >= 1.5 ATR_h
SWEEP_ATR = 0.25            # L >= last swing low (as of h) - 0.25 ATR_h
AREA_LOOKBACK = 120         # swing highs confirmed by h with index in [h-120, h], below H
AREA_TOL_ATR = 0.5          # |L - level| <= 0.5 ATR_h
TRIGGER_WINDOW = 3          # t - session(L) <= 3
INVALIDATION_BUF_ATR = 0.1  # descriptive invalidation = L - 0.1 ATR_h
HORIZONS = (1, 2, 3, 5, 10, 20)
COST_PS = 0.04 + 0.02 + 0.01  # stressed round trip + entry slippage + exit trade-through, $/share


# ===================================================================== data
def load_minutes(sym):
    if sym not in SYMS:
        raise PermissionError(f"refused instrument {sym}")
    paths = sorted((DEV / "data/cache/lab5").glob(f"{sym}_sip_split_1m_*.csv.gz"))
    if [p.name.rsplit("_", 1)[-1] for p in paths] != [f"{y}.csv.gz" for y in range(YEARS[0], YEARS[1] + 1)]:
        raise ValueError("minute files must cover exactly 2016-2021")
    x = pd.concat([pd.read_csv(p, index_col="start", float_precision="round_trip") for p in paths])
    x.index = pd.to_datetime(x.index, utc=True)
    x = x.sort_index()
    x = x[~x.index.duplicated()]
    if x.index.max().year > YEARS[1]:
        raise ValueError("data beyond 2021")
    return x


def sessions():
    from lab5 import config, data
    c = config.load()
    c._d["periods"]["dev_end"] = f"{YEARS[1]}-12-31"
    s = data.dev_sessions(c)
    return s[s.index.year <= YEARS[1]]


def reserved():
    return pd.DatetimeIndex(pd.read_csv(DEV / "replay_reserved_sessions_2016_2021.csv").session)


@dataclass
class Daily:
    sym: str
    d: pd.DataFrame          # index session; open high low close
    mt: np.ndarray           # RTH minute start (ns)
    mo: np.ndarray
    mh: np.ndarray
    ml: np.ndarray
    sfirst: np.ndarray       # first RTH minute index of each session (-1 if none)
    slast: np.ndarray


def build_daily(sym, x, sess):
    t = x.index.asi8
    o0 = sess.open.dt.tz_convert("UTC").values.astype("datetime64[ns]").astype(np.int64)
    c0 = sess.close.dt.tz_convert("UTC").values.astype("datetime64[ns]").astype(np.int64)
    a = np.searchsorted(t, o0, "left")
    b = np.searchsorted(t, c0, "left")        # minutes starting before the close
    keep = np.zeros(len(t), bool)
    for i, j in zip(a, b):
        keep[i:j] = True
    y = x[keep]
    mt = y.index.asi8
    a2 = np.searchsorted(mt, o0, "left")
    b2 = np.searchsorted(mt, c0, "left")
    o, h, l, c = (y[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    rows = []
    for i, j in zip(a2, b2):
        rows.append((o[i], h[i:j].max(), l[i:j].min(), c[j - 1]) if j > i else (np.nan,) * 4)
    d = pd.DataFrame(rows, index=sess.index, columns=["open", "high", "low", "close"])
    if d.isna().any().any():
        raise ValueError(f"{sym}: sessions without regular-hours minutes")
    return Daily(sym, d, mt, o, h, l, a2, b2 - 1)


# ===================================================================== indicators and swings
def indicators(d):
    pc = d.close.shift(1)
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    tr.iloc[0] = d.high.iloc[0] - d.low.iloc[0]
    atr = tr.ewm(alpha=1 / ATR_N, adjust=False).mean()
    atr[: ATR_N - 1] = np.nan
    e9 = d.close.ewm(span=EMA_FAST, adjust=False).mean()
    e20 = d.close.ewm(span=EMA_SLOW, adjust=False).mean()
    e20[: 3 * EMA_SLOW] = np.nan                          # EMA warm-up
    hh = d.high.rolling(HIGH_LOOKBACK).max().eq(d.high)
    return atr.to_numpy(), e9.to_numpy(), e20.to_numpy(), hh.to_numpy()


def fractals(high, low, k=FRACTAL):
    """Swing at i if strictly above the k sessions before and >= the k sessions after; usable from i + k."""
    n = len(high)
    sh, sl = np.zeros(n, bool), np.zeros(n, bool)
    for i in range(k, n - k):
        sh[i] = high[i] > high[i - k:i].max() and high[i] >= high[i + 1:i + k + 1].max()
        sl[i] = low[i] < low[i - k:i].min() and low[i] <= low[i + 1:i + k + 1].min()
    return sh, sl


def asof_swings(flags, vals, j, k=FRACTAL):
    """Confirmed swings as of session j: indices i with i + k <= j."""
    idx = np.nonzero(flags[: max(j - k + 1, 0)])[0]
    return idx, vals[idx]


def context(j, sh, sl, high, low, e9, e20):
    """Uptrend context at session j (inputs <= j only)."""
    if np.isnan(e20[j]):
        return False
    ih, vh = asof_swings(sh, high, j)
    il, vl = asof_swings(sl, low, j)
    if len(vh) < 2 or len(vl) < 2:
        return False
    return bool(vh[-1] > vh[-2] and vl[-1] > vl[-2] and e9[j] > e20[j])


# ===================================================================== recognition
def scan(D, res):
    """-> (events DataFrame, per-session state DataFrame). State is used for the controls."""
    d = D.d
    high, low, close = d.high.to_numpy(), d.low.to_numpy(), d.close.to_numpy()
    atr, e9, e20, hh = indicators(d)
    sh, sl = fractals(high, low)
    n = len(d)
    isres = d.index.isin(res)
    ctx = np.array([context(j, sh, sl, high, low, e9, e20) for j in range(n)])
    ev, st = [], []
    last_h, fired = -1, False
    for t in range(n):
        hprev = last_h
        if hh[t]:
            last_h, fired = t, False           # a new 20-session high starts a new correction candidate
        state = {"i": t, "session": d.index[t], "ctx": bool(ctx[t]), "pullback": False, "event": False, "post_event": False}
        h = hprev if not hh[t] else -1         # the correction is measured from the last high before t
        if h >= 0 and t - h >= MIN_SESS_H_TO_T and ctx[h] and not np.isnan(atr[h]):
            H, A = high[h], atr[h]
            seg = low[h + 1:t + 1]
            li = h + 1 + int(np.argmin(seg))
            L = low[li]
            il, vl = asof_swings(sl, low, h)
            slh = vl[-1]
            if H - L >= MIN_DEPTH_ATR * A and L >= slh - SWEEP_ATR * A:
                state["pullback"] = True
                state["post_event"] = fired
                ih, vh = asof_swings(sh, high, h)
                lv = [v for i, v in zip(ih, vh) if i >= h - AREA_LOOKBACK and v < H] + [slh]
                touched = [v for v in lv if abs(L - v) <= AREA_TOL_ATR * A]
                trig = close[t] > high[t - 1] and t - li <= TRIGGER_WINDOW
                holds = [v for v in touched if close[t] >= v]
                if not fired and touched and trig and holds and not isres[t]:
                    fired = True
                    state["event"] = True
                    ev.append({"instrument": D.sym, "i": t, "session": d.index[t], "h": h, "h_session": d.index[h],
                               "l_i": li, "H": H, "L": L, "atr_h": A, "atr_t": atr[t], "depth_atr": (H - L) / A,
                               "area": max(holds), "n_areas_touched": len(touched),
                               "area_is_swing_low": bool(max(holds) == slh), "sess_h_to_t": t - h,
                               "sess_l_to_t": t - li, "close": close[t], "invalidation": L - INVALIDATION_BUF_ATR * A})
        state["reserved"] = bool(isres[t])
        st.append(state)
    cols = ["instrument", "i", "session", "h", "h_session", "l_i", "H", "L", "atr_h", "atr_t", "depth_atr", "area",
            "n_areas_touched", "area_is_swing_low", "sess_h_to_t", "sess_l_to_t", "close", "invalidation"]
    return pd.DataFrame(ev, columns=cols), pd.DataFrame(st), atr


# ===================================================================== outcomes (evaluation only)
def forward(D, i, atr_ref, entry_at="open"):
    """Net forward returns (ATR units at decision) from session i's signal; entry next open (or close i)."""
    d = D.d
    n = len(d)
    if i + 1 >= n:
        return None
    o, c = d.open.to_numpy(), d.close.to_numpy()
    entry = o[i + 1] if entry_at == "open" else c[i]
    out = {"gap_atr": (o[i + 1] - c[i]) / atr_ref, "entry": entry}
    for k in HORIZONS:
        j = i + k
        if j < n:
            out[f"r{k}"] = (c[j] - entry - COST_PS) / atr_ref
            out[f"r{k}_pct"] = (c[j] - COST_PS) / entry - 1
            if entry_at == "open":
                out[f"on{k}"] = float(sum(o[m] - c[m - 1] for m in range(i + 2, j + 1))) / atr_ref
                out[f"id{k}"] = float(sum(c[m] - o[m] for m in range(i + 1, j + 1))) / atr_ref
        else:
            out[f"r{k}"] = np.nan
    return out


def race(D, i, entry, inv, horizon=20):
    """Path from the next-session open: stop first in the same minute; gaps fill at the open. -> (+1R, +2R) outcomes."""
    R = entry - inv
    if not R > 0:
        return 0.0, 0.0, R
    n = len(D.d)
    a = D.sfirst[i + 1]
    b = D.slast[min(i + horizon, n - 1)]
    lo, hi = D.ml[a:b + 1], D.mh[a:b + 1]
    stop = np.nonzero(lo <= inv)[0]
    s0 = stop[0] if len(stop) else np.inf
    res = []
    for m in (1, 2):
        tg = np.nonzero(hi >= entry + m * R)[0]
        t0 = tg[0] if len(tg) else np.inf
        res.append(np.nan if np.isinf(s0) and np.isinf(t0) else (1.0 if t0 < s0 else 0.0))
    return res[0], res[1], R


def block_ci(values, blocks, n_boot=10000, seed=20261219):
    v = np.asarray(values, float)
    b = np.asarray(blocks)
    ub = np.unique(b)
    if len(v) == 0:
        return [np.nan, np.nan]
    groups = [v[b == u] for u in ub]
    rng = np.random.default_rng(seed)
    means = np.empty(n_boot)
    for k in range(n_boot):
        pick = rng.integers(0, len(groups), len(groups))
        s = np.concatenate([groups[p] for p in pick])
        means[k] = s.mean()
    return [float(np.quantile(means, .025)), float(np.quantile(means, .975))]
