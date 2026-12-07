"""Detector-check charts: what the detector saw at the signal, nothing after the entry bar."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import ns

UP, DOWN = "#3b7d5a", "#b5523b"
COL = {"depth": "#e08e0b", "S": "#2f5fa7", "T": "#7a4aa0", "HL": "#c0392b", "stop": "#555555", "trig": "#2f5fa7"}


def _candles(ax, df):
    x = np.arange(len(df))
    o, h, l, c = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    col = np.where(c >= o, UP, DOWN)
    ax.vlines(x, l, h, color=col, linewidth=0.8)
    ax.bar(x, np.maximum(np.abs(c - o), 1e-9), bottom=np.minimum(o, c), color=col, width=0.65, linewidth=0)
    return x


def _xlabels(ax, idx, every):
    pos = list(range(0, len(idx), every))
    ax.set_xticks(pos)
    ax.set_xticklabels([idx[i].strftime("%m-%d\n%H:%M") for i in pos], fontsize=7)


def _hline(ax, y, key, label, x0=0, x1=None, ls="-"):
    x1 = ax.get_xlim()[1] if x1 is None else x1
    ax.hlines(y, x0, x1, color=COL[key], linestyle=ls, linewidth=1.2)
    taken = getattr(ax, "_label_y", [])
    lo, hi = ax.get_ylim()
    gap = (hi - lo) * 0.025
    ty = y
    while any(abs(ty - u) < gap for u in taken):
        ty -= gap
    taken.append(ty)
    ax._label_y = taken
    ax.text(x1, ty, f" {label} {y:.2f}", color=COL[key], fontsize=7, va="center")


def render(sig: dict, b15, b1h, b4h, piv1h, piv4h, sign: float, path, n1h: int, n15: int, dpi: int):
    t = sig["signal_bar"]
    sig_ns = ns([sig["signal_time"]])[0]
    w15 = b15.iloc[max(0, t - n15):t + 2]
    h_closed = b1h.loc[ns(b1h["end"]) <= sig_ns]
    w1h = h_closed.iloc[-n1h:]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 10), gridspec_kw={"height_ratios": [1, 1.25]})
    d = sig["direction"]

    # 1h panel with confirmed pivots known at the signal
    _candles(a1, w1h)
    _xlabels(a1, w1h.index, max(1, len(w1h) // 10))
    start1 = ns(w1h.index)
    for pv, kind in ((piv1h[0], "high"), (piv1h[1], "low")):
        k = pv.known(sig_ns)
        for p_ns, price in zip(pv.start_ns[:k], pv.price[:k]):
            j = np.searchsorted(start1, p_ns)
            if j < len(start1) and start1[j] == p_ns:
                real = sign * price
                is_high = (kind == "high") == (sign > 0)
                a1.scatter(j, real, marker="v" if is_high else "^", color="black", s=22, zorder=5)
    for pv in piv4h:
        k = pv.known(sig_ns)
        for p_ns, price in zip(pv.start_ns[:k], pv.price[:k]):
            j = np.searchsorted(start1, p_ns)
            if j < len(start1) and start1[j] == p_ns:
                a1.scatter(j, sign * price, marker="o", facecolors="none", edgecolors="#e08e0b", s=110, zorder=6)
    a1.set_xlim(-1, len(w1h) + 6)
    _hline(a1, sig["support"], "S", "support")
    _hline(a1, sig["target"], "T", "target")
    _hline(a1, sig["invalidation"], "HL", "HL" if d == "long" else "LH")
    a1.set_title("1h bars closed by the signal. Black triangles: confirmed 1h pivots. "
                 "Orange circles: confirmed 4h pivots (at the 4h bar's start)", fontsize=8)

    # 15m panel up to and including the entry bar
    x = _candles(a2, w15)
    _xlabels(a2, w15.index, max(1, len(w15) // 12))
    a2.set_xlim(-1, len(w15) + 7)
    i_sig = len(w15) - 2
    arm_ns = ns([sig["arm_time"]])[0]
    dip_ns = ns([sig["dip_time"]])[0]
    ends = ns(w15["end"])
    i_arm = int(np.searchsorted(ends, arm_ns))
    i_dip = int(np.searchsorted(ends, dip_ns))
    _hline(a2, sig["support"], "S", "support")
    sgn = 1 if d == "long" else -1
    _hline(a2, sig["support"] + sgn * sig["buffer"], "trig", "trigger", ls=":")
    _hline(a2, sig["target"], "T", "target")
    _hline(a2, sig["invalidation"], "HL", "HL" if d == "long" else "LH")
    _hline(a2, sig["stop"], "stop", "stop", ls="--")
    if i_dip < len(w15) and i_dip != i_arm:
        a2.axvline(i_dip, color="#cccccc", linestyle=":", linewidth=1)
        a2.text(i_dip - 0.3, a2.get_ylim()[1], "dip", fontsize=7, ha="right", va="bottom", color="#888888")
    if i_arm < len(w15):
        a2.axvline(i_arm, color="#999999", linestyle=":", linewidth=1)
        a2.text(i_arm + (0.3 if i_arm != i_sig else -0.3), a2.get_ylim()[1] * 1.0, "armed", fontsize=7,
                ha="left" if i_arm != i_sig else "right", va="bottom")
        # depth the low had to reach: S - arm_depth x atr15 of the arming bar
        a_arm = sig.get("atr_at_arm")
        if a_arm is not None and np.isfinite(a_arm):
            yd = sig["support"] - sgn * sig["arm_depth"] * a_arm
            _hline(a2, yd, "depth", "arm depth", x0=max(0, i_dip - 2), x1=a2.get_xlim()[1], ls="-.")
    a2.axvline(i_sig, color=COL["S"], linestyle=":", linewidth=1)
    a2.text(i_sig + 0.3, a2.get_ylim()[1], "signal", fontsize=7, ha="left", va="bottom")
    a2.scatter(i_sig + 1, sig["entry_open"], marker=">", color="black", s=60, zorder=6)
    a2.set_title("15m bars up to the entry bar (outcome not shown). Arrow: entry at the next open", fontsize=8)

    depth = "none" if not np.isfinite(sig["depth"]) else f"{sig['depth']*100:.0f}%"
    tr = sig["target_r_at_open"]
    epi = sig.get("episode_id")
    fig.suptitle(f"{sig['symbol']} {d.upper()}  episode {epi}  signal {sig['signal_time']:%Y-%m-%d %H:%M} ET  |  "
                 f"depth {depth} ({sig['depth_bucket']})  |  target {tr:.2f}R from entry  |  "
                 f"atr15 {sig['atr15']:.3f}", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=dpi)
    plt.close(fig)
