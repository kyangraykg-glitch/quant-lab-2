# Corrective development — execution foundation

**The corrected execution foundation is now the conservative development benchmark.** It filled 201 executable SPY/QQQ trades in 2016–2021 and returned **−21.29R stressed**, or **−0.1059R per trade**, with a **0.817 profit factor**. It also lost −7.86R gross after price slippage and before the fixed friction charge. The original B1 remains frozen and its 411 setup trades reproduced row by row before evaluating any correction. B1's executable stress result was +88.38R. Capping targets and debiting slippage on the fixed B1 trades left +4.64R; the full causal replay changed which orders filled, and its returns were lower still.

The benchmark is a development simulator. Quote, queue, size, partial-fill behavior and broker-specific order semantics were unobservable in the authorized minute data. The negative result establishes that this model did not reproduce historical profitability under the new execution contract. The stress week-block expectancy interval was **[−0.2632R, +0.0605R]**, so the sample does not settle the sign of future expectancy. No thresholds were optimized, no next strategy model was executed, and no data beyond 2021 or prospective records were consulted.

## Evaluation by correction

### Executable portfolio at stressed costs

| Case | Trades | Gross R | Net R | Win | Exp. R | PF | Realized DD R | Marked DD R | Underwater days |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Frozen B1 | 366 | +115.16 | +88.38 | 57.6% | +0.2415 | 1.513 | 22.65 | 23.74 | 1191.94 |
| Terminal fix only | 361 | +112.05 | +85.67 | 57.3% | +0.2373 | 1.508 | 22.75 | 23.84 | 1195.73 |
| Target cap only | 366 | +50.96 | +24.17 | 57.6% | +0.0661 | 1.140 | 24.74 | 26.02 | 1400.03 |
| Fixed-trade conservative | 366 | +31.42 | +4.64 | 57.6% | +0.0127 | 1.025 | 37.06 | 38.34 | 2127.77 open |
| Causal execution, legacy lifecycle | 203 | -7.84 | -21.50 | 47.3% | -0.1059 | 0.817 | 38.02 | 39.68 | 2132.06 open |
| Corrected execution foundation | 201 | -7.86 | -21.29 | 47.3% | -0.1059 | 0.817 | 37.82 | 39.48 | 2132.06 open |

### Setup book at stressed costs

| Case | Trades | Gross R | Net R | Win | Exp. R | PF | Realized DD R | Marked DD R | Underwater days |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Frozen B1 | 411 | +120.17 | +89.65 | 56.5% | +0.2181 | 1.453 | 24.67 | 25.75 | 1207.73 |
| Terminal fix only | 402 | +116.07 | +86.28 | 56.5% | +0.2146 | 1.451 | 23.31 | 24.34 | 1207.73 |
| Target cap only | 411 | +48.60 | +18.08 | 56.5% | +0.0440 | 1.091 | 30.41 | 31.68 | 1620.69 |
| Fixed-trade conservative | 411 | +26.13 | -4.38 | 56.5% | -0.0107 | 0.979 | 44.22 | 45.44 | 2117.73 open |
| Causal execution, legacy lifecycle | 220 | -6.41 | -21.34 | 47.7% | -0.0970 | 0.831 | 40.39 | 42.21 | 2132.06 open |
| Corrected execution foundation | 217 | -5.48 | -20.15 | 47.9% | -0.0928 | 0.837 | 40.19 | 42.01 | 2132.06 open |

### Executable portfolio at base costs

| Case | Trades | Gross R | Net R | Win | Exp. R | PF | Realized DD R | Marked DD R | Underwater days |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Frozen B1 | 366 | +115.16 | +101.77 | 57.6% | +0.2781 | 1.612 | 19.18 | 20.40 | 1065.81 |
| Terminal fix only | 361 | +112.05 | +98.86 | 57.3% | +0.2739 | 1.608 | 19.18 | 20.40 | 1065.88 |
| Target cap only | 366 | +50.96 | +37.57 | 57.6% | +0.1026 | 1.226 | 20.16 | 21.38 | 1217.77 |
| Fixed-trade conservative | 366 | +31.42 | +18.03 | 57.6% | +0.0493 | 1.101 | 29.09 | 30.38 | 1612.99 |
| Causal execution, legacy lifecycle | 203 | -7.84 | -14.67 | 47.3% | -0.0723 | 0.871 | 33.68 | 35.55 | 2132.06 open |
| Corrected execution foundation | 201 | -7.86 | -14.57 | 47.3% | -0.0725 | 0.870 | 33.60 | 35.47 | 2132.06 open |

The setup book applies opportunity and duplicate handling without portfolio position capacity. Setup marked drawdown can include overlapping positions in the same instrument and is diagnostic. The executable book enforces one active instrument slot and two total. The corrected simulator normalizes by the planned limit-to-stop R. Frozen bridges use their original cost and risk denominator. This is a documented units change at the trade level. Gross for the fixed conservative bridge and causal models is after explicit price slippage and before flat friction. Base and stress subtract $0.02 and $0.04 per share respectively. Full precision and the base setup results are in results.json.

- **Terminal fix alone.** The family B trigger from the prior bar no longer enters on the close that completes a new leg. Nine frozen setup trades were removed. The 402 common trades had the same intents and exits. Portfolio arbitration changed from 366 to 361 trades, with six originals absent and one new. Stress fell from +88.38R to +85.67R.
- **Target cap alone.** Limit favorable target fills to the intended target and leave adverse stop gaps as modeled. Same decisions, exits and portfolio membership. Stress net fell by 64.21R. This isolates the favorable price improvement.
- **Fixed-trade conservative bridge.** Apply the capped output plus a two-cent entry debit and a two-cent debit on stops and market exits. It is a price sensitivity on frozen decisions and times, so the +4.64R cannot be interpreted as a replay of a causal order contract.
- **Causal execution.** Price qualification is now driven by the completed candle and a limit committed before the arrival open. One full minute of latency, order cancellation, the target trade-through rule, slippage, fixed risk and real order reservations are applied jointly. The causal legacy-lifecycle arm keeps the B completion and expiry conventions for comparison. Both causal arms had similar negative P&L. Applying the corrected completion and expiry policy improved stressed executable P&L by +0.22R while removing two net fills. This isolates the combined lifecycle policy's marginal effect conditional on the execution model.
- **Duration correction.** B1's previous 1,190 days were measured through the last underwater exit. The corrected realized portfolio duration is 1,191.94 days through the recovery exit. This reporting-only change does not alter membership or profitability. In the corrected portfolio, the longest realized underwater interval began February 25, 2016 at 14:34 UTC and remained open at the December 27, 2021 16:04 UTC final exit (2,132.06 days). Minute marks showed 39.48R peak-to-trough, versus 37.82R on booked exits. Minute-close marks exclude extended-hours and intraminute risk.

## Execution contract in use

At the 15m signal close, check the inherited structure, EMA and breakout rules, the decision window and the applicable terminal state. Then build a fixed buy limit at close + $0.02, a stop 0.05 decision ATR below structural invalidation, and a planned +1R target off the limit. Check the natural >1 ATR minimum at the anchor, the 2.5 ATR maximum at the limit and significant target room through the allowable band. A stop/target bracket is locked before the eventual opening price is known.

Reserve an instrument slot before submitting. At one minute after the confirmation, fill only if the observed RTH minute open plus modeled entry slippage is within the known limit. An absent arrival bar, invalid session or price above tolerance cancels the order. Do not wait and look for a favorable later print. A better-than-planned fill remains a fill, even if it creates less than 1 ATR of actual risk. Record discrepancies and retain the planned denominator. The corrected portfolio had eight actual-risk exceptions, six target-room exceptions at actual fills and zero fills below the stop. A fill at or below the stop would unwind via the next observable open and would appear in the trade ledger.

The target receives only its posted price and requires a $0.01 trade-through after the entry minute. Stops preserve adverse open gaps and add $0.02 of adverse slippage. The stop is active in the entry minute. Subsequent same-minute ambiguity at an open inside the bracket is resolved stop-first. Opposing EMA confirmation gets one-minute modeled latency. The scheduled exit uses the predefined RTH clock and the early-close convention, with modeled market slippage. SEC order-type descriptions corroborate economic limit and stop behavior. They do not substantiate the particular minute proxy or the chosen cost debits. [SEC order types](https://www.investor.gov/introduction-investing/investing-basics/how-stock-markets-work/types-orders)

## Order funnel and opportunity arbitration

| Portfolio order reason or state | Evaluation rows |
| --- | --- |
| Rejected at qualification | 820 |
| Significant area inside planned 1R | 359 |
| At/below natural-risk minimum at decision | 303 |
| Above 2.5 ATR risk at limit | 158 |
| Submitted | 405 |
| Filled | 201 |
| Canceled for price above limit | 204 |
| Canceled for missing bar or invalid session | 0 |
| Portfolio capacity blocked | 68 |
| Duplicate submission blocked | 23 |
| No materially changed arm | 778 |
| Outside the decision window | 116 |
| Controlled terminal crossings suppressed before full signal checks | 1097 |

Counts are evaluation rows. A single opportunity can generate several. The terminal count covers continuation-completion bars and bars after nominal expiry, and is a raw price-crossing count before momentum and order filters. It is not an estimate of removed trades. The corrected portfolio filled 49.6% of submitted orders. The $0.02 tolerance is fully consumed by the $0.02 entry debit, so a raw arrival open above the decision close cancels the order. This strict result follows from the fixed contract and is not an estimate of real fill rates. Arrival cancels do not free the simultaneous duplicate candidate to use a print the first intent already inspected. A later independently rearmed signal can become eligible. Dormant C/D families are excluded from reservation, so the corrected engine does not carry frozen shadow duplicate candidates into order arbitration.

Against the 366 frozen executed opportunities, 178 were absent (113 prior winners and 65 prior non-winners), and 13 new opportunities appeared. Of the common opportunities, 17 used a later confirmation, two an earlier confirmation, and the remaining 169 matched the original 15m decision timestamp. Actual execution of every corrected entry was separately delayed by the modeled minute. The package includes opportunity and order ledgers supporting these counts and identifies qualification rejections, fills, cancels, capacity blocks, stale pairs and structural terminal exclusions. The corrected portfolio closed 81 regular stops, 16 adverse stop gaps, 68 targets, 26 capped opening target fills and 10 EMA exits.

## Verification and limitations

Eleven new regression tests passed, covering terminal and expiry boundaries, structural stop and room over the price band, exact arrival and session cutoff, missing minutes, marketable-limit cancellation, target touch/through behavior, cap and stop gap treatment, intrabar ambiguity, delayed EMA exits, below-stop fill handling, peak-to-recovery duration, and duplicate behavior after a canceled order. The existing 26 frozen development tests passed separately. The chronological prefix replay agreed on 526 order-state rows and 30 fills/exits after data truncation. Runtime assertions checked no reserved entries, unique filled opportunities, booked execution delay, limit compliance, target caps and same-instrument portfolio non-overlap. The frozen source and selection checksums were verified and the original tracked tree has no changes.

The adapter keeps the prior session-specific qualification dates. It assumes a complete daily RTH session list as observed and no route to trade on omitted data. Without timestamped quotes and broker-eligible prints, the arrival price and target trade-through proxy remain assumptions. The retest, EMA and structure features are mechanical and leave discretionary intent only partly specified. The accounting is equal-risk R, not an account-dollar risk estimate.

## Next strategy-development specification

1. **Bearish structure first.** Define a protected swing break and a subsequent confirmed lower high/lower low. Record 4H/1H agreement separately from EMA momentum. Explicitly separate a pullback within an intact bullish structure, a transition after a protected-level break, and a confirmed bearish continuation. Compare false breakdowns without relabeling them after observing the target.
2. **Acceptance at the actual structural edge.** Specify a causal reclaim invalidation and fresh retest confirmation. Keep failed acceptance measured after entry in an outcome column. Use time-masked chart examples and matched order funnels to test whether the refined pre-entry state avoids losses without discarding too many winners.
3. **Dedicated same-session hypotheses.** Design a setup whose confirmation clock, structural stop and opposing target fit the remaining RTH session. Predeclare any faster confirmation as a single distinct test, and compare it with the same same-session horizon and realistic limit/stop contract. Log time-to-threshold with unresolved cases censored at liquidation. Treat variation in exits, target size and confirmation timing as separate changes.
4. **Market conditions and duration.** Track 1H/4H agreement, volatility relative to price, cost in R and concurrent positions. Check whether the proposed edge survives weak periods and both ETFs under capped target execution. Measure marked and realized drawdown, recovery, and frequency. Predefine comparisons and preserve week-level dependence. Require meaningful positive stressed executable economics before a prospective candidate freeze.

The detailed development spec is included with the source. The next authorized research cycle should specify one bearish structural hypothesis and one intraday hypothesis before testing, with separate execution verification and retained price-action, structural and EMA features. This work completed the foundation and the specification only.
