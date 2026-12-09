"""Lab 5 config loader, the 84-test list and the rules-hash check.

config/lab5.yaml is the only source of numbers. The loader fails on any missing key, on an empty
value (except the keys in NULLABLE, which the owner fills later), and on a malformed definition
or hypothesis block. It reuses lab2.config.Config (dotted access that fails loudly) read-only."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import yaml

from lab2.config import ROOT, Config

LAB5_CONFIG = ROOT / "config" / "lab5.yaml"

# Files hashed in results/rules_lab5.sha256, in this order.
HASHED = ("docs/rules_lab5.md", "config/lab5.yaml", "results/lab5_plan.md")

# Every key the Lab 5 code may read. A missing one stops the loader.
REQUIRED = (
    "lab", "rules_version", "base_config", "approval.rules_v1_0", "approval.plan",
    "approval.pass_thresholds", "approval.q45_to_q49", "approval.stage1a",
    "approval.amendment_a1", "approval.revision3_roadmap", "approval.replay_tool", "approval.official_replay", "approval.rule_elicitation_protocol", "approval.d1_fix", "approval.play_to_end",
    "chart_review.review_status", "chart_review.scoring_enabled", "chart_review.scoring_reenabled_by",
    "ledgers.status", "ledgers.fwer_combined", "ledgers.A.name", "ledgers.A.fwer", "ledgers.A.holm_split.P",
    "ledgers.A.holm_split.I", "ledgers.B.name", "ledgers.B.fwer", "ledgers.exploratory_fdr", "ledgers.test_ceiling",
    "ledgers.power_ceilings", "ledgers.replay_hypotheses_max",
    "outcomes.multi_session.max_sessions", "outcomes.multi_session.ambiguous_bar", "outcomes.multi_session.gap_fill",
    "outcomes.multi_session.open_at_end", "replay_exclusion.buffer_sessions",
    "replay.protocol",
    "replay.protocol_hash",
    "replay.manifest",
    "replay.episode_dir",
    "replay.pool_start",
    "replay.pool_end",
    "replay.symbols",
    "replay.episode_sessions",
    "replay.lookback_sessions",
    "replay.strata.lookback_sessions",
    "replay.strata.daily_atr_length",
    "replay.strata.vol_trailing_sessions",
    "replay.strata.vol_min_history",
    "replay.strata.vol_top_quantile",
    "replay.strata.er_trending_min",
    "replay.strata.trend_return_atr_min",
    "replay.strata.er_ranging_max",
    "replay.strata.order",
    "replay.min_candidates_per_stratum",
    "replay.official_per_stratum",
    "replay.practice_episodes",
    "replay.reserve_episodes",
    "replay.min_gap_sessions",
    "replay.seed",
    "replay.seed_streams.official",
    "replay.seed_streams.reserve",
    "replay.seed_streams.practice",
    "replay.seed_streams.holdout_split",
    "replay.scale_to",
    "replay.exclusion_stop_fraction",
    "replay.checkpoints_et",
    "replay.advance_tf",
    "replay.panels",
    "replay.min_history_bars.4h",
    "replay.min_history_bars.1h",
    "replay.min_history_bars.15m",
    "replay.min_history_bars.5m",
    "replay.tags.intent",
    "replay.tags.entry_type",
    "replay.tags.context",
    "replay.tags.reason",
    "replay.tags.modify_reason",
    "replay.tags.confidence",
    "replay.execution.market_fill",
    "replay.execution.stop_type",
    "replay.execution.target_type",
    "replay.execution.gap_fill",
    "replay.execution.ambiguous_bar",
    "replay.execution.modify_effective",
    "replay.execution.open_at_end",
    "replay.execution.costs_in_tool",
    "replay.agreement.level_atr15",
    "replay.agreement.anchor_bars",
    "replay.agreement.anchor_atr15",
    "replay.agreement.entry_atr15",
    "replay.agreement.stop_target_atr15",
    "replay.agreement.decision_window_5m_bars",
    "replay.agreement.holdout_fraction",
    "replay.agreement_baseline.trend_1h_lookback_bars",
    "replay.agreement_completed_flag",
    "replay.official_build.id_prefix",
    "replay.official_build.id_seed_stream",
    "replay.official_build.map",
    "replay.official_build.strip_fields",
    "replay.official_build.single",
    "replay.official_build.split_dir",
    "replay.official_build.split_code",
    "replay.official_build.split_episodes",
    "replay.official_build.code_max_bytes",
    "replay.official_build.publish_max_bytes",
    "periods.dev_start", "periods.dev_end", "periods.dev_end_close",
    "periods.legacy_holdout_start", "periods.legacy_holdout_end",
    "periods.buffer_start", "periods.buffer_end", "periods.p1_start",
    "periods.stability_years", "periods.stability_min_events_per_year",
    "periods.stability_same_sign_fraction",
    "lock.tz", "lock.unlock_flag", "lock.frozen_spec", "lock.frozen_hash", "lock.spec_lab_tag",
    "lock.ledger", "lock.running_ledger", "lock.rules_hash", "lock.allowed_symbols",
    "data.source", "data.feed", "data.adjustment", "data.timeframe_min", "data.cache_dir",
    "data.split_check", "data.daily_adjustments", "data.split_ratio_tolerance",
    "data.futures_downloads",
    "instruments.primary", "instruments.descriptive", "instruments.futures_feasibility",
    "instruments.futures_tests",
    "bars.anchor", "bars.tf_min.5m", "bars.tf_min.15m", "bars.tf_min.1h", "bars.tf_min.4h",
    "bars.decision_tf", "bars.internal_tf", "bars.major_tf", "bars.context_tf", "bars.execution_tf",
    "atr.length", "atr.method", "atr.tf", "atr.threshold.length", "atr.threshold.method",
    "atr.threshold.tf_rule", "atr.threshold.timeframes", "atr.threshold.taken_at",
    "atr.threshold.across_sessions", "atr.move_before_usable.primary",
    "atr.move_before_usable.secondary",
    "structure.extreme_time.resolution_min", "structure.extreme_time.ties",
    "structure.extreme_time.lag_primary", "structure.extreme_time.lag_secondary",
    "structure.extreme_time.lag_units", "structure.source", "structure.carried_forward_max", "structure.revisions_allowed",
    "structure.stage1a_values", "structure.timeframes", "structure.trend_readings",
    "structure.trend_default", "structure.trend_pivots.last_two_pivots",
    "structure.trend_pivots.last_three_pivots", "structure.definitions",
    "events.break_buffer_atr", "events.touch_tolerance_atr", "events.in_flight_min",
    "events.neutral_state", "events.H2.min_age_bars", "events.H4.near_miss_atr",
    "events.H6.retest_window_bars", "events.H6.cap_at_session_close",
    "events.H8.min_leg_atr", "events.H8.correction_trigger",
    "outcomes.price", "outcomes.primary_horizon_min", "outcomes.secondary_horizons_min",
    "outcomes.window_inside_session", "outcomes.delay_curve_bars",
    "controls.per_event", "controls.with_replacement", "controls.balance_smd_max", "controls.exact",
    "controls.tod_bucket_min", "controls.atr_pct_lookback_sessions", "controls.atr_pct_bin",
    "controls.level_distance_bin_atr", "controls.gap.atrd_length", "controls.gap.threshold_atrd",
    "controls.H1.break_size_bin_atr", "controls.H1.prior_move_min", "controls.H1.prior_move_bin_atr",
    "controls.H2.placebo_offset_atr", "controls.H2.placebo_clear_atr",
    "controls.H2.age_bin_edges_bars", "controls.H3.age_bin_edges_bars",
    "controls.H3.distance_bin_atr", "controls.H6.depth_tolerance_atr",
    "controls.H6.level_clear_atr", "controls.H8.extreme_distance_bin_atr",
    "controls.permutation_null.block", "controls.permutation_null.keep_intraday_time",
    "controls.permutation_null.reps", "controls.permutation_null.seed",
    "stats.cluster", "stats.sides", "stats.bootstrap.reps", "stats.bootstrap.seed",
    "stats.bootstrap.block", "stats.bootstrap.statistic",
    "stats.tier1.fwer", "stats.tier1.family_alpha.P", "stats.tier1.family_alpha.I",
    "stats.tier1.procedure", "stats.tier2.fdr", "stats.tier2.procedure",
    "stats.maxt.reps", "stats.maxt.seed", "stats.maxt.null_model",
    "stats.earlier_tests.mode", "stats.earlier_tests.prior_counted",
    "stats.earlier_tests.stricter_alternative_added_to_P", "stats.earlier_tests.repeats_flagged",
    "budget.tier1_P", "budget.tier1_I", "budget.tier2_robustness", "budget.tier2_regime",
    "budget.total", "budget.running_total_after",
    "regime.daily_sma_sessions", "regime.known_at", "regime.daily_bars_from",
    "power.target_power", "power.delta_cost_multiple", "power.planning_delta_atr",
    "power.planning_deff", "power.planning_sigma_atr", "power.level_denominators",
    "costs.etf.basis", "costs.etf.base_per_share_side", "costs.etf.stress_per_share_side",
    "costs.etf.gate_case", "costs.etf.units", "costs.etf.sides_per_round_trip",
    "costs.etf.gate_multiple_of_base", "costs.futures.commission_per_side", "costs.futures.slippage_ticks_base",
    "costs.futures.slippage_ticks_stress", "costs.futures.specs_verified",
    "chart_review.charts", "chart_review.strata.bullish", "chart_review.strata.bearish",
    "chart_review.strata.no_majority", "chart_review.thresholds_on",
    "chart_review.revision_strata.bullish", "chart_review.revision_strata.bearish",
    "chart_review.revision_strata.no_majority",
    "chart_review.min_per_year", "chart_review.years", "chart_review.window_start",
    "chart_review.window_end", "chart_review.alternate_symbols", "chart_review.seed",
    "chart_review.state_vote_min", "chart_review.panels.4h_bars", "chart_review.panels.1h_bars",
    "chart_review.panels.15m_sessions", "chart_review.panels.5m_sessions",
    "chart_review.match_bars", "chart_review.match_atr", "chart_review.thresholds_status",
    "chart_review.thresholds.major_recall", "chart_review.thresholds.major_precision",
    "chart_review.thresholds.trend_state_agreement",
    "chart_review.thresholds.protected_level_agreement",
    "chart_review.thresholds.late_lag_multiple", "chart_review.revision_charts",
    "event_charts.per_hypothesis",
    "stage1a.s6_quartile_percentile.3", "stage1a.s6_quartile_percentile.4", "stage1a.truncation_test.t_per_symbol",
    "stage1a.truncation_test.seed", "stage1a.selection.one_chart_per_session",
    "stage1a.selection.min_context_bars", "stage1a.selection.min_major_bars",
    "stage1a.selection.fallback", "stage1a.chart.page_in", "stage1a.chart.dpi",
    "stage1a.chart.bar_label_every", "stage1a.chart.font_size", "stage1a.chart.prices",
    "stage1a.chart.show_symbol", "stage1a.chart.show_dates", "stage1a.chart.prior_day_levels",
    "stage1a.scoring.one_to_one",
    "prospective.first_month_end_on_or_after", "prospective.deadline",
    "prospective.effect_shrink", "prospective.target_power", "prospective.allowed_look",
    "prospective.snapshot_schedule",
    "tests.horizon_min", "tests.definition_slots", "tests.pooled_group", "tests.single_groups",
    "tests.hypotheses",
    "stats.tier1.status",
    "ledgers.B.holm_split.P",
    "ledgers.B.holm_split.I",
    "replay.agreement_bootstrap.reps", "replay.agreement_bootstrap.seed",
    "a2.definitions.primary",
    "a2.definitions.robust1",
    "a2.definitions.robust2",
    "a2.levels.swing_roles",
    "a2.levels.zone_merge_atr15",
    "a2.levels.lookback_sessions",
    "a2.levels.min_age_bars",
    "a2.levels.reference",
    "a2.levels.touch_tolerance_atr15",
    "a2.levels.stop_buffer_atr15",
    "a2.levels.min_reward_risk",
    "a2.levels.placebo_offset_atr15",
    "a2.levels.placebo_clear_atr15",
    "a2.matching.first_year", "a2.matching.year_band", "a2.context.reversal_window_bars_1h",
    "a2.transition.ltf_window_bars_15m", "a2.transition.ltf_definition", "a2.transition.ltf_kind",
    "a2.ema.periods",
    "a2.ema.timeframes",
    "a2.ema.warmup_bars",
    "a2.ema.slope_lookback",
    "a2.ema.crossing_window",
    "a2.ema.crossing_min",
    "a2.ema.percentile_sessions",
    "a2.ema.percentile",
    "a2.ema.established_bars",
    "a2.ema.transition_window",
    "a2.ema.hysteresis",
    "a2.ema.k_primary",
    "a2.ema.k_robust",
    "a2.ema.variant_primary",
    "a2.ema.variant_robust",
    "a2.ema.invalid_bar_exclusion",
    "a2.models.ridge_alphas",
    "a2.models.inner_folds",
    "a2.models.walk_forward_test_years",
    "a2.models.purge_sessions",
    "a2.models.permutation_reps",
    "a2.models.cluster_bootstrap_reps",
    "a2.q4.window_1h_bars",
    "a2.q4.margin_risk_difference",
    "a2.q5.margin_auc",
    "a2.multi_session.max_sessions",
    "a2.multi_session.descriptive_sessions",
    "a2.null_check.sims", "a2.null_check.boot_reps", "a2.null_check.perm_reps", "a2.null_check.model_sims", "a2.null_check.model_perm_reps",
    "a2.null_check.tolerance_se",
    "a2.null_check.seed",
)

# Keys that may stay empty (null) until the owner supplies a value. Nothing is invented for them.
NULLABLE = ("chart_review.scoring_reenabled_by", "costs.futures.commission_per_side")

DEFINITION_IDS = ("S0", "S1", "S2", "S3", "S4", "S5", "S6")
HYPOTHESIS_IDS = ("H1", "H2", "H3", "H4", "H6", "H8")


class ConfigError(KeyError):
    pass


def _get(d: dict, dotted: str) -> Any:
    node: Any = d
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            raise ConfigError(f"config/lab5.yaml is missing '{dotted}'")
        node = node[part]
    return node


def validate(d: dict) -> None:
    """Fail on any missing or empty key and on malformed definition or hypothesis blocks."""
    for key in REQUIRED:
        if _get(d, key) is None and key not in NULLABLE:
            raise ConfigError(f"config/lab5.yaml has no value for '{key}'")
    defs = _get(d, "structure.definitions")
    if tuple(sorted(defs)) != DEFINITION_IDS:
        raise ConfigError(f"structure.definitions must be exactly {DEFINITION_IDS}")
    for sid, spec in defs.items():
        if "name" not in spec or "default" not in spec:
            raise ConfigError(f"definition {sid} needs a name and a default point")
        for param, value in spec["default"].items():
            grid = spec.get(param)
            if not isinstance(grid, list) or value not in grid:
                raise ConfigError(f"definition {sid}: default {param}={value} is not on its grid")
    if _get(d, "structure.trend_default") not in _get(d, "structure.trend_readings"):
        raise ConfigError("structure.trend_default must be one of structure.trend_readings")
    hyps = _get(d, "tests.hypotheses")
    if tuple(hyps) != HYPOTHESIS_IDS:
        raise ConfigError(f"tests.hypotheses must be exactly {HYPOTHESIS_IDS}, in that order")
    for hid, spec in hyps.items():
        if not spec.get("control") or not spec.get("events"):
            raise ConfigError(f"hypothesis {hid} needs a control and events")
        for ev in spec["events"]:
            for field in ("key", "event", "direction"):
                if field not in ev or ev[field] is None:
                    raise ConfigError(f"hypothesis {hid}: an event lacks '{field}'")
            if ev["direction"] not in (1, -1):
                raise ConfigError(f"hypothesis {hid} {ev['key']}: direction must be 1 or -1")


def load(path: str | Path = LAB5_CONFIG) -> Config:
    d = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        raise ConfigError("config/lab5.yaml is empty or not a mapping")
    validate(d)
    return Config(d)


def test_list(cfg: Config) -> list[dict]:
    """The pre-registered inferential tests, in plan order: Tier 1 family P, Tier 1 family I,
    Tier 2 definition robustness, Tier 2 regime interaction. IDs are unique by construction."""
    pooled, singles = cfg["tests.pooled_group"], cfg["tests.single_groups"]
    slots = cfg["tests.definition_slots"]
    h = cfg["tests.horizon_min"]
    cells = [(hid, spec["control"], ev) for hid, spec in cfg["tests.hypotheses"].items()
             for ev in spec["events"]]

    def row(tid, tier, family, hid, control, ev, slot, group, stat):
        return {"id": tid, "tier": tier, "family": family, "hypothesis": hid, "event": ev["event"],
                "key": ev["key"], "direction": ev["direction"], "slot": slot, "group": group,
                "horizon_min": h, "control": control, "statistic": stat}

    out = []
    for hid, control, ev in cells:
        out.append(row(f"T1P-{hid}-{ev['key']}", 1, "P", hid, control, ev, slots[0], pooled, "delta"))
    for hid, control, ev in cells:
        for g in singles:
            out.append(row(f"T1I-{hid}-{ev['key']}-{g}", 1, "I", hid, control, ev, slots[0], g, "delta"))
    for hid, control, ev in cells:
        for slot in slots[1:]:
            out.append(row(f"T2D-{hid}-{ev['key']}-{slot.upper()}", 2, "D", hid, control, ev, slot,
                           pooled, "delta"))
    for hid, control, ev in cells:
        out.append(row(f"T2R-{hid}-{ev['key']}", 2, "R", hid, control, ev, slots[0], pooled,
                       "delta_200d_up_minus_down"))
    return out


def read_hash_file(root: Path = ROOT, cfg: Config | None = None) -> dict[str, str]:
    cfg = cfg or load(root / "config" / "lab5.yaml")
    text = (root / cfg["lock.rules_hash"]).read_text(encoding="utf-8")
    return {line.split()[1]: line.split()[0] for line in text.splitlines() if line.strip()}


def current_hashes(root: Path = ROOT) -> dict[str, str]:
    return {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in HASHED}


def check_rules_hash(root: Path = ROOT) -> None:
    """Refuse to run unless the rules, the config and the plan match results/rules_lab5.sha256."""
    if not (root / load(root / "config" / "lab5.yaml")["lock.rules_hash"]).exists():
        raise SystemExit("Lab 5 hash file results/rules_lab5.sha256 is missing: refused.")
    want = read_hash_file(root)
    for path, digest in current_hashes(root).items():
        if want.get(path) != digest:
            raise SystemExit(f"Lab 5 hash mismatch on {path}: refused.")
