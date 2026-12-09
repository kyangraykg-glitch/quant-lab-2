"""Produce matched management and combined-pathway portfolio diagnostics."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from scripts import strategy_v2 as S, strategy_v4 as F

root = Path(sys.argv[1])
reconciled = Path(sys.argv[2])
R = S.rules()
core = pd.read_csv(reconciled / "B1_trades.csv.gz", float_precision="round_trip")
V3 = pd.read_csv(reconciled / "V3_D_trades.csv.gz", float_precision="round_trip")
F.EXP = root
result = {"management": {}, "combined": {}}

def holding(tr):
    return (tr.exit_t - tr.t) / (60 * 10**9)

def key(tr):
    return tr.instrument + "|" + tr.opp

for n in ("D1", "D2"):
    result["management"][n] = {}
    for mult in (1, 2):
        tr = pd.read_parquet(root / f"{n}_trades_{mult}x.parquet")
        a = core.assign(key=key(core), net=S.net_R(R, core, mult), hold=holding(core)).set_index("key")
        b = tr.assign(key=key(tr), net=S.net_R(R, tr, mult), hold=holding(tr)).set_index("key")
        assert set(a.index) == set(b.index)
        b = b.reindex(a.index)
        changed = (a.exit_t != b.exit_t) | ((a.exit - b.exit).abs() > 1e-9)
        delta = b.net - a.net
        # Distinguish modeled breakeven from negligible floating point residuals.
        eps = 1e-10
        improved = (a.net < -eps) & (delta > eps)
        impaired = (a.net > eps) & (delta < -eps)
        match = F.match(R, core, tr, "B1", n)
        match = match.set_index("key")
        match["net_baseline"] = a.net
        match["net_candidate"] = b.net
        match["delta_R"] = delta
        match["exit_changed"] = changed
        match["baseline_exit_reason"] = a.why
        match["candidate_exit_reason"] = b.why
        match["baseline_hold_min"] = a.hold
        match["candidate_hold_min"] = b.hold
        match["loss_reduced"] = improved
        match["winner_impaired"] = impaired
        F.write(match.reset_index(), f"{n}_management_comparison_{mult}x")
        events = pd.read_parquet(root / f"{n}_management_{mult}x.parquet")
        result["management"][n][str(mult)] = {
            "stop_updates": len(events), "positions_updated": int(events[["instrument", "opp"]].drop_duplicates().shape[0]),
            "changed_exits": int(changed.sum()), "losses_reduced": int(improved.sum()),
            "losses_raised_to_breakeven_or_better": int((improved & (b.net >= -eps)).sum()),
            "winners_impaired": int(impaired.sum()),
            "winners_turned_to_breakeven_or_loss": int((impaired & (b.net <= eps)).sum()),
            "R_saved_on_losers": float(delta[improved].sum()),
            "R_sacrificed_on_winners": float(-delta[impaired].sum()),
            "net_R_change": float(delta.sum()),
            "median_baseline_hold_min": float(a.hold.median()), "median_candidate_hold_min": float(b.hold.median()),
            "candidate_exit_reasons": b.why.value_counts().to_dict(),
            "baseline_exit_reasons": a.why.value_counts().to_dict(),
        }

for n in ("F1", "F2"):
    tr = pd.read_parquet(root / f"{n}_trades_2x.parquet")
    joined = pd.concat([core, tr], ignore_index=True)
    taken = F.port_taken(R, joined)
    result["combined"][n] = {
        "metrics": S.metrics(R, taken, 2),
        "accepted_by_direction": {str(k): int(v) for k, v in taken.d.value_counts().items()},
        "displaced_core": len(set(key(F.port_taken(R, core))) - set(key(taken[taken.d>0]))),
    }
    F.write(F.match(R, F.port_taken(R, core), taken, "B1", f"B1_plus_{n}"), f"{n}_combined_portfolio_comparison")

F.write(F.match(R, V3, core, "V3_D", "B1"), "V3_D_to_B1_matched")
F.write(F.match(R, F.port_taken(R, V3), F.port_taken(R, core), "V3_D", "B1"), "V3_D_to_B1_portfolio_matched")
result["baseline_to_final_counts"] = pd.read_parquet(root / "V3_D_to_B1_matched.parquet").category.value_counts().to_dict()
(root / "additional_diagnostics.json").write_text(json.dumps(result, indent=2))
