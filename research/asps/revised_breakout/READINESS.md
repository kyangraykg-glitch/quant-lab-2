# Implementation Readiness Verdict

## Revision 4 — frozen development evaluation

**Verdict: NOT CREDIBLE.** The single authorized evaluation (implementation commit c9827aa, spec `spec_rev4.sha256`) ran operationally clean, but the strategy fails.

- Passed: sample size, with 616 portfolio fills (SPY 207, QQQ 211).
- Failed, all other criteria:
  - stressed expectancy −0.104 R, CI [−0.161, −0.053];
  - PF 0.63;
  - drawdown 67.8 R;
  - 0 of 6 years profitable;
  - SPY and QQQ both negative.
- No implementation defect was found.
- The strategy is **not ready** for validation, paper trading or live use.
- No rule was changed after the results.

Details are in `HISTORICAL_EVALUATION.md` and `evidence/hist_rev4/`. Any further revision or validation needs separate approval.


## Revision 3

**Verdict: the corrections are verified, and the limited development-data assembly check PASSED on all 6 contexts.
NOT AUTHORIZED FOR HISTORICAL TESTING.** A historical evaluation needs a separate authorization after independent
review.

**Corrections** (`d355167`):
- all of §3–§14 implemented;
- 126 synthetic tests pass, 64 regression tests pass, `verify_frozen` PASS, synthetic runner exit 0;
- 5 defects found and fixed (D-R3-1 … D-R3-5).

**Assembly check** (authorization record `fd9b74e`, `spec_rev3a.sha256`; results
`evidence/rev3/assembly/assembly_check.json`).
- *Preflight:*
  - exactly the 18 SPY/QQQ/IWM 2016–2021 files, all checksum-verified;
  - fresh cache, deleted after the run;
  - reserved sessions masked by the loader.
- *Result:* every context (SPY, QQQ, IWM × long, short) has an empty failure list, including liquidation per own
  session with 12 shortened sessions, fractal delay, protected-level origin and activation, trendline and EMA
  causality, and date bounds.
- *Descriptive counts per context:*
  - 39,140–39,142 15m bars and 1,511 sessions;
  - masked share 0.171;
  - EMA availability 0.988–0.990 (1H) and 0.966 (4H);
  - protected-level share 0.11–0.24 (80–121 activation runs).
- Nothing else was computed: no opportunities, decisions, orders, fills, trades or profitability.

**Limitations.**
1. **Counts are not proof.** The checks test the invariants listed in SPEC R3-ASM, not every property of the engine.
2. **Missing ATR.** 13 unmasked 15m bars per context have no ATR (the start of the data, before warm-up). `rb.py`
   treats them as `activation_atr_unavailable` / non-finite, and never as a valid stop.
3. **Ambiguity A-R3-1** (latest reference failing after the break) awaits an owner decision.
4. **Retest precedence** materially reduced B decisions in the synthetic worlds (REVIEW.md). Its real-data effect is
   unknown.
5. **Recurring risks to measure, not assumed resolved:** late entries, actual RR < 1, wide protected-1H swing stops,
   profit giveback and re-break churn after closure.
6. **Synthetic numbers** carry no information about the strategy. No profitability claim is made.

**Commits:**
- `d355167` (corrections);
- `fd9b74e` and `75c472c` (authorization record);
- the assembly-results commit on branch `claude/asps-adaptive-playbook-v1-febmms`.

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
