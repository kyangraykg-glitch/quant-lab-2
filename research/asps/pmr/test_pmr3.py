"""Synthetic tests for pmr3.py."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "htc"))
import htc_eval as HE  # noqa: E402
import pmr  # noqa: E402
import pmr2  # noqa: E402
import pmr3  # noqa: E402
from test_pmr import inst  # noqa: E402


def zigzag(up=True, n=60):
    x = np.arange(n)
    return 100 + (0.3 if up else -0.3) * x + 3 * np.sin(x / 2.0)


def test_state_matches_d1_and_mirror():
    for up, want in ((True, "bullish"), (False, "bearish")):
        I = inst(zigzag(up))
        st = pmr3.structure_state(I)
        assert ((st == "bullish") == HE.d1_simple(I, None)).all()
        assert st[-1] == want


def test_matched_controls_are_non_bullish_non_event():
    rng = np.random.default_rng(3)
    c = 100 + np.cumsum(rng.normal(0, 1, 120))
    I = inst(c)
    ctx = np.zeros(120, bool); ctx[60:] = True
    T = pmr.table(I, ctx)
    NB, BU, n = pmr3.frames(T)
    ev = pmr2.events(T)
    base = ~T.reserved.to_numpy() & T.complete.to_numpy()
    assert n == int((base & ~ctx & ~ev).sum())
    assert (~NB.ctx).all() and BU.ctx.all() and len(NB) + len(BU) == int(ev.sum())
    m = T[base & ~ctx & ~ev].fwd3.mean()
    assert np.allclose(NB.xm3, NB.fwd3 - m)


def test_next_session_excursions():
    c = [10, 11, 10.5, 10.2, 10.4] + [10.4] * 6
    I = inst(c)
    T = pmr3.add_next_session(pmr.table(I, np.zeros(11, bool)), I)
    assert np.isclose(T.mfe1[3], (10.4 + 0.5 - 10.2) / 1.0) and np.isclose(T.mae1[3], 10.2 - 9.9)
