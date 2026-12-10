# Traceability Matrix — owner decisions → rules → code → tests

## Revision 4 (final approval → code → tests)

| § | Rule (SPEC.md) | Code | Tests |
|---|---|---|---|
| 1 | R4-A-R3-1 older reference eligible pre-entry after a post-break failure of the latest; subgroup reported | `rb.select_stop` (unchanged), `analyze_hist.stop_quality` | `test_R4_STOP_a_r3_1_older_reference_after_latest_fails_post_break`, `test_R4_ANALYSIS_on_synthetic_run` |
| 2 | R4-RUN preflight, spec record, benchmark, clean tree, new output dir, provenance, cache deletion | `run_rb.historical_preflight`, `verify_spec_record`, `verify_contexts`, `main` | `test_R4_HIST_complete_run_records_provenance_and_deletes_cache`, `test_R4_HIST_aborts_before_data_on_each_failed_safeguard`, `test_R4_HIST_spec_record_mismatch_aborts`, `test_R4_HIST_context_invariant_failure_aborts_and_deletes_cache`, `test_R_AUTH_runner_refuses_without_authorization` |
| 3 | R4-DD drawdown labels | `run_rb.portfolio_equity` | `test_R4_ACCT_approximate_intraminute_label`, `test_R3_ACCT_*` |
| 7-10 | R4-CMP comparisons, funnel, diagnostics, criteria | `rb.same_entry_comparison`, `run_rb.run_pipeline`, `analyze_hist.py` | `test_R4_ANALYSIS_on_synthetic_run`, `test_R_RUNNER_synthetic_end_to_end` |

## Revision 3 (audit § → rule → code → tests)

Line numbers refer to the revision-3 files in this commit. All tests are in `tests/test_rb.py` (116 test functions,
126 cases). Rows here supersede earlier rows for the same rule. A passing test shows that the code implements the
rule on the constructed case. It says nothing about profitability or about fidelity on real data.

| § | Rule (SPEC.md) | Code | Tests |
|---|---|---|---|
| 3 | R3-STOP activation at the fractal confirmation close; buffer fixed at activation (ref_id, ts, ATR, price) | `rb.swing_reference` 157 | `test_R3_STOP_validity_under_atr_contraction`, `test_R3_STOP_atr_expansion_cannot_revive_breached_reference` |
| 3 | Breach permanent; structural failure separate from protective breach | `rb.swing_reference` 157 | `test_R3_STOP_atr_expansion_cannot_revive_breached_reference`, `test_R3_STOP_structural_invalidation_stays_binding`, `test_R_STOP_pre_entry_buffer_breach_rejects` |
| 3 | Older leg-origin fallback only if itself valid; superseded refs and A-R3-1 flag recorded | `rb.select_stop` 187 | `test_R3_STOP_valid_older_leg_origin_fallback_records_superseded`, `test_R_STOP_older_swing_must_be_leg_origin`, `test_R_STOP_close_through_breaks_swing_older_leg_origin_used` |
| 4 | R3-PROT activation at first exposure; checks only after activation; completed bars | `rb.protected_stop` 216 | `test_R3_STOP_protected_activation_without_preactivation_contamination`, `test_R_STOP_1h_alternative_rejected_when_broken_or_breached` |
| 4 | Swing-only alternative; never after economic rejection | `rb.horizon_stop` 242 | `test_R3_STOP_no_substitution_after_economic_rejection`, `test_R_STOP_no_substitution_after_economic_rejection_then_rearm`, `test_R_STOP_swing_1h_alternative_when_no_15m_stop` |
| 5 | R3-LINEAGE duplicate recognition unchanged | `rb.recognize` 80, `rb._active_at` 68 | `test_R_DUP_duplicate_of_already_filled_lineage`, `test_R_DUP_multiple_nearby_levels` |
| 5 | Re-break blocked per bar only while an equivalent position is open at t | `rb.equivalent_open_position` 696, `rb.setup_book` 707, `rb.portfolio` 753 | `test_R_DUP_rebreak_after_fill_suppressed_one_fill_per_lineage`, `test_R_DUP_rebreak_while_position_open_then_fills_after_closure` |
| 5 | New breakout after termination and closure evaluated on its merits; no chained block | same | `test_R_DUP_new_breakout_after_termination_and_closure`, `test_R_DUP_chained_rebreaks_one_fill` |
| 5 | Causal status at the decision time (truncation identical) | same | `test_R_DUP_rebreak_while_position_open_then_fills_after_closure` (truncated comparison), `test_R_CAUSAL_*` |
| 5 | One fill per lineage; portfolio capacity | `rb.portfolio` 753 | `test_R_PF_capacity_and_one_fill_per_lineage` |
| 6 | R3-RETEST retest ends B before the same-candle decision; C observation kept | `rb.recognize` 80 (`b_last`), `rb._retest_obs` 74 | `test_R_CONF_retest_transition_and_observation`, `test_R_DUP_expired_vetoed_and_retest_transitioned_do_not_suppress` |
| 7 | R3-OBST obstacle / destination / minor-level fields | `rb.plan` 259, `rb.destination` 250 | `test_R3_DIAG_unsuccessful_rows_complete`, `test_R_PLAN_horizon_sources_and_4h_obstacle` |
| 8 | R3-ACCT chronological minute-marked equity, conservative bound | `run_rb.portfolio_equity` 135 | `test_R3_ACCT_simultaneous_unrealized_losses_two_instruments`, `test_R3_ACCT_chronological_order_not_exit_order` |
| 8 | Max-entry-risk weighting; exposure | `rb.manage` 579, `run_rb.exposure` 193 | `test_R3_ACCT_max_entry_risk_weighting` |
| 8 | Approximation labelled | `run_rb._marked_dd` 51, `run_rb.stats` 88 | `test_R_RUNNER_stats_definitions`, `test_R_RUNNER_synthetic_end_to_end` |
| 9 | R3-EXC excursion bounds | `rb.excursions` 524 | `test_R3_EXC_target_trade_through_bounds`, `test_R_CAUSAL_exit_uses_no_minute_after_the_exit` |
| 10 | R3-DIAG complete unsuccessful rows | `rb.decision_record` 666, `run_rb.run_pipeline` 270 | `test_R3_DIAG_unsuccessful_rows_complete` |
| 11 | R3-BENCH checksum + keys; per-book paired comparison with week-block CI | `run_rb.load_benchmark` 250, `run_rb.paired_comparison` 216, `run_rb.week_block_ci` 72 | `test_R3_BENCH_missing_keys_and_wrong_checksum_rejected`, `test_R3_BENCH_spec_pins_frozen_capped_results`, `test_R3_BENCH_paired_management_reporting` |
| 12 | R3-ASM liquidation per own session, shortened sessions | `assembly_check.ctx_checks` 61 | `test_R3_ASM_incorrect_liquidation_deadline`, `test_R3_ASM_shortened_session_deadline` |
| 12 | Session membership, ordering, OHLC, ATR, masks, date bounds | same | `test_R3_ASM_incorrect_session_membership`, `test_R3_ASM_unauthorized_timeframe_date_bounds_and_masks` |
| 12 | Fractal delay; protected origin/activation/id; trendline; EMA | same; `adapter.verification` 230 | `test_R3_ASM_incorrect_fractal_timing`, `test_R3_ASM_protected_origin_activation_and_id`, `test_R3_ASM_trendline_and_ema_causality` |
| 12 | Preflight scope and fresh cache; valid context passes | `assembly_check.preflight` 217 | `test_R3_ASM_preflight_scope_and_fresh_cache`, `test_R3_ASM_valid_synthetic_context_passes`, `test_R_ASSEMBLY_guard_and_invariants_on_synthetic` |
| 13 | Truncated-vs-extended causality | — | `test_R_CAUSAL_truncated_equals_extended` (6), `test_R_CAUSAL_coverage_across_seeds` (12 seeds) |
| 13 | Spec records | `verify_frozen.py` | `test_R_FREEZE_spec_hash` |

## Revision 2 (amendment → rule → code → tests)

Line numbers refer to the revision-2 `rb.py`, `adapter.py`, `run_rb.py` and `assembly_check.py` in this commit. All
tests are in `tests/test_rb.py` (90 test functions, 100 parametrised cases). The revision-1 table below keeps its
original line numbers, which refer to `rb.py` at `aa47ea8`. Rows it marks superseded are replaced by these rows.

A passing test shows that the code does what the rule says on the constructed case. It is not evidence of
profitability or of fidelity on real data.

| Amendment § | Rule (SPEC.md) | Code | Tests |
|---|---|---|---|
| §2 C1 | R2-CAP flexible cap = min(close + 0.25ρ, (D + stop)/2); no destination → no ceiling | `rb.plan` 205-235, `rb.destination` 196 | `test_R_PLAN_flexible_cap_entry_allowance_binding`, `test_R_PLAN_destination_ceiling_binding`, `test_R_PLAN_open_space_permitted_destination_not_target` |
| §2 C1 | R2-CAP actual RR < 1 permitted and recorded; target and stop fixed; former-C1 flag; max entry risk | `rb.manage` 510-547 | `test_R_PLAN_actual_rr_below_1_recorded_not_rejected`, `test_R_PLAN_target_and_stop_fixed_for_any_fill`, `test_R_ACC_max_permissible_entry_risk`, `test_R_ACC_fill_based_risk_rr_and_costs_once` |
| §2 C1 | Cancellation above the cap (no chasing) | `rb.submit` 550 (`model.arrival`) | `test_R_PLAN_actual_rr_below_1_recorded_not_rejected`, `test_R_PF_cancel_above_cap_and_rearm` |
| §3 | R2-HZN independent plans, caps and destinations per horizon | `rb.evaluate` 355-384, `rb.plan` | `test_R_HZN_independent_plans_and_caps`, `test_R_PLAN_horizon_sources_and_4h_obstacle`, `test_R_BOOK_independent_books_same_plan` |
| §3 | Intraday: 15m stop only, never 1H | `rb.horizon_stop` 188 | `test_R_STOP_swing_1h_alternative_when_no_15m_stop` |
| §3 | Swing: 15m stop when valid; 1H alternative only without a valid 15m stop; validity conditions | `rb.horizon_stop` 188, `rb.protected_stop` 171 | `test_R_STOP_swing_uses_15m_stop_when_valid`, `test_R_STOP_swing_1h_alternative_when_no_15m_stop`, `test_R_STOP_1h_alternative_rejected_when_broken_or_breached` |
| §3 | No stop substitution after economic rejection | `rb.horizon_stop` (economics never consulted) | `test_R_STOP_no_substitution_after_economic_rejection_then_rearm` |
| §3 | Swing thesis; no structure → intraday only | `rb.evaluate` (`swing_thesis`) | `test_R_BOOK_missing_protected_structure_intraday_only`, `test_R_BOOK_swing_thesis_requires_structure_and_protected_level` |
| §3 | Portfolio priority, one plan / one fill per lineage, no conversion | `rb.portfolio` 641-699 | `test_R_PF_priority_intraday_before_final_2h_swing_inside`, `test_R_PF_capacity_and_one_fill_per_lineage` |
| §4 | R2-REARM no consumption; re-evaluation each bar; attempt log | `rb.Attempts` 560-578, `rb.setup_book` 596-638, `rb.portfolio` | `test_R_STOP_no_substitution_after_economic_rejection_then_rearm` (temporary rejection → qualification), `test_R_PF_cancel_above_cap_and_rearm` (cancellation → resubmission) |
| §4 | One order per lineage per decision bar; no attempt cap | `rb.setup_book`, `rb.portfolio` | `test_R_REARM_one_submission_per_lineage_per_bar` |
| §4 | Categories: temporary rejection, cancellation, capacity, invalidation, expiration, retest, fill | `rb._lifecycle_row` 581, books | `test_R_CONF_window_16_and_developing`, `test_R_PF_capacity_and_one_fill_per_lineage`, `test_R_RUNNER_synthetic_end_to_end` |
| §5 | R2-DUP suppression only while active at k (same-bar equivalents are one breakout) | `rb._active_at` 68, `rb.recognize` 74-143 | `test_R_DUP_active_suppressed_and_expired_still_suppressed_within_26`, `test_R_DUP_multiple_nearby_levels` |
| §5 | Expired / vetoed / retest-transitioned / invalidated do not suppress; predecessor recorded | `rb.recognize` | `test_R_DUP_expired_vetoed_and_retest_transitioned_do_not_suppress`, `test_R_DUP_rebreak_after_invalidation_new_lineage` |
| §5 | Chained re-breaks; filled-lineage protection; no duplicate fills | `rb.setup_book` / `rb.portfolio` (`blocked`) | `test_R_DUP_chained_rebreaks_one_fill`, `test_R_DUP_rebreak_after_fill_suppressed_one_fill_per_lineage` |
| §6 | R2-GRADE APv1 grade restored (raw components, total, grade; unmappable recorded) | `rb.apv1_grade` 271-319 | `test_R_GRADE_apv1_preserved_and_mapped` |
| §6 | Grade-independent eligibility, prices and management | `rb.evaluate` (no gate reads grades) | `test_R_GRADE_independent` |
| §7 | R2-EMA observation record; one event per HTF crossover | `adapter.ema_on_15m` 130-153, `rb.ema_record` 251 | `test_R_EMA_unique_htf_crossover_attribution`, `test_R_EMA_cross_definitions_warmup_and_restart`, `test_R_EMA_broad_alignment_definition` |
| §7 | cx al1h agrees with the canonical adapter (engine mapping replicated); difference identified | `adapter.al1h_mismatch` 156, `adapter.build_ctx` | `test_R_EMA_al1h_engine_mapping_agrees_with_adapter`, `test_R_EMA_loose_alignment_matches_classifier` |
| §8 | R2-DET frozen warning reference, recovery strictly beyond it, new warning after recovery | `rb.det_log` 478-507 | `test_R_DET_warning_reference_frozen_through_new_pivot` |
| §8 | Only data before the exit; never an exit | `rb.det_log`, `rb.manage` | `test_R_DET_uses_only_bars_completed_by_the_exit`, `test_R_EXIT_deterioration_is_diagnostic_only` |
| §9 | Excursion bounds; nothing after the exit | `rb.excursions` 455-475 | `test_R_EXIT_excursion_bounds`, `test_R_EXIT_no_post_exit_excursion`, `test_R_EXIT_intrabar_target_excludes_unordered_low`, `test_R_CAUSAL_exit_uses_no_minute_after_the_exit` |
| §9 | Incomplete horizons: data end, masked session (no shortening) | `rb.horizon_sessions` 239, `rb.evaluate` | `test_R_HZN_incomplete_swing_horizon_data_end_and_masked_session` |
| §9 | Early-close deadline | `rb.manage` (flat minute of the actual close) | `test_R_EXIT_swing_three_sessions_with_early_close`, `test_R_EXIT_deadline_label_intraday` |
| §9 | Masks: no recognition, decision, lifecycle change or execution from masked bars | `rb.recognize`, `rb.evaluate`, `rb.horizon_sessions` | `test_R_MASK_reserved_sessions_never_traded`, `test_R_HZN_incomplete_swing_horizon_data_end_and_masked_session` |
| §9 | Scheduled signal ≠ exit cause; no post-exit signal recorded | `rb.manage` | `test_R_EXIT_scheduled_signal_is_not_the_exit_cause` |
| §9 | Risk: planned / actual / max-entry R, 1R weight, exposure, adverse gaps | `rb.manage`, `run_rb.stats` 86, `run_rb.exposure` 125 | `test_R_BOOK_independent_books_same_plan`, `test_R_ACC_adverse_gap_loss_beyond_1R`, `test_R_RUNNER_synthetic_end_to_end` |
| §10 | Runner: ledgers, stats, benchmark verbatim, same-fill comparison, report, exit 0 | `run_rb.run_pipeline` 162, `run_rb.main` 286 | `test_R_RUNNER_synthetic_end_to_end`, `test_R_RUNNER_stats_definitions`, `test_R_CMP_same_entry_benchmark_vs_structural` |
| §10 / §15 | Historical authorization guard | `run_rb.guard_historical` 40 | `test_R_AUTH_runner_refuses_without_authorization` |
| §12 | Causality, truncated vs extended: recognition, decisions, submissions, management | all of `rb.py` | `test_R_CAUSAL_truncated_equals_extended` (6 seeds), `test_R_CAUSAL_coverage_across_seeds`, `test_R_DETERMINISM_repeat_runs_identical` |
| §14 item 12 | Assembly check prepared and guarded (not executed) | `assembly_check.guard` 33, `ctx_checks` 40 | `test_R_ASSEMBLY_guard_and_invariants_on_synthetic` |
| Freeze | spec records (rev 1 kept, rev 2 new) | `spec.sha256`, `spec_rev2.sha256`, `verify_frozen.py` | `test_R_FREEZE_spec_hash` |

Revision-1 tests that encoded superseded behaviour and were replaced: `test_R_PLAN_cap_equals_anchor_C1`,
`test_R_PLAN_actual_rr_ge_1_for_any_fill_at_or_under_cap` (C1 amendment), `test_R_DET_warning_resets_on_close_beyond_F`
(frozen reference). Rewritten to the revision-2 rules, with their names kept:
- `test_R_DUP_active_suppressed_and_expired_still_suppressed_within_26`: now demonstrates genuine-active suppression; the
  expired case moved to `..._do_not_suppress`;
- `test_R_PF_cancel_above_cap_and_rearm`: cancellation followed by a resubmission;
- `test_R_MASK_reserved_sessions_never_traded`: masked boundary;
- the stop tests (`None` for an unassessable stop);
- the causality tests.

---

## Revision 1 (line numbers refer to `rb.py` at `aa47ea8`)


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
