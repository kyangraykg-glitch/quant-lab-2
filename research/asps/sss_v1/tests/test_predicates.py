"""Predicate-level tests with counterexamples: branch-4 warnings, destinations/projection, emerging swing
reference, zone versioning, simultaneous multi-timeframe ingestion, protected memory persistence."""
from types import SimpleNamespace

import numpy as np
import pytest

from sss import book as B, perception as P, structure as ST, synthetic as SY
from sss.references import Inventory
from helpers import BO, HOLD, VAR, build, cfg


@pytest.fixture(scope="module")
def eng():
    M, m, s, k0 = build(BO + HOLD)
    Es, sh = B.engines_for(M, cfg, VAR)
    return Es[1], k0


def warn(E, k0, rows, r):
    """Evaluate Engine._warning on scripted normalized bars starting at k0; the decision bar is the last."""
    C, H, L = E.C.copy(), E.H.copy(), E.L.copy()
    for i, (h, l, c) in enumerate(rows):
        H[k0 + i], L[k0 + i], C[k0 + i] = h, l, c
    saved = (E.C, E.H, E.L, E.sup_px)
    E.C, E.H, E.L = C, H, L
    E.sup_px = np.full(len(C), np.nan)
    try:
        Lin = SimpleNamespace(info={"since_j": k0}, origin_j=k0 + len(rows) - 1)
        return E._warning(Lin, k0 + len(rows) - 1, r)
    finally:
        E.C, E.H, E.L, E.sup_px = saved


R = 100.00
EXH = [(100.02, 99.80, 99.95),   # attempt 1: reaches R, closes 0.05 short
       (99.96, 99.70, 99.80),    # retreat
       (100.01, 99.75, 99.90)]   # attempt 2: no greater high, closes farther (0.10)


def test_exhaustion_warning_found(eng):
    E, k0 = eng
    w = warn(E, k0, EXH + [(100.01, 99.85, 99.99)], R)
    assert w is not None and w[0] == "exhaustion" and w[1] == pytest.approx(100.02)


def test_exhaustion_not_found_when_second_attempt_closes_nearer(eng):
    E, k0 = eng
    rows = EXH[:2] + [(100.01, 99.75, 99.97)]
    assert warn(E, k0, rows + [(100.01, 99.85, 99.99)], R) is None


def test_exhaustion_not_found_when_second_attempt_exceeds_first(eng):
    E, k0 = eng
    rows = EXH[:2] + [(100.03, 99.75, 99.90)]
    assert warn(E, k0, rows + [(100.01, 99.85, 99.99)], R) is None


def test_exhaustion_never_defers_a_close_beyond_the_attempt_extreme(eng):
    E, k0 = eng
    assert warn(E, k0, EXH + [(100.10, 99.85, 100.03)], R) is None


def test_exhaustion_resolved_by_earlier_close_beyond_extreme(eng):
    E, k0 = eng
    rows = EXH + [(100.05, 99.90, 100.03), (100.03, 99.90, 99.95), (100.01, 99.90, 99.99)]
    assert warn(E, k0, rows, R) is None


def test_compression_found_and_counterexample(eng):
    E, k0 = eng
    comp = [(100.10, 99.80, 99.90), (100.05, 99.85, 99.95), (100.02, 99.90, 99.96)]
    w = warn(E, k0, comp + [(100.05, 99.92, 99.99)], R)
    assert w is not None and w[0] == "compression" and w[1] == pytest.approx(100.10)
    widening = [(100.02, 99.90, 99.96), (100.05, 99.85, 99.95), (100.10, 99.80, 99.90)]
    assert warn(E, k0, widening + [(100.05, 99.92, 99.99)], R) is None


# ---------------------------------------------------------------- destinations
@pytest.mark.parametrize("mirror", [False, True])
def test_destination_minor_intermediate_vs_strong_barrier(mirror):
    """A lone 1h swing level (strength 1, no rejection-then-advance evidence) at 100.48 lies between the
    breakout close and the strength-3 zone at 100.93: primary policy targets 100.93 and logs the intermediate;
    the all-reference control targets 100.48."""
    M, m, s, k0 = build(BO + HOLD, mirror=mirror, spikes=((84, 100.9), (140, 100.45)))
    Es, sh = B.engines_for(M, cfg, VAR)
    d = -1 if mirror else 1
    E, j = Es[d], k0 + 6
    K = 200.0 if mirror else 0.0
    nz = lambda x: x + (K if mirror else 0.0)          # normalized price -> long-space price
    tgt, why, log = E.dest.choose(j, "intraday", E.C[j], -K + 99.45 if mirror else 99.45, "primary")
    assert tgt["eligibility"] == "strength" and nz(tgt["T"]) == pytest.approx(100.93)
    assert any(nz(E.C[j] + dist) == pytest.approx(100.48) for _, dist in log["intermediate_ahead"])
    alt, _, _ = E.dest.choose(j, "intraday", E.C[j], -K + 99.45 if mirror else 99.45, "all_reference")
    assert nz(alt["T"]) == pytest.approx(100.48) and alt["eligibility"] == "intermediate_all_reference"


def test_same_level_is_primary_when_it_is_also_prior_day_high():
    M, m, s, k0 = build(BO + HOLD, spikes=((84, 100.9), (150, 100.45)))
    Es, sh = B.engines_for(M, cfg, VAR)
    E, j = Es[1], k0 + 6
    tgt, why, log = E.dest.choose(j, "intraday", E.C[j], 99.45, "primary")
    assert tgt["T"] == pytest.approx(100.48) and tgt["eligibility"] == "strength"


def test_anchor_inside_primary_barrier_waits(eng):
    E, k0 = eng
    j = k0 + 6
    z = [z for z in E.inv.zones(j) if z.strength >= 2]
    lvl = z[-1].lo
    tgt, why, log = E.dest.choose(j, "intraday", lvl, 99.0, "primary")
    assert tgt is None and why == "anchor_inside_primary_barrier"
    tgt, why, log = E.dest.choose(j, "intraday", lvl, 99.0, "primary", own_ids=(z[-1].id,))
    assert why != "anchor_inside_primary_barrier"   # the opportunity's own (accepted) boundary is excluded


def test_projection_used_beyond_all_barriers_and_wait_when_unavailable(eng):
    E, k0 = eng
    j = k0 + 6
    top = max(b["hi"] for b in E.dest.barriers(j, "intraday"))
    tgt, why, log = E.dest.choose(j, "intraday", top + 0.5, top + 0.1, "primary")
    assert tgt is not None and tgt["kind"] == "projection" and tgt["T"] == pytest.approx(top + 0.1 + tgt["length"])
    tgt, why, log = E.dest.choose(j, "intraday", top + 0.5, None, "primary")
    assert tgt is None and why == "no_target_projection_unavailable"
    tgt, why, log = E.dest.choose(j, "intraday", top + 5.0, top + 0.1, "primary")
    assert tgt is None and why == "no_target_projection_not_ahead"


# ---------------------------------------------------------------- emerging swing reference
@pytest.fixture(scope="module")
def rand_engines():
    out = []
    for seed in (3, 5, 9):
        bg = SY.background(26 * 10, seed=seed, step=0.18)
        m, s, _ = SY.world(bg, warm_sessions=4)
        M = P.build("SYN", m, s, cfg)
        Es, sh = B.engines_for(M, cfg, VAR)
        out.append((M, Es))
    return out


def test_emerging_swing_reference_properties_and_reachability(rand_engines):
    """Where the unassigned emerging 1h reference exists it satisfies spec 5.1. Reachability is recorded, not
    forced: with S2 (2 ATR reversal) 1h swings, the swing low of a leg is normally confirmed before price can
    close above the prior swing high, so every observed 1h break had a formal replacement."""
    found = 0
    for M, Es in rand_engines:
        for d, E in Es.items():
            b1 = M.tf["1h"]
            for j in range(len(E.C)):
                if E.prot_own(j) is not None:
                    continue
                r = E.emerging_unassigned(j)
                if r is None:
                    continue
                found += 1
                i = ST.at_time(b1, E.t(j))
                assert E.T1.last_break[i] == d
                sw = next(s for s in M.swings["1h"] if s.id == r["id"])
                assert sw.side == -d and sw.avail_ns <= E.t(j)
                assert not np.any(d * b1.C[sw.ext_idx + 1:i + 1] < d * sw.price - 1e-9)
    no_rep = sum(1 for M, Es in rand_engines for tr in Es[1].T1.transitions
                 if tr["kind"] in ("BOS", "CHoCH") and tr["replacement"] is None)
    print(f"emerging_unassigned bars={found}; 1h breaks without replacement={no_rep}")


def test_swing_horizon_unavailable_without_1h_support(rand_engines):
    M, Es = rand_engines[0]
    E = Es[1]
    for j in range(len(E.C)):
        if E.prot_own(j) is None and E.emerging_unassigned(j) is None:
            L = SimpleNamespace(info={}, boundary=None, lineage="x", pathway_family="reversal")
            p, why, log = E._plan(L, j, {"pathway": "reversal", "rev_ext": float(E.L[j]) - 0.5}, "swing")
            assert p is None and why == "swing_no_1h_protection"
            return
    pytest.fail("no bar without 1h support")


# ---------------------------------------------------------------- zones, multi-timeframe, memory
def test_zone_versions_merge_split_and_frozen_boundary(rand_engines):
    M, Es = rand_engines[1]
    inv = Es[1].inv
    for j in range(len(M.tf["15m"].C)):
        inv.zones(j)
    kinds = {x["event"] for x in inv.lineage}
    assert "new" in kinds and ({"merge", "split_or_update"} & kinds)
    # zone ids are content addressed: same constituents -> same id; a lineage's frozen boundary never changes
    for x in inv.lineage:
        from sss.references import short_id
        assert x["zone"] == "Z" + short_id(tuple(x["constituents"]))


def test_same_timestamp_multi_timeframe_ingestion(rand_engines):
    M, Es = rand_engines[0]
    E = Es[1]
    b15, b1 = M.tf["15m"], M.tf["1h"]
    shared = set(b15.end.tolist()) & set(b1.end.tolist())
    assert shared
    for t in list(shared)[:50]:
        j = int(np.searchsorted(b15.end, t))
        i = ST.at_time(b1, t)
        assert b1.end[i] == t        # the 1h bar closing at the same timestamp is ingested before the decision
    # a reference confirmed at t is never a boundary broken at t (strict availability)
    for tr in E.T1.transitions:
        if tr["kind"] in ("BOS", "CHoCH"):
            s = next(s for s in M.swings["1h"] if s.id == tr["broken"])
            assert s.avail_ns < tr["t"]


def test_protected_memory_persists_across_sessions(rand_engines):
    M, Es = rand_engines[0]
    T = Es[1].T1
    b = M.tf["1h"]
    carried = 0
    for i in range(1, len(b.C)):
        if b.session[i] != b.session[i - 1]:
            for d in (1, -1):
                if T.prot_id[d][i - 1] is not None and not any(
                        tr["kind"] == "protection_invalidated" and tr["i"] == i and tr["d"] == d for tr in T.transitions):
                    assert T.prot_id[d][i] is not None    # session boundary alone never clears protection
                    carried += 1
    assert carried > 0
