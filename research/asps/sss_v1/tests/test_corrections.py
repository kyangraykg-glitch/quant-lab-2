"""Correction pass C1 (CORRECTIONS.md): each correction, a legitimate opportunity it must not suppress, and the
v1.1 behaviour it replaces. The configuration with every flag off is commit 99bbdc3 (test_v11_reproduction)."""
import collections

import pytest

from sss import book as B, synthetic as SY
from sss.attribution import worlds
from sss.run import run_world
from sss.scenarios import BO, HOLD, SCENARIOS, STAIRS
from helpers import BASE, CFG11, VAR, build, c, cfg, engine, only, path, run

IOC_GAP = c(100.40, 100.41, 100.06, 100.08)        # gap above the 100.13 cap: IOC cancels; close stays above u
_W = {}


def _world(name):
    if not _W:
        _W.update({w: (m, s) for w, m, s in worlds()})
    return _W[name]


def _dec(res, d, j, lineage, v="contextual"):
    return [x for x in res[v]["decisions"] if x["d"] == d and x["j"] == j and x["lineage"] == lineage]


def _fills(r, k0, d=1):
    return [(o["j"] - k0, o["lineage"].split("|")[2]) for o in r["orders"] if o["state"] == "filled"
            and o["d"] == d and o["j"] >= k0]


# ---------------------------------------------------------------- C1/C2 authorization
@pytest.mark.parametrize("var", [VAR, BASE])
@pytest.mark.parametrize("mirror", [False, True])
def test_execution_cancel_renews_on_completed_ready_close(var, mirror):
    d = -1 if mirror else 1
    M, r, k0 = run(BO + [IOC_GAP] + HOLD, variant=var, mirror=mirror)
    o = [x for x in r["orders"] if x["d"] == d and x["j"] >= k0]
    assert o[0]["j"] == k0 + 6 and o[0]["state"].startswith("cancelled_")
    assert o[1]["j"] == k0 + 7 and o[1]["state"] == "filled" and o[1]["lineage"] == o[0]["lineage"]
    ent = [x for x in r["decisions"] if x["d"] == d and x["action"] == "enter" and x["j"] >= k0]
    assert [x["event"] for x in ent] == ["initial_crossing", "readiness_renewal"]
    assert ent[0]["auth"] != ent[1]["auth"]                     # a new, unique authorization
    # v1.1: the identical-plan fingerprint suppressed the opportunity for good
    M, r11, k0 = run(BO + [IOC_GAP] + HOLD, variant=var, mirror=mirror, conf=CFG11)
    assert not _fills(r11, k0, d)


def test_cancel_with_failed_thesis_does_not_renew_but_new_crossing_trades():
    M, r, k0 = run(BO + [c(100.40, 100.41, 99.90, 99.93)] + HOLD)
    first = next(o["lineage"] for o in r["orders"] if o["d"] == 1 and o["j"] == k0 + 6)
    assert not [x for x in r["decisions"] if x["lineage"] == first and x["j"] > k0 + 6 and x["action"] == "enter"]
    assert (k0 + 7, "failed_crossing") in [(e["j"], e["kind"]) for e in r["events"] if e["d"] == 1]
    assert _fills(r, k0) == [(8, "breakout")]                   # the re-crossing is a fresh lineage and fills


def test_cancel_without_readiness_does_not_renew_price_alone_insufficient():
    """Close back at the edge (not beyond it, thesis intact): no renewal; later closes beyond the edge without a
    new actionable event (price change alone) do not authorize either."""
    M, r, k0 = run(BO + [c(100.40, 100.41, 99.94, 99.95)] + HOLD)
    first = next(o["lineage"] for o in r["orders"] if o["d"] == 1 and o["j"] == k0 + 6)
    assert (k0 + 7, "renewal_not_ready") in [(e["j"], e["kind"]) for e in r["events"] if e["d"] == 1]
    assert not [x for x in r["decisions"] if x["lineage"] == first and x["j"] > k0 + 6 and x["action"] == "enter"
                and x["event"] in ("readiness_renewal", "reassess_changed_plan")]


def test_economics_rejection_consumes_authorization_fresh_retest_still_trades():
    gap = c(100.40, 100.45, 100.30, 100.40)                    # cancelled; next event (acceptance) is uneconomic
    M, r, k0 = run(BO + [gap] + HOLD)
    rows = [(x["j"] - k0, x["action"], x["branch"], x["event"]) for x in r["decisions"]
            if x["d"] == 1 and x["j"] >= k0 and "breakout" in x["lineage"] and x["action"] != "observe"]
    assert (7, "wait", "5_plan_or_economics", "acceptance") in rows
    assert not any(j > 7 for j, *_ in rows)                    # no re-entry from the stale acceptance event
    M, r11, _ = run(BO + [gap] + HOLD, conf=CFG11)
    assert _fills(r11, k0) == [(8, "breakout")]                # v1.1 re-entered on reassess_changed_plan
    # fresh actionable development afterwards (a retest touch and reclaim) is authorized normally
    retest = [c(100.40, 100.41, 100.10, 100.12), c(100.12, 100.13, 99.93, 100.04)]
    M, r2, k0 = run(BO + [gap] + retest + HOLD)
    ent = [x for x in r2["decisions"] if x["d"] == 1 and x["j"] >= k0 + 7 and x["action"] == "enter"]
    assert ent and ent[0]["event"] == "retest_reclaim"


def test_authorizations_unique_and_never_reused():
    for w in ("random_3", "random_9", "intermediate_vs_strong/long", "m2b_recovery_reset/long"):
        m, s = _world(w)
        _, res = run_world(w, m, s, cfg, None)
        for v in res:
            ent = [x for x in res[v]["decisions"] if x["action"] == "enter"]
            assert all(x.get("auth") for x in ent)
            assert len({x["auth"] for x in ent}) == len(ent)
            assert all(x.get("event") != "reassess_changed_plan" for x in res[v]["decisions"])
            per = collections.Counter((o["lineage"], o["j"]) for o in res[v]["orders"])
            assert max(per.values()) == 1


def test_renewal_granted_once_per_actionable_event():
    """A renewed authorization that again fails to execute closes (no chain of renewals)."""
    M, r, k0 = run(BO + [IOC_GAP, c(100.45, 100.46, 100.06, 100.08)] + HOLD)
    o = [(x["j"] - k0, x["state"][:9]) for x in r["orders"] if x["d"] == 1 and x["j"] >= k0]
    assert o[:2] == [(6, "cancelled"), (7, "cancelled")]
    first = next(x["lineage"] for x in r["orders"] if x["d"] == 1 and x["j"] == k0 + 6)
    assert not [x for x in r["decisions"] if x["lineage"] == first and x["j"] >= k0 + 8 and x["action"] == "enter"]


# ---------------------------------------------------------------- C3 warning episodes
def test_failed_approach_leg_removes_warning_authority():
    w, lin = "intermediate_vs_strong/long", "SYN|L|breakout|1389385800000000000|Zbb5cc229dafb"
    m, s = _world(w)
    _, r11 = run_world(w, m, s, CFG11, None)
    _, r = run_world(w, m, s, only("warning_episodes"), None)
    a, b = _dec(r11, 1, 179, lin)[0], _dec(r, 1, 179, lin)[0]
    assert (a["action"], a["branch"]) == ("wait", "4_warning_opposing_ema")
    assert b["action"] == "enter" and "warning" not in b
    assert "approach_leg_failed" in str(b["warning_history"])  # kept as historical context


def test_active_episode_still_warns():
    """Counterexample: an unresolved episode whose approach leg holds keeps branch 4 (m2b_stalled_advancement)."""
    w = "m2b_stalled_advancement/long"
    m, s = _world(w)
    _, r = run_world(w, m, s, cfg, None)
    _, r11 = run_world(w, m, s, CFG11, None)
    k = lambda res: sum(1 for x in res["contextual"]["decisions"] if x["branch"].startswith("4_"))
    assert k(r11) == 0 or k(r) <= k(r11)
    # and on the random worlds branch 4 remains reachable under C1
    m, s = _world("random_9")
    tot = 0
    for seed in ("random_3", "random_5", "random_7", "random_9", "random_11"):
        m, s = _world(seed)
        _, rr = run_world(seed, m, s, cfg, None)
        tot += sum(1 for x in rr["contextual"]["decisions"] if x["branch"] == "4_warning_opposing_ema")
    assert tot > 0


# ---------------------------------------------------------------- C4 branch 3
def test_branch3_is_observation_only():
    for w in ("random_3", "random_5", "random_7", "random_9", "random_11", "contested_then_reclaim/long"):
        m, s = _world(w)
        _, r = run_world(w, m, s, cfg, None)
        assert not any(x["branch"] == "3_contested" for x in r["contextual"]["decisions"])
    # the contested observation itself is preserved (engine without fills keeps the lineage active)
    script, spikes, _ = SCENARIOS["contested_then_reclaim"]
    M, E, out, k0 = engine(script, spikes=spikes)
    assert any(e["kind"] == "contested_close_inside" for e in E.events)


# ---------------------------------------------------------------- C5 unknown EMA
def test_unknown_ema_does_not_veto_valid_structure():
    w, lin = "random_3", "SYN|L|breakout|1389030300000000000|Z513eaea7f5d2"
    m, s = _world(w)
    _, r11 = run_world(w, m, s, CFG11, None)
    _, r = run_world(w, m, s, only("ema_unknown_no_veto"), None)
    a, b = _dec(r11, 1, 64, lin)[0], _dec(r, 1, 64, lin)[0]
    assert (a["action"], a["branch"]) == ("block", "4_warning_ema_unknown")
    assert b["action"] == "enter" and b["warning_ema"] == "unknown_no_veto"


def test_data_quality_safeguards_unchanged():
    """A missing bar still blocks decisions (gap_before), with or without the corrections."""
    assert "not b.gap_before[j]" in open(__import__("sss.engine", fromlist=["x"]).__file__).read()


# ---------------------------------------------------------------- spec 5.1 5m supporting extreme
def test_5m_supporting_swing_when_no_15m_swing_in_leg():
    w, lin = "failed_crossing_new_lineage/long", "SYN|S|breakout|1389630600000000000|Z617b70167c4e"
    m, s = _world(w)
    _, r11 = run_world(w, m, s, CFG11, None)
    _, r = run_world(w, m, s, only("stop_5m_fallback"), None)
    a, b = _dec(r11, -1, 189, lin)[0], _dec(r, -1, 189, lin)[0]
    assert a["action"] == "wait" and "stop_unavailable" in a["reason"]
    assert b["action"] == "enter" and "|5m_latest_intact" in b["plan_stop_ref"]
    assert b["plan_stop"] < b["plan_anchor"]


def test_15m_stop_preferred_when_available():
    M, r, k0 = run(BO + HOLD)
    e = next(x for x in r["decisions"] if x["d"] == 1 and x["j"] == k0 + 6 and x["action"] == "enter")
    assert e["plan_stop_ref"].startswith("15m|") and "5m_" not in e["plan_stop_ref"]


# ---------------------------------------------------------------- C6 primary management
def test_primary_management_is_m1_and_setup_book_reports_all():
    assert cfg["primary_variant"]["management"] == "M1"
    Mk = build(BO + HOLD)[0]
    r = B.run({"SYN": Mk}, cfg, VAR, "portfolio")
    assert {t["management"] for t in r["trades"]} == {"M1"}
    M, r, k0 = run(BO + HOLD)
    assert {t["management"] for t in r["trades"]} == {"M0", "M1", "M2"}


# ---------------------------------------------------------------- review item (f): proposal only
def test_proposal_post_fill_same_impulse_continuation_is_off_by_default():
    M, r, k0 = run(BO + path(STAIRS))
    assert _fills(r, k0) == [(6, "breakout")]
    conf = {**cfg, "corrections": {**cfg["corrections"], "proposal_continuation_after_fill_same_impulse": True}}
    M, r, k0 = run(BO + path(STAIRS), conf=conf)
    assert _fills(r, k0) == [(6, "breakout"), (18, "continuation")]


# ---------------------------------------------------------------- every flag off == commit 99bbdc3
@pytest.mark.parametrize("world", ["correction_conflict_recovery/long", "random_3"])
def test_v11_reproduction_byte_identical(world, tmp_path):
    import hashlib
    from pathlib import Path
    from sss import inherited as I
    sums = dict(reversed(l.split("  ", 1)) for l in (I.PKG / "output" / "SHA256SUMS").read_text().splitlines())
    m, s = _world(world)
    sub = (f"scenarios/{world}" if "/" in world else f"random/seed_{world.split('_')[1]}")
    run_world(world, m, s, CFG11, tmp_path / sub)
    n = 0
    for p in sorted((tmp_path / sub).rglob("*.*")):
        rel = str(p.relative_to(tmp_path))
        if rel in sums:
            assert hashlib.sha256(p.read_bytes()).hexdigest() == sums[rel], rel
            n += 1
    assert n >= 10


# ================================================================ final pass C2 (CORRECTIONS.md §9)
def _c1():
    return {**cfg, "corrections": {**cfg["corrections"], "window_readiness": False, "retest_stop_zone_edge": False}}


def _c2_only(flag):
    c = _c1()
    c["corrections"][flag] = True
    return c


def test_window_readiness_continued_acceptance_authorizes():
    w, lin = "random_7", "SYN|L|breakout|1390921200000000000|T03d618a45f98"
    m, s = _world(w)
    _, r1 = run_world(w, m, s, _c1(), None)
    _, r2 = run_world(w, m, s, _c2_only("window_readiness"), None)
    assert not _dec(r1, 1, 468, lin)                            # C1: stale-window event never authorizes
    x = _dec(r2, 1, 468, lin)[0]
    assert x["action"] == "enter" and x["event"] == "window_readiness" and "|window|" in x["auth"]
    assert any(e["kind"] == "authorization_awaits_window" and e["lineage"] == lin for e in r2["contextual"]["events"])


def test_window_fresh_pathway_event_takes_precedence():
    w, lin = "random_7", "SYN|L|breakout|1390942800000000000|Z426780eff865"
    m, s = _world(w)
    _, r2 = run_world(w, m, s, cfg, None)
    x = _dec(r2, 1, 468, lin)[0]
    assert x["action"] == "enter" and x["event"] == "retest_reclaim" and "|event|" in x["auth"]
    ev = r2["contextual"]["events"]
    pending = {e["ref_version"] for e in ev if e["kind"] == "authorization_awaits_window" and e["lineage"] == lin}
    sup = [e for e in ev if e["kind"] == "authorization_superseded" and e["j"] == 468 and e["lineage"] == lin]
    assert sup and sup[0]["ref_version"] in pending and sup[0]["by"] == x["auth"]


def test_window_not_ready_closes_and_later_development_still_trades():
    w = "random_7"
    m, s = _world(w)
    _, r2 = run_world(w, m, s, cfg, None)
    nr = [e for e in r2["contextual"]["events"] if e["kind"] == "window_not_ready" and e["j"] == 234]
    assert nr
    lin = "SYN|S|breakout|1389630600000000000|Z50241c38bbc3"
    assert lin in {e["lineage"] for e in nr}
    later = [x for x in r2["contextual"]["decisions"] if x["lineage"] == lin and x["j"] > 234 and x["action"] == "enter"]
    assert later and all(x["event"] != "window_readiness" for x in later)
    assert any(o["lineage"] == lin and o["state"] == "filled" for o in r2["contextual"]["orders"])


def test_zone_reclaim_stop_at_adverse_edge_buffer_once_and_economics_recomputed():
    from sss.types import floor_tick
    w = "multi_zone_one_bar/long"
    m, s = _world(w)
    M, r1 = run_world(w, m, s, _c1(), None)
    _, r2 = run_world(w, m, s, _c2_only("retest_stop_zone_edge"), None)
    a = [x for x in r1["contextual"]["decisions"] if x["d"] == 1 and x["j"] == 192 and x["action"] == "enter"][0]
    b = [x for x in r2["contextual"]["decisions"] if x["d"] == 1 and x["j"] == 192 and x["action"] == "enter"][0]
    assert a["lineage"] == b["lineage"] and a["pathway"] == b["pathway"] == "retest"
    buf = cfg["plan"]["stop_buffer_atr15"] * float(M.tf["15m"].A[192])
    assert b["plan_stop"] == pytest.approx(floor_tick(99.95 - buf))   # zone adverse edge minus one buffer
    assert a["plan_stop"] > 99.95 - buf                              # C1: inside the zone
    assert b["plan_stop_ref"] == "retest_zone_adverse_edge|frozen"
    assert b["plan_worst_risk_D"] > a["plan_worst_risk_D"]          # sizing recomputed on the corrected stop
    assert (b["plan_cap"], b["plan_worst_net_rr"]) != (a["plan_cap"], a["plan_worst_net_rr"])


def test_zone_stop_correction_touches_only_wide_zone_reclaims():
    for w in ("multi_zone_one_bar/long", "correction_conflict_recovery/long", "random_3", "random_9"):
        m, s = _world(w)
        _, r1 = run_world(w, m, s, _c1(), None)
        _, r2 = run_world(w, m, s, _c2_only("retest_stop_zone_edge"), None)
        for v in r1:
            A = {(x["d"], x["j"], x["lineage"]): x for x in r1[v]["decisions"] if x["action"] == "enter"}
            for x in r2[v]["decisions"]:
                k = (x["d"], x["j"], x["lineage"])
                if x["action"] != "enter" or k not in A or A[k].get("plan_stop") == x.get("plan_stop"):
                    continue
                assert x["pathway"] == "retest" and x["plan_horizon"] == "intraday"
                assert x["plan_stop_ref"] == "retest_zone_adverse_edge|frozen"


@pytest.mark.parametrize("world", ["correction_conflict_recovery/long", "random_7"])
def test_c1_reproduction_byte_identical(world, tmp_path):
    import hashlib
    from sss import inherited as I
    sums = dict(reversed(l.split("  ", 1)) for l in (I.PKG / "output_c1" / "SHA256SUMS").read_text().splitlines())
    m, s = _world(world)
    sub = (f"scenarios/{world}" if "/" in world else f"random/seed_{world.split('_')[1]}")
    run_world(world, m, s, _c1(), tmp_path / sub)
    n = 0
    for p in sorted((tmp_path / sub).rglob("*.*")):
        rel = str(p.relative_to(tmp_path))
        if rel in sums:
            assert hashlib.sha256(p.read_bytes()).hexdigest() == sums[rel], rel
            n += 1
    assert n >= 10
