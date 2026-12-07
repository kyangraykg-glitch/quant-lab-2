# Lab 2 rules: multi-timeframe pullback-to-support strategy

Status: rules **v1.2**. v1.1 approved by the owner on 2026-12-07 (all of Q1 to Q10 at the
proposed defaults); v1.2 clarifications set by the owner after the detector review, the same
day, before any performance number. History: section 13. Every number below goes into
`config/lab2.yaml` when code is built; the code holds no magic numbers.
Items marked **[Q#]** are ambiguities in the trader's description. Each has a proposed
default; the owner confirms or changes it before the plan is approved. Defaults were chosen
before seeing any data and will not change after results are seen.

Source of the idea: the owner's own discretionary trading (described in LAB2_PROMPT.md).

---

## 1. Data and bars

### 1.1 Source
- Alpaca historical bars, feed `sip`, 1-minute timeframe, SPY and QQQ.
- Request start 2016-01-04 (first available SIP date). Request end = min(configured end,
  now minus 30 minutes) (the free-plan delay cap, reused `request_end()` from Lab 1).
- TRAIN download stops at 2020-12-04 16:00 ET. TEST minutes are not downloaded until a
  TEST run is approved (see section 9).
- Price adjustment **[Q1]**: proposed default `all` (splits and dividends). Reason: holds now
  run up to 2 days, so a quarterly ex-dividend gap (SPY about 0.4 percent, roughly 1 to 2R on a
  typical stop) would otherwise show as a fake loss on longs held over the ex-date, a fake
  gain on shorts, and could fake a break of the HL. Lab 1 used `split` only, which was fine for
  intraday trades. The 1-cent cost is applied to the adjusted price (adjustment factors in
  2016 to 2020 are 0.90 to 1.00, so cost is understated by at most about 10 percent of 1 cent).
- Keys come from `ALPACA_API_KEY` and `ALPACA_API_SECRET`. They are never printed, logged or
  written to disk. A check may print their lengths only.
- All timestamps go through one helper that forces integer nanoseconds (pandas 3 trap).

### 1.2 Session
- Regular session only: 09:30 to 16:00 America/New_York, from the NYSE calendar, including
  DST changes and early closes (13:00). Holidays have no bars.
- A 1-minute bar belongs to the session if its start is in [open, close). Pre-market and
  after-hours minutes are dropped.
- Minutes with no trade (rare for SPY and QQQ) are missing, not filled. A bar is built from
  whatever minutes exist inside it; bars with fewer than half their expected minutes are
  flagged and counted in the data report.

### 1.3 Bar building (all anchored at the session open, never spanning two sessions)
| Bar | Cut points on a full day | On a 13:00 early close |
| --- | --- | --- |
| 15m | 09:30, 09:45, ... 15:45 (26 bars) | 09:30 ... 12:45 (14 bars) |
| 1h  | 09:30, 10:30, ... 14:30, then 15:30 to 16:00 (a 30-minute last bar; 7 bars) | 09:30, 10:30, 11:30, 12:30 to 13:00 (4 bars) |
| 4h  | 09:30 to 13:30, then 13:30 to 16:00 (a 2.5-hour bar; 2 bars) | 09:30 to 13:00 (1 bar) |

- Every bar carries `end`, the moment it closes. A bar is usable only at or after its `end`.
- Short bars (the 15:30 1h bar, the 13:30 4h bar, early-close bars) are kept as normal bars and
  flagged `short_bar`.
- Swing pivots, ATR and trend run over the continuous bar series across sessions (yesterday's
  last bar is the bar before today's first bar).

### 1.4 ATR
- ATR(14) on 15m bars, Wilder smoothing, true range including the previous 15m close (so the
  first bar of a session includes the overnight gap). The value at a bar uses that bar and
  earlier bars only. Called `atr15` below; the value used for a trade is the one at the
  signal bar's close.
- ATR(14) on 1h bars is computed the same way, only for descriptive tags.

---

## 2. Swing pivots (confirmed only)

- Pivot length N (entry variant: N in {2, 3}; default 3). The same N is used on 1h and 4h
  **[Q2]**.
- Swing high at bar i: high[i] is strictly greater than the highs of the N bars before it and
  greater than or equal to the highs of the N bars after it (ties go to the first bar).
  Swing low mirrors it with lows.
- A pivot at bar i is **confirmed at the `end` of bar i+N** and is invisible before then.
  This is the only time-stamp any later rule may use.
- Confirmed pivots on each timeframe form one list in confirmation order. A high and a low can
  confirm on the same bar; both are kept.

## 3. Trend (per timeframe, 1h and 4h)

At any moment t, take the confirmed pivots on that timeframe known at t.
- **Uptrend**: the last two confirmed swing highs are rising (H_last > H_prev) AND the last
  two confirmed swing lows are rising (L_last > L_prev).
- **Downtrend**: both pairs falling (H_last < H_prev and L_last < L_prev).
- Otherwise: no trend.
- `trend_long(t)` = 1h uptrend AND 4h uptrend. `trend_short(t)` = 1h downtrend AND 4h
  downtrend.
- Ablation test (section 8): `trend_long` and `trend_short` are replaced by "always true".
  Every other rule is unchanged.

## 4. Levels for a long setup (shorts mirror, section 6)

All levels are evaluated at the close of each 15m bar t, from confirmed 1h pivots known at t.

- **HL** (invalidation) = price of the most recent confirmed 1h swing low.
- **Target T** = price of the most recent confirmed 1h swing high whose price is above the
  close of bar t. If the most recent confirmed swing high is below the close, look back
  through earlier confirmed swing highs, most recent first, and take the first one above the
  close. If there is none, there is no target and no long setup **[Q3]**.
  Descriptive count (owner request): a **Q3 skip** is logged when, in IDLE with the trend
  filter passing and HL known, there is no target, but a would-be support s exists (the highest
  broken confirmed 1h swing high with HL < s < previous close) and the bar arms it (previous
  close above s, low below s). Counts are reported per symbol, direction and entry variant.
  They are information only and change nothing.
- **Support S** = the highest price among confirmed 1h swing highs s such that:
  1. s is strictly between HL and T (HL < s < T);
  2. the pivot of s is earlier than the pivot of T;
  3. s has been **broken**: at least one 1h bar after the pivot of s closed above s, and that
     close is known at t.
  This is the "prior swing high that price broke above and is now retesting".
- Consolidation areas **[Q4]**: proposed default = NOT used; support comes from swing highs
  only. Reason: a mechanical "consolidation" needs at least two more free parameters (minimum
  bars and maximum width), and the top of a tight range is usually a 1h swing high with N = 2
  or 3 anyway. If the owner wants them, the proposed fixed definition is: a run of at least 4
  consecutive 1h bars whose (max high minus min low) is at most 1.0 x ATR(14, 1h) at the run's
  last bar, known at that bar's close; the run's max high becomes a candidate s under the same
  three conditions. It would be fixed, not a tested variant.
- The support "zone" is the single price S **[Q5]**. "Trades below the zone" means a 15m low
  below S; "closes above the zone" means a 15m close above S.

## 5. Long setup and entry (a state machine on 15m bars)

Rules version **v1.2** (owner detector review, 2026-12-07; see section 13). Changes from v1.1
are marked **[v1.2]**.

States: IDLE, DIP, ARMED, IN_TRADE. One position per symbol per direction at a time; signals
while in a trade are ignored **[Q6]**. Long and short run as separate, independent books.

At the close of each 15m bar t:

1. **Dip start.** In IDLE, if `trend_long(t)` is true, S, T and HL all exist, the previous 15m
   close was above S, and bar t's low is below S, a DIP starts with the current values
   (S, T, HL) recorded. (Price was above support and has now traded below it.) The 52-bar
   clock of Q8 starts here, on the first trade below S, as in v1.1.
2. **Arm [v1.2].** A DIP becomes ARMED at the close of the first bar (the dip-start bar
   included) whose low is at or below S - 1.0 x atr15 of that bar. Price must trade at least
   1.0 x ATR(14, 15m) below S before any trigger can count.
3. **Shallow dip ends [v1.2].** A DIP that has not armed returns to IDLE at the close of any
   bar that closes above S. A new dip then needs a close above S followed by a low below S
   (the dip-start rule).
4. **Cancel** a DIP or ARMED setup at bar t if any of these hold:
   - HL break, variant `wick`: low[t] < HL. Variant `close`: close[t] < HL. A touch
     (low = HL) never cancels. The `close` variant is the "slight undercut of the prior swing
     low is allowed" variant **[Q7]**.
   - `trend_long(t)` is false.
   - S or T, recomputed at t, differs from the recorded value (the structure changed). The
     machine returns to IDLE and may start a new dip on the same bar under the new values.
   - Expiry: no trigger within 52 15m bars (2 full sessions) of the dip start **[Q8]**. The
     dip-start bar counts as bar 1; the setup is cancelled at the close of the 53rd bar if it
     has not triggered.
   A new confirmed 1h swing low that leaves S and T unchanged just updates HL; it does not
   cancel.
5. **Trigger.** In ARMED (including the bar that armed it), if close[t] >= S + 0.15 x
   atr15[t], a long signal fires at the close of bar t **[Q9]**.
6. **Entry** at the open of the next 15m bar (the next session's 09:30 bar if t was the last
   bar of the day). Entry price = that open plus the per-side cost.
7. **Stop** = S - 1.0 x atr15[t]. **1R** = entry open - stop (dollars per share).
8. **Skip** the trade (logged, not counted, does not occupy the book) if: there is no next
   bar; the entry open is at or below the stop; the entry open is at or above T; or
   **[v1.2]** the target is less than 1.0R from the entry, that is
   (T - entry open) / (entry open - stop) < 1.0. Both sides of that ratio use the raw next
   open, before costs.

Order of checks on one bar: cancel checks on an existing DIP or ARMED setup; the dip-start
check (which can restart after a cancel); the HL-break check on a dip started on this bar; the
arm check; the shallow-dip check; the trigger check.

After any exit or skip the machine returns to IDLE. It can start a new dip on the same S only
after a 15m close above S followed by a new low below S.

Note on v1.2 rule 2: the arm depth (1.0 x atr15 below S) equals the stop distance (1.0 x
atr15 below S, using the ATR at the signal bar). So every armed setup has traded down to about
where its stop will be placed, and under the `wick` cancel variant an armed setup also needs
HL at least 1 ATR below S.

### 5.1 Episodes and effective sample size [v1.2, descriptive]
- An **episode** groups tradable signals of the same symbol and direction with the same
  support level S (the same 1h pivot price). The first such signal opens the episode; later
  signals on that S join it while their signal session is at most 2 sessions after the
  episode's first signal session (same session, next session, or the one after). A signal on
  that S more than 2 sessions later opens a new episode.
- A **cluster** joins episodes of the same direction across SPY and QQQ when their session
  spans overlap or lie within 2 sessions of each other, since the two ETFs move together.
- **Effective sample size** is reported three ways, all from counts only (no outcomes): the
  number of tradable signals, the number of episodes, and the number of clusters. The cluster
  count is the conservative figure. The outcome-based design effect comes with the block
  bootstrap in stage 4.

## 6. Shorts (exact mirror)

- Trend: 1h and 4h both in downtrend (lower highs and lower lows).
- **LH** (invalidation) = most recent confirmed 1h swing high.
- **Target** = most recent confirmed 1h swing low below the close.
- **Resistance R** = the lowest confirmed 1h swing low r with T < r < LH, pivot earlier than
  the target's pivot, and broken by a later 1h close below r.
- Arm: previous 15m close below R and bar high above R. Cancel on high > LH (wick) or
  close > LH (close), trend loss, changed levels, or expiry.
- Trigger: close <= R - 0.15 x atr15. Entry next open. Stop = R + 1.0 x atr15.

## 7. Exits (all variants share the stop and the time stop)

Stops and targets are resting orders. Their touches are checked on the 1-minute bars inside
each 15m bar, so the order of events within a 15m bar is known to the minute.
- Stop hit when a 1m low <= stop (long). Fill at the stop, or at the 1m open if that open is
  already beyond the stop (gap, including the overnight gap): the worse price.
- Target hit when a 1m high >= T. Fill at T, or at the 1m open if it opened above T.
- Stop and target in the same 1-minute bar: the stop is assumed to fill first.
- Close-based rules (trailing in B and C) fire on a 15m close and fill at the next 15m open.
- **Time stop [Q10]**: the trade is closed at the open of the 15m bar on the second trading
  day after entry whose start equals the entry bar's start time of day (for example, entry
  Mon 10:00 exits Wed 10:00 at the latest). If that session closes earlier, exit at that
  session's last 15m close. A trade cannot outlive the TRAIN window: it is closed at the last
  TRAIN bar close.

Variants:
- **A, fixed**: exit at T, the stop, or the time stop.
- **B, runner**: before T, as A without the target. Once a 1m high reaches T, the trail
  starts: from the 15m bar that touched T onward, if a 15m close is below the previous 15m
  bar's low, exit at the next 15m open. The original stop and the time stop stay active.
- **C, half and runner**: half the position exits at T (as A); the other half trails as B.
  Trade R = 0.5 x R(first half) + 0.5 x R(second half).
- **D, breakeven then target**: once a 1m high reaches entry + 1R, the stop moves to the entry
  price from the next minute on. Exit at T, the (moved) stop, or the time stop. If T is less
  than 1R away, D is identical to A for that trade.

## 8. Variants under test (pre-specified)

| Group | Swing N | HL cancel | Trend filter | Exit |
| --- | --- | --- | --- | --- |
| Entry E1 | 2 | wick | on | A |
| Entry E2 | 2 | close | on | A |
| Entry E3 | 3 | wick | on | A |
| Entry E4 = **default** | 3 | close | on | A |
| Exit B | 3 | close | on | B |
| Exit C | 3 | close | on | C |
| Exit D | 3 | close | on | D |
| Ablation | 3 | close | **off** | A |

Each row runs once for longs and once for shorts, pooled over SPY and QQQ. Buffer 0.15 x
atr15, stop 1.0 x atr15, ATR length 14 and the 2-day time stop are fixed, not tuned.

## 9. TEST lock
- TRAIN = 2016-01-04 to 2020-12-04. TEST = 2020-12-05 to 2026-12-04.
- The loader and the downloader refuse any bar after 2020-12-04 unless BOTH: the flag
  `--unlock-test` is passed, AND the SHA-256 of the frozen spec file
  (`results/frozen_spec.yaml`, written only after the owner picks a spec) matches the hash
  stored in `results/frozen_spec.sha256`.
- `results/test_ledger.json` records every TEST run; a second run for any spec is refused.
- Indicator warm-up for TEST would use TRAIN bars only as history, never as results.

## 10. Costs
- Base case: 1 cent per share per side (spread plus slippage), applied on entry and on every
  exit fill. Net R = (exit - entry - 2 x 0.01) / 1R for a long, with the per-half version for C.
- Break-even slippage per test: the per-side cost c* at which mean net R = 0, that is
  c* = mean(gross R) / (2 x mean(1 / 1R in dollars)). Reported in cents.

## 11. Tags (descriptive only, never filters)
- **Pullback depth** (long): leg low = the confirmed 1h swing low whose pivot is the last one
  before T's pivot; leg = T - leg low; pullback low = lowest 15m low from T's pivot bar through
  the signal bar; depth = (T - pullback low) / leg. Buckets: under 38, 38-50, 50-62, 62-79,
  79-100, over 100 percent. Shorts mirror. Missing leg low -> tag `none`.
- Weekday, time of day of the signal (15m slot and hour bucket), symbol, year.
- Distance to target in R at entry, atr15 in dollars, MFE and MAE in R, giveback = MFE minus
  exit R, hold time.
- Trend state at the signal (for the ablation: whether the trend filter would have passed).

## 12. Open questions for the owner (defaults apply unless changed)
| # | Question | Proposed default | Status |
| --- | --- | --- | --- |
| Q1 | Price adjustment | `all` (splits and dividends) because holds cross ex-dates | Accepted by owner 2026-12-07 |
| Q2 | Same swing N on 1h and 4h? | Yes, same N. (N = 3 on 4h means a 4h pivot confirms 1.5 sessions late.) | Accepted by owner 2026-12-07 |
| Q3 | No swing high above price (new highs) | No target, so no trade | Accepted by owner 2026-12-07 |
| Q4 | Consolidation areas as support | Not used; swing highs only | Accepted by owner 2026-12-07 |
| Q5 | Support zone width | A single price, S | Accepted by owner 2026-12-07 |
| Q6 | Overlapping signals | One open trade per symbol and direction; others ignored | Accepted by owner 2026-12-07 |
| Q7 | "Slight undercut of the prior swing low" | Same as the cancel-on-close variant; no separate allowance | Accepted by owner 2026-12-07 |
| Q8 | How long a setup may wait for its trigger | 2 sessions (52 15m bars) | Accepted by owner 2026-12-07 |
| Q9 | May the bar that dips below S also be the trigger? | Yes, if it closes at least the buffer above S | Accepted by owner 2026-12-07 |
| Q10 | Exact time stop | Same time of day, 2 trading days after entry | Accepted by owner 2026-12-07 |

## 13. Revision history
| Version | Date | Change | Performance numbers seen? |
| --- | --- | --- | --- |
| v1.0 | 2026-12-07 | First draft with Q1 to Q10 | No |
| v1.1 | 2026-12-07 | Owner accepted all Q defaults; Q3 skip count added | No |
| v1.2 | 2026-12-07 | Owner detector review: arm only after a 1.0 x atr15 dip below S; skip trades with target under 1.0R; episodes and effective sample size reported. Single values, no grids | No. Only signal counts and 12 charts that stop at the entry bar |

