# Strategy v1 playbook

**Status: developmental. Not recommended for forward validation** (see `docs/strategy_v1_results.md`). This playbook records the frozen rules so that a person and an agent reach the same decision. The machine-readable rules are `strategy/rules_v1.yaml`; the frozen selection is `strategy/frozen_v1.json`.

**Frozen:** setup C, long only, swing mode, EMA exit, grades A and acceptable. Setups A and B are documented but not traded: A was negative, and B had too few trades to test.

Decisions are made only at a 15m bar close, with information that is visible then. The 1h and 4h values come from closed bars only, and a swing counts only once it is confirmed. Entries fill at the next 1-minute open.

## 1. What to mark (before the session)
- **4h and 1h swings:** an S2 ATR zigzag swing is confirmed once price reverses 2 ATR of that timeframe from the extreme. Mark the last confirmed swing high and low on each timeframe.
- **Prior-day and prior-week** highs and lows.
- **EMAs 5, 9 and 20** on the 15m and 1h charts.
- **ATR15:** the 14-bar Wilder ATR of the 15m bars.

## 2. How to read direction
- **1h structure:** bullish = a higher swing high and a higher swing low (the last two of each); bearish is the mirror; anything else is neutral. Read 4h the same way.
- **EMA alignment (loose):**
  - Bullish: EMA5 is above both EMA9 and EMA20.
  - Bearish: EMA20 is above both EMA5 and EMA9.
  - Anything else: no alignment.
- **Market condition:**
  - Trend: the 1h structure and the 1h EMA alignment agree.
  - Range: the 1h EMAs are in consolidation, or the structure is neutral with no alignment.
  - Transition: anything else.

## 3. Setup C: breakout and retest (frozen, long only)

| | Conditions |
|---|---|
| **Mandatory** | 1. A 15m close above the last confirmed 1h swing high by at least 0.15 ATR15 (the breakout). 2. Within the next 12 15m bars, a bar whose low comes within 0.25 ATR15 of the broken level and that closes above it (the retest). 3. The retest bar closes above the 15m EMA20. |
| **Supporting (grade A)** | The 1h EMAs are bullishly aligned, and the 4h structure is not bearish. Without these the setup is graded acceptable; both grades are traded. |
| **Disqualifying (skip)** | The retest bar closes after 15:00 ET or is the 09:30 bar. The structural stop would exceed 1.5 ATR15. An opposing area (4h swing high, prior-day high, prior-week high) is closer than 1R. The fill is already beyond the stop or target. A position is already open in the instrument. |
| **Invalidated** | A 15m close below the broken level by 0.15 ATR15 before the retest, or no retest within 12 bars. |

- **Entry:** buy at the open of the next 1-minute bar after the retest bar closes.
- **Stop:** 0.05 ATR15 below the lower of the retest low and the broken level. If that is closer than 0.5 ATR15, widen it to 0.5 ATR15. Risk (1R) is measured from the fill.
- **Target:** the nearest opposing area above the fill (4h swing high, prior-day high, prior-week high), capped at 3R. If there is no area ahead, the target is 2R.
- **Management:**
  - Exit at the stop or the target; if both are hit in the same minute, count the stop.
  - If the market gaps through either level, exit at the open.
  - Early exit: exit at the next open after a 15m close with the 15m EMAs bearishly aligned (EMA20 above EMA5 and EMA9).
  - Time exit at 15:55 ET of the third session (the entry session plus two).
- **When to wait:** after a breakout, wait for the retest. Never chase the breakout bar itself.

| Win | Loss | Skipped |
|---|---|---|
| ![](playbook/C_win.png) | ![](playbook/C_loss.png) | ![](playbook/C_skip.png) |

## 4. Setup A: trend continuation after a correction (dropped: negative on 2016–2021)

| | Conditions |
|---|---|
| **Mandatory** | 1h structure bullish and 1h EMAs bullish. Correction: within the last 8 15m bars the 15m alignment was lost and a low reached the 15m EMA20. Trigger: this close restores bullish 15m alignment and closes above EMA20. |
| **Supporting (grade A)** | 4h structure bullish; 1h EMA state aligned or established. |
| **Invalidated** | The correction low breaks the last 1h swing low. |

- **Stop:** below the correction low (cap 1.5 ATR15; most candidates exceeded the cap and were skipped).
- **Target:** the nearest 1h or 4h swing high, prior-day high or prior-week high, at least 1R away.

| Win | Loss | Skipped |
|---|---|---|
| ![](playbook/A_win.png) | ![](playbook/A_loss.png) | ![](playbook/A_skip.png) |

## 5. Setup B: rejection at an area plus a 15m transition (insufficiently tested: 2–6 trades)

| | Conditions |
|---|---|
| **Mandatory** | First touch of a support area (an S2 1h or 4h swing level or zone, or the prior-day or prior-week low). The touch bar closes back above it. A 15m internal swing high breaks within 4 bars in the same session, with price still above the area. |
| **Supporting (grade A)** | 15m EMAs bullish at the transition; 1h EMAs not bearish; the area is a prior-day or prior-week level, or a zone of 2 or more levels. |
| **Disqualifying** | 1h structure bearish and 1h EMAs bearish. |

- **Stop:** below the lowest low from the touch to the transition.
- **Target:** the nearest opposing area, at least 1R away.

| Win | Loss | Skipped |
|---|---|---|
| ![](playbook/B_win.png) | ![](playbook/B_loss.png) | ![](playbook/B_skip.png) |

## 6. When not to trade
- Before the first 15m bar has closed, or after 15:00 ET.
- When the stop would exceed 1.5 ATR15, or an opposing area is closer than 1R.
- When a position is already open in the instrument.
- Short setups: excluded. Shorts lost in Labs 3 and 3b and in this design period.

**A note on expectations:** the frozen setup wins about 37–39% of trades with targets near 2.3R. The 65–75% win-rate goal was not reached, and its 2022–2024 result could not be distinguished from random long entries.
