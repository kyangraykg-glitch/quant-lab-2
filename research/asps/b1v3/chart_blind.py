"""Blind decision-time chart set for the independent visual review (directive "Profit Concentration and Natural-Risk
Evaluation Amendment" §5). Re-renders the 45 decision-time charts of evidence/chart_package with:
  - neutral titles and file names (B01..B45, a seeded random order unrelated to category or time),
  - no selection category, no opportunity id, no natural-risk figure (which would reveal the rejected examples),
  - no outcome (the decision panels draw only bars completed at the decision, as before).
The key (blind id -> example, categories) and the outcome material are written to a separate folder.
Run from research/asps/source: python ../b1v3/chart_blind.py ../b1v3/evidence/chart_review_blind ../b1v3/evidence/chart_review_key"""
import re
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import chart_pkg as CP  # noqa: E402

SEED = 20261213


def main(blind, keydir):
    blind, keydir = Path(blind), Path(keydir)
    (blind / "charts").mkdir(parents=True, exist_ok=True)
    keydir.mkdir(parents=True, exist_ok=True)
    perm = np.random.default_rng(SEED).permutation(45) + 1
    orig_draw = CP.draw
    seen = {}

    def draw(path, title, panels, levels, zones, notes, mark=None, decision=True, legs=None):
        path = Path(path)
        if "decision-time view" not in title:
            return orig_draw(path, title, panels, levels, zones, notes, mark, decision, legs)
        n = int(path.name[:2])
        bid = f"B{perm[n - 1]:02d}"
        clean = re.sub(r"^(\S+) A[+-]\d+:\d+:[\d.]+ \|", r"\1 |", notes)
        clean = re.sub(r"; natural risk close-stop [-+\d.]+ ATR", "", clean)
        assert "natural" not in clean and not re.search(r"A[+-]\d+:\d+", clean)
        seen[n] = bid
        orig_draw(blind / "charts" / f"{bid}.png", f"Example {bid}: decision-time view (completed bars only; no outcome shown)",
                  panels, levels, zones, clean, mark, decision, legs)
        return orig_draw(path, title, panels, levels, zones, notes, mark, decision, legs)

    CP.draw = draw
    tmp = Path(tempfile.mkdtemp())
    try:
        CP.main(tmp)
    finally:
        CP.draw = orig_draw
    # the regenerated decision ledger must equal the committed package (same examples, same decision fields)
    new = pd.read_csv(tmp / "decision_ledger.csv")
    old = pd.read_csv(HERE / "evidence/chart_package/decision_ledger.csv")
    assert new.drop(columns=["chart"]).equals(old.drop(columns=["chart"])), "regenerated package differs from the committed one"
    assert sorted(seen) == list(range(1, 46))
    shutil.rmtree(tmp)
    old["blind_id"] = [seen[int(n)] for n in old.example]
    info = old[["blind_id", "instrument", "decision_et", "area", "strength", "kinds", "st1h", "st4h", "st15", "edge", "T", "I", "stop", "anchor",
                "planned_risk_atr", "trigger_close_above_edge_atr", "close_minus_e20_atr", "bars_after_breakout", "tps"]].copy()
    info["chart"] = [f"charts/{b}.png" for b in info.blind_id]
    info.sort_values("blind_id").to_csv(blind / "decision_info.csv", index=False)
    form = pd.DataFrame({"blind_id": sorted(info.blind_id)})
    for c in ("boundary_type", "meaningful_structural_progression", "entry_timing", "expected_quality", "decision_time_evidence", "confidence"):
        form[c] = ""
    form.to_csv(blind / "REVIEW_FORM.csv", index=False)
    key = old[["blind_id", "example", "category", "all_categories", "instrument", "opp", "decision_et", "chart"]].sort_values("blind_id")
    key["outcome_chart"] = key.chart.str.replace("decision/", "outcome/", regex=False)
    key.to_csv(keydir / "KEY.csv", index=False)
    print("blind charts:", len(seen))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
