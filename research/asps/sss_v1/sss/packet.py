"""Focused chart packet for the correction pass: each example drawn under two configurations (top / bottom) on
the same synthetic candles, with decisions, authorizations, stops and the event stream.

    python -m sss.packet --out output_c1/packet
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from . import inherited as I, synthetic as SY  # noqa: E402
from .attribution import configs, worlds  # noqa: E402
from .run import guard, run_world  # noqa: E402
from .scenarios import BO, HOLD, SCENARIOS, SPIKE, STAIRS, path  # noqa: E402

COL = {"enter": "#1a7f37", "wait": "#bf8700", "block": "#cf222e", "observe": "#8c959f"}
c = SY.c
GAP = c(100.40, 100.45, 100.30, 100.40)


def _scn(script):
    m, s, k0 = SY.scenario(script, spikes=SPIKE)
    return m, s, k0


def examples(cfg):
    cf = configs(cfg)
    v11, c1 = cf["v1.1"], cf["C1"]
    prop = {**c1, "corrections": {**c1["corrections"], "proposal_continuation_after_fill_same_impulse": True}}
    W = {w: (m, s) for w, m, s in worlds()}
    k = SY.scenario(BO, spikes=SPIKE)[2]
    return [
        ("01_ioc_cancel_renewal", _scn(BO + [c(100.40, 100.41, 100.06, 100.08)] + HOLD), 1, (k - 2, k + 10),
         [("v1.1", v11), ("C1", c1)],
         "C2 execution cancellation. Breakout close at k0+6; the arrival open 100.40 is above the 100.13 cap, so the\n"
         "IOC order cancels. The next completed close (100.08) is still beyond the edge, the lineage is intact and\n"
         "economics hold: C1 grants a new authorization (readiness_renewal) and fills. v1.1 never re-entered."),
        ("02_economics_rejection_consumes", _scn(BO + [GAP] + HOLD), 1, (k - 2, k + 12),
         [("v1.1", v11), ("C1", c1)],
         "C2 economics rejection. After the cancelled order, acceptance at k0+7 is uneconomic (price far above the\n"
         "cap) and consumes its authorization. v1.1 re-entered at k0+8 by reassessing the stale event once price\n"
         "came back (price change alone); C1 requires fresh development."),
        ("03_fresh_retest_after_rejection", _scn(BO + [GAP, c(100.40, 100.41, 100.10, 100.12),
                                                       c(100.12, 100.13, 99.93, 100.04)] + HOLD), 1, (k - 2, k + 13),
         [("v1.1", v11), ("C1", c1)],
         "Counterexample to 02: a genuine retest (touch of the zone and a reclaim close) after the rejection is a\n"
         "new actionable event and is authorized and filled under C1."),
        ("04_warning_episode_failed", W["intermediate_vs_strong/long"], 1, (160, 184),
         [("v1.1", v11, ["Zbb5cc229dafb"]), ("C1", c1, ["Zbb5cc229dafb"])],
         "C3 warning episodes (focus lineage Zbb5cc229dafb). Exhaustion (bars 171/172, reference extreme 99.36) and\n"
         "compression (172-174) formed at the boundary, then"
         " the approach leg failed (a close below its supporting 15m swing).\nv1.1 still waited at the crossing"
         "(branch 4, opposing EMA) at bar 179; C1 keeps the episodes as history and enters (here not selected:\n"
         "another lineage's same-bar order on the instrument filled first, one order per instrument per bar)."),
        ("05_unknown_ema_no_veto", W["random_3"], 1, (50, 72),
         [("v1.1", v11), ("only:ema_unknown_no_veto", cf["only:ema_unknown_no_veto"])],
         "C5 unknown EMA. At bar 64 a warning coincided with unknown 15m EMA (warm-up). v1.1 blocked the crossing\n"
         "(branch 4 block); with C5 the unknown EMA does not veto and the structural opportunity is entered."),
        ("06_5m_supporting_stop", W["failed_crossing_new_lineage/long"], -1, (176, 194),
         [("v1.1", v11), ("only:stop_5m_fallback", cf["only:stop_5m_fallback"])],
         "Spec 5.1 conformance (short side). The breakout leg had no confirmed intact 15m supporting swing, so v1.1\n"
         "had no stop and waited (stop_unavailable). The 5m supporting swing of the same leg gives the stop."),
        ("07_window_open_stale_event", W["random_7"], 1, (440, 480),
         [("v1.1", v11, ["T03d618a45f98", "reversal"]), ("C1", c1, ["T03d618a45f98", "reversal"])],
         "Open choice R-W. renewed_expansion at bars 466/467 occurred outside the decision window (observed). v1.1\n"
         "entered at 468/471 by reassessing that event; C1 waits for the next fresh event (bar 476). Later entry."),
        ("08_same_bar_crossings", W["multi_zone_one_bar/long"], 1, (176, 196),
         [("C1 contextual", c1), ("C1 baseline", c1)],
         "Review item (e). One bar crossed a lone rejection-then-advance level and a strength zone; the lineage is\n"
         "keyed to the boundary nearest the close (the lone level); the strength zone is an alias. Proposal only."),
        ("09_retest_stop_wide_zone", W["multi_zone_one_bar/long"], 1, (180, 198),
         [("C1 contextual", c1), ("C1 baseline", c1)],
         "Review item (a). The retest stop (observed retest extreme 99.98) lies inside the 99.95-100.00 zone, above\n"
         "its adverse edge, while the lineage is only invalidated by a close below 99.95. Proposal only."),
        ("10_post_fill_same_impulse", _scn(BO + path(STAIRS)), 1, (k - 2, k + 20),
         [("C1 (D6 kept)", c1), ("proposal (f)", prop)],
         "Review item (f). After the breakout fill, a correction and recovery inside the same impulse is aliased\n"
         "to the consumed lineage (spec: a new lineage needs failure or a new impulse). The proposal toggle would\n"
         "trade it as a new continuation lineage. Not adopted."),
    ]


def panel(ax, M, res, d, j0, j1, label, variant="contextual", focus=None):
    b = M.tf["15m"]
    xs = np.arange(j0, j1 + 1)
    for j in xs:
        up = b.C[j] >= b.O[j]
        ax.plot([j, j], [b.L[j], b.H[j]], color="#57606a", lw=0.8)
        ax.add_patch(plt.Rectangle((j - 0.3, min(b.O[j], b.C[j])), 0.6, max(abs(b.C[j] - b.O[j]), 0.004),
                                   color="#2da44e" if up else "#cf222e", alpha=0.85))
    lo, hi = float(b.L[xs].min()), float(b.H[xs].max())
    inv = res["contextual"]["shared"]["SYN"]["inv"]
    for z in inv.zones(j1):
        if lo - 0.2 <= z.lo <= hi + 0.2:
            ax.axhspan(z.lo - 0.003, z.hi + 0.003, color="#0969da", alpha=0.08 + 0.04 * min(z.strength, 4))
            ax.text(j0 + 0.2, z.hi + 0.008, f"zone {z.lo:.2f}-{z.hi:.2f} s={z.strength:g}", fontsize=6,
                    color="#0969da")
    r = res[variant]
    seen = {}
    for e in r["events"]:
        if e["d"] != d or not (j0 <= e["j"] <= j1) or e["kind"] in ("touch",):
            continue
        if focus and not any(f in str(e.get("lineage", "")) + str(e.get("ref_version", "")) for f in focus):
            continue
        n = seen.get(e["j"], 0)
        seen[e["j"]] = n + 1
        if n > 4:
            continue
        yy = b.H[e["j"]] if d == 1 else b.H[e["j"]]
        ax.annotate(e["kind"], (e["j"], yy), xytext=(0, 6 + 8 * n), textcoords="offset points", fontsize=5.5,
                    ha="center", color="#24292f")
    out = {(o["j"], o["lineage"]): o["state"] for o in r["orders"] if o["d"] == d}
    dn = {}
    for x in r["decisions"]:
        if x["d"] != d or not (j0 <= x["j"] <= j1):
            continue
        if focus and not any(f in x["lineage"] for f in focus):
            continue
        n = dn.get(x["j"], 0)
        dn[x["j"]] = n + 1
        y = b.L[x["j"]] - 0.03
        ax.scatter([x["j"]], [y - 0.025 * n], marker="^" if x["action"] == "enter" else "o",
                   color=COL.get(x["action"], "k"), s=26, zorder=5)
        st = out.get((x["j"], x["lineage"]), "")
        lab = f"{x['action']} {x['branch'].split('_')[0]} {x.get('event') or ''}"[:34]
        if st:
            lab += f"\n{st[:22]}"
        ax.annotate(lab, (x["j"], y - 0.025 * n), xytext=(0, -10), textcoords="offset points", fontsize=5.2,
                    ha="center", color=COL.get(x["action"], "k"))
        if x["action"] == "enter" and x.get("plan_stop") is not None:
            ax.hlines(d * x["plan_stop"], x["j"], min(j1, x["j"] + 4), colors="#cf222e", linestyles="--", lw=0.8)
            ref = str(x.get("plan_stop_ref", "")).split("|")
            ax.text(x["j"] + 0.2, d * x["plan_stop"], f"S {d * x['plan_stop']:.2f} ({ref[0]} {ref[-1]})",
                    fontsize=5, color="#cf222e")
    ax.set_xlim(j0 - 1, j1 + 1)
    ax.set_ylim(lo - 0.18, hi + 0.12)
    ax.set_title(f"{label}  ({variant}; direction {'long' if d == 1 else 'short'})", fontsize=8)
    ax.grid(alpha=0.2)


def examples_c2(cfg):
    cf = configs(cfg, "c2")
    c1, c2 = cf["C1"], cf["C2"]
    W = {w: (m, s) for w, m, s in worlds()}
    return [
        ("11_window_readiness", W["random_7"], 1, (440, 480),
         [("C1", c1, ["T03d618a45f98", "reversal"]), ("C2", c2, ["T03d618a45f98", "reversal"])],
         "C2-1 window readiness (lineage T03d618a45f98). renewed_expansion at 466/467 is observed outside the decision\n"
         "window; its authorization stays pending. At the first in-window bar (468) the close is still beyond the\n"
         "event reference (continued acceptance): window_readiness authorizes (not selected that bar; the\n"
         "cancellation renewal fills at 469). C1 waited for the next fresh event (476)."),
        ("12_window_fresh_event_precedence", W["random_7"], 1, (456, 472),
         [("C1", c1, ["Z426780eff865"]), ("C2", c2, ["Z426780eff865"])],
         "C2-1 precedence (lineage Z426780eff865). The initial-crossing authorization was pending the window; on the\n"
         "first in-window bar (468) a fresh retest_reclaim occurred, so the fresh pathway event supersedes it (no\n"
         "window_readiness). Identical in C1 and C2."),
        ("13_zone_reclaim_stop", W["multi_zone_one_bar/long"], 1, (180, 198),
         [("C1", c1), ("C2", c2)],
         "C2-2 zone reclaim stop. C1: stop at the observed retest extreme inside the 99.95-100.00 zone. C2: the zone's\n"
         "adverse edge 99.95 minus the protective buffer applied once; cap, risk and R:R are recomputed on it."),
    ]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(I.PKG / "output_c1" / "packet"))
    ap.add_argument("--stage", default="c1", choices=("c1", "c2"))
    a = ap.parse_args(argv)
    cfg = I.load_config()
    guard(cfg, "synthetic")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, ms, d, (j0, j1), confs, cap in (examples_c2(cfg) if a.stage == "c2" else examples(cfg)):
        m, s = ms[0], ms[1]
        fig, axs = plt.subplots(2, 1, figsize=(13, 9.5), dpi=110, sharex=True)
        for ax, spec in zip(axs, confs):
            lab, conf = spec[0], spec[1]
            M, res = run_world(name, m, s, conf, None)
            variant = "structural_baseline" if lab.endswith("baseline") else "contextual"
            panel(ax, M, res, d, j0, min(j1, len(M.tf["15m"].C) - 1), lab, variant, spec[2] if len(spec) > 2 else None)
        fig.suptitle(cap, fontsize=7.5, x=0.01, ha="left")
        fig.tight_layout(rect=(0, 0, 1, 0.93))
        fig.savefig(out / f"{name}.png")
        plt.close(fig)
        print(name)


if __name__ == "__main__":
    main()
