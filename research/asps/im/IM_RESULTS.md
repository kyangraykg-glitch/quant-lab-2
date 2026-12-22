# IM: session-flow continuation (intraday momentum), result

**Date:** 2026-12-22. Spec: `IM_SPEC.md`.

**Verdict: stage 1 NOT SUPPORTED.** G1, G2 and G3 fail; G4 passes.
- Stage 2 (2022–2026) was not run; those sessions remain unused for this premise.
- **IM is closed with no variants.**
- The account-goal measurements (spec §6) were not computed, because the spec runs them only for a SUPPORTED or CONFIRMED stage. A losing setup book gives no meaningful goal statistics; the figures below show why.

## Record

| Item | Detail |
|---|---|
| Data | Allocation amendment 6 (reclassification, zero requests) |
| Freeze | Spec, code (`im.py`, `im_eval.py`), 5 synthetic tests and `im_freeze.sha256`, committed and pushed in `3536de9` before any outcome |
| Outcome-blind G0 | 185–226 qualifying sessions per instrument-year; pass |
| Pre-run smoke test | Pipeline run with outcomes replaced by noise |
| Single run | At `3536de9`. Integrity checks true. Outputs in `evidence/`. |

## Stage 1: SPY/QQQ 2016–2021, 2,478 sessions

| Measure | Value | Gate |
|---|---|---|
| Mean directional gross return | **+0.50 bp** | |
| Mean stressed cost ($0.04 round trip) | 1.86 bp | |
| **Mean net** | **−1.36 bp** (month-block q05 −3.44, q95 +1.24) | **G1 fail** (gross needs ≥ 2 × cost, i.e. 3.7 bp, and q05 > 0) |
| Net by year | 2016 −3.1, 2017 −2.7, 2018 +0.5, 2019 −1.9, 2020 +4.0, 2021 −5.3 (2 of 6 positive) | **G2 fail** |
| Net by instrument | SPY −1.5, QQQ −1.2 | G2 fail |
| Win rate (net > 0) | **45.0%** | **G3 fail** (≥ 50%) |
| Versus long-only last half hour | +0.62 bp (long drift −0.12 bp) | G4 pass |
| Long / short | −1.49 bp (n 1,409) / −1.20 bp (n 1,069) | |
| Mean \|last-half-hour move\| | 20.0 bp | |
| MFE / MAE within the hold (median, p90) | 10.9 / 38.2 bp; 11.7 / 40.1 bp | |

## Strategy-performance metrics (setup book, per unit notional)

| Metric | Value |
|---|---|
| Trades | 2,478 (**7.9 a week**) |
| Win rate | 45.0% |
| Expectancy | −1.36 bp |
| Median | −1.76 bp |
| Profit factor | **0.87** |
| Payoff ratio | 1.07 |
| Total return | −33.8% of notional over 6 years |
| Max drawdown | 38.5% of notional |
| Longest losing streak | 16 |

## Descriptive splits (no subset may be selected)

| Split | Net, bp |
|---|---|
| \|r1\| terciles | −1.2 / −1.7 / −1.2 |
| Daily-volatility terciles | −3.1 / −2.2 / **+1.0** |
| Structure state | Bearish +1.2, bullish −2.2, mixed −1.8 |

The 15:00–15:30 half hour had the same sign as the morning signal 49% of the time.

The high-volatility tercile is consistent with published reports that the effect lives in volatile periods. +1.0 bp net on about a third of sessions, in a split chosen after the fact, does not meet any gate. It is recorded as information only.

## What this means for the account goals

- At −1.36 bp per trade the strategy loses money at every position size. No notional would meet the weekly goal (60% of designated capital); the required capital is undefined.
- Even with zero costs, +0.5 bp × about 3 trades a week on $10,000 is about $1.50 a week, against a $6,000 weekly goal.

## Critical review

1. **My cost estimate was wrong.** In `NEXT_DIRECTION_2026-12.md` I put the stressed cost at "about 1 bp". At 2016–2021 SPY/QQQ prices it is 1.86 bp. Even at zero cost the signal (+0.5 bp, q05 below zero) would not pass. The conclusion does not depend on the cost assumption.
2. **The effect is absent at this resolution.** On 30-minute bars in 2016–2021 the published intraday momentum effect is essentially gone for SPY/QQQ:
   - the hit rate is below a coin flip;
   - the morning sign does not carry into the close.
3. **Frequency was never the problem.** IM offered about 8 opportunities a week, but frequency without directional advantage only multiplies costs. This is the same lesson as B1, V3 and FBR.
4. **Intraday record.** This is the seventh independent intraday premise on SPY/QQQ to fail after realistic costs. It is the first one with external published support.
