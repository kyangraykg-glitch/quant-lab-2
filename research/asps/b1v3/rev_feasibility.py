"""Pre-freeze runner feasibility with the revised structural hierarchy (15m, then meaningful 5m, else close).
Evaluated at each TP1 execution minute of the Phase 2 MT ledger (A0 entries, two targets, no EMA exit = R1 path),
using only information up to that minute. No exit after TP1 is simulated."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent


def main(out):
    import b1v2 as B
    import model as F
    import rev
    from cont import lows5
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    ss = R["areas"]["significant_strength"]
    x = pd.read_csv(HERE / "evidence/phase2/MT_setup_trades.csv.gz", float_precision="round_trip")
    x = x[x.tp1_why.astype(str).str.startswith("target")]
    rows = []
    for r in x.itertuples():
        X, m = P[r.instrument][0], P[r.instrument][1]
        tps3 = rev.targets_for(X["zones"][int(r.jd)], r.target, ss, 3)
        k1 = int(r.tp1_xi)
        kb = int(str(r.opp).split(":")[1])
        buf = R["risk"]["stop_buffer_atr"] * r.atr
        cost = C.stress_round_trip_per_share / r.risk
        rec = {"instrument": r.instrument, "opp": r.opp, "n_targets_R3": len(tps3),
               "tp1_tp2_same_minute": bool(r.has_runner and str(r.run_why).startswith("target") and int(r.run_xi) == k1)}
        for arm, n in (("R2", min(2, len(tps3))), ("R3", len(tps3))):
            if n < 2:
                rec[f"{arm}_result"] = "single target"
                continue
            w1 = rev.WEIGHTS[n][0]
            realized = w1 * (r.target - r.fill) / r.risk

            def prot(s):
                v = realized + (1 - w1) * (s - C.market_exit_slippage_per_share - r.fill) / r.risk - cost
                return v if v > rev.EPS else None
            s, src, pr = rev.select_stop(refs[r.instrument], kb, int(m["t"][k1]), float(m["low"][k1]), r.stop, buf, prot)
            rec[f"{arm}_result"] = src if s is not None else "close"
            rec[f"{arm}_why"] = None if s is not None else src
            rec[f"{arm}_protected_R"] = pr
            rec[f"{arm}_stop_R"] = (s - r.fill) / r.risk if s is not None else np.nan
            rec[f"{arm}_room_atr"] = (m["low"][k1] - s) / r.atr if s is not None else np.nan
        rows.append(rec)
    d = pd.DataFrame(rows)
    L = [f"Phase 2 MT trades reaching TP1: {len(x)}; with at least TP2: {int((d.n_targets_R3 >= 2).sum())}; "
         f"with TP3: {int((d.n_targets_R3 == 3).sum())}; TP1 and TP2 filled in the same minute: {int(d.tp1_tp2_same_minute.sum())}"]
    for arm in ("R2", "R3"):
        v = d[d[f"{arm}_result"] != "single target"]
        L += [f"== {arm}: runner trades {len(v)}: {v[f'{arm}_result'].value_counts().to_dict()}",
              f"   reasons when closed: {v[f'{arm}_why'].value_counts().to_dict()}",
              f"   protected net R after TP1 (kept runners): quartiles {np.round(v[f'{arm}_protected_R'].dropna().quantile([.25, .5, .75]).to_numpy(), 3).tolist()}",
              f"   new stop vs fill (R) median {v[f'{arm}_stop_R'].median():.2f}; room below the TP1-minute low (ATR) median {v[f'{arm}_room_atr'].median():.2f}",
              f"   by source: {v.groupby(f'{arm}_result')[f'{arm}_room_atr'].median().round(2).to_dict()} (median room, ATR)"]
    text = "\n".join(L) + "\n"
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(text)
    d.to_csv(Path(out).with_suffix(".csv.gz"), index=False)
    print(text)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    main(sys.argv[1])
