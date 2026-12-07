"""Lab 4: holdout lock on the new window, regression window, split factors, earnings-gap proxy."""
import numpy as np
import pandas as pd
import pytest

from lab2.safety import TestPeriodLocked, check_period, train_end_close
from lab4 import config as c4
from lab4 import costs, gaps


def test_hashes_match():
    c4.check_rules_hash()


def test_lab4_window_and_lock():
    cfg = c4.load()
    assert cfg["periods.train_end"] == "2024-12-31" and cfg["periods.test_start"] == "2025-01-01"
    assert train_end_close(cfg) == pd.Timestamp("2024-12-31 16:00", tz="America/New_York")
    check_period(cfg, pd.Timestamp("2024-12-31 21:00", tz="UTC"))           # TRAIN close: allowed
    for end in ("2024-12-31 21:01", "2025-01-02 15:00", "2026-06-01 15:00"):
        with pytest.raises(TestPeriodLocked):
            check_period(cfg, pd.Timestamp(end, tz="UTC"))
    with pytest.raises(TestPeriodLocked):                                   # no Lab 4 frozen spec yet
        check_period(cfg, pd.Timestamp("2025-01-02 15:00", tz="UTC"), unlock_test=True)
    assert cfg["test_lock.frozen_spec"] == "results/lab4_frozen_spec.yaml"


def test_regression_window_is_lab3():
    cfg = c4.load_regression()
    assert (cfg["periods.train_start"], cfg["periods.train_end"]) == ("2016-01-04", "2020-12-04")
    assert cfg["project.cache_dir"] == "data/cache"


def test_split_factors():
    idx = pd.DatetimeIndex(["2020-08-28", "2020-08-31", "2020-09-01"])
    raw = pd.DataFrame({"close": [500.0, 125.0, 130.0]}, index=idx)
    spl = pd.DataFrame({"close": [125.0, 125.0, 130.0]}, index=idx)
    F = costs.split_factors(raw, spl)
    assert F.tolist() == [4.0, 1.0, 1.0]
    assert costs.splits_found(F)[0]["split_ratio"] == 4.0
    t = pd.DatetimeIndex(["2020-08-28 10:00", "2020-08-31 10:00"]).tz_localize("America/New_York")
    assert costs.cost_per_adj_share(0.01, costs.factor_at(F, t)).tolist() == [0.0025, 0.01]


def test_gap_table_uses_previous_atr_only():
    sess = pd.date_range("2024-01-01", periods=20, freq="B")
    rows = []
    for k, d in enumerate(sess):
        px = 100.0 + (30.0 if k == 18 else 0.0)                            # big gap on day 18
        for m in range(3):
            rows.append({"session": d, "open": px, "high": px + 1, "low": px - 1, "close": px})
    rth = pd.DataFrame(rows)
    g = gaps.gap_table(rth, 14, 3.0)
    assert not g["known"].iloc[:14].any() and g["known"].iloc[14:].all()   # 14 earlier daily bars
    assert bool(g["big"].iloc[18]) and int(g["big"].sum()) == 2                 # gap up, then gap back
    g_cut = gaps.gap_table(rth[rth.session <= sess[18]], 14, 3.0)
    pd.testing.assert_frame_equal(g.iloc[:19], g_cut)
    tag = gaps.tag(g, pd.Timestamp(sess[18]).tz_localize("America/New_York"),
                   pd.Timestamp(sess[19]).tz_localize("America/New_York"))
    assert tag["gap_at_entry"] is True and tag["gap_in_hold"] is True
