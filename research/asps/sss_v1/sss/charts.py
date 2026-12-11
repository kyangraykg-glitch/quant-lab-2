"""Annotated synthetic charts: 15m candles, zone inventory at the first decision, events, contextual and
baseline decisions (only bars where an action was taken or differs), entries/exits with stop and target."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

COL = {"enter": "#1a7f37", "wait": "#bf8700", "block": "#cf222e", "observe": "#8c959f", "abandon": "#6e40c9"}


def chart(M, res, k0, title, path, lo_pad=20, hi_pad=6):
    b = M.tf["15m"]
    r = res["contextual"]
    trades = [t for t in r["trades"] if t["management"] == "M0" and t["d"] == 1]
    last = max([k0 + 12] + [x["j"] for x in r["decisions"] if x["d"] == 1 and x["action"] == "enter"])
    j0, j1 = max(0, k0 - lo_pad), min(len(b.C) - 1, last + hi_pad)
    xs = np.arange(j0, j1 + 1)
    fig, ax = plt.subplots(figsize=(13, 6.5), dpi=110)
    for j in xs:
        up = b.C[j] >= b.O[j]
        ax.plot([j, j], [b.L[j], b.H[j]], color="#57606a", lw=0.8)
        ax.add_patch(plt.Rectangle((j - 0.3, min(b.O[j], b.C[j])), 0.6, max(abs(b.C[j] - b.O[j]), 0.004),
                                   color="#2da44e" if up else "#cf222e", alpha=0.85))
    inv = res["contextual"]["shared"]["SYN"]["inv"]
    for z in inv.zones(min(k0 + 6, len(b.C) - 1)):
        if b.L[xs].min() - 0.3 <= z.lo <= b.H[xs].max() + 0.3:
            ax.axhspan(z.lo - 0.004, z.hi + 0.004, color="#0969da", alpha=0.10 + 0.05 * min(z.strength, 4))
            ax.text(j0 + 0.2, z.hi + 0.01, f"zone {z.lo:.2f} s={z.strength:g} {'+'.join(z.kinds)}", fontsize=7,
                    color="#0969da")
    ev = [e for e in r["events"] if e["d"] == 1 and j0 <= e["j"] <= j1 and e["kind"] not in ("touch",)]
    seen = set()
    for e in ev:
        k = (e["j"], e["kind"])
        if k in seen:
            continue
        seen.add(k)
        n = sum(1 for s in seen if s[0] == e["j"])
        ax.annotate(e["kind"], (e["j"], b.H[e["j"]]), xytext=(0, 8 + 9 * n), textcoords="offset points",
                    fontsize=6.5, rotation=0, ha="center", color="#24292f")
    base = {(x["j"], x["lineage"]): x for x in res["structural_baseline"]["decisions"] if x["d"] == 1}
    for x in r["decisions"]:
        if x["d"] != 1 or not (j0 <= x["j"] <= j1) or x["lineage"].split("|")[3] < str(int(b.end[k0 - 1])):
            continue
        y = b.L[x["j"]] - 0.04
        ax.scatter([x["j"]], [y], marker="^" if x["action"] == "enter" else "o", color=COL[x["action"]], s=36,
                   zorder=5)
        bx = base.get((x["j"], x["lineage"]))
        lab = f"{x['action']} {x['branch'].split('_')[0]}"
        if bx is None or bx["action"] != x["action"]:
            lab += f"\n(base: {bx['action'] if bx else 'none'})"
        ax.annotate(lab, (x["j"], y), xytext=(0, -14), textcoords="offset points", fontsize=6, ha="center",
                    color=COL[x["action"]])
    for t in trades:
        if not (j0 <= t["decision_j"] <= j1):
            continue
        ja = t["decision_j"]
        je = int(np.searchsorted(b.end, t.get("exit_ns", b.end[j1]), "left"))
        ax.hlines(t["plan_stop"], ja, je, colors="#cf222e", linestyles="--", lw=0.9)
        ax.hlines(t["plan_target"], ja, je, colors="#1a7f37", linestyles="--", lw=0.9)
        ax.annotate(f"fill {t['fill_norm']:.2f}  S {t['plan_stop']:.2f}  T {t['plan_target']:.2f} "
                    f"({t['plan_target_kind']})\nexit {t.get('exit_norm', float('nan')):.2f} {t['exit_reason']}",
                    (ja, t["plan_target"]), xytext=(4, 4), textcoords="offset points", fontsize=6.5, color="#1a7f37")
    ax.set_xlim(j0 - 1, j1 + 1)
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("15m bar index (synthetic 2014 XNYS calendar; scripted bars start at %d)" % k0, fontsize=8)
    ax.axvline(k0 - 0.5, color="#8c959f", lw=0.6, ls=":")
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
