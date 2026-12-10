# Identified Defects and Corrections

## Revision 4 (final safeguards)

| # | Finding | Correction | Test |
|---|---|---|---|
| F-R4-1 | `run_rb.historical_inputs` called the inherited loader without the assembly preflight (independent source review) | `historical_preflight` + `verify_contexts` + cache deletion; loader unchanged | `test_R4_HIST_*` |
| F-R4-2 | The "conservative minute-low bound" does not cover exit-minute excursions, so it is not a worst-case bound | Relabelled `approx_adverse_intraminute_drawdown` in code, spec and reports | `test_R4_ACCT_approximate_intraminute_label` |
| A-R3-1 | Ambiguity closed by owner decision | Documented; subgroup reported | `test_R4_STOP_a_r3_1_older_reference_after_latest_fails_post_break` |


## Revision 3 (final independent audit corrections)

### Audit findings corrected

| # | Finding (audit §) | Correction | Test |
|---|---|---|---|
| F-3 | A 15m reference's buffer and validity were judged with the ATR at the decision bar (revision 2 `select_stop`: `buf = 0.05·A[q]`). An ATR expansion could revive a breached reference, and a contraction could reject a valid one | R3-STOP: activation at the confirmation close; buffer fixed then; breach and failure permanent and recorded separately | `test_R3_STOP_*` |
| F-4 | Protected 1H validity was checked from the activation bar itself (inclusive) with the decision-bar ATR, and no activation was recorded; history, activation and later breach were not separated | R3-PROT: activation bar, ts, ATR and buffered price recorded; checks only on later completed bars | `test_R3_STOP_protected_activation_without_preactivation_contamination` |
| F-5 | A filled lineage blocked all its chained successors unconditionally, including genuinely new breakouts after the position closed | R3-LINEAGE: per-bar block only while an equivalent position is open at t | `test_R_DUP_*` (revision 3) |
| F-6 | A retest candle that also confirmed could be decided as B on that candle | R3-RETEST: b_last = retest bar − 1 | `test_R_CONF_retest_transition_and_observation` |
| F-7 | Obstacle, destination and minor levels were not distinguished in the records | R3-OBST fields (no new filter) | `test_R3_DIAG_unsuccessful_rows_complete` |
| F-8 | Drawdown combined trades in exit order with per-trade MAE (understates simultaneous losses); no max-entry-risk units | R3-ACCT `portfolio_equity`, units, exposure; the old measure renamed as an approximation | `test_R3_ACCT_*` |
| F-9 | Target-exit MFE did not reflect the trade-through that the fill requires | R3-EXC | `test_R3_EXC_target_trade_through_bounds` |
| F-10 | Rejected, blocked and cancelled rows lacked the decision-time evidence | R3-DIAG `decision_record` | `test_R3_DIAG_unsuccessful_rows_complete` |
| F-11 | The benchmark loader silently omitted missing keys and did not verify the checksum; paired comparisons were pooled across books | R3-BENCH | `test_R3_BENCH_*` |
| F-12 | `flat_before_close_ok` compared against the dataset-wide maximum close (vacuous); several §12 invariants were absent | R3-ASM rewrite and malformed-context tests | `test_R3_ASM_*` |

### Defects found and fixed during this cycle

| # | Defect | Severity | Found by | Correction | Test |
|---|---|---|---|---|---|
| D-R3-1 | A minute assigned to the next session passed every session check, because membership was tested only against the own close | Moderate (assembly-check blind spot) | Writing the malformed-membership test | `minutes_after_previous_session_close`, `bars_after_previous_session_close` | `test_R3_ASM_incorrect_session_membership` |
| D-R3-2 | `playbook_review.load` unpickles any existing cache without checksum verification, so the assembly check could run on unverified data | Moderate (provenance) | Loader inspection (§15 pre-checks) | `preflight` requires an empty or absent cache. The inherited loader is not modified | `test_R3_ASM_preflight_scope_and_fresh_cache` |
| D-R3-3 | The preflight would hash the market files before rejecting a stale cache | Minor | Review | Cache check moved first | same |
| D-R3-4 | The session-mapping check compared raw session labels, so it was sensitive to timestamp dtype or timezone and could raise a false failure on real data | Minor | Review | Uses the same `get_indexer` lookup as `build_ctx` | `test_R3_ASM_incorrect_session_membership` |
| D-R3-5 | Trade records lacked the breakout level needed to verify equivalent-position blocking | Minor (reporting) | Test design | `level` added to trades | `_check_blocks` in the `test_R_DUP_*` tests |

### Ambiguity A-R3-1 — CLOSED (owner decision, revision 4; SPEC.md R4-A-R3-1)

**A-R3-1.** If the latest 15m reference fails *after* the break while an older leg-origin reference is valid, may the
older reference be used, or does the failure invalidate the setup? Revision 3 keeps the approved selection, flags
`stop_latest_failed_after_break` and leaves the choice to the owner. **Resolved in revision 4:** the existing
selection is approved under the stated conditions; the subgroup is reported separately.

## Revision 2 (independent review corrections)

### Defects found and fixed in this cycle

| # | Defect | Severity | Found by | Correction | Test |
|---|---|---|---|---|---|
| D-R2-1 | After the revision-2 duplicate rewrite, `_active_at` required k_prev < k. Two equivalent levels broken by the same candle therefore became two active lineages, which could fill twice | **Material** (duplicate fills; recreates the inherited same-candle problem) | Mandatory "multiple nearby levels" scenario | `_active_at`: k_prev ≤ k ≤ b_last_prev (same-bar equivalents are one breakout, as in `fam_a`) | `test_R_DUP_multiple_nearby_levels` |
| D-R2-2 | `manage` recorded `scheduled_signal` for a protected-1H (or al15) signal whose candle completed after the actual exit, which is post-exit data in the trade record | Moderate (reporting causality) | Mandatory "scheduled-signal vs exit cause" scenario | The signal is recorded only if its source candle completed at or before the exit minute; `executed` marks whether it caused the exit | `test_R_EXIT_scheduled_signal_is_not_the_exit_cause` |
| D-R2-3 | `run_rb.historical_inputs` imported `lab2` (non-existent) instead of `lab5` | Minor (guarded path, would fail at first authorized use) | Source inspection | Import corrected | import path checked by inspection; the path is guarded and not executed |
| D-R2-4 | The first synthetic runner evidence used 3 identical worlds: only deadline exits, no stops, targets, cancellations or rejections | Minor (evidence adequacy) | Review of the runner output | Seeded random worlds (`synthetic.random_world`) plus a scripted cancel-and-rearm world | `test_R_RUNNER_synthetic_end_to_end`; `evidence/rev2/synthetic_run/` |

### Revision-1 behaviour corrected by the amendment (not defects of revision 1)

| Behaviour | Amendment | Correction |
|---|---|---|
| Cap = anchor ((T+stop)/2 ceiling) | §2 C1 | R2-CAP |
| Shared plan for both horizons; swing could not use a 1H stop | §3 | R2-HZN |
| `stale()` consumed lineages on a plan rejection or a cancellation | §4 | R2-REARM |
| Suppression by any equivalent breakout within 26 bars | §5 | R2-DUP |
| APv1 grade replaced | §6 | R2-GRADE |
| HTF crossovers repeated on every 15m bar; al1h source unverified | §7 | R2-EMA, `adapter.al1h_mismatch` |
| det_log warning redefined by a new pivot | §8 | R2-DET |
| Point excursions; no horizon policy; incomplete runner | §9, §10 | R2-REP, R2-HZN-AV, R2-RUN |

### Test-fixture and tooling errors (not code defects)

| Error | How it was fixed |
|---|---|
| A swing-stop scenario activated the protected level before an earlier low that breached its buffer | Activation moved to bar 9 |
| A marked-drawdown expectation of 2.0 was miscomputed | Recomputed by hand to 2.2 |
| The causality test compared the APv1 grade where truncation legitimately gated a swing plan `beyond_data_end` | The grade is now compared with the status |
| A test-file splice duplicated a block during editing | Repaired; checked for duplicate test names |

Each fixture or tooling error was diagnosed against the rule before the fixture changed. No rule was changed to make a
test pass.

---

## Revision 1


## Defects in the revised implementation, found by this package's own review

| # | Defect | Severity | Found by | Correction | Test |
|---|---|---|---|---|---|
| D-1 | Decisions did not require the breakout bar k and the row bar q−1 to be unmasked (the inherited `model.confirmed` does). On an authorized run, decisions inside reserved validation sessions could have occurred | **Material** (data-boundary and fidelity) | First review pass, comparing gate order against `model.confirmed` / `model.replay` | `rb.evaluate`: `mask_ok` requires mask[k], mask[q−1] and mask[q]; the first gate is `masked_session` | `test_R_MASK_reserved_sessions_never_traded`; `test_R_CLOCK_decision_window_and_last_bar` updated |
| D-2 | The setup book appended `no_horizon` results to its trade list | Minor (reporting) | First review pass | Only `filled` results are trades; `no_horizon` is recorded as a row state | `test_R_BOOK_no_horizon_is_not_a_trade` |
| D-3 | `stale()` contained a stray expression (`a = P_K and …`). It was harmless because `P_K` is a non-empty dict, but misleading | Cosmetic | Code reading | Removed | covered by `test_R_PF_cancel_above_cap_and_rearm` |
| D-4 | The excursion rule had a dead condition for `fill_beyond_stop_unwind` | Cosmetic | Code reading | Simplified: every non-stop / non-target exit adds the exit minute's open | `test_R_EXIT_no_post_exit_excursion` |

**Test-fixture errors.** Seventeen first-run failures were errors in the synthetic scenarios, not in `rb.py`:
- a modified low created an unintended fractal or retest;
- an arrival open was above the cap;
- a DataFrame was copied, so later edits did not reach it;
- a warm-up count was off by one;
- a BOS needed a new swing high;
- correct later fills were made once capacity freed.

Each was diagnosed against the rule before the fixture changed. No rule was changed to make a test pass.

## Second review pass (after the fixes)

The second pass re-checked:
- gate and rearm order against `model.replay`;
- every array read for causality;
- the exit precedence table against `model.evaluate_exit`;
- the cap algebra (C1);
- the portfolio ordering and capacity;
- the adapter's side normalisation (zones, trendline, prot, minutes).

No further code defect was found.

## APv1 defects (not changed in APv1; fixed in the revised implementation)

See `APV1_REPORTING_ERRATA.md` §3 and §4:
- exit misclassification;
- post-exit excursions;
- planned vs actual risk disclosure;
- the B decision timeframe;
- the deterioration reset;
- the protected-structure substitute;
- the candle-stop fallback;
- score thresholds.

## Known limitations (not defects)

- `adapter.build_ctx`, `adapter.observe_A_D` and `run_rb.main` have not been executed. They need development market
  data, which this authorization excludes. Their components are tested synthetically.
- C1 and the recorded risks in `REVIEW.md` are consequences of the approved decisions, not implementation errors.
