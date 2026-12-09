# Bounded adaptive development results

**Decision: no candidate promoted.** The corrected execution foundation remains the conservative development benchmark (−21.29R, 201 portfolio trades). Frozen B1 remains the historical benchmark. Neither has independent prospective validation under the corrected execution model. The integrated candidate improved on the negative development benchmark and still lost after stressed costs.

## Frozen evaluation

One fixed test per long entry pathway, one integrated replay, then one paired partial policy and one separate close overlay. Six of six configurations ran. The SHA-256 manifest covers the predeclared rules and implementation. Only supplied 2016–2021 SPY/QQQ development minutes were read. Existing reserved sessions were excluded from order eligibility. No restricted sample, live data, threshold sweep or follow-on cycle was used.

| Stressed result | Trades | Net R | R per trade | Profit factor | Decision |
|---|---:|---:|---:|---:|---|
| Immediate, setup book | 17 | −2.84 | −0.1672 | 0.714 | Failed |
| Retest, setup book | 73 | +4.98 | +0.0682 | 1.138 | Failed |
| Continuation, setup book | 23 | −7.48 | −0.3254 | 0.514 | Failed |
| Integrated full exit, executable | 102 | −4.24 | −0.0416 | 0.923 | No promotion |
| 50% partial, matched entries | 102 | +2.87 | +0.0282 | 1.052 | Management diagnostic |
| Partial plus close overlay, matched entries | 102 | +1.49 | +0.0146 | 1.028 | Management diagnostic |

Standalone gates were at least 40 trades, at least 10 per ETF, positive expectancy on each ETF and pooled, PF ≥1.10 and at least four positive years. Retest cleared frequency and pooled economics. SPY made +6.45R while QQQ lost −1.47R, with three positive years. Its week-block expectancy interval was [−0.2452R, +0.3621R]. Immediate and continuation failed sample and profitability gates. Apparent strengths in small context cells are descriptive only.

For final promotion, freeze required qualifying pathways, at least 100 trades and 25 per ETF, positive stressed net expectancy on both instruments and pooled, PF ≥1.20, four positive years, a positive lower 95% week-block expectancy bound, realized drawdown ≤37.82R and marked drawdown ≤39.48R. Since no pathway cleared its own screen, the single union run was predeclared as diagnostic and ineligible for promotion. Its realized and marked drawdowns of 19.12R and 20.06R passed the ceilings, but the portfolio was negative on both ETFs and profitable in only two years. The expectancy interval was [−0.2797R, +0.1910R].

## Exact rules tested and retained

There are **no newly retained strategy rules**. The exact tested decisions were:

- **Immediate:** Use the existing A origin and immediate candle checks. Require a completed qualifying trigger with decision-time 1H bullish and 4H anything except bearish.
- **Retest:** Keep the original A opportunity ID. The immediately preceding arm candle must actually touch within the inherited 0.25 ATR tolerance and close above the original boundary, and its high must equal the active trigger. Require the completed inherited trigger. Block only when 1H and 4H are both bearish at decision.
- **Continuation:** Use the inherited B confirmed impulse, correction, area interaction and new-leg expiry. Require the completed trigger and bullish 1H at decision. A new continuation uses its own confirmed impulse ID. It does not reuse an executed breakout ID.
- **Execution:** Reused the frozen corrected contract, including inherited trigger momentum/displacement, risk band, significant target room, one-minute arrival, fixed bracket, cap and adverse gaps. Initial market eligibility remained 09:45–15:30 ET. This bounded test changed pathway recognition and context, while holding the prior order controls constant. Later session expansion and short fill modeling were outside this run.
- **Arbitration:** One fill per inherited detector identity. For competing simultaneous entries use continuation, retest, immediate, symbol, and then opportunity ID. The setup book has no added timing suppression across distinct opportunities. The executable portfolio retains the frozen duplicate reservation window, one slot per instrument and two total.
- **Observation only:** The inherited zone-rejection arm and a completed close through its trigger are required. A reversal additionally requires a close through the protected 1H level that existed at birth, followed by a confirmed directional 1H state. Countertrend correction requires the original opposing 1H state and intact protected structure. Mixed cases remain transitional or unclassified. The ledger contains 216 distinct countertrend correction IDs and one reversal ID, plus bearish immediate, retest and continuation observations. Multiple rows can record progression for a single ID. None could submit an order.

## Matched management findings

The 50% test reduced size at planned +1R and used the nearest decision-known significant zone edge strictly beyond +1R for the other half. It left the original stop in place and kept the inherited opposing EMA exit and hard horizon. Where no runner target existed, both arms used the full-exit control. The matched set had 69 runner-eligible entries and 35 actual partials. Stressed net improved by approximately +7.11R, while win rate fell from 50.0% to 46.1%. Its expectancy interval was [−0.2385R, +0.2997R]. The original entry portfolio failed validation and the management effect is exploratory.

The separate close overlay used the same partial policy and reviewed the most recent completed EMA5/EMA9 snapshot and previous minute close one minute before the scheduled flat open. It flattened an eligible position at that open when EMA5 was no longer above EMA9 or the active target was no longer ahead. Protected stops and the three-session ceiling remained in effect. Positions without an eligible runner used the original exit. Twelve exits were labeled overnight flatten, and this overlay reduced stressed net by approximately 1.38R versus partial-only. Both management runs held the 102 entry decisions constant, so these totals do not establish capacity-aware portfolio results for changed holding intervals. Realized drawdown in the diagnostic books books partial cash flows separately. +1R is an underlying planned-risk measurement. An options premium return was not modeled.

## Verification and evidence

The corrected-execution control reproduced all 201 saved portfolio rows on identity, decision, fill, exit, risk and R. Frozen source hashes matched and the original tracked repository remained unchanged. Sixteen tests passed, covering the earlier execution contract and fresh retest recognition, partial stop priority, capped runner fills, fallback and causal close review. The SPY truncation test reproduced 105 order states and 16 entries/exits, including management outcomes, through the fixed earlier cutoff. Runtime checks enforced unique integrated opportunities, exact arrival minute, reserved-session exclusion and same-instrument non-overlap.

The chart appendix shows the earliest filled setup per pathway, using actual completed 15m candles and checking the plotted final close against the recognition ledger. This checks trigger and state alignment on three deterministic examples. It is not a statistically representative manual-label validation. No new cycle was started.
