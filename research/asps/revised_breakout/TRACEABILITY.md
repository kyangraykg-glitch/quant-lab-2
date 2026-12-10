# Traceability Matrix — owner decisions → rules → code → tests

Line numbers refer to the committed `rb.py` and `adapter.py`. All tests are in `tests/test_rb.py`.

A passing test is evidence that the code does what the rule says on the constructed case. It is **not** evidence of
profitability, and not of fidelity on real data.

| OD / source | Rule (SPEC.md) | Code | Tests |
|---|---|---|---|
| OD-5 (inherited) | R-REC1 levels: significant zones from Z[k−1], edge z1 | `rb.recognize` 65-80; `sig_zones` 59 | `test_R_REC1_basic_breakout_and_plan`, `test_R_REC3_zones_known_before_break_candle_only`, `test_R_REC4_insignificant_zone_not_recognised` |
| OD-5 | R-REC2 buffered previous-close crossing, equality | `rb.recognize` 77-84 | `test_R_REC2_buffered_crossing_equality` |
| OD-3 | R-TL line known at k−1, projected to k | `rb.recognize` 82-84; `adapter.trendline_prior` 48-88 | `test_R_TL_prior_bar_trendline`, `test_R_TL_adapter_snapshot_at_k_minus_1` |
| OD-10 | R-DUP suppression of standing equivalents; re-break after invalidation | `rb.recognize` 88-97 | `test_R_DUP_active_suppressed_and_expired_still_suppressed_within_26`, `test_R_DUP_rebreak_after_invalidation_new_lineage`, `test_R_DUP_rebreak_needs_full_buffered_cross` |
| OD-10 | R-BOOK4 one fill per lineage; no re-break after a filled predecessor | `rb.setup_book` 443-480 (`predecessor_filled`); `rb.portfolio` (`lineage_already_filled`, `predecessor_filled`) | `test_R_DUP_rebreak_after_fill_suppressed_one_fill_per_lineage`, `test_R_PF_capacity_and_one_fill_per_lineage` |
| OD-2 | R-VETO combined opposing 1H structure + loose EMA | `rb.recognize` 102-108 | `test_R_VETO_combined_opposing_restriction` |
| OD-6 | R-LIFE invalidation / retest / expiry | `rb.recognize` 109-127 | `test_R_CONF_invalidation_ends_opportunity`, `test_R_CONF_retest_transition_and_observation`, `test_R_CONF_window_16_and_developing` |
| OD-6 | R-CONF1 strict close beyond H[k]; 16-bar window; developing | `rb.evaluate` 228-271; `decision_bars` 222 | `test_R_CONF_strict_beyond_breakout_extreme`, `test_R_CONF_window_16_and_developing` |
| OD-6 | R-CONF2 retest transition | `rb.recognize` 118-120 | `test_R_CONF_retest_transition_and_observation` |
| OD-6 | R-CONF3 B1 safeguards | `rb.candle` 42; `recognize` 98-101; `evaluate` 241 | `test_R_CONF_B1_safeguards` |
| Inherited | R-CLOCK decision window, last bar | `rb.clock_ok` 50 | `test_R_CLOCK_decision_window_and_last_bar` |
| Inherited | R-MASK reserved sessions (k, q−1, q) | `rb.evaluate` 238-239 | `test_R_MASK_reserved_sessions_never_traded` |
| §3 | R-GRADE diagnostics without thresholds | `rb.observe` 205-219 (read by no gate) | `test_R_GRADE_independent` |
| OD-7 | R-STOP1 candidates (conf ≤ k, extreme in [k−26, k−1]) | `rb.select_stop` 132-141 | `test_R_STOP_only_swings_confirmed_by_k`, `test_R_STOP_no_breakout_candle_fallback_and_window` |
| OD-7 | R-STOP2 intact: close-through fails, wick does not; buffered pre-entry breach rejects | `rb.select_stop` 143-145 | `test_R_STOP_latest_intact_wick_is_not_failure`, `test_R_STOP_pre_entry_buffer_breach_rejects` |
| OD-7 | R-STOP3 deterministic older-swing selection (leg origin) | `rb.select_stop` 147-158 | `test_R_STOP_close_through_breaks_swing_older_leg_origin_used`, `test_R_STOP_older_swing_must_be_leg_origin`, `test_R_STOP_deterministic_selection_order` |
| OD-7 | R-STOP4 no fallback, no widening, unassessable | `rb.select_stop` 158; `evaluate` (stop_unassessable) | `test_R_STOP_no_breakout_candle_fallback_and_window`, `test_R_STOP_pre_entry_buffer_breach_rejects` |
| OD-9 | R-PLAN1 A, ρ, T = A + ρ | `rb.plan` 171-177 | `test_R_REC1_basic_breakout_and_plan`, `test_R_PLAN_open_space_permitted_destination_not_target` |
| OD-12 | R-PLAN2 economics ≤ 0.10R (ρ ≥ $0.80) | `rb.plan` 178-179 | `test_R_PLAN_economics_boundary` |
| OD-8 / OD-9 | R-PLAN3 significant obstacles only, `<` T | `rb.plan` 180-183 | `test_R_PLAN_obstacle_inside_1R_rejects_equality_passes`, `test_R_PLAN_ordinary_fractals_and_weak_zones_do_not_block`, `test_R_PLAN_horizon_sources_and_4h_obstacle` |
| OD-8 | R-PLAN4 horizon destinations (room only) | `rb.destination` 162-168; `plan` 184-187 | `test_R_PLAN_open_space_permitted_destination_not_target`, `test_R_PLAN_horizon_sources_and_4h_obstacle` |
| OD-9 | R-PLAN5 cap = min(allowance, (T+stop)/2, destination ceiling); C1 | `rb.plan` 188-195 | `test_R_PLAN_cap_equals_anchor_C1`, `test_R_PLAN_actual_rr_ge_1_for_any_fill_at_or_under_cap` |
| OD-11 | R-BOOK1 shared plan, independent books, quantities | `rb.setup_book` 443; `manage` (quantity) | `test_R_BOOK_independent_books_same_plan` |
| OD-11 / OD-1 | R-BOOK2 swing thesis; missing protected structure → intraday only | `rb.evaluate` 266-268; `horizon_status` 273 | `test_R_BOOK_missing_protected_structure_intraday_only`, `test_R_BOOK_swing_thesis_requires_structure_and_protected_level` |
| Inherited | R-BOOK3 gate order, rearm consumption | `rb.horizon_status` 273; `stale` 284; `setup_book`; `portfolio` | `test_R_PF_cancel_above_cap_and_rearm` |
| OD-11 | R-PF1 priority (final 2h), one plan per lineage | `rb.portfolio` 507-523; `final_two_hours` 55 | `test_R_PF_priority_intraday_before_final_2h_swing_inside` |
| Inherited | R-PF2 capacity 1 per instrument / 2 total | `rb.portfolio` 527 | `test_R_PF_capacity_and_one_fill_per_lineage` |
| Inherited | R-PF3 15-minute submission duplicate | `rb.portfolio` 494, 524 | `test_R_PF_submission_duplicate_15_minutes` |
| Corrected execution | R-EXE1 latency, cap, cancellation | `rb.submit` 433 → `model.arrival` | `test_R_PF_cancel_above_cap_and_rearm`, `test_R_ACC_fill_based_risk_rr_and_costs_once` |
| Corrected execution | R-EXE2 precedence, stop-first, gap fills, trade-through | `rb.run_exit` 338-358 | `test_R_EXIT_stop_first_and_target_gap`, `test_R_EXIT_immediate_stop_on_entry_minute_and_target_needs_trade_through` |
| OD-14 | R-EXIT1 only four automatic exits | `rb.manage` 403; `run_exit` | `test_R_EXIT_deterioration_is_diagnostic_only`, `test_R_EXIT_*` |
| OD-13 | R-EXIT2 deadlines on the actual calendar and early closes | `rb.horizon_end` 290 | `test_R_EXIT_deadline_label_intraday`, `test_R_EXIT_swing_three_sessions_with_early_close` |
| OD-1 | R-PROT genuine level exposure | `adapter.protected_series` 36-45 | `test_R_PROT_genuine_level_exposed_and_internal_swing_not_substituted` |
| OD-1 | R-PROT persistence after a 15m CHoCH; completed 1H close; strict | `rb.protected_ref_series` 296; `protected_exit_minute` 308-324 | `test_R_PROT_choch_clears_adapter_but_rb_reference_persists`, `test_R_EXIT_reference_persists_after_15m_choch`, `test_R_EXIT_protected_1h_invalidation_completed_candle`, `test_R_EXIT_reference_equality_does_not_exit`, `test_R_EXIT_protected_applies_to_intraday_when_reference_exists` |
| OD-4 | R-DET reset; diagnostic only | `rb.det_log` 377-400 | `test_R_DET_warning_resets_on_close_beyond_F`, `test_R_EXIT_deterioration_is_diagnostic_only` |
| §4 / audit 1.1 | R-LBL exit classification | `rb.run_exit` (labels) | `test_R_EXIT_deadline_label_intraday` |
| §4 / audit 1.10 | R-EXC excursions, fill to exit | `rb.excursions` 361-374 | `test_R_EXIT_no_post_exit_excursion`, `test_R_EXIT_intrabar_target_excludes_unordered_low` |
| OD-12 | Accounting fields | `rb.manage` 414-430 | `test_R_ACC_fill_based_risk_rr_and_costs_once`, `test_R_ACC_max_permissible_entry_risk` |
| §5 | Comparisons 2 and 3 on identical fills | `rb.al15_exit_minute` 327; `same_entry_comparison` 546 | `test_R_CMP_same_entry_benchmark_vs_structural` |
| OD-2 | EMA crosses, broad alignment, transitions, warm-up, restart; loose = classifier | `adapter.ema_obs` 91-127; `ema_on_15m` 130 | `test_R_EMA_cross_definitions_warmup_and_restart`, `test_R_EMA_loose_alignment_matches_classifier`, `test_R_EMA_broad_alignment_definition` |
| §3 | Short side mirror | `adapter._norm_bars` 140; `build_ctx` | `test_R_SYM_short_side_mirror` |
| §6 | Causality: truncated = extended; nothing after the exit is read | whole decision path | `test_R_CAUSAL_truncated_equals_extended` (6 seeds), `test_R_CAUSAL_exit_uses_no_minute_after_the_exit` (4 seeds) |
| §6 | Determinism | whole path | `test_R_DETERMINISM_repeat_runs_identical` |
| §10 | Historical runs refused | `run_rb.guard` 28 | `test_R_AUTH_runner_refuses_without_authorization` |
| §6 | Frozen spec, benchmarks, results preserved | `verify_frozen.py`; `spec.sha256` | `test_R_FREEZE_spec_hash`; `verify_frozen.log` |
| §3 | A / C / D observational only | `adapter.observe_A_D` 191; `recognize` (retests) | `test_R_CONF_retest_transition_and_observation` (C never executes) |

**Coverage notes (honest gaps):**
- `adapter.build_ctx` is the assembly of inherited engine output and has not been executed. Running it needs the
  development data, which is historical data, and this was not authorized. Its components (`protected_series`,
  `trendline_prior`, `ema_obs`, `_norm_bars`) are tested on synthetic inputs. The assertion inside `build_ctx` that the
  1H structure state matches the engine's `st1h` will run on first authorized use.
- `adapter.observe_A_D` and `run_rb.main` have not been executed, for the same reason.
- Deterioration logging on 5m is exercised through the same `det_log` code as 15m; the synthetic worlds supply the 15m
  timeframe only.
