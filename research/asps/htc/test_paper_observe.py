import numpy as np
import pandas as pd
import pytest

import paper_observe as PO


def row(k, state="closed", R=1.0, fill=100.0):
    return {"sym": "SPY", "trig_end": k, "trigger_session": "2027-01-05", "entry_time": k + 1, "fill": fill,
            "stop0": 99.0, "H": 102.0, "T2": 104.0, "risk": 1.0, "state": state,
            "exit_time": np.nan if state == "open" else k + 9, "exit_reason": "" if state == "open" else "t2",
            "R": np.nan if state == "open" else R, "R_base": np.nan if state == "open" else R,
            "t1_hit": True, "mfe_R": 2.0, "mae_R": -0.2, "hold_sessions": 3}


def df(*rows):
    return pd.DataFrame(list(rows), columns=PO.COLS)


def test_window_excludes_warmup_and_future():
    t = pd.Series(pd.to_datetime(["2026-12-30", "2027-01-04", "2027-02-01", "2027-03-01"]))
    assert PO.in_window(t, "2027-01-04", "2027-02-15").tolist() == [False, True, True, False]


def test_merge_appends_and_updates_open():
    old = df(row(1), row(2, "open"))
    new = df(row(1), row(2, "closed", R=-1.0), row(3, "open"))
    out = PO.merge(old, new)
    assert len(out) == 3 and out.loc[out.trig_end == 2, "state"].item() == "closed"


def test_merge_refuses_changed_closed_trade():
    with pytest.raises(RuntimeError):
        PO.merge(df(row(1, R=1.0)), df(row(1, R=0.5)))


def test_merge_refuses_changed_fixed_field_or_vanished_row():
    with pytest.raises(RuntimeError):
        PO.merge(df(row(2, "open")), df(row(2, "open", fill=100.5)))
    with pytest.raises(RuntimeError):
        PO.merge(df(row(1), row(2)), df(row(1)))


def test_runner_refuses_before_observation_start():
    with pytest.raises(SystemExit):
        PO.run("2026-12-31")


def test_freeze_verification_passes_on_frozen_code():
    PO.verify_freeze()
