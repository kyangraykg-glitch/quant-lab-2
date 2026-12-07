"""Lab 3 detector-check charts: what the detector saw at the signal, nothing after the entry bar."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from lab2.charts import _candles, _hline, _xlabels
from lab2.config import ns


def render(sig: dict, b15, b1h, piv15, piv1h, sign: float, path, n15: int, n1h: int, dpi: int):
    t = sig["signal_bar"]
    sig_ns = ns([sig["signal_time"]])[0]
    anchor = sig["line_i1"] if sig["setup"] == "B" else int(np.searchsorted(ns(b15.index), ns([sig["H_prev_time"]])[0]))
    i0 = max(0, min(t - n15, anchor - 6))
    w15 = b15.iloc[i0:t + 2]
    w1h = b1h.loc[ns(b1h["end"]) <= sig_ns].iloc[-n1h:]
    d = sig["direction"]
    hl_name = "HL" if d == "long" else "LH"
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(13, 10), gridspec_kw={"height_ratios": [1, 1.4]})

    # 1h panel: confirmed 1h pivots known at the signal, HL and the target
    _candles(a1, w1h)
    _xlabels(a1, w1h.index, max(1, len(w1h) // 10))
    s1 = ns(w1h.index)
    for pv, is_hi in ((piv1h[0], True), (piv1h[1], False)):
        k = pv.known(sig_ns)
        for p_ns, price in zip(pv.start_ns[:k], pv.price[:k]):
            j = np.searchsorted(s1, p_ns)
            if j < len(s1) and s1[j] == p_ns:
                real_hi = is_hi == (sign > 0)
                a1.scatter(j, sign * price, marker="v" if real_hi else "^", color="black", s=22, zorder=5)
    a1.set_xlim(-1, len(w1h) + 6)
    if np.isfinite(sig["target"]):
        _hline(a1, sig["target"], "T", "target")
    _hline(a1, sig["invalidation"], "HL", hl_name)
    a1.set_title("1h bars closed by the signal. Triangles: confirmed 1h pivots (trend, HL, target)", fontsize=8)

    # 15m panel up to and including the entry bar
    _candles(a2, w15)
    _xlabels(a2, w15.index, max(1, len(w15) // 12))
    a2.set_xlim(-1, len(w15) + 8)
    st = ns(w15.index)
    for pv, is_hi in ((piv15[0], True), (piv15[1], False)):
        k = pv.known(sig_ns)
        for p_ns, price in zip(pv.start_ns[:k], pv.price[:k]):
            j = np.searchsorted(st, p_ns)
            if j < len(st) and st[j] == p_ns:
                real_hi = is_hi == (sign > 0)
                a2.scatter(j, sign * price, marker="v" if real_hi else "^", color="#888888", s=16, zorder=4)
    loc = lambda ts_: int(np.searchsorted(st, ns([ts_])[0]))
    i_sig = len(w15) - 2
    level_name = "R" if sig["setup"] == "B" else "L"
    if sig["setup"] == "B":
        x1, x2 = sig["line_i1"] - i0, sig["line_i2"] - i0
        xs = np.array([x1, i_sig + 1])
        slope = (sig["line_p2"] - sig["line_p1"]) / (x2 - x1)
        a2.plot(xs, sig["line_p1"] + slope * (xs - x1), color="#e08e0b", linewidth=1.4, label="trend line")
        a2.scatter([x1, x2], [sig["line_p1"], sig["line_p2"]], s=70, facecolors="none", edgecolors="#e08e0b", zorder=6)
        it = sig["touch_bar"] - i0
        a2.scatter(it, w15["low"].iloc[it] if d == "long" else w15["high"].iloc[it], marker="*", s=140,
                   color="#e08e0b", zorder=7)
        a2.text(it, a2.get_ylim()[0], f"touch ({sig['line_touches']} pts)", fontsize=7, ha="center", va="bottom")
    else:
        jh, jl = loc(sig["H_prev_time"]), loc(sig["level_time"])
        a2.scatter([jh, jl], [sig["H_prev"], sig["trigger_level"]], s=80, facecolors="none", edgecolors="#2f5fa7", zorder=6)
        a2.text(jh, sig["H_prev"], " prev high", fontsize=7, va="bottom")
        a2.text(jl, sig["trigger_level"], " L (lower high)" if d == "long" else " L (higher low)", fontsize=7, va="bottom")
        jp = loc(sig["pullback_low_time"])
        a2.scatter(jp, sig["pullback_low_pivot"], marker="*", s=140, color="#e08e0b", zorder=7)
        a2.text(jp, sig["pullback_low_pivot"], " pullback pivot", fontsize=7, va="top")
    ip = loc(sig["pending_time"] - pd.Timedelta(minutes=15))
    a2.axvline(ip, color="#999999", linestyle=":", linewidth=1)
    a2.text(ip, a2.get_ylim()[1], "pending", fontsize=7, ha="right", va="bottom")
    a2.axvline(i_sig, color="#2f5fa7", linestyle=":", linewidth=1)
    a2.text(i_sig + 0.3, a2.get_ylim()[1], "signal", fontsize=7, ha="left", va="bottom")
    sgn = 1 if d == "long" else -1
    _hline(a2, sig["trigger_level"], "S", level_name)
    _hline(a2, sig["trigger_level"] + sgn * sig["buffer"], "trig", "trigger", ls=":")
    _hline(a2, sig["stop"], "stop", "stop", ls="--")
    _hline(a2, sig["invalidation"], "HL", hl_name)
    if np.isfinite(sig["target"]):
        _hline(a2, sig["target"], "T", "target")
    a2.scatter(i_sig + 1, sig["entry_open"], marker=">", color="black", s=60, zorder=6)
    a2.set_title("15m bars up to the entry bar (outcome not shown). Grey triangles: confirmed 15m pivots. "
                 "Arrow: entry at the next open", fontsize=8)
    tr = sig["target_r_at_open"]
    fig.suptitle(f"Setup {sig['setup']}  {sig['symbol']} {d.upper()}  signal {sig['signal_time']:%Y-%m-%d %H:%M} ET  |  "
                 f"target {tr:.2f}R from entry  |  atr15 {sig['atr15']:.3f}  |  gap {sig['gap_flag']}  |  "
                 f"consolidation {sig['consolidation']}", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=dpi)
    plt.close(fig)
