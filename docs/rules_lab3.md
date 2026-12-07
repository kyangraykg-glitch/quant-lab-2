# Lab 3 rules: trend-line bounce (Setup B) and break of the last lower high (Setup C)

Status: rules **v1.2, set by the owner** (2026-12-07). Q1 to Q12 settled (section 9): all
defaults accepted except Q4, changed by the owner before any Lab 3 data was loaded or code run.
v1.2 (owner, after the stage 2 counts and charts, before any performance number): the trend
filter uses the 1h only (the 4h is a tag), and Setup C needs its pullback low confirmed at least
one 15m bar before the trigger bar (section 10). Every number below goes into `config/lab3.yaml`; the code holds no
magic numbers. Items marked **[Q#]** are gaps in the owner's description. Each has a proposed
default, chosen before any data was seen. The owner confirms or changes them before approval;
they never change after results.

Source of the ideas: the owner's own discretionary trading (LAB3_PROMPT.md), inspired in part by
the owner's trades of April and May 2026, which lie inside the TEST period (see plan section 2).

Setup A (Lab 2's dip and reclaim, rules v1.2 in `docs/rules.md`) is **not** re-tested here.

---

## 1. Reused from Lab 2 without change
Everything in `docs/rules.md` sections 1 (data, session, bars, ATR), 2 (confirmed pivots), 3
(trend), 7 (exits A and B, the time stop) and 9 (TEST lock), and section 10 (costs), applies
as written there. In short:
- Alpaca SIP 1-minute bars, adjustment `all`, regular session only, SPY, QQQ, IWM and DIA.
  Keys from `ALPACA_API_KEY` and `ALPACA_API_SECRET`, never printed.
- 15m, 1h and 4h bars anchored at 09:30, never spanning two sessions; a bar is usable only at or
  after its `end`.
- ATR(14), Wilder, on 15m (`atr15`) and on 1h (`atr1h`, tags only).
- A swing pivot with N bars on each side is **confirmed at the end of bar i+N** and invisible
  before then. Ties go to the first bar.
- Trend on 1h and on 4h: last two confirmed swing highs rising and last two confirmed swing lows
  rising (uptrend); both falling (downtrend). N = 3 on both (Lab 2 default E4).
- Fills: signal on a 15m close, entry at the next 15m open (the next session's 09:30 bar after
  the last bar of a day). Stops, targets and time stops checked on 1-minute bars; a gap through
  the stop fills at the open (the worse price); stop and target in the same minute: stop first.
- Time stop (Q10 of Lab 2): the open of the 15m bar on the second trading day after entry at the
  entry bar's time of day, or that session's last close if it is shorter. Same calendar code.
- Cost: 1 cent per share per side, on every fill. Net R = (exit - entry - 2 x 0.01) / 1R.
- TEST lock and ledger unchanged (`lab2/safety.py`, `results/test_ledger.json`).

## 2. Common definitions for Setups B and C (longs; shorts in section 5)
- `trend_long(t)` = 1h uptrend, as known at the close of 15m bar t (Lab 2's 1h definition).
  **v1.2: the 4h trend is not a filter**; it is recorded as a tag (section 7).
- **1h HL** = the price of the most recent confirmed 1h swing low (N = 3), known at t.
- **15m pivots**: confirmed 15m swing highs and lows with N = 3 (confirmed 3 bars after the
  pivot bar, i.e. 45 minutes later within a session).
- **Bar distance** between two 15m bars is counted in 15m bars of the continuous series (bars
  across the overnight gap are adjacent), never in clock time **[Q1]**.
- **Trend-line value**: the line through two pivot points (bar index i1, price p1) and (i2, p2)
  has value line(t) = p2 + (p2 - p1) / (i2 - i1) x (t - i2) at 15m bar index t.
- **Target T** (both setups) **[Q2]**: the most recent confirmed 1h swing high whose price is
  above the close of the signal bar, looking back through earlier confirmed 1h swing highs if
  the latest is below the close (exactly Lab 2's T, `lab2/detector.py`). No such high: no target,
  the signal is logged as skipped.
- **Skip rules at entry** (logged, not counted, do not occupy the book): no next bar; entry open
  at or below the stop; entry open at or above T; or (T - entry open) / (entry open - stop) <
  1.0, using the raw next open before costs. These are Lab 2's v1.2 skip rules.
- **Expiry [Q3]**: a pending setup that has not triggered within 52 15m bars (2 full sessions)
  of the bar on which it became pending is cancelled at the close of the 53rd bar.
- **One open trade per symbol, direction and setup** (B and C run as separate books). Signals
  while that book is in a trade are ignored, using the real exit time (Lab 2 Q6).
- All checks happen at the close of a 15m bar using only bars whose `end` is at or before that
  close. Order of checks on one bar: cancel checks, then new-setup checks, then the trigger.

## 3. Setup B: trend-line bounce (long)
1. **Trend**: `trend_long(t)` must hold on every bar from the touch to the signal. Lost trend
   cancels a pending setup.
2. **HL cancel [Q4]**: a pending setup is cancelled at the close of any bar that closes below
   the 1h HL (Lab 2 default E4, the `close` variant).
3. **Trend line**: at bar t, take the last two confirmed 15m swing lows known at t, L1 (older,
   bar i1) and L2 (newer, bar i2). A line exists only if L2 > L1 (a higher low, so the slope is
   positive) and i2 - i1 >= 8. The line becomes usable at the close of the bar that confirms L2
   (bar i2 + 3).
4. **Line dropped**: once any 15m bar closes below line(t) - 0.25 x atr15[t], that line is
   dead for good, even if the same two pivots are still the last two. A new line needs a new
   confirmed swing low.
5. **Touch**: at a bar t after the line is usable (t > i2 + 3) **[Q5]**, with low[t] within
   0.25 x atr15[t] of line(t) on either side, that is |low[t] - line(t)| <= 0.25 x atr15[t],
   and close[t] > line(t). This is the third point. If the bar's close is below the line by
   more than 0.25 x atr15, rule 4 applies instead.
6. **Resistance R**: the price of the most recent confirmed 15m swing high known at the touch
   bar's close. **[Q6]** R must be above the touch bar's close; if not, there is no setup on
   this touch.
7. **Pending**: from the touch bar on, the setup waits for the trigger. A later touch of the
   same live line while pending **replaces** the touch (new touch low, new R, expiry clock
   restarts) **[Q7]**. A line drop, trend loss, HL cancel or expiry cancels it.
8. **Trigger**: close[t] > R + 0.15 x atr15[t] on a bar after the touch bar (the touch bar
   cannot trigger: under rule 6, R is above its close). A long signal fires at the close of bar t.
9. **Entry**: the open of the next 15m bar, plus the per-side cost.
10. **Stop** = touch low - 0.25 x atr15 **[Q8]**, with atr15 taken at the signal bar (as Lab 2
    used the signal bar's ATR for its stop). 1R = entry open - stop.
11. **Target**: T (section 2), skip rules as in section 2.
12. After an exit or a skip the machine returns to idle. The same line can produce a new setup
    only on a new touch after the exit time.

## 4. Setup C: break of the last lower high (long)
1. **Trend**: `trend_long(t)` must hold on every bar from the moment the setup becomes pending
   to the signal.
2. **Lower high L**: at bar t, take the last two confirmed 15m swing highs known at t, H_prev
   (older, bar j1) and L (newer, bar j2). Setup C is possible only if L < H_prev.
3. **Pullback low [Q9]**: the setup becomes pending at the close of the bar that confirms a 15m
   swing low whose pivot bar is after j2 (a confirmed pullback low after the lower high). The
   **pullback low P** used for the stop is the lowest 15m low from bar j1 (H_prev) through the
   signal bar, as the owner wrote ("lowest low since the previous pivot high").
4. **Cancel**: at the close of any bar that closes below the 1h HL known at that bar (the
   `close` rule, the same as Setup B, set by the owner **[Q4]**); on trend loss; on expiry (52 bars
   from becoming pending); or when a newer confirmed 15m swing high replaces L. If that newer
   high is again lower than its predecessor, it becomes the new L and the setup restarts (it
   again needs a confirmed pullback low after it); if it is higher, there is no lower high and
   no setup **[Q10]**.
5. **Trigger**: close[t] > L + 0.15 x atr15[t] on a bar **after** the bar that confirmed the
   pullback low (v1.2: the pullback low must be confirmed at least one 15m bar before the
   trigger bar, so the confirming bar itself cannot trigger). A long signal fires at the close
   of bar t.
6. **Entry**: the next 15m open plus the per-side cost.
7. **Stop** = P - 0.25 x atr15 at the signal bar. 1R = entry open - stop.
8. **Target**: T (section 2), skip rules as in section 2.
9. After an exit or a skip the machine returns to idle. The same L can produce a second trade
   only if a new confirmed pullback low forms after the exit and price closes back below L in
   between **[Q11]** (the analogue of Lab 2's "close above S then a new low below S").

## 5. Shorts (exact mirror)
Shorts run the long rules on mirrored prices (every price negated, high <-> low), as Lab 2's
detector and exit engine do, so the short rules equal the long rules by construction:
- Trend: 1h in downtrend (v1.2; the 4h is a tag). 1h LH replaces 1h HL in the cancel rules.
- Setup B: a line through the last two confirmed 15m swing highs, the newer one lower, at least
  8 bars apart (negative slope); dropped on a close more than 0.25 x atr15 above it; touch = high
  within 0.25 x atr15 of the line and close below it; R = most recent confirmed 15m swing low
  (support); trigger on a close below R - 0.15 x atr15; stop = touch high + 0.25 x atr15.
- Setup C: a higher low L after a lower-low structure (L > previous confirmed 15m swing low),
  then a confirmed bounce high; cancel if price trades above the 1h LH; trigger on a close below
  L - 0.15 x atr15; stop = highest high since the previous pivot low + 0.25 x atr15.
- Target: the most recent confirmed 1h swing low below the signal close (looking back).

## 6. Exits under test
Both use Lab 2's engine (`lab2/exits.py`) and share the stop and time stop:
- **A, fixed**: exit at T, the stop, or the time stop.
- **B, runner**: as A without the target until a 1m high reaches T; from the 15m bar that touched
  T on, a 15m close below the previous 15m bar's low exits at the next 15m open. The original
  stop and the time stop stay active.
Lab 2 exits C (half and runner) and D (breakeven) are dropped: Lab 2 showed no difference.

## 7. Tags (descriptive only, never filters)
- **4h trend** (v1.2): whether the 4h trend was in the trade's direction at the signal close.
- `setup` (B or C), symbol, direction, year, weekday.
- **Entry position**: 100 x (entry open - stop) / (T - stop), percent of the stop-to-target
  distance already covered at the entry open (shorts mirrored). Buckets 0-25, 25-50, 50-75,
  75-100. (Lab 2 measured from the HL; Lab 3 measures from the stop, as the owner asked.)
- **Gap flag**: true if the signal bar is the first 15m bar of its session and its open is
  already beyond the trigger level (triggered through an overnight gap); for B also true if the
  touch bar is the first bar of its session (touched through a gap). Parts reported separately.
- **Trend-line touches** (B only): the number of 15m bars, from the bar after L2's pivot bar
  through the trigger touch, that meet the touch rule (section 3.5) on this line, plus 2 for the
  two pivots. The minimum is 3. Setup C trades get `n/a`.
- **Time of day**: the signal bar's 15m slot and hour-of-session bucket (09:30, 10:30, ...).
- **Consolidation**: true if the last 8 completed 1h bars at the signal close have
  max(high) - min(low) < 2 x atr1h at the last of those bars.
- Distance to target in R, atr15 in dollars, MFE, MAE, giveback, hold time, exit reason.

## 8. Single values (no grids)
| Name | Value |
| --- | --- |
| Pivot N on 15m, 1h and 4h | 3 |
| Min bars between trend-line pivots | 8 |
| Touch tolerance and line-drop distance | 0.25 x atr15 |
| Trigger buffer | 0.15 x atr15 |
| Stop offset beyond touch low / pullback low | 0.25 x atr15 |
| Minimum target distance | 1.0R |
| Expiry | 52 15m bars |
| Time stop | 2 trading days |
| ATR length | 14 |
| Consolidation window and width | 8 1h bars, 2 x atr1h |
| Cost | 1 cent per share per side |

## 9. Open questions for the owner (defaults apply unless changed)
| # | Question | Proposed default |
| --- | --- | --- |
| Q1 | Measure trend-line slope and the 8-bar gap in bars or clock time? | 15m bars of the continuous series (the overnight gap counts as one bar step). Clock time would make every line flatten overnight |
| Q2 | "Nearest 1h swing high above entry" | Lab 2's T: the most recent confirmed 1h swing high above the signal close, looking back. Alternative: the lowest-priced confirmed 1h swing high above the close that no later 1h close has exceeded |
| Q3 | How long may a setup wait for its trigger? | 52 15m bars (2 sessions), as Lab 2 Q8 |
| Q4 | Which HL cancel rule? | **Owner decision (v1.1): one rule for both setups, cancel on a 15m close below the 1h HL** (shorts: above the 1h LH). The draft default (C on a low below the HL) is not used |
| Q5 | Can the bars that confirm L2 count as touches? | No: only bars after the line is usable (after L2's confirmation) can touch, otherwise the touch is seen before the line exists |
| Q6 | What if R is at or below the touch bar's close? | No setup on that touch (R is not resistance above price) |
| Q7 | A second touch while pending | Replaces the first: new touch low, new R, expiry restarts |
| Q8 | Which ATR for the stop offset? | atr15 at the signal bar (Lab 2 practice). Alternative: atr15 at the touch bar |
| Q9 | What is "followed by a pullback low" in Setup C? | A confirmed 15m swing low after the lower high's pivot bar; the stop uses the lowest low since H_prev |
| Q10 | A newer 15m swing high while C is pending | If it is lower than its predecessor, it becomes the new L (restart); if higher, no setup |
| Q11 | Re-entry on the same L after an exit | Only after a close back below L and a new confirmed pullback low |
| Q12 | Overlap of B and C in the pooled tests | The pooled test is the union of B and C trades. If a B and a C trade on the same symbol and direction share the same entry bar, it is counted once, as B (the books stay separate for the per-setup tests) |

## 10. Revision history
| Version | Date | Change | Performance numbers seen? |
| --- | --- | --- | --- |
| v1.0 | 2026-12-07 | First draft with Q1 to Q12 | No. No Lab 3 data loaded, no code run |
| v1.1 | 2026-12-07 | Owner settled Q1 to Q12: defaults accepted except Q4 (C now cancels on a 15m close below the 1h HL, as B) | No. No Lab 3 data loaded, no code run |
| v1.2 | 2026-12-07 | Owner: trend filter on the 1h only, 4h as a tag; Setup C's pullback low must be confirmed at least one 15m bar before the trigger bar | No. Stage 2 counts and charts seen; no exit simulated on real data. A random-walk (synthetic) excess check had been run under v1.1 and was discarded |
