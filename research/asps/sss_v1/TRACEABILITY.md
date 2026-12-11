# SSS v1.1: source-to-spec traceability matrix

Each row maps a specification clause to its implementing code, the inherited source it reuses, and the tests that verify it.

Conventions:
- `E.` is `sss/engine.py::Engine`.
- Test files live under `tests/`: `U` = test_units, `R` = test_reproduction, `C` = test_causality_symmetry, `X` = test_execution, `S` = test_scenarios, `P` = test_predicates, `B` = test_book, `N` = test_runner.
- A blank test cell means the clause is covered only by an audit note; see `UNRESOLVED.md`.

## 2. Source and perception
| Clause | Code | Inherited (imported, unmodified) | Tests |
|---|---|---|---|
| Pin 377cbd3; reuse bars, indicators, s2, common, ema/core, engine_v2 | `sss/inherited.py` (sys.path; sha256 of each file) | all listed | U `test_inherited_values_resolve_and_agree` |
| Resolved inherited config recorded in a manifest | `inherited.resolve/check` → `output/inherited_manifest.json` | lab2.yaml, lab5.yaml, rules_v2.yaml | U same |
| RTH 5m/15m/1H/4H bars anchored at the open; shortened bars explicit | `perception.build`, `TF.short` | `lab2.bars.rth_minutes/aggregate` | B `test_early_close_session_flat_and_window` |
| ATR14 Wilder, own timeframe | `perception.build` | `lab2.indicators.atr` | R `test_atr_wilder_own_timeframe` |
| S2 reversal 2 ATR (1H/4H) | `perception.build` | `lab5.structure.s2.zigzag` | R `test_s2_swings` |
| Fractal n = 2, strict left / inclusive right (5m/15m) | `perception._fractals` | `common.fractal_idx/records/finish` | R `test_fractals_n2` |
| Extreme, confirmation and availability stored separately | `types.StructuralReference` (ext_idx, ext_ns, conf_idx, avail_ns) | | R `test_fractals_n2` |
| EMA 5/9/20 symmetric; unknown is not neutral; warmup and exclusion | `perception._ema` (`known`), `E.fast` | `lab5.ema.core.emas` | R `test_ema_values_match_engine_v2`; B missing-bar test |
| No crossover across missing or invalid observations | `perception.gap_before`; `E.step` data check | | B `test_missing_or_low_coverage_bar_blocks…` |
| Atomic multi-timeframe close; strict availability for broken boundaries | `structure.at_time`, `E.prot_own`, `Inventory.zones(…,'strict')` | | P `test_same_timestamp_multi_timeframe_ingestion` |
| Invalidation before replacement; replacement rules; retain or absent; LTF cannot clear HTF | `structure.track` | | U `test_tracker_invariants`, `test_invalidation_precedes_replacement_on_same_bar` |
| Wick is not a closing invalidation | `structure.track` (close-based) | | U `test_tracker_invariants` |
| Protected memory persists across sessions | `structure.track` | | P `test_protected_memory_persists_across_sessions` |

## 3. Location, behavior and contextual decisions
| Clause | Code | Tests |
|---|---|---|
| Zone sources, weights, merge ≤ 0.25 ATR15, six per side | `references.Inventory` | R `test_zones_inclusive_mode_reproduce_engine_v2` |
| Versioning by constituents; merge/split lineage; frozen at recognition | `Inventory._log`, `Zone.id`, `Opportunity.boundary` | P `test_zone_versions_merge_split_and_frozen_boundary` |
| Trendlines (3 / 35 / 0.25), prior-snapshot line for crossing | `references.trendline`, `E._recognize_breakouts` | R `test_trendlines_inclusive_mode_reproduce_engine_v2` |
| Normalized direction; tick-exact; equality is not a break | `types.gt/lt/ge/le`, normalized arrays in `Engine` | U `test_equality_is_not_a_break`; S `test_equality_is_not_a_crossing`; C mirror tests |
| Crossing / failed crossing / touch / reclaim / acceptance | `E._recognize_breakouts`, `E._update_end`, `E._actionable` | S `test_crossing_below_prior_wick…`, `test_close_below_adverse_edge…`, `test_close_inside_zone…` |
| Expansion; correction (internal swing break, or two-close retreat); recovery; renewed expansion | `E._continuation` | S `test_single_retreat…`, `test_two_close_retreat…` |
| Compression / exhaustion warnings and their resolution | `E._warning` | P `test_exhaustion_*`, `test_compression_found_and_counterexample` |
| Branch 1: invalidation abandons; missing data blocks; window | `E.step`, `E._update_end` | B missing-bar test |
| Branch 2: opposing local break waits; same-bar resolution permits entry | `E._update_context`, `E._decide` | S `test_local_conflict_waits_then_resolves_on_same_actionable_close` |
| Branch 3: contested until reclaim; not an invalidation | `E._update_context`, `E._decide` | S `test_close_inside_zone_is_contested…` |
| Branch 3: negative-body gap is not rejected; no prior-high gate | (no gate exists) | S `test_negative_body_gap…`, `test_crossing_below_prior_wick…` |
| Branch 4: warning + opposing EMA waits; EMA unknown blocks; never defers a completed break beyond the range | `E._decide`, `E._warning` | P `test_exhaustion_never_defers…`; reach counts in `output/comparison.json` |
| Branch 5: plan immediately; economics failure waits for a changed plan | `E._decide`, `plan.make_plan` | S, B `test_ioc_cancel_then_no_repeat_of_identical_plan` |
| Contextual vs structural baseline comparison | `variant['interpretation']`; `run.compare` | N `test_paired_comparison_shared_stream`; `output/comparison.json` |

## 4. Pathways and lifecycle
| Clause | Code | Tests |
|---|---|---|
| Breakout of a significant area (strength ≥ 2 / protected / rejection-then-advance) or trendline | `E._recognize_breakouts`, `E._boundary_sig`, `references.rejection_then_advance` | S breakout tests |
| Retest: touch after crossing, reclaim; not on the crossing bar | `E._actionable` | S `test_close_inside_zone…` (retest_reclaim) |
| Continuation under established 1H protection; emerging is not continuation | `E._continuation` (requires `status == 'established'`) | S continuation tests |
| Reversal at a significant location; countertrend flag | `E._reversal` | random-world ledgers (`opposing_swing_break` entries) |
| Lineage key; aliasing; consumed after a fill; new lineage only after failure or a new impulse | `E._new_lineage`, `_open_boundary`, `_attach_continuation`, `notify` | S `test_close_below_adverse_edge…`, `test_one_bar_crossing…`; B `test_consumed_breakout_impulse…` |
| Cancellation reassesses only on a new event or changed plan; no identical repeat | `E.notify`, `E._decide` | B `test_ioc_cancel_then_no_repeat_of_identical_plan` |
| Simultaneous candidates: time, then RR, then id; one order per instrument | `book.run` | B `test_capacity_one_per_instrument_two_total` |
| 5m refinement | not implemented ("may") | UNRESOLVED I6 |

## 5. Plan, economics and execution
| Clause | Code | Tests |
|---|---|---|
| Stops per pathway; buffer 0.05 ATR15; adverse rounding; no floor or cap | `E.breakout_stop`, `E._plan`, `plan.make_plan` | U `test_tick_rounding_is_adverse`; S |
| Swing: established 1H protection or stored emerging reference; otherwise unavailable | `E._plan`, `E.emerging_unassigned` | P `test_swing_horizon_unavailable_without_1h_support`, `test_emerging_swing_reference_properties_and_reachability` |
| Destinations: full inventory, primary vs intermediate, wait inside a primary barrier, accepted excluded, projection or wait | `plan.Destinations`, `E.accepted_boundaries` | P `test_destination_minor_intermediate_vs_strong_barrier`, `test_same_level_is_primary…`, `test_anchor_inside_primary_barrier_waits`, `test_projection_used…` |
| All-reference destination control | `destination_policy='all_reference'` | P `test_destination_minor_intermediate_vs_strong_barrier` |
| Emax = (T + qS − cw − q·cl)/(1+q); control 0.25R cap; ordering, slippage and positive-RR requirements | `plan.economics` | U `test_emax_formula…`, `test_control_cap`, `test_economics_rejections` |
| Arrival: inherited `model.arrival` unchanged; IOC; missing minute cancels | `book.run` → `X.F.arrival` | X `test_ioc_arrival_reused_unchanged`; B `test_missing_arrival_minute_cancels` |
| Stop first, trade-through, capped target gap, stop gap, no entry-minute target, unwind of a fill beyond the stop | `execution.simulate_exit` | X (6 tests) |
| Intraday flat 5 min before the actual close; swing ≤ 3 sessions; missing observation unresolved | `execution.deadline_index` | X `test_intraday_flat…`, `test_missing_flat_minute…`, `test_swing_beyond_available_sessions…`; B early-close test |
| Window 09:45–15:30 and before liquidation | `E.step` | B early-close test |
| Final two hours prefer swing if independently viable | `E._decide` (`final2`) | ledgers (`plan_horizon`) |
| Capacity 1 per instrument, 2 total, reserved at submission | `book.run` (portfolio) | B `test_capacity_one_per_instrument_two_total` |
| Allocated vs actual R; base and stress; gross; A ≤ 0 flagged | `execution.accounting` | X `test_allocated_vs_actual_R_identity` |

## 6. Management
| Clause | Code | Tests |
|---|---|---|
| M0 fixed | `simulate_exit(mgmt_t=None)` | B M2 tests (M0 legs) |
| M1: 1H protected invalidation (swing, or intraday continuation); stored emerging reference | `execution.m1_trigger`, `book.run` | B (M1 legs); emerging path not exercised (UNRESOLVED C) |
| M2-A destination rejection, then support break, with positive profit | `execution.m2_trigger` | B `test_m2a_destination_rejection_then_support_break` |
| M2-B stalled advancement with opposing EMA; recovery reset | `execution.m2_trigger` | B `test_m2b_stalled_advancement_and_recovery_reset` |
| Identical fills compared across M0/M1/M2 | setup book | B `test_setup_book_identical_fills_across_managements` |

## 7. Verification
| Clause | Evidence |
|---|---|
| Typed objects | `sss/types.py`. Instantiated: StructuralReference, Boundary, Opportunity, TradePlan, EntryDecision. **Declared but not instantiated:** MarketSnapshot, Evidence, BehaviorEvent and PositionState. Events and evidence are dict ledger rows carrying id, source bar, availability time, reference version and direction; positions are trade ledger rows. See SPEC_AUDIT §4, G1. |
| Mirrored price tests | C `test_mirror_symmetry_*`; every S test runs long and mirrored via `helpers.both` |
| Prefix causality | C `test_prefix_causality` (3 cuts × 2 interpretations) |
| Saved benchmark arithmetic | N `test_saved_capped_entry_benchmark_arithmetic` (read-only) |
| Frozen execution fixtures and regression | `verification/regression_64.log`, `verification/revised_breakout_tests.log`, `verification/verify_frozen_pre_commit.log` |
| Historical refusal | N `test_historical_refused`, `test_runner_has_no_market_data_input` |

## Correction pass C1 (added)

| Item | Code | Tests (`tests/test_corrections.py` unless noted) |
|---|---|---|
| C1/C2 unique authorization per actionable event; no stale reassessment | `engine._new_auth`, `_close_auth`, `_actionable` | `test_authorizations_unique_and_never_reused` |
| C2 economics rejection consumes the authorization | `engine._decide` (no-plan branch) | `test_economics_rejection_consumes_authorization_fresh_retest_still_trades` |
| C2 execution cancellation → renewal after a completed ready observation | `engine.notify`, `_renewal` | `test_execution_cancel_renews_on_completed_ready_close` (×2 interpretations ×2 directions), `test_cancel_with_failed_thesis_does_not_renew_but_new_crossing_trades`, `test_cancel_without_readiness_does_not_renew_price_alone_insufficient`, `test_renewal_granted_once_per_actionable_event` |
| C3 warnings tied to episode and approach leg; history kept | `engine._warning_episode`, deferral void in `_actionable` | `test_failed_approach_leg_removes_warning_authority`, `test_active_episode_still_warns` |
| C4 branch 3 observation only | `engine._decide` | `test_branch3_is_observation_only` |
| C5 unknown EMA no veto; data safeguards kept | `engine._decide` | `test_unknown_ema_does_not_veto_valid_structure`, `test_data_quality_safeguards_unchanged` |
| Spec 5.1 5m supporting extreme | `engine._stop_5m` | `test_5m_supporting_swing_when_no_15m_swing_in_leg`, `test_15m_stop_preferred_when_available` |
| C6 M1 primary management | `config primary_variant`, `book.run` | `test_primary_management_is_m1_and_setup_book_reports_all` |
| Review (f) proposal toggle | `engine._attach_continuation` | `test_proposal_post_fill_same_impulse_continuation_is_off_by_default` |
| All flags off = 99bbdc3 | every flag guarded | `test_v11_reproduction_byte_identical` |
| Attribution and counts | `sss/attribution.py`, `sss/review_metrics.py`, `sss/packet.py` | `output_c1/` |
| Regression after C1 | | `verification/sss_tests_c1.log`, `regression_64_c1.log`, `revised_breakout_tests_c1.log`, `verify_frozen_c1.log` |

## Final pass C2 (added)

| Item | Code | Tests (`tests/test_corrections.py`) |
|---|---|---|
| C2-1 window readiness; fresh-event precedence | `engine.step`, `_window_readiness`, `_new_auth` | `test_window_readiness_continued_acceptance_authorizes`, `test_window_fresh_pathway_event_takes_precedence`, `test_window_not_ready_closes_and_later_development_still_trades` |
| C2-2 zone reclaim stop at the adverse edge (buffer once; economics recomputed) | `engine._plan` (retest), `plan.make_plan` | `test_zone_reclaim_stop_at_adverse_edge_buffer_once_and_economics_recomputed`, `test_zone_stop_correction_touches_only_wide_zone_reclaims` |
| C2 flags off = C1 | flags | `test_c1_reproduction_byte_identical` |
