# Strategy V2 playbook (frozen V2_6, long only)

This is the manual version of `strategy/rules_v2.yaml`. The engine and this text describe the same decisions; `tests/test_strategy_v2.py` checks each rule below against the engine's entries. Results: `docs/strategy_v2_results.md`. **Research only: no live trading.**

**Instruments:** SPY and QQQ, regular session.

**Charts:**

| Chart | Use |
|---|---|
| 4h and 1h | context |
| 15m | setup and entry |
| 5m | view only (the frozen version enters on 15m closes) |
| 1m | fills |

## 0. Tools on the chart

- **EMA 5, 9 and 20** on 15m and 1h.
  - Bullish loose alignment: EMA5 above EMA9 and EMA20.
  - Bearish loose alignment: EMA20 above EMA5 and EMA9.
  - Bullish momentum: EMA5 above EMA9.
- **1h structure:**
  - Swings come from the ATR zigzag: a swing is confirmed once price reverses 2 ATR(1h) from it.
  - Bullish structure means the last two swings made a higher high and a higher low.
  - Mark the last confirmed 1h swing high and swing low.
- **Price areas** (redraw at every 15m close):

  | Source | Points |
  |---|---|
  | 1h swing highs and lows of the last 30 sessions | 1 |
  | 4h swing highs and lows of the last 60 sessions | 2 |
  | Prior-day high and low | 1 |
  | Prior-week high and low | 2 |

  - Levels within 0.25 ATR15 of each other form one zone; add up their points.
  - A zone with **2 or more points is significant**.
  - Use the 6 nearest zones above and the 6 nearest below price.
- **1h trendline:** a line through the last two confirmed 1h swing highs, when the second is lower.
- **15m internal swings:** 2-bar fractals, known 2 bars after the extreme.

## 1. Setup A: structural breakout (long)

1. **Identify.** A 15m bar closes above the top of a significant zone by at least 0.15 ATR15, and the previous close was below that level. A close through the 1h trendline counts the same way.
   - **Skip** if the 1h structure is bearish and the 1h EMAs are in bearish alignment.
   - **Skip** if the same level was broken in the last 26 bars (same opportunity).
2. **Trigger level (T) and invalidation (I):**
   - **Immediate:** T is the break bar's high, and I is the broken level minus 0.25 ATR15.
   - **Retest:** a later bar dips to within 0.25 ATR15 of the level and closes above it. T becomes that bar's high, and I becomes the lower of its low and the level.
3. **Entry.** The first 15m close above T, while EMA5 is above EMA9 and the close is no more than 0.5 ATR15 above T. Buy at the next minute's open.
   - If the close is above T but momentum is missing or the close is extended, it is not invalid: keep watching.
4. **Invalidated** by a 15m close below the level by 0.15 ATR15. **Expires** after 16 bars.

## 2. Setup B: trend continuation (long)

1. **Context.** 1h structure is bullish and the 1h EMAs are not in bearish alignment.
2. **Leg high.** A confirmed 15m fractal high that is the highest high of the last 26 bars.
3. **Correction.** Measure from the leg high to the lowest low since it; that low is the correction low. All three must hold:
   - the correction is at least 0.75 ATR15 deep;
   - the 15m bullish alignment was lost, or the 15m EMA state read "weakening", at some point after the leg high;
   - the correction low is within 0.35 ATR15 of a price area at least 0.5 ATR15 below the leg high.
4. **Trigger level (T) and invalidation (I).** T is the highest high since the correction low, and I is the correction low.
5. **Entry.** The same rule as Setup A.
6. **Ends when:**
   - **Completed:** a close above the leg high.
   - **Invalidated:**
     - the correction breaks the last 1h swing low;
     - the 1h structure stops being bullish;
     - the correction goes deeper than 6 ATR15.
   - **Expires:** 30 bars after the leg high.

## 3. Qualification (both setups)

| Rule | Detail |
|---|---|
| Decision time | 15m closes from 09:45 to 15:30 ET, never the session's last bar |
| Stop | I minus 0.05 ATR15 |
| Minimum risk | If the risk is smaller than 0.4 ATR15 or $0.20 (whichever is larger), widen the stop to it |
| Stop cap | Skip if the risk is wider than 2.5 ATR15 |
| Blocking area | Skip if a significant zone's lower edge is less than 1R above the entry |
| Target | The lower edge of the nearest zone at least 1R away, capped at 3R. With no zone ahead, 2R. |
| Entries per opportunity | One |

## 4. Management (M_B)

Exit the whole position at the first of these:
1. +1R, with a limit order at entry + 1R. This is the early profit-taking rule.
2. The stop.
3. The structural target, if it is nearer than +1R. It never is, because targets are at least 1R.
4. Momentum deterioration, at the next open after a 15m close where either:
   - the 15m EMAs are in bearish loose alignment, or
   - EMA5 has fallen below EMA9 **and** price closed below the latest 15m fractal low formed after entry.
5. The time exit: 15:55 ET on the third session, counting the entry session (5 minutes before an early close).

Fill assumptions:
- Gaps through the stop or +1R fill at the open.
- If both are touched in the same minute, assume the stop.

## 5. Grades (reported only; both are traded)

- **A, breakout:** the 1h EMAs are in bullish alignment and the 4h structure is not bearish.
- **A, continuation:** the 4h structure is bullish and the 1h EMA state is aligned or established.

In 2022–2024, grade A won 64% of the time (+0.31R) and acceptable 55% (+0.21R).

## 6. Not traded, and why

- **Shorts:** every short family lost in design.
- **Reversals (C) and countertrend trades (D):** too few trades, or losing ones.
- **Second entries:** they lost in every configuration.
- **Intraday-only holding:** worse than swing.

## 7. Examples (`docs/playbook_v2/`, all 2016–2021)

| File | Shows |
|---|---|
| `verify_*.png` | Decision-time charts drawn before any outcome was computed |
| `SPY_A_long_win.png`, `SPY_A_long_loss.png`, `QQQ_A_long_*.png` | Median winning and losing breakouts |
| `SPY_B_long_*.png`, `QQQ_B_long_*.png` | Median winning and losing continuations |
| `SPY_skipped_*.png`, `QQQ_skipped_*.png` | One skipped decision per rejection reason |

In every chart, the four upper panels show only bars closed at the decision. The bottom panel, shaded, shows what happened afterwards.

## 8. Manual practice against the engine (no outcomes shown)

1. Make a practice set of decision points: `python scripts/strategy_v2_manual.py --make 20`.
2. For each chart in `docs/manual_v2/blind/`, work through sections 1–4 above. Write take or skip, your stop and your target in `docs/manual_v2/decisions.csv`.
3. Compare with the engine: `python scripts/strategy_v2_manual.py --compare`. It reports agreement, the engine's rejection reason, and the stop and target differences in R.
4. `docs/manual_v2/engine/` holds the engine's version of each chart: verdict, stop, +1R and structural target. Open it only after deciding.

**Reading the EMA labels.** "Raw EMA alignment" (+1 bull, −1 bear, 0 intertwined) is the plain 5/9/20 rule, and it is what the frozen rules use. The classifier state (transition, weakening, established, aligned, consolidation, unclassified) is the Lab 5 classifier. It is used only for:
- setup B's alternative momentum-loss condition (weakening);
- the grades.

"Unavailable" means the classifier has fewer than 250 sessions of history, as in 2016 or at the start of the prospective log. "na" means the 1h warm-up or the 20-bar exclusion after a low-coverage bar. "Unclassified" is a normal state: no confirmed alignment phase.
