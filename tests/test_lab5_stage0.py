"""Lab 5 stage 0: holdout lock, rules hash, config completeness and the 84-test list.
No price data is loaded by any test here."""
import copy
import hashlib
import re
import shutil
import subprocess
import sys

import pandas as pd
import pytest
import yaml

from lab2.config import ROOT
from lab5 import config as c5
from lab5 import safety as s5

ET = "America/New_York"


@pytest.fixture
def cfg():
    return c5.load()


def _et(s):
    return pd.Timestamp(s, tz=ET)


# ---------------------------------------------------------------- lock
def test_lock_boundary(cfg):
    assert s5.dev_end_close(cfg) == _et("2024-12-31 16:00")
    s5.check_period(cfg, _et("2024-12-31 16:00"))                      # ends at the close: allowed
    s5.check_period(cfg, pd.Timestamp("2024-12-31 21:00", tz="UTC"))   # same instant in UTC
    s5.check_period(cfg, _et("2020-06-01 12:00"))
    with pytest.raises(s5.HoldoutLocked):                              # one minute after the close
        s5.check_period(cfg, _et("2024-12-31 16:01"))


@pytest.mark.parametrize("end", ["2025-01-02 10:00", "2025-06-02 15:00", "2026-12-04 16:00",
                                 "2026-12-20 12:00", "2027-03-01 12:00"])
def test_lock_refuses_2025_and_later(cfg, end):
    with pytest.raises(s5.HoldoutLocked):
        s5.check_period(cfg, _et(end))
    with pytest.raises(s5.HoldoutLocked):                              # no Lab 5 frozen spec exists
        s5.check_period(cfg, _et(end), unlock=True)


def test_lock_is_the_lab2_exception_family(cfg):
    from lab2.safety import TestPeriodLocked
    with pytest.raises(TestPeriodLocked):
        s5.check_period(cfg, _et("2025-01-02 10:00"))


def test_request_guard(cfg):
    s5.check_request(cfg, "SPY", _et("2016-01-04 09:30"), _et("2024-12-31 16:00"))
    for sym in ("SPY", "QQQ", "IWM", "DIA"):
        s5.check_request(cfg, sym, _et("2018-01-02 09:30"), _et("2018-12-31 16:00"))
    with pytest.raises(s5.HoldoutLocked):
        s5.check_request(cfg, "SPY", _et("2024-12-02 09:30"), _et("2025-01-03 16:00"))
    with pytest.raises(s5.HoldoutLocked):
        s5.check_request(cfg, "SPY", _et("2015-12-31 09:30"), _et("2016-03-01 16:00"))
    with pytest.raises(s5.HoldoutLocked):
        s5.check_request(cfg, "NVDA", _et("2018-01-02 09:30"), _et("2018-12-31 16:00"))
    with pytest.raises(s5.HoldoutLocked):
        s5.check_request(cfg, "SPY", _et("2019-01-02 09:30"), _et("2018-12-31 16:00"))


def _fake_root(tmp_path, monkeypatch):
    """A copy of the hash file in an empty root, so no real file is ever written."""
    (tmp_path / "results").mkdir()
    shutil.copy(ROOT / "results" / "rules_lab5.sha256", tmp_path / "results" / "rules_lab5.sha256")
    monkeypatch.setattr(s5, "ROOT", tmp_path)
    return tmp_path


def _write_spec(path, hpath, body: str):
    path.write_text(body)
    hpath.write_text(hashlib.sha256(path.read_bytes()).hexdigest() + "\n")


def test_lab2_and_lab4_specs_cannot_unlock(cfg, tmp_path, monkeypatch):
    root = _fake_root(tmp_path, monkeypatch)
    end = _et("2025-03-03 12:00")
    lab2_cfg = yaml.safe_load((ROOT / "config" / "lab2.yaml").read_text())["test_lock"]
    lab4_cfg = yaml.safe_load((ROOT / "config" / "lab4.yaml").read_text())["lab4"]["test_lock"]
    # Lab 2's and Lab 4's frozen specs, valid against their own hash files, at their own paths.
    for lk in (lab2_cfg, lab4_cfg):
        _write_spec(root / lk["frozen_spec"], root / lk["frozen_hash"], "variant: E4\nexit: A\n")
        with pytest.raises(s5.HoldoutLocked):
            s5.check_period(cfg, end, unlock=True)
    # The same spec copied to Lab 5's path with a valid hash: not a Lab 5 spec.
    spec, hpath = root / cfg["lock.frozen_spec"], root / cfg["lock.frozen_hash"]
    _write_spec(spec, hpath, (root / lab4_cfg["frozen_spec"]).read_text())
    with pytest.raises(s5.HoldoutLocked):
        s5.check_period(cfg, end, unlock=True)
    # A spec claiming lab5 but naming the wrong rules hash.
    _write_spec(spec, hpath, 'lab: "lab5"\nrules_sha256: "deadbeef"\n')
    with pytest.raises(s5.HoldoutLocked):
        s5.check_period(cfg, end, unlock=True)


def test_lab5_spec_unlocks_once(cfg, tmp_path, monkeypatch):
    """Positive control: only a proper Lab 5 spec with the unlock flag passes, and only once."""
    root = _fake_root(tmp_path, monkeypatch)
    end = _et("2025-03-03 12:00")
    rules_digest = hashlib.sha256((root / cfg["lock.rules_hash"]).read_bytes()).hexdigest()
    spec, hpath = root / cfg["lock.frozen_spec"], root / cfg["lock.frozen_hash"]
    _write_spec(spec, hpath, f'lab: "lab5"\nrules_sha256: "{rules_digest}"\ntest: "T1P-H1-UP"\n')
    with pytest.raises(s5.HoldoutLocked):
        s5.check_period(cfg, end, unlock=False)
    s5.check_period(cfg, end, unlock=True)
    hpath.write_text("0" * 64 + "\n")                                  # hash no longer matches
    with pytest.raises(s5.HoldoutLocked):
        s5.check_period(cfg, end, unlock=True)
    _write_spec(spec, hpath, spec.read_text())
    digest = hashlib.sha256(spec.read_bytes()).hexdigest()
    for ledger in (cfg["lock.ledger"], cfg["lock.running_ledger"]):
        (root / ledger).write_text('{"runs": [{"spec_sha256": "%s"}]}' % digest)
        with pytest.raises(s5.HoldoutLocked):
            s5.check_period(cfg, end, unlock=True)
        (root / ledger).unlink()


def test_frozen_spec_only_as_recorded_by_the_run(cfg):
    """Before the A2 run no frozen spec could exist; since then it must be the one the ledger records."""
    import hashlib, json
    spec, sha = ROOT / cfg["lock.frozen_spec"], ROOT / cfg["lock.frozen_hash"]
    run = json.loads((ROOT / "results" / "lab5_ledger.json").read_text()).get("amendment_a2", {}).get("outcome_run")
    if run is None:
        assert not spec.exists() and not sha.exists()
        return
    assert hashlib.sha256(spec.read_bytes()).hexdigest() == sha.read_text().split()[0] == run["spec_sha256"]


# ---------------------------------------------------------------- hash
def test_hashes_match():
    c5.check_rules_hash()
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "lab5_hash.py")], capture_output=True)
    assert out.returncode == 0


@pytest.mark.parametrize("target", c5.HASHED)
def test_hash_fails_on_one_changed_byte(tmp_path, target):
    for p in (*c5.HASHED, "results/rules_lab5.sha256"):
        (tmp_path / p).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / p, tmp_path / p)
    c5.check_rules_hash(tmp_path)                                      # the copy matches
    b = bytearray((tmp_path / target).read_bytes())
    b[-1] = ord(" ") if b[-1] != ord(" ") else ord("\n")               # change the last byte only
    (tmp_path / target).write_bytes(bytes(b))
    with pytest.raises(SystemExit, match="hash mismatch"):
        c5.check_rules_hash(tmp_path)


def test_hash_missing_file_refused(tmp_path):
    (tmp_path / "config").mkdir()
    shutil.copy(ROOT / "config" / "lab5.yaml", tmp_path / "config" / "lab5.yaml")
    with pytest.raises(SystemExit, match="missing"):
        c5.check_rules_hash(tmp_path)


# ---------------------------------------------------------------- config completeness
def _raw():
    return yaml.safe_load((ROOT / "config" / "lab5.yaml").read_text(encoding="utf-8"))


def _leaves(d, prefix=""):
    for k, v in d.items():
        assert isinstance(k, str), f"non-string key {k!r} under '{prefix}' (YAML trap)"
        q = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict) and q not in ("structure.definitions", "tests.hypotheses"):
            yield from _leaves(v, q)
        else:
            yield q


def test_config_keys_exactly_required():
    assert set(_leaves(_raw())) == set(c5.REQUIRED)


def test_config_fails_on_each_missing_key():
    raw = _raw()
    for key in c5.REQUIRED:
        d = copy.deepcopy(raw)
        node = d
        parts = key.split(".")
        for p in parts[:-1]:
            node = node[p]
        del node[parts[-1]]
        with pytest.raises(c5.ConfigError):
            c5.validate(d)


def test_config_nulls_and_booleans():
    raw = _raw()
    flat = {}
    for key in c5.REQUIRED:
        node = raw
        for p in key.split("."):
            node = node[p]
        flat[key] = node
    assert [k for k, v in flat.items() if v is None] == list(c5.NULLABLE)
    bools = {k for k, v in flat.items() if isinstance(v, bool)}
    assert bools == {"events.H6.cap_at_session_close", "outcomes.window_inside_session",
                     "controls.with_replacement", "controls.permutation_null.keep_intraday_time",
                     "costs.futures.specs_verified", "stage1a.selection.one_chart_per_session",
                     "stage1a.chart.show_symbol", "stage1a.chart.show_dates", "stage1a.chart.prior_day_levels",
                     "chart_review.scoring_enabled"}
    d = copy.deepcopy(raw)
    d["events"]["break_buffer_atr"] = None
    with pytest.raises(c5.ConfigError):
        c5.validate(d)


def test_config_values_from_the_prompt(cfg):
    assert cfg["events.break_buffer_atr"] == 0.15 and cfg["events.touch_tolerance_atr"] == 0.25
    assert cfg["events.H6.retest_window_bars"] == 24 and cfg["events.H8.min_leg_atr"] == 3.0
    assert cfg["events.H8.correction_trigger"] == 0.25 and cfg["events.in_flight_min"] == 60
    assert cfg["controls.per_event"] == 20 and cfg["controls.balance_smd_max"] == 0.1
    assert cfg["stats.bootstrap.reps"] == 10000 and isinstance(cfg["stats.bootstrap.seed"], int)
    assert cfg["outcomes.primary_horizon_min"] == 60
    assert cfg["outcomes.secondary_horizons_min"] == [15, 30, 180]
    a = cfg["stats.tier1.family_alpha.P"] + cfg["stats.tier1.family_alpha.I"]
    assert a == pytest.approx(cfg["stats.tier1.fwer"])
    assert cfg["costs.futures.commission_per_side"] is None
    assert cfg["instruments.futures_tests"] == []
    assert cfg["periods.dev_end"] == "2024-12-31" and cfg["periods.legacy_holdout_end"] == "2026-12-04"


def test_definition_defaults_on_grid():
    d = _raw()
    d["structure"]["definitions"]["S2"]["default"]["k_atr"] = 2.5
    with pytest.raises(c5.ConfigError):
        c5.validate(d)


# ---------------------------------------------------------------- the 84 tests
def test_test_list_counts(cfg):
    rows = c5.test_list(cfg)
    ids = [r["id"] for r in rows]
    assert len(ids) == 84 and len(set(ids)) == 84
    count = lambda tier, fam: sum(r["tier"] == tier and r["family"] == fam for r in rows)
    assert sum(r["tier"] == 1 for r in rows) == 42 and sum(r["tier"] == 2 for r in rows) == 42
    assert count(1, "P") == 14 and count(1, "I") == 28
    assert count(2, "D") == 28 and count(2, "R") == 14
    assert (count(1, "P"), count(1, "I"), count(2, "D"), count(2, "R"), len(rows)) == (
        cfg["budget.tier1_P"], cfg["budget.tier1_I"], cfg["budget.tier2_robustness"],
        cfg["budget.tier2_regime"], cfg["budget.total"])
    assert cfg["budget.running_total_after"] == cfg["stats.earlier_tests.prior_counted"] + len(rows)
    assert all(r["horizon_min"] == 60 for r in rows)
    assert {r["group"] for r in rows if r["family"] == "I"} == {"SPY", "QQQ"}
    assert all(r["group"] == "SPY+QQQ" for r in rows if r["family"] != "I")
    assert all(r["slot"] == "primary" for r in rows if r["family"] != "D")


def test_plan_lists_the_same_84_ids(cfg):
    plan = (ROOT / "results" / "lab5_plan.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d+) \| (T[12][PIDR]-[A-Z0-9-]+) \| (\d) \| ([PIDR]) \|", plan, re.M)
    assert [r[1] for r in rows] == [r["id"] for r in c5.test_list(cfg)]
    assert [int(r[0]) for r in rows] == list(range(1, 85))


# ---------------------------------------------------------------- Revision 1 structure definitions
REVISION_1 = {   # parameters to compare and Stage 1A defaults, from the owner's Stage 0 revision
    "S0": ({"n_bars": [3]}, {"n_bars": 3}),
    "S1": ({"n_bars": [5, 8, 13]}, {"n_bars": 5}),
    "S2": ({"k_atr": [1.0, 2.0, 3.0]}, {"k_atr": 2.0}),
    "S3": ({"k_atr": [1.0, 2.0], "window_bars": [20, 50]}, {"k_atr": 1.0, "window_bars": 20}),
    "S4": ({"lookback_bars": [20, 50, 100]}, {"lookback_bars": 50}),
    "S5": ({"pair": ["4h/1h", "1h/15m", "15m/5m"]}, {"pair": "1h/15m"}),
    "S6": ({"quartile": [3, 4], "rank_by": ["size", "duration"]}, {"quartile": 4, "rank_by": "size"}),
}


def test_definitions_are_revision_1(cfg):
    defs = cfg["structure.definitions"]
    assert sorted(defs) == sorted(REVISION_1)
    for sid, (grids, default) in REVISION_1.items():
        for param, grid in grids.items():
            assert defs[sid][param] == grid, (sid, param)
        for param, value in default.items():
            assert defs[sid]["default"][param] == value, (sid, param)
    assert defs["S3"]["default"]["base_n_bars"] == 3                   # Q36
    assert defs["S4"]["default"]["base_n_bars"] == 3                   # Q37
    assert defs["S6"]["default"]["base_n_bars"] == 3                   # Q38
    assert cfg["structure.stage1a_values"] == "defaults_only"


def test_trend_readings(cfg):
    assert cfg["structure.trend_readings"] == ["last_two_pivots", "last_three_pivots", "dominant_leg"]
    assert cfg["structure.trend_default"] == "last_two_pivots"
    d = _raw()
    d["structure"]["trend_default"] = "last_four_pivots"
    with pytest.raises(c5.ConfigError):
        c5.validate(d)


def test_rules_carry_revision_1_and_open_questions():
    rules = (ROOT / "docs" / "rules_lab5.md").read_text(encoding="utf-8")
    for phrase in ("N-bar fractal at larger scales", "Prominence: a pivot counts only if it stands out",
                   "Rank by lookback", "Leg-size rank: a swing is major if its leg is in the top quartile"):
        assert phrase in rules
    for q in range(1, 50):
        assert f"| Q{q} |" in rules, q


# ---------------------------------------------------------------- Stage 0 revision 2 (owner review)
def test_adjustment_is_split_only(cfg):
    """Q31 revised: traded prices for levels; Labs 2 to 4 used 'all', so caches never mix."""
    assert cfg["data.adjustment"] == "split"
    lab2 = yaml.safe_load((ROOT / "config" / "lab2.yaml").read_text())
    assert lab2["alpaca"]["adjustment"] == "all"
    lab4 = yaml.safe_load((ROOT / "config" / "lab4.yaml").read_text())
    assert cfg["data.cache_dir"] not in (lab2["project"]["cache_dir"], lab4["lab4"]["cache_dir"])


def test_definition_thresholds_in_own_atr(cfg):
    """Q4, Q36 revised: S2 k, S3 k and S6 size in the ATR of the definition's own bars; everything
    else (buffers, touch, H8 leg, controls, outcomes, economic value) stays in ATR15."""
    assert cfg["atr.threshold.tf_rule"] == "own_timeframe"
    assert cfg["atr.threshold.length"] == cfg["atr.length"] == 14
    assert set(cfg["atr.threshold.timeframes"]) == set(cfg["bars.tf_min"])
    assert cfg["atr.threshold.taken_at"] == "confirming_bar_close"
    assert cfg["atr.tf"] == "15m" and cfg["atr.move_before_usable.primary"] == "atr15"
    rules = (ROOT / "docs" / "rules_lab5.md").read_text(encoding="utf-8")
    assert "running high - k x ATR_tf" in rules and ">= k x ATR_tf(c)" in rules
    assert "k x ATR15" not in rules
    for q in (45, 46):
        assert f"| Q{q} |" in rules


def test_chart_sample_strata(cfg):
    """Q27 revised: 10 bullish, 10 bearish, 4 no-majority; v2 sets 5, 5, 2."""
    s = cfg["chart_review.strata"]
    assert (s["bullish"], s["bearish"], s["no_majority"]) == (10, 10, 4)
    assert sum(s.values()) == cfg["chart_review.charts"] == 24
    r = cfg["chart_review.revision_strata"]
    assert (r["bullish"], r["bearish"], r["no_majority"]) == (5, 5, 2)
    assert sum(r.values()) == cfg["chart_review.revision_charts"]
    assert cfg["chart_review.state_vote_min"] == 4 and len(cfg["structure.definitions"]) == 7
    assert cfg["chart_review.thresholds_on"] == "clear_charts_only"
    assert (cfg["chart_review.window_start"], cfg["chart_review.window_end"]) == ("10:30", "14:30")
    assert cfg["chart_review.alternate_symbols"] == ["SPY", "QQQ"]
    plan = (ROOT / "results" / "lab5_plan.md").read_text(encoding="utf-8")
    assert "reported separately from the 20\n   clear ones" in plan


def test_extreme_time_is_the_minute(cfg):
    """Q5 revised: e = the 1-minute bar holding the extreme, ties to the first minute; lag = c - e,
    with the bar-close lag as a secondary column."""
    assert cfg["structure.extreme_time.resolution_min"] == cfg["data.timeframe_min"] == 1
    assert cfg["structure.extreme_time.ties"] == "first_minute"
    assert cfg["structure.extreme_time.lag_primary"] == "c_minus_extreme_minute"
    assert cfg["structure.extreme_time.lag_secondary"] == "c_minus_extreme_bar_close"
    rules = (ROOT / "docs" / "rules_lab5.md").read_text(encoding="utf-8")
    assert "1-minute bar that contains the swing's extreme price" in rules
    assert "| Q49 |" in rules


def test_cost_formulas_hand_example(cfg):
    """Q26 revised: price 400, ATR15 = 0.60 dollars (60 cents), F = 1. Stress round trip = 2 x 2 =
    4 cents = 4/60 = 0.0667 ATR15; base round trip = 2 x 1 = 2 cents = 0.0333 ATR15."""
    from lab5 import costs
    price, atr15, f = 400.0, 0.60, 1.0                                 # price does not enter a per-share cost
    assert costs.round_trip(cfg, "stress") == pytest.approx(0.04)      # dollars per real share
    assert costs.round_trip(cfg, "base") == pytest.approx(0.02)
    stress = costs.cost_atr15(cfg, "stress", atr15, f)
    base = costs.cost_atr15(cfg, "base", atr15, f)
    assert stress == pytest.approx(4 / 60) and round(float(stress), 4) == 0.0667
    assert base == pytest.approx(2 / 60) and round(float(base), 4) == 0.0333
    assert price > 0
    # twice the base round trip is the stress round trip, not twice the stress
    assert costs.cost_atr15(cfg, "base", atr15, f, cfg["costs.etf.gate_multiple_of_base"]) == pytest.approx(stress)
    # delta = 2 x the mean stress round-trip cost in ATR15 units
    assert costs.target_delta(cfg, [0.60, 0.40], 1.0) == pytest.approx(2 * (4 / 60 + 4 / 40) / 2)
    # a split factor of 4 makes each adjusted share a quarter of a real share's cost
    assert costs.cost_atr15(cfg, "stress", atr15, 4.0) == pytest.approx(1 / 60)
    # economic value: outcome 0.20 ATR15 -> V = 0.20 - 0.0333, 2x check = 0.20 - 0.0667
    v = costs.economic_value(cfg, [0.20], [atr15], f)
    assert v["V"] == pytest.approx(0.20 - 2 / 60) and v["V_2x"] == pytest.approx(0.20 - 4 / 60)
    assert v["gate_2x_positive"]
    assert not costs.economic_value(cfg, [0.05], [atr15], f)["gate_2x_positive"]


def test_revised_q_rows_marked():
    rules = (ROOT / "docs" / "rules_lab5.md").read_text(encoding="utf-8")
    rows = {int(m.group(1)): m.group(0) for m in re.finditer(r"^\| Q(\d+) \|.*$", rules, re.M)}
    assert sorted(rows) == list(range(1, 83))
    for q in (4, 5, 26, 27, 31, 36):
        assert "Revised by owner review (2026-12-08)" in rows[q] and "Old default" in rows[q], q
