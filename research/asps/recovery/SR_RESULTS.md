# Structural Recovery: development result

**Date:** 2026-12-27. **Run:** one frozen run, 2016–2021, 40 stocks (`SR_SPEC.md`, freeze `80f489e`). **Costs:** stressed. **2022+ data:** not opened.

**Frozen class:** long **PROMISING**; bearish **UNSUCCESSFUL**.
**Recommendation after the independent audit:** close SR as a standalone strategy and do not spend the 2022–2024 confirmation data on it.

## 1. Results against the objectives
| Long stocks | Setup book | Portfolio (median of 200 orderings) | Objective | Met |
|---|---|---|---|---|
| Trades | 941 | 372 | ≥ 150 setups | yes |
| Trades a week | 3.05 | 1.2 | ~2–3 (portfolio) | no |
| Expectancy | +0.139R | +0.078R | ≥ +0.30R | no |
| Profit factor | 1.24 | 1.13 | ≥ 1.75 | no |
| Win rate | 45.6% | 43.0% | ≥ 50% | no |
| Max drawdown | 66R | 29R | ≤ 15R preferred | no |
| Positive years | 5 of 6 | 4 of 6 | ≥ 5 | no |
| Stocks positive | 68% | 61% | ≥ 60% | yes |
| Excess over readiness control | +0.174R (5–95%: +0.043 to +0.312) | | ≥ +0.10R | yes |

- **Other controls:** +0.165R over ordinary lower-high bounces; +0.172R over random same-stock entries.
- **Overnight:** +0.04R of the +0.17R excess is overnight, +0.13R intraday.
- **One bar late:** portfolio +0.071R. Entry speed is not the problem.
- **Flat before earnings (27 stocks):** +0.111R against +0.133R. The earnings dates gave no benefit here.
- **Bearish mirror:** 1,545 setups, −0.323R, PF 0.59, no positive year, excess +0.03R.
- **SPY/QQQ long:** 34 trades, +0.389R, PF 1.79. **Fewer than 100 trades:** without the best five it loses money. Not evidence.

## 2. Supporting evidence
- The auditor rebuilt every bull trade from the bars: 940 of 941 match, and no error changes a headline.
- The excess survives controls taken within 20 sessions (+0.12R, 5% bound just above zero), so it is not only calendar timing.
- When a trade reached either T1 or its stop, it reached T1 first 43.4% of the time, against 39.8% for a market without tilt. The tilt comes from the entry, not the management.
- Costs are not the main problem: +0.171R before costs, +0.139R after, dividends included.

## 3. Contradictory evidence
- **A few market-wide rebounds make the money.** 26 December 2018 alone gave 48R of the 159R total excess. Without the best 5 of 443 entry days, expectancy is +0.01R and excess +0.04R. Removing only the best days is one-sided, but the next line is not.
- **Weighting every entry day equally: −0.03R, excess +0.02R (t 0.3).**
- **Isolated recoveries lose:** −0.18R on days with one signal (251 trades), +0.44R on days with six or more (244).
- **Years:** the excess is negative in 2016, 2017 and 2021.
- **The controls were not fully equal.** Their structural high sat 0.84 ATR further above the low. Matched on that, the excess falls to +0.08R (−0.05 to +0.22).
- **The portfolio cannot collect the best part.** The 3R cap keeps 65% of single-signal days and 12% of the busiest. Relaxing it would mean one large correlated market bet.

## 4. What the market-reading components showed
In-sample first look at 28 splits; corrected for multiple looks.

| Component | Reading |
|---|---|
| 5/9/20 EMA already aligned at entry | Worse in all 6 years (−0.07R against +0.34R). The only credible pattern on returns; borderline on excess (p 0.06) |
| Higher low already formed | Worse (0.00R against +0.30R); could be chance |
| Last leg smaller than the prior one | Better (+0.26R against −0.07R); suggestive |
| Significant area under the low | No benefit seen (+0.06R against +0.20R) |
| Broken trendline before the trigger | No usable pattern |

Waiting for more confirmation did not improve results; it mostly meant entering later. These are leads, not rules.

## 5. Did any requirement hurt?
| Requirement | From | Finding |
|---|---|---|
| Win rate 65–75% | Owner | Inconsistent with this payoff: it implies +0.64 to +0.91R a trade |
| PF 1.75 with ≥ +0.30R | Owner | Consistent with each other, but PF needs 54% wins here |
| 2–3 portfolio trades a week | Owner | Setups come in about 160 clusters; frequency pressure adds correlated or weak trades |
| 3R open-risk cap | Existing account rule | Justified, but removes the clustered days that made the profit |
| Bearish evaluated separately | Owner | Right: assuming symmetry would have been costly |
| Reserved replay sessions | Earlier project decision | Removed 246 triggers (16%); no evident bias |
| T1 at least 1R away | Claude | Removed 282 triggers; effect untested |
| PROMISING needs only a positive portfolio, no concentration test | Claude | **Too lenient.** It gave this result a better label than it deserves |
| Readiness control matched on bounce, not leg size | Claude | **Flattered the excess** |

No requirement explains the shortfall. The unrestricted setup book also misses the expectancy, PF and win-rate targets.

## 6. Recommendation
**Close SR as a standalone strategy.** The frozen class stays on record; this recommendation follows from the audit, not from a changed rule.
- An improvement would have to be fitted to a handful of rebound days already seen.
- The auditor puts a three-year confirmation at about 31% power even if +0.139R were true.
- This is a verdict on this rule set, not on market structure or price action generally.

**What would change this view:** the unchanged rules, on data never used for SR, showing leg-matched excess ≥ +0.10R with its 5% bound above zero, positive excess with days weighted equally, and portfolio expectancy ≥ +0.30R.

## 7. Limits
Six years, one regime mix, overlapping trades and a 2016 stock list. SPY/QQQ exclude dividends and use re-downloaded bars. Control files are kept locally with their hashes in `evidence/outputs.sha256`.
