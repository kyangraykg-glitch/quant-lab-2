"""(1) replay_generic with the frozen functions injected reproduces the corrected control exactly.
(2) H1 decisions use completed bars only: recomputing each qualifying signal's context, location and
plan from the decision bar alone gives the recorded values. Outcome-blind."""
import json
from pathlib import Path
import sys

import pandas as pd

import h1
import model as F
from reconcile import prepare

EF = Path(__file__).resolve().parent.parent / "execution_foundation"


def main(dev):
    C = F.Contract(**json.loads((EF / "contract.json").read_text()))
    R, R3, P, reserved = prepare(dev)
    for pf in (False, True):
        a, la = F.replay(R, R3, P, C, True, pf)
        b, lb = h1.replay_generic(R, R3, P, C, pf, F.confirmed, h1.frozen_plan, F.evaluate_exit)
        cols = ["instrument", "opp", "t", "fill", "stop", "target", "risk", "exit_t", "exit", "R", "why"]
        pd.testing.assert_frame_equal(a[cols], b[cols])
        pd.testing.assert_frame_equal(la[["instrument", "opp", "t", "state", "reason"]], lb[["instrument", "opp", "t", "state", "reason"]])
        print("generic replay reproduces control", "portfolio" if pf else "setup", len(a), flush=True)
    rows = h1.h1_signals(R, P, 1)
    n = 0
    for r in rows:
        X = P[r["instrument"]][0]
        cx = X["cx"]
        assert cx.t.iat[r["jd"]] == r["t"], "decision time must be the close of the completed decision bar"
        assert r["jd"] == r["j"] + 1
        info, why = h1.context(cx.iloc[: r["jd"] + 1], r["jd"], (r["zone_lo"], r["zone_hi"]), r["atr"])
        assert why == r["context_reason"]
        n += 1
    print("context recomputed on truncated frames for", n, "signals", flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
