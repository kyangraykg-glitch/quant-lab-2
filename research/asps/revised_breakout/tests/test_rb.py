"""Synthetic acceptance tests for the revised breakout (SPEC.md section 6 / authorization section 6).
Each test names the rule it checks (R-ids from SPEC.md / TRACEABILITY.md). No market data is read."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import rb
import synthetic as S
from synthetic import CN, MIN

ROOT = Path(__file__).resolve().parents[1]


def opp(X):
    o = [o for o in rb.recognize(X, "SYN") if o["status"] == "active"]
    return o


def book(X, h="intraday", mode="structural"):
    return rb.setup_book(X, rb.recognize(X, "SYN"), h, CN, mode)


def with_thesis(X, prot=97.0, frm=0):
    X["st1h"][frm:] = 1
    X["prot"][frm:] = prot
    X["prot_id"][frm:] = 7
    return X


# ============================================================ recognition and crossing (R-REC)
def test_R_REC1_basic_breakout_and_plan():
    X = S.breakout_world()
    o = opp(X)
    assert len(o) == 1 and o[0]["k"] == 10 and o[0]["edge"] == 100.0 and o[0]["T"] == 100.6
    rows, tr = book(X)
    t = tr[0]
    assert t["q"] == 11 and t["plan_stop_rule"] == "latest_intact" and t["plan_stop_point"] == 98.0
    assert t["stop"] == pytest.approx(97.95) and t["plan_anchor"] == pytest.approx(100.92)
    assert t["target"] == pytest.approx(100.92 + (100.92 - 97.95))


def test_R_REC2_buffered_crossing_equality():
    # edge 0, A = 2: buffer 0.3. C[k] - edge == 0.3 recognises; C[k-1] - edge == 0.3 is not a cross.
    C = np.full(40, -1.0)
    C[10] = 0.3
    X = S.world(C, A=2.0)
    S.set_zone(X, -0.5, 0.0)
    assert [o["k"] for o in rb.recognize(X)] == [10]
    C2 = C.copy()
    C2[9] = 0.3
    C2[10] = 0.5
    X2 = S.world(C2, A=2.0)
    S.set_zone(X2, -0.5, 0.0)
    assert [o["k"] for o in rb.recognize(X2)] == [9]


def test_R_REC3_zones_known_before_break_candle_only():
    X = S.breakout_world()
    X["zones"] = [np.zeros((0, 4)) for _ in X["zones"]]
    S.set_zone(X, 99.5, 100.0, frm=10)                       # appears only at the breakout bar
    assert rb.recognize(X) == []


def test_R_REC4_insignificant_zone_not_recognised():
    X = S.breakout_world()
    X["zones"] = [np.zeros((0, 4)) for _ in X["zones"]]
    S.set_zone(X, 99.5, 100.0, strength=1)
    assert rb.recognize(X) == []


def test_R_TL_prior_bar_trendline():
    """OD-3: the line known at k-1 projected to k defines the break; a swing confirmed by the breakout
    candle (which would move the line to 101.0 at k) cannot redefine it."""
    X = S.breakout_world()
    X["zones"] = [np.zeros((0, 4)) for _ in X["zones"]]
    X["tl_self"][:] = 100.0
    X["tl_proj"][:] = 100.0
    X["tl_self"][10] = 101.0
    o = [z for z in rb.recognize(X) if z["k"] == 10]
    assert len(o) == 1 and o[0]["kind"] == "trendline" and o[0]["edge"] == 100.0
    X["tl_proj"][10] = 101.0                                  # had the new line been used: no break at k=10
    assert [z for z in rb.recognize(X) if z["k"] == 10] == []


def test_R_TL_adapter_snapshot_at_k_minus_1():
    from adapter import trendline_prior
    R = {"areas": {"trendline": {"min_spacing_1h_bars": 3, "max_projection_1h_bars": 35,
                                 "min_distance_from_swing_atr": 0.25}}}
    t15 = np.arange(1, 41) * 15 * MIN
    end1 = np.arange(1, 11) * 60 * MIN
    A = np.ones(40)
    # highs at 1h bars 0 and 4 (falling); a third high confirmed exactly at t15[30] at 1h bar 6
    maj = pd.DataFrame({"type": [1, -1, 1, -1, 1], "price": [110.0, 100.0, 108.0, 101.0, 107.9],
                        "ext_idx": [0, 2, 4, 5, 6], "c": [t15[2], t15[10], t15[18], t15[22], t15[30]]})
    selfv, proj = trendline_prior(R, maj, t15, A, end1)[1]
    assert np.isfinite(proj[30]) and np.isfinite(selfv[29])
    assert proj[30] != selfv[30]                              # the k-confirmed swing changed the line
    k1 = np.searchsorted(end1, t15, "left")
    assert proj[30] == pytest.approx(108.0 + (108.0 - 110.0) / 4 * (k1[30] - 4))


def test_R_DUP_active_suppressed_and_expired_still_suppressed_within_26():
    """Rev. 2: a lineage suppresses only while genuinely active at the recognition bar."""
    X = S.breakout_world(C={11: 99.95, 12: 100.5}, O={11: 100.5, 12: 100.3}, H={11: 100.55, 12: 100.6},
                         L={11: 99.9, 12: 100.28})
    allo = rb.recognize(X)
    assert [o["status"] for o in allo] == ["active", "duplicate"]
    assert allo[1]["duplicate_of"] == allo[0]["id"] and allo[1]["k"] == 12


def test_R_DUP_rebreak_after_invalidation_new_lineage():
    """OD-10: an invalidated, unfilled opportunity does not suppress a genuinely new breakout."""
    C = {11: 100.3, 12: 99.7, 13: 99.9, 14: 100.5}
    X = S.breakout_world(C=C, O={11: 100.4, 12: 100.2, 13: 99.7, 14: 99.9}, H={11: 100.5, 14: 100.6},
                         L={11: 100.3, 12: 99.6, 13: 99.6, 14: 99.85})
    allo = rb.recognize(X)
    assert [o["status"] for o in allo] == ["active", "active"]
    assert allo[0]["end"] == "invalidated" and allo[0]["invalidated_at"] == 12
    assert allo[1]["predecessor"] == allo[0]["id"] and allo[1]["predecessor_end"] == "invalidated"
    assert allo[1]["k"] == 14 and allo[1]["id"] != allo[0]["id"]


def test_R_DUP_rebreak_needs_full_buffered_cross():
    X = S.breakout_world(after=99.9, C={11: 100.3, 12: 99.7, 13: 99.9, 14: 100.1},
                         O={11: 100.4, 12: 100.2, 13: 99.7, 14: 99.9}, H={11: 100.5, 14: 100.2},
                         L={11: 100.3, 12: 99.6, 13: 99.6, 14: 99.85})
    assert len(rb.recognize(X)) == 1


def test_R_DUP_rebreak_after_fill_suppressed_one_fill_per_lineage():
    """Superseded by rev. 3 section 5: the re-break is not blocked by lineage history; it waits only while the
    filled lineage's position is open (equivalent_position_open), decided per bar."""
    X = S.breakout_world(C={13: 99.7, 14: 99.9, 15: 100.5, 16: 100.9},
                         O={13: 100.4, 14: 99.7, 15: 99.9, 16: 100.5},
                         H={13: 100.45, 14: 99.95, 15: 100.7, 16: 101.0},
                         L={13: 99.6, 14: 99.6, 15: 99.85, 16: 100.45})
    allo = rb.recognize(X)
    assert allo[1]["predecessor"] == allo[0]["id"]
    rows, tr = rb.setup_book(X, allo, "intraday", CN)
    assert tr[0]["lineage"] == allo[0]["id"]
    blk = [r for r in rows if r["lineage"] == allo[1]["id"] and r["category"] == "position_block"]
    assert blk and all(r["state"] == "equivalent_position_open" and r["blocking_lineage"] == allo[0]["id"] for r in blk)
    assert not any(r["state"] == "predecessor_filled" for r in rows)
    _check_blocks(rows, tr)


def test_R_VETO_combined_opposing_restriction():
    X = S.breakout_world()
    X["st1h"][10], X["al1h"][10] = -1, -1
    assert rb.recognize(X)[0]["status"] == "vetoed"
    X["al1h"][10] = 0
    assert rb.recognize(X)[0]["status"] == "active"
    X["st1h"][10], X["al1h"][10] = 0, -1
    assert rb.recognize(X)[0]["status"] == "active"


# ============================================================ confirmation (R-CONF)
def test_R_CONF_strict_beyond_breakout_extreme():
    X = S.breakout_world(C={11: 100.6, 12: 100.7}, H={11: 100.65, 12: 100.8}, O={11: 100.5, 12: 100.55, 13: 100.6},
                         L={11: 100.45, 12: 100.5})
    rows, tr = book(X)
    assert rows[0]["q"] == 11 and rows[0]["state"] == "not_confirmed"     # C == H[k] is not beyond
    assert tr[0]["q"] == 12


def test_R_CONF_window_16_and_developing():
    X = S.breakout_world(after=100.5, C={11: 100.5})          # never closes beyond 100.6 until bar 27
    X["C"][27], X["H"][27] = 101.0, 101.05
    X2 = S.breakout_world(after=100.5, C={11: 100.5})
    X2["C"][26], X2["H"][26] = 101.0, 101.05
    assert book(X)[1] == []                                    # q = k + 17: expired
    assert book(X2)[1][0]["q"] == 26                           # q = k + 16: inside the window
    rows = book(X)[0]
    assert all(r["state"] == "not_confirmed" for r in rows if r["category"] != "lifecycle_end")
    assert rows[-1]["state"] == "expiration"


def test_R_CONF_invalidation_ends_opportunity():
    X = S.breakout_world(C={11: 100.3, 12: 99.8, 13: 101.0}, O={11: 100.4, 12: 100.2, 13: 99.9},
                         H={11: 100.5, 13: 101.1}, L={11: 100.3, 12: 99.75, 13: 99.85})
    o = rb.recognize(X)[0]
    assert o["end"] == "invalidated" and o["b_last"] == 11
    assert book(X)[1] == []


def test_R_CONF_retest_transition_and_observation():
    """Rev. 3 section 6: bar 12 retests (low within 0.25 ATR of the edge) and closes beyond the breakout extreme:
    the completed retest ends B before any decision on bar 12 (b_last = 11); bar 12 is a C observation only."""
    X = S.breakout_world(C={11: 100.4, 12: 100.8}, O={11: 100.5, 12: 100.3, 13: 100.7}, H={11: 100.55, 12: 100.9},
                         L={11: 100.35, 12: 100.1})
    o = rb.recognize(X)[0]
    assert o["end"] == "retest_transition" and o["first_retest"] == 12 and o["b_last"] == 11
    assert list(rb.decision_bars(X, o)) == [11]
    ob = o["retest_obs"][0]
    assert ob["bar"] == 12 and ob["closes_beyond_T"] is True and ob["close"] == 100.8
    rows, tr = book(X)
    assert tr == [] and not any(r.get("q") == 12 and r["category"] not in ("lifecycle_end",) for r in rows)
    X2 = S.breakout_world(C={11: 100.4, 12: 100.5, 13: 101.0}, O={11: 100.5, 12: 100.3, 13: 100.5},
                          H={11: 100.55, 12: 100.55, 13: 101.1}, L={11: 100.35, 12: 100.1, 13: 100.45})
    assert book(X2)[1] == []                                   # B ended at the retest; C is not executed


def test_R_CONF_B1_safeguards():
    X = S.breakout_world(O={10: 100.3})                        # body (100.5-100.3)/1.5 < 0.3
    assert book(X)[0][0]["state"] == "break_candle_safeguard"
    X = S.breakout_world(L={11: 100.45}, H={11: 101.4})        # close location (100.9-100.45)/0.95 <= 0.5
    assert book(X)[0][0]["state"] == "confirm_candle_safeguard"
    X = S.breakout_world(O={10: 100.5}, H={10: 100.5}, L={10: 100.5})   # zero range: fails
    assert rb.recognize(X)[0]["break_safeguard"] is False


def test_R_CLOCK_decision_window_and_last_bar():
    X = S.breakout_world()
    X["et_min"][11] = 15 * 60 + 45
    assert book(X)[0][0]["state"] == "outside_decision_window"
    X = S.breakout_world()
    X["last15"][11] = True
    assert book(X)[0][0]["state"] == "outside_decision_window"


def test_R_MASK_reserved_sessions_never_traded():
    """Masked bars: never recognition, never a decision, and the lifecycle ends at the first masked bar
    without reading its prices (masked_boundary)."""
    X = S.breakout_world()
    X["mask"][10] = False                                      # masked breakout candle: nothing recognised
    assert rb.recognize(X) == [] and book(X) == ([], [])
    X = S.breakout_world()
    X["mask"][9] = False                                       # masked prior bar: no crossing can be read
    assert rb.recognize(X) == []
    X = S.breakout_world()
    X["mask"][11] = False
    o = rb.recognize(X)[0]
    assert o["end"] == "masked_boundary" and o["end_j"] == 11 and o["b_last"] == 10
    rows, tr = book(X)
    assert tr == [] and [r["state"] for r in rows] == ["masked_boundary"]
    Y = S.breakout_world()
    Y["mask"][11] = False
    Y["C"][11], Y["L"][11] = 50.0, 49.0                        # masked prices cannot alter the lifecycle
    assert rb.recognize(Y)[0]["end"] == "masked_boundary" and book(Y) == book(X)


def test_R_BOOK_no_horizon_is_not_a_trade():
    X = S.breakout_world()
    X["m"]["flat"] = np.full_like(X["m"]["flat"], len(X["m"]["t"]))   # no observable liquidation minute
    rows, tr = book(X)
    assert tr == [] and rows[0]["state"] == "no_horizon"


def test_R_GRADE_independent():
    a = book(S.breakout_world())
    X = S.breakout_world()
    for tf in ("1h", "4h"):
        X["ema"][tf]["broad"][:] = -1
        X["ema"][tf]["cross"][:] = -1
    X["st4h"][:] = 1
    X["zones"] = [np.zeros((0, 4)) for _ in X["zones"]]
    S.set_zone(X, 99.5, 100.0, strength=5)
    b = book(X)
    diag = lambda k: k in ("diag6_points", "apv1_grade", "level_strength") or k.startswith(("ema", "plan_apv1",
                                                                                            "plan_obstacle_"))
    strip = lambda rows: [{k: v for k, v in r.items() if not diag(k)} for r in rows]
    assert strip(a[0]) == strip(b[0])
    keys = ("fill", "fill_ns", "stop", "target", "plan_cap", "exit", "why")
    assert [[t[k] for k in keys] for t in a[1]] == [[t[k] for k in keys] for t in b[1]]
    assert a[1][0]["diag6_points"] != b[1][0]["diag6_points"]
    assert a[1][0]["plan_apv1_score"] != b[1][0]["plan_apv1_score"]


# ============================================================ stop (R-STOP)
def test_R_STOP_latest_intact_wick_is_not_failure():
    X = S.breakout_world(L={9: 97.97})                         # wick below 98.0, above the buffered 97.95, close above
    st = rb.select_stop(X, 10, 11)
    assert st["rule"] == "latest_intact" and st["px"] == 98.0


def test_R_STOP_close_through_breaks_swing_older_leg_origin_used():
    # older swing 97.5 at bar 2 is the leg origin; latest swing 98.0 at bar 6 broken by a close at bar 9
    X = S.breakout_world(L={2: 97.5, 9: 97.9}, C={9: 97.98})
    st = rb.select_stop(X, 10, 11)
    assert st["rule"] == "older_leg_origin" and st["px"] == 97.5


def test_R_STOP_pre_entry_buffer_breach_rejects():
    X = S.breakout_world(L={9: 97.95})                         # low reaches the buffered stop 98.0-0.05
    assert rb.select_stop(X, 10, 11) is None
    rows, tr = book(X)
    assert rows[0]["state"] == "stop_unassessable" and tr == []


def test_R_STOP_older_swing_must_be_leg_origin():
    # older swing 98.2 (bar 2) is intact but not the leg origin: bar 4 printed 98.17 (not a breach of 98.15)
    X = S.breakout_world(L={2: 98.2, 4: 98.17, 6: 98.5, 9: 98.3}, C={9: 98.4})
    X["sup"] = (np.array([2, 6]), np.array([4, 8]), np.array([98.2, 98.5]))
    assert rb.select_stop(X, 10, 11) is None
    X["L"][4] = 98.7                                           # now the leg origin: selected
    st = rb.select_stop(X, 10, 11)
    assert st["rule"] == "older_leg_origin" and st["px"] == 98.2


def test_R_STOP_no_breakout_candle_fallback_and_window():
    X = S.breakout_world(L={6: 98.7})                          # no fractal low at all
    X["sup"] = (np.array([], int), np.array([], int), np.array([]))
    assert rb.select_stop(X, 10, 11) is None
    X = S.breakout_world()
    X["sup"] = (np.array([-17]), np.array([2]), np.array([98.0]))   # extreme 27 bars before the break
    assert rb.select_stop(X, 10, 11) is None


def test_R_STOP_only_swings_confirmed_by_k():
    X = S.breakout_world()
    X["sup"] = (np.array([9]), np.array([11]), np.array([98.9]))   # confirmed after the break
    assert rb.select_stop(X, 10, 11) is None


def test_R_STOP_deterministic_selection_order():
    X = S.breakout_world()
    X["sup"] = (np.array([3, 6]), np.array([5, 8]), np.array([98.0, 98.0]))
    a = rb.select_stop(X, 10, 11)
    b = rb.select_stop(copy.deepcopy(X), 10, 11)
    assert a == b and a["ext"] == 6


# ============================================================ plan (R-PLAN, OD-8, OD-9, OD-12)
def test_R_PLAN_obstacle_inside_1R_rejects_equality_passes():
    X = S.breakout_world()
    S.set_zone(X, 102.0, 102.5, strength=2)
    assert book(X)[0][0]["state"] == "significant_obstacle_inside_1R"
    X = S.breakout_world()
    T = rb.plan(X, 11, 97.95, "intraday")["target"]
    S.set_zone(X, T, T + 0.5, strength=2)
    assert book(X)[1][0]["q"] == 11


def test_R_PLAN_ordinary_fractals_and_weak_zones_do_not_block():
    X = S.breakout_world()
    S.set_zone(X, 102.0, 102.5, strength=1)                    # not significant
    X["fav"] = (np.array([9]), np.array([11]), np.array([101.5]))   # an ordinary 15m fractal high ahead
    assert book(X)[1][0]["q"] == 11


def test_R_PLAN_open_space_permitted_destination_not_target():
    X = S.breakout_world()
    p = rb.plan(X, 11, 97.95, "intraday")
    assert p["destination"] is None and p["target"] == pytest.approx(p["anchor"] + p["rho"])
    S.set_zone(X, 110.0, 111.0)
    p = rb.plan(X, 11, 97.95, "swing")
    assert p["destination"] == 110.0 and p["target"] == pytest.approx(p["anchor"] + p["rho"])


def test_R_PLAN_horizon_sources_and_4h_obstacle():
    X = S.breakout_world()
    S.set_zone(X, 104.5, 106.5, strength=2, bits=2)            # 4H-only: not an intraday destination
    a, b = rb.plan(X, 11, 97.95, "intraday"), rb.plan(X, 11, 97.95, "swing")
    assert a["destination"] is None and b["destination"] == 104.5
    assert a["cap_binding"] == "entry_allowance" and b["cap_binding"] == "destination" and a["cap"] > b["cap"]
    S.set_zone(X, 103.0, 103.2, strength=2, bits=2)            # but a 4H-only zone inside 1R is an obstacle
    assert rb.plan(X, 11, 97.95, "intraday")["obstacle_ok"] is False


def test_R_PLAN_economics_boundary():
    X = S.breakout_world()
    close = X["C"][11]
    ok = rb.plan(X, 11, close + 0.02 - 0.80, "intraday")
    bad = rb.plan(X, 11, close + 0.02 - 0.79, "intraday")
    assert ok["economics_ok"] and not bad["economics_ok"]


# ============================================================ books and portfolio (R-BOOK, R-PF)
def test_R_BOOK_missing_protected_structure_intraday_only():
    X = S.breakout_world()
    assert book(X, "intraday")[1] and not book(X, "swing")[1]
    assert book(X, "swing")[0][0]["state"] == "swing_thesis_absent"
    X = with_thesis(S.breakout_world())
    assert book(X, "intraday")[1] and book(X, "swing")[1]


def test_R_BOOK_swing_thesis_requires_structure_and_protected_level():
    X = with_thesis(S.breakout_world())
    X["st1h"][:] = 0
    assert book(X, "swing")[1] == []
    X = with_thesis(S.breakout_world(), prot=101.0)            # protected level not below the close
    assert book(X, "swing")[1] == []


def test_R_BOOK_independent_books_same_plan():
    X = with_thesis(S.breakout_world())
    a, b = book(X, "intraday")[1][0], book(X, "swing")[1][0]
    assert (a["stop"], a["target"], a["fill"]) == (b["stop"], b["target"], b["fill"])
    assert a["quantity_recorded"] == 1 and b["quantity_recorded"] == 2
    assert a["risk_weight_R"] == b["risk_weight_R"] == 1.0          # 2 swing contracts are not 2R
    assert b["deadline_ns"] > a["deadline_ns"]


def _pf(worlds):
    ctxs = {(X["sym"], X["d"]): X for X in worlds}
    return rb.portfolio(ctxs, {k: rb.recognize(X, X["sym"]) for k, X in ctxs.items()}, CN)


def test_R_PF_priority_intraday_before_final_2h_swing_inside():
    X = with_thesis(S.breakout_world())
    rows, tr = _pf([X])
    assert len(tr) == 1 and tr[0]["horizon"] == "intraday"
    X = with_thesis(S.breakout_world())
    X["close_ns"][:] = X["t15"][11] + 60 * MIN                 # decision inside the final 2h
    rows, tr = _pf([X])
    assert tr[0]["horizon"] == "swing"
    X = S.breakout_world()
    X["close_ns"][:] = X["t15"][11] + 60 * MIN                 # final 2h but no swing thesis: intraday
    assert _pf([X])[1][0]["horizon"] == "intraday"


def test_R_PF_capacity_and_one_fill_per_lineage():
    ws = [with_thesis(S.breakout_world(sym=s)) for s in ("A", "B", "C")]
    rows, tr = _pf(ws)
    first = [t for t in tr if t["q"] == 11]
    assert sorted(t["sym"] for t in first) == ["A", "B"]
    c = [r for r in rows if r["sym"] == "C" and r["q"] == 11][0]
    assert c["state"] == "capacity_blocked" and c["open_positions"] == ["A", "B"] and c["instrument_open"] is False
    late = [t for t in tr if t["sym"] == "C"]                   # C may fill only once capacity frees
    assert late and all(t["fill_ns"] > max(f["exit_ns"] for f in first) for t in late)
    assert len({t["lineage"] for t in tr}) == len(tr)
    assert all(r["state"] == "lineage_already_filled" for r in rows if r["sym"] == "A" and r["q"] > 11)


def test_R_PF_submission_duplicate_15_minutes():
    X = S.breakout_world()
    X["tl_self"][:] = 99.6                                     # a second, distinct level broken by the same candle
    X["tl_proj"][:] = 99.6
    o = [z for z in rb.recognize(X, "SYN") if z["status"] == "active"]
    assert len(o) == 2
    rows, tr = _pf([X])
    q11 = [r for r in rows if r["q"] == 11]
    assert sorted(r["state"] for r in q11) == ["filled", "submission_duplicate"]
    assert len({t["lineage"] for t in tr}) == len(tr) and all(t["fill_ns"] >= tr[0]["exit_ns"] for t in tr[1:])


def test_R_PF_cancel_above_cap_and_rearm():
    """Rev. 2: a cancellation does not consume the lineage; the next completed bar re-qualifies."""
    X = S.breakout_world()
    X["m"]["open"][_arrival(X, 11)] = 101.7                    # 101.72 > cap 101.6425
    for rows, tr in (_pf([X]), book(X)):
        assert rows[0]["state"] == "cancelled_above_cap" and rows[0]["attempt"] == 1
        assert tr[0]["q"] == 12 and tr[0]["attempt"] == 2
        r2 = [r for r in rows if r["q"] == 12][0]
        assert r2["previous_cancellation"] == "cancelled_above_cap" and r2["change_close"] == 0.0
        assert r2["change_stop"] == 0.0 and r2["change_target"] == 0.0


# ============================================================ exits (R-EXIT, OD-1, OD-13, OD-14)
def test_R_EXIT_deadline_label_intraday():
    t = book(S.breakout_world())[1][0]
    assert t["why"] == "deadline" and t["exit_cause"] == "deadline" and t["scheduled_signal"] is None
    assert t["deadline_ns"] == S.OPEN0 + 385 * MIN


def test_R_EXIT_protected_1h_invalidation_completed_candle():
    X = with_thesis(S.breakout_world(), prot=100.5)
    X["C"][16] = 100.4; X["L"][16] = 100.3                      # 15m close below inside the 1H candle (bars 16-19)
    X["h1_C"][:] = 100.9
    t = book(X, "swing")[1][0]
    assert t["why"] != "protected_1h_invalidation"              # a 15m close alone does not exit
    j = int(np.flatnonzero(X["h1_end"] == X["t15"][19])[0])
    X["h1_C"][j] = 100.45
    t = book(X, "swing")[1][0]
    assert t["why"] == "protected_1h_invalidation"
    assert t["exit_ns"] == X["t15"][19] + MIN


def test_R_EXIT_reference_persists_after_15m_choch():
    """OD-1: the 15m CHoCH clears the adapter's prot mid-candle; the reference applicable before the
    invalidating 1H candle still governs."""
    X = with_thesis(S.breakout_world(), prot=100.5)
    X["prot"][17:] = np.nan
    X["prot_id"][17:] = -1
    j = int(np.flatnonzero(X["h1_end"] == X["t15"][19])[0])
    X["h1_C"][:] = 100.9
    X["h1_C"][j] = 100.45
    assert book(X, "swing")[1][0]["why"] == "protected_1h_invalidation"


def test_R_EXIT_reference_equality_does_not_exit():
    X = with_thesis(S.breakout_world(), prot=100.5)
    X["h1_C"][:] = 100.5
    assert book(X, "swing")[1][0]["why"] == "deadline"


def test_R_EXIT_protected_applies_to_intraday_when_reference_exists():
    X = with_thesis(S.breakout_world(), prot=100.5)
    j = int(np.flatnonzero(X["h1_end"] == X["t15"][15])[0])
    X["h1_C"][:] = 100.9
    X["h1_C"][j] = 100.45
    assert book(X, "intraday")[1][0]["why"] == "protected_1h_invalidation"


def test_R_EXIT_stop_first_and_target_gap():
    X = S.breakout_world()
    m = X["m"]
    e = np.searchsorted(m["t"], X["t15"][11] + MIN)
    m["low"][e + 30] = 97.0
    m["high"][e + 30] = 110.0                                   # same minute: stop first
    t = book(X)[1][0]
    assert t["why"] == "stop" and t["exit"] == pytest.approx(97.95 - 0.02)
    X = S.breakout_world()
    m = X["m"]
    m["open"][e + 30] = 105.0
    t = book(X)[1][0]
    assert t["why"] == "target_gap_capped" and t["exit"] == pytest.approx(t["target"])
    X = S.breakout_world()
    m = X["m"]
    m["open"][e + 30] = 97.0
    t = book(X)[1][0]
    assert t["why"] == "stop_gap" and t["exit"] == pytest.approx(97.0 - 0.02)


def test_R_EXIT_immediate_stop_on_entry_minute_and_target_needs_trade_through():
    X = S.breakout_world()
    m = X["m"]
    e = _arrival(X, 11)
    m["low"][e] = 97.9
    assert book(X)[1][0]["why"] == "stop"
    X = S.breakout_world()
    m = X["m"]
    T = rb.plan(X, 11, 97.95, "intraday")["target"]
    m["high"][e + 3] = T + 0.005
    assert book(X)[1][0]["why"] == "deadline"
    m["high"][e + 3] = T + 0.01
    assert book(X)[1][0]["why"] == "target"


def test_R_EXIT_swing_three_sessions_with_early_close():
    X = with_thesis(S.breakout_world(early_close={2: 210}))
    t = book(X, "swing")[1][0]
    assert t["why"] == "deadline" and t["deadline_ns"] == S.OPEN0 + 2 * S.DAY + 205 * MIN


def test_R_EXIT_deterioration_is_diagnostic_only():
    X = S.breakout_world()
    MT = X["MT"]["15m"]
    MT["fav"], MT["sup"] = np.array([14]), np.array([12])
    MT["H"], MT["C"], MT["L"] = X["H"].copy(), X["C"].copy(), X["L"].copy()
    MT["H"][14], MT["H"][17], MT["C"][17], MT["C"][18], MT["L"][12] = 101.5, 101.6, 101.2, 100.7, 100.75
    tr = book(with_thesis(X), "swing")[1][0]
    kinds = [ev["kind"] for ev in tr["deterioration_events"]]
    assert "failed_expansion_warning" in kinds and "supporting_break" in kinds
    assert tr["why"] == "deadline"
    assert all(ev["ts"] <= tr["exit_ns"] for ev in tr["deterioration_events"])


def test_R_EXIT_no_post_exit_excursion():
    X = S.breakout_world()
    m = X["m"]
    e = _arrival(X, 11)
    m["low"][e + 30] = 97.0
    a = book(X)[1][0]
    m["high"][e + 31:] = 200.0
    m["low"][e + 31:] = 1.0
    b = book(X)[1][0]
    keys = ("mfe_R_lo", "mfe_R_hi", "mae_R_lo", "mae_R_hi", "exit", "deterioration_events")
    assert [a[k] for k in keys] == [b[k] for k in keys]
    assert a["mae_R_hi"] == pytest.approx((a["fill"] - 97.95) / a["planned_risk"])


def test_R_EXIT_intrabar_target_excludes_unordered_low():
    X = S.breakout_world()
    m = X["m"]
    e = _arrival(X, 11)
    T = rb.plan(X, 11, 97.95, "intraday")["target"]
    m["high"][e + 3] = T + 0.02
    m["low"][e + 3] = 98.5
    t = book(X)[1][0]
    assert t["why"] == "target" and t["mae_R_lo"] < (t["fill"] - 98.5) / t["planned_risk"]
    assert t["mae_R_hi"] == pytest.approx((t["fill"] - 98.5) / t["planned_risk"])


# ============================================================ accounting (R-ACC)
def test_R_ACC_fill_based_risk_rr_and_costs_once():
    X = S.breakout_world()
    m = X["m"]
    e = np.searchsorted(m["t"], X["t15"][11] + MIN)
    m["open"][e] = 100.5                                        # fill below the anchor
    t = book(X)[1][0]
    assert t["fill"] == pytest.approx(100.52)
    assert t["actual_risk"] == pytest.approx(100.52 - 97.95) and t["actual_risk"] < t["planned_risk"]
    assert t["actual_RR"] == pytest.approx((t["target"] - 100.52) / (100.52 - 97.95))
    assert t["net_R_stress"] == pytest.approx(t["gross_R"] - 0.04 / t["planned_risk"])
    assert t["net_R_base"] == pytest.approx(t["gross_R"] - 0.02 / t["planned_risk"])
    assert t["net_exposure_R"] == pytest.approx((t["exit"] - t["fill"] - 0.04) / t["max_entry_risk"])
    assert t["exit"] == pytest.approx(float(m["open"][t["x"]]) - 0.02)


def test_R_ACC_max_permissible_entry_risk():
    t = book(S.breakout_world())[1][0]
    assert t["max_entry_risk"] == pytest.approx(t["plan_cap"] - t["stop"])
    assert t["actual_risk"] <= t["max_entry_risk"] + 1e-12
    assert t["net_exposure_R"] == pytest.approx((t["exit"] - t["fill"] - 0.04) / t["max_entry_risk"])


# ============================================================ comparisons (R-CMP)
def test_R_CMP_same_entry_benchmark_vs_structural():
    X = with_thesis(S.breakout_world(), prot=100.5)
    X["al15"][14] = -1
    j = int(np.flatnonzero(X["h1_end"] == X["t15"][19])[0])
    X["h1_C"][:] = 100.9
    X["h1_C"][j] = 100.45
    tr = book(X)[1]
    cmp_ = rb.same_entry_comparison(X, tr, CN)[0]
    assert cmp_["fill"] == tr[0]["fill"] and cmp_["fill_ns"] == tr[0]["fill_ns"]
    assert (cmp_["stop"], cmp_["target"], cmp_["horizon"]) == (tr[0]["stop"], tr[0]["target"], tr[0]["horizon"])
    assert cmp_["benchmark_why"] == "ema_al15_exit"
    assert cmp_["structural_why"] == "protected_1h_invalidation"
#DEL test_R_PLAN_cap_equals_anchor_C1
#DEL test_R_PLAN_actual_rr_ge_1_for_any_fill_at_or_under_cap
#DEL test_R_DET_warning_resets_on_close_beyond_F


# ============================================================ adapter: protected structure (OD-1)
def _b15(close):
    n = len(close)
    start = np.arange(n) * 15 * MIN
    end = start + 15 * MIN
    return pd.DataFrame({"end": pd.to_datetime(end, utc=True), "close": close, "atr": np.ones(n)},
                        index=pd.to_datetime(start, utc=True))


def _structure_world(extra=()):
    n = 60
    start = np.arange(n) * 15 * MIN
    end = start + 15 * MIN
    close = np.full(n, 104.0)
    b15 = pd.DataFrame({"end": pd.to_datetime(end, utc=True), "close": close, "atr": np.ones(n)},
                       index=pd.to_datetime(start, utc=True))
    # alternating 1H swings (type, price, extreme ns, confirmation ns): HL structure
    sw = [(-1, 95.0, 0, 2), (1, 105.0, 4, 6), (-1, 98.0, 8, 10), (1, 107.0, 12, 14), (-1, 103.0, 22, 24), *extra]
    raw = pd.DataFrame({"type": [s[0] for s in sw], "price": [s[1] for s in sw],
                        "e": [start[s[2]] for s in sw], "c": [end[s[3]] for s in sw]})
    return b15, raw, close


def test_R_PROT_genuine_level_exposed_and_internal_swing_not_substituted():
    from adapter import protected_series
    b15, raw, close = _structure_world()
    close[16] = 107.2                                            # BOS of 105 (+0.15) in bullish state -> prot 98
    close[17:] = 106.0
    prot, pid, st, tl, ev = protected_series(raw, _b15(close), 0.15, 0.1, "last_two_pivots", 1)
    assert prot[16] == 98.0 and pid[16] == 2
    assert prot[30] == 98.0                                      # internal low 103 (confirmed bar 24) does not replace it
    b15, raw, _ = _structure_world(extra=[(1, 108.0, 32, 34)])   # a new high, then its BOS at bar 40
    close[40] = 108.2                                            # -> prot becomes 103
    prot, pid, st, tl, ev = protected_series(raw, _b15(close), 0.15, 0.1, "last_two_pivots", 1)
    assert prot[40] == 103.0 and pid[40] == 4
    prot_s, *_ = protected_series(raw, _b15(close), 0.15, 0.1, "last_two_pivots", -1)
    assert np.isnan(prot_s).all()                                # a protected low never protects a short


def test_R_PROT_choch_clears_adapter_but_rb_reference_persists():
    from adapter import protected_series
    b15, raw, close = _structure_world()
    close[16] = 107.2
    close[17:] = 106.0
    close[30] = 97.8                                              # CHoCH: close <= 98 - 0.15
    prot, *_ = protected_series(raw, _b15(close), 0.15, 0.1, "last_two_pivots", 1)
    assert prot[29] == 98.0 and np.isnan(prot[30])
    X = {"prot": prot}
    ref = rb.protected_ref_series(X, 20)
    assert ref[30] == 98.0 and ref[59] == 98.0


# ============================================================ adapter: EMA (OD-2)
def _ema_bars(closes, sessions):
    n = len(closes)
    idx = pd.date_range("2030-01-01", periods=n, freq="h", tz="UTC")
    return pd.DataFrame({"close": closes, "low_coverage": np.zeros(n, bool), "atr": np.ones(n),
                         "session": sessions, "end": idx + pd.Timedelta(hours=1)}, index=idx)


def _ema_params():
    import yaml
    c = yaml.safe_load((ROOT.parent / "source/config/lab5.yaml").read_text())
    return dict(c["a2"]["ema"])


def test_R_EMA_cross_definitions_warmup_and_restart():
    from adapter import ema_obs
    p = _ema_params()
    p["warmup_bars"] = 3
    rng = np.random.default_rng(1)
    closes = 100 + np.cumsum(rng.normal(0, 1, 300))
    sess = pd.DatetimeIndex(pd.Timestamp("2030-01-01") + pd.to_timedelta(np.arange(300) // 7, "D"))
    cal = pd.DatetimeIndex(sorted(set(sess)) + [pd.Timestamp("2031-06-01")])
    ob = ema_obs(_ema_bars(closes, sess), cal, p)
    e5, e9 = ob.e5.to_numpy(), ob.e9.to_numpy()
    for i in range(1, 300):
        if ob.avail[i] and ob.avail[i - 1]:
            want = 1 if (e5[i - 1] <= e9[i - 1] and e5[i] > e9[i]) else (-1 if (e5[i - 1] >= e9[i - 1] and e5[i] < e9[i]) else 0)
            assert ob.cross[i] == want
        if not ob.avail[i]:
            assert ob.cross[i] == 0 and ob.broad[i] == 0
    assert not ob.avail[:3].any() and ob.avail[3]               # warm-up: the first 3 valid bars
    # a calendar gap restarts EMAs and warm-up
    sess2 = sess.where(np.arange(300) < 150, sess + pd.Timedelta(days=400))
    cal2 = pd.DatetimeIndex(sorted(set(sess2)))
    cal2 = cal2.insert(len(sorted(set(sess[:150]))), pd.Timestamp("2030-12-01"))
    ob2 = ema_obs(_ema_bars(closes, sess2), cal2, p)
    i0 = int(np.flatnonzero(np.arange(300) >= 150)[0])
    assert ob2.e5[i0] == closes[i0] and not ob2.avail[i0:i0 + 3].any()


def test_R_EMA_loose_alignment_matches_classifier():
    from adapter import ema_obs
    from lab5.ema.core import classify
    p = _ema_params()
    rng = np.random.default_rng(2)
    n = 7 * 400
    closes = 100 + np.cumsum(rng.normal(0, 1, n))
    sess = pd.DatetimeIndex(pd.Timestamp("2030-01-01") + pd.to_timedelta(np.arange(n) // 7, "D"))
    bars = _ema_bars(closes, sess)
    cal = pd.DatetimeIndex(sorted(set(sess)))
    bars.attrs["calendar"] = cal
    cl = classify(bars, "1h", p)
    ob = ema_obs(bars, cal, p)
    ok = ob.avail.to_numpy()
    assert ok.sum() > 1000
    assert (cl["alignment"].to_numpy()[ok] == ob.loose.to_numpy()[ok]).all()
    assert (cl["state"].to_numpy()[ok] != "warmup").all()


def test_R_EMA_broad_alignment_definition():
    from adapter import ema_obs
    p = _ema_params()
    p["warmup_bars"] = 1
    closes = np.r_[np.full(30, 100.0), np.linspace(100, 130, 30), np.linspace(130, 90, 40)]
    sess = pd.DatetimeIndex(pd.Timestamp("2030-01-01") + pd.to_timedelta(np.arange(100) // 7, "D"))
    ob = ema_obs(_ema_bars(closes, sess), pd.DatetimeIndex(sorted(set(sess))), p)
    e5, e9, e20 = ob.e5.to_numpy(), ob.e9.to_numpy(), ob.e20.to_numpy()
    for i in np.flatnonzero(ob.avail.to_numpy()):
        want = 1 if (e5[i] > e20[i] and e9[i] > e20[i]) else (-1 if (e5[i] < e20[i] and e9[i] < e20[i]) else 0)
        assert ob.broad[i] == want
    assert (ob.broad == 1).any() and (ob.broad == -1).any()
    tr = np.flatnonzero((ob.broad.to_numpy() != ob.broad_prev.to_numpy()) & ob.avail.to_numpy())
    assert len(tr) >= 2


# ============================================================ symmetry, causality, determinism
def test_R_SYM_short_side_mirror():
    from adapter import _norm_bars
    C, H, L, O = S.base_breakout()
    rawH, rawL, rawO, rawC = -L, -H, -O, -C                      # a short world in raw prices
    nH, nL, nO, nC = _norm_bars(rawH, rawL, rawO, rawC, -1)
    assert np.array_equal(nH, H) and np.array_equal(nL, L)
    X = S.world(nC, nH, nL, nO, d=-1)
    S.set_zone(X, 99.5, 100.0)
    Xl = S.breakout_world()
    a, b = book(X)[1][0], book(Xl)[1][0]
    assert (a["fill"], a["exit"], a["net_R_stress"]) == (b["fill"], b["exit"], b["net_R_stress"])


def _random_world(seed, n=26 * 6):
    rng = np.random.default_rng(seed)
    C = 100 + np.cumsum(rng.normal(0, 0.35, n))
    O = np.r_[C[0], C[:-1]] + rng.normal(0, 0.05, n)
    H = np.maximum(O, C) + rng.uniform(0, 0.3, n)
    L = np.minimum(O, C) - rng.uniform(0, 0.3, n)
    X = S.world(C, H, L, O, A=1.0)
    for q in range(n):
        lv = np.round(C[max(q - 8, 0)], 1)
        X["zones"][q] = np.array([[lv - 0.3, lv, 2 + (q % 3 == 0), 1 + 2 * (q % 2)]])
    X["st1h"][:] = rng.choice([1, 1, 0, -1], n)
    X["st4h"][:] = rng.choice([1, 0, -1], n)
    X["al1h"][:] = rng.choice([1, 0, -1], n)
    X["al15"][:] = rng.choice([1, 0, -1], n, p=[0.45, 0.45, 0.1])
    X["prot"][:] = np.where(rng.random(n) < 0.7, np.minimum.accumulate(C) - 0.5, np.nan)
    X["prot_id"][:] = np.where(np.isfinite(X["prot"]), np.arange(n) // 20, -1)
    X["mask"][3 * 26:4 * 26] = False                            # a reserved session
    X["sess_ok"][3] = False
    for tf in ("1h", "4h"):
        X["ema"][tf]["avail"][:] = True
        X["ema"][tf]["mom"][:] = rng.choice([1, -1], n)
    return X


def _trunc(X, cut):
    """X as known at the close of 15m bar cut-1: every array, minute, 1H candle and fractal cut there."""
    n = len(X["C"])
    t_end = int(X["t15"][cut - 1])
    Y = {}
    for k, v in X.items():
        if isinstance(v, np.ndarray) and len(v) == n:
            Y[k] = v[:cut].copy()
        elif k == "zones":
            Y[k] = v[:cut]
        elif k in ("sup", "fav"):
            keep = v[1] < cut
            Y[k] = tuple(a[keep] for a in v)
        elif k == "ema":
            Y[k] = {tf: {kk: vv[:cut] for kk, vv in d.items()} for tf, d in v.items()}
        else:
            Y[k] = v
    keep1 = X["h1_end"] <= t_end
    for k in ("h1_start", "h1_end", "h1_C"):
        Y[k] = X[k][keep1]
    m = X["m"]
    km = m["t"] < t_end
    ns = int(X["sid15"][cut - 1]) + 1                           # cut on a session boundary: whole sessions kept
    Y["m"] = {k: (v[km] if k not in ("su", "flat") else v[:ns]) for k, v in m.items()}
    Y["sess_ok"] = X["sess_ok"][:ns]
    mt = X["MT"]["15m"]
    kb = mt["end"] <= t_end
    Y["MT"] = {"15m": {**{k: mt[k][kb] for k in ("end", "start", "H", "L", "C", "O")},
                       "fav": mt["fav"][mt["fav"] + 2 < kb.sum()], "sup": mt["sup"][mt["sup"] + 2 < kb.sum()]}}
    return Y


def _causal_check(seed):
    """Recognition, decisions, submissions and management at every bar known by a truncation equal those of the
    extended data. Truncations end on session boundaries; a decision whose horizon is not inside the
    truncated data is gated (beyond_data_end) there and is compared on everything but that gate."""
    X = _random_world(seed)
    n = len(X["C"])
    full_o = {o["id"]: o for o in rb.recognize(X, "S")}
    full_rows = {h: rb.setup_book(X, list(full_o.values()), h, CN) for h in rb.HORIZONS}
    checked = {"opp": 0, "dec": 0, "sub": 0, "trade": 0}
    for cut in range(26 * 2, n, 26):
        Y = _trunc(X, cut)
        tro = rb.recognize(Y, "S")
        assert {o["id"] for o in tro} == {i for i, o in full_o.items() if o["k"] < cut}
        for o in tro:
            f = full_o[o["id"]]
            for key in ("status", "duplicate_of", "predecessor", "predecessor_end", "break_safeguard", "T"):
                assert o.get(key) == f.get(key), key
            if f["status"] == "active" and f["end_j"] < cut - 1:  # lifecycle completed inside the truncation
                assert (o["end"], o["end_j"], o["b_last"]) == (f["end"], f["end_j"], f["b_last"])
            dq_t, dq_f = list(rb.decision_bars(Y, o)), [q for q in rb.decision_bars(X, f) if q < cut]
            assert dq_t == dq_f
            for q in dq_t:
                a, b = rb.evaluate(Y, o, q), rb.evaluate(X, f, q)
                assert json.dumps(_strip_plans(a), default=str, sort_keys=True) == \
                       json.dumps(_strip_plans(b), default=str, sort_keys=True)
                for h in rb.HORIZONS:
                    if a["plans"][h]["horizon_issue"] != "beyond_data_end":
                        g = lambda r: (r["plans"][h]["status"], r["plans"][h]["reason"], r["plans"][h].get("apv1_grade"))
                        assert g(a) == g(b)
                checked["dec"] += 1
            checked["opp"] += 1
        # submissions and management: intraday decisions in sessions fully inside the truncation
        rows, trades = rb.setup_book(Y, tro, "intraday", CN)
        frows, ftrades = full_rows["intraday"]
        key = lambda r: (r["lineage"], r["q"], r["category"])
        fr = {(r["lineage"], r["q"]): r for r in frows if r["category"] != "lifecycle_end"}
        for r in rows:
            if r["category"] in ("lifecycle_end", "recognition") or r["q"] >= cut - 1:
                continue
            g = fr[(r["lineage"], r["q"])]
            assert key(r) == key(g) and r.get("attempt") == g.get("attempt") and r.get("arrival_open") == g.get("arrival_open")
            checked["sub"] += r.get("attempt") is not None
        ft = {t["lineage"]: t for t in ftrades}
        for t in trades:
            g = ft[t["lineage"]]
            assert (t["fill_ns"], t["fill"], t["exit_ns"], t["exit"], t["why"], t["mae_R_hi"], t["mfe_R_hi"]) == \
                   (g["fill_ns"], g["fill"], g["exit_ns"], g["exit"], g["why"], g["mae_R_hi"], g["mfe_R_hi"])
            assert json.dumps(t["deterioration_events"]) == json.dumps(g["deterioration_events"])
            checked["trade"] += 1
    return checked


@pytest.mark.parametrize("seed", range(6))
def test_R_CAUSAL_truncated_equals_extended(seed):
    c = _causal_check(seed)
    assert c["opp"] > 0                    # decisions may be absent for a seed: rev. 3 retest precedence (REVIEW)


@pytest.mark.parametrize("seed", range(4))
def test_R_CAUSAL_exit_uses_no_minute_after_the_exit(seed):
    X = _random_world(seed)
    X["st1h"][:] = 1
    rows, tr = rb.setup_book(X, rb.recognize(X, "S"), "swing", CN)
    for t in tr:
        Y = copy.deepcopy(X)
        x = t["x"]
        Y["m"]["open"][x + 1:] += 50
        Y["m"]["high"][x + 1:] += 50
        Y["m"]["low"][x + 1:] -= 50
        r = [z for z in rb.setup_book(Y, rb.recognize(Y, "S"), "swing", CN)[1] if z["lineage"] == t["lineage"]][0]
        keys = ("x", "exit", "why", "mfe_R_lo", "mfe_R_hi", "mae_R_lo", "mae_R_hi")
        assert [r[k] for k in keys] == [t[k] for k in keys]


def test_R_DETERMINISM_repeat_runs_identical():
    a = rb.setup_book(_random_world(9), rb.recognize(_random_world(9), "S"), "intraday", CN)
    b = rb.setup_book(_random_world(9), rb.recognize(_random_world(9), "S"), "intraday", CN)
    assert json.dumps(a, default=str, sort_keys=True) == json.dumps(b, default=str, sort_keys=True)


def _bar(X, i, o, c, w=0.05):
    X["O"][i], X["C"][i] = o, c
    X["H"][i], X["L"][i] = max(o, c) + w, min(o, c) - w


def _rebuild(C, H, L, O, **kw):
    X = S.world(C, H, L, O, **kw)
    S.set_zone(X, 99.5, 100.0, 2, 1)
    return X


def _bars_world(spec, n=104, **kw):
    """breakout_world with whole-candle overrides {i: (open, close)} (high/low = extremes +/- 0.05)."""
    C, H, L, O = S.base_breakout(n)
    Y = {"O": O, "C": C, "H": H, "L": L}
    for i, (o, c) in spec.items():
        _bar(Y, i, o, c)
    return _rebuild(C, H, L, O, **kw)


def _arrival(X, q):
    return int(np.searchsorted(X["m"]["t"], X["t15"][q] + MIN))


def test_R_DUP_expired_vetoed_and_retest_transitioned_do_not_suppress():
    spec = {11: (100.9, 100.5), **{i: (100.5, 100.5) for i in range(12, 27)}, 27: (100.5, 99.95),
            28: (99.95, 99.95), 29: (99.95, 99.95), 30: (99.95, 100.5)}
    X = _bars_world(spec)
    allo = rb.recognize(X)
    assert allo[0]["end"] == "expired" and allo[0]["b_last"] == 26
    assert allo[1]["k"] == 30 and allo[1]["status"] == "active" and allo[1]["predecessor_end"] == "expired"
    X = S.breakout_world(C={11: 99.95, 12: 100.5}, O={11: 100.5, 12: 100.3}, H={11: 100.55, 12: 100.6},
                         L={11: 99.9, 12: 100.28})
    X["st1h"][10], X["al1h"][10] = -1, -1
    allo = rb.recognize(X)
    assert [o["status"] for o in allo] == ["vetoed", "active"] and allo[1]["predecessor_end"] == "vetoed"
    # retest transition at 11 (rev. 3: B ends before bar 11 is decided), re-break at 13
    X = S.breakout_world(C={11: 100.3, 12: 99.95, 13: 100.5}, O={11: 100.5, 12: 100.3, 13: 100.0},
                         H={11: 100.55, 12: 100.35, 13: 100.6}, L={11: 100.2, 12: 99.9, 13: 99.98})
    allo = rb.recognize(X)
    assert allo[0]["end"] == "retest_transition" and allo[0]["b_last"] == 10
    assert allo[1]["status"] == "active" and allo[1]["predecessor_end"] == "retest_transition"


def test_R_DUP_chained_rebreaks_one_fill():
    """Rev. 3: chained recognition is kept as provenance; execution blocking is per bar and only while an
    equivalent position is open. When lineage 1 never confirms, lineage 2 fills and lineage 3 waits for it."""
    spec = {11: (100.5, 100.5), 12: (100.9, 99.8), 13: (99.8, 99.9), 14: (99.9, 100.5), 15: (100.5, 100.9),
            16: (100.9, 99.8), 17: (99.8, 99.9), 18: (99.9, 100.5)}
    X = _bars_world(spec)
    allo = rb.recognize(X)
    rows, tr = rb.setup_book(X, allo, "intraday", CN)
    _check_blocks(rows, tr)
    assert tr[0]["lineage"] == allo[1]["id"]
    assert any(r["lineage"] == allo[2]["id"] and r["blocking_lineage"] == allo[1]["id"] for r in rows
               if r["category"] == "position_block")


def test_R_DUP_multiple_nearby_levels():
    X = S.breakout_world()
    S.set_zone(X, 99.8, 100.1, strength=2)                     # equivalent level (0.1 <= 0.25 ATR), same candle
    X["tl_self"][:] = 99.6                                     # a distinct level (0.4 > 0.25 ATR)
    X["tl_proj"][:] = 99.6
    allo = rb.recognize(X, "SYN")
    st = [(o["edge"], o["status"]) for o in allo]
    assert st == [(100.0, "active"), (100.1, "duplicate"), (99.6, "active")]
    assert allo[1]["duplicate_of"] == allo[0]["id"] and allo[2]["predecessor"] is None
    rows, tr = rb.portfolio({("SYN", 1): X}, {("SYN", 1): allo}, CN)
    assert len({t["lineage"] for t in tr}) == len(tr)
    assert {r["lineage"] for r in rows} <= {allo[0]["id"], allo[2]["id"]}


def test_R_GRADE_apv1_preserved_and_mapped():
    import apv1 as Q
    X = with_thesis(S.breakout_world())
    X["st4h"][:] = 1
    r = rb.evaluate(X, opp(X)[0], 11)
    p = r["plans"]["intraday"]
    assert set(p["apv1_cats"]) == {"context", "structure", "price_action", "entry", "economic"}
    assert p["apv1_score"] == sum(p["apv1_cats"].values())
    assert p["apv1_grade"] == Q.grade_of(p["apv1_score"], True)
    # open space: no destination -> the rr observations are unmappable and recorded as missing, never invented
    assert p["destination"] is None and {"eco_o1_rr1.25", "eco_s_rr1.5_cost0.05"} <= set(p["apv1_missing"])
    assert p["apv1_obs"]["ctx_s_1h_4h_structure"] is True and p["apv1_obs"]["ent_o2_timely"] is True
    # the confirmation candle is the 15m q candle: its close location decides the entry strong observation
    assert p["apv1_obs"]["ent_s_fav_close_ext_0.25rho"] == (Q.candle(*(X[c][11] for c in "OHLC"))["loc"] >= 0.5
                                                            and p["anchor"] - 100.6 <= 0.25 * p["rho"])
    # a rejected plan carries grade F (mandatory failure) but the grade is never read by a gate
    S.set_zone(X, 102.0, 102.5, strength=2)
    p = rb.evaluate(X, opp(X)[0], 11)["plans"]["intraday"]
    assert p["status"] == "temporary_rejection" and p["apv1_grade"] == Q.grade_of(p["apv1_score"], False)


def _no_15m_stop(X):
    X["sup"] = (np.array([], int), np.array([], int), np.array([]))
    return X


def test_R_STOP_swing_uses_15m_stop_when_valid():
    X = with_thesis(S.breakout_world(), prot=98.5, frm=9)
    p = rb.evaluate(X, opp(X)[0], 11)["plans"]
    assert p["swing"]["stop_source"] == "15m_swing" and p["swing"]["stop"] == pytest.approx(97.95)
    assert p["intraday"]["stop"] == p["swing"]["stop"]
    assert rb.protected_stop(X, 11) is not None                # available, but the valid 15m stop is used


def test_R_STOP_swing_1h_alternative_when_no_15m_stop():
    X = _no_15m_stop(with_thesis(S.breakout_world(), prot=98.5, frm=9))
    p = rb.evaluate(X, opp(X)[0], 11)["plans"]
    assert p["intraday"]["reason"] == "stop_unassessable"      # never a 1H stop for intraday
    assert p["swing"]["stop_source"] == "protected_1h" and p["swing"]["stop"] == pytest.approx(98.45)
    assert p["swing"]["status"] == "ok"
    t = book(X, "swing")[1][0]
    assert t["stop"] == pytest.approx(98.45) and t["plan_stop_source"] == "protected_1h"
    assert book(X, "intraday")[1] == []


def test_R_STOP_1h_alternative_rejected_when_broken_or_breached():
    def swing_reason(X):
        return rb.evaluate(X, opp(X)[0], 11)["plans"]["swing"]["reason"]
    X = _no_15m_stop(with_thesis(S.breakout_world(C={9: 98.45}), prot=98.5, frm=5))   # close through since activation
    assert rb.protected_stop(X, 11) is None and swing_reason(X) == "stop_unassessable"
    X = _no_15m_stop(with_thesis(S.breakout_world(L={8: 98.44}), prot=98.5, frm=5))   # buffered price breached
    assert rb.protected_stop(X, 11) is None and swing_reason(X) == "stop_unassessable"
    X = _no_15m_stop(with_thesis(S.breakout_world(L={8: 98.44}), prot=98.5, frm=9))   # breach before activation
    assert rb.protected_stop(X, 11) is not None
    X = _no_15m_stop(with_thesis(S.breakout_world(), prot=98.5, frm=9))
    X["prot_id"][:] = -1                                       # not a causally established genuine level
    assert rb.protected_stop(X, 11) is None
    X = _no_15m_stop(with_thesis(S.breakout_world(), prot=98.5, frm=9))
    X["st1h"][11] = 0                                          # no longer supporting the thesis
    assert rb.protected_stop(X, 11) is None and swing_reason(X) == "swing_thesis_absent"


def _econ_world():
    """A=0.2. Valid 15m stop 99.94 (swing 99.95); q=11 close 100.2 -> rho 0.28 fails cost <= 0.10R;
    q=12 close 100.9 -> rho 0.98 passes. A valid protected 1H alternative (99.2) also exists."""
    spec = {7: (99.97, 99.97), 8: (99.97, 99.97), 9: (99.97, 99.97)}
    C, H, L, O = S.base_breakout(104)
    Y = {"O": O, "C": C, "H": H, "L": L}
    for i, (o, c) in spec.items():
        _bar(Y, i, o, c, 0.01)
    L[8] = 99.95
    O[10], H[10], L[10], C[10] = 99.97, 100.15, 99.96, 100.1
    O[11], H[11], L[11], C[11] = 100.1, 100.25, 100.1, 100.2
    X = _rebuild(C, H, L, O, A=0.2)
    X["sup"] = (np.array([8]), np.array([10]), np.array([99.95]))
    return with_thesis(X, prot=99.2, frm=9)


def test_R_STOP_no_substitution_after_economic_rejection_then_rearm():
    X = _econ_world()
    o = opp(X)[0]
    p = rb.evaluate(X, o, 11)["plans"]["swing"]
    assert p["stop_source"] == "15m_swing" and p["status"] == "temporary_rejection"
    assert p["reason"] == "economics_cost_gt_0p10R"
    assert rb.protected_stop(X, 11) is not None                # would pass economics, yet is never substituted
    for h in rb.HORIZONS:
        rows, tr = book(X, h)
        assert rows[0]["q"] == 11 and rows[0]["category"] == "temporary_rejection"
        assert tr[0]["q"] == 12 and tr[0]["plan_stop_source"] == "15m_swing" and tr[0]["stop"] == pytest.approx(99.94)
        assert tr[0]["attempt"] == 1
        filled = [r for r in rows if r["category"] == "filled"][0]
        assert filled["previous_rejection"] == "economics_cost_gt_0p10R"


def test_R_PLAN_flexible_cap_entry_allowance_binding():
    X = S.breakout_world()
    p = rb.plan(X, 11, 97.95, "intraday")
    assert p["destination"] is None and set(p["caps"]) == {"entry_allowance"}   # open space: no ceiling
    assert p["cap"] == pytest.approx(100.9 + 0.25 * p["rho"]) and p["cap_binding"] == "entry_allowance"
    assert p["target"] == pytest.approx(p["anchor"] + p["rho"]) and p["planned_RR"] == pytest.approx(1.0)
    assert p["former_c1_cap"] == pytest.approx(p["anchor"])
    assert p["max_entry_risk"] == pytest.approx(p["cap"] - 97.95)
    assert p["RR_at_cap"] == pytest.approx((p["target"] - p["cap"]) / (p["cap"] - 97.95)) and p["RR_at_cap"] < 1


def test_R_PLAN_destination_ceiling_binding():
    X = S.breakout_world()
    S.set_zone(X, 104.5, 105.0, strength=2, bits=1)            # beyond the target: not an obstacle
    for h in rb.HORIZONS:
        p = rb.plan(X, 11, 97.95, h)
        assert p["destination"] == 104.5 and p["cap_binding"] == "destination"
        assert p["cap"] == pytest.approx((104.5 + 97.95) / 2) and p["obstacle_ok"]
        assert p["target"] == pytest.approx(p["anchor"] + p["rho"])
    X = S.breakout_world()
    S.set_zone(X, 106.0, 106.5, strength=2, bits=1)            # far destination: the entry allowance binds
    assert rb.plan(X, 11, 97.95, "intraday")["cap_binding"] == "entry_allowance"


def test_R_PLAN_actual_rr_below_1_recorded_not_rejected():
    X = S.breakout_world()
    e = _arrival(X, 11)
    X["m"]["open"][e] = 101.48                                 # fill 101.50: under the cap 101.6425, above the anchor
    t = book(X)[1][0]
    assert t["fill"] == pytest.approx(101.50) and t["status"] == "filled"
    assert t["stop"] == pytest.approx(97.95) and t["target"] == pytest.approx(103.89)   # unchanged by the fill
    assert t["actual_RR"] == pytest.approx((103.89 - 101.5) / (101.5 - 97.95)) and t["actual_RR_below_1"]
    assert t["would_fill_under_former_c1"] is False and t["planned_RR"] == pytest.approx(1.0)
    assert t["actual_risk"] <= t["max_entry_risk"] + 1e-12
    assert t["max_entry_risk"] == pytest.approx(t["plan_cap"] - t["stop"])
    assert t["net_R_stress"] == pytest.approx((t["exit"] - 101.5 - 0.04) / t["planned_risk"])
    X["m"]["open"][e] = 101.63                                 # 101.65 > cap: cancelled, never chased
    rows = book(X)[0]
    assert rows[0]["state"] == "cancelled_above_cap"


@pytest.mark.parametrize("seed", range(3))
def test_R_PLAN_target_and_stop_fixed_for_any_fill(seed):
    rng = np.random.default_rng(seed)
    X = S.breakout_world()
    e = _arrival(X, 11)
    p = rb.plan(X, 11, 97.95, "intraday")
    for _ in range(5):
        X["m"]["open"][e] = rng.uniform(100.0, p["cap"] - 0.03)
        t = book(X)[1][0]
        assert (t["stop"], t["target"]) == (p["stop"], p["target"])
        assert t["would_fill_under_former_c1"] == (t["fill"] <= p["former_c1_cap"] + 1e-12)


def test_R_HZN_independent_plans_and_caps():
    X = with_thesis(S.breakout_world())
    S.set_zone(X, 104.5, 106.5, strength=2, bits=2)            # a swing-only destination
    p = rb.evaluate(X, opp(X)[0], 11)["plans"]
    assert p["intraday"]["status"] == p["swing"]["status"] == "ok"
    assert p["intraday"]["cap"] != p["swing"]["cap"]
    a, b = book(X, "intraday")[1][0], book(X, "swing")[1][0]
    assert a["plan_cap"] == p["intraday"]["cap"] and b["plan_cap"] == p["swing"]["cap"]


def test_R_HZN_incomplete_swing_horizon_data_end_and_masked_session():
    X = with_thesis(S.breakout_world(n=40))                    # 2 sessions of data: swing needs 3
    p = rb.evaluate(X, opp(X)[0], 11)["plans"]
    assert p["swing"]["reason"] == "horizon_unavailable" and p["swing"]["horizon_issue"] == "beyond_data_end"
    assert p["intraday"]["status"] == "ok"
    assert book(X, "swing")[1] == [] and book(X, "intraday")[1]
    X = with_thesis(S.breakout_world())
    X["mask"][52:78] = False                                   # session 2 reserved
    X["sess_ok"][2] = False
    p = rb.evaluate(X, opp(X)[0], 11)["plans"]
    assert p["swing"]["horizon_issue"] == "masked_session_in_horizon" and p["swing"]["status"] == "gate"
    rows, tr = _pf([X])
    assert all(t["horizon"] == "intraday" for t in tr)
    assert all(t["exit_ns"] < X["t15"][52] for t in tr)        # nothing executes in the reserved session


def test_R_REARM_one_submission_per_lineage_per_bar():
    X = with_thesis(S.breakout_world())
    m = X["m"]
    m["open"][_arrival(X, 11):] += 5.0                         # every arrival above the cap: every order cancels
    for rows, tr in (_pf([X]), book(X, "intraday"), book(X, "swing")):
        sub = [r for r in rows if r.get("attempt") is not None]
        assert tr == [] and len(sub) >= 3
        assert len({(r["lineage"], r["q"]) for r in sub}) == len(sub)
        assert [r["attempt"] for r in sub] == list(range(1, len(sub) + 1))
        assert all(r["category"] == "cancellation" for r in sub)


def test_R_EXIT_scheduled_signal_is_not_the_exit_cause():
    def world():
        X = with_thesis(S.breakout_world(), prot=100.5)
        X["h1_C"][:] = 100.9
        j = int(np.flatnonzero(X["h1_end"] == X["t15"][19])[0])
        X["h1_C"][j] = 100.45
        return X
    X = world()
    t = book(X, "swing")[1][0]
    sched = int(np.searchsorted(X["m"]["t"], X["t15"][19] + MIN))
    assert t["exit_cause"] == "protected_1h_invalidation" and t["scheduled_signal"]["executed"] is True
    X = world()                                                # a capped target gap on the scheduled minute wins
    X["m"]["open"][sched] = 110.0
    t = book(X, "swing")[1][0]
    assert t["exit_cause"] == "target_gap_capped" and t["scheduled_signal"]["executed"] is False
    assert t["scheduled_signal"]["signal"] == "protected_1h_invalidation"
    X = world()                                                # stop before the 1H candle completes
    X["m"]["low"][_arrival(X, 11) + 20] = 97.0
    t = book(X, "swing")[1][0]
    assert t["exit_cause"] == "stop" and t["scheduled_signal"] is None   # the later signal is post-exit data


def _mt(n=20):
    return {"end": np.arange(1, n + 1) * 15 * MIN, "start": np.arange(0, n) * 15 * MIN, "H": np.full(n, 100.0),
            "L": np.full(n, 99.0), "C": np.full(n, 99.5), "fav": np.array([3, 8]), "sup": np.array([1])}


def test_R_DET_warning_reference_frozen_through_new_pivot():
    MT = _mt()
    MT["H"][3] = 101.0                                          # F = 101.0 (confirmed at bar 5)
    MT["H"][7], MT["C"][7] = 101.1, 100.8                       # failed expansion: warning ref 101.0
    MT["H"][8] = 101.05                                         # a new pivot (confirmed at 10) while warning active
    MT["C"][11] = 101.0                                         # equality: no recovery
    MT["C"][12] = 101.02                                        # strictly beyond the frozen 101.0 (not beyond 101.05)
    MT["H"][14], MT["C"][14] = 101.1, 100.9                     # new warning after recovery: ref is now 101.05
    ev = rb.det_log(MT, 0, int(MT["end"][-1]))
    kinds = [e["kind"] for e in ev]
    assert kinds == ["favourable_swing_confirmed", "failed_expansion_warning", "favourable_swing_confirmed",
                     "warning_recovered", "failed_expansion_warning"]
    w, rec, w2 = ev[1], ev[3], ev[4]
    assert w["ref"] == 101.0 and ev[2]["warning_active"] is True
    assert rec["ref"] == 101.0 and rec["price"] == 101.02 and rec["warning_ts"] == w["ts"] and rec["ts"] == MT["end"][12]
    assert w2["ref"] == 101.05


def test_R_DET_uses_only_bars_completed_by_the_exit():
    MT = _mt()
    MT["H"][3] = 101.0
    MT["H"][7], MT["C"][7] = 101.1, 100.8
    ev = rb.det_log(MT, 0, int(MT["end"][6]))
    assert [e["kind"] for e in ev] == ["favourable_swing_confirmed"]


def test_R_EXIT_excursion_bounds():
    X = S.breakout_world()
    m = X["m"]
    e = _arrival(X, 11)
    m["low"][e + 30], m["high"][e + 30] = 97.0, 103.0           # stop minute: its high has unknown order
    t = book(X)[1][0]
    assert t["why"] == "stop" and t["excursion_exact"] is False
    assert t["mfe_R_hi"] == pytest.approx((103.0 - t["fill"]) / t["planned_risk"])
    assert t["mfe_R_lo"] < t["mfe_R_hi"]
    X = S.breakout_world()
    t = book(X)[1][0]
    assert t["why"] == "deadline" and t["excursion_exact"] is True
    assert t["mfe_R_lo"] == t["mfe_R_hi"] and t["mae_R_lo"] == t["mae_R_hi"]


def test_R_ACC_adverse_gap_loss_beyond_1R():
    X = S.breakout_world()
    X["m"]["open"][_arrival(X, 11) + 30] = 96.0
    t = book(X)[1][0]
    assert t["why"] == "stop_gap" and t["net_R_stress"] < -1


def test_R_EMA_unique_htf_crossover_attribution():
    from adapter import ema_on_15m
    rng = np.random.default_rng(4)
    n = 60
    end = (np.arange(n) + 1) * 60 * MIN
    cross = rng.choice([0, 0, 0, 1, -1], n)
    obs = pd.DataFrame({"end": end, "e5": rng.normal(0, 1, n), "e9": rng.normal(0, 1, n), "e20": np.zeros(n),
                        "avail": np.ones(n, bool), "loose": np.zeros(n, int), "broad": np.zeros(n, int),
                        "broad_prev": np.zeros(n, int), "cross": cross})
    t15 = (np.arange(4 * n) + 1) * 15 * MIN
    for d in (1, -1):
        r = ema_on_15m(obs, t15, d)
        assert r["new_event"].sum() == (cross != 0).sum()                 # each source crossover once
        ev = np.flatnonzero(r["new_event"])
        assert (t15[ev] == r["cross_ts"][ev]).all()                       # attributed at its candle's close
        assert (r["cross"][ev] == d * cross[np.searchsorted(end, t15[ev])]).all()
        assert (r["src_end"] <= t15).all()                                # never a future candle
        nz = np.flatnonzero(cross)
        assert r["last_cross_ts"][-1] == end[nz[-1]] and r["last_cross_dir"][-1] == d * cross[nz[-1]]


def test_R_EMA_al1h_engine_mapping_agrees_with_adapter():
    """Replicates strategy.engine's cx["al1h"] (classify alignment mapped by searchsorted(right)-1, zero in
    warm-up or primary exclusion) and checks it equals the canonical adapter's loose 1H alignment."""
    from adapter import al1h_mismatch, ema_obs, ema_on_15m
    from lab5.ema.core import classify
    p = _ema_params()
    rng = np.random.default_rng(5)
    n = 7 * 300
    closes = 100 + np.cumsum(rng.normal(0, 1, n))
    days = np.arange(n) // 7
    days = days + 3 * (days >= 150)                                     # a missing-session gap: restart
    sess = pd.DatetimeIndex(pd.Timestamp("2030-01-01") + pd.to_timedelta(days, "D"))
    bars = _ema_bars(closes, sess)
    bars.loc[bars.index[[400, 401, 1200]], "low_coverage"] = True        # invalid bars: exclusion windows
    cal = pd.DatetimeIndex(sorted(set(sess)) + [pd.Timestamp("2030-01-01") + pd.Timedelta(days=d) for d in (150, 151, 152)])
    cal = cal.sort_values()
    bars.attrs["calendar"] = cal
    s1 = classify(bars, "1h", p)
    t15 = np.sort(np.r_[bars["end"].astype("int64").to_numpy(), bars["end"].astype("int64").to_numpy() - 30 * MIN])
    k = np.searchsorted(s1["end"].astype("int64").to_numpy(), t15, "right") - 1
    kk = np.maximum(k, 0)
    ok1 = (k >= 0) & (s1["state"].to_numpy()[kk] != "warmup") & ~s1["excluded_primary"].to_numpy(bool)[kk]
    engine_al1h = np.where(ok1, s1["alignment"].to_numpy(float)[kk], 0).astype(int)
    canon = ema_on_15m(ema_obs(bars, cal, p), t15, 1)
    assert len(al1h_mismatch(engine_al1h, canon)) == 0
    assert (engine_al1h != 0).sum() > 1000
    bad = engine_al1h.copy()
    bad[500] = -bad[500] if bad[500] else 1
    assert list(al1h_mismatch(bad, canon)) == [500]                     # a difference is identified


def _strip_plans(r):
    out = {k: v for k, v in r.items() if k != "plans"}
    for h, p in r["plans"].items():
        out[h] = {k: v for k, v in p.items() if k not in ("horizon_issue", "status", "reason", "apv1_grade")}
    return out


def test_R_CAUSAL_coverage_across_seeds():
    tot = {"opp": 0, "dec": 0, "sub": 0, "trade": 0}
    for seed in range(12):
        for k, v in _causal_check(seed).items():
            tot[k] += v
    assert all(v > 0 for v in tot.values()), tot


# ---- section 3: 15m reference lifecycle


def test_R_RUNNER_synthetic_end_to_end(tmp_path):
    import run_rb
    out = tmp_path / "syn"
    assert run_rb.main(["--synthetic", str(out)]) == 0
    s = json.loads((out / "summary.json").read_text())
    assert set(s["books"]) == {"setup_intraday", "setup_swing", "portfolio", "portfolio_benchmark_management"}
    for name in s["books"]:
        for f in ("decisions", "rejections", "orders", "cancellations", "unsuccessful", "trades"):
            assert (out / f"{f}_{name}.csv.gz").exists()
        eq = s["books"][name]["equity"]
        for u in ("planned_R", "max_entry_R"):
            assert eq[u]["chrono_minute_close_drawdown"] >= eq[u]["realized_drawdown"] - 1e-12 or \
                eq[u]["chrono_minute_close_drawdown"] >= 0
            assert eq[u]["approx_adverse_intraminute_drawdown"] >= eq[u]["chrono_minute_close_drawdown"] - 1e-12
    for f in ("opportunities", "c_retest_observations", "ad_observations", "same_entry_comparison_setup_intraday",
              "same_entry_comparison_setup_swing"):
        assert (out / f"{f}.csv.gz").exists()
    st = s["books"]["setup_intraday"]["stats"]
    for k in ("n", "win_rate", "gross_expectancy_R", "net_expectancy_R", "profit_factor", "avg_win_R", "avg_loss_R",
              "total_R", "realized_drawdown_R", "approx_exit_order_mae_drawdown_R", "max_losing_streak",
              "hold_min_mean", "cost_commission_R_mean", "exit_reasons", "actual_RR_quantiles", "excursion_R_medians",
              "attempt_distribution", "max_entry_risk_normalized", "adverse_gaps", "giveback_before_target",
              "by_instrument", "by_direction", "by_year", "by_horizon", "week_block_ci95"):
        assert k in st, k
    assert "marked_drawdown_R" not in st
    assert st["n"] > 0 and s["books"]["portfolio"]["exposure"]["max_concurrent_positions"] <= 2
    assert s["benchmark"]["sha256_verified"] is True and len(s["benchmark"]["results"]) == 16
    assert s["same_entry_comparison"]["setup_intraday"]["overall"]["n"] > 0
    assert "Frozen capped benchmark" in (out / "REPORT.md").read_text()
    tr = pd.read_csv(out / "trades_portfolio.csv.gz")
    assert tr["lineage"].is_unique


def test_R_RUNNER_stats_definitions():
    import run_rb
    x = np.array([1.0, -1.0, -1.0, 2.0, -1.0])
    assert run_rb._dd(x) == 2.0 and run_rb._streak(x) == 2
    assert run_rb._marked_dd(x, np.array([0.5, 1.0, 1.0, 0.2, 1.0])) == pytest.approx(2.2)
    assert run_rb._marked_dd(np.array([1.0]), np.array([0.6])) == 0.6        # intratrade adverse excursion



# ============================================================ authorization and freeze
def test_R_AUTH_runner_refuses_without_authorization(tmp_path, monkeypatch):
    import run_rb
    with pytest.raises(run_rb.NotAuthorized):
        run_rb.guard_historical(None)                            # --authorized-by is always required
    sp = run_rb.spec()
    monkeypatch.setattr(run_rb, "spec", lambda: {**sp, "historical_testing_authorized": False})
    with pytest.raises(run_rb.NotAuthorized):
        run_rb.guard_historical("someone")
    with pytest.raises(SystemExit):
        run_rb.main(["--historical", str(tmp_path / "h"), "--authorized-by", "x"])
    assert not (tmp_path / "h").exists()


def test_R_FREEZE_spec_hash():
    sp = json.loads((ROOT / "spec.json").read_text())
    rec = ROOT / sp["revision"]["record"]
    assert hashlib.sha256((ROOT / "spec.json").read_bytes()).hexdigest() == rec.read_text().split()[0]
    assert (ROOT / "spec.sha256").read_text().split()[0].startswith("0755e983")       # revision-1 record kept
    assert (ROOT / "spec_rev2.sha256").read_text().split()[0].startswith("0b45427e")  # revision-2 record kept
    assert (ROOT / "spec_rev3.sha256").read_text().split()[0].startswith("df51bf55")  # revision-3 record kept
    assert (ROOT / "spec_rev3a.sha256").read_text().split()[0].startswith("28ce4225")
    assert sp["revision"]["n"] == 4 and sp["historical_testing_authorized"] is True
    assert sp["stop"]["a_r3_1"].startswith("resolved")


# ---- revision 4: historical runner safeguards (synthetic only; no market data)


def test_R_ASSEMBLY_guard_and_invariants_on_synthetic(tmp_path):
    import assembly_check as AC
    sp = json.loads((ROOT / "spec.json").read_text())
    if not sp["assembly_check_authorized"]:
        for who in (None, "someone"):
            with pytest.raises(AC.NotAuthorized):
                AC.guard(who)
    with pytest.raises(AC.NotAuthorized):
        AC.guard(None)                                                  # --authorized-by is always required
    with pytest.raises(SystemExit):                                     # refused (guard or preflight): no data read
        AC.main([str(tmp_path / "dev"), str(tmp_path / "cache"), str(tmp_path / "o.json"), "--authorized-by", "x"])
    assert not (tmp_path / "o.json").exists()
    c = AC.ctx_checks(with_thesis(S.breakout_world()), S.OPEN0 - 10**15, S.OPEN0 + 10**16)
    assert c["failures"] == ["protected_origin_activation_consistent"]  # with_thesis has no inherited origin
    X = S.breakout_world()
    X["sess_ok"][1] = False                                             # inconsistent with the mask: detected
    assert AC.ctx_checks(X)["sess_ok_matches_mask"] is False


# ============================================================ revision 3 (final independent audit corrections)
def _check_blocks(rows, trades):
    """Rev. 3 section 5 invariants: one fill per lineage; a position_block row only while the blocking lineage's
    position is open at the decision time; no fill while an equivalent earlier position is open."""
    assert len({t["lineage"] for t in trades}) == len(trades)
    pos = {t["lineage"]: t for t in trades}
    for r in rows:
        if r["category"] == "position_block":
            b = pos[r["blocking_lineage"]]
            assert b["fill_ns"] <= r["t"] < b["exit_ns"]
    for t in trades:
        for u in trades:
            if u["lineage"] != t["lineage"] and abs(u["level"] - t["level"]) <= 0.25 and u["fill_ns"] < t["fill_ns"]:
                assert t["t"] >= u["exit_ns"]


def test_R_DUP_rebreak_while_position_open_then_fills_after_closure():
    """Chained predecessor causality: lineage 3 re-breaks the level while lineage 1's intraday position is open
    (blocked at those bars); once that position has been liquidated at the session deadline, a later decision of
    lineage 3 is evaluated on its own merits and fills. Lineage 2 is invalidated before closure: never fills."""
    spec = {12: (100.9, 99.8), 13: (99.8, 99.9), 14: (99.9, 100.5), 15: (100.5, 100.9), 16: (100.9, 99.8),
            17: (99.8, 99.9), 18: (99.9, 100.5)}
    X = _bars_world(spec)
    allo = rb.recognize(X)
    assert [o["k"] for o in allo] == [10, 14, 18] and all(o["status"] == "active" for o in allo)
    assert allo[1]["predecessor"] == allo[0]["id"] and allo[2]["predecessor"] == allo[1]["id"]
    rows, tr = rb.setup_book(X, allo, "intraday", CN)
    _check_blocks(rows, tr)
    by = {t["lineage"]: t for t in tr}
    assert allo[0]["id"] in by and allo[1]["id"] not in by
    first_exit = by[allo[0]["id"]]["exit_ns"]
    b3 = [r for r in rows if r["lineage"] == allo[2]["id"] and r["category"] == "position_block"]
    assert b3 and all(r["t"] < first_exit for r in b3)
    if allo[2]["id"] in by:                                   # filled only after the closure, never before
        assert by[allo[2]["id"]]["t"] >= first_exit
    # truncated before lineage 1's exit: identical block decisions (no future position information used)
    cut = int(np.searchsorted(X["t15"], first_exit))
    Y = _trunc(X, cut - (cut % 26)) if cut % 26 else _trunc(X, cut)
    ry, ty = rb.setup_book(Y, rb.recognize(Y), "intraday", CN)
    sel = lambda rs: [(r["lineage"], r["q"], r["category"]) for r in rs if r["category"] == "position_block"]
    assert sel(ry) == [z for z in sel(rows) if z[1] < len(Y["C"]) - 1]


def test_R_DUP_new_breakout_after_termination_and_closure():
    """Lineage 1 fills at 11 and its intraday position is liquidated at the session-0 deadline; its lifecycle
    expires at 26. A new breakout of the same level in session 1 (k=29) is a new lineage and fills (intraday);
    in the swing book lineage 1's position is still open at k=29..: the re-break is blocked, not consumed."""
    spec = {27: (100.9, 99.8), 28: (99.8, 99.9), 29: (99.9, 100.5), 30: (100.5, 100.9)}
    X = with_thesis(_bars_world(spec))
    allo = rb.recognize(X)
    act = [o for o in allo if o["status"] == "active"]
    assert [o["k"] for o in act][:2] == [10, 29] and act[0]["end"] == "expired"
    rows, tr = rb.setup_book(X, allo, "intraday", CN)
    _check_blocks(rows, tr)
    assert [t["lineage"] for t in tr][:2] == [act[0]["id"], act[1]["id"]]
    assert tr[1]["fill_ns"] > tr[0]["exit_ns"]
    rows, tr = rb.setup_book(X, allo, "swing", CN)
    _check_blocks(rows, tr)
    assert any(r["lineage"] == act[1]["id"] and r["state"] == "equivalent_position_open" for r in rows)


def test_R_DUP_duplicate_of_already_filled_lineage():
    X = with_thesis(S.breakout_world())
    S.set_zone(X, 99.8, 100.1, strength=2)                     # equivalent level broken by the same candle
    allo = rb.recognize(X, "SYN")
    assert [o["status"] for o in allo] == ["active", "duplicate"] and allo[1]["duplicate_of"] == allo[0]["id"]
    for h in rb.HORIZONS:
        rows, tr = rb.setup_book(X, allo, h, CN)
        assert [t["lineage"] for t in tr] == [allo[0]["id"]]
        rec = [r for r in rows if r["lineage"] == allo[1]["id"]]
        assert len(rec) == 1 and rec[0]["category"] == "recognition" and rec[0]["duplicate_of"] == allo[0]["id"]


def test_R3_STOP_atr_expansion_cannot_revive_breached_reference():
    X = S.breakout_world(L={9: 97.94})                         # breach of 98.0 - 0.05 x ATR(1.0 at activation bar 8)
    ref = rb.swing_reference(X, 0, 11)
    assert ref["status"] == "protective_breach" and ref["protective_breach_bar"] == 9 and ref["stop"] == 97.95
    X["A"][9:] = 5.0                                           # a later ATR expansion (buffer 0.25 if recomputed)
    ref2 = rb.swing_reference(X, 0, 11)
    assert ref2["valid"] is False and ref2["stop"] == 97.95 and ref2["activation_atr"] == 1.0
    assert rb.select_stop(X, 10, 11) is None


def test_R3_STOP_validity_under_atr_contraction():
    X = S.breakout_world(L={9: 97.97})                         # above the fixed 97.95
    X["A"][9:] = 0.2                                           # recomputed buffer would give 97.99 (a breach)
    st = rb.select_stop(X, 10, 11)
    assert st["rule"] == "latest_intact" and st["stop"] == pytest.approx(97.95) and st["activation_atr"] == 1.0
    assert st["ref_id"] == "15m|6|8" and st["activation_ts"] == int(X["t15"][8])
    X["A"][8] = 0.2                                            # the activation ATR itself is small: 97.99 breached
    assert rb.swing_reference(X, 0, 11)["status"] == "protective_breach"


def test_R3_STOP_structural_invalidation_stays_binding():
    X = S.breakout_world(C={9: 97.98}, L={9: 97.97}, O={9: 98.9})
    ref = rb.swing_reference(X, 0, 11)
    assert ref["status"] == "structural_failure" and ref["structural_failure_bar"] == 9
    for a in (1.0, 5.0, 0.1):                                  # no ATR change can revive it
        X["A"][9:] = a
        assert rb.swing_reference(X, 0, 11)["valid"] is False
        assert rb.select_stop(X, 10, 11) is None
    p = rb.evaluate(X, opp(X)[0], 11)["plans"]
    assert p["intraday"]["reason"] == "stop_unassessable" and p["intraday"]["stop_ref_id"] is None


def test_R3_STOP_valid_older_leg_origin_fallback_records_superseded():
    X = S.breakout_world(L={2: 97.5, 9: 97.9}, C={9: 97.98})
    st = rb.select_stop(X, 10, 11)
    assert st["rule"] == "older_leg_origin" and st["px"] == 97.5 and st["valid"]
    assert st["superseded"][0]["rank"] == 0 and st["superseded"][0]["status"] in ("structural_failure",
                                                                                  "protective_breach")
    assert st["latest_failed_after_break"] is False             # failed before the break: no ambiguity
    p = rb.evaluate(X, opp(X)[0], 11)["plans"]["intraday"]
    assert p["stop_rule"] == "older_leg_origin" and p["stop_ref_id"] == st["ref_id"]


def test_R3_STOP_protected_activation_without_preactivation_contamination():
    # close below the level (98.4 < 98.5) and a low through its buffer at bar 8, before activation at bar 9
    X = _no_15m_stop(with_thesis(S.breakout_world(C={8: 98.4}, L={8: 98.3}), prot=98.5, frm=9))
    st = rb.protected_stop(X, 11)
    assert st is not None and st["activation_bar"] == 9 and st["activation_ts"] == int(X["t15"][9])
    assert st["ref_id"] == "1h_protected|7" and st["stop"] == pytest.approx(98.45) and st["activation_atr"] == 1.0
    X["A"][10:] = 0.1                                          # buffer fixed at activation, not recomputed
    assert rb.protected_stop(X, 11)["stop"] == pytest.approx(98.45)
    X = _no_15m_stop(with_thesis(S.breakout_world(L={10: 98.45}), prot=98.5, frm=9))   # breach after activation
    assert rb.protected_stop(X, 11) is None


def test_R3_STOP_no_substitution_after_economic_rejection():
    X = _econ_world()
    p = rb.evaluate(X, opp(X)[0], 11)["plans"]["swing"]
    assert p["reason"] == "economics_cost_gt_0p10R" and p["stop_ref_id"].startswith("15m|")
    assert rb.protected_stop(X, 11) is not None


# ---- section 8: accounting


def _acct_ctx(closes, lows=None):
    closes = np.asarray(closes, float)
    n = len(closes)
    lows = closes if lows is None else np.asarray(lows, float)
    t = np.arange(n) * MIN + 10**15
    return {"m": {"t": t, "open": closes.copy(), "high": closes.copy(), "low": lows, "close": closes}}


def test_R3_ACCT_simultaneous_unrealized_losses_two_instruments():
    import run_rb
    path = [100, 99, 98, 99, 100, 101, 101]
    ctxs = {("A", 1): _acct_ctx(path, np.array(path) - 0.5), ("B", 1): _acct_ctx(path, np.array(path) - 0.5)}
    tr = [{"sym": s, "d": 1, "e": 0, "x": 6, "fill": 100.0, "exit": 101.0, "why": "time", "planned_risk": 1.0,
           "max_entry_risk": 2.0} for s in ("A", "B")]
    eq = run_rb.portfolio_equity(tr, ctxs, CN)["planned_R"]
    assert eq["realized_drawdown"] == 0.0
    assert eq["chrono_minute_close_drawdown"] == pytest.approx(2 * 2.04)           # both marked at 98 together
    assert eq["approx_adverse_intraminute_drawdown"] == pytest.approx(2 * 2.54)
    approx = run_rb._marked_dd(np.array([0.96, 0.96]), np.array([2.04, 2.04]))
    assert approx < eq["chrono_minute_close_drawdown"]                             # the approximation understates
    assert run_rb.portfolio_equity(tr, ctxs, CN)["max_entry_R"]["chrono_minute_close_drawdown"] == pytest.approx(2.04)


def test_R3_ACCT_chronological_order_not_exit_order():
    import run_rb
    ctxs = {("A", 1): _acct_ctx([100, 100, 100, 100, 100, 100, 102, 102]),
            ("B", 1): _acct_ctx([100, 100, 99, 98, 98, 98, 98, 98])}
    tA = {"sym": "A", "d": 1, "e": 0, "x": 7, "fill": 100.0, "exit": 102.0, "why": "time", "planned_risk": 1.0,
          "max_entry_risk": 1.0}
    tB = {"sym": "B", "d": 1, "e": 1, "x": 4, "fill": 100.0, "exit": 98.0, "why": "time", "planned_risk": 1.0,
          "max_entry_risk": 1.0}
    a = run_rb.portfolio_equity([tA, tB], ctxs, CN)["planned_R"]
    b = run_rb.portfolio_equity([tB, tA], ctxs, CN)["planned_R"]
    assert a == b                                              # list order is irrelevant: actual times decide
    assert a["final"] == pytest.approx(2 - 0.04 - 2 - 0.04)
    assert a["chrono_minute_close_drawdown"] == pytest.approx(2.08)


def test_R3_ACCT_max_entry_risk_weighting():
    X = with_thesis(S.breakout_world())
    t = book(X)[1][0]
    assert t["entry_risk_weight"] == pytest.approx((t["fill"] - t["stop"]) / (t["plan_cap"] - t["stop"]))
    assert t["max_entry_risk"] == pytest.approx(t["plan_cap"] - t["stop"])
    assert t["net_exposure_R"] == pytest.approx((t["exit"] - t["fill"] - 0.04) / t["max_entry_risk"])
    import run_rb
    df = pd.DataFrame([t, {**t, "fill_ns": t["fill_ns"] + 1, "exit_ns": t["exit_ns"] + 1}])
    ex = run_rb.exposure(df)
    assert ex["max_concurrent_positions"] == 2
    assert ex["max_concurrent_entry_risk_weight"] == pytest.approx(2 * t["entry_risk_weight"])
    assert ex["max_concurrent_actual_risk_planned_R"] == pytest.approx(2 * t["actual_risk"] / t["planned_risk"])


# ---- section 9: excursions


def test_R3_EXC_target_trade_through_bounds():
    m = {"high": np.array([100.2, 100.5, 108.0]), "low": np.array([99.9, 100.0, 99.0]),
         "open": np.array([100.0, 100.3, 100.6])}
    ex = rb.excursions(m, 0, 2, "target", 100.0, 99.0, 101.0, 1.0, through=101.01)
    assert ex["mfe_R_lo"] == pytest.approx(1.01) and ex["mfe_R_hi"] == pytest.approx(1.01)   # 108 is after the exit
    assert ex["mae_R_lo"] == pytest.approx(0.1) and ex["mae_R_hi"] == pytest.approx(1.0)     # exit-minute low: bound
    ex = rb.excursions(m, 0, 2, "time", 100.0, 99.0, 101.0, 1.0)                              # opening exit: exact
    assert ex["excursion_exact"] and ex["mfe_R_hi"] == pytest.approx(0.6) and ex["mae_R_hi"] == pytest.approx(0.1)
    ex = rb.excursions(m, 0, 2, "stop", 100.0, 99.0, 101.0, 1.0)
    assert ex["mae_R_lo"] == ex["mae_R_hi"] == pytest.approx(1.0) and ex["mfe_R_hi"] == pytest.approx(8.0)
    assert ex["mfe_R_lo"] == pytest.approx(0.5) and not ex["excursion_exact"]


# ---- section 10: unsuccessful diagnostics


def test_R3_DIAG_unsuccessful_rows_complete():
    X = S.breakout_world()
    S.set_zone(X, 102.0, 102.5, strength=2)                    # obstacle inside 1R: temporary rejection
    rows, _ = book(X)
    r = [r for r in rows if r["category"] == "temporary_rejection"][0]
    need = ["lineage", "k", "q", "t", "t_recognized", "level", "plan_stop_source", "plan_stop_ref_id",
            "plan_stop_activation_ts", "plan_stop_activation_atr", "plan_stop", "plan_anchor", "plan_target", "plan_cap",
            "plan_cap_binding", "plan_obstacle", "plan_obstacle_room_R", "plan_max_entry_risk", "plan_planned_RR",
            "plan_RR_at_cap", "plan_est_cost_R", "plan_economics_ok", "plan_horizon_issue", "close", "confirm_loc",
            "break_body", "attempts_before", "previous_rejection", "previous_cancellation", "state"]
    for k in need:
        assert k in r, k
    assert r["plan_obstacle"] == 102.0 and r["plan_stop_ref_id"] == "15m|6|8" and r["t_recognized"] == int(X["t15"][10])
    assert any(k.startswith("ema") for k in r)
    X = _no_15m_stop(S.breakout_world())
    r = book(X)[0][0]
    assert r["state"] == "stop_unassessable"
    assert all(r[f"plan_{k}"] is None for k in ("stop_source", "stop_ref_id", "stop", "target", "cap", "obstacle"))
    X = S.breakout_world(O={12: 102.5})                        # arrival above the cap: cancellation with arrival
    rows, tr = book(X)
    c = [r for r in rows if r["category"] == "cancellation"]
    assert c and c[0]["arrival_open"] is not None and c[0]["plan_cap"] is not None


# ---- section 11: benchmark


def test_R3_BENCH_missing_keys_and_wrong_checksum_rejected(tmp_path):
    import run_rb
    keys = json.loads((ROOT / "spec.json").read_text())["benchmark"]["required_keys"]
    p = tmp_path / "r.json"
    p.write_text(json.dumps({k: 1 for k in keys[:-1]}))
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    with pytest.raises(run_rb.BenchmarkError, match="missing"):
        run_rb.load_benchmark(p, sha, keys)
    p.write_text(json.dumps({k: 1 for k in keys}))
    with pytest.raises(run_rb.BenchmarkError, match="checksum"):
        run_rb.load_benchmark(p, sha, keys)
    ok = run_rb.load_benchmark(p, hashlib.sha256(p.read_bytes()).hexdigest(), keys)
    assert ok["sha256_verified"] and set(ok["results"]) == set(keys)
    with pytest.raises(run_rb.BenchmarkError):                 # the pipeline aborts before writing any summary
        run_rb.run_pipeline({}, CN, tmp_path / "o", (p, "0" * 64, keys))
    assert not (tmp_path / "o" / "summary.json").exists()


def test_R3_BENCH_spec_pins_frozen_capped_results():
    sp = json.loads((ROOT / "spec.json").read_text())["benchmark"]
    assert sp["sha256"] == "ee0b24bf446372ec4d5388c8dbfbd2ca0f5b47a5130f427ecd7d6d951ba883e3"
    assert len(sp["required_keys"]) == 16 and (ROOT / sp["results_path"]).is_file()


def test_R3_BENCH_paired_management_reporting():
    import run_rb
    rng = np.random.default_rng(1)
    n = 60
    fx = pd.DataFrame({"sym": rng.choice(["A", "B"], n), "d": rng.choice([1, -1], n),
                       "horizon": rng.choice(["intraday", "swing"], n),
                       "fill_ns": (pd.Timestamp("2030-01-07", tz="UTC").value + np.arange(n) * 86400 * 10**9),
                       "benchmark_net_R": rng.normal(0, 1, n)})
    fx["structural_net_R"] = fx["benchmark_net_R"] + 0.5
    c = run_rb.paired_comparison(fx)
    assert c["overall"]["n"] == n and c["overall"]["diff_mean"] == pytest.approx(0.5)
    lo, hi = c["overall"]["diff_ci95_week_block"]
    assert lo == pytest.approx(0.5) and hi == pytest.approx(0.5)
    assert set(c["by_instrument"]) == {"A", "B"} and set(c["by_direction"]) == {"1", "-1"}
    assert set(c["by_horizon"]) == {"intraday", "swing"}
    assert sum(v["n"] for v in c["by_instrument"].values()) == n and "no individual-rule causality" in c["note"]


# ---- section 12: assembly checks on malformed synthetic contexts
B = (S.OPEN0 - 10**15, S.OPEN0 + 10**16)


def _ac(X):
    import assembly_check as AC
    return AC.ctx_checks(X, *B)


def test_R3_ASM_valid_synthetic_context_passes():
    X = S.breakout_world()
    assert _ac(X)["failures"] == []


def test_R3_ASM_incorrect_liquidation_deadline():
    X = S.breakout_world()
    X["m"]["flat"][1] += 1
    assert "flat_index_within_own_session" in _ac(X)["failures"]
    X = S.breakout_world()
    X["m"]["flat"][1] = X["m"]["flat"][0]                      # another session's deadline
    assert "flat_index_within_own_session" in _ac(X)["failures"]
    X = S.breakout_world()
    X["verify"]["flat_minutes"] = 10                           # not the approved offset
    assert "flat_offset_is_approved" in _ac(X)["failures"]


def test_R3_ASM_incorrect_session_membership():
    X = S.breakout_world()
    i = int(np.searchsorted(X["m"]["sid"], 1)) - 1             # last minute of session 0 assigned to session 1
    X["m"]["sid"][i] = 1
    assert "minutes_after_previous_session_close" in _ac(X)["failures"]
    X = S.breakout_world()
    X["sid15"][30] = 0
    f = _ac(X)["failures"]
    assert "sid15_monotone" in f and "sess15_maps_to_minute_session" in f


def test_R3_ASM_shortened_session_deadline():
    X = S.world(np.full(104, 100.0), early_close={1: 210})
    c = _ac(X)
    assert c["shortened_sessions"] == 1 and c["shortened_sessions_flat_ok"] is True
    assert c["flat_index_within_own_session"] is True
    m = X["m"]
    first1 = int(np.searchsorted(m["sid"], 1))
    m["flat"][1] = first1 + 385 - 1                            # a regular-session deadline for the shortened day
    c = _ac(X)
    assert c["shortened_sessions_flat_ok"] is False and "flat_index_within_own_session" in c["failures"]


def test_R3_ASM_incorrect_fractal_timing():
    X = S.breakout_world()
    e, cf, px = X["sup"]
    X["sup"] = (e, cf + 1, px)
    assert "fractal_sup_delay_exact" in _ac(X)["failures"]
    X = S.breakout_world()
    e, cf, px = X["fav"]
    X["fav"] = (e, cf, px + 0.1)
    assert "fractal_fav_price_is_extreme" in _ac(X)["failures"]


def _with_protected(X, frm=5, price=97.0):
    X["prot"][frm:] = price
    X["prot_id"][frm:] = 0
    X["verify"]["major"] = {"type": np.array([-1]), "price": np.array([price]), "c": np.array([X["t15"][frm - 1]]),
                            "e": np.array([X["start15"][frm - 2]])}
    X["verify"]["bos_bars"] = np.array([frm])
    return X


def test_R3_ASM_protected_origin_activation_and_id():
    X = _with_protected(S.breakout_world())
    c = _ac(X)
    assert c["failures"] == [] and c["protected_runs"] == 1
    X = _with_protected(S.breakout_world())
    X["verify"]["bos_bars"] = np.array([7])                    # activation without a BOS at that bar
    assert "protected_origin_activation_consistent" in _ac(X)["failures"]
    X = _with_protected(S.breakout_world())
    X["verify"]["major"]["c"] = np.array([X["t15"][20]])        # origin confirmed after it is exposed
    assert "protected_origin_activation_consistent" in _ac(X)["failures"]
    X = _with_protected(S.breakout_world())
    X["prot_id"][30] = -1                                      # id inconsistent with the level
    assert "protected_ids_consistent" in _ac(X)["failures"]


def test_R3_ASM_trendline_and_ema_causality():
    X = S.breakout_world()
    X["tl_proj"][20] = 100.0
    X["verify"]["tl_snapshot_time"][20] = X["t15"][20]          # snapshot at k, not k-1
    assert "trendline_prior_bar_causal" in _ac(X)["failures"]
    X["verify"]["tl_snapshot_time"][20] = X["t15"][19]
    assert "trendline_prior_bar_causal" not in _ac(X)["failures"]
    X = S.breakout_world()
    e = X["ema"]["1h"]
    e["avail"][9:] = True
    ends = X["h1_end"]
    e["src_end"][9:] = ends[np.searchsorted(ends, X["t15"][9:], "right") - 1]
    assert _ac(X)["failures"] == []
    e["src_end"][13] = ends[np.searchsorted(ends, X["t15"][13], "right")]   # a not-yet-completed candle
    assert "ema1h_completed_canonical_source" in _ac(X)["failures"]
    X = S.breakout_world()
    e = X["ema"]["1h"]
    e["avail"][9:] = True
    e["src_end"][9:] = ends[np.searchsorted(ends, X["t15"][9:], "right") - 1]
    e["cross"][12], e["new_event"][12], e["cross_ts"][12] = 1, True, e["src_end"][12]
    e["cross"][13], e["new_event"][13], e["cross_ts"][13] = 1, True, e["src_end"][12]
    f = _ac(X)["failures"]
    assert "ema1h_crossovers_unique" in f and "ema1h_events_consistent" in f
    X = S.breakout_world()
    X["al1h"][5] = 1                                           # engine alignment differs from the canonical EMA
    assert "al1h_equals_canonical_1h_ema" in _ac(X)["failures"]


def test_R3_ASM_unauthorized_timeframe_date_bounds_and_masks():
    import assembly_check as AC
    X = S.breakout_world()
    assert "within_authorized_dates" in AC.ctx_checks(X)["failures"]           # 2030 data vs dev 2016-2021 bounds
    X = S.breakout_world()
    X["verify"]["tf_end"]["4h"] = np.array([B[1] + 1])
    X["verify"]["tf_start"]["4h"] = np.array([B[1]])
    c = _ac(X)
    assert "within_authorized_dates" in c["failures"] and "tf_4h_end" in c["outside_authorized_dates"]
    X = S.breakout_world()
    X["mask"][30] = False                                      # part of a session masked
    f = _ac(X)["failures"]
    assert "mask_constant_within_session" in f and "sess_ok_matches_mask" in f
    X = S.breakout_world()
    X["H"][40] = X["C"][40] - 1                                # malformed OHLC
    assert "ohlc_15m_consistent" in _ac(X)["failures"]
    X = S.breakout_world()
    X["t15"][50] = X["t15"][49]                                # timestamps not strictly ordered
    assert "t15_strictly_increasing" in _ac(X)["failures"]
    X = S.breakout_world()
    X["A"][20] = -1.0
    assert "atr_positive_where_finite" in _ac(X)["failures"]


def test_R3_ASM_preflight_scope_and_fresh_cache(tmp_path):
    import assembly_check as AC
    dev = tmp_path / "dev"
    (dev / "data/cache/lab5").mkdir(parents=True)
    with pytest.raises(AC.PreflightError, match="instrument"):
        AC.preflight(dev, tmp_path / "c", ("SPY", "QQQ", "IWM", "DIA"))
    for s in ("SPY", "QQQ", "IWM"):
        for y in range(2016, 2022):
            (dev / f"data/cache/lab5/{s}_sip_split_1m_{y}.csv.gz").write_bytes(b"")
    (dev / "data/cache/lab5/SPY_sip_split_1m_2022.csv.gz").write_bytes(b"")
    with pytest.raises(AC.PreflightError, match="unexpected"):
        AC.preflight(dev, tmp_path / "c", AC.SYMS)
    (dev / "data/cache/lab5/SPY_sip_split_1m_2022.csv.gz").unlink()
    (tmp_path / "c").mkdir()
    (tmp_path / "c/SPY.pkl").write_bytes(b"x")
    with pytest.raises(AC.PreflightError, match="fresh"):
        AC.preflight(dev, tmp_path / "c", AC.SYMS)


def _hist_env(tmp_path, monkeypatch, ctx_fn=None, dirty=False, pre_fail=None):
    import run_rb
    import assembly_check as AC
    monkeypatch.setattr(run_rb, "git_state", lambda: ("abc123", ["?? x"] if dirty else []))

    def fake_pre(dev, cache, syms):
        if pre_fail:
            raise AC.PreflightError(pre_fail)
        return {"instruments": list(syms), "files_verified": 18, "cache_fresh": True}
    monkeypatch.setattr(AC, "preflight", fake_pre)
    monkeypatch.setattr(AC, "DEV_LO", S.OPEN0 - 10**15)
    monkeypatch.setattr(AC, "DEV_HI", S.OPEN0 + 10**16)

    def fake_inputs(dev, cache):
        Path(cache).mkdir(parents=True, exist_ok=True)
        (Path(cache) / "SPY.pkl").write_bytes(b"x")                    # what the loader would leave behind
        X = S.breakout_world(sym="SPY") if ctx_fn is None else ctx_fn()
        return {("SPY", 1): X}, []
    monkeypatch.setattr(run_rb, "historical_inputs", fake_inputs)
    return run_rb


def _argv(tmp_path, out="h"):
    return ["--historical", str(tmp_path / out), "--authorized-by", "owner", "--dev", str(tmp_path / "dev"),
            "--cache", str(tmp_path / "cache")]


def test_R4_HIST_complete_run_records_provenance_and_deletes_cache(tmp_path, monkeypatch):
    run_rb = _hist_env(tmp_path, monkeypatch)
    assert run_rb.main(_argv(tmp_path)) == 0
    out = tmp_path / "h"
    prov = json.loads((out / "provenance.json").read_text())
    assert prov["implementation_commit"] == "abc123" and prov["authorized_by"] == "owner"
    assert prov["spec"]["spec_sha256"] == hashlib.sha256((ROOT / "spec.json").read_bytes()).hexdigest()
    assert prov["benchmark_sha256"].startswith("ee0b24bf") and prov["benchmark_keys_verified"] == 16
    assert len(prov["input_sha256"]) == 18 and prov["context_invariants"]["SPY_+1"]["failures"] == []
    assert not (tmp_path / "cache").exists()                            # temporary cache deleted
    sums = (out / "SHA256SUMS").read_text().split("\n")
    assert any(l.endswith("  summary.json") for l in sums) and any(l.endswith("  provenance.json") for l in sums)
    for l in filter(None, sums):
        h, f = l.split("  ")
        assert hashlib.sha256((out / f).read_bytes()).hexdigest() == h
    s = json.loads((out / "summary.json").read_text())
    assert "portfolio_benchmark_management" in s["books"]
    with pytest.raises(run_rb.SafeguardError, match="already exists"):  # previous evidence cannot be overwritten
        run_rb.main(_argv(tmp_path))


def test_R4_HIST_aborts_before_data_on_each_failed_safeguard(tmp_path, monkeypatch):
    import assembly_check as AC
    run_rb = _hist_env(tmp_path, monkeypatch, dirty=True)
    with pytest.raises(run_rb.SafeguardError, match="not clean"):
        run_rb.main(_argv(tmp_path))
    run_rb = _hist_env(tmp_path, monkeypatch, pre_fail="cache not empty: a fresh cache is required")
    with pytest.raises(AC.PreflightError):
        run_rb.main(_argv(tmp_path))
    sp = run_rb.spec()
    monkeypatch.setattr(run_rb, "spec", lambda: {**sp, "benchmark": {**sp["benchmark"], "sha256": "0" * 64}})
    run_rb = _hist_env(tmp_path, monkeypatch)
    with pytest.raises(run_rb.SafeguardError, match="checksum"):
        run_rb.main(_argv(tmp_path))
    monkeypatch.setattr(run_rb, "spec", lambda: sp)
    with pytest.raises(run_rb.SafeguardError, match="required"):
        run_rb.main(["--historical", str(tmp_path / "h"), "--authorized-by", "owner"])
    assert not (tmp_path / "h").exists() and not (tmp_path / "cache").exists()   # no data was loaded


def test_R4_HIST_spec_record_mismatch_aborts(tmp_path):
    import run_rb
    for f in ("spec.json", "spec_rev4.sha256"):
        (tmp_path / f).write_bytes((ROOT / f).read_bytes())
    assert run_rb.verify_spec_record(tmp_path)["record"] == "spec_rev4.sha256"
    (tmp_path / "spec.json").write_text((ROOT / "spec.json").read_text().replace('"seed": 20261210', '"seed": 1'))
    with pytest.raises(run_rb.SafeguardError, match="does not match"):
        run_rb.verify_spec_record(tmp_path)


def test_R4_HIST_context_invariant_failure_aborts_and_deletes_cache(tmp_path, monkeypatch):
    def bad():
        X = S.breakout_world(sym="SPY")
        X["verify"]["tf_end"]["4h"] = np.array([S.OPEN0 + 10**17])     # outside the authorized dates
        X["verify"]["tf_start"]["4h"] = np.array([S.OPEN0])
        return X
    run_rb = _hist_env(tmp_path, monkeypatch, ctx_fn=bad)
    with pytest.raises(run_rb.SafeguardError, match="within_authorized_dates"):
        run_rb.main(_argv(tmp_path))
    assert not (tmp_path / "cache").exists() and not (tmp_path / "h" / "summary.json").exists()


def test_R4_STOP_a_r3_1_older_reference_after_latest_fails_post_break():
    """Owner decision (A-R3-1): if the latest reference fails after the break, a valid older leg-origin reference
    stays eligible pre-entry, the lifecycle permitting; the subgroup flag is set and economics still apply."""
    X = S.breakout_world(L={2: 97.5, 6: 98.0, 9: 98.6})
    X["sup"] = (np.array([2, 6]), np.array([4, 8]), np.array([97.5, 98.0]))
    X["C"][11], X["L"][11], X["O"][11], X["H"][11] = 100.9, 97.9, 100.5, 101.0    # latest 98.0 breached at q=11 > k
    st = rb.select_stop(X, 10, 11)
    assert st["rule"] == "older_leg_origin" and st["px"] == 97.5 and st["latest_failed_after_break"] is True
    assert st["superseded"][0]["failure_bar"] == 11
    p = rb.evaluate(X, opp(X)[0], 11)["plans"]["intraday"]
    assert p["stop_latest_failed_after_break"] is True and p["stop_rule"] == "older_leg_origin"
    assert p["status"] in ("ok", "temporary_rejection")                 # economics/obstacles still decide


def test_R4_ACCT_approximate_intraminute_label():
    import run_rb
    eq = run_rb.portfolio_equity([], {}, CN)
    for u in ("planned_R", "max_entry_R"):
        assert set(eq[u]) >= {"realized_drawdown", "chrono_minute_close_drawdown", "approx_adverse_intraminute_drawdown"}
    assert "not a guaranteed worst case" in run_rb.portfolio_equity.__doc__.replace("\n", " ").replace("  ", " ") or \
        "NOT a guaranteed worst case" in run_rb.portfolio_equity.__doc__


def test_R4_ANALYSIS_on_synthetic_run(tmp_path):
    import run_rb
    import analyze_hist as AH
    out = tmp_path / "syn"
    assert run_rb.main(["--synthetic", str(out)]) == 0
    assert AH.main([str(out)]) == 0
    r = json.loads((out / "analysis.json").read_text())
    assert set(r["books"]) == {"setup_intraday", "setup_swing", "portfolio", "portfolio_benchmark_management"}
    f = r["books"]["portfolio"]["funnel"]
    assert f["filled"] == r["books"]["portfolio"]["performance"]["n"] and f["retest_transitions"] > 0
    assert f["implied_min_planned_risk_usd"] == pytest.approx(0.80)
    c1 = r["comparison_1_frozen_benchmark"]
    assert c1["benchmark_portfolio_immediate_breakout"]["n"] == 136                 # fam A immediate, frozen
    assert c1["files"]["capped_entry_025R_portfolio_trades.csv.gz"]
    m = r["books"]["setup_intraday"]["management"]
    assert m["comparison_2_benchmark_management_identical_fills"]["n"] == \
        m["comparison_3_structural_management_identical_fills"]["n"] == r["books"]["setup_intraday"]["performance"]["n"]
    crit = r["criteria"]
    assert {"portfolio_fills_ge_150", "SPY_fills_ge_30", "QQQ_fills_ge_30", "positive_stressed_expectancy",
            "ci95_lower_bound_above_zero", "profit_factor_ge_1p20", "drawdown_le_15R", "profitable_years_ge_4_of_6",
            "SPY_positive_individually", "QQQ_positive_individually"} <= set(crit)
    assert crit["all_pass"] is False                                                  # synthetic: no credibility
    assert "Credibility criteria" in (out / "HISTORICAL_REPORT.md").read_text()
    for l in filter(None, (out / "SHA256SUMS").read_text().split("\n")):
        h, fn = l.split("  ")
        assert hashlib.sha256((out / fn).read_bytes()).hexdigest() == h


# @@APPEND
