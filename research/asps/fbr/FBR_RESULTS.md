# FBR consolidated evaluation: 2016–2021, 2022–2024 and 2016–2024

> **Status: CLOSED — unsuccessful (owner decision 2026-12-20).** The premise was tested and failed for insufficient directional advantage. All code, freezes, evidence and findings are preserved unchanged. No further FBR variants.

- **Authorization:** owner, 2026-12-20.
- **Configuration:** the frozen FBR (`c483324`), unchanged. Every checksum was verified by the runner before the run.
- **Runner and contract:** `fbr_period_eval.py` and `fbr_period_contract.json`, committed before the run (`a64d0ac`). It is a single run, and its evidence is in `evidence/period/`.
- **Pre-run addition:** the positive-year counts were made pro rata for the 3- and 9-year periods (6 years: 5 and 4, as frozen; 3 years: 3 and 2; 9 years: 8 and 6).
- **Data:**
  - local SPY/QQQ 1-minute SIP bars;
  - 2022–2024 bars were already on disk, so nothing was downloaded;
  - one continuous history per symbol;
  - the 2016–2021 triggers reproduce the frozen feasibility run exactly (1,157/1,157);
  - 125 sessions in 2022–2024 are reserved by the sealed manifest (count only).
- **Untouched:** 2025–present (holdout), all other restricted data, and HTC-A with its observation protocol.
- **Status of 2022–2024:** previously examined years (B1 transition reference, HTC2 reference), so this is a contemporary reference, not independent validation.

## 1. Feasibility

| Period | Executable setups | Per year | Classification |
|---|---|---|---|
| 2016–2021 | 189 | 10 / 0 / 29 / 39 / 50 / 61 | **INFEASIBLE** (original classification, retained) |
| 2022–2024 | 174 | 63 / 61 / 50 | **PASS** (≥ 75 total, ≥ 15 each year) |
| 2016–2024 | 363 | — | INFEASIBLE (descriptive; 2016–2017) |

## 2. Performance: portfolio book (one position per instrument)

| Period | n | Win | Exp gross | Exp base | **Exp stressed** | PF stressed | Max DD | Net R | Trades per year | Years positive | Tier |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2016–2021 | 189 | 30.2% | −0.126 | −0.210 | **−0.241** | 0.68 | 49.2R | −45.5 | 31.5 | 0/6 | UNSUCCESSFUL |
| 2022–2024 | 174 | 31.0% | −0.053 | −0.111 | **−0.132** | 0.81 | 29.5R | −23.0 | 58.0 | 1/3 | UNSUCCESSFUL |
| 2016–2024 | 363 | 30.6% | −0.091 | −0.163 | **−0.189** | 0.74 | 70.0R | −68.5 | 40.3 | 1/9 | UNSUCCESSFUL |

**Supporting results:**
- **Setup book:** identical to the portfolio book; no setup overlapped another.
- **Criteria:** in every period, only C8 (frequency) passes. C1–C7 all fail.
- **Without the top 5 trades:** −60.0R, −36.2R and −83.7R.
- **Month-block bootstrap, 90% upper bound of stressed expectancy:** −0.07R (2016–2021), +0.07R (2022–2024), −0.06R (2016–2024).
- **Stressed R by year:**

| Year | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|---|
| Stressed R | −7.6 | 0 (no trades) | −3.9 | −20.5 | −4.7 | −8.8 | −18.8 | +14.1 | −18.3 |

**Breakdowns (stressed expectancy, portfolio book):**

| | 2016–2021 | 2022–2024 | 2016–2024 |
|---|---|---|---|
| Bull | −0.283 (n 100, win 29%) | +0.029 (n 92, win 37%, PF 1.05) | −0.133 |
| Bear | −0.194 (n 89) | −0.314 (n 82, win 24%) | −0.251 |
| SPY | −0.305 | −0.077 | −0.198 |
| QQQ | −0.179 | −0.182 | −0.180 |
| Opening range | −0.284 (n 151) | −0.106 (n 138) | −0.199 |
| Prior day | −0.070 (n 38) | −0.233 (n 36) | −0.149 |

The sign of the bull/bear and SPY/QQQ differences changes between periods. No direction, instrument or level is consistently positive.

## 3. Market environment, natural risk and the fixed-dollar cost rule

Medians, SPY / QQQ:

| Year | Price | ATR_d ($) | ATR_d (% of price) | 5m range ($) | Natural risk ($) | Risk / ATR_d | Cost / risk (triggers) | Cost-floor failures |
|---|---|---|---|---|---|---|---|---|
| 2016 | 213 / 113 | 1.95 / 1.30 | 0.93 / 1.13 | 0.16 / 0.10 | 0.38 / 0.24 | 0.17 / 0.19 | 11% / 17% | 60% / 84% |
| 2017 | 243 / 141 | 1.42 / 1.17 | 0.59 / 0.80 | 0.11 / 0.09 | 0.27 / 0.23 | 0.19 / 0.19 | 15% / 17% | 90% / 96% |
| 2018 | 274 / 169 | 3.10 / 2.58 | 1.14 / 1.53 | 0.27 / 0.23 | 0.51 / 0.50 | 0.17 / 0.18 | 8% / 8% | 35% / 32% |
| 2019 | 292 / 187 | 2.86 / 2.44 | 0.99 / 1.29 | 0.21 / 0.17 | 0.51 / 0.46 | 0.18 / 0.18 | 8% / 9% | 16% / 38% |
| 2020 | 327 / 257 | 5.85 / 5.47 | 1.75 / 2.15 | 0.42 / 0.43 | 0.89 / 0.95 | 0.16 / 0.18 | 5% / 4% | 6% / 7% |
| 2021 | 433 / 359 | 4.30 / 4.84 | 1.02 / 1.42 | 0.32 / 0.39 | 0.76 / 0.92 | 0.18 / 0.18 | 5% / 4% | 1% / 0% |
| 2022 | 406 / 303 | 8.45 / 8.14 | 2.07 / 2.73 | 0.65 / 0.66 | 1.37 / 1.37 | 0.17 / 0.17 | 3% / 3% | 0% / 0% |
| 2023 | 428 / 358 | 4.67 / 5.38 | 1.11 / 1.50 | 0.40 / 0.43 | 0.91 / 1.01 | 0.18 / 0.18 | 4% / 4% | 0% / 0% |
| 2024 | 544 / 470 | 5.05 / 6.14 | 0.93 / 1.29 | 0.42 / 0.51 | 0.91 / 1.15 | 0.18 / 0.18 | 4% / 4% | 0% / 0% |

- **The fixed-dollar cost rule does disproportionately affect the earlier period.** The natural stop is a stable fraction of volatility, about 0.17–0.19 ATR_d in every year. Its dollar size, however, follows the dollar ATR, which roughly tripled from 2017 to 2022–2024 through both higher prices and higher volatility.
  - The $0.40 minimum risk (cost ≤ 10% of risk) removed 60–96% of triggers in 2016–2017, 16–38% in 2018–2019, and none in 2022–2024.
  - Across years, the Spearman correlation between ATR_d and the failure share is −0.85.
  - Stressed cost per trade fell from 0.061R (2016–2021) to 0.043R (2022–2024).
- **The cost rule does not explain the result.** 2022–2024 has no cost-floor exclusions and lower costs, yet its gross expectancy is still negative (−0.053R) and so is its stressed expectancy (−0.132R). In 2016–2021, too, the trades that passed the floor lost before costs (−0.126R).

## 4. Directional advantage (management-free)

Mean direction-adjusted move from the executable entry, in ATR_d, minus matched random entries (same instrument, direction, year and hour). The bracket is the month-block bootstrap 90% interval.

| Period | Sample | +30 min | +60 min | To time exit |
|---|---|---|---|---|
| 2016–2021 | all 1,157 triggers | −0.001 [−0.011, +0.008] | +0.001 [−0.012, +0.014] | −0.008 [−0.039, +0.022] |
| 2016–2021 | 189 executable | +0.003 [−0.020, +0.025] | −0.002 [−0.036, +0.036] | −0.062 [−0.126, +0.005] |
| 2022–2024 | all 613 triggers | +0.000 [−0.013, +0.014] | −0.009 [−0.024, +0.008] | −0.029 [−0.063, +0.006] |
| 2022–2024 | 174 executable | +0.001 [−0.024, +0.023] | −0.002 [−0.037, +0.032] | −0.031 [−0.090, +0.024] |
| 2016–2024 | 363 executable | −0.000 [−0.016, +0.016] | −0.004 [−0.028, +0.020] | −0.042 [−0.086, +0.003] |

Once the failure is observable and the entry executable, price is no more likely to move in the reversal direction than after a random entry at the same hour, at any horizon and in either period. The matched R-geometry control agrees: setup minus control is −0.125R (2016–2021), −0.056R (2022–2024) and −0.092R (2016–2024), with all 90% intervals including or lying below zero.

## 5. Entry quality and management (2016–2024; the periods are similar)

- **Exits:**
  - stop: 236 trades, mean −1.08R;
  - target: 97, mean +1.90R (target hit rate 26.7%);
  - time: 18, mean +0.41R;
  - structural stop: 11, mean −0.39R.
- **Entry quality:**
  - 82% of trades reach −0.5R, and the median MAE is −1.03R;
  - 21% are stopped within 15 minutes;
  - 23% never gain more than +0.25R.
- **Management effectiveness:**
  - winners capture about 95% of their MFE, because targets fill;
  - only 20% of losers had first gained ≥ 1R;
  - the structural stop moved in 9% of trades.

  Management is therefore not where the expectancy is lost. With a median room of 1.96R, break-even needs a win rate of about 34%, and the gross win rate is about 31%.
- **Complementary information:** none adds consistent incremental information.
  - Daily-structure alignment was +0.41R better than opposition in 2022–2024 (interval above zero), but −0.32R worse in 2016–2021, and +0.03R over 2016–2024.
  - Relative volume, SPY/QQQ relative strength and both EMA contexts show no consistent difference.
  - These remain diagnostics only.

## 6. Critical review

| Category | Finding |
|---|---|
| Implementation defects | None. The frozen code reproduces exactly, prefix invariance held on every trigger, and the stop, duplicate-opportunity and causality checks were clean. |
| Execution limitation | Real, but not decisive. The fixed $0.04 stressed cost, through the 10%-of-risk floor, excludes most 2016–2017 opportunities and none in 2022–2024. It explains the original infeasibility. It does not explain the losses, which are already present before costs and in the period it does not affect. |
| Management weakness | Not the cause. Winners reach their targets, few losers gave back a ≥ 1R gain, and time exits are positive. |
| Strategy design | Internally consistent geometry (median room 1.96R). The design cannot create an advantage the entry does not have. |
| **Insufficient directional advantage** | **The cause.** After an observable 5-minute failure and an executable entry, forward moves equal those of random entries at every horizon, in both periods. Gross expectancy is negative in every period. The result holds in contemporary markets, with adequate frequency (58 trades a year) and no cost-floor effect. |

**Conclusion.** The failed-breakout reversal premise, as specified and frozen, fails.
- It has no measurable directional advantage at the point where the failure is observable and the entry executable, in 2016–2021, in 2022–2024 or combined.
- Its stressed expectancy is −0.19R, with PF 0.74 and a 31% win rate, against the objectives of +0.30R, PF 1.75 and a 50% minimum win rate.
- Contemporary feasibility passes, so frequency is no longer the constraint. Performance is.

As directed, no adjustments are proposed. The premise should be recorded as tested and unsuccessful. The 2025–present holdout was not used and remains preserved, and HTC-A is unchanged.
