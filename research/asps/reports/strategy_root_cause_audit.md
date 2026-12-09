# B1 strategy root-cause and execution audit

**B1 remains frozen.** The largest execution risk is the price improvement credited above the +1R target at the regular-session open. Capping the favorable fill cut executable development profit from **+88.38R to +24.17R**. Adding two cents of adverse execution on entries and market or stop exits reduced it to **+4.64R**. Same-session liquidation explains most of the intraday weakness. Bearish losses persisted under both EMA definitions and even with both higher timeframes bearish. Early-period drawdown combined weaker gross opportunity returns, higher friction in R and fewer profitable overnight exits.

The audit used only 2016–2021 development data. Fresh runs reproduced B1, F1, F2 and G1 trade records on instrument, opportunity, decision and exit timestamp, fill, stop, risk, gross R and exit reason. The approved reserved-session convention was preserved. No reference-period, holdout or prospective data were used. No strategy thresholds were searched.

## 1. Severity and practical impact

| Severity | Finding | Evidence and impact |
|---|---|---|
| High | Dependence on favorable RTH opens | Confirmed. Above-target opening fills supplied 72.65% of executable development profit. Actual attainable price improvement is unresolved. |
| High | Same-open fill-dependent admission | Confirmed modeling assumption. B1 decides natural stop distance, cap and target room using the price it simultaneously credits as the fill. A live order needs an explicit before-order estimate and rule for rejected or changed fills. |
| High | Same-session liquidation removes most of the swing advantage | Confirmed on identical B1 entries. The wide-cap portfolio fell from +0.2415R to +0.0421R per trade. |
| High | Bearish underperformance is broader than the EMA gate | Confirmed. Both F versions lost gross and net. Failed acceptance and adverse overnight gaps contribute. Short borrow, availability and distributions remain unmodeled. |
| High | Early drawdown is regime sensitive | Confirmed historical dependence across instruments and setup families. The causal mix of drift, volatility and structure remains unresolved. |
| Medium | Family B can enter on the close that completes its leg | Confirmed code defect relative to the documented terminal rule. Nine B1 trades affected. The correction lost +2.71R of portfolio profit. |
| Medium | Drawdown-duration counter stops at last below-peak exit | Confirmed reporting discrepancy against peak-to-recovery elapsed time. Corrected measurement adds roughly two days without changing R or trades. |
| Medium | Permissive initial context and coarse areas | Confirmed design. Family A permits some pullback trades against higher structure. Zone chaining and fill-inside-zone treatment can obscure which nearby level matters. |
| Low in this sample | RTH timestamp holes | Confirmed in the data. No B1 gap exit crossed an interior missing RTH minute. Unmodeled quotes and order priority remain material. |

## 2. Gap attribution and conservative execution

The exact 90.5% figure is reproducible at **setup level**. The 50 favorable gaps delivered +118.78R net, the 23 adverse gaps −37.67R, and the sum **+81.11R / +89.65R = 90.48%**. That assigns the full P&L of each gap-tagged trade to the gap category. Relative to a +1R target fill, the incremental favorable improvement was **+71.57R**, or 79.83% of frozen setup profit. After capacity, 43 favorable and 21 adverse gaps contributed +69.43R, or 78.56% of executable profit. The incremental favorable improvement was **+64.21R**, or **72.65%** of executable profit. Adverse gap fills cost 14.67R more gross than filling those 23 trades at −1R.

All 50 B1 favorable gap exits were first RTH minutes of new sessions. Nineteen adverse gaps were overnight and four were adjacent intraday minutes. The prior extended-hours series had already printed through the applicable threshold on **all 69 B1 overnight gap exits**. The median last extended print was one minute before the open, with a median absolute difference from the RTH open of $0.01 on favorable gaps and $0.02 on adverse gaps. This supports actual overnight movement, not a missing intraday-bar explanation. The median first-minute volume was 727,514 shares for favorable gaps. That measures prints across a minute, not liquidity obtainable at its opening price.

SPY and QQQ had 70 and 115 missing interior RTH minute timestamps respectively across six and seven runs. All observed sessions had a 09:30 minute record. The data are split-adjusted SIP trades. RTH session handling deliberately leaves extended-hours execution out. No raw/adjusted or distribution-event companion series was authorized for this audit, so individual corporate-action effects remain unresolved. The continuity between extended-hours and opening prints argues against an arbitrary RTH timestamp artifact.

### Stressed execution results

| Scenario / view | Trades | Win | Expectancy R | PF | Net R | Max DD R |
| --- | --- | --- | --- | --- | --- | --- |
| Frozen · setup | 411 | 56.5% | +0.2181 | 1.453 | +89.65 | 24.67 |
| Frozen · portfolio | 366 | 57.6% | +0.2415 | 1.513 | +88.38 | 22.65 |
| Target cap · setup | 411 | 56.5% | +0.0440 | 1.091 | +18.08 | 30.41 |
| Target cap · portfolio | 366 | 57.6% | +0.0661 | 1.140 | +24.17 | 24.74 |
| Cap + 2¢ debit · setup | 411 | 56.5% | -0.0107 | 0.979 | -4.38 | 44.22 |
| Cap + 2¢ debit · portfolio | 366 | 57.6% | +0.0127 | 1.025 | +4.64 | 37.06 |

The cap leaves adverse stop gaps and the actual exit minute intact. The extra $0.02/share is charged on all entries and each stop or market-style exit, including EMA and scheduled exits, on top of the existing $0.04 round-trip stress friction. It is an illustrative debit. The trade list, decision rules, targets, clocks and original R stay fixed in this price-only sensitivity. It does not test order rejection or requalification at a worse entry.

A resting limit may fill at its price or better. The simulator has no evidence that the order would participate in the first print or receive that improvement at full size. Market and stop-market prices can be worse than a trade print. Frozen execution reflects the opening test in both directions, gives the already-observed open precedence over the rest of that minute and assigns stop priority when the open lies between both touched prices. The ordering is defensible. The equal access implied for opening market and target-limit fills is unverified. Even the capped scenario assumes the target touch is fillable. Auction eligibility, order routing, size, quotes, depth and queue position would determine attainable results. [SEC order-type bulletin](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-14)

The surviving capped +24.17R includes the benefit of holding overnight to reach +1R, plus entry and management effects. The matched holding experiment below isolates the holding-horizon decision. Neither sensitivity estimates the setup's incremental contribution against time-matched random entries, so setup recognition cannot be causally separated from normal overnight ETF movement with these tests alone.

## 3. Bearish execution

| Scenario / view | Trades | Win | Expectancy R | PF | Net R | Max DD R |
| --- | --- | --- | --- | --- | --- | --- |
| F1 · setup | 286 | 47.9% | -0.1102 | 0.808 | -31.51 | 46.44 |
| F1 · portfolio | 271 | 48.3% | -0.1002 | 0.824 | -27.15 | 43.20 |
| F2 · setup | 282 | 48.6% | -0.0958 | 0.831 | -27.02 | 44.98 |
| F2 · portfolio | 267 | 49.1% | -0.0849 | 0.848 | -22.66 | 41.74 |

F1 uses EMA20 > EMA5. F2 uses EMA5 < EMA9, the directional reflection of the long entry condition. **281 trades had identical instrument, opportunity, time and outcome** across the two variants. Momentum blocked 1,438 F1 evaluation rows and 1,112 F2 rows. Trigger extension blocked 5,577 and 5,779, and significant areas inside 1R blocked 426 and 415. These are repeated evaluation rows, including inherited arbitration families. They are diagnostic funnel counts rather than distinct opportunity counts. The EMA change moved the funnel while leaving almost all completed outcomes intact.

F2's 28 trades with both 1H and 4H bearish averaged −0.089R. The 29 with both bullish averaged −0.159R. Bullish 1H with neutral 4H had the deepest loss per trade (−0.317R, 34 trades), while neutral 1H with bearish 4H was positive (+0.231R, 25 trades). The state implementation observes agreement of confirmed swing highs and lows. Neutral blends transitions and ranges. The evidence supports context dependence without identifying a tradable context filter or proving a discretionary trend interpretation.

| F2 path | Wins / losses | Stress R/trade | 4-bar boundary failure W/L | Median extension W/L | Median opposing room W/L |
|---|---:|---:|---:|---:|---:|
| Immediate breakdown | 49 / 51 | −0.088 | 0 / 17 | 0.197 / 0.272 ATR | 1.88 / 2.05R |
| Retest | 80 / 91 | −0.140 | 3 / 38 | 0.267 / 0.239 ATR | 2.08 / 1.98R |
| Continuation | 8 / 3 | +0.523 | N/A | 0.264 / 0.353 ATR | 2.04 / 1.88R |

Boundary failure means a close beyond the wrong side of the original edge by at least 0.15 decision ATR during the next four completed bars, including following bars after the trade exit. It is an outcome description. Breakdown losers extended farther and failed more often. Retest losers failed more often but were less extended beyond the trigger than winners. They had slightly deeper adverse penetration and weaker median EMA20 displacement. Median inside closes were zero for both outcomes, and original break-body and close location did not separate retest outcomes in the expected direction. Insufficient downside room and excessive extension did not consistently distinguish losers across paths.

F2 overnight favorable gaps returned +9.09R and adverse gaps −26.61R. Non-gap outcomes still lost −10.46R, and gross results lost −11.28R before costs. The short assumptions leave borrow cost, availability, dividend debits and execution constraints unmodeled.

Family B demands a confirmed directional 1H structure and a correction into a zone. Family A can take a breakdown or retest within a broader uptrend. F2 continuation returned +5.75R from 11 trades. Four winners had both timeframes bearish and all three losers lacked that alignment. Losing continuations followed a larger median impulse (10.72 ATR vs 7.32) and smaller relative retrace (0.302 vs 0.425). That pattern is compatible with exhaustion or poor location. Three losses are insufficient to establish either explanation. Neither F1 nor F2 had terminal-bar violations.

## 4. Intraday holding and cap experiment

| Scenario / view | Trades | Win | Expectancy R | PF | Net R | Max DD R |
| --- | --- | --- | --- | --- | --- | --- |
| 2.5 ATR swing · setup | 411 | 56.5% | +0.2181 | 1.453 | +89.65 | 24.67 |
| 2.5 ATR swing · portfolio | 366 | 57.6% | +0.2415 | 1.513 | +88.38 | 22.65 |
| 2.5 ATR same day · setup | 411 | 55.2% | +0.0302 | 1.082 | +12.41 | 21.85 |
| 2.5 ATR same day · portfolio | 369 | 56.6% | +0.0421 | 1.117 | +15.54 | 19.79 |
| 1.5 ATR swing · setup | 275 | 58.2% | +0.2773 | 1.583 | +76.26 | 14.09 |
| 1.5 ATR swing · portfolio | 256 | 59.0% | +0.2989 | 1.638 | +76.52 | 10.77 |
| 1.5 ATR same day (G1) · setup | 275 | 56.0% | +0.0478 | 1.126 | +13.16 | 15.43 |
| 1.5 ATR same day (G1) · portfolio | 256 | 57.4% | +0.0663 | 1.179 | +16.96 | 12.89 |

The 2.5 ATR same-session run retained all **411 identical B1 decisions and fills** and changed 138 exit timestamps. It forced 140 time exits versus zero for B1. The 1.5 ATR swing run matched 267 opportunities, with 265 identical decisions, exits and returns. It dropped 144 old opportunities and admitted eight new ones through the inherited lifecycle and duplicate ordering. Narrowing the stop cap improved per-trade expectancy in each holding mode at the cost of fewer trades. Keeping that cap fixed still left a gap of **+76.26R swing versus +13.16R intraday** at setup level.

B1's median age at decision was three completed 15m bars and it had 235 minutes left before the scheduled flat time. On the realized swing paths, 265 reached +0.5R and 156 reached +1R in their entry session. Imposing the 15:55 cutoff on the same entries reduced those counts to 259 and 145. The comparison uses favorable extrema before the exit minute and the executed price on the exit minute. It does not credit ambiguous favorable extrema where the stop won. Among trades reaching +1R, median elapsed time was 142 minutes under swing versus 78 under same-day liquidation. Different survivors drive part of that difference. Swing had 123 exits on a later session. Same-day liquidation eliminated them and reduced median MFE from 1.00R to 0.71R. Median structural risk stayed 1.37 ATR in the wide-cap pair, and fell to 1.25 ATR with the tighter cap.

For the same 40 entries made during the 15:00 ET hour, setup profit fell from +29.42R to +3.52R after same-day liquidation. Confirmation time, the remaining session clock and the +1R distance plausibly interact. The experiment varies holding time and cap, so it cannot isolate a shorter target or earlier confirmation as a remedy. G1 earned +35.01R gross and paid 21.85R stressed friction. The narrower-cap swing ran the same qualification and produced +98.11R gross. The extra slippage illustration reduced G1 to −4.06R setup and +1.16R executable portfolio. Costs amplify the weakness, which is visible before costs.

## 5. Prolonged drawdown

| Portfolio period | Trades | Gross R | Cost R | Net R | Gap-exit net R | Median ATR/price | Overlapping trades |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2016–2018 | 175 | +15.61 | 17.23 | -1.63 | +9.03 | 0.171% | 31 |
| 2019–2021 | 191 | +99.55 | 9.55 | +90.01 | +60.40 | 0.200% | 49 |

| Setup period | Immediate n / R | Retest n / R | Continuation n / R |
| --- | --- | --- | --- |
| 2016–2018 | 72 / +0.90 | 105 / -1.16 | 18 / -6.65 |
| 2019–2021 | 83 / +43.14 | 99 / +48.48 | 34 / +4.95 |

Realized portfolio max drawdown reproduced at **22.6482R**. The longest actual peak-to-recovery interval was March 1, 2016 to June 6, 2019 in UTC, **1,191.94 days**. The original duration function reports 1,190 whole days to the last exit below the peak. The audit calculates through the exit that makes a new high and regression-tests both a recovered and no-drawdown sequence. Marking the actual accepted trades each observed RTH minute produced **23.74R** maximum drawdown. The marked peak was March 2, 2016, the trough December 29, 2017, and recovery June 6, 2019. Marks use last trades, book the modeled full cost and carry the latest mark across a missing timestamp. Extended-hours highs/lows, within-minute risk and executable quotes are outside this drawdown estimate.

At setup level, 2016–2018 contributed −6.92R versus +96.57R in 2019–2021. Capping favorable fills leaves **−18.32R versus +36.40R**. Non-gap outcomes alone were −16.94R versus +25.48R. There were 16 and 53 overnight gap exits respectively. Both ETFs and all three paths improved later. QQQ moved from −12.86R to +45.41R and SPY from +5.95R to +51.16R. Early gross portfolio performance was +15.61R, but costs consumed 17.23R. Later costs were 9.55R on more trades. Median ATR relative to price was higher later and stop distance remained similar in ATR, so the fixed per-share fee took less R.

On eligible 15m bars, neutral 1H fell from 38.9% to 30.1% and bullish 1H rose from 34.4% to 39.3%. The 4H mix did not become uniformly more bullish. Trade expectancy improved in all three 1H states, including bearish. Portfolio median trigger extension barely changed (0.281 vs 0.283 ATR), and median inside closes stayed zero. Median area-based target room rose from 1.77R to 2.00R, while the executable target remained +1R. The simple breakdown therefore does not support blaming only state mix, trigger extension, a specific setup family or the code defect. Daily SPY/QQQ close-return correlation remained high (0.920 and 0.922). Trades overlapping the other ETF rose from 31 of 175 to 49 of 191. Two slots do not imply two independent exposures. Relative friction, opportunity quality and overnight asymmetry all contributed.

## 6. Code review and bounded conclusions

- **Structure and levels.** The S2 detector, structure event timeline and V2 engine use completed pivot-confirmation times. The confirmed high/low comparisons, zone sides, retest geometry, structural stop and downside target logic reflect across directions. The startup zigzag has a tie convention, and state waits for confirmed pivots, so a protected level may break before the trend label changes. The nearest zones can chain-merge nearby levels. Day/week references are lagged. The 1H trendline projection uses known pivots and discrete hourly steps. These are faithful to the mechanical definitions but coarser than discretionary context.
- **Breakouts and acceptance.** Family A uses the preceding zone inventory and an ATR-based crossing. It blocks opposing 1H structure only when alignment also opposes, while 4H contributes to grade/context. Retests can retain an armed trigger and cross a session boundary. Candle strength applies to the immediate pathway. A context-rejected break can occupy the recent-level dedup list. Reserved context can affect that historical memory under the approved convention. Expiry semantics for a final armed row and a next-bar close deserve an explicit rule before a separate change.
- **Confirmed terminal defect.** Family B emits a completed new-leg state when price closes beyond the original impulse. The entry loop blocks an invalidated decision bar but still evaluates a completed terminal bar. The separate corrected adapter excluded those rows. Setup trades fell from 411 to 402, profit from +89.65R to +86.28R, and executable profit from +88.38R to +85.67R. Portfolio max drawdown moved from 22.65R to 22.75R. All 402 common trades had identical decisions and exits. This affected no F1/F2 trades.
- **Execution and risk.** The gate uses completed 15m data and the next available in-session minute open. For the audited B1 and G1 entries, that open's timestamp was exactly the decision timestamp, leaving no modeled latency to receive the close and transmit an order. The price-dependent gate creates an attainability issue separate from pivot look-ahead. The natural buffered stop preserves original R. The room test excludes zones containing the fill, which can leave a practical support/resistance ambiguity. The calendar handles DST and early closes. In missing data the next observed open can occur later than scheduled.
- **Arbitration.** The inherited screen keeps one distinct opportunity per direction/time window and uses family priority for equal timestamps. Excluded analytical families can participate in this screening. The executable portfolio allows one trade per instrument and two total, using entry decision time and simulated exit time. Since all audited decisions had a same-timestamp observed entry open, a market-data entry delay did not produce a measured capacity issue here.
- **Negative findings.** Prefix comparison reproduced 12,261 completed feature bars and 374 pre-cut decisions and outcomes. It did not identify broad pivot leakage. Directional reflection and source review did not identify inverted bearish geometry. Timestamp gaps do not explain the favorable RTH prints. Stronger break-bar candles, greater room or smaller trigger extension did not consistently differentiate short winners and losers. The EMA-only explanation and stop-cap-only explanation failed the controlled comparisons.

## 7. Representative chart appendix

The PDF selects a median stressed winner and loss from each category, breaking ties by timestamp. It uses chronological 15m bars and marks known 1H and 4H state, nearby significant areas at the decision, EMA5/9/20, original boundary, retest source, trigger, stop, +1R, decision, fill and actual exit where applicable. Minute execution is plotted at its 15m index. The chart-selection CSV records exact trade IDs and timestamps.

| Page | Example | Date ET | Stress net R | Interpretation |
|---|---|---|---:|---|
| 1 | SPY bear breakdown winner | 2018-02-02 | +0.96 | Correct downside trigger despite bullish 4H. The context conflict can still win. |
| 2 | QQQ bear breakdown loss | 2018-04-24 | −1.05 | Momentum and candle acceptance passed after a long decline. Price rebounded into the broken area before +0.5R. |
| 3 | SPY bear retest winner | 2016-01-11 | +0.95 | Both higher timeframes were neutral. The retest still rejected old support and traveled to target. |
| 4 | QQQ bear retest loss | 2020-01-27 | −1.04 | Both timeframes were bullish. The permitted pullback short reached +0.52R before a full stop. |
| 5 | SPY bear continuation winner | 2020-10-30 | +0.98 | Both timeframes were bearish. The correction and renewed downside break fit the stricter premise. |
| 6 | QQQ bear continuation loss | 2020-01-30 | −1.03 | Bearish 1H against bullish 4H and 2.06 ATR risk. The signal obeyed the rules and achieved only +0.25R. |
| 7 | SPY intraday winner | 2017-08-22 | +0.90 | Met +1R same day in bearish higher-timeframe states, a counterexample to a blanket context explanation. |
| 8 | QQQ intraday loss | 2021-07-22 | −1.05 | The retest included an inside close and achieved +0.53R before failing. |
| 9 | QQQ early-period winner | 2017-11-09 | +0.92 | Late entry with mixed higher-timeframe context still reached target. |
| 10 | SPY early-period loss | 2016-12-02 | −1.10 | Bullish 1H retest passed but had an inside close and shallow follow-through. |
| 11 | QQQ overnight winner | 2021-01-07 | +1.98 | 15:30 retest opened the next session at +2.03R gross against a +1R target. |
| 12 | QQQ overnight loss | 2021-08-05 | −1.48 | Failed to reach +0.5R and opened through its initial stop. |

## 8. Prioritized corrective development plan

1. Specify the order contract before revisiting signals. Freeze resting-target eligibility, opening and extended-hours participation, latency, realized-fill tolerance, and fail or resize behavior. Obtain independent shadow fills and quotes. Keep capped targets with adverse stop gaps as the conservative comparison and measure any executable opening improvement.
2. Correct terminal-state precedence and drawdown duration in separate code. Pin regression fixtures for the last eligible bar, a new-leg close, gaps, and recovery. Explicitly specify stale arms and scheduled exits if data are missing.
3. Only then develop distinct bearish and intraday hypotheses. Separate bearish continuation from countertrend breakdowns. Include borrow and distributions. Use matched time after confirmation to assess a genuinely intraday setup. The audit provides no basis to adopt a post hoc EMA, clock or regime filter.
4. Use a forward, independently registered observation window after order semantics are fixed. Track price improvement, stop slippage, regime, overlap, marked equity and recovered drawdown duration. This audit did not activate prospective observation.

**Verification.** Seven audit tests and 26 existing development strategy tests passed. The prefix causality test passed. Frozen source and final-selection hashes were checked against the prior freeze. The package includes the reproducibility commands, source-specific notes, actual chronological and matched records, gap traces, funnel summaries, regime exposure, sampled marked equity, chart inputs and test logs.
