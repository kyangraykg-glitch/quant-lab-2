"""Candidate rules read only completed bars and the row's visible fields (synthetic episodes only)."""
from __future__ import annotations

import copy

from lab5 import replay_agreement as ra
from lab5 import replay_rules as rr
from tests.test_lab5_replay_agreement import SESSION_OPEN, _bars


def ep(slope):
    ss = list(range(-12, 0)) + [1, 2]
    f = lambda g: 100.0 + slope * (g - ra.G(1, SESSION_OPEN)) / 60.0
    return {"id": "X", "sessions": [{"n": s, "open": 570, "close": 960} for s in ss],
            "bars": {tf: _bars(m, ss, f) for tf, m in (("5m", 5), ("15m", 15), ("1h", 60), ("4h", 240))}}


def row(clock, state="flat", **leak):
    return {"episode": "X", "checkpoint": None, "level": "episode", "clock": clock, "state": state, **leak}


def test_direction_follows_4h_trend_and_c2_waits_out_the_open():
    up, down = ep(0.05), ep(-0.05)
    g_open, g_late = ra.G(1, SESSION_OPEN + 5), ra.G(1, 615)
    assert rr.C1.decide(None, row(g_open), up)["label"] == "enter_long"
    assert rr.C1.decide(None, row(g_open), down)["label"] == "enter_short"
    assert rr.C2.decide(None, row(g_open), up)["label"] == "wait"
    assert rr.C2.decide(None, row(g_late), up)["label"] == "enter_long"


def test_state_overrides_and_plan_sides():
    up = ep(0.05)
    g = ra.G(1, 615)
    assert rr.C1.decide(None, row(g, "in_position"), up)["label"] == rr.C1.spec["state"]["in_position"]
    assert rr.C1.decide(None, row(g, "order_pending"), up)["label"] == rr.C1.spec["state"]["order_pending"]
    d = rr.C1.decide(None, row(g), up)
    assert d["stop"] < d["entry"] < d["target"]


def test_owner_fields_and_future_bars_are_not_read():
    up = ep(0.05)
    g = ra.G(1, 615)
    base = rr.C1.decide(None, row(g), up)
    assert rr.C1.decide(None, row(g, label="enter_short", stop=1.0, target=2.0, entry=3.0), up) == base
    future = copy.deepcopy(up)
    for tf, b in future["bars"].items():
        for i, (s, e) in enumerate(zip(b["s"], b["e"])):
            if ra.G(s, e) > g:
                for k in ("o", "h", "l", "c"):
                    b[k][i] = 1.0               # a crash after the decision changes nothing before it
    assert rr.C1.decide(None, row(g), future) == base
