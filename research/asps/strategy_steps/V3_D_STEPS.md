# V3_D, step by step (as frozen)

V3_D is **frozen V2_6 plus three changes**:
- a displacement filter;
- a structural stop that is never widened;
- a deterioration exit on opposing EMA alignment only.

Sources:
- `source/strategy/rules_v2.yaml` and `source/docs/strategy_v2_playbook.md` (V2_6);
- `source/strategy/rules_v3.yaml` and `source/strategy/engine_v3.py` (the changes).

Steps changed by V3 are marked **[V3]**.

| Item | Detail |
|---|---|
| Instruments | SPY and QQQ, regular session, **long only** |
| Families | A (breakout) and B (trend continuation) |
| Development data | 2016–2021 |
| Charts | 4H and 1H for context; 15m for setup and entry; 1-minute bars for fills |

---

## Part 0: tools on the chart

**EMAs 5/9/20 on 15m and 1H.**

| State | Definition |
|---|---|
| Bullish momentum | EMA5 > EMA9 |
| Bullish loose alignment | EMA5 above both EMA9 and EMA20 |
| Bearish loose alignment | EMA20 above both EMA5 and EMA9 |

**1H structure.**
- Swings come from an ATR zigzag: a swing is confirmed once price reverses 2 × ATR(1H) from it.
- Bullish structure means the last two swings made a higher high and a higher low.
- 4H structure is built the same way.

**Price areas, rebuilt at every 15m close.**

| Source | Points |
|---|---|
| 1H swings of the last 30 sessions | 1 |
| 4H swings of the last 60 sessions | 2 |
| Prior-day high and low | 1 |
| Prior-week high and low | 2 |

- Levels within 0.25 ATR15 of each other merge into one zone; add up their points.
- A zone with **≥ 2 points is significant**.
- Keep the 6 nearest zones above and the 6 nearest below price.

**1H trendline.** A line through the last two confirmed 1H swing highs, when the second is lower.

**15m internal swings.** 2-bar fractals, confirmed 2 bars after the extreme.

## Part 1: find the setup

### Family A: structural breakout

**A1. Identify.** A 15m bar closes **above the top of a significant zone** (as known at the previous close), or above the 1H trendline, by **at least 0.15 ATR15**, and the previous close was below that level.
- **Skip** if the 1H structure and the 1H EMA alignment are both bearish.
- **Skip** if the same level was broken in the last 26 bars (same opportunity).

**A2. Set the trigger level T and invalidation I.**
- **Immediate:** T = the break bar's high; I = the broken level − 0.25 ATR15.
- **Retest:** a later bar dips to within 0.25 ATR15 of the level and closes above it. Then T = that bar's high, and I = the lower of its low and the level.

**A3. Life of the opportunity.** It is invalidated by a 15m close back below the level by 0.15 ATR15, and expires after 16 bars.

### Family B: trend continuation

**B1. Context.** The 1H structure is bullish and the 1H EMAs are not in bearish alignment.

**B2. Leg high.** A confirmed 15m fractal high that is the highest high of the last 26 bars.

**B3. Correction.** The correction low is the lowest low since the leg high. All three must hold:
- the correction is at least **0.75 ATR15** deep;
- after the leg high, bullish alignment was lost, or the 15m EMA classifier read "weakening";
- the correction low is within **0.35 ATR15 of a price area** that lies at least 0.5 ATR15 below the leg high.

**B4. Set T and I.** T = the highest high since the correction low; I = the correction low.

**B5. Life of the opportunity.**
- **Completed:** a close above the leg high.
- **Invalidated:** the correction breaks the last 1H swing low, the 1H structure stops being bullish, or the correction is deeper than 6 ATR15.
- **Expires:** 30 bars after the leg high.

## Part 2: entry trigger (both families)

**Step 1: Trigger.** Take the first 15m close above T where all of these hold:
- EMA5 > EMA9 (momentum);
- the close is no more than **0.5 ATR15 above T**.

If momentum is missing or the close is too far above T, the opportunity is not dead: keep watching.

**Step 2 [V3]: Displacement.** At the trigger close, also require:
- **close − EMA20(15m) ≥ 0.5 ATR15**;
- the 15m EMA classifier is **not "consolidation"**.

If either fails, it is "incomplete": keep watching, and a later close inside the window may still trigger.

**Step 3: Time window.** The trigger close must be between **09:45 and 15:30 ET** and not on the session's last bar.

## Part 3: qualify the trade

**Step 4: Fill.** Buy at the open of the minute that starts at the trigger bar's close. This historical model has no latency and no extra slippage; the cost is charged separately.

**Step 5: Stop.** Stop = I − 0.05 ATR15. Risk = fill − stop.

**Step 6 [V3]: Structural stop, never widened.** If risk < max(0.4 ATR15, $0.20), **reject**. (V2 widened such stops instead.)

**Step 7: Stop cap.** Reject if risk > 2.5 ATR15.

**Step 8: Blocking area.** Reject if a significant zone's lower edge sits less than 1R above the fill. Zones that contain the fill are ignored.

**Step 9: Structural target.** The lower edge of the nearest zone at least 1R away, capped at 3R; with no zone ahead, 2R. Because this is always ≥ 1R, the +1R exit below always comes first.

**Step 10: One trade per opportunity.** After a rejected attempt, a new attempt needs T or I to move by more than 0.1 ATR15.

## Part 4: manage and exit (M_B)

Exit the **whole position** at the first of:

1. **+1R**, a limit order at fill + 1R.
2. **The stop.**
3. **[V3] Opposing alignment:** a 15m close with **bearish loose alignment** (EMA20 above EMA5 and EMA9). Exit at the open of the next minute. V2's other trigger, momentum lost plus a close below a post-entry fractal low, is removed.
4. **Time exit:** 15:55 ET (5 minutes before an early close) on the **third session**, counting the entry session.

**Fill rules.**
- Gaps through the stop or +1R fill at the open.
- If the stop and +1R are both touched in the same minute, assume the stop.

## Part 5: costs and portfolio

**Costs.** $0.01 per share per side ($0.02 round trip). Results are reported at **2× cost** ($0.04 round trip).

**Duplicates.** Signals on the same instrument and direction within 15 minutes count once; B takes priority over A.

**Portfolio.** One position per instrument and two in total.

## Results (2016–2021, historical execution, 2× cost)

| | Trades | Win rate | Expectancy | PF | Max DD | Net |
|---|---|---|---|---|---|---|
| Setup book | 564 | 55.3% | **+0.153R** | 1.31 | 30.5R | +86.5R |
| Portfolio | 491 | — | +0.152R | — | 30.7R | **+74.5R** |

- **By year (setup book):** 2016 −0.077, 2017 −0.100, 2018 +0.081, 2019 +0.381, 2020 +0.440, 2021 +0.126R.
- **By instrument (setup book):** SPY +0.194, QQQ +0.107R.

**Caveats.**
- Fills are at the next open with no latency or slippage beyond the cost. Under the later conservative execution contract (see `B1_STEPS.md`), this rule family turned negative.
- The rules were selected on 2016–2021, so these results are development evidence, not out-of-sample.
