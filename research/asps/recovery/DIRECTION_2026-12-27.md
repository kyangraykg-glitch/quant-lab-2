# Development recommendation: Structural Recovery (SR)

**Date:** 2026-12-27. **Status:** PROPOSAL. Nothing is frozen, implemented or backtested. Needs owner authorization.

**Recommendation.** Stop developing breakouts. Develop one swing strategy that buys the **confirmed recovery inside a decline**: daily structure is still bearish, price breaks the decline's latest lower high, the stop sits under the decline's low, and the destination is the high that controls the decline.

**Confidence.** This is the best-supported open question in the records, not a demonstrated edge. I think it is more likely to fail its gates than pass them (§6).

**Scope note.** The two "proposed deliverables" and the "proposed kill criterion" are not in this session or in the repository, so I could not review their text. I assessed them only as the directive describes them.

## 1. What is already settled

| Record | Result | Consequence |
|---|---|---|
| Rule attribution | Immediate breakout +0.033R, CI spans zero; retests and Family B negative | "Least refuted", never validated |
| B1 R3 | +0.068R over 2016–2026, q05 below zero, −0.041R after drift | No directional premise |
| C1 (consolidation gate removed) | +2.59R across 9 changed trades; rejected on drawdown by 0.90R | See §2 |
| V4 | +0.063R, PF 1.13; fails both books | Better mechanics did not help |
| Transition (B1 T) | +0.455R (2016–21), +0.241R (2022–24), −0.342R (2025–26, 11 trades) | Subset chosen after the fact; closed |
| Consolidated | HTC-A +0.631R, PF 2.18, 72 trades; all six candidates remain closed | Only family with support; observation unchanged |

**Duplicate or unresolved?**
- More analysis of B1's timing, stops or immediate-breakout premise would **duplicate** this evidence.
- One question looked open: whether a break of the *controlling* high, at daily scale, continues. B1 mostly broke internal levels (107 of 153 were more than 2 ATR below the 30-session 1H high), and its 33 breaks at or above that high made −0.60R in total.

**Ledger read made to settle that question.** I re-read committed HTC and HTCX trades; no bars were loaded and no trades simulated.
- *Decision it informed:* whether to build on controlling-high continuation.
- *Why existing reports were insufficient:* they give runner profit from entry, not the move after the high broke.

| Prior high traded through | Breaks | Move after the break | Approx. drift | Excess |
|---|---|---|---|---|
| SPY/QQQ 2016–21 | 22 | +0.55 ATR | +0.62 | −0.07 |
| SPY/QQQ 2022–24 | 11 | +1.66 | +0.19 | +1.48 |
| 10 ETFs 2016–21 (includes the first row) | 91 | +0.45 | +0.34 | +0.11 (t 0.7) |
| Stocks 2016–21 (33 of 40; 7 dropped for price jumps) | 326 | +0.18 | +0.20 | **−0.03 (t −0.3)** |

On the only large sample, continuation after the break is drift. The estimate is crude: drift comes from each symbol's first and last fill, and these breaks had all passed HTC's entry rules. It is still enough not to build on this premise.

## 2. Corrected definitions

All use completed bars. A swing exists only once confirmed (2 bars each side).

| Event | Definition (bullish; mirror for bearish) |
|---|---|
| **Control** | Bullish after a daily close above the controlling high; bearish after a daily close below the protected low. It persists until the opposite protected level is closed through |
| **Protected low / high** | The swing low that launched the last controlling break up / the swing high that launched the last break down |
| **Ordinary swing break** | A close beyond any other confirmed swing. It does not change control |
| **Trend-aligned break** | Control already bullish; a close above the opposing controlling high while the protected low is intact |
| **Recovery break** | Control still bearish; a close above the decline's latest lower high, below the protected high. An internal break, not a change of control |
| **Change of control** | A daily close above the protected high of a decline |

**Interpretation rules**
- Entry timing is an empirical question. Earlier entries have no presumed advantage (D5 lost 21R).
- A stop is judged by matched outcomes across all trades, never by one trade that later reached its target.
- **Decision contribution** means a rule changes which trades are taken. **Predictive value** means the trades it keeps beat matched trades without it. Only the second justifies keeping a rule.
- Matched controls share symbol-year, control state, volatility, extension from the low and EMA20, and **readiness**: the same decline depth and age, without the trigger.

**Consolidation gate: contradiction resolved.** Removing it gave +7.0R (21 trades), +2.6R (8 new) and −7.4R (8 new) in three B1 configurations. C1's gate survived because one −1.04R trade deepened the drawdown, a test of its removal and not of its value. It never showed predictive value, and the samples cannot show harm. **Status: unproven. It stays in the B1 record and is not carried forward.** From now on a rule must earn its place; failing to prove its removal is not a reason to keep it.

## 3. Closure criteria: three independent tests

| Test | Requirement | If it fails |
|---|---|---|
| **Directional advantage** | ≥ **+0.10R** over matched controls, month-block q05 > 0 | Premise closed, whatever the other two show |
| **Profitability** | Stressed ≥ **+0.30R**, PF ≥ 1.75, win ≥ 50%, DD ≤ 15R (preferred) | Not a strategy, even with an advantage |
| **Practical execution** | About 2–3 qualified trades a week; survives 1-minute latency and gap-through stops | Not deployable as designed |

Each verdict stands alone. The immediate-breakout premise is closed on the first test. That closes *that implementation*, not market structure or price action.

## 4. The evidence for recovery

Four records, built separately, point the same way:
1. **HTC**, the only supported family, enters on this kind of break: the correction's latest lower high. It beat matched entries by +0.56R on SPY/QQQ (2016–21).
2. **P-MR3**: short pullbacks *outside* bullish daily structure beat matched days by +0.21 ATR over 3 sessions, positive in all 5 years and both instruments. The bearish subset was +0.39 ATR (71 events, descriptive).
3. **B1 by context**: bearish-structure breakouts with recovered EMAs carried its development profit (+16.2R of +14.7R; the rest lost).
4. **B1 by location**: internal breaks made +15.4R; breaks at the controlling high made −0.6R.

**The gap:** HTC *requires* bullish daily structure, so it never traded this. P-MR3 had no structural trigger, stop or destination. No record tests a confirmed daily-scale recovery inside bearish control.

These records share the same index history, and items 3 and 4 were found after the fact. They are reasons to test, not confirmation.

## 5. The strategy

| Element | Rule |
|---|---|
| **Universe** | The 40-stock list (those with a complete earnings calendar at freeze) plus SPY/QQQ, reported separately |
| **1. Condition** | Daily control is bearish |
| **2. Opportunity** | Decline of at least 1 daily ATR from the protected high; protected high at least 1R above entry |
| **3. Trigger** | A completed 30-minute bar closes above the decline's latest confirmed lower high. First trigger per decline only |
| **Entry** | Next 30-minute open; skipped if already beyond the stop or target |
| **Risk** | Stop 0.1 ATR under the decline's low; planned risk 0.4–2.5 ATR; never widened |
| **Profit** | Half at the protected high. The rest runs only as far as control has changed: trail under confirmed 4-hour higher lows, exit at the measured move |
| **Time** | Out after 15 sessions without reaching the protected high; 30 maximum |
| **Events** | Flat before a scheduled earnings report. This is risk control: gap-through stops cost HTCX about 31R beyond plan, more than its net profit |
| **Bearish side** | Exact mirror (failed rally inside bullish control), stocks only, with its own verdict. SPY/QQQ shorts stay closed |

Numbers are HTC's existing ones, so nothing is newly tuned.

**Where the other concepts fit**
- **Trendlines:** the lower-high break is the reproducible form of a broken correction trendline.
- **EMAs:** a watch-list alert and a matching variable. Their only confirmed value is timing.
- **Significant areas:** the protected high is the destination. Other levels are recorded, not treated as barriers (HCR: crossed 71% of the time against 66% for placebo levels).
- **Continuation:** traded only through the runner, after control changes.
- **Intraday:** decisions are made on 30-minute bars but trades are held for sessions. A smaller-scale version with the same definitions follows only if this scale passes.

**Keep, reject, redesign**

| Keep | Stay rejected | Redesign |
|---|---|---|
| Corrected execution, matched controls, setup and portfolio books, HTC-A's trigger, structural stop and runner, HTC-A/B observation | Immediate breakouts, retests, Family B, area-touch entries, EMA gate stacks, the consolidation gate, breakeven stops, SPY/QQQ shorts | Control states (daily, closes only), context (recovery instead of trend continuation), destination (protected high), earnings handling |

**How it differs from earlier failures**

| Failure | Difference |
|---|---|
| B1/V4: bought strength at 15-minute levels, costs 5–10% of risk | Buys recovery at daily scale; HTC's costs at this scale were about 2% of gross |
| HTCX: same trigger in uptrends, held through earnings | Opposite context; flat before earnings |
| HCR/DSC: no room to target | Destination is the top of the whole decline, though room must still be counted |
| SSS: traded 15m–4H structural breaks, −0.129R | Daily control; enters before control changes and uses the change only for management |
| P-MR3: no trigger, depended on the closing price | Structural trigger and stop, intraday-executable entry |

## 6. Can it meet the objectives?

**Why it is credible.** P-MR3's advantage in bearish structure was +0.2 to +0.4 ATR. With risk near 1 ATR, that is roughly +0.2 to +0.4R, above the +0.10R threshold and around the +0.30R objective. HTC's similar payoff shape gave a 50% win rate and PF 2.18.

**Why it may fail**
- HTC's trigger added only +0.06R over random entries on these stocks.
- P-MR3's gain was mostly overnight, and next-open entries were positive only 51.5% of the time. Waiting for confirmation may give the advantage away.
- B1 trades with bearish structure *and* bearish EMAs lost 12.2R (63 trades).
- 2016–2021 was mostly rising; bearish control will cluster in a few sell-offs. The 40 stocks behave like about 5 independent bets.
- Frequency is unknown until counted.

## 7. If authorized

1. Write and freeze the specification with an independent pre-run audit.
2. Count opportunities without outcomes. Under 150 long setups in 2016–2021 stocks: stop, without loosening.
3. One development run on 2016–2021, judged by §3. No variants.
4. Only if it passes: one confirmation on the untouched 2022–2024 stock data, then prospective observation.

One premise, one run. If the directional test fails, Structural Recovery closes.

**Unchanged:** HTC-A/B observation from 2027-01-04. The full 40-stock ERC run is on hold; the nightly job only collects earnings dates.

**Files:** `post_break_ledger_read.py`, `evidence/post_break_ledger_read.txt`.
