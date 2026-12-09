import numpy as np
import pandas as pd
import pytest

from lab5.structure.state import trend_arrays
from root_audit.run_audit import corrected_opportunities, execution
from strategy import engine as G, engine_v2 as V


def test_terminal_correction_keeps_other_opportunities_and_prior_decisions():
    opp = {"fam": "B", "end": "completed: new leg extreme", "end_j": 12,
           "rows": [(10, 1, 0, "area"), (11, 1, 0, "area")]}
    original = list(opp["rows"])
    corrected, unchanged = list(corrected_opportunities([opp, {**opp, "fam": "A"}]))
    assert corrected["rows"] == original[:1]
    assert unchanged["rows"] == opp["rows"] == original


@pytest.mark.parametrize("d", [1, -1])
def test_execution_caps_only_favorable_gaps_and_keeps_adverse_gap(d):
    tr = pd.DataFrame(dict(d=[d,d,d], why=["early_gap","stop_gap","early"],
                           R=[2.,-2.,1.], risk=[1.,1.,1.],target_R=[2.,2.,2.]))
    assert list(execution(tr,cap=True).R) == [1.,-2.,1.]
    np.testing.assert_allclose(execution(tr,cap=True,slip=.02).R,[.98,-2.04,.98])
    assert list(tr.R) == [2.,-2.,1.]


def test_htf_reflection():
    typ = np.array([1,-1,1,-1,1,-1])
    px = np.array([100.,98.,102.,99.,105.,104.])
    for reader in ("last_two_pivots","last_three_pivots","dominant_leg"):
        assert trend_arrays(typ,px,reader) == "bullish"
        assert trend_arrays(-typ,200.-px,reader) == "bearish"


def test_frozen_gap_at_open_precedes_ambiguous_range():
    m = {"open": np.array([100.,103.,100.]),
         "high": np.array([100.5,104.,100.]),"low":np.array([99.5,98.,100.])}
    assert G._scan(m,0,2,1,99.,101.)==(103.,1,"target_gap")
    m["open"][1]=100.
    assert G._scan(m,0,2,1,99.,101.)==(99.,1,"stop")


def test_inherited_momentum_is_asymmetric():
    assert V._mom(3,2,1,1)
    assert not V._mom(-3,-2,-4,-1)


def test_drawdown_duration_includes_recovery_timestamp():
    from root_audit.run_audit import longest_underwater
    assert longest_underwater(np.array([0., 1., -1., 2.]), np.array([0, 4, 6, 12])) == (4,12)
    assert longest_underwater(np.array([0., 1., 2.]), np.array([0, 4, 6])) == (0,0)
