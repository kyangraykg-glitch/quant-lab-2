# Identified Defects and Corrections (authorization §9 item 11)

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
