"""Unit tests for b1t (classification, filter, scope refusals). No market data."""
import itertools
import json
from pathlib import Path

import pandas as pd
import pytest

import b1d5 as D
import b1t as T

HERE = Path(__file__).resolve().parent


def cx(states, aligns):
    return {"st1h": pd.Series(states, dtype=object), "al1h": pd.Series(aligns)}


def test_classification_equals_context_type():
    st = ["bearish", "bullish", "range"]
    al = [-1, 0, 1]
    combos = list(itertools.product(st, al))
    c = cx([s for s, _ in combos], [a for _, a in combos])
    for k, (s, a) in enumerate(combos):
        assert T.is_transition(c, k) == (D.context_type(s, a) == "transition")


def test_k_of_reads_breakout_bar():
    assert T.k_of("A+1:1234:5678.25") == 1234


def test_filter_keeps_only_transition():
    c = cx(["bearish", "bearish", "bullish", "range"], [1, -1, 1, 0])
    P = {"SPY": ({"cx": c},), "QQQ": ({"cx": c},)}
    rows = [{"instrument": s, "opp": f"A+1:{k}:1.0"} for s in ("SPY", "QQQ") for k in range(4)]
    kept = T.filter_transition(rows, P)
    assert [(r["instrument"], T.k_of(r["opp"])) for r in kept] == [("SPY", 0), ("QQQ", 0)]


def test_reference_refused_without_authorization():
    assert not T.AUTH.exists(), "authorization must not exist before the owner approves the run"
    with pytest.raises(PermissionError):
        T.prepare_period("reference")


@pytest.mark.parametrize("sym,year", [("IWM", 2022), ("SPY", 2025), ("QQQ", 2021), ("GLD", 2023)])
def test_reference_scope_refusals(sym, year):
    with pytest.raises(PermissionError):
        T._ref_minutes({}, sym, year)


def test_periods_and_contract():
    assert T.PERIODS == {"development": (2016, 2021), "reference": (2022, 2024)}
    c = json.loads((HERE / "b1t_contract.json").read_text())
    assert c["criteria"]["min_trades"] == 15 and c["criteria"]["min_exp_R"] == 0.20
    assert "not independent validation" in c["classification_of_evaluation"]
