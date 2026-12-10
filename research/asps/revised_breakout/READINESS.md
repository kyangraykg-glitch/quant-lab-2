# Implementation Readiness Verdict

## Revision 3

**Status at the corrections commit:** all §3–§14 corrections are implemented and verified synthetically:
- 126 synthetic tests pass;
- 64 regression tests pass;
- `verify_frozen` PASS;
- the synthetic runner exits with status 0.

The limited assembly check (§15) follows under its own commit. Its result and the final verdict are recorded below
once it has run.

---

## Revision 2

**Verdict: READY FOR THE LIMITED DEVELOPMENT-DATA ASSEMBLY CHECK, once the owner authorizes it. NOT READY FOR
HISTORICAL TESTING** until that check passes and a historical evaluation is separately authorized.

**Complete in this cycle:**
- **Amendments.** All of §2–§11 implemented (R2-CAP, R2-HZN, R2-REARM, R2-DUP, R2-MASK, R2-GRADE, R2-EMA, R2-DET,
  R2-REP, R2-RUN), with no new indicators, filters or stop limits. B is the only active pathway; A, C and D are
  observational. Options are deferred.
- **Specification.** `SPEC.md` (Revision 2 section) and `spec.json` (`spec_rev2.sha256` `0b45427e…dd71`). The
  revision-1 record is unchanged.
- **Verification.**
  - 100 synthetic tests pass, including every mandatory scenario and truncated-vs-extended causality over
    recognition, decisions, submissions and management;
  - 64 regression tests pass;
  - `verify_frozen` PASS: nothing outside this package changed since `6a69f0b` or `aa47ea8`, and the ledger is
    append-only;
  - the synthetic runner exits with status 0 and produces the full set of evidence.
- **Defects.** Four found and fixed (D-R2-1 … D-R2-4), and the review was repeated (`REVIEW.md`, `DEFECTS.md`).
- **Assembly check.** Prepared and guarded (`assembly_check.py`, `ASSEMBLY_CHECK.md`); not executed.

**Open before historical testing:**
1. **Owner authorization of the assembly check.** This is the first contact of `adapter.build_ctx` with real engine
   output. It includes the al1h-vs-canonical-EMA agreement, which must hold before the veto is trusted.
2. **Separate authorization of a historical evaluation.** `historical_testing_authorized` stays false.
3. **Risks to be measured, not assumed resolved:**
   - late entries from rearming;
   - fills with actual RR < 1 under the flexible cap;
   - wide 1H-alternative swing stops;
   - profit giveback below 1R.

   Each has a dedicated field in the ledgers (`attempt`, `change_close`, `actual_RR_below_1`, `RR_at_cap`,
   `plan_stop_source`, `flag_cap`, excursion bounds).

No claim is made about win rate, profit factor, expectancy or drawdown. The objectives (win rate 65–75%+, PF 1.75–2.0+,
expectancy +0.30R+, DD < 15R) are aspirational and were not optimized against.

---

## Revision 1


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
