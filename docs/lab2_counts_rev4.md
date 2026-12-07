# Lab 2 counts at plan revision 4 (SPY, QQQ, IWM, DIA; rules v1.2 frozen)

Date: 2026-12-07. Counts only. **No exit was simulated and no performance number was
computed.** TEST minutes were never requested or loaded. Rules v1.2 are frozen and hashed
(`results/rules_v1_2.sha256`; a unit test fails if they change).

## 1. Data (TRAIN, 2016-01-04 to 2020-12-04, Alpaca SIP 1-minute, adjustment `all`)
| | SPY | QQQ | IWM | DIA |
| --- | --- | --- | --- | --- |
| Sessions with data | 1241 | 1241 | 1241 | 1241 |
| Regular-session minutes missing (of 482,190) | 65 | 115 | 65 | 3,130 |
| 15m bars | 32,146 | 32,144 | 32,146 | 32,146 |
| 15m bars under half coverage | 5 | 6 | 5 | 5 |

All four have all 1,241 sessions. DIA is thinner: 3,130 regular-session minutes have no trade,
but only 5 of its 15m bars fall under half coverage.

## 2. Checks
- Unit tests: 18 pass (new: a test that fails if `docs/rules.md` or the detector config
  changes from the frozen v1.2 hash).
- Causality on real TRAIN data, all four symbols: **PASS**, 1,000 checks (25 random cuts per
  symbol at arbitrary minutes, 5 entry variants, 2 directions, 4 symbols), 0 failures. File:
  `results/lab2_causality.json`.

## 3. Attrition per symbol and direction
Same filters in the same order as before. "After one-trade (floor)" holds every trade to its
2-day time stop, so the real count after exits lies between that column and the one before.
Q3 skips = setups with no swing high (low) beyond price. File:
`results/lab2_attrition_v1_2.csv`.

| Variant | Symbol | Direction | Raw (v1.1) | After 1.0 ATR dip | After fill checks | After 1.0R target | After one-trade (floor) | Episodes | Q3 skips |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E1 | SPY | long | 124 | 20 | 20 | 9 | 7 | 7 | 24 |
| E1 | SPY | short | 40 | 3 | 3 | 2 | 2 | 2 | 0 |
| E1 | QQQ | long | 122 | 21 | 20 | 11 | 7 | 7 | 36 |
| E1 | QQQ | short | 33 | 4 | 4 | 0 | 0 | 0 | 0 |
| E1 | IWM | long | 74 | 16 | 14 | 5 | 4 | 4 | 19 |
| E1 | IWM | short | 38 | 6 | 6 | 0 | 0 | 0 | 0 |
| E1 | DIA | long | 86 | 13 | 11 | 5 | 5 | 5 | 32 |
| E1 | DIA | short | 33 | 4 | 4 | 1 | 1 | 1 | 0 |
| E2 | SPY | long | 128 | 23 | 23 | 11 | 9 | 9 | 24 |
| E2 | SPY | short | 41 | 4 | 4 | 2 | 2 | 2 | 0 |
| E2 | QQQ | long | 123 | 22 | 21 | 12 | 8 | 8 | 36 |
| E2 | QQQ | short | 33 | 4 | 4 | 0 | 0 | 0 | 0 |
| E2 | IWM | long | 76 | 16 | 14 | 5 | 4 | 4 | 19 |
| E2 | IWM | short | 38 | 6 | 6 | 0 | 0 | 0 | 0 |
| E2 | DIA | long | 90 | 16 | 14 | 7 | 7 | 7 | 32 |
| E2 | DIA | short | 33 | 4 | 4 | 1 | 1 | 1 | 0 |
| E3 | SPY | long | 101 | 18 | 17 | 4 | 4 | 4 | 41 |
| E3 | SPY | short | 25 | 4 | 4 | 3 | 3 | 3 | 0 |
| E3 | QQQ | long | 89 | 18 | 18 | 11 | 8 | 8 | 40 |
| E3 | QQQ | short | 28 | 2 | 2 | 1 | 1 | 1 | 0 |
| E3 | IWM | long | 65 | 13 | 11 | 4 | 4 | 4 | 20 |
| E3 | IWM | short | 19 | 2 | 2 | 0 | 0 | 0 | 0 |
| E3 | DIA | long | 92 | 22 | 20 | 12 | 10 | 10 | 24 |
| E3 | DIA | short | 27 | 4 | 4 | 1 | 1 | 1 | 0 |
| E4 | SPY | long | 103 | 20 | 19 | 5 | 5 | 5 | 41 |
| E4 | SPY | short | 25 | 4 | 4 | 3 | 3 | 3 | 0 |
| E4 | QQQ | long | 94 | 21 | 21 | 14 | 10 | 10 | 40 |
| E4 | QQQ | short | 28 | 2 | 2 | 1 | 1 | 1 | 0 |
| E4 | IWM | long | 65 | 13 | 11 | 4 | 4 | 4 | 20 |
| E4 | IWM | short | 19 | 2 | 2 | 0 | 0 | 0 | 0 |
| E4 | DIA | long | 99 | 23 | 21 | 12 | 10 | 10 | 24 |
| E4 | DIA | short | 27 | 4 | 4 | 1 | 1 | 1 | 0 |
| ABL | SPY | long | 646 | 114 | 111 | 43 | 33 | 33 | 130 |
| ABL | SPY | short | 333 | 49 | 46 | 13 | 12 | 12 | 3 |
| ABL | QQQ | long | 626 | 119 | 118 | 44 | 32 | 31 | 136 |
| ABL | QQQ | short | 365 | 56 | 55 | 19 | 16 | 16 | 10 |
| ABL | IWM | long | 462 | 75 | 70 | 27 | 22 | 22 | 71 |
| ABL | IWM | short | 358 | 53 | 50 | 10 | 8 | 8 | 5 |
| ABL | DIA | long | 514 | 95 | 89 | 40 | 33 | 33 | 89 |
| ABL | DIA | short | 362 | 61 | 59 | 27 | 21 | 21 | 5 |

## 4. Pooled per configuration, with the proposed revision-4 thresholds
Each configuration pools all four symbols for one direction. Exits B, C and D use the E4 signals
(their one-trade count can differ a little because they hold longer than A, still within the
same floor-to-ceiling range). Clusters join same-direction episodes across all four symbols
within 2 sessions. MDE: one-sided, 80 percent power, strict = alpha 0.05 / 16, loose =
alpha 0.05, sample size = clusters; the R column uses the plan's assumed SD of 1.2R, not a
measured value. File: `results/lab2_mde_v1_2.csv`.

| Config | Direction | Trades: floor to ceiling | Episodes | Clusters (all 4 symbols) | Label if the count stays here | MDE, SD units (strict / loose) | MDE in R if SD = 1.2R (strict / loose) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ABL | long | 120 to 154 | 119 | 90 | 30 or more: gets a TRAIN label | 0.27 / 0.38 | 0.26 / 0.45 |
| ABL | short | 57 to 69 | 57 | 45 | 30 or more: gets a TRAIN label | 0.40 / 0.53 | 0.37 / 0.64 |
| E1 | long | 23 to 30 | 23 | 19 | depends on real exits | 0.62 / 0.82 | 0.57 / 0.98 |
| E1 | short | 3 to 3 | 3 | 3 | inconclusive (under 30) | 1.72 / 2.06 | 1.44 / 2.48 |
| E2 | long | 28 to 35 | 28 | 24 | depends on real exits | 0.56 / 0.73 | 0.51 / 0.88 |
| E2 | short | 3 to 3 | 3 | 3 | inconclusive (under 30) | 1.72 / 2.06 | 1.44 / 2.48 |
| E3 | long | 26 to 31 | 26 | 24 | depends on real exits | 0.59 / 0.73 | 0.51 / 0.88 |
| E3 | short | 5 to 5 | 5 | 5 | inconclusive (under 30) | 1.33 / 1.60 | 1.11 / 1.92 |
| E4 | long | 29 to 35 | 29 | 26 | depends on real exits | 0.55 / 0.70 | 0.49 / 0.84 |
| E4 | short | 5 to 5 | 5 | 5 | inconclusive (under 30) | 1.33 / 1.60 | 1.11 / 1.92 |

## 5. What the counts say (before any outcome)
1. Adding IWM and DIA roughly doubles the long sample: E4 long goes from 15-19 trades (SPY and
   QQQ) to 29-35 (all four). DIA contributes as many E4 long trades as QQQ; IWM very few.
2. Shorts stay tiny: 3 to 5 trades for every E variant. All short E configurations (and so
   XB, XC, XD short) will be "inconclusive on sample size" under any outcome. The short
   ablation has 57 to 69.
3. The E-variant long configurations sit right at the proposed 30-trade line: E4 29-35, E2
   28-35, E3 26-31, E1 23-30. Whether each gets a TRAIN label or "inconclusive" will depend on
   how long the real exits hold. The owner may want to confirm or change the 30-trade
   threshold now, while it is still set without any outcome.
4. Only the two ablations clear 30 trades with certainty (long 120-154, short 57-69).
5. Even the largest sample (ablation long, 90 clusters) could only detect an effect of about
   0.3 to 0.45R. No configuration can prove an edge, as revision 4 states.

## 6. Open items for the owner before stage 4
- Confirm or change the two [PROPOSED] thresholds in plan section 16: 20 trades for the
  matched-benchmark interval, 30 trades for a TRAIN label.
- Approve stage 4 (exits A to D, costs, per-trade outcomes, matched benchmark, random-walk
  excess R). Nothing in stage 4 has been run.
