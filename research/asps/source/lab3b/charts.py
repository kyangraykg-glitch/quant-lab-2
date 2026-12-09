"""Lab 3b detector-check charts: what the detector saw at the 5m signal, nothing after the entry bar.

Top panel: 15m bars closed by the 5m signal (the structure: confirmed 15m pivots, the trend line
for B, the lower high / previous high / pullback pivot for C, the pending marker).
Bottom panel: 5m bars up to and including the entry bar: the 15m levels (R or L, the trend line
value per 15m bar, HL), the trigger line at the signal (level + 0.15 x atr5), the arming time, the
trigger bar, the entry arrow, stop and target. The outcome is not shown.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from lab2.charts import _candles, _hline, _xlabels
from lab2.config import ns


def render(sig: dict, b5, b15, piv15, sign: float, path, n5_before: int, dpi: int):
    k = sig["signal_bar5"]
    tl = sig["last_bar15"]
    sig_ns = ns([sig["signal_time"]])[0]
    d = sig["direction"]
    sgn = 1 if d == "long" else -1
    hl_name = "HL" if d == "long" else "LH"
    level_name = "R" if sig["setup"] == "B" else "L"
    s15 = ns(b15.index)
    anchor = sig["line_i1"] if sig["setup"] == "B" else int(np.searchsorted(s15, ns([sig["H_prev_time"]])[0]))
    i0 = max(0, min(tl - 60, anchor - 6))
    w15 = b15.iloc[i0:tl + 1]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(14, 11), gridspec_kw={"height_ratios": [1, 1.3]})

    # ---- 15m structure panel (bars closed at the signal)
    _candles(a1, w15)
    _xlabels(a1, w15.index, max(1, len(w15) // 12))
    a1.set_xlim(-1, len(w15) + 6)
    st = ns(w15.index)
    for pv, is_hi in ((piv15[0], True), (piv15[1], False)):
        kn = pv.known(sig_ns)
        for p_ns, price in zip(pv.start_ns[:kn], pv.price[:kn]):
            j = np.searchsorted(st, p_ns)
            if j < len(st) and st[j] == p_ns:
                real_hi = is_hi == (sign > 0)
                a1.scatter(j, sign * price, marker="v" if real_hi else "^", color="#888888", s=16, zorder=4)
    loc15 = lambda ts_: int(np.searchsorted(st, ns([ts_])[0]))
    if sig["setup"] == "B":
        x1, x2 = sig["line_i1"] - i0, sig["line_i2"] - i0
        xs = np.array([x1, len(w15)])
        slope = (sig["line_p2"] - sig["line_p1"]) / (x2 - x1)
        a1.plot(xs, sig["line_p1"] + slope * (xs - x1), color="#e08e0b", linewidth=1.4)
        a1.scatter([x1, x2], [sig["line_p1"], sig["line_p2"]], s=70, facecolors="none", edgecolors="#e08e0b", zorder=6)
        it = sig["touch_bar"] - i0
        a1.scatter(it, w15["low"].iloc[it] if d == "long" else w15["high"].iloc[it], marker="*", s=140,
                   color="#e08e0b", zorder=7)
        a1.text(it, a1.get_ylim()[0], f"touch ({sig['line_touches']} pts)", fontsize=7, ha="center", va="bottom")
    else:
        jh, jl = loc15(sig["H_prev_time"]), loc15(sig["level_time"])
        a1.scatter([jh, jl], [sig["H_prev"], sig["trigger_level"]], s=80, facecolors="none", edgecolors="#2f5fa7", zorder=6)
        a1.text(jh, sig["H_prev"], " prev high" if d == "long" else " prev low", fontsize=7, va="bottom")
        a1.text(jl, sig["trigger_level"], " L (lower high)" if d == "long" else " L (higher low)", fontsize=7, va="bottom")
        jp = loc15(sig["pullback_low_time"])
        a1.scatter(jp, sig["pullback_low_pivot"], marker="*", s=140, color="#e08e0b", zorder=7)
        a1.text(jp, sig["pullback_low_pivot"], " pullback pivot", fontsize=7, va="top")
    ip15 = loc15(sig["pending_time"] - pd.Timedelta(minutes=15))
    a1.axvline(ip15, color="#999999", linestyle=":", linewidth=1)
    a1.text(ip15, a1.get_ylim()[1], "pending", fontsize=7, ha="right", va="bottom")
    _hline(a1, sig["trigger_level"], "S", level_name)
    _hline(a1, sig["invalidation"], "HL", hl_name)
    a1.set_title("15m bars closed by the 5m signal (structure). Grey triangles: confirmed 15m pivots", fontsize=8)

    # ---- 5m trigger panel, up to and including the entry bar
    s5 = ns(b5.index)
    ip5 = int(np.searchsorted(s5, ns([sig["pending_time"]])[0]))       # first armed 5m bar
    j0 = max(0, min(k - 60, ip5 - 12), k - n5_before)
    w5 = b5.iloc[j0:k + 2]
    _candles(a2, w5)
    _xlabels(a2, w5.index, max(1, len(w5) // 14))
    a2.set_xlim(-1, len(w5) + 10)
    if sig["setup"] == "B":                                             # line value per 15m bar, on 5m bars
        e15 = ns(b15["end"])
        par = np.searchsorted(e15, ns(w5["end"]), side="left")
        i1, i2 = sig["line_i1"], sig["line_i2"]
        lv = sig["line_p2"] + (sig["line_p2"] - sig["line_p1"]) / (i2 - i1) * (par - i2)
        a2.plot(np.arange(len(w5)), lv, color="#e08e0b", linewidth=1.0, drawstyle="steps-mid", label="trend line")
    xa = ip5 - j0
    if 0 <= xa < len(w5):
        a2.axvline(xa - 0.5, color="#999999", linestyle=":", linewidth=1)
        a2.text(xa - 0.5, a2.get_ylim()[1], "armed", fontsize=7, ha="right", va="bottom")
    xs_ = k - j0
    a2.axvline(xs_, color="#2f5fa7", linestyle=":", linewidth=1)
    a2.text(xs_ + 0.3, a2.get_ylim()[1], "5m trigger", fontsize=7, ha="left", va="bottom")
    _hline(a2, sig["trigger_level"], "S", level_name)
    _hline(a2, sig["trigger_level"] + sgn * sig["buffer"], "trig", "trigger (+0.15 atr5)", ls=":")
    _hline(a2, sig["stop"], "stop", "stop", ls="--")
    _hline(a2, sig["invalidation"], "HL", hl_name)
    if np.isfinite(sig["target"]):
        _hline(a2, sig["target"], "T", "target")
    if pd.notna(sig["entry_time"]):
        a2.scatter(xs_ + 1, sig["entry_open"], marker=">", color="black", s=60, zorder=6)
    a2.set_title("5m bars up to the entry bar (outcome not shown). Arrow: entry at the next 5m open", fontsize=8)
    tr = sig["target_r_at_open"]
    fig.suptitle(f"Lab 3b Setup {sig['setup']}  {sig['symbol']} {d.upper()}  5m signal {sig['signal_time']:%Y-%m-%d %H:%M} ET"
                 f"  |  target {tr:.2f}R  |  atr5 {sig['atr5']:.3f}  atr15 {sig['atr15']:.3f}  |  4h aligned {sig['trend_4h']}"
                 f"  |  gap {sig['gap_flag']}", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=dpi)
    plt.close(fig)
