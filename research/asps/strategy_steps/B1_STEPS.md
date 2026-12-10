# B1, step by step (as frozen)

B1 is **V3_D plus three price-action changes**, applied cumulatively as A1 → A2 → B1:
- the trigger candle must close in its upper half;
- the original break candle must be strong;
- the natural risk must exceed 1 ATR.

Everything else is V3_D: see `V3_D_STEPS.md`, which you need for the full rule set.

Sources:
- `source/strategy/master_engine.py` and `source/reconcile.py` (flags A1, A2, B1);
- `master_work/` (original run);
- `execution_foundation/execution_contract.md` (corrected execution).

Steps that differ from V3_D are marked **[B1-set]**.

| Item | Detail |
|---|---|
| Instruments | SPY and QQQ, long only |
| Families | A (breakout) and B (trend continuation) |
| Development data | 2016–2021 |

---

## Part 1: find the setup (as V3_D)

- **Family A: breakout.**
  - A 15m close above a significant zone's top, or the 1H trendline, by ≥ 0.15 ATR15, after a close below it.
  - Not when the 1H structure and EMAs are both bearish.
  - T and I:
    - immediate: T = break-bar high, I = level − 0.25 ATR15;
    - retest: a later bar within 0.25 ATR15 of the level that closes above it. T = that bar's high, I = the lower of its low and the level.
  - Invalidated by a close 0.15 ATR15 back below the level; expires after 16 bars.
- **Family B: continuation.**
  - Context: 1H bullish, and 1H EMAs not bearish.
  - Leg high: a confirmed 15m fractal high that is the highest high of the last 26 bars.
  - Correction: ≥ 0.75 ATR15 deep, with bullish alignment lost or "weakening" seen, and its low within 0.35 ATR15 of an area.
  - T = the highest high since the correction low; I = the correction low.
  - Ends on a close above the leg high, a break of the 1H swing low, the 1H structure stopping being bullish, a depth over 6 ATR15, or 30 bars.

## Part 2: entry trigger

**Step 1.** Take the first 15m close above T with EMA5 > EMA9 and the close ≤ T + 0.5 ATR15. Otherwise keep watching.

**Step 2.** Displacement: close − EMA20 ≥ 0.5 ATR15, and the 15m EMA state is not "consolidation". Otherwise keep watching.

**Step 3 [B1-set, A1].** Family A **immediate** entries only: the **trigger candle must close in the upper half of its range**. Otherwise keep watching.

**Step 4 [B1-set, A2].** Family A **immediate** entries only: the **original break candle** must have a **body ≥ 0.3 of its range** and must **close in the upper half**. Otherwise immediate entry is not allowed; keep watching for a retest entry. Retest entries and family B are unaffected by steps 3–4.

**Step 5.** Time window: the trigger close must be between 09:45 and 15:30 ET, not on the session's last bar.

## Part 3: qualify the trade

**Step 6.** Fill at the open of the minute starting at the trigger close (historical model).

**Step 7.** Stop = I − 0.05 ATR15; risk = fill − stop.

**Step 8.** Reject if risk < max(0.4 ATR15, $0.20). Never widen the stop.

**Step 9.** Reject if risk > 2.5 ATR15.

**Step 10.** Reject if a significant zone's lower edge is within 1R above the fill.

**Step 11 [B1-set, B1].** Reject if the **natural risk ≤ 1 ATR15**, where natural risk = fill − (I − 0.05 ATR15). This makes step 8 redundant in practice.

**Step 12.** One trade per opportunity. A new attempt after a rejection needs T or I to move by more than 0.1 ATR15.

## Part 4: manage and exit (as V3_D)

Exit the whole position at the first of:

1. **+1R**, a limit order.
2. **The stop.**
3. **Opposing alignment:** a 15m close with EMA20 above EMA5 and EMA9. Exit at the next minute's open.
4. **Time exit:** 15:55 ET on the third session, counting the entry session.

Gaps fill at the open. If the stop and the target are touched in the same minute, assume the stop.

## Part 5: costs and portfolio

**Costs.** $0.01 per share per side; results at 2× ($0.04 round trip).

**Duplicates.** Same instrument and direction within 15 minutes count once; B before A.

**Portfolio.** One position per instrument and two in total.

## Results (2016–2021, historical execution, 2× cost)

| | Trades | Win rate | Expectancy | PF | Max DD | Net |
|---|---|---|---|---|---|---|
| Setup book | 411 | 56.4% | **+0.218R** | 1.45 | 24.7R | +89.7R |
| Portfolio | 366 | — | +0.241R | — | 22.6R | **+88.4R** |

- **By year (setup book):** 2016 −0.143, 2017 −0.053, 2018 +0.088, 2019 +0.555, 2020 +0.491, 2021 +0.319R.
- **By instrument (setup book):** SPY +0.260, QQQ +0.170R.

The step-by-step path from V3_D (setup book, 2× cost):

| Configuration | Trades | Expectancy |
|---|---|---|
| V3_D | 564 | +0.153R |
| + A1 | 524 | +0.168R |
| + A2 | 501 | +0.182R |
| + B1 | 411 | +0.218R |

## The same rules under the corrected (conservative) execution contract

`execution_foundation/` keeps B1's signal, stop and exit rules but changes the execution:

| Element | Corrected rule |
|---|---|
| Entry limit | Locked at the decision close + $0.02; planned R measured from that limit |
| Latency | One minute; a single IOC-like attempt at the arrival minute's open + $0.02 |
| Cancellation | Cancel if above the limit |
| Target | Limit + 1R, filled only after a $0.01 trade-through, never in the entry minute |
| Stop | Exits at the stop − $0.02; adverse gaps at the open − $0.02 |
| Opposing-alignment exit | One minute of latency, open − $0.02 |
| Extra costs | $0.02 base and $0.04 stressed per share round trip, on top of the modelled slippage |

**Result:** 201 portfolio trades at **−21.29R stressed**. There were 405 submissions and 204 cancellations (820 rejected before submission).

**Profitability under realistic execution has not been demonstrated.** The historical +88.4R depended on next-open fills without latency or slippage.

**Further caveats.**
- The rules were selected on 2016–2021, so these results are development evidence.
- The original master run noted that simulated exits could fall on reserved sessions.
