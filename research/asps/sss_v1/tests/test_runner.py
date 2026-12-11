"""Runner guard, paired comparison and saved-benchmark arithmetic (read-only; no historical run)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from sss import run as R, synthetic as SY
from sss.scenarios import SCENARIOS
from helpers import cfg, CFG11

ASPS = Path(__file__).resolve().parents[2]


def test_historical_refused():
    with pytest.raises(R.HistoricalRefused):
        R.guard(cfg, "historical")
    with pytest.raises(R.HistoricalRefused):
        R.guard(dict(cfg, historical_evaluation_authorized=True), "synthetic")
    R.guard(cfg, "synthetic")


def test_runner_has_no_market_data_input():
    src = (Path(R.__file__)).read_text()
    for bad in ("data/cache", "read_parquet", "alpaca", "ALPACA", "load_minutes"):
        assert bad not in src


def test_paired_comparison_shared_stream():
    """v1.1 regression pin (commit 99bbdc3): there the branch-2 wait came from a stale-event reassessment."""
    script, spikes, _ = SCENARIOS["correction_conflict_recovery"]
    m, s, k0 = SY.scenario(script, spikes=spikes)
    M, res = R.run_world("x", m, s, CFG11, None)
    comp, rows = R.compare(res)
    lin_a = {x["lineage"] for x in res["contextual"]["lineages"]}
    lin_b = {x["lineage"] for x in res["structural_baseline"]["lineages"]}
    assert lin_a & lin_b                                   # shared recognition stream (lineage ids)
    assert any(r_["contextual"].startswith("wait:2_") for r_ in rows)


def test_saved_capped_entry_benchmark_arithmetic():
    """Recompute the saved capped_entry 0.25R portfolio metrics from its committed trade ledger."""
    ev = ASPS / "capped_entry" / "evidence" / "run"
    res = json.loads((ev / "results.json").read_text())["capped_entry_025R_portfolio"]["metrics"]
    tr = pd.read_csv(ev / "capped_entry_025R_portfolio_trades.csv.gz")
    assert res["base"]["gross_R"] == pytest.approx(tr.R.sum(), abs=1e-9)
    assert res["base"]["net_R_exact"] == pytest.approx((tr.R - 0.02 / tr.risk).sum(), abs=1e-9)
    assert res["stress"]["net_R_exact"] == pytest.approx((tr.R - 0.04 / tr.risk).sum(), abs=1e-9)
    assert res["base"]["net_R_exact"] == pytest.approx(-6.688262613295283)
