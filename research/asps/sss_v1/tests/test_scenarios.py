"""Spec 7.1 mirrored synthetic cases. Every scenario runs long and price-mirrored (short) and requires the
identical normalized decision and event sequence (`both`). Counterexamples accompany each success case."""
import numpy as np
import pytest

from helpers import BASE, BO, CFG11, HOLD, VAR, both, c, engine, actions, path, t_of

ZONE_U = 99.95       # the PD high + 1h swing zone (strength 5) crossed by the scripted breakout


def zone_lineage(E, k0):
    Ls = [L for L in E.lin.values() if L.pathway_family == "breakout" and L.origin_j >= k0]
    assert Ls, "no breakout lineage recognized"
    return Ls[0]


def acts(out, k0, j):
    return [(a[3], a[4], a[5]) for a in actions(out, k0, origin_from=None) if a[0] == j]


# ---------------------------------------------------------------- breakout family
def test_crossing_below_prior_wick_enters_if_viable():
    s = BO[:5] + [c(99.84, 100.20, 99.80, 99.90), c(99.90, 100.10, 99.88, 100.05)] + HOLD
    M, E, out, k0 = both(s)
    j = k0 + 6
    assert E.C[j] < E.H[j - 1]                         # close below the prior candle's high
    L = zone_lineage(E, k0)
    assert L.origin_j == j and L.boundary.hi == pytest.approx(ZONE_U)
    assert ("enter", "5_actionable", "initial_crossing") in acts(out, k0, j)


def test_equality_is_not_a_crossing():
    s = BO[:6] + [c(99.90, 100.10, 99.88, 99.95)] + HOLD
    M, E, out, k0 = both(s)
    assert all(L.origin_j != k0 + 6 for L in E.lin.values() if L.pathway_family == "breakout")
    assert zone_lineage(E, k0).origin_j == k0 + 7      # the next strict close crosses


def test_negative_body_gap_with_progress_enters():
    s = BO[:6] + [c(100.30, 100.32, 100.05, 100.10)] + HOLD
    M, E, out, k0 = both(s)
    j = k0 + 6
    assert E.C[j] < E.O[j]                            # negative body
    assert ("enter", "5_actionable", "initial_crossing") in acts(out, k0, j)


def test_gap_that_closes_back_at_or_below_edge_is_no_crossing():
    s = BO[:6] + [c(100.30, 100.32, 99.90, 99.95)] + HOLD
    M, E, out, k0 = both(s)
    assert all(L.origin_j != k0 + 6 for L in E.lin.values() if L.pathway_family == "breakout")


def test_close_inside_zone_is_contested_not_invalidation_and_waits_until_reclaim():
    s = BO + [c(100.05, 100.07, 99.93, 99.95), c(99.95, 99.99, 99.90, 99.97)] + HOLD
    M, E, out, k0 = both(s)
    L = zone_lineage(E, k0)
    j_in = k0 + 7
    kinds = [(e["j"], e["kind"]) for e in E.events if e.get("lineage") == L.lineage]
    assert (j_in, "contested_close_inside") in kinds
    assert not any(k == "failed_crossing" for _, k in kinds)
    assert not any(j == j_in and d.lineage == L.lineage and d.action == "enter" for j, (d, _) in out)
    # the reclaim close strictly above the frozen edge resolves the contest and is itself actionable
    assert ("enter", "5_actionable", "retest_reclaim") in acts(out, k0, j_in + 1)
    assert L.state == "active" and L.info["contested"] is False


def test_close_below_adverse_edge_is_failed_crossing_and_new_crossing_is_new_lineage():
    s = BO + [c(100.05, 100.07, 99.90, 99.94)] + HOLD
    M, E, out, k0 = both(s)
    Ls = sorted([L for L in E.lin.values() if L.pathway_family == "breakout" and L.origin_j >= k0],
                key=lambda L: L.origin_j)
    assert Ls[0].state == "failed" and Ls[0].end_reason == "failed_crossing"
    assert Ls[1].origin_j == k0 + 8 and Ls[1].lineage != Ls[0].lineage


# ---------------------------------------------------------------- continuation family
STAIRS = [100.20, 100.35, 100.50, 100.40, 100.30, 100.25, 100.22, 100.36, 100.28, 100.20, 100.15, 100.45, 100.50]


def test_single_retreat_does_not_create_correction():
    M, E, out, k0 = both(BO + path([100.20, 100.35, 100.50, 100.40, 100.50, 100.60, 100.70]))
    assert not any(e["kind"] == "correction" for e in E.events if e["j"] >= k0)


def test_two_close_retreat_correction_aliases_breakout_and_recovery_enters():
    M, E, out, k0 = both(BO + path(STAIRS))
    ev = {(e["j"], e["kind"]) for e in E.events if e["j"] >= k0}
    j_corr = k0 + 6 + 5
    assert (j_corr, "correction") in ev
    # one entitlement: the correction belongs to the impulse that contains the breakout crossing
    assert (j_corr, "lineage_alias") in ev
    assert not any(L.pathway_family == "continuation" and L.origin_j >= k0 for L in E.lin.values())
    j_rec = k0 + 6 + 12
    assert (j_rec, "recovery_internal_swing") in ev
    assert ("enter", "5_actionable", "recovery_internal_swing") in acts(out, k0, j_rec)


def test_local_conflict_waits_then_resolves_on_same_actionable_close():
    """v1.1 regression pin (commit 99bbdc3); the corrected behaviour is in test_corrections.py."""
    s = BO + path(STAIRS)
    M, E, out, k0 = both(s, conf=CFG11)
    j_brk, j_rec = k0 + 6 + 11, k0 + 6 + 12
    L = zone_lineage(E, k0)
    ev = [(e["j"], e["kind"]) for e in E.events if e.get("lineage") == L.lineage]
    assert (j_brk, "opposing_local_break") in ev and (j_rec, "conflict_resolved") in ev
    assert ("wait", "2_local_conflict", "reassess_changed_plan") in acts(out, k0, j_brk)
    assert ("enter", "5_actionable", "recovery_internal_swing") in acts(out, k0, j_rec)
    # baseline: no contextual wait on the conflict bar
    Mb, Eb, outb, _ = both(s, BASE, conf=CFG11)
    assert not any(a[1].startswith("2_") for a in acts(outb, k0, j_brk))


def test_ordinary_correction_holds_lineage():
    M, E, out, k0 = both(BO + path(STAIRS))
    L = zone_lineage(E, k0)
    assert L.state in ("active", "ended") and L.end_reason in (None, "impulse_cycle_complete")
    assert not any(e["kind"] == "failed_crossing" and e.get("lineage") == L.lineage for e in E.events)


# ---------------------------------------------------------------- same-bar multiple crossings
def test_one_bar_crossing_several_zones_is_one_lineage():
    pre = [c(99.50, 99.66, 99.48, 99.65), c(99.65, 100.00, 99.62, 99.92), c(99.92, 99.93, 99.80, 99.85),
           c(99.85, 99.98, 99.80, 99.88), c(99.88, 99.89, 99.60, 99.62), c(99.62, 99.63, 99.35, 99.38),
           c(99.38, 99.40, 99.18, 99.20), c(99.20, 99.22, 98.98, 99.00)]
    s = pre + [c(99.00, 99.99, 98.99, 99.97)] + HOLD
    M, E, out, k0 = both(s)
    j = k0 + len(pre)
    Ls = [L for L in E.lin.values() if L.pathway_family == "breakout" and L.origin_j == j]
    assert len(Ls) == 1
    assert any(a["kind"] == "same_bar_crossing" for a in Ls[0].aliases)
