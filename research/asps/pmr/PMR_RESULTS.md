# P-MR premise test: result

**Date:** 2026-12-20.

**Verdict: INFEASIBLE.** Gate G0 (frequency) failed. No forward return, excess, MAE or MFE was computed for any definition, and none will be computed under this spec.

## Record

- **Spec:** `PMR_PREMISE_SPEC.md`.
  - Written before any count was taken.
  - Committed together with the code and the feasibility counts in `9976f7f`. The commit is therefore after the count, so the git history alone does not prove that order. The gate thresholds in the spec are unchanged since they were written.
- **Freeze:** `pmr_freeze.sha256` covers the spec, `pmr.py`, `pmr_eval.py`, `test_pmr.py` and the two HTC files they reuse.
- **Tests:** `test_pmr.py`, 8 passed (synthetic data only), covering:
  - dividend-adjusted closes;
  - episode starts;
  - RSI(2) and A3;
  - causality and prefix invariance;
  - overnight/intraday decomposition;
  - control exclusion;
  - the MAE window.
- **Single run:** `pmr_eval.py evaluate` at `9976f7f`.
  - Integrity checks all true.
  - Outputs: `evidence/results.json` and `evidence/execution_record.jsonl`.
  - Feasibility counts are also in `evidence/feasibility.json`.

## G0 counts (complete episodes, context true, not reserved; 2016–2021)

| Definition | Instrument | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | Mean/yr | Required |
|---|---|---|---|---|---|---|---|---|---|
| **P1 (primary)** | SPY | 5 | 12 | 10 | 13 | 9 | 9 | 9.7 | ≥ 15, and ≥ 8 every year |
| **P1 (primary)** | QQQ | 8 | 13 | 12 | 7 | 8 | 11 | 9.8 | ≥ 15, and ≥ 8 every year |
| A2 (descriptive) | SPY | 4 | 3 | 5 | 3 | 6 | 5 | 4.3 | |
| A2 (descriptive) | QQQ | 6 | 5 | 6 | 5 | 7 | 4 | 5.5 | |
| A3 (descriptive) | SPY | 7 | 10 | 8 | 9 | 10 | 11 | 9.2 | |
| A3 (descriptive) | QQQ | 10 | 11 | 11 | 8 | 12 | 11 | 10.5 | |

**Where the count is lost** (outcome-blind breakdown, P1 per instrument and year):

| Stage | SPY | QQQ |
|---|---|---|
| P1 days | 44 | 41 |
| P1 episode starts | 26 | 25 |
| … with bullish context C(t) true | 12.5 | 12.2 |
| … and session not replay-reserved | 9.7 | 9.8 |

- Context is true on about 46% of sessions.
- Reserved sessions are 17% of all sessions.
- G0 fails even without the reserved exclusion (about 12 a year against a threshold of 15). The failure is therefore structural, not a data-allocation artifact.

## Critical review

**1. The failure is real but narrow.**
- The premise was not refuted: no outcome was examined.
- The conclusion is only that a daily, context-filtered short pullback on two instruments produces about 10 usable episodes a year per instrument. The pre-declared minimum was 15, set so that a 6-year test could resolve an effect of about 0.1 ATR against month-block noise, by year and by instrument.

**2. Why the threshold was not lowered.**
- Loosening the gate after the count would repeat a mistake the review recorded.
- About 60 events per instrument over six years leaves per-year cells of 5–13. G2 (sign in 4 of 6 years, by instrument) could not be read meaningfully at that size.

**3. What the count says about the objectives.**
- About 20 episodes a year across SPY and QQQ is a low-frequency strategy component, comparable to HTC's own rate (about 7 trades a year: 72 over 2016–2026).
- Even if the premise were true, P-MR on SPY/QQQ alone could not meet the "practical frequency" objective. At best it could add a second low-frequency stream.

**4. My own error.**
- The review (`PROJECT_REVIEW_2026-12.md`, D2) estimated P-MR as "frequent" without checking how often the HTC daily context and short pullbacks occur together.
- That estimate was wrong by about a factor of two to three. It is the same class of mistake as the earlier infeasible conjunctive designs: two individually common conditions are far less common together.
- A count-only feasibility check should precede the drafting of any recommendation, not just its evaluation.

## Unified intraday–swing framework: what this does and does not tell us

| Principle | Finding from this test |
|---|---|
| Context / directional advantage | HTC's daily bullish structure holds on about 46% of sessions. As a gate it halves opportunity frequency at daily scale. Its value as a context for pullbacks is untested; HTC's own result remains the only positive evidence for it. |
| Opportunity recognition (short pullback) | Frequent unconditionally (about 25 episodes a year per instrument). The scarcity comes from combining it with the context, not from the pullback itself. |
| Entry, invalidation, management | Not reached. |

**Scale implication**
- This is the core trade-off of the unified vision:
  - At daily scale on two instruments, the shared principles (context plus pullback) yield too few episodes to test or to trade frequently.
  - At smaller scale they yield many episodes, but HCR showed that the same daily context gave no directional tilt to intraday corrections, and the intraday cost hurdle is higher.
- Frequency at the swing scale must therefore come from breadth (more instruments) or from a less restrictive context. A smaller scale would only help if a different context principle shows an intraday tilt.
- These are owner decisions, not things to adjust here.

## Options for the owner (not started)

Nothing below has been run or specified.

1. **Close P-MR as specified (stopping rule).**
   - HTC paper observation from 2027-01-04 continues unchanged.
2. **A new, separately frozen P-MR breadth test.** The same definitions and gates, applied as a portfolio-level G0 over the 10 development instruments of the data expansion, 2016–2021.
   - Not an amendment of this spec.
   - Counts must be checked first, outcome-blind.
   - Risk: sector ETFs were where HTC lost value (HTC V30), so breadth may dilute.
3. **Context-free pullback premise on SPY/QQQ** (P1 without C(t), about 25 episodes a year per instrument), with the HTC context as a reported split rather than a filter.
   - This is a different premise (mean reversion of short declines in a long-run uptrending index), not a rescue of this one.
   - It also needs a fresh frozen spec.

**My recommendation is option 3 ahead of option 2.**
- **Why option 3:**
  - It tests the more basic principle at sufficient frequency on the instruments where execution is cleanest.
  - It reports the context split descriptively, which also answers whether daily context adds value to pullbacks, a question the unified framework needs answered at both scales.
- **The risk:** the result would be the well-known index short-term reversal effect, which is crowded and, in the published record, weaker after about 2010. The gates are designed to test exactly that.
