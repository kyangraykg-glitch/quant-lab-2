# Structural Recovery (SR): specification

**Date:** 2026-12-27. **Authority:** owner authorization and safeguards of 2026-12-27. **Status:** FROZEN by `sr_freeze.sha256` before any count or outcome. Numbers live in `sr_contract.json`.

**Role.** SR is one opportunity pathway of the broader adaptive strategy. Its result is not a verdict on other market-structure methods. HTC-A and HTC-B are unchanged.

## 1. Data
- **Primary:** the 40-stock universe, 2016–2021, raw 30-minute bars, signals from 2016-02-01. These stocks were viewed for HTCX and ERC, never for this event.
- **Reported separately:** SPY and QQQ, 2016–2021 (long only), without dividends (that record is not in this container). The bars were re-downloaded: the files differ from the original checksums, but all 44 committed HTC fills reproduce.
- **Not read:** any 2022–2024 stock data (confirmation reserve), any 2025+ data, sealed instruments.
- Reserved replay sessions cannot produce a signal. No signal within 60 sessions after a split or similar discontinuity, and structure restarts there.

## 2. Market reading (bullish recovery; the bearish side is the price mirror)

**Daily control** uses completed daily bars; swings are 2/2 fractals, known two sessions later; only closes change control.
- **Start:** neutral, with no signals, until the first close beyond the latest confirmed swing low (bearish) or high (bullish). Structure restarts this way after a discontinuity.
- **Protected low (bullish control):** the lowest low between the high that was broken and the close that broke it. It moves up on each trend-aligned break, the mirror of PH.
- **Protected high (PH):** the highest high between the low that was holding and the close that broke it. It is the top of the decline.
- **Bearish control** starts with a daily close below the protected low. It continues until a daily close above PH.
- **Trend-aligned break:** in bearish control, a close below the lowest confirmed swing low made since the last break. PH then moves down to the highest high since that swing low.
- **Change of control:** a daily close above PH. This is the structural transition.
- Any other swing break is ordinary and changes nothing.

**Inside a decline**, on completed 30-minute bars:
- **L:** the lowest low since PH.
- **Structural lower high (K):** the latest confirmed 30-minute swing high between PH and L from which price fell at least 0.5 daily ATR to make the new low L. It is the high sellers defended to extend the decline. K is strictly after PH's bar, strictly before L's bar, and confirmed by the time it is broken. A straight fall with no such high gives no setup; these are counted.
- **Ordinary lower high:** any other swing high below PH, before or after L. Breaking one is a **bounce**. Closing above K is a **recovery**. Closing above PH is a **transition**.

**Significant areas:** daily swing highs and lows of the last 120 sessions, merged within 0.25 ATR. An area is significant if it holds at least two swings, or is the level whose break confirmed the current leg down, or PH. Areas use swings confirmed by the prior session; the price used is the area's near edge.

**Recorded, never required** (each has a distinct reading role; none has earned filter status):

| Tag | Reading |
|---|---|
| `at_area` | L formed within 0.5 ATR of a significant area that existed before it |
| `higher_low` | A confirmed 30-minute higher low formed after L |
| `leg_shrink` | The last selling leg (K to L) was smaller than the one before: control is weakening |
| `ema_up`, `ema_d20` | 30-minute EMA 5 > 9 > 20; distance from the daily EMA20 |
| `tl_lead` | 30-minute bars by which the PH–K trendline broke before K did |
| `obstacle` | A significant area lies between entry and 1R |
| `ext_atr` | Trigger close above K, in ATR |
| `attempt` | Earlier recovery attempts in the same decline |

## 3. Trade rules

| Element | Rule |
|---|---|
| **Condition** | Bearish daily control as of the last completed session |
| **Opportunity** | A structural lower high exists; L made within the last 20 sessions |
| **Trigger** | The first completed 30-minute close above K after L. It comes after L's bar. One trigger per low, used up even if a later check rejects it; a new low resets it |
| **Entry** | Next 30-minute open + $0.02. Cancelled if that open is at or below the stop, at or above PH, or on a discontinuity session |
| **Stop** | L − 0.10 ATR. Never widened |
| **First target (T1)** | The nearest significant area, up to and including PH, at least 1R above the fill. If none offers 1R: no trade. Half is sold there |
| **Runner: initial protection** | The structural stop stays, or the latest confirmed 4-hour higher low − 0.10 ATR if one has formed since entry. With half banked at 1R or more, a full stop-out ends near zero before costs. No automatic breakeven stop |
| **Runner: later stops** | Raised only to confirmed 4-hour higher lows: a swing low after entry, followed by a 4-hour close above the prior high (`htc.higher_low_events`) |
| **Runner: exit** | That stop, or PH + (PH − L) |
| **Time** | Out at the close of entry session + 15 if T1 was not reached; entry session + 30 at the latest |

**Deterioration versus invalidation.** Loss of EMA alignment, or a close back below K, is deterioration: recorded, no action. Only the structural stop invalidates the trade.

**No rule for:** maximum risk in ATR, maximum extension, EMA state, area confluence, or a minimum number of confirmations. The 1R reward test limits late entries because the stop is structural. It does not catch every extended entry in a deep decline; `ext_atr` reports those.

**Earnings.** No earnings exit. The HTCX loss figure counted adverse gaps only, not favourable ones, and calendars exist for 27 of 40 stocks. A pre-registered sensitivity on those 27 closes positions before each report.

**Bearish side.** The exact mirror on stocks only, with its own verdict. It cannot rescue or damage the bullish verdict. Borrow cost is not modelled and must be if it passes.

## 4. Execution and books
- The frozen `htc.simulate` engine executes every trade and control through its explicit-level path (risk, T1, T2), so its own HTC filters and targets do not apply. The bearish side runs on negated prices, with dividends paid: stop first in ambiguous bars, gaps fill at the open, limits need a 1-cent trade-through.
- Stressed cost: $0.04 a share plus slippage on entry and stops, plus 0.10% of price per round trip on stocks.
- **Setup book:** every setup. **Portfolio book:** one position per stock, 3R total open risk. Same-minute ties are broken at random; every portfolio figure is the median of 200 orderings.
- A one-bar-late entry (30 minutes) is reported as the latency stress.

## 5. Matched controls
All use the trade's own geometry (risk in ATR, T1 and T2 in R), management and costs. Each trade is compared with the mean of its controls. L, K, PH and "not yet broken" are computed as of the control bar, never with later knowledge. Controls obey the same reserved, warm-up and discontinuity exclusions and pay costs on their own price.

| Control | Question it answers | Selection |
|---|---|---|
| **Readiness (primary)** | Does the *recovery break* add anything beyond ordinary mean reversion after a similar decline and bounce? | Stock bars in the same year, bearish control, K not yet broken for this low. Up to 20 nearest, each feature within one standard deviation of the trades' own spread: bounce from L, decline depth, sessions since L, volatility, distance from daily EMA20. One per decline low; not the same stock within 5 sessions |
| **Bounce** | Is K more meaningful than an ordinary lower high? | The same matching, among first closes above an ordinary lower high while K is unbroken |
| **Drift** | Is it only market drift? | 20 random bars, same stock, year and time of day, any state |

**Overnight exposure:** each excess is split into overnight and intraday parts, with nights held for trades and controls.

**Also reported:** unmatched trades, control reuse, balance of the last leg and time of day, quarter-block bounds, and excess by year, because declines cluster in a few market sell-offs.

## 6. Decision
**Feasibility:** at least 150 executable long stock setups, else stop without loosening. Weekly frequency, clusters and portfolio frequency are reported, not gated.

**Three separate findings**
1. **Directional** (setup book): excess over the readiness control of at least +0.10R, and excess over drift above zero. **Statistical support** is separate: month-block 5% bound above zero.
2. **Profitability** (portfolio book): stressed expectancy ≥ +0.30R, PF ≥ 1.75, win ≥ 50%. **Consistency:** ≥ 5 of 6 years and ≥ 60% of stocks (with at least 5 trades) positive. Drawdown ≤ 15R is preferred, reported and not blocking.
3. **Practical:** ≥ 2 portfolio trades a week; positive expectancy with the late entry.

| Class | Condition | Consequence |
|---|---|---|
| **ACCEPTED FOR VALIDATION** | Directional, supported, profitable, consistent, late entry positive, ≥ 2 trades a week | Recommend one 2022–2024 confirmation |
| **PROFITABLE, LOW FREQUENCY** | The same, except trades a week | The same, as one pathway among several |
| **PROMISING** | Directional, portfolio expectancy > 0, and neither class above. Labelled *unproven* without statistical support | Owner decides on one evidence-based improvement. Any re-run on 2016–2021 is in-sample and proves nothing alone |
| **UNSUCCESSFUL** | Not directional, or portfolio expectancy ≤ 0 | This specification closes |

- Tags and subgroups are descriptive. None found after the run can change the class.
- If readiness fails but drift passes, the reading is "buying declines worked, the trigger did not", not a verdict on recovery trading.
- **Change from the direction paper:** it required statistical support for directional success. The owner's later safeguards ask not to reject a promising foundation automatically, so support now separates *promising* from *unproven*.

**What the targets imply (stated before results).**
- With a first target of at least 1R and a structural stop, a market without tilt reaches T1 at most half the time. A 50% win rate therefore needs a real edge, and the preferred 65–75% is not realistic for this payoff.
- At a 50% win rate, PF 1.75 needs about +0.39R, so it binds before +0.30R.
- The targets stay. A win-rate miss will not be repaired with nearer targets or breakeven stops.

## 7. Evidence position
- **Supporting:** HTC's lower-high trigger on SPY/QQQ; P-MR3's pullbacks outside uptrends; B1's better results on internal, bearish-structure breaks.
- **Contradictory:** the HTC trigger added only +0.06R on these stocks; P-MR3's gain was mostly overnight; bearish-structure, bearish-EMA B1 trades lost 12.2R; structural-break system SSS lost.
- **Most consequential uncertainty:** whether the recovery break adds anything to ordinary mean reversion. The readiness control answers this inside the one authorized run, so no separate diagnostic is made.

## 8. Independent pre-implementation audit
The auditor read this specification before the code existed and used no market data. It raised 8 must-fix and 10 should-fix points; all are resolved above or in the code.
- **Restrictions removed:** the 1-ATR minimum decline (redundant once T1 is capped at PH), HTC's hidden 0.4–2.5 ATR risk limits, and drawdown as a hard gate.
- **Restriction kept:** the 20-session age limit on the low; how often it binds is reported.
- **Code audit before the freeze:** found two crashes, both fixed; no look-ahead or control bias. An end-to-end synthetic test was added.
- **Counting:** the portfolio-frequency count uses trade exit times, but prints and stores no result.
- **Calibration:** on random synthetic data the readiness excess was +0.03R and +0.07R, so an unsupported +0.10R can be chance.
- **Warm-up:** 25 sessions, which overrides the 2016-02-01 start by a few days.
