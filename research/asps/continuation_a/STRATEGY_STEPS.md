# Strategy A (directional continuation), step by step (as frozen and tested)

The rules are in the order they are applied. Exact definitions are in `freeze.json` and `strategy_a.py`.

| Item | Detail |
|---|---|
| Result | **Failed** (lower CI −0.080R). See `REPORT.md`. |
| Instruments | SPY, QQQ, IWM (development 2016–2021) |
| Bars | 15-minute bars decide; 1-minute bars execute |
| Sides | Longs and shorts. A short is the exact mirror of a long, so every rule is written for a long. |

**Idea:** in an established trend, price pulls back into a significant area. Join the trend when the 15m structure turns back up (a "structure shift").

---

## Part 1: find the setup

**Step 1: Maintain the significant areas.** Use the existing zones (1H/4H swings, previous-day and previous-week highs and lows, and similar levels). A zone is significant at strength ≥ 2. For a long, the area is **below** price. Its near edge is its top and its far edge is its bottom.

**Step 2: Arm the area.** Within the last 78 bars (and since the last interaction with an overlapping area), some 15m close was at least **0.5 ATR above** the near edge.

**Step 3: Detect the interaction (bar k).** All of these hold:
- the previous close is above the near edge;
- bar k's low reaches the near edge;
- the area is armed.

Take the nearest qualifying area; there is one interaction per bar and side. This is identical to the playbook-review detector.

**Step 4: Context, measured at bar k.** The router must say **trend**, and the **1H structure must be bullish**, i.e. in the trade direction.

**Step 5: Track the pullback.** From bar k onwards, keep a running **extreme**: the lowest low of the pullback so far.

**Step 6: The trigger, T3 (15m structure shift).**
- Find the latest **confirmed 15m fractal high** formed before the running extreme. A fractal is a 2-bar fractal, confirmed 2 bars after its high.
- The trigger is the **first 15m close above that fractal high**.
- Keep searching until the next session ends. Stop searching if price is **accepted through** the area first, meaning two consecutive closes below its far edge.

**Step 7: Time window.** The trigger bar must close between **09:45 and 15:30 ET** and must not be the session's last bar.

## Part 2: plan (fixed at the trigger close)

**Step 8: Compute the plan.**

| Quantity | Rule |
|---|---|
| Anchor | trigger close + $0.02 |
| Stop | **running extreme − 0.05 ATR** (the natural structural stop; never widened or moved) |
| ρ (1R) | anchor − stop |

**Step 9: Check risk and cost.**
- Skip if close − stop < max(0.4 ATR, $0.20).
- Skip if $0.04 / ρ ≥ 10%.
- There is no maximum risk (the median stop was about 2.7 ATR).

**Step 10: TP1 (50% of the position).** The near edge of the **nearest significant area above the close**. It must exist and must be above the anchor.

**Step 11: Runner (the other 50%).** The nearest of these levels beyond the TP1 area's far edge:
- a significant area;
- the 1H swing high;
- the 4H swing high;
- the previous-day high;
- the previous-week high.

If there is none, the runner has no target and exits on the stop or the time exit.

**Step 12: Entry cap.** Cap = close + min(0.25ρ, 0.25 × (TP1 − anchor)).

## Part 3: enter

**Step 13: One arrival minute.** The order arrives one minute after the trigger close. Fill = that minute's **open + $0.02**. If the fill would be above the cap, cancel; there is no retry.

## Part 4: manage and exit

**Step 14: Two legs, each 50%, both with the same fixed stop.**
- Leg 1 exits at TP1.
- Leg 2 exits at the runner target.
- There is no breakeven stop and no trailing stop.

**Step 15: Execution rules.**
- **Stop first:** if a minute's low touches the stop, exit at the stop − $0.02.
- **Adverse gap:** an open below the stop exits at the open − $0.02.
- **Target fills:** a target fills only after a $0.01 trade-through, at the target. Gaps through the target are capped at the target.

**Step 16: Time exit.** Close everything 5 minutes before the close of the **session after the entry session** (a 2-session hold).

**Step 17: Account in R.** R = ½ × R(leg 1) + ½ × R(leg 2), on ρ. The stressed cost is $0.04 per share round trip.

**Step 18: Portfolio.**
- One position per symbol and two in total.
- A new signal on the same symbol within 15 minutes is skipped.

## Worked example: SPY short, 2017-04-13

Prices are actual. For a short, every rule is mirrored: the extreme is the high, the stop sits above it, and the targets are below.

| Step | Value |
|---|---|
| 3 | The 13:45 ET bar's high reaches the significant area at **233.91**; the interaction extreme is the high, **234.03** |
| 4 | Router trend, 1H bearish ✓ |
| 6 | Latest confirmed 15m fractal **low** before the extreme: **233.14**. The 14:00 bar closes **233.11**, below it: trigger |
| 8 | Stop = 234.03 + 0.05 × 0.345 = **234.047**; sell anchor 233.09; **ρ = 0.957** |
| 10–11 | TP1 = **231.61** (next area below); runner = **229.71** |
| 12 | Cap: sell no lower than **232.87** |
| 13 | 14:01 open 233.215 → **sold at 233.195** ✓ |
| 14–15 | Price rallied to the stop; both legs out at 234.067 → **−0.91R** gross |

## What happened overall

| Book | Trades | Win rate | Expectancy (stressed) | PF |
|---|---|---|---|---|
| Portfolio | 251 | 53.8% | +0.057R | 1.14 |
| Setup book (every setup) | 303 | 50.8% | −0.020R | 0.96 |

- The portfolio's 95% CI was −0.080 to +0.221R, so it **failed** the lower-CI gate.
- T3 entries beat random entries in the same interaction (+0.127R, p = 0.006).
- The TP1 partial lowered expectancy.
