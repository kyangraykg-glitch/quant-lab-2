import numpy as np
import pandas as pd

import model as F
from capped import CAP_R, capped_plan, replay_capped
from model import Contract, MIN, arrival
from scripts.strategy_v2 import rules

C = Contract(1, .02, .02, .02, .01, .02, .04)


def test_anchors_and_qualification_unchanged():
    R = rules()
    z = np.array([[110., 110.5, 2., 1.], [101.2, 101.3, 1., 1.]])
    for close, atr, inv in [(100, 1, 98.6), (100, 1, 99.5), (100, 1, 96.), (100, 1, 97.3), (100, .5, 99.)]:
        a, ra = F.price_plan(R, z, close, atr, inv, C)
        b, rb = capped_plan(R, z, close, atr, inv, C)
        assert ra == rb
        if a is None:
            assert b is None
            continue
        for k in ("stop", "risk", "target", "anchor"):
            assert b[k] == a[k]
        assert b["anchor_limit"] == a["limit"] == close + .02
        assert b["risk"] == close + .02 - b["stop"]
        assert b["target"] == close + .02 + b["risk"]
        assert b["cap"] == b["limit"] == close + CAP_R * a["risk"]
        assert b["cap"] > a["limit"]


def test_cancel_threshold_includes_debit():
    m = dict(t=np.arange(4, dtype=np.int64) * MIN, open=np.array([100., 100.48, 100.5, 100.]),
             sid=np.zeros(4, dtype=int), su=["s"], flat=np.array([3]))
    cap = 100.5
    e, raw, why = arrival(m, MIN, "s", cap, .02)
    assert why is None and raw + .02 <= cap  # 100.48 + .02 == cap fills
    e, raw, why = arrival(m, 2 * MIN, "s", cap, .02)
    assert why == "opening_price_outside_limit"  # 100.50 + .02 > cap cancels


def test_frozen_module_not_mutated():
    assert F.replay.__globals__["price_plan"] is F.price_plan
    assert replay_capped.__module__ == "capped"
