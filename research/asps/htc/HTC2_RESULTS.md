# HTC2: focused continuation cycle on SPY and QQQ — results

- **Run:** single run of `htc2_eval.py`, frozen at `aad73ba` (`htc2_freeze.sha256`; every checksum verified before the run). Evidence is in `evidence/htc2/`.
- **Unchanged:** recognition, entry and the initial stop are HTC v1 V30. Only position management differs.
- **Not touched:** no sealed or holdout data was read. That covers TLT and XLE; the sector ETFs, GLD and IWM 2022–2024; and every instrument in 2025–2026.

## 1. Development, 2016–2021 (stressed costs, SPY+QQQ portfolio book)

| | A: V30 (50% at H, runner) | B: full position |
|---|---|---|
| Trades | 41 | 41 |
| Win rate | **51.2%** | 46.3% |
| Expectancy | +0.652R | **+0.814R** |
| Profit factor | 2.25 | 2.46 |
| Max drawdown | 6.1R | 6.5R |
| Average win / loss | +2.29 / −1.07R | +2.96 / −1.04R |
| Years positive | 4 of 6 | 4 of 6 |
| Worst year | −2.59R (2021) | −4.89R (2021) |
| Net without top 5 trades | +5.3R | +4.2R |
| Bootstrap 90% lower bound (month blocks) | +0.229R | +0.270R |
| Setup book (44 setups) | +0.674R | +0.840R |
| Matched control (same management) | +0.112R | +0.050R |
| Excess over control | +0.561R | +0.790R |
| Base-cost expectancy | +0.661R | +0.823R |
| Trades per year | 6.8 | 6.8 |

Per year, A: 2016 −0.89, 2017 +4.83, 2018 +2.84, 2019 +14.56, 2020 +7.97, 2021 −2.59.
Per year, B: 2016 −1.48, 2017 +7.72, 2018 +5.47, 2019 +17.01, 2020 +9.55, 2021 −4.89.

| Criterion | A | B |
|---|---|---|
| C1 win ≥ 50% | ✔ | ✘ |
| C2 expectancy ≥ +0.30R | ✔ | ✔ |
| C3 PF ≥ 1.75 | ✔ | ✔ |
| C4 DD ≤ 15R | ✔ | ✔ |
| C5 ≥ 5/6 years positive, none < −3R | ✘ (4/6) | ✘ (4/6, −4.89R) |
| C6 positive without top 5; bootstrap LB > 0 | ✔ ✔ | ✔ ✔ |
| C7 excess ≥ +0.10R | ✔ | ✔ |
| C8 ≥ 6 trades per year | ✔ | ✔ |
| **Tier** | **PROMISING** | **PROMISING** |

**Selection, by the frozen rule.** Only A is eligible (win ≥ 50% and DD ≤ 15R). **A is selected.** B has the higher expectancy, but its 46.3% win rate is below the 50% floor.

**What B changes, trade by trade.** The 44 setups were paired:
- B minus A averages +0.167R per trade. B is better on 13 trades, worse on 10 and equal on 21.
- B gains where the move carries to T2: it holds the full position instead of half.
- B loses where price trades through H and then falls back to a raised stop. A has already banked half at H on those trades, so every A trade that reached H was a winner (100%), against 90.5% for B.
- That fall-back case is the whole difference in win rate, and it is why B's worst year (2021) is deeper.

## 2. Reference, 2022–2024: A only, unmodified

**Data.**
- `lab5_ref` 1-minute bars aggregated to regular-session 30-minute bars, with 2021 dx bars as warm-up.
- Integrity: 753 of 753 sessions complete per instrument, none missing, none misaligned.
- The sealed manifest reserves 125 sessions in 2022–2024. They were computed by script, and no dates were printed.
- No dividends are credited.

| Measure | Value |
|---|---|
| Executable setups | 22 (minimum 12) |
| Portfolio trades | 22 |
| Win rate | 50.0% |
| Expectancy | **+0.875R** |
| Profit factor | 2.72 |
| Max drawdown | 2.0R |
| Per year | 2022 +0.35 (4 trades), 2023 +11.81 (12), 2024 +7.09 (6) |
| Net without top 5 trades | **+0.14R** |
| Bootstrap 90% lower bound | +0.28R |
| Base-cost expectancy | +0.88R |
| By instrument | QQQ 13 trades, +0.94R; SPY 9 trades, +0.79R |
| Exits | stop 11, T2 10, runner stop 1 |

- **Classification: CONFIRMS** (expectancy ≥ +0.15R, PF ≥ 1.35, DD ≤ 15R).
- On the reference period, objectives C1–C4 are all met, the win rate exactly at the 50% floor.
- This is a reference-period confirmation on previously examined years. It is **not** independent validation.

## 3. Critical review

1. **Neither management meets the full objective set.**
   - A misses consistency (C5): 2016 and 2021 were losing years. Its win rate (51.2% in development, 50.0% in reference) sits at the minimum.
   - The preferred 65–75% win rate is not reached by either management. It is not compatible with this payoff shape: structural stops, at least 1R of room to H, and winners averaging about +2.3R.
   - The tier is PROMISING, not PASS.
2. **The selection followed the frozen rule, not the best number.** B's +0.16R per-trade advantage came from accepting a sub-50% win rate and a −4.9R year. Under the stated objectives, A is the right choice.
3. **A's development results were already known** (HTC v1 report). Only B was new in development. The 2022–2024 run is the only new evidence for A.
4. **The reference result is good but thin and concentrated.**
   - 22 trades; the five best supply almost the entire profit (+0.14R net without them).
   - 2022, the only bear year, contributed 4 trades and +0.35R. The strategy mostly stood aside, which is consistent with its long-only higher-high/higher-low context.
   - The R distribution is bimodal: either about −1R, or about +2R or more.
5. **The samples are small.**
   - 41 development trades plus 22 reference trades is 63 trades in nine years.
   - The bootstrap lower bounds are positive (+0.23R and +0.28R), but a single bad year moves every criterion.
6. **Most of the edge is held overnight.**
   - In development, +0.53R of A's +0.67R setup expectancy came from overnight gaps.
   - In reference the split is more balanced: +0.39R overnight against +0.49R intraday.
   - Five development trades exited on gap-through stops. The cost is in the results, but gap risk is the main practical exposure.
7. **Frequency is low.** Roughly 7 trades a year across two instruments, which is practical for discretionary oversight but slow to accumulate evidence. The secondary sector ETFs diluted the edge in HTC v1, so widening the universe is not a ready fix.
8. **Data and accounting notes.**
   - Reference bars are built from 1-minute data, while development bars are Alpaca's native 30-minute bars. Both are SIP data under the same calendar, and the reference bars passed completeness checks, but the two series were not cross-checked on an overlapping year.
   - The reference period credits no dividends, which is conservative.
   - The status counts in `results.json` for the reference include 2021 warm-up recognitions; trades come only from 2022–2024 trigger sessions.
   - No defect was found and nothing was modified after the freeze.

## 4. Recommended next step

- **Status.** Keep HTC2-A (V30 management, SPY and QQQ) as the frozen leading candidate at tier **PROMISING**, supported by the 2022–2024 reference confirmation. Do not promote it and do not trade it live.
- **Decision needed from the owner on C5 and the win-rate objective.** Either accept a 50–55% win rate with 4 of 6 positive years as the operating objective for this strategy family, or retire it against the 65–75% preference, which it cannot structurally reach.
- **Do not spend the 2025–2026 holdout now.** At about 7 trades a year it would provide about 12 trades, too few to pass or fail the criteria.
- **Recommended path, if the owner accepts the revised objective:** prospective paper observation of the frozen rules on SPY/QQQ, with no changes, until about 30 new trades have accumulated. Then use the final holdout once as the confirming test.
- **Independent validation set.** TLT and XLE are a different asset class and sector, with no development evidence for HTC on them. Using them would test generality rather than validate this SPY/QQQ candidate, so they stay sealed unless the owner decides otherwise.
