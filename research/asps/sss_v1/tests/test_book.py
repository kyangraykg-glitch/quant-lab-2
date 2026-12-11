"""Book-level behavior: M0/M1/M2 on identical fills, IOC cancellation and reassessment, duplicate
entitlements, capacity, missing minute / missing bar / early close."""
import numpy as np
import pandas as pd
import pytest

from sss import book as B, perception as P, synthetic as SY
from helpers import BO, HOLD, VAR, build, c, cfg, run

MIN = 60 * 10**9
M2A = [c(100.05, 100.30, 100.03, 100.28), c(100.42, 100.55, 100.40, 100.52), c(100.52, 100.62, 100.40, 100.45),
       c(100.45, 100.48, 100.36, 100.38), c(100.38, 100.70, 100.37, 100.68), c(100.68, 100.93, 100.66, 100.80),
       c(100.80, 100.82, 100.60, 100.62), c(100.62, 100.64, 100.30, 100.33)]
SIDE = [c(100.40, 100.42, 100.31, 100.33)] + [c(100.33, 100.35, 100.30, 100.32)] * 6 + \
       [c(100.32, 100.33, 100.29, 100.30), c(100.30, 100.31, 100.20, 100.22)]
M2B = [c(100.05, 100.30, 100.03, 100.28), c(100.40, 100.50, 100.40, 100.45), c(100.45, 100.46, 100.30, 100.35),
       c(100.35, 100.37, 100.28, 100.33), c(100.33, 100.36, 100.32, 100.35), c(100.35, 100.49, 100.34, 100.40)] + SIDE
M2B_RESET = M2B[:6] + [c(100.40, 100.56, 100.39, 100.53)] + SIDE
SP140 = ((84, 100.9), (140, 100.45))


def trades_for(r, j):
    return {t["management"]: t for t in r["trades"] if t["decision_j"] == j}


@pytest.mark.parametrize("mirror", [False, True])
def test_m2a_destination_rejection_then_support_break(mirror):
    M, r, k0 = run(BO + M2A, mirror=mirror)
    T = trades_for(r, k0 + 6)
    assert set(T) == {"M0", "M1", "M2"}
    assert len({(t["fill_ns"], t["fill_norm"]) for t in T.values()}) == 1      # identical fills
    assert T["M2"]["exit_reason"] == "M2A_destination_rejection_then_support_break"
    assert T["M0"]["exit_reason"] == "deadline" and T["M1"]["exit_reason"] == "deadline"
    # touched the exact near edge (100.93) without the $0.01 trade-through: no target execution
    assert T["M0"]["plan_target"] == pytest.approx(100.93 if not mirror else 100.93 - 200.0)


@pytest.mark.parametrize("mirror", [False, True])
def test_m2b_stalled_advancement_and_recovery_reset(mirror):
    M, r, k0 = run(BO + M2B, mirror=mirror, spikes=SP140)
    T = trades_for(r, k0 + 6)
    assert T["M2"]["exit_reason"] == "M2B_stalled_advancement_support_break"
    assert T["M0"]["exit_reason"] == "deadline"
    M, r, k0 = run(BO + M2B_RESET, mirror=mirror, spikes=SP140)
    T = trades_for(r, k0 + 6)
    assert T["M2"]["exit_reason"] == "deadline"      # recovery close beyond the first attempt cleared the warning


def _edit_minute(m, t_ns, **px):
    m = m.copy()
    k = m.index.asi8 == t_ns
    assert k.sum() == 1
    for col, v in px.items():
        m.loc[k, col] = v
    hi = m.loc[k, ["open", "high", "close"]].max(axis=1)
    lo = m.loc[k, ["open", "low", "close"]].min(axis=1)
    m.loc[k, "high"], m.loc[k, "low"] = hi, lo
    return m


def test_ioc_cancel_then_no_repeat_of_identical_plan():
    M0, m, s, k0 = build(BO + HOLD)
    j = k0 + 6
    due = int(M0.tf["15m"].end[j]) + MIN
    m2 = _edit_minute(m, due, open=100.60)            # arrival open + slippage above the cap 100.13
    M = P.build("SYN", m2, s, cfg)
    r = B.run({"SYN": M}, cfg, VAR, "setup")
    o = [x for x in r["orders"] if x["d"] == 1 and x["j"] == j and "Z617" in x["lineage"]]
    assert o and o[0]["state"] == "cancelled_opening_price_outside_limit"
    lin = o[0]["lineage"]
    later = [x for x in r["orders"] if x["lineage"] == lin and x["j"] > j]
    fps = [x["fingerprint"] for x in later]
    assert o[0]["fingerprint"] not in fps            # no repeated order for the identical plan fingerprint
    dec = [x for x in r["decisions"] if x["lineage"] == lin and x["j"] > j and x["action"] == "enter"]
    assert all(x.get("event") != "initial_crossing" for x in dec)


def test_missing_arrival_minute_cancels():
    M0, m, s, k0 = build(BO + HOLD)
    j = k0 + 6
    due = int(M0.tf["15m"].end[j]) + MIN
    m2 = m[m.index.asi8 != due]
    M = P.build("SYN", m2, s, cfg)
    r = B.run({"SYN": M}, cfg, VAR, "setup")
    o = [x for x in r["orders"] if x["d"] == 1 and x["j"] == j and "Z617" in x["lineage"]]
    assert o and o[0]["state"] == "cancelled_arrival_minute_missing"


@pytest.mark.parametrize("drop", [15, 10])
def test_missing_or_low_coverage_bar_blocks_active_lineage_decisions(drop):
    """15 missing minutes: the inherited aggregation emits no bar; the next bar carries gap_before and blocks.
    10 missing minutes: the bar exists with low coverage and blocks, and so does the next (no crossing over an
    invalid observation)."""
    M0, m, s, k0 = build(BO + HOLD)
    j = k0 + 8
    a = int(M0.tf["15m"].start[j])
    m2 = m[(m.index.asi8 < a) | (m.index.asi8 >= a + drop * MIN)]
    M = P.build("SYN", m2, s, cfg)
    b = M.tf["15m"]
    jj = int(np.searchsorted(b.start, a))           # first bar at or after the damaged slot
    assert (drop == 15 and b.gap_before[jj] and b.start[jj] != a) or (drop == 10 and not b.valid[jj])
    Es, sh = B.engines_for(M, cfg, VAR)
    out = B.step_to(Es[1], jj + 1)
    blk = [(x, d.action, d.branch) for x, (d, _) in out if x in ((jj,) if drop == 15 else (jj, jj + 1))]
    assert blk and all(a_ == "block" and br == "1_required_data" for _, a_, br in blk)
    assert not M.ema["15m"]["known"][jj]


def test_early_close_session_flat_and_window():
    s = SY.session_table("2014-11-20", 12)
    early = s[(s["close"] - s["open"]) < pd.Timedelta(hours=6)]
    assert len(early) == 1 and str(early.index[0].date()) == "2014-11-28"
    m, ss, k0 = SY.scenario([], warm_sessions=8, start="2014-11-18")
    M = P.build("SYN", m, ss, cfg)
    si = list(ss.index).index(early.index[0])
    b = M.tf["15m"]
    nb = int((b.session == si).sum())
    assert nb == 14                                        # 09:30-13:00 ET
    close_ns = int(M.m1["sess_close"][si])
    assert int(M.m1["flat_ns"][si]) == close_ns - 5 * MIN  # intraday flat 12:55 ET
    Es, sh = B.engines_for(M, cfg, VAR)
    E = Es[1]
    # no decision can be in-window once its arrival is at or after the actual liquidation time
    for j in np.flatnonzero(b.session == si):
        t = int(b.end[j])
        if t + MIN >= int(M.m1["flat_ns"][si]):
            assert not (E.win[0] <= E.tod[j] <= E.win[1] and t + MIN < int(M.m1["flat_ns"][si]))


def test_capacity_one_per_instrument_two_total():
    Ms = {}
    for k in ("A", "B", "C"):
        Mk, m, s, k0 = build(BO + HOLD)
        Mk.instrument = k
        Ms[k] = Mk
    r = B.run(Ms, cfg, VAR, "portfolio", management="M0")
    j = k0 + 6
    st = sorted((o["instrument"], o["state"]) for o in r["orders"] if o["j"] == j and o["d"] == 1)
    filled = [i for i, s in st if s == "filled"]
    assert len(filled) == 2
    assert any(s == "capacity_blocked" for _, s in st)
    per_inst = {}
    for o in r["orders"]:
        if o["t"] == int(Ms["A"].tf["15m"].end[j]) and o["state"] == "filled":
            per_inst[o["instrument"]] = per_inst.get(o["instrument"], 0) + 1
    assert all(v == 1 for v in per_inst.values())


def test_setup_book_identical_fills_across_managements():
    M, r, k0 = run(BO + HOLD)
    by = {}
    for t in r["trades"]:
        by.setdefault((t["lineage"], t["decision_j"]), set()).add((t["fill_ns"], round(t["fill_norm"], 6)))
    assert by and all(len(v) == 1 for v in by.values())


def test_consumed_breakout_impulse_gives_no_second_entitlement():
    """D6 (spec: new lineage only after failure or a new impulse). Kept in the correction pass; the opposite
    reading is review item (f), toggle proposal_continuation_after_fill_same_impulse (see CORRECTIONS.md)."""
    from sss.scenarios import BO, STAIRS, path
    M, r, k0 = run(BO + path(STAIRS))
    fills = [o for o in r["orders"] if o["state"] == "filled" and o["d"] == 1 and o["j"] >= k0]
    assert [o["j"] for o in fills] == [k0 + 6]
    assert any(e["kind"] == "continuation_alias_consumed_lineage" for e in r["events"])
