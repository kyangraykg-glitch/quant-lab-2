# MPO strategy, step by step (as frozen and tested)

The rules are in the order they are applied. Exact definitions are in `freeze.json` and the code in `mpo.py`. Result: **not promoted** (see `REPORT.md`).

| Item | Detail |
|---|---|
| Instruments | SPY, QQQ, IWM (development 2016–2021) |
| Bars | 15-minute bars decide; 1-minute bars execute |
| Sides | Longs and shorts. A short is the exact mirror of a long, so every rule below is written for a long. |

---

## Part 1: find the setup (at the close of a 15m bar)

**Step 1: Maintain the significant areas.** These are the existing zones built from 1H/4H swings, previous-day and previous-week highs and lows, and similar levels. A zone counts as *significant* at strength ≥ 2. For a long, an area **below** price is support. Its **near edge** is its top and its **far edge** is its bottom.

**Step 2: Arm the area.** An area is armed if, within the last 78 bars (and since the last interaction with an overlapping area), some 15m close was at least **0.5 ATR above** its near edge. Price had to move away before it can come back.

**Step 3: Detect the interaction.** Bar k is an interaction when all of these hold:
- the previous close is above the area's near edge;
- bar k's low reaches the near edge;
- the area is armed.

If several areas qualify, take the nearest one. There is one interaction per bar and side, and the session must be eligible (non-reserved development sessions).

**Step 4: Close beyond the near edge.** Bar k must **close above the area's near edge**. Price touched the area and was rejected back out of it on the same candle. There is no wait for a later confirmation or structure shift.

**Step 5: Set the stop.** The stop is **bar k's low − 0.05 × ATR(15m)**. It is never replaced by a nearer swing and never moved.

**Step 6: Check risk and cost.** Planned risk = close − stop. It must be **> $0.40 per share**, which keeps the stressed round-trip cost of $0.04 under 10% of risk.

**Step 7: Find the target T.** T is the near edge (bottom) of the **nearest significant area above the close**, the next opposing area.

**Step 8: Check room.** Require T − close ≥ planned risk, i.e. **at least 1R of room**.

**Step 9: Apply the time window.** Bar k must close between **09:45 and 15:30 ET** and must not be the session's last 15m bar.

**Step 10: Record pressure and context (not filters).** Record the close location of bar k in its range and the approach speed over the last 4 bars. Also record 1H/4H structure, the trend/range router, and 15m/5m EMA 5/9/20 alignment. These are recorded only and do not filter setups.

**Geometry screen result:** 1,244 interactions passed steps 4–8, and 1,130 also passed step 9.

## Part 2: plan the order (fixed at the decision; nothing changes later)

**Step 11: Compute the plan.**

| Quantity | Rule |
|---|---|
| Anchor | close + $0.02 (the planned entry price including slippage) |
| ρ (1R) | anchor − stop. All results are in multiples of ρ. |
| +1R price | anchor + ρ |
| Runner target (policy B) | Near edge of the nearest significant area strictly above +1R; if none, anchor + 2ρ |

**Step 12: Set the entry cap.** Cap = the lowest of:
- close + 0.25ρ;
- close + 0.25 × (T − anchor);
- (T + stop) / 2. Any fill at or below this keeps ≥ 1R of real room to T.

**Step 13: Set the cost floor.** If the fill would leave fill − stop ≤ $0.40, the order is cancelled. This keeps the real cost under 10% of real risk.

## Part 3: enter

**Step 14: One arrival minute.** The order arrives one minute after bar k closes. Fill price = that minute's **open + $0.02**.
- If that price is **above the cap**, cancel.
- If it is **below the floor**, cancel.
- There is no retry and no later entry.

Result: 736 of 1,130 setups filled. 215 were cancelled at the cap and 179 at the floor.

## Part 4: manage and exit (three policies on the same fill)

**Rules for every exit:**
- **Stop first:** if a minute's low touches the stop, exit at the stop − $0.02, even if the target also traded in that minute.
- **Adverse gap:** if a minute *opens* below the stop, exit at that open − $0.02.
- **Target fills:** a target fills only if price trades **$0.01 through** it, and fills at the target. A gap through the target also fills at the target, never better.
- **Same-session liquidation:** anything open is closed at market (open − $0.02) at the flat bar, **5 minutes before the close** of the entry session.
- **No breakeven stop and no trailing stop.**

**Policy A (full structural exit).** The whole position has the stop and target T.

**Policy B (partial plus runner).**
- 50% exits at **+1R**.
- 50% exits at the **runner target** (step 11).
- Both halves keep the original stop.

**Policy C (pressure exit).** As A, plus one extra rule: after entry, at the first completed 15m bar that both
- **closes below the previous bar's low**, and
- **closes in the lower half of its own range**,

exit everything at market on the next minute (open − $0.02), unless the stop or target was hit first.

## Part 5: portfolio rules

**Step 15: Limit concurrent exposure.**
- One position per symbol and two in total.
- A new signal on the same symbol within 15 minutes of the last submission is skipped.

The every-setup results (the "setup book") ignore these limits.

**Step 16: Account in R.** Results are in R.
- Base cost: $0.02 per share round trip.
- Stressed cost: $0.04 per share round trip.

---

## Worked example: QQQ long, 2020-01-03

| Step | Value |
|---|---|
| 3–4 | Bar closing 13:45 ET touches the significant area at **214.56** (single-price zone) and closes **214.8213**, above it |
| 5 | Bar low 214.35; ATR 0.3921 → **stop 214.3304** |
| 6 | Planned risk 0.4909 > $0.40 ✓ |
| 7–8 | Next area above: **T = 216.15**; room 1.33 ≥ 0.49 ✓ |
| 9 | 13:45 ET is inside the window ✓ |
| 11 | Anchor 214.8413; **ρ = 0.5109**; +1R = 215.3522; runner = 216.15 (the same area) |
| 12–13 | **Cap 214.9490** (0.25ρ binds); floor 214.7304 |
| 14 | 13:46 open 214.83 → **fill 214.85** (between floor and cap) ✓ |
| A | Neither the stop nor T is reached; flat at 15:55 at 214.41 → **−0.86R** gross |
| B | +1R never filled; same as A → **−0.86R** |
| C | A pressure bar fired; exit at 214.5579 → **−0.57R** |

## What happened overall

Per trade, after stressed costs (every setup, 736 trades):

| | A | B | C |
|---|---|---|---|
| Win rate | 32% | 38% | 33% |
| Expectancy | −0.20R | −0.17R | −0.17R |
| Profit factor | 0.70 | 0.70 | 0.68 |

- Expectancy is negative even before costs.
- No year is positive.
- Entries at the interaction did no better than random entries at nearby bars with the same stop and targets.
