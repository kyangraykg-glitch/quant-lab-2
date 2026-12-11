"""Reused perception reproduces the inherited implementations exactly on synthetic data (spec 2, 8).
Inherited functions are imported from the pinned source and called unchanged."""
import numpy as np
import pandas as pd
import pytest

from sss import inherited as I, perception as P, references as RF, synthetic as SY
from helpers import cfg

from lab2.indicators import atr as inh_atr
from lab5.structure import s2 as S2
from lab5.structure.common import fractal_idx
from lab5.events import session_frame
from strategy import engine_v2 as V


@pytest.fixture(scope="module")
def world():
    bg = SY.background(26 * 12, seed=5, step=0.18)
    m, s, _ = SY.world(bg, warm_sessions=4)
    M = P.build("SYN", m, s, cfg)
    raw = P.raw_bars(m, s, cfg)
    return M, raw, s


def test_atr_wilder_own_timeframe(world):
    M, raw, _ = world
    for tf in ("5m", "15m", "1h", "4h"):
        np.testing.assert_array_equal(M.tf[tf].A, inh_atr(raw[tf], 14))


def test_s2_swings(world):
    M, raw, _ = world
    for tf in ("1h", "4h"):
        df = S2.zigzag(raw, tf, 2.0)
        assert len(df) == len(M.swings[tf])
        assert sorted(df["price"].round(6)) == sorted(round(s.price, 6) for s in M.swings[tf])
        assert sorted(df["c"]) == sorted(s.avail_ns for s in M.swings[tf])


def test_fractals_n2(world):
    M, raw, _ = world
    hi, lo = fractal_idx(raw["15m"], 2)
    got = {(s.side, s.ext_idx) for s in M.swings["15m"]}
    want = {(1, int(i)) for i in hi} | {(-1, int(i)) for i in lo}
    assert got == want
    for s in M.swings["15m"]:   # confirmation is the close of ext + n
        assert s.conf_idx == s.ext_idx + 2


def test_ema_values_match_engine_v2(world):
    M, raw, s = world
    e, warm = V._ema3(raw["15m"], s, [5, 9, 20], 100)
    np.testing.assert_allclose(M.ema["15m"]["e5"], e[:, 0], equal_nan=True)
    np.testing.assert_allclose(M.ema["15m"]["e20"], e[:, 2], equal_nan=True)
    # SSS never treats a warm-up bar as known (inherited warm mask is cnt <= 100)
    assert not (M.ema["15m"]["known"] & warm).any()


def test_prior_day_week_levels(world):
    M, raw, _ = world
    sf = session_frame({"regime.daily_sma_sessions": 200, "controls.gap.atrd_length": 14,
                        "controls.gap.threshold_atrd": 1.0}, raw)
    lv = {r.id: r.price for r in M.levels}
    for sd, row in sf.iterrows():
        k = str(sd.date())
        for col, rid in (("PDH", f"PD|H|{k}"), ("PDL", f"PD|L|{k}"), ("PWH", f"PW|H|{k}"), ("PWL", f"PW|L|{k}")):
            if np.isfinite(row[col]):
                assert lv[rid] == pytest.approx(row[col])
            else:
                assert rid not in lv


def _cx(M, raw, s):
    b = M.tf["15m"]
    sf = session_frame({"regime.daily_sma_sessions": 200, "controls.gap.atrd_length": 14,
                        "controls.gap.threshold_atrd": 1.0}, raw)
    sess_of = pd.DatetimeIndex(s.index[b.session])
    cx = pd.DataFrame({"t": b.end, "A": b.A, "C": b.C, "session": sess_of})
    for k in ("PDH", "PDL", "PWH", "PWL"):
        cx[k] = sf[k].reindex(sess_of).to_numpy()
    return cx


def test_zones_inclusive_mode_reproduce_engine_v2(world):
    M, raw, s = world
    R = {"areas": I._y("rules_v2")["areas"]}
    maj, ctx = S2.zigzag(raw, "1h", 2.0), S2.zigzag(raw, "4h", 2.0)
    cx = _cx(M, raw, s)
    inh = V._zones(R, {"major": maj, "context": ctx}, cx, s)
    inv = RF.Inventory(M, cfg)
    bits = {"swing_1h": 1, "swing_4h": 2, "PD": 4, "PW": 8}
    checked = 0
    for j in range(len(cx)):
        mine = inv.display(j, M.tf["15m"].C[j])
        want = inh[j]
        assert len(mine) == len(want), j
        for z, w in zip(mine, want):
            assert (z.lo, z.hi, z.strength) == pytest.approx(tuple(w[:3]))
            assert sum(bits[k] for k in z.kinds) == int(w[3])
            checked += 1
    assert checked > 1000


def test_trendlines_inclusive_mode_reproduce_engine_v2(world):
    M, raw, s = world
    R = {"areas": I._y("rules_v2")["areas"]}
    maj = S2.zigzag(raw, "1h", 2.0).sort_values(["c", "ext_idx"], kind="stable").reset_index(drop=True)
    cx = _cx(M, raw, s)
    inh = V._trendlines(R, maj, cx, raw["1h"])
    n_line = 0
    for j in range(len(cx)):
        for d in (1, -1):
            res, v = RF.trendline(M, cfg, j, d, mode="inclusive")
            w = inh[d][j]
            if res is None:
                assert not np.isfinite(w), (j, d, v)
            else:
                n_line += 1
                assert d * v == pytest.approx(w)
    assert n_line > 50
