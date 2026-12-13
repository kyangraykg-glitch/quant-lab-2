"""Run from research/asps/source with dev data present: reproduces A0 intents with the gate kept."""
import os
from pathlib import Path

import pytest

ASPS = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(not (ASPS / "dev").exists() or os.environ.get("REV2_DATA") != "1", reason="needs dev data (REV2_DATA=1)")
def test_gate_kept_reproduces_a0_and_c1_is_superset():
    import b1v2 as B
    import rev2
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    ia, pre = B.intents_a(R, R3, P)
    keep, ev = rev2.intents(R, R3, P, True)
    assert rev2.key(keep) == rev2.key(ia) and len(ev) == len(pre)
    c1, _ = rev2.intents(R, R3, P, False)
    assert set(rev2.key(ia)) <= set(rev2.key(c1))
    extra = [r for r in c1 if r["ema_st15_cons"]]
    assert extra and all(not r["ema_warm"] and r["ema_mom"] and r["ema_disp"] for r in extra)
