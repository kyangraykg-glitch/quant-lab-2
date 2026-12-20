"""DSC real-data verification (outcome-blind): no exit, R or P&L is computed.
  1. prefix invariance: for every trigger (both directions, SPY and QQQ), rebuild the instrument from the 1m bars up
     to and including the entry minute only and rescan: the same trigger, levels, target and fill checks must result;
  2. direction exclusivity: no session is scanned in both directions (conflicting daily context excluded);
  3. structural stop identity: every recorded stop equals PB - 0.10 ATR15 at the trigger bar (never adjusted to meet
     room or reachability).
Writes evidence/verify/verification.json."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import dsc

HERE = Path(__file__).resolve().parent
OUT = HERE / "evidence/verify"
FIELDS = ("j", "ihj", "IH", "PB", "K", "stop", "T", "status", "fill")


def main():
    sess = dsc.B.sessions()
    res_dates = pd.DatetimeIndex(pd.read_csv(dsc.ASPS / "dev/replay_reserved_sessions_2016_2021.csv").session)
    out = {"prefix": {"checked": 0, "mismatch": 0}, "stop_identity_violations": 0, "both_direction_sessions": 0}
    for sym in dsc.SYMS:
        mins = dsc.read_minutes(sym)
        I = dsc.make_inst(sym, sess, mins, res_dates)
        seen = {}
        for J in (I, dsc.mirror(I)):
            sigs = dsc.scan(J)
            for g in sigs:
                seen.setdefault(g["s"], set()).add(g["direction"])
                if abs(g["stop"] - (g["PB"] - dsc.P["stop_buf_atr15"] * g["atr15"])) > 1e-9:
                    out["stop_identity_violations"] += 1
                cut = pd.Timestamp(g["trig_end"] + dsc.NS_MIN, unit="ns", tz="UTC")
                Ic = dsc.make_inst(sym, sess, mins[mins.index < cut], res_dates)
                Ic.eligible = I.eligible      # data-completeness exclusion is an ex-post data-quality mask, not a signal input
                Jc = dsc.mirror(Ic) if J.mirrored else Ic
                again = [x for x in dsc.scan(Jc) if x["trig_end"] == g["trig_end"]]
                out["prefix"]["checked"] += 1
                ok = len(again) == 1 and all(
                    (again[0].get(f) == g.get(f)) or (isinstance(g.get(f), float) and abs(again[0][f] - g[f]) < 1e-9)
                    for f in FIELDS if f in g)
                out["prefix"]["mismatch"] += int(not ok)
        out["both_direction_sessions"] += sum(len(v) > 1 for v in seen.values())
    out["pass"] = out["prefix"]["mismatch"] == 0 and out["stop_identity_violations"] == 0 and out["both_direction_sessions"] == 0
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "verification.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == "__main__":
    main()
