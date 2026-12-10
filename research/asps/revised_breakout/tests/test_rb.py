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
import synth as S
from synth import CN, MIN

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
    assert t["q"] == 11 and t["stop_rule"] == "latest_intact" and t["stop_point"] == 98.0
    assert t["stop"] == pytest.approx(97.95) and t["anchor"] == pytest.approx(100.92)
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
    X = S.breakout_world(C={11: 100.3, 12: 99.9, 13: 99.95, 14: 100.5},
                         O={11: 100.4, 12: 100.2, 13: 99.9, 14: 99.95}, H={11: 100.5, 14: 100.6},
                         L={11: 100.2, 12: 99.85, 13: 99.85, 14: 99.9})
    allo = rb.recognize(X)
    assert [o["status"] for o in allo] == ["active", "duplicate"]
    assert allo[1]["duplicate_of"] == allo[0]["id"]


def test_R_DUP_rebreak_after_invalidation_new_lineage():
    """OD-10: an invalidated, unfilled opportunity does not suppress a genuinely new breakout."""
    C = {11: 100.3, 12: 99.7, 13: 99.9, 14: 100.5}
    X = S.breakout_world(C=C, O={11: 100.4, 12: 100.2, 13: 99.7, 14: 99.9}, H={11: 100.5, 14: 100.6},
                         L={11: 100.3, 12: 99.6, 13: 99.6, 14: 99.85})
    allo = rb.recognize(X)
    assert [o["status"] for o in allo] == ["active", "active"]
    assert allo[0]["end"] == "invalidated" and allo[0]["invalidated_at"] == 12
    assert allo[1]["rebreak_of"] == allo[0]["id"] and allo[1]["k"] == 14 and allo[1]["id"] != allo[0]["id"]


def test_R_DUP_rebreak_needs_full_buffered_cross():
    X = S.breakout_world(after=99.9, C={11: 100.3, 12: 99.7, 13: 99.9, 14: 100.1},
                         O={11: 100.4, 12: 100.2, 13: 99.7, 14: 99.9}, H={11: 100.5, 14: 100.2},
                         L={11: 100.3, 12: 99.6, 13: 99.6, 14: 99.85})
    assert len(rb.recognize(X)) == 1


def test_R_DUP_rebreak_after_fill_suppressed_one_fill_per_lineage():
    # first lineage fills at q=11 then the level fails (invalidation at 13) and re-breaks at 15
    X = S.breakout_world(C={13: 99.7, 14: 99.9, 15: 100.5, 16: 100.9},
                         O={13: 100.4, 14: 99.7, 15: 99.9, 16: 100.5},
                         H={13: 100.45, 14: 99.95, 15: 100.7, 16: 101.0},
                         L={13: 99.6, 14: 99.6, 15: 99.85, 16: 100.45})
    allo = rb.recognize(X)
    assert allo[1]["rebreak_of"] == allo[0]["id"]
    rows, tr = rb.setup_book(X, allo, "intraday", CN)
    assert len(tr) == 1 and tr[0]["lineage"] == allo[0]["id"]
    assert any(r["state"] == "predecessor_filled" and r["lineage"] == allo[1]["id"] for r in rows)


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
    assert all(r["state"] == "not_confirmed" for r in book(X)[0])


def test_R_CONF_invalidation_ends_opportunity():
    X = S.breakout_world(C={11: 100.3, 12: 99.8, 13: 101.0}, O={11: 100.4, 12: 100.2, 13: 99.9},
                         H={11: 100.5, 13: 101.1}, L={11: 100.3, 12: 99.75, 13: 99.85})
    o = rb.recognize(X)[0]
    assert o["end"] == "invalidated" and o["b_last"] == 11
    assert book(X)[1] == []


def test_R_CONF_retest_transition_and_observation():
    # bar 12 retests (low within 0.25 ATR of the edge, close beyond) and also confirms: allowed (pre-j state)
    X = S.breakout_world(C={11: 100.4, 12: 100.8}, O={11: 100.5, 12: 100.3, 13: 100.7}, H={11: 100.55, 12: 100.9},
                         L={11: 100.35, 12: 100.1})
    o = rb.recognize(X)[0]
    assert o["end"] == "retest_transition" and o["first_retest"] == 12 and o["b_last"] == 12
    rows, tr = book(X)
    assert tr[0]["q"] == 12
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
    X = S.breakout_world()
    X["mask"][11] = False
    assert book(X)[0][0]["state"] == "masked_session"


def test_R_MASK_reserved_sessions_never_traded():
    """model.confirmed: a masked breakout bar, row bar (q-1) or decision bar gives no decision."""
    X = S.breakout_world()
    X["mask"][10] = False
    rows, tr = book(X)
    assert tr == [] and all(r["state"] == "masked_session" for r in rows)
    X = S.breakout_world()
    X["mask"][11] = False                                      # q=11 masked; q=12 has the masked row bar 11
    rows, tr = book(X)
    assert [r["state"] for r in rows[:2]] == ["masked_session", "masked_session"] and tr[0]["q"] == 13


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
    X["zones"] = [np.zeros((0, 4)) for _ in X["zones"]]
    S.set_zone(X, 99.5, 100.0, strength=5)
    b = book(X)
    strip = lambda rows: [{k: v for k, v in r.items() if k != "diag_points"} for r in rows]
    assert strip(a[0]) == strip(b[0])
    assert [t["fill"] for t in a[1]] == [t["fill"] for t in b[1]]
    assert a[1][0]["diag_points"] != b[1][0]["diag_points"]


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
    st = rb.select_stop(X, 10, 11)
    assert st["rule"] == "unassessable"
    rows, tr = book(X)
    assert rows[0]["state"] == "stop_unassessable" and tr == []


def test_R_STOP_older_swing_must_be_leg_origin():
    # older swing 98.2 (bar 2) is intact but not the leg origin: bar 4 printed 98.17 (not a breach of 98.15)
    X = S.breakout_world(L={2: 98.2, 4: 98.17, 6: 98.5, 9: 98.3}, C={9: 98.4})
    X["sup"] = (np.array([2, 6]), np.array([4, 8]), np.array([98.2, 98.5]))
    assert rb.select_stop(X, 10, 11)["rule"] == "unassessable"
    X["L"][4] = 98.7                                           # now the leg origin: selected
    st = rb.select_stop(X, 10, 11)
    assert st["rule"] == "older_leg_origin" and st["px"] == 98.2


def test_R_STOP_no_breakout_candle_fallback_and_window():
    X = S.breakout_world(L={6: 98.7})                          # no fractal low at all
    assert rb.select_stop(X, 10, 11)["stop"] is None
    C, H, L, O = S.base_breakout(n=104)
    L[6] = 98.7
    L[40 - 27] = 97.0                                          # swing 27 bars before a break at 40: outside
    X = S.world(np.r_[C[:10].repeat(1), np.full(30, 99.0), C[10:74]], sessions=4)
    assert rb.select_stop(X, 40, 41)["stop"] is None


def test_R_STOP_only_swings_confirmed_by_k():
    X = S.breakout_world()
    X["sup"] = (np.array([9]), np.array([11]), np.array([98.9]))   # confirmed after the break
    assert rb.select_stop(X, 10, 11)["rule"] == "unassessable"


def test_R_STOP_deterministic_selection_order():
    X = S.breakout_world()
    X["sup"] = (np.array([3, 6]), np.array([5, 8]), np.array([98.0, 98.0]))
    a = rb.select_stop(X, 10, 11)
    b = rb.select_stop(copy.deepcopy(X), 10, 11)
    assert a == b and a["ext"] == 6


# ============================================================ plan (R-PLAN, OD-8, OD-9, OD-12)
def test_R_PLAN_cap_equals_anchor_C1():
    p = rb.plan(S.breakout_world(), 11, 97.95)
    assert p["cap"] == pytest.approx(p["anchor"]) and p["cap_binding"] == "rr_ge_1"
    assert p["caps"]["entry_allowance"] > p["cap"]
    assert p["max_entry_risk"] == pytest.approx(p["rho"]) and p["RR_at_cap"] == pytest.approx(1.0)


@pytest.mark.parametrize("seed", range(5))
def test_R_PLAN_actual_rr_ge_1_for_any_fill_at_or_under_cap(seed):
    rng = np.random.default_rng(seed)
    X = S.breakout_world()
    for _ in range(200):
        stop = 100.9 - rng.uniform(0.85, 5)
        p = rb.plan(X, 11, stop)
        fill = p["cap"] - rng.uniform(0, 1) * (p["cap"] - stop) * 0.99
        assert (p["target"] - fill) / (fill - stop) >= 1 - 1e-9


def test_R_PLAN_obstacle_inside_1R_rejects_equality_passes():
    X = S.breakout_world()
    S.set_zone(X, 102.0, 102.5, strength=2)
    assert book(X)[0][0]["state"] == "significant_obstacle_inside_1R"
    X = S.breakout_world()
    T = rb.plan(X, 11, 97.95)["target"]
    S.set_zone(X, T, T + 0.5, strength=2)
    assert book(X)[1][0]["q"] == 11


def test_R_PLAN_ordinary_fractals_and_weak_zones_do_not_block():
    X = S.breakout_world()
    S.set_zone(X, 102.0, 102.5, strength=1)                    # not significant
    X["fav"] = (np.array([9]), np.array([11]), np.array([101.5]))   # an ordinary 15m fractal high ahead
    assert book(X)[1][0]["q"] == 11


def test_R_PLAN_open_space_permitted_destination_not_target():
    X = S.breakout_world()
    p = rb.plan(X, 11, 97.95)
    assert p["dest_intraday"] is None and p["target"] == pytest.approx(p["anchor"] + p["rho"])
    S.set_zone(X, 110.0, 111.0)
    p = rb.plan(X, 11, 97.95)
    assert p["dest_swing"] == 110.0 and p["target"] == pytest.approx(p["anchor"] + p["rho"])


def test_R_PLAN_horizon_sources_and_4h_obstacle():
    X = S.breakout_world()
    S.set_zone(X, 106.0, 106.5, strength=2, bits=2)            # 4H-only: not an intraday destination
    p = rb.plan(X, 11, 97.95)
    assert p["dest_intraday"] is None and p["dest_swing"] == 106.0
    S.set_zone(X, 103.0, 103.2, strength=2, bits=2)            # but a 4H-only zone inside 1R is an obstacle
    assert rb.plan(X, 11, 97.95)["obstacle_ok"] is False


def test_R_PLAN_economics_boundary():
    X = S.breakout_world()
    close = X["C"][11]
    ok = rb.plan(X, 11, close + 0.02 - 0.80)
    bad = rb.plan(X, 11, close + 0.02 - 0.79)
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
    assert a["quantity"] == 1 and b["quantity"] == 2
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
    assert any(r["sym"] == "C" and r["q"] == 11 and r["state"] == "capacity_blocked" for r in rows)
    late = [t for t in tr if t["sym"] == "C"]                   # C may fill only once capacity frees
    assert all(t["fill_ns"] > max(f["exit_ns"] for f in first) for t in late)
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
    X = S.breakout_world(O={12: 101.0})                       # arrival open above the cap
    X["m"]["open"][np.searchsorted(X["m"]["t"], X["t15"][11] + MIN)] = 100.95
    rows, tr = _pf([X])
    assert rows[0]["state"] == "cancelled_above_cap" and tr == []
    assert "stale_arm_no_material_rearm" in {r["state"] for r in rows[1:]}
    assert not any("arrival_open" in r for r in rows[1:])     # no second order without a material rearm


# ============================================================ exits (R-EXIT, OD-1, OD-13, OD-14)
def test_R_EXIT_deadline_label_intraday():
    t = book(S.breakout_world())[1][0]
    assert t["why"] == "deadline" and t["sched_info"] is None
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
    e = np.searchsorted(m["t"], X["t15"][11] + MIN)
    m["low"][e] = 97.9
    assert book(X)[1][0]["why"] == "stop"
    X = S.breakout_world()
    m = X["m"]
    T = rb.plan(X, 11, 97.95)["target"]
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
    # favourable pivot then failed expansion then supporting break, all while the position is open
    X["MT"]["15m"]["fav"] = np.array([14])
    X["MT"]["15m"]["sup"] = np.array([12])
    X["MT"]["15m"]["H"] = X["H"].copy()
    X["MT"]["15m"]["H"][14] = 101.5
    X["MT"]["15m"]["H"][17] = 101.6
    X["MT"]["15m"]["C"] = X["C"].copy()
    X["MT"]["15m"]["C"][17] = 101.2
    X["MT"]["15m"]["C"][18] = 100.7
    X["MT"]["15m"]["L"] = X["L"].copy()
    X["MT"]["15m"]["L"][12] = 100.75
    tr = book(with_thesis(X), "swing")[1][0]
    kinds = [k for k, _ in tr["deterioration_events"]]
    assert "failed_expansion_warning" in kinds and "supporting_break" in kinds
    assert tr["why"] == "deadline"


def test_R_DET_warning_resets_on_close_beyond_F():
    MT = {"end": np.arange(1, 21) * 15 * MIN, "start": np.arange(0, 20) * 15 * MIN,
          "H": np.full(20, 100.0), "L": np.full(20, 99.0), "C": np.full(20, 99.5), "fav": np.array([3]),
          "sup": np.array([1])}
    MT["H"][3] = 101.0
    MT["H"][7], MT["C"][7] = 101.1, 100.8                       # failed expansion
    MT["C"][9] = 101.2                                          # reset: close beyond F
    MT["C"][11] = 98.0                                          # below the supporting pivot: no warning active
    ev = rb.det_log(MT, 0, int(MT["end"][-1]))
    assert [k for k, _ in ev] == ["failed_expansion_warning", "warning_reset"]


def test_R_EXIT_no_post_exit_excursion():
    X = S.breakout_world()
    m = X["m"]
    e = np.searchsorted(m["t"], X["t15"][11] + MIN)
    m["low"][e + 30] = 97.0
    a = book(X)[1][0]
    m["high"][e + 31:] = 200.0
    m["low"][e + 31:] = 1.0
    b = book(X)[1][0]
    assert (a["mfe_R"], a["mae_R"], a["exit"]) == (b["mfe_R"], b["mae_R"], b["exit"])
    assert a["mae_R"] == pytest.approx((a["fill"] - 97.95) / a["rho"])


def test_R_EXIT_intrabar_target_excludes_unordered_low():
    X = S.breakout_world()
    m = X["m"]
    e = np.searchsorted(m["t"], X["t15"][11] + MIN)
    T = rb.plan(X, 11, 97.95)["target"]
    m["high"][e + 3] = T + 0.02
    m["low"][e + 3] = 98.5
    t = book(X)[1][0]
    assert t["why"] == "target" and t["mae_R"] < (t["fill"] - 98.5) / t["rho"]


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
    assert t["net_R_stress"] == pytest.approx(t["gross_R"] - 0.04 / t["rho"])
    assert t["net_R_base"] == pytest.approx(t["gross_R"] - 0.02 / t["rho"])
    assert t["net_exposure_R"] == pytest.approx((t["exit"] - t["fill"] - 0.04) / t["max_entry_risk"])
    assert t["exit"] == pytest.approx(float(m["open"][t["x"]]) - 0.02)


def test_R_ACC_max_permissible_entry_risk():
    t = book(S.breakout_world())[1][0]
    assert t["max_entry_risk"] == pytest.approx(t["cap"] - t["stop"]) and t["actual_risk"] <= t["max_entry_risk"] + 1e-12


# ============================================================ comparisons (R-CMP)
def test_R_CMP_same_entry_benchmark_vs_structural():
    X = with_thesis(S.breakout_world(), prot=100.5)
    X["al15"][14] = -1
    j = int(np.flatnonzero(X["h1_end"] == X["t15"][19])[0])
    X["h1_C"][j] = 100.45
    tr = book(X)[1]
    cmp_ = rb.same_entry_comparison(X, tr, CN)[0]
    assert cmp_["fill"] == tr[0]["fill"] and cmp_["fill_ns"] == tr[0]["fill_ns"]
    assert cmp_["benchmark_mgmt"]["why"] == "ema_al15_exit"
    assert cmp_["structural_mgmt"]["why"] == "protected_1h_invalidation"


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
    X["st1h"][:] = rng.choice([1, 0, -1], n)
    X["al1h"][:] = rng.choice([1, 0, -1], n)
    X["prot"][:] = np.where(rng.random(n) < 0.6, C - rng.uniform(0.5, 3, n), np.nan)
    return X


def _trunc(X, cut):
    Y = {}
    for k, v in X.items():
        if isinstance(v, np.ndarray) and len(v) == len(X["C"]):
            Y[k] = v[:cut].copy()
        elif k == "zones":
            Y[k] = v[:cut]
        elif k == "sup":
            keep = v[1] < cut
            Y[k] = tuple(a[keep] for a in v)
        elif k == "ema":
            Y[k] = {tf: {kk: vv[:cut] for kk, vv in d.items()} for tf, d in v.items()}
        else:
            Y[k] = v
    return Y


@pytest.mark.parametrize("seed", range(6))
def test_R_CAUSAL_truncated_equals_extended(seed):
    X = _random_world(seed)
    full = {}
    for o in rb.recognize(X, "S"):
        for q in rb.decision_bars(X, o):
            r = rb.evaluate(X, o, q)
            full[(o["id"], q)] = (r["confirmed"], r["pre_plan_reason"], r["plan_reason"], r["stop_point"],
                                  r["swing_thesis"], None if r["plan"] is None else r["plan"]["cap"])
    n = len(X["C"])
    checked = 0
    for cut in range(40, n, 23):
        Y = _trunc(X, cut)
        for o in rb.recognize(Y, "S"):
            for q in rb.decision_bars(Y, o):
                r = rb.evaluate(Y, o, q)
                key = (o["id"], q)
                if key in full:
                    assert full[key] == (r["confirmed"], r["pre_plan_reason"], r["plan_reason"], r["stop_point"],
                                         r["swing_thesis"], None if r["plan"] is None else r["plan"]["cap"])
                    checked += 1
                else:   # only absent from the full run if the full lifecycle ended earlier: impossible
                    pytest.fail(f"decision {key} exists only in the truncated run")
    assert checked > 0


@pytest.mark.parametrize("seed", range(4))
def test_R_CAUSAL_exit_uses_no_minute_after_the_exit(seed):
    X = _random_world(seed)
    for key in ("st1h",):
        X[key][:] = 1
    rows, tr = rb.setup_book(X, rb.recognize(X, "S"), "swing", CN)
    for t in tr:
        Y = copy.deepcopy(X)
        x = t["x"]
        Y["m"]["open"][x + 1:] += 50
        Y["m"]["high"][x + 1:] += 50
        Y["m"]["low"][x + 1:] -= 50
        r = [z for z in rb.setup_book(Y, rb.recognize(Y, "S"), "swing", CN)[1] if z["lineage"] == t["lineage"]][0]
        assert (r["x"], r["exit"], r["mfe_R"], r["mae_R"]) == (t["x"], t["exit"], t["mfe_R"], t["mae_R"])


def test_R_DETERMINISM_repeat_runs_identical():
    a = rb.setup_book(_random_world(9), rb.recognize(_random_world(9), "S"), "intraday", CN)
    b = rb.setup_book(_random_world(9), rb.recognize(_random_world(9), "S"), "intraday", CN)
    assert json.dumps(a, default=str, sort_keys=True) == json.dumps(b, default=str, sort_keys=True)


# ============================================================ authorization and freeze
def test_R_AUTH_runner_refuses_without_authorization():
    import run_rb
    with pytest.raises(SystemExit):
        run_rb.guard([])
    with pytest.raises(SystemExit):
        run_rb.guard(["--authorized-by", "x"])


def test_R_FREEZE_spec_hash():
    want = (ROOT / "spec.sha256").read_text().split()[0]
    assert hashlib.sha256((ROOT / "spec.json").read_bytes()).hexdigest() == want
    assert json.loads((ROOT / "spec.json").read_text())["historical_testing_authorized"] is False
