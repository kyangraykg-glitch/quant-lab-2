"""FBR real-data verification (outcome-blind): no exit, R or P&L is computed.
  1. prefix invariance: for every trigger (both directions, SPY and QQQ), rebuild the instrument from the 1m bars up to
     and including the entry minute only and rescan: the same trigger, levels, stop, target and fill checks must result
     (only the trigger's session is rescanned, with its data-completeness eligibility held fixed: an ex-post data-quality
     mask, not a signal input; all earlier history is kept, so levels and ATR are rebuilt from the prefix);
  2. structural stop identity: every stop equals the episode extreme (lowest 5m low from the first break bar to the
     trigger, long form) - 0.05 ATR_d; it is never adjusted to meet room, reachability or the risk floor;
  3. distinct opportunities: within a session and direction no level appears in two episodes and episodes do not overlap;
  4. causality: entry minute starts at or after the trigger bar end; the trigger close is back inside the level.
Writes evidence/verify/verification.json."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import fbr

HERE = Path(__file__).resolve().parent
OUT = HERE / "evidence/verify"
FIELDS = ("j", "level", "levels_broken", "X", "E", "stop", "status", "fill", "T", "target_kind", "obstacle", "ep_start", "orl", "orh", "or_known", "pdl")


def same(a, b):
    if isinstance(b, float) and isinstance(a, float):
        return abs(a - b) < 1e-9
    return a == b


def main():
    sess = fbr.B.sessions()
    res_dates = pd.DatetimeIndex(pd.read_csv(fbr.ASPS / "dev/replay_reserved_sessions_2016_2021.csv").session)
    out = {"prefix": {"checked": 0, "mismatch": 0}, "stop_identity_violations": 0, "duplicate_level_violations": 0,
           "overlapping_episode_violations": 0, "causality_violations": 0, "triggers": 0}
    for sym in fbr.SYMS:
        mins = fbr.read_minutes(sym)
        I = fbr.make_inst(sym, sess, mins, res_dates)
        for J in (I, fbr.mirror(I)):
            sigs = fbr.scan(J)
            out["triggers"] += len(sigs)
            by_s = {}
            for g in sigs:
                b = J.b5
                E = b["l"][g["ep_start"]:g["j"] + 1].min()
                if abs(g["stop"] - (E - fbr.P["stop_buf_atr"] * g["atr_d"])) > 1e-9 or abs(E - g["E"]) > 1e-9:
                    out["stop_identity_violations"] += 1
                if not (b["c"][g["j"]] > g["X"] and b["t1"][g["j"]] == g["trig_end"]) or ("e" in g and g["entry_time"] < g["trig_end"]):
                    out["causality_violations"] += 1
                by_s.setdefault(g["s"], []).append(g)
                cut = pd.Timestamp(g["trig_end"] + fbr.NS_MIN, unit="ns", tz="UTC")
                Ic = fbr.make_inst(sym, sess, mins[mins.index < cut], res_dates)
                Ic.eligible = I.eligible & (np.arange(len(sess)) == g["s"])   # scan state is per session; history kept
                Jc = fbr.mirror(Ic) if J.mirrored else Ic
                again = [x for x in fbr.scan(Jc) if x["trig_end"] == g["trig_end"]]
                out["prefix"]["checked"] += 1
                ok = len(again) == 1 and all(same(again[0].get(f), g.get(f)) for f in FIELDS)
                out["prefix"]["mismatch"] += int(not ok)
            for gs in by_s.values():
                lv = [x for g in gs for x in g["levels_broken"].split("+")]
                out["duplicate_level_violations"] += len(lv) - len(set(lv))
                gs = sorted(gs, key=lambda g: g["ep_start"])
                out["overlapping_episode_violations"] += sum(gs[i + 1]["ep_start"] <= gs[i]["j"] for i in range(len(gs) - 1))
    out["pass"] = (out["prefix"]["mismatch"] == 0 and out["stop_identity_violations"] == 0 and out["duplicate_level_violations"] == 0
                   and out["overlapping_episode_violations"] == 0 and out["causality_violations"] == 0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "verification.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == "__main__":
    main()
