"""Synthetic checks of the Stage 1 M2 signal construction (no market data)."""
import numpy as np
import pandas as pd
import pytest

import stage1 as S

H = 3600 * 10**9


def bars(closes):
    end = pd.to_datetime(np.arange(1, len(closes) + 1) * H, utc=True)
    return pd.DataFrame({"close": closes, "end": end})


def major(rows):
    # rows: (type, price, ext_idx, confirm_bar)
    return pd.DataFrame([{"type": t, "price": p, "ext_idx": x, "c": (cb + 1) * H, "e": (x + 1) * H} for t, p, x, cb in rows])


def test_close_through_invalidates_wick_does_not():
    # high 110 @1 (conf 2), low 100 @3 (conf 4), close above 110 at bar 6 -> protection = low 100
    closes = [105, 109, 106, 100.5, 104, 107, 111, 101, 100.0, 99.9, 99.0]
    sw = major([(1, 110.0, 1, 2), (-1, 100.0, 3, 4)])
    T, tfb = S.tracker_1h(bars(closes), sw)
    assert T.protection(1, 6)["price"] == 100.0
    # close 100.0 equals the level: not strictly through, protection survives
    assert T.protection(1, 8) is not None
    inv = S.invalidation_times(T)
    assert list(inv) == [int(tfb.end[9])]
    assert T.protection(1, 9) is None


def test_no_protection_no_signal():
    closes = [100, 101, 102, 103]
    T, tfb = S.tracker_1h(bars(closes), major([(-1, 99.0, 0, 1)]))
    assert len(S.invalidation_times(T)) == 0


def test_signal_alignment():
    t15 = np.arange(1, 17) * H // 4
    a = S.signal(t15, np.array([H, 3 * H]))
    assert list(np.flatnonzero(a == -1)) == [3, 11]
    with pytest.raises(AssertionError):
        S.signal(t15, np.array([H + 1]))


def test_with_signal_does_not_mutate():
    X = {"cx": pd.DataFrame({"t": [1, 2], "al15": [-1, 1]}), "raw": 1}
    Y = S.with_signal(X, np.zeros(2, int))
    assert list(X["cx"].al15) == [-1, 1] and list(Y["cx"].al15) == [0, 0] and Y["raw"] == 1
