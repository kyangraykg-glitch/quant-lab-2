# Lab 3b rules: 5-minute entry and exit on top of Setups B and C (rules v1.2)

Status: **v1.1** (2026-12-07). v1.0 was the draft. v1.1 (owner, before any Lab 3b code was run
and before any 5m bar was built): the 4h-aligned test variants are removed; the 4h trend is a tag
on every trade and a descriptive split only (section 4, Q5, Q6). Items marked **[Q#]** are gaps in the owner's description; each has a proposed
default, chosen before any data was seen. The owner confirms or changes them before approval;
they never change after results. Every number below goes into `config/lab3b.yaml` (block
`trigger5m`, hashed with this file in `results/rules_lab3b.sha256`); the code holds no magic
numbers.

Source of the idea: the owner's own practice (LAB3B_PROMPT.md): the structure (trend line,
levels, trend) is read on the 15m and 1h charts, and the 5m chart is used to enter earlier and to
exit if needed. The 4h-alignment pattern comes from Lab 3's TRAIN results (see plan section 2); in Lab 3b it is
reported descriptively only.

---

## 1. What stays frozen
**Rules v1.2 of Setups B and C** (`docs/rules_lab3.md`, `config/lab3.yaml` block `setups`) are
not edited. Their hashes in `results/rules_lab3.sha256` must still match before any Lab 3b run
(checked by code, refusing to run on a mismatch). Unchanged from v1.2:
- Data, sessions, 15m/1h/4h bars, ATR(14) Wilder, confirmed pivots (N = 3), the 1h trend filter
  (the 4h is a tag), the 1h HL / LH cancel on a 15m close, expiry (52 15m bars), one open trade
  per symbol, direction and setup (B and C separate books, real exit time).
- Setup B: trend line through the last two confirmed 15m swing lows (higher low, at least 8 bars
  apart), line drop, touch, resistance R, touch replacement (Q7 of Lab 3), touch low.
- Setup C: lower high L, confirmed pullback low after L, replacement of L by a newer lower high,
  re-entry rule (Q11 of Lab 3), pullback low P.
- Stop: B = touch low - 0.25 x atr15; C = P - 0.25 x atr15. Target T: the most recent confirmed
  1h swing high above the signal close, looking back. Minimum 1.0R to the target.
- Fills checked on 1-minute bars; a gap through the stop fills at the open; stop and target in
  the same minute: stop first. TEST lock and ledger unchanged.

**What Lab 3b replaces** is only the trigger (section 3), the entry bar (section 3), and the
runner exit (section 5, exit B). The 15m state machine still decides **when a setup is pending**
and **which level** (R or L) the trigger must clear.

## 2. 5-minute bars and ATR
- 5m bars are built from the 1-minute bars, anchored at 09:30, never spanning two sessions
  (09:30-09:35, ..., 15:55-16:00; early closes end at the last full minute). A 5m bar is usable
  only at or after its `end` (the close of its last minute). A partial 5m bar is never used.
- Every 15m bar is exactly three 5m bars; a 15m close is also a 5m close.
- **atr5** = ATR(14, Wilder) on 5m bars, over the continuous 5m series (the overnight gap counts
  as one bar step, as atr15 does).

## 3. The 5m trigger and entry (longs; shorts mirror, section 6)
1. **Armed**: a setup is armed while it is pending under rules v1.2, from the close of the 15m bar
   that made it pending (B: the touch bar; C: the bar that confirmed the pullback low) **[Q1]**.
   Only 5m bars that **start at or after** that 15m close can trigger. For C this reproduces
   v1.2's "the confirming bar cannot trigger": the first eligible 5m bar lies inside the next
   15m bar. For B it reproduces "the touch bar cannot trigger".
2. **Levels between 15m closes**: R, L, the 1h trend, the 1h HL, the line, P's running lows and
   T are those known at the 5m bar's close. Levels that live on the 15m and 1h charts change only
   at 15m and 1h closes, so between two 15m closes the trigger level is the one set at the last
   15m close.
3. **Order at a shared close [Q2]**: when a 5m close is also a 15m close, the 15m checks of v1.2
   run first (cancel checks, then new-setup checks, including touch replacement and a new L),
   then the 5m trigger is checked against the updated state. A setup cancelled at that 15m close
   cannot trigger on the same close; a setup made pending at that close cannot trigger before
   the next 5m bar (rule 1).
4. **Trigger**: on an armed setup, a 5m bar t5 with close[t5] > X + 0.15 x atr5[t5], where X = R
   (Setup B) or L (Setup C). A long signal fires at the close of t5. **5m trigger only [Q9]**: the
   v1.2 15m trigger (close > X + 0.15 x atr15) is not used in Lab 3b.
5. **Entry**: the open of the next 5m bar (the next session's 09:30 5m bar after the last 5m bar
   of a day), plus the per-side cost.
6. **Stop**: as v1.2, with **atr15 taken from the last completed 15m bar at the 5m signal close
   [Q3]** (v1.2 used the signal bar's atr15; the 5m signal usually falls inside a 15m bar that has
   not closed). For C, **P = the lowest low from H_prev's 15m bar through the 5m signal bar
   [Q4]** (completed 15m bars, plus the 5m bars of the current, unfinished 15m bar).
   1R = entry open - stop.
7. **Target**: T as v1.2, using the 5m signal close in place of the 15m signal close (1h swing
   highs confirmed at or before the 5m signal close).
8. **Skip rules at entry** (logged, not counted, do not occupy the book, the machine returns to
   idle as in v1.2): no next 5m bar; entry open at or below the stop; entry open at or above T;
   (T - entry open) / (entry open - stop) < 1.0 using the raw next 5m open before costs.
9. **Pooled B+C [Q10]**: a B and a C trade on the same symbol and direction with the same entry
   5m bar are counted once, as B (Lab 3 Q12, on 5m entry bars).

## 4. The 4h trend: a tag only [Q5]
- **4h aligned** = the 4h trend (Lab 2/3 definition: last two confirmed 4h swing highs and lows
  both rising; shorts mirrored) is in the trade's direction **at the 5m signal close**.
- v1.1 (owner): the 4h trend is **not a filter and not a test variant**. It is recorded as a tag
  on every trade and reported as a descriptive split (aligned or not) of the unfiltered trades.
  It never removes a trade, never changes a book and never enters a counted test.

## 5. Exits
Both share the structural stop and the time stop. Stops, targets and time stops are checked on
1-minute bars (Lab 2's engine).
- **Exit A, fixed**: exit at T, the stop, or the time stop.
- **Exit B, 5m runner [Q8]**: as A, but without the target until a 1m high reaches T. From the 5m
  bar that touched T on (that bar included), the trade is held while each 5m bar closes at or
  above the previous 5m bar's low; the first 5m close below the previous 5m bar's low exits at
  the next 5m open. The original stop and the time stop stay active throughout. (This is Lab 3's
  exit B with 5m bars in place of 15m bars.)
- **Time stop [Q7]**: 2 trading days, as before: the open of the 5m bar on the second trading day
  after entry at the entry bar's time of day, or that session's last close if the session is
  shorter. Same calendar code as Lab 2/3.

## 6. Shorts (descriptive only)
Shorts run the long rules on mirrored prices (Lab 2/3 practice): 1h downtrend; trigger on a 5m
close below X - 0.15 x atr5 with X = support R (B) or the higher low L (C); stop above the touch
high or the bounce high; target the most recent confirmed 1h swing low below the signal close;
exit B trails 5m closes above the previous 5m bar's high. Shorts are run and reported
**descriptively only**: no counted test, no label (plan section 3).

## 7. Tags (descriptive only, never filters)
- **setup** (B or C), symbol, direction, year, weekday.
- **4h alignment**: aligned or not at the 5m signal close (section 4).
- **Entry timing vs the 15m trigger [Q12]**: for each 5m trade, the v1.2 15m state machine is run
  in shadow on the same pending episode (same touch and R for B, same L and pullback low for C),
  ignoring the 5m trade, until its first 15m trigger, cancel or expiry. Tag = minutes from the 5m
  entry to the 15m entry the v1.2 rules would have taken (positive = the 5m entry was earlier),
  or `no 15m trigger` if the episode ended without one. The price difference between the two
  entries, in R of the 5m trade, is recorded beside it.
- **Gap flag [Q11]**: true if the trigger 5m bar is the first 5m bar of its session and its open
  is already beyond the trigger level; for B also true if the touch 15m bar is the first 15m bar
  of its session (unchanged from v1.2). Parts reported separately.
- **Entry position**: 100 x (entry open - stop) / (T - stop), buckets 0-25, 25-50, 50-75, 75-100
  (shorts mirrored), as Lab 3.
- **Time of day**: the 5m signal bar's slot and hour-of-session bucket (09:30, 10:30, ...).
- **Consolidation**: as Lab 3 (last 8 completed 1h bars at the signal close have range below
  2 x atr1h).
- Trend-line touches (B), distance to target in R, atr5 and atr15 in dollars, 1R in dollars and
  in cents, cost share of 1R, MFE, MAE, giveback, hold time, exit reason.

## 8. Single values (no grids)
| Name | Value |
| --- | --- |
| 5m bar length | 5 minutes, anchored at 09:30 |
| ATR on 5m | 14, Wilder |
| Trigger buffer | 0.15 x atr5 |
| Stop offset | 0.25 x atr15 (last completed 15m bar at the 5m signal) |
| Minimum target distance | 1.0R |
| Runner trail | 5m close below the previous 5m bar's low |
| Time stop | 2 trading days |
| Cost, base case | 1 cent per share per side |
| Cost, sensitivity | 2 cents per share per side |
| Everything else | rules v1.2, `config/lab3.yaml` block `setups` |

## 9. Open questions for the owner (defaults apply unless changed)
| # | Question | Proposed default |
| --- | --- | --- |
| Q1 | Which 5m bars may trigger? | Only 5m bars starting at or after the close of the 15m bar that made the setup pending (keeps v1.2's "the touch bar / confirming bar cannot trigger") |
| Q2 | 5m and 15m close at the same time | v1.2's 15m checks first (cancels, new setups, replacements), then the 5m trigger |
| Q3 | Which atr15 for the stop offset? | The last completed 15m bar at the 5m signal close. Alternative: atr5 at the signal (would change the stop, so not proposed) |
| Q4 | Setup C's pullback low P with a 5m signal | Lowest low from H_prev through the 5m signal bar, including the 5m bars of the unfinished 15m bar |
| Q5 | 4h alignment: subset, filter or tag? | **Owner (v1.1): tag only.** Recorded on every trade, reported as a descriptive split, no test variant, no filter |
| Q6 | Random benchmark and the 4h trend | **Owner (v1.1): no 4h matching.** Random entries are matched on the 1h trend only, as in Lab 3. The descriptive 4h split shows each trade's excess against its own 1h-matched draws |
| Q7 | Time stop anchor with a 5m entry | The 5m bar at the entry's time of day on the second trading day after entry (or the session's last close if shorter) |
| Q8 | Exit B (5m runner) details | Starts with the 5m bar that touched T (included); exit at the next 5m open after the first 5m close below the previous 5m low; stop and time stop stay |
| Q9 | Should a 15m close above R + 0.15 x atr15 also trigger if no 5m bar did? | No. 5m trigger only. Every 15m close is also a 5m close, and atr5 is normally well below atr15, so a 15m trigger without a 5m trigger should be very rare; the count of such cases is reported at stage 2 |
| Q10 | Pooled B+C overlap | Same symbol, direction and entry 5m bar: counted once, as B |
| Q11 | Gap flag with 5m bars | First 5m bar of the session triggers with its open already beyond the level; B's touch-through-gap part unchanged |
| Q12 | "Minutes earlier than the 15m trigger" | Shadow v1.2 15m state machine on the same pending episode; minutes from the 5m entry to the 15m entry, or `no 15m trigger` |

## 10. Revision history
| Version | Date | Change | Performance numbers seen? |
| --- | --- | --- | --- |
| v1.0 | 2026-12-07 | First draft with Q1 to Q12 | No Lab 3b code run, no 5m bar built. Lab 3 (15m) TRAIN results had been seen; they are the source of the 4h hypothesis (plan section 2) |
| v1.1 | 2026-12-07 | Owner: 4h-aligned test variants removed; 4h trend a tag and descriptive split only (Q5, Q6). Other defaults (Q1-Q4, Q7-Q12) accepted | No. No Lab 3b code run, no 5m bar built |
