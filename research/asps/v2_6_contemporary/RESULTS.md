# V2_6 contemporary evaluation: result

**Date:** 2026-12-28. **Outcome: FAILED. V2_6 is closed definitively.** It passed 1 of 9 retention tests. One run, no rerun. Specification frozen at commit `32985a2`, before the data request.

Portfolio book, corrected fills, stressed costs, unless stated. SPY and QQQ, long only. **2016–2018 was used only as warm-up.**

## Retention standard
| # | Test | Mark | Result | |
|---|---|---|---|---|
| 1 | Expectancy, 2025–26 | ≥ +0.10R, ≥ 100 trades | **−0.121R**, 222 trades | Fail |
| 2 | Profit factor, 2025–26 | ≥ 1.20 | **0.77** | Fail |
| 3 | Earlier periods above zero | Both | 2019–21 **−0.027R**; 2022–24 +0.115R | Fail |
| 4 | Reliable profitability, 2022–26 | 5% lower bound > 0 | **−0.056R** | Fail |
| 5 | Consistency, 2019–26 | ≥ 6 of 8 years; both instruments positive | **4 of 8**; SPY +5.0R, QQQ −2.6R | Fail |
| 6 | Maximum drawdown, 2019–26 | ≤ 15R | **31.5R**, still open at the end | Fail |
| 7 | Win rate, 2019–26 | ≥ 50% | 51.6% (2025–26: 47.3%) | Pass |
| 8 | Matched entries | ≥ +0.10R; above 95th percentile; better in 2025–26 | +0.074R, above all 100 draws; **−0.042R in 2025–26** | Fail |
| 9 | Improvement over HTC-A | Correlation ≤ 0.30; higher ratio | Correlation 0.18; ratio **0.086 against 0.247** | Fail |

## Periods
| | Trades | Win rate | Expectancy | PF | Total | Drawdown | A month | Against matched entries |
|---|---|---|---|---|---|---|---|---|
| 2019–21 | 320 | 49.4% | −0.027R | 0.94 | −8.7R | 22.7R | 8.9 | +0.073R |
| 2022–24 | 330 | 56.7% | +0.115R | 1.30 | +38.0R | 8.4R | 9.2 | +0.155R |
| **2025–26** | 222 | 47.3% | **−0.121R** | 0.77 | −26.9R | 31.5R | 9.4 | −0.042R |
| **2019–26** | 872 | 51.6% | **+0.003R** | 1.01 | +2.4R | 31.5R | 9.1 | +0.074R |
| Setup book, 2019–26 | 960 | 52.2% | +0.013R | 1.03 | +12.5R | 35.0R | 10.0 | +0.084R |

| Year | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| Trades | 90 | 113 | 117 | 92 | 137 | 101 | 116 | 106 |
| R per trade | −0.072 | +0.064 | −0.081 | +0.111 | +0.139 | +0.087 | −0.059 | −0.188 |

**Earlier findings, not rerun:** with original fills, 2016 averaged −0.089R, 2017 −0.155R and 2018 +0.031R (setup book).

## Splits
Expectancy, with trades in brackets. * = under 100 trades.

| | 2019–21 | 2022–24 | 2025–26 | 2019–26 | PF, 2019–26 | Against matched, 2019–26 |
|---|---|---|---|---|---|---|
| Structural breakout | −0.015R (294) | +0.094R (302) | −0.139R (205) | −0.006R (801) | 0.99 | +0.070R |
| Trend continuation | −0.164R (26*) | +0.341R (28*) | +0.094R (17*) | +0.097R (71*) | 1.23 | +0.123R |
| Same session | −0.050R (257) | +0.112R (287) | −0.081R (180) | +0.006R (724) | 1.01 | +0.073R |
| Overnight | +0.067R (63*) | +0.135R (43*) | −0.291R (42*) | −0.015R (148) | 0.98 | +0.096R |
| SPY | −0.062R (169) | +0.151R (163) | −0.079R (114) | +0.011R (446) | 1.02 | +0.092R |
| QQQ | +0.012R (151) | +0.080R (167) | −0.165R (108) | −0.006R (426) | 0.99 | +0.056R |

- **Continuation is not a lead.** It rests on 71 trades over eight years. In the larger setup book, 2025–26 continuation lost 0.092R (23 trades).
- Same-session and overnight are known only after the trade. They are not usable rules.

## HTC-A
| 2019–26 | Trades | Expectancy | PF | Total | Drawdown |
|---|---|---|---|---|---|
| HTC-A alone | 58* | +0.666R | 2.35 | +38.6R | 7.7R |
| HTC-A with V2_6 | 841 | +0.036R | 1.08 | +30.5R | 28.6R |

V2_6 is different from HTC-A (monthly correlation 0.18; 10% of entries came while HTC-A held the same instrument), but it adds risk without profit. No HTC-A entry came while V2_6 was open, and open risk never exceeded 2R.

## Original objectives, 2019–26
| Objective | Result | Met |
|---|---|---|
| Expectancy +0.30R | +0.003R | No |
| Win rate 50%, preferably 65–75% | 51.6% | Minimum only |
| PF 1.75 | 1.01 | No |
| Drawdown 15R | 31.5R | No |
| Two-thirds of years positive, both instruments | 4 of 8; QQQ negative | No |
| At least 6 trades a year | About 110 | Yes |

## Risk conflicts
- **Stop widening** affected only 3 of 872 trades, so it did not cause the failure.
- **Losses above 1.1R:** 103 of 872 trades, from gaps, slippage and costs. Losing overnight trades averaged −1.53R, while winners were held to about +0.94R.

## Does the fill assumption decide it?
No. If gaps through +1R fill at the open less $0.02, 2019–26 improves to +0.093R, but **2025–26 still loses 0.041R a trade**. Tests 1 and 2 fail either way.

## Validity
- **Original results reproduced exactly:** all 382 saved trades for 2019–21; 367 setups (+85.21R) and 336 portfolio trades (+54.32R) for 2022–24.
- **Prices:** 493 entry prices in earlier 2022–26 records match.
- **File checksums did not match (0 of 12).** After the run, all 39,285 regular-session 30-minute bars for 2016–21 built from the new files matched the separately saved bars exactly. The difference is in the files, not in those prices.
- **Exclusions:** no entry on a replay-reserved session. Nothing after 2026-12-18 requested.
- **Not independent:** V2_6 was designed on 2016–21 and selected with 2022–24 already seen. 2025–26 is its first unseen period.
- Raw bars deleted after the run. Trades: `evidence/trades_V2_6_corrected.csv.gz`. Full figures: `evidence/results.json`.

## Decision
Closed definitively under the frozen rule. No repair, variant or follow-up. HTC-A/B unchanged.
