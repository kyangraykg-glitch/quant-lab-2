# Strategy V3: results and rules (frozen V3_D)

V3_D is frozen. Its hashes are in `results/strategy_v3_rules.sha256`.

| What | Where |
|---|---|
| Rules | `strategy/rules_v3.yaml` (changes on top of frozen V2_6) |
| Engine | `strategy/engine_v3.py` (wraps the unchanged `engine_v2.py`) |
| Price-action module | `strategy/pa.py` |
| Runner | `scripts/strategy_v3.py` |
| Results | `results/strategy_v3_design.json`, `results/strategy_v3_cycle2_diagnostics.json`, `results/strategy_v3.json` |
| Ledger | `results/strategy_v3_ledger.json` |

## How V3 was developed

Each rule set was committed before its outcome was seen:

1. Cycle 1 rules: commit 3439a9f.
2. Price-action measures: commit 0e4159d.
3. Cycle 2 rule: commit 340af81.

The design period is 2016–2021. 2022–2024 was reported once, after the freeze; it had already been examined during V2, so it is a reference, not out-of-sample. No holdout, sealed files or 2025–26 data were used. Five configurations ran: four in cycle 1 and one of the three allowed in cycle 2.

| Config | Changes vs V2_6 | Design n | Win | 2× net | 2× total | PF 2× | DD 2× | Verdict |
|---|---|---|---|---|---|---|---|---|
| V2_6 | — | 720 | 50.0% | +0.079 | 57.0 | 1.17 | 44.2 | baseline |
| V3_A | displacement | 600 | 52.7% | +0.112 | 67.3 | 1.23 | 39.9 | justified |
| V3_B | structural stop | 679 | 49.9% | +0.090 | 60.8 | 1.19 | 39.5 | justified |
| V3_C | opposing-alignment exit only | 720 | 51.8% | +0.094 | 67.5 | 1.19 | 45.5 | justified |
| **V3_D** | **A + B + C** | **564** | **55.3%** | **+0.153** | **86.5** | **1.31** | **30.5** | **selected, frozen** |
| V3_E | V3_D + breakout acceptance | 422 | 56.2% | +0.204 | 86.0 | 1.42 | 30.8 | failed the declared rule (total R 0.46 lower) |

For cycle 2, the diagnostics supported only one entry rule (breakout acceptance). They supported no management rule: only 23 opposing-alignment exits remain under V3_D, and correction measures for family B covered too few trades (59). V3_E has better per-trade quality and the same total R on 25% fewer trades. The rule declared in advance requires total R not to fall, so V3_E was not adopted, and it was not re-tuned.

## Frozen V3_D vs V2_6

All figures are at 2× costs, setup level, long only, cells A and B.

| | V2_6 design | V3_D design | V2_6 reference | V3_D reference |
|---|---|---|---|---|
| Trades | 720 | 564 | 367 | 301 |
| Trades per month | 10.0 | 7.8 | 10.2 | 8.4 |
| Win rate | 50.0% | 55.3% | 58.6% | **63.1%** |
| Net expectancy | +0.079R | +0.153R | +0.232R | **+0.305R** |
| 95% CI | [−0.03, +0.20] | **[+0.03, +0.28]** | [+0.09, +0.41] | [+0.15, +0.50] |
| Profit factor | 1.17 | 1.31 | 1.60 | 1.79 |
| Base-cost profit factor | 1.27 | 1.41 | 1.66 | 1.85 |
| Total R | 57.0 | 86.5 | 85.2 | 91.9 |
| Max drawdown | 44.2R | 30.5R | 10.2R | 9.5R |
| Drawdown duration | 1484 days | 1265 days | 95 days | 90 days |
| Longest losing streak | 14 | 8 | 6 | 6 |
| Average win / average loss | +1.11 / −0.94 | +1.17 / −1.11 | +1.05 / −0.93 | +1.10 / −1.05 |
| Family A (breakout) | +0.09 (650) | +0.17 (505) | +0.17 (321) | +0.24 (258) |
| Family B (continuation) | −0.03 (70) | −0.02 (59) | +0.69 (46) | +0.70 (43) |
| Portfolio (1 per instrument, 2 total) | +0.071, DD 37.3 | +0.152, DD 30.7 | +0.162, DD 9.2 | +0.221, DD 8.4 |
| Percentile vs matched random | — | 100th | — | 100th |

**By year and instrument (V3_D):**
- Design years: 2016 −0.08, 2017 −0.10, 2018 +0.08, 2019 +0.38, 2020 +0.44, 2021 +0.13.
- Reference years: 2022 +0.31, 2023 +0.29, 2024 +0.32.
- Both SPY and QQQ are positive in both periods.

**Trading decisions vs V2_6 in the design period:**
- 156 trades removed: 102 losers avoided and 54 winners excluded, together worth −30.9R.
- Of the 537 trades with the same entry, 18 improved and 30 got worse, a net of +9.6R; 12 losses became wins.
- 27 entries were delayed, and they did worse: +5.5R → −5.5R.

## V3_D rules (for manual and automated use)

Use the V2_6 playbook (`docs/strategy_v2_playbook.md`) with three changes:

1. **Displacement.** Enter only if the trigger candle closes at least 0.5 × ATR15 above the 15m EMA20, and the 15m EMAs are not chopping (the classifier is not in "consolidation"). If this fails, keep watching until the setup window ends.
2. **Structural stop only.** The stop goes 0.05 ATR beyond the structural invalidation point. If that is closer than max(0.4 ATR15, $0.20), skip the trade. Never widen the stop to an arbitrary distance.
3. **Hold through pullbacks.** Exit early only when the 15m EMAs turn against the trade (bearish loose alignment). Otherwise hold until the +1R exit, the stop, or 15:55 on the third session.

## Remaining weaknesses

- The win rate is 55% (design) and 63% (reference), still below the 65–75% goal. Profit factor reaches the 1.75 goal only in the reference period.
- 2016–17 is negative in quiet, low-volatility markets, and the drawdown lasts more than 3 years.
- Family B is flat in the design period and strong only in 2022–24, so its evidence is thin (59 and 43 trades).
- Entries delayed by the displacement wait performed worse in both periods. Rejecting such setups outright, instead of waiting, is a candidate for later. It was not tested, to stay within budget.
- The average loss is larger than 1R (−1.11R) because of gaps through the stop and the full-R stops that the removed early exit used to cut.
- Selection bias: V3_D was chosen on 2016–2021, and 2022–24 is not clean. Real validation has to be prospective.
- +1R on the underlying is not a 30% options return; instrument-specific exits need separate validation.
