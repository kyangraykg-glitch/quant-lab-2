# Strategy V2: results

**Frozen candidate: V2_6, long side only.** Two setup families are kept:
- **A, structural breakout:** a 15m close through a significant price area.
- **B, trend continuation:** a meaningful pullback to an area inside a 1h uptrend.

Entries confirm on a 15m close. Positions are held up to 3 sessions. The whole position closes at +1R (early profit-taking), at the stop, on momentum deterioration, or at the time exit, with one entry per opportunity.

**Sources and status:**
- Rules: `strategy/rules_v2.yaml`. Engine: `strategy/engine_v2.py`. Stages: `scripts/strategy_v2.py`.
- Results: `results/strategy_v2.json` and `results/strategy_v2_design.json`. Ledger: `results/strategy_v2_ledger.json`. Frozen hashes: `results/strategy_v2_rules.sha256`.
- All results are developmental. 2016–2024 was examined in earlier labs, and 2022–2024 by the Strategy V1 evaluation.

## 1. Headline (setup level: every distinct qualifying opportunity, overlaps included)

| | 2016–2021 design (selection-biased) | 2022–2024 single evaluation |
|---|---|---|
| Trades | 720 | 367 |
| Win rate [95% CI] | 50.0% [45.7, 54.3] | **58.6% [52.3, 64.5]** |
| Net expectancy, base cost [95% CI] | +0.122R [+0.015, +0.239] | +0.250R [+0.110, +0.426] |
| Net expectancy, 2× cost [95% CI] | +0.079R [−0.029, +0.197] | **+0.232R [+0.092, +0.408]** |
| Profit factor, base / 2× | 1.27 / 1.17 | 1.66 / 1.60 |
| Average win / loss (base) | +1.14R / −0.90R | +1.07R / −0.91R |
| Max drawdown / longest losing streak | 31.3R / 14 | 10.1R / 6 |
| Trades per month / months positive | 10.0 / 61% | 10.2 / 75% |
| Effective sample size (week clusters) | 524 | 248 |
| Matched random long entries, same management (2×) | mean −0.036, p95 +0.018: **100th percentile** | mean +0.032, p95 +0.133: **100th percentile** |

Cost sensitivity (net R at 0.5× / 1× / 2× / 3×):
- Design: +0.143 / +0.122 / +0.079 / +0.037.
- Evaluation: +0.260 / +0.250 / +0.232 / +0.214.

**Pre-declared recommendation criteria (2022–2024): all six passed.**
1. 2× expectancy > 0.
2. Bootstrap lower bound > 0 (+0.092).
3. Base profit factor ≥ 1.3 (1.66).
4. Positive in 3 of 3 years (2022 +0.28, 2023 +0.24, 2024 +0.18R at 2×).
5. Positive on both instruments (SPY +0.235, QQQ +0.229R).
6. At least the 90th percentile of matched random entries (100th).

**Target not met:** the owner's win-rate goal of 65–75%. The evaluation reached 58.6%, and the design period 50%.

## 2. Breakdowns, 2022–2024 (base cost; 2× cost in brackets)

| Split | Group | Trades | Win rate | Net R |
|---|---|---|---|---|
| Cell | A_long breakout | 321 | 57.0% | +0.185 (+0.167), PF 1.47, max DD 8.9R |
| Cell | B_long continuation | 46 | 69.6% | +0.708 (+0.689), PF 3.43 |
| Year | 2022 | 102 | 56.9% | +0.293 |
| Year | 2023 | 149 | 61.7% | +0.266 |
| Year | 2024 | 116 | 56.0% | +0.194 |
| Instrument | SPY | 184 | 60.9% | +0.254 |
| Instrument | QQQ | 183 | 56.3% | +0.247 |
| 1h condition | trend | 129 | 65.1% | +0.435 |
| 1h condition | transition | 186 | 55.9% | +0.157 |
| 1h condition | range | 52 | 51.9% | +0.129 |
| Volatility | ATR15 above its median | 183 | 57.9% | +0.260 |
| Volatility | ATR15 below its median | 184 | 59.2% | +0.241 |
| Grade | A | 156 | 64.1% | +0.305 |
| Grade | acceptable | 211 | 54.5% | +0.210 |
| Area | zone breakout | 308 | 57.1% | +0.198 |
| Area | trendline breakout | 13 | 53.8% | −0.121 |

Design-period years (base): 2016 −0.03, 2017 −0.08, 2018 +0.07, 2019 +0.23, 2020 +0.38, 2021 +0.11R. The first two design years lost.

## 3. Entry, exit and profit-taking comparisons (2016–2021, design; each configuration counts toward the budget of 6)

All eight cells (four families × long/short), distinct trades:

| Config | Entry / mode / management | Trades | Win rate | Net R base | 2× | PF | Max DD |
|---|---|---|---|---|---|---|---|
| V2_1 | 15m / swing / M_A structural target | 1323 | 35.6% | −0.035 | −0.074 | 0.95 | 90.7R |
| V2_2 | 5m / swing / M_A | 2093 | 35.8% | −0.036 | −0.078 | 0.94 | 107.1R |
| V2_3 | 15m / swing / M_B full exit at +1R | 1360 | 47.6% | +0.010 | −0.029 | 1.02 | 57.1R |
| V2_4 | 15m / swing / M_C half at +1R, rest to target | 1340 | 46.6% | −0.019 | −0.063 | 0.96 | 61.6R |
| V2_5 | 15m / intraday / M_A | 919 | 41.7% | −0.035 | −0.078 | 0.93 | 60.2R |
| V2_6 | V2_3 with one entry per opportunity (refinement) | 1264 | 48.1% | +0.029 | −0.010 | 1.06 | 43.1R |

The breakout-long cell (A_long) in each configuration:

| Config | Trades | Win rate | Net R base / 2× | PF | Max DD |
|---|---|---|---|---|---|
| V2_1 | 688 | 39.8% | +0.105 / +0.062 | 1.18 | 52.5R |
| V2_2 | 1027 | 41.4% | +0.095 / +0.050 | 1.19 | 44.3R |
| V2_3 | 708 | 49.6% | +0.096 / +0.054 | 1.21 | 34.0R |
| V2_4 | 693 | 48.8% | +0.070 / +0.023 | 1.15 | 39.5R |
| V2_5 | 512 | 45.5% | +0.020 / −0.027 | 1.04 | 25.3R |
| V2_6 | 650 | 50.8% | +0.134 / +0.091 | 1.31 | 29.0R |

What the comparisons show:
- **Early profit-taking:**
  - Full early profit-taking at +1R (M_B) raised the win rate by about 10 points over the structural target (M_A). Expectancy was about the same, profit factor slightly higher, and drawdown lower (34 vs 52R on A_long).
  - Partial profit-taking (M_C) was worse than both, even before its extra exit cost.
  - Profit protection (M_D) was not run, for lack of configuration budget.
- **Entry timeframe:** 5m confirmation gave 50% more trades with about the same expectancy per trade as 15m.
- **Holding mode:** intraday holding was clearly worse than swing.
- **Re-entries:** second entries in the same opportunity lost in every configuration (−0.06 to −0.41R). This was the one documented refinement (V2_6).
- **Exit timing:** the early momentum-deterioration exit (internal break plus lost momentum) was not better than waiting for full opposing alignment. On V2_1's own entries the full-alignment exit gave −0.029R against −0.035R (A_long +0.121 vs +0.105R). This is a diagnostic, not a configuration.
- **Shorts:** shorts lost in every configuration, as in Labs 2–4 and V1. Families C (reversal) and D (countertrend) had too few or losing trades.

**Selection (declared rule).** A cell was retained if it had at least 50 trades with base net > 0. A configuration was eligible if its retained cells together had 2× net > 0 and base PF ≥ 1.2.

| Config | Retained cells | Trades | 2× net | Base PF | Win rate | Eligible |
|---|---|---|---|---|---|---|
| V2_1 | A_long, B_long | 759 | +0.060 | 1.173 | 39.4% | no |
| V2_2 | A_long | 1027 | +0.050 | 1.192 | 41.4% | no |
| V2_3 | A_long, B_long | 779 | +0.046 | 1.187 | 48.9% | no |
| V2_4 | A_long | 693 | +0.023 | 1.150 | 48.8% | no |
| V2_5 | A_long | 512 | −0.027 | 1.044 | 45.5% | no |
| V2_6 | A_long, B_long | 720 | +0.079 | 1.270 | 50.0% | **yes (selected)** |

Only the refinement was eligible, so the selection depends on it.

## 4. Diagnostics (frozen cells)

| | 2016–2021 | 2022–2024 |
|---|---|---|
| Median MFE / MAE in trade (MFE capped by the +1R exit) | 0.87R / 0.64R | 1.00R / 0.55R |
| Reach +0.5R before the stop (hypothetical structural path) | 69% | 70% |
| Reach +1R before the stop | 55% | 59% |
| Reach +1.5R before the stop | 45% | 50% |
| Reach +2R before the stop | 39% | 44% |
| Reach the structural target before the stop | 41% | 46% |
| Median minutes to +1R | 87 | 62 |
| Losing trades that had reached +0.5R | 29% | 21% |
| Exit reasons (2022–2024) | | +1R 202, stop 105, deterioration 60 |

The path figures follow price from the fill to the original stop or the 3-session horizon. They ignore the +1R exit, so they describe what the setup offered, not what the rules took. The share of trades that reached +1.5R or +2R only after the actual exit was 44% and 41% in 2022–2024. That is post-exit movement, not an executable rule.

**Where V2 setups fail.** Recognition and timing work on the long side:
- the strategy beat matched random entries in both periods;
- 55–59% of trades reach +1R before the stop.

The weak points are elsewhere:
- **Shorts:** every short family failed.
- **Low-volatility years (2016–2017):** the $0.20 minimum stop and costs weigh more there.
- **Structural targets:** they are reached only 41–46% of the time, which is why the +1R exit helps the win rate.

## 5. Opportunity counts and rejections (setup level, all families and both directions)

| 2016–2021 (2022–2024) | Breakout A | Continuation B | Reversal / countertrend C+D |
|---|---|---|---|
| Identified | 12,063 (6,109) | 1,558 (790) | 6,069 (3,141) |
| Duplicates (same level broken again within 26 bars) | 5,418 (2,684) | | |
| Rejected at identification (1h structure and EMA against) | 1,591 (789) | | |
| Ended without entry | failed breakout 2,995; expired 2,059 | new leg high before a setup 939; too deep 210; 1h swing broken 184; expired 138; 1h structure changed 87 | area broken 4,353; expired 1,716 |
| Armed (developing setup with a trigger) | 5,054 (2,636) | 676 (369) | 2,699 (1,582) |
| Entries | 1,145 (605) | 92 (65) | 148 (97) |
| Entry attempts rejected: opposing significant area within 1R | 1,003 (516) | 101 (54) | 161 (100) |
| Entry attempts rejected: stop wider than the cap | 324 (142) | 106 (51) | 390 (247) |
| Entry attempts rejected: outside the decision window | 136 (90) | 32 (15) | 45 (40) |
| Never triggered: extended beyond the trigger / no momentum | 934 / 456 | 125 / 132 | 320 / 152 |
| Simultaneous duplicates flagged (any family, 15 min) | 72 (32) | 4 (3) | 45 (22) |

There are no frequency caps. A rejected or incomplete entry does not end an opportunity: monitoring continues until it is invalidated or expires.

## 6. Portfolio level (executable: at most 1 position per instrument and 2 in total, 1R each)

| | 2016–2021 | 2022–2024 |
|---|---|---|
| Trades taken / skipped by the limits | 639 / 81 | 336 / 31 |
| Win rate | 49.5% | 56.9% |
| Net R base (2×) | +0.113 (+0.071) | +0.180 (+0.162) |
| Profit factor / max drawdown | 1.25 / 25.5R | 1.46 / 9.0R |
| Weekly R correlation, SPY vs QQQ | 0.38 | 0.20 |

## 7. Comparison with Strategy V1 (frozen K5, same data, same exclusions)

| 2022–2024 | V1 (breakout-retest long, structural target) | V2_6 |
|---|---|---|
| Trades | 105 | 367 |
| Win rate | 39.0% | 58.6% |
| Net R at 2× [95% CI] | +0.132 [−0.224, +0.492] | +0.232 [+0.092, +0.408] |
| Profit factor | 1.24 | 1.66 |
| Max drawdown | 8.3R | 10.1R |

## 8. Checks, limitations and deviations

- **Look-ahead check.** The full pipeline was rerun on data cut at 2023-06-15 and compared with the full run. Of the 489 trades from 2022 onward that closed before the cut, 488 matched exactly, outcomes included. The one missing trade could not be simulated because its 3-session holding period ran past the cut.
- **Tests:** truncation, rules-as-written checks and management accounting are in `tests/test_strategy_v2.py`.
- **2022–2024 is not clean.** It is chronologically after the design period, but Strategy V1 had already been evaluated on it. V1 had shown breakout-retest longs doing well there. V2's design did not use V1's evaluation results, but the family choice is not independent of them.
- **The selection is biased.** The refinement was chosen after seeing V2_1–V2_5, and only the refinement passed the eligibility rule.
- **The evaluation beat the design period by a wide margin** (+0.23 vs +0.08R at 2×). Expect forward results to fall back toward the design-period level.
- **The design period was weaker:**
  - 2016 and 2017 lost;
  - the design-period 2× interval includes 0.
- **B_long is small** (46 evaluation trades). Its +0.71R should not be relied on.
- **Changes made before any outcome** (from counts only, during the build):
  - B's maximum depth went from 3.0 to 6.0 ATR15;
  - B's momentum-loss definition was changed;
  - the extension check uses the ATR15 of the decision bar;
  - an incomplete ATR horizon now returns no trade.
  During the build, a code check on 2016 SPY printed trade and exit-reason counts, but no R values.
- **Assumptions:**
  - fills at the next 1-minute open;
  - gaps through the stop or the +1R level fill at the open;
  - stop first when both are touched in one minute;
  - costs of 1¢ per share per side, stressed to 2× and 3×;
  - no market-impact model.
- **The +1R exit is an R-based proxy, not the owner's 30% options rule.** It needs options contract data to test. A single options contract also cannot be partly sold.
- **Data excluded or untested:**
  - replay-reserved sessions (about 17%) are excluded, and so are the sealed files;
  - the legacy 2025–2026 window was not touched;
  - no other instruments were tested.

## 9. Recommendation

**Independent validation is justified.** V2_6 long is the first candidate in this project to pass every pre-declared criterion on its evaluation period. It also beats matched random entries with the same management in both periods.

It is not yet validated:
- the evaluation period had been seen before;
- the design-period result is weak (2× interval includes 0);
- the win rate (59%) is below the 65–75% goal.

Validation options that need the owner's approval:
1. **Prospective tracking from today**, manual or by a non-trading agent logging signals. This is the cleanest, and needs no data purchase.
2. The legacy 2025–2026 window. It is locked and not untouched.
3. Other liquid ETFs, which may need new data.

No live trading.
