# Identified Defects and Corrections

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
