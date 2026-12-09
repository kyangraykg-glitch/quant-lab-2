"""A2 event layer: touch rule, structure pass equal to the frozen timeline, causality of events."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lab5 import config as c5
from lab5 import events as E
from lab5 import matching as mt

CFG = c5.load()


def test_touch_rule_sides():
    assert E._touch(100.0, 101.0, 100.1, 101.2, 0.25) == 1        # support from above
    assert E._touch(100.0, 99.0, 98.8, 99.8, 0.25) == -1          # resistance from below
    assert E._touch(100.0, 100.1, 99.9, 100.2, 0.25) == 0         # already at the level: no touch
    assert E._touch(100.0, 101.0, 100.5, 101.2, 0.25) == 0        # not reached


def test_matching_exact_cells():
    ev = pd.DataFrame({"k": [1, 2, 3], "x": [0.0, 1.0, 2.0]})
    pool = pd.DataFrame({"k": [1, 1, 2], "x": [0.0, 0.1, 1.0]})
    pr = mt.match(ev, pool, ["k"], 5, 1)
    assert set(pr["event"]) == {0, 1} and len(pr) == 10
    assert all(pool.loc[c, "k"] == ev.loc[e, "k"] for e, c in pr.itertuples(index=False))


@pytest.fixture(scope="module")
def spy():
    from lab5 import data, structure as st
    try:
        sess = data.dev_sessions(CFG)
        bars = data.build_bars(CFG, data.load_minutes(CFG, "SPY"), sess)
    except Exception as e:                                          # pragma: no cover
        pytest.skip(f"cached data unavailable: {e}")
    return CFG, bars, st.detect(CFG, bars, "S2")


def test_structure_pass_equals_frozen_timeline(spy):
    from lab5.structure import state as stt
    cfg, bars, raw = spy
    args = (cfg["events.break_buffer_atr"], cfg["structure.trend_default"])
    tl0, ev0 = stt.timeline(raw["major"], bars["15m"], *args)
    tl1, ev1 = E.structure_pass(raw["major"], bars["15m"], args[0], cfg["events.H4.near_miss_atr"], args[1])
    assert (tl0["state"].to_numpy() == tl1["state"].to_numpy()).all()
    assert (tl0["prot_id"].to_numpy() == tl1["prot_id"].to_numpy()).all()
    got = ev1[ev1["kind"].isin(["BOS", "CHoCH"])][["end", "kind", "dir", "id"]].to_dict("records")
    want = [{k: e[k] for k in ("end", "kind", "dir", "id")} for e in ev0]
    assert got == want


def test_level_events_are_causal(spy):
    """Events up to a cut are identical when the bars after the cut are removed."""
    cfg, bars, raw = spy
    cut = bars["15m"]["end"].iloc[8000]
    sf = E.session_frame(cfg, bars)
    full = E.level_events(cfg, bars, raw, sf)
    part_bars = {k: (v[v["end"] <= cut] if "end" in v else v[v.index <= cut]) for k, v in bars.items()}
    part_raw = {k: v[v["c"] <= int(pd.Timestamp(cut).value)] for k, v in raw.items()}
    part = E.level_events(cfg, part_bars, part_raw, E.session_frame(cfg, part_bars))
    f = full[full["end"] <= int(pd.Timestamp(cut).value)].reset_index(drop=True)
    pd.testing.assert_frame_equal(f[["j", "fam", "placebo", "d", "level"]], part[["j", "fam", "placebo", "d", "level"]])
