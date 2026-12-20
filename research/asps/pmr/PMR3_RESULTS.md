# P-MR3: pullbacks outside HTC bullish structure, confirmation result

**Date:** 2026-12-20. Spec: `PMR3_SPEC.md`.

**Verdict: CLOSED** under the frozen rule.
- G0, G1 and G2 pass; **G3 fails**.
- The bullish-versus-non-bullish **difference is NOT REPEATED**.
- No executable strategy is built.

## Record

| Item | Detail |
|---|---|
| Freeze | Spec, code (`pmr3.py`, `pmr3_eval.py`) and tests (3 new; 15 in total pass), committed and pushed in `266c3e2` before any 2022–2026 pullback outcome was read |
| Outcome-blind G0 | 167 events outside bullish structure (SPY 9–26 a year, QQQ 12–25 a year); pass |
| Single run | At `266c3e2`. Integrity checks true. Outputs in `evidence3/`. |
| Preserved | P-MR (INFEASIBLE) and Candidate B (NOT SUPPORTED) are unchanged |

## Confirmation: SPY/QQQ 2022-01-03..2026-12-18, events outside bullish structure, ATR units

**Primary horizon, h = 3 sessions:**

| Measure | Value | Gate |
|---|---|---|
| Events | 167; 16.7 a year per instrument; **0.64 a week pooled** | G0 pass |
| Matched non-bullish controls | 1,388 sessions | |
| Mean forward return | +0.279 | |
| **Mean excess over matched controls** | **+0.211** (month-block q05 +0.048, q95 +0.375); cost 0.005 | **G1 pass** |
| Excess by year | 2022 +0.07, 2023 +0.18, 2024 +0.30, 2025 +0.20, 2026 +0.33 | |
| Excess by instrument | SPY +0.22, QQQ +0.20 | **G2 pass** |
| Share with net > 0 | **0.575** | **G3 fail** (needs ≥ 0.60) |
| Overnight / intraday part | **+0.245 / +0.033** | |
| Next-open entry: mean fwd3, share net > 0 | +0.196, **0.515** | |
| MAE quartiles | 0.00 / 0.45 / 1.49; p90 2.19 | |
| MFE3 quartiles | 0.41 / 0.90 / 1.54; p90 2.32 | |
| 2022 bear window | 36 events, mean fwd3 −0.21, MAE 1.28 | |
| 2025 spring | 4 events | |

**Next session, h = 1 (intraday application):**

| Measure | Value |
|---|---|
| Matched excess | +0.030 (q05 −0.051) |
| Share with net > 0 | 0.539 |
| Overnight part (close t → open t+1) | +0.083 |
| Intraday part (open → close of t+1) | **−0.030** |
| MFE1 median | 0.60 |
| MAE1 median | 0.39 |

**Structure state (descriptive only, not selectable):**

| State | n | h = 3 excess | h = 1 excess | Share net > 0 |
|---|---|---|---|---|
| Bearish | 71 | +0.39 | +0.07 | 0.62 |
| Mixed | 96 | +0.08 | +0.00 | 0.54 |

Mixed covers ranging and transitional together; the existing classification cannot separate them.

**Difference test D** (secondary control, as in development):

| Group | Mean excess | n |
|---|---|---|
| Outside bullish structure | +0.252 | 167 |
| Inside bullish structure | **+0.111** | 110 |
| Difference | +0.14 (q05 −0.15, q95 +0.45) | |

Result: **NOT REPEATED.** In development, inside-structure pullbacks were −0.31.

**Development re-expressed (2016–2021, not a test):**
- With the matched non-bullish control, the development figure is **+0.13 (q05 −0.06)**, not +0.20. Part of the original +0.20 came from the choice of control.

## Interpretation

1. **What repeated:** short pullbacks outside bullish structure out-performed comparable non-bullish days in 2022–2026 by about 0.2 ATR over 3 sessions. This held in every year and on both instruments. That is a real, repeated directional tilt in the mean.

2. **What did not repeat: the context.** Pullbacks *inside* bullish structure were also positive in 2022–2026 (+0.11), against −0.31 in development.
   - The "outside versus inside" split, which motivated this test, was a development artifact.
   - What 2022–2026 shows looks like a broader short-term reversal effect that was stronger in this period than in 2016–2021. Candidate B's all-pullback excess there was −0.04.
   - The evidence does not show HTC structure as the deciding variable.

3. **Why the frozen verdict is right to stop here:**
   - **Majority outcome:** only 57.5% of events were net positive. The tilt is in the average, carried by larger winners: fwd3 quartiles −0.62 / +0.28 / +1.40.
   - **Overnight dependence:** about 88% of the 3-session gain is earned overnight (close t → open t+1 and later gaps). Capturing it requires entering at the decision close itself.
     - The signal needs that close, so a real order would have to be a market-on-close placed on a near-final price.
     - Entering at the next open leaves a coin flip: 51.5% net positive.
   - **No intraday application:** the next session's intraday part is negative (−0.03) and the h = 1 excess is not distinguishable from zero.
   - **Frequency:** 0.64 opportunities a week pooled, against the 2–3 a week target.

4. **The G3 threshold.**
   - I set the 0.60 G3 threshold, carried over from P-MR before any data was seen.
   - Relaxing it now, after seeing 0.575, would be the post-hoc change the owner prohibited.
   - The only legitimate way to revisit this effect is new, unseen data: sessions from 2026-12-21, under criteria frozen in advance. That is an owner decision, and I do not recommend it as a priority, for the reasons in point 3.

## Unified-framework note

| Principle | Finding |
|---|---|
| Opportunity recognition | A short pullback carries a small mean-reversion tilt in some periods (2022–2026) and not in others (2016–2021) |
| Context / directional advantage | HTC daily structure did not consistently separate good from bad pullbacks |
| Entry timing | The edge sits at the close-to-open boundary, not inside the session. At the intraday scale this principle had no measurable value here. |
