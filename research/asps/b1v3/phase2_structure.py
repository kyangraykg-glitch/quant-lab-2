"""Phase 2 pre-freeze structure review (outcome-blind): reads only entry and plan columns of the A0 and A2 setup fills.
TP2 availability and distance, room-rule area position, and 1H bullish protection at entry relative to the stop."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
USE = ["instrument", "opp", "jd", "t", "fill", "fill_ns", "stop", "risk", "target", "anchor_limit", "trigger_close", "atr"]


def main(out):
    import b1v2 as B
    from lab5 import data
    import phase2 as P2
    store = []
    orig = data.build_bars
    data.build_bars = lambda *a, **k: (store.append(orig(*a, **k)) or store[-1])
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    data.build_bars = orig
    _, prot = P2.h1_inputs(P, store)
    ss = R["areas"]["significant_strength"]
    lines = []
    a0 = pd.read_csv(HERE / "evidence/phase1/A0_setup_trades.csv.gz", usecols=USE, float_precision="round_trip")
    a2 = pd.read_csv(HERE / "evidence/focused/A2_setup_trades.csv.gz", usecols=USE, float_precision="round_trip")
    k0 = set(zip(a0.instrument, a0.opp))
    a2o = a2[[(i, o) not in k0 for i, o in zip(a2.instrument, a2.opp)]]
    for name, x in (("A0 setup fills", a0), ("A2-only setup fills", a2o)):
        rows = []
        for r in x.itertuples():
            Z = P[r.instrument][0]["zones"][int(r.jd)]
            tp2 = P2.tp2_for(Z, r.target, ss)
            ins = P2.inside_area_edge(Z, r.trigger_close, r.anchor_limit, r.risk, ss)
            p = P2.protection_at(prot, r.instrument, r.fill_ns)
            rows.append({"tp2_R": (tp2 - r.fill) / r.risk if tp2 is not None else np.nan,
                         "inside_R": (ins - r.fill) / r.risk if ins is not None else np.nan,
                         "prot": p is not None, "prot_above_stop": bool(p is not None and p["price"] > r.stop),
                         "prot_minus_stop_atr": (p["price"] - r.stop) / r.atr if p is not None else np.nan})
        d = pd.DataFrame(rows)
        q = d.tp2_R.dropna()
        lines += [f"== {name}: n = {len(d)}",
                  f"TP2 available: {q.size} ({q.size / len(d):.0%}); single target: {len(d) - q.size}",
                  f"TP2 distance from fill (R): quartiles {np.round(q.quantile([.25, .5, .75]).to_numpy(), 2).tolist()}, "
                  f"max {q.max():.2f}; share <= 2R {float((q <= 2).mean()):.0%}, <= 3R {float((q <= 3).mean()):.0%}",
                  f"significant area inside the planned 1R: {int(d.inside_R.notna().sum())}; its edge from fill (R) median "
                  f"{d.inside_R.median():.2f}" if d.inside_R.notna().any() else "significant area inside the planned 1R: 0",
                  f"1H bullish protection at entry: {int(d.prot.sum())}; above the stop: {int(d.prot_above_stop.sum())} "
                  f"(median protected price - stop: {d.prot_minus_stop_atr.median():.2f} ATR)"]
    text = "\n".join(lines) + "\n"
    Path(out).write_text(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1])
