"""Stage 1A chart review: truncated panels, page drawing, the Q27 selection and the answer key.

panels() takes only bars that closed at or before t (a forming 1h or 4h bar is not shown) and the
prior session's regular-session high and low. draw_page() draws exactly the panels it is given;
the blank packet passes no detector output. Selection uses the trend states known at each
candidate t (rules section 11, Q27 as revised, Q59). Nothing here reads a price after t."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab2.config import ns

from . import structure as st
from .structure import state as stt

PANELS = ("4h", "1h", "15m", "5m")


# ---------------------------------------------------------------- truncated panels
def panels(cfg, bars: dict, t_ns: int) -> dict:
    """Closed bars (end <= t) for each panel, numbered 0 for the last bar, -1, -2 ... before it."""
    p = cfg["chart_review.panels"]
    out = {}
    b15 = bars["15m"]
    sess_t = b15["session"].to_numpy()[np.searchsorted(ns(b15["end"]), t_ns, side="right") - 1]
    for tf in PANELS:
        b = bars[tf]
        b = b.loc[ns(b["end"]) <= t_ns]
        if tf == "4h":
            b = b.iloc[-p["4h_bars"]:]
        elif tf == "1h":
            b = b.iloc[-p["1h_bars"]:]
        else:
            n = p["15m_sessions"] if tf == "15m" else p["5m_sessions"]
            keep = pd.Index(pd.unique(b["session"].to_numpy()))
            keep = keep[keep <= sess_t][-n:]
            b = b[b["session"].isin(keep)]
        b = b.copy()
        b["bar"] = np.arange(-len(b) + 1, 1)
        out[tf] = b
    rth = bars["1m"]
    prev = rth.loc[(rth["session"] < sess_t) & (ns(rth.index) < t_ns)]
    if len(prev):
        last = prev["session"].iloc[-1]
        day = prev[prev["session"] == last]
        out["pdh"], out["pdl"] = float(day["high"].max()), float(day["low"].min())
    else:
        out["pdh"] = out["pdl"] = float("nan")
    out["t_ns"] = int(t_ns)
    return out


def _candles(ax, b, fs):
    x = b["bar"].to_numpy()
    o, h, l, c = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    up = c >= o
    ax.vlines(x, l, h, color="black", linewidth=0.7)
    for col, m in (("white", up), ("black", ~up)):
        ax.bar(x[m], np.maximum(np.abs(c - o)[m], 1e-9), bottom=np.minimum(o, c)[m], width=0.6,
               color=col, edgecolor="black", linewidth=0.6)


def draw_page(fig, cfg, pn: dict, chart_id: str, overlay: dict | None = None, title_extra: str = ""):
    """One chart page: 4h, 1h, 15m and 5m panels, bar numbers on x, price grid, prior-day high and
    low. overlay (answer key only): {panel: [(bar, price, type, label)]}."""
    import matplotlib.ticker as mt
    fs = cfg["stage1a.chart.font_size"]
    every = cfg["stage1a.chart.bar_label_every"]
    axes = fig.subplots(2, 2)
    fig.suptitle(f"Chart {chart_id}{title_extra}", fontsize=fs + 4, fontweight="bold")
    for ax, tf in zip(axes.ravel(), PANELS):
        b = pn[tf]
        _candles(ax, b, fs)
        lo, hi = b["low"].min(), b["high"].max()
        for name, lvl in (("PDH", pn["pdh"]), ("PDL", pn["pdl"])):
            if cfg["stage1a.chart.prior_day_levels"] and not np.isnan(lvl):
                ax.axhline(lvl, color="tab:blue", linestyle="--", linewidth=0.8)
                ax.annotate(name, (1.0, lvl), xycoords=("axes fraction", "data"), fontsize=fs,
                            color="tab:blue", ha="left", va="center")
                lo, hi = min(lo, lvl), max(hi, lvl)
        pad = (hi - lo) * 0.04 or 1.0
        ax.set_ylim(lo - pad, hi + pad)
        first = int(b["bar"].min())
        ax.set_xlim(first - 1, 1)
        ticks = np.arange(0, first - 1, -every)
        ax.set_xticks(ticks)
        ax.set_xticklabels([str(int(v)) for v in ticks], fontsize=fs)
        ax.xaxis.set_minor_locator(mt.MultipleLocator(1))
        ax.tick_params(axis="y", labelsize=fs)
        ax.grid(True, which="major", linewidth=0.4, alpha=0.6)
        ax.set_title(f"{tf} panel ({len(b)} bars; bar 0 = last closed bar)", fontsize=fs + 2)
        if overlay and tf in overlay:
            for bar, price, typ, label in overlay[tf]:
                ax.annotate(label, (bar, price), xytext=(0, 8 if typ == 1 else -14),
                            textcoords="offset points", fontsize=fs - 1, ha="center",
                            color="tab:red" if typ == 1 else "tab:green")
                ax.plot([bar], [price], marker="v" if typ == 1 else "^", color="tab:red" if typ == 1 else "tab:green",
                        markersize=5)
    fig.tight_layout(rect=(0, 0, 0.97, 0.95))


# ---------------------------------------------------------------- selection (Q27, Q59)
def vote_table(cfg, bars: dict, raw: dict) -> pd.DataFrame:
    """For every 15m close: each definition's major trend state (default reading) known then, and
    the 4-of-7 vote."""
    b15 = bars["15m"]
    end = ns(b15["end"])
    out = pd.DataFrame({"end": end})
    for sid in st.IDS:
        tl, _ = stt.timeline(raw[sid]["major"], b15, cfg["events.break_buffer_atr"], cfg["structure.trend_default"])
        out[sid] = tl["state"].to_numpy()
    s = out[list(st.IDS)]
    out["n_bull"] = (s == "bullish").sum(axis=1)
    out["n_bear"] = (s == "bearish").sum(axis=1)
    v = cfg["chart_review.state_vote_min"]
    out["stratum"] = np.where(out["n_bull"] >= v, "bullish", np.where(out["n_bear"] >= v, "bearish", "no_majority"))
    return out


def candidates(cfg, bars: dict, votes: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """15m closes between window_start and window_end ET with the panels' history and ATR15."""
    b15 = bars["15m"]
    tz = cfg["lock.tz"]
    end_et = pd.DatetimeIndex(b15["end"]).tz_convert(tz)
    hm = end_et.strftime("%H:%M")
    ok = (hm >= cfg["chart_review.window_start"]) & (hm <= cfg["chart_review.window_end"])
    ok &= ~np.isnan(b15["atr"].to_numpy(float))
    end = ns(b15["end"])
    for tf, key in (("4h", "stage1a.selection.min_context_bars"), ("1h", "stage1a.selection.min_major_bars")):
        n_closed = np.searchsorted(ns(bars[tf]["end"]), end, side="right")
        ok &= n_closed >= cfg[key]
    c = votes.loc[ok].copy()
    c["symbol"] = symbol
    c["session"] = b15["session"].to_numpy()[ok]
    c["year"] = pd.DatetimeIndex(c["session"]).year
    return c


def select(cfg, cands: dict[str, pd.DataFrame]) -> tuple[list[dict], list[dict]]:
    """Q59: slots alternate SPY and QQQ; years = every year twice plus extra years drawn without
    replacement; strata 10 / 10 / 4 shuffled; one uniform draw per slot from its (symbol, year,
    stratum) cell, never reusing a session for a symbol; an empty cell falls back to the same
    symbol and stratum in any year (logged)."""
    rng = np.random.default_rng(cfg["chart_review.seed"])
    n = cfg["chart_review.charts"]
    years = list(cfg["chart_review.years"])
    per = cfg["chart_review.min_per_year"]
    extra = n - per * len(years)
    ylist = years * per + list(rng.choice(years, size=extra, replace=False))
    ylist = list(rng.permutation(ylist))
    strata = [s for s, k in cfg["chart_review.strata"].items() for _ in range(k)]
    strata = list(rng.permutation(strata))
    syms = cfg["chart_review.alternate_symbols"]
    used = {s: set() for s in syms}
    picks, log = [], []
    for k in range(n):
        sym, yr, stratum = syms[k % len(syms)], int(ylist[k]), str(strata[k])
        c = cands[sym]
        cell = c[(c["year"] == yr) & (c["stratum"] == stratum) & ~c["session"].isin(used[sym])]
        fell_back = False
        if len(cell) == 0:
            cell = c[(c["stratum"] == stratum) & ~c["session"].isin(used[sym])]
            fell_back = True
        row = cell.iloc[int(rng.integers(len(cell)))]
        if cfg["stage1a.selection.one_chart_per_session"]:
            used[sym].add(row["session"])
        cid = f"C{k + 1:02d}"
        picks.append({"chart_id": cid, "symbol": sym, "t_ns": int(row["end"]), "stratum": stratum,
                      "year_slot": yr, "fell_back": fell_back, "cell_size": int(len(cell))})
        log.append({"chart_id": cid, "slot": k, "symbol": sym, "year_slot": yr, "stratum": stratum,
                    "cell_size": int(len(cell)), "fell_back": fell_back})
    return picks, log


# ---------------------------------------------------------------- answer key
def _bar_of(b: pd.DataFrame, t_ns) -> np.ndarray:
    """Panel bar number containing each time (start <= t < end), NaN outside the panel."""
    s, e = ns(b.index), ns(b["end"])
    t_ns = np.atleast_1d(np.asarray(t_ns, dtype="int64"))
    k = np.searchsorted(s, t_ns, side="right") - 1
    ok = (k >= 0) & (t_ns < e[np.clip(k, 0, None)])
    out = np.full(len(t_ns), np.nan)
    out[ok] = b["bar"].to_numpy()[k[ok]]
    return out


def _minute_index(minutes, t_ns):
    return np.searchsorted(ns(minutes.index), np.asarray(t_ns, dtype="int64"), side="left")


def panel_table(b: pd.DataFrame, minutes: pd.DataFrame) -> list[dict]:
    """Per bar: number, high, low, the regular-session minute ordinal of its first high and low
    minute and of its close (for the owner's lag in the scorer)."""
    rows = []
    t = ns(minutes.index)
    hi, lo = minutes["high"].to_numpy(float), minutes["low"].to_numpy(float)
    for (start, r) in b.iterrows():
        a = np.searchsorted(t, ns(pd.DatetimeIndex([start]))[0], side="left")
        z = np.searchsorted(t, ns(pd.DatetimeIndex([r["end"]]))[0], side="left")
        rows.append({"bar": int(r["bar"]), "high": float(r["high"]), "low": float(r["low"]),
                     "high_min": int(a + np.flatnonzero(hi[a:z] == r["high"])[0]),
                     "low_min": int(a + np.flatnonzero(lo[a:z] == r["low"])[0]), "close_min": int(z)})
    return rows


def key_for_chart(cfg, bars: dict, raw: dict, tls: dict, pick: dict, pn: dict) -> dict:
    """Detector output for one chart, mapped to panel bar numbers. Written, not shown, until scoring."""
    t = pick["t_ns"]
    minutes = bars["1m"]
    atr15 = float(bars["15m"]["atr"].to_numpy()[np.searchsorted(ns(bars["15m"]["end"]), t, side="right") - 1])
    key = {**pick, "t": str(pd.Timestamp(t, tz="UTC").tz_convert(cfg["lock.tz"])), "atr15_t": atr15,
           "pdh": pn["pdh"], "pdl": pn["pdl"],
           "panels": {tf: panel_table(pn[tf], minutes) for tf in ("1h", "15m")},
           "panel_first_bar": {tf: int(pn[tf]["bar"].min()) for tf in PANELS}, "definitions": {}}
    for sid in st.IDS:
        sw = st.swings_at(raw[sid], t)
        d = {"trend_major": {r: stt.trend(sw["major"], r) for r in stt.READINGS},
             "trend_internal": {r: stt.trend(sw["internal"], r) for r in stt.READINGS}}
        for role, panel in (("major", "1h"), ("internal", "15m"), ("context", "4h")):
            s = sw[role]
            rows = []
            for _, r in s.iterrows():
                bar = _bar_of(pn[panel], r["e"])[0]
                if np.isnan(bar):
                    continue
                rows.append({"type": int(r["type"]), "price": float(r["price"]), "bar": int(bar),
                             "bar_15m": None if np.isnan(_bar_of(pn["15m"], r["e"])[0]) else int(_bar_of(pn["15m"], r["e"])[0]),
                             "c_bar": None if np.isnan(_bar_of(pn[panel], r["c"] - 1)[0]) else int(_bar_of(pn[panel], r["c"] - 1)[0]),
                             "e_min": int(_minute_index(minutes, r["e"])), "c_min": int(_minute_index(minutes, r["c"])),
                             "tf": r["tf"]})
            d[role] = rows
        tl, ev = tls[sid]
        now = stt.at(tl, t)
        prot = None
        if now["prot_type"] != 0:
            pr = raw[sid]["major"].iloc[now["prot_id"]]
            prot = {"type": now["prot_type"], "price": now["prot_price"],
                    "bar_1h": None if np.isnan(_bar_of(pn["1h"], pr["e"])[0]) else int(_bar_of(pn["1h"], pr["e"])[0]),
                    "bar_15m": None if np.isnan(_bar_of(pn["15m"], pr["e"])[0]) else int(_bar_of(pn["15m"], pr["e"])[0])}
        d["state"], d["protected"] = now["state"], prot
        first15 = int(ns(pn["15m"].index)[0])
        d["breaks"] = [{"kind": x["kind"], "dir": x["dir"], "level": float(x["level"]),
                        "bar_15m": int(_bar_of(pn["15m"], x["end"] - 1)[0])}
                       for x in ev if first15 < x["end"] <= t]
        key["definitions"][sid] = d
    return key
