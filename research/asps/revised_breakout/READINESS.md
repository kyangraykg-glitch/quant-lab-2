# Implementation Readiness Verdict (authorization §9 item 12)

**Verdict: READY FOR INDEPENDENT CODE REVIEW. NOT YET READY FOR HISTORICAL TESTING.**

Historical testing also requires the owner's separate authorization and confirmation of C1.

## What is complete

- **Specification.** Frozen and deterministic: `SPEC.md`, `spec.json`, `spec.sha256` (`0755e983…a625`). It covers
  every OD, with the source-derived reconciliation of §8 recorded in SPEC §11.
- **Implementation.** An isolated directory, `research/asps/revised_breakout/`:
  - `rb.py`: rules, books, portfolio, management, accounting, comparisons;
  - `adapter.py`: a read-only exposure of the protected 1H level, the prior-bar trendline and the EMA observations;
  - `run_rb.py`: a guarded runner that has not been executed.
- **Traceability.** Every mandatory rule has a code location and at least one test (`TRACEABILITY.md`).
- **Verification.**
  - 79 synthetic tests pass;
  - causality (truncated = extended; nothing read after the exit) passes;
  - the 64 pre-existing regression tests pass;
  - frozen-file verification passes (`VERIFICATION.md`).
- **APv1 errata.** Issued separately (`APV1_REPORTING_ERRATA.md`). The APv1 report and ledgers are unchanged.
- **Review.** The 12 questions per correction and the recurring-problem classification are in `REVIEW.md`. Two
  implementation defects were found and fixed, and the review was repeated (`DEFECTS.md`).

## What blocks historical testing

1. **C1, for owner confirmation.** Under OD-9's fixed 1R target, the RR ≥ 1 ceiling (T + stop)/2 equals the anchor.
   - The cap is therefore always close + $0.02.
   - The 0.25ρ entry allowance is inert.
   - Orders fill only if the arrival minute opens at or below the decision close.

   This is implemented literally, which is the only reading that satisfies "final cap ≤ (T + stop)/2". It could make
   the strategy excessively restrictive (missed winners on gap-up confirmations).
2. **Authorization.** Historical testing is not authorized. The runner refuses to start unless `spec.json` is re-frozen
   with `historical_testing_authorized: true` and `--authorized-by` is supplied.
3. **First-use assertions.** `adapter.build_ctx` is untested on real engine output. On the first authorized use, its
   internal assertion (1H structure state = engine `st1h`) runs before any decision. It is advisable to make a dry
   assembly check, with no decision logic, as the first authorized step.

## What this package does not claim

It makes no claim about profitability, win rate, expectancy or improvement over any benchmark. The recurring problems
in `REVIEW.md` marked *recurring (risk)* or *empirically unverified* remain open until an authorized historical
evaluation.
