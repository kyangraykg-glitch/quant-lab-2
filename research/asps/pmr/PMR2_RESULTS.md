# Candidate B (P-MR2, context-free shallow daily pullback): result

**Date:** 2026-12-20. Spec: `PMR2_SPEC.md`.

**Verdict: stage 1 NOT SUPPORTED** (G1 and G2 fail; G3 passes).
- Stage 2 (2022–2026 confirmation) was **not run**. Those sessions remain unseen for this premise.
- Candidate B is **closed with no variants**, under the frozen stopping rule.

## Record

| Item | Detail |
|---|---|
| Freeze | Spec, code, tests (`test_pmr2.py`, 4 + 8 P-MR tests) and `pmr2_freeze.sha256`, committed and pushed in `82a04df` before any outcome |
| Outcome-blind G0 (stage 1) | SPY 16–23 and QQQ 16–24 episodes a year; pass |
| Single run | `pmr2_eval.py evaluate` at `82a04df`. Integrity checks true. Outputs in `evidence2/`. |

## Stage 1: SPY/QQQ 2016–2021, h = 3 sessions, ATR units

| Measure | Value | Gate |
|---|---|---|
| Events | 249 (2,217 control sessions) | |
| Mean forward return | +0.220 | |
| Mean stressed cost | 0.017 | |
| **Mean excess over non-event days** | **−0.038** (month-block q05 −0.217, q95 +0.145) | G1 needs ≥ +0.034 and q05 > 0: **fail** |
| Excess by year | 2016 +0.33, 2017 −0.23, 2018 −0.42, 2019 +0.12, 2020 −0.37, 2021 +0.30 (3 of 6 positive) | G2 needs 4 of 6: **fail** |
| Excess by instrument | QQQ +0.03, SPY −0.10 | G2: **fail** |
| Share with net > 0 | 0.635 | G3 ≥ 0.60: pass |
| Excess at h = 1, 2, 5 | −0.006, +0.056, +0.035; every q05 < 0 | |
| Overnight / intraday part of fwd3 | +0.131 / +0.089 | |
| Next-open entry: mean fwd3, share net > 0 | +0.204, 0.590 | |
| MAE quartiles | 0.00 / 0.38 / 1.14; p90 2.56 | |
| Stress: 2018 Q4 | 16 events, mean fwd3 −0.78, MAE 1.85 | |
| Stress: 2020 crash | 7 events, mean fwd3 −1.82, MAE 5.28 | |

**Reading:**
- After two lower closes, SPY/QQQ do rise over the next 3 sessions about 63% of the time. **Ordinary days rise just as much.**
- The positive raw return is market drift, not a pullback effect.
- The 60% "win rate" is therefore the index's own up-drift. It would come from almost any long entry in 2016–2021.

## Context diagnostic (pre-registered, never a gate)

| Group | n | Mean excess | q05 | Share net > 0 |
|---|---|---|---|---|
| HTC D1 bullish structure true | 117 | **−0.306** | −0.599 | 0.564 |
| HTC D1 bullish structure false | 132 | **+0.201** | +0.017 | 0.697 |
| Difference (true − false) | | −0.507 | q05 −0.839, q95 −0.174 | |

**For the unified framework:**
- The project's daily bullish-structure context made short pullbacks **worse**, not better, and the difference is outside bootstrap noise.
- This agrees with HCR, where the same daily context gave no tilt to intraday corrections.
- The principle "buy a pullback inside an established uptrend structure" is not supported at either scale tested.
- The reverse tendency is a post-hoc subset: pullbacks outside bullish structure did better. **It is not adopted.**
  - Under the frozen rules it could only become a new, separately frozen premise.
  - That premise would be tested on the still-unseen 2022–2026 SPY/QQQ data, and only on the owner's authorization.
  - The review recorded post-hoc subsets as a repeated project mistake.

## Critical review

- **Test quality.** The test had adequate frequency (≈ 21 a year per instrument) and power: a 0.3 ATR spread across years is visible. So this is a genuine negative, not an INFEASIBLE.
- **Excess versus drift.** "Mean forward return positive, win rate 63%" would have looked like success without the matched control. This is exactly the payoff-shape and win-rate trap the review warned about.
- **No stop.** The trade rule has no stop. The 2020 crash events lost 1.8 ATR on average over 3 days, with a mean MAE of 5.3 ATR.
