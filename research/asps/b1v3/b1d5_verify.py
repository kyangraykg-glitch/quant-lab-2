"""B1 D5 data-level verification before freezing. No D5 exit, P&L or excursion is computed.

Checks: (1) intents reconcile exactly with the outcome-blind feasibility candidates; (2) plan_d5 differs from the
frozen capped_plan only on natural-minimum rejections, and its stop/limit/anchor equal the frozen formula everywhere;
(3) prefix causality on real data: decide() on arrays truncated at the decision reproduces each sampled intent;
(4) A0 x R3 through the same harness reproduces the committed ledgers (evidence/n/BASE_*).
Run from research/asps/source: python ../b1v3/b1d5_verify.py ../b1v3/evidence/d5_verify"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import b1d5 as D  # noqa: E402
import phase1 as P1  # noqa: E402
import rev  # noqa: E402
from rev_run import attach  # noqa: E402

NAT = "decision risk at or under natural minimum"


def main(out):
    import b1v2 as B
    import model as F
    from capped import capped_plan
    from cont import lows5
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    chk = {}
    rows, it = D.intents_d5(R, P, FIVE)
    led = pd.DataFrame(rows)
    led.to_csv(out / "recognition_ledger.csv.gz", index=False)
    chk["recognised_opportunities"] = len(led)
    chk["intents"] = len(it)
    chk["gate_counts"] = led.gate.value_counts().to_dict()
    # (1) feasibility reconciliation
    fz = pd.read_csv(HERE / "evidence/d5_feasibility/candidates.csv.gz")
    g = fz.candle_ok & fz.mom_ok & fz.disp_ok & ~fz.consol & ~fz.h1_reject & (fz.close_above_edge_atr <= .5)
    exp = set(zip(fz[g].instrument, fz[g].b, fz[g].edge.round(6)))
    got = set((r["instrument"], r["b5"], round(r["edge"], 6)) for r in it)
    chk["intents_equal_feasibility_set"] = exp == got
    chk["recognised_equal_feasibility_crossings"] = len(led) == len(fz)
    # (2) plan level
    bad, nat, ok_plan, ok_exec = 0, 0, 0, 0
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    h1, m1 = map(int, R["session"]["decision_window"][1].split(":"))
    for r in it:
        z = P[r["instrument"]][0]["zones"][r["jd"]]
        p, w = D.plan_d5(r, R, z, C)
        p0, w0 = capped_plan(R, z, r["trigger_close"], r["atr"], r["I"], C)
        if w0 is None and (p, w) != (p0, w0):
            bad += 1
        if w0 not in (None, NAT) and w is None:
            bad += 1
        nat += w0 == NAT and w is None
        if p is not None:
            stop = r["I"] - R["risk"]["stop_buffer_atr"] * r["atr"]
            bad += not (abs(p["stop"] - stop) < 1e-12 and abs(p["anchor_limit"] - r["trigger_close"] - .02) < 1e-12
                        and abs(p["limit"] - (r["trigger_close"] + .25 * p["risk"])) < 1e-12)
            ok_plan += 1
            et = pd.Timestamp(r["t"], tz="UTC").tz_convert("America/New_York")
            ok_exec += (h0 * 60 + m0 <= et.hour * 60 + et.minute <= h1 * 60 + m1) and not r["last_bar"]
    chk["plan_differs_only_on_natural_and_formula_exact"] = bad == 0
    chk["plans_enabled_by_natural_clause_removal"] = int(nat)
    chk["plans_accepted"] = ok_plan
    chk["plans_accepted_in_decision_window"] = ok_exec
    chk["feasibility_expected_311"] = ok_exec == 311
    # (3) prefix causality on data
    rng = np.random.default_rng(19)
    samp = [it[i] for i in rng.choice(len(it), 40, replace=False)]
    same = 0
    for r in samp:
        X, _, _, mask = P[r["instrument"]]
        a = D.arrays(X, mask, R)
        k, b = r["k"], r["b5"]
        a2 = {kk: (v[:k + 1] if isinstance(v, np.ndarray) else v[:k + 1]) for kk, v in a.items()}
        f = {kk: v[:b + 1] for kk, v in FIVE[r["instrument"]].items() if kk in ("O5", "H5", "L5", "C5", "end5")}
        _, it2 = D.decide(a2, f, R, r["instrument"])
        same += any(x == {kk: v for kk, v in r.items()} for x in it2)
    chk["prefix_causality_40"] = same == 40
    # (4) A0 x R3 harness reproduction
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    sym_of = {id(P[s][1]): s for s in P}
    ia, pre = B.intents_a(R, R3, P)
    for bk in ("setup", "portfolio"):
        legs = {}
        with rev.managed("R3", legs, sym_of, refs):
            tr, _ = B.replay(R, P, C, ia, pre, bk == "portfolio")
        x = attach(P1.diagnostics(tr, P, C), legs, P, R)
        prev = pd.read_csv(HERE / f"evidence/n/BASE_{bk}_trades.csv.gz", float_precision="round_trip")
        chk[f"A0_reproduces_committed_{bk}"] = bool(len(prev) == len(x) and all((prev[c].to_numpy() == x[c].to_numpy()).all() for c in P1.COLS))
    flags = [v for kk, v in chk.items() if isinstance(v, bool)]
    chk["all_pass"] = all(flags)
    (out / "checks.json").write_text(json.dumps(chk, indent=1, default=str))
    print(json.dumps(chk, indent=1, default=str))
    return 0 if chk["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
