# FBR: intraday failed-breakout reversal — prior-evidence check and strategy specification (for review)

Prepared on 2026-12-20 at the owner's request. Nothing has been frozen, implemented, counted or evaluated, and no data was accessed. HTC-A is unchanged.

## 1. Has this premise already been tested?

The premise: price breaks beyond a significant area, fails to establish acceptance, and shows renewed control back inside the prior range. The trade goes in the direction of the reclaim.

| Prior work | What it actually tested | Result | Same premise? |
|---|---|---|---|
| **Lab 1, Track R "key-area sweeps"** (`LESSONS.md`; TRAIN 2016–2020, 15m) | A concept-level sweep test at key areas, with the Lab 1 baseline geometry (about 1 ATR15 stop and target). It had no acceptance or control-shift definition and no range-interior destination. | **Best lead of Lab 1:** +0.111 ATR against baseline, positive in all 5 years, but negative after costs. It did not survive Holm correction. | **Partly.** It is the closest test, and its sign is supportive. It used a symmetric small-target geometry, the cost-dominated design that failed everywhere at 15m. |
| **Area rejections and fades:** V2 family C, ASRM, MPO early rejection, H1 range fade, Lab 5 touch tests | A touch into an untested zone followed by a rejection close. Price never breaks and fails beyond the level. | V2-C had too few trades or lost money. MPO lost −0.17 to −0.20R, with intervals below 0. H1 was infeasible (1 setup). Lab 5 B01 was −0.084R, inconclusive. | **No.** These are fades at an area that holds, not trapped breakouts. They are a warning about intraday fades in general. |
| **B1 D5 diagnostic** (`b1v3/D5_EVALUATION_REPORT.md`) | Long entries on 5m breakouts that never got 15m confirmation | 133 unconfirmed breakouts lost **−72.0R** as long trades (about −0.54R each). | **No, but relevant.** It shows that failed upside breakouts moved against the breakout. It was measured from the breakout price, and a reversal entry was never traded. |
| **Strategy V2 counts** | 2,995 breakout opportunities ended as "failed breakout" without an entry | Never traded | **No.** These failures were recorded but not exploited. |
| **Lab 5 A2** | Owner's open fades and sweeps | Not modelled: only 4 examples | **No.** |

**Conclusion.** The specific premise has **not** been adequately tested. Lab 1's sweep result is the only direct precedent, and it was a positive-before-costs lead, not a failure of the premise. FBR differs from it materially in four ways:
- it requires a confirmed failure of acceptance and a control shift;
- the stop sits at the excursion extreme, giving a small structural risk;
- the target is a destination inside the range, at least 1.5R away;
- it uses intraday areas that every trader watches.

Two existing cautions carry over:
- Fades at areas that hold have lost money. FBR must not degenerate into touch fades, so it requires a real break first.
- Costs decide marginal intraday designs, so risk is floored.

## 2. Areas

Only two objective areas are used, per instrument and session:

| Area | Upper level | Lower level | Used when |
|---|---|---|---|
| Prior-day range | PDH | PDL | the session opened inside it (open < PDH for upside breaks, open > PDL for downside breaks). A break that happened in the overnight gap is a different premise and is excluded. |
| Opening range | ORH (09:30–10:00 high) | ORL | from 10:00 |

## 3. Recognition (5m bars; bearish case shown, bullish is the exact mirror)

A **failed upside break** of a level X (PDH or ORH) leads to a short.

| Step | Rule |
|---|---|
| Break | A 5m bar's high reaches ≥ X + 0.05 ATR_d. This is the first break bar of the episode. |
| Acceptance (no setup) | Two consecutive 5m closes above X. The break is accepted and X is retired for the session. |
| Excursion extreme E | The highest high from the first break bar up to the trigger |
| Control shift (trigger) | A 5m close below X **and** below the low of the bar that made E, within 12 bars (60 minutes) of the first break bar. Otherwise the episode expires and X is retired. |
| Window | Trigger bar closes between 10:05 and 15:00 (12:30 on early-close days) |
| Entry | Next 1m open − $0.02 (short) |
| Structural stop | E + 0.05 ATR_d. Never tightened. |
| Risk band | 0.15 ≤ risk / ATR_d ≤ 0.50, at the fill. Below the band costs dominate. Outside it there is no trade, and the stop is never adjusted to fit. |

A failed **downside** break of PDL or ORL leads to a long. Every rule is mirrored.

## 4. Profit destination

- **Range destination:**
  - for PDH or PDL failures, the prior-day midpoint (PDH + PDL) / 2;
  - for ORH or ORL failures, the opposite opening-range boundary.
- **First obstacle rule.** If another area level (PDH, PDL, ORH or ORL) lies between the fill and the range destination, the nearest such level is the target instead.
- **Room.** The target must be at least 1.5R from the fill. Otherwise there is no trade, and the setup never skips to a farther level.
- **Intraday reachability.** The move from the fill to the target must be ≤ 0.60 ATR_d.
- **Fill.** The target is a limit order that needs a $0.01 trade-through.

## 5. Management and exit

- Full position. No partial exit, no breakeven, no mechanical trailing.
- **Structural stop adjustment** (as in DSC §13). For a short, the stop moves only to a confirmed 15m swing high (1/1) formed after entry, and only once a later 15m bar closes below the lowest low from the entry bar through that swing high. The new stop is that high + 0.05 ATR_d, and it never moves against the trade. Ordinary pullbacks without a new closing extreme leave the stop where it is.
- **Exits:** stop (stop-first on ambiguous minutes, gap-through at the open), target, or time exit at 15:55 (12:55 on early-close days).
- **Costs:** the frozen execution contract (stressed $0.04 round trip, $0.02 slippage on market orders).

## 6. Opportunities and positions

- **One opportunity per level, per session and direction.** After it triggers, whatever the result, or after it is accepted or expires, the level is retired for the session. A failed setup is never re-entered.
- **One position per instrument.** A trigger that occurs while a position is open is recorded and consumed. There is no daily cap otherwise.
- **Directions.** Bullish setups (failed breakdowns, trading long, with the drift) and bearish setups (failed upside breaks, trading short) are reported separately.

## 7. Exclusions

The following sessions are excluded:
- sessions reserved by the replay exclusion;
- recorded discontinuities;
- sessions with incomplete 1m-derived 5m bars;
- the first 20 sessions of data (ATR warm-up).

## 8. Objectives and evaluation plan (on approval only)

- **Objectives (portfolio book, stressed costs):** win ≥ 50% (65–75% preferred); expectancy ≥ +0.30R; PF ≥ 1.75; DD ≤ 15R; at least 5 of 6 years positive with none below −3R; positive without the top 5 trades; bootstrap lower bound > 0; at least +0.10R over a matched control; at least 15 trades per year.
- **Data and sequence:** the existing local SPY/QQQ 1m data, 2016–2021, development only.
  1. Implement, verify and freeze.
  2. Outcome-blind feasibility: at least 150 executable setups and at least 15 per year.
  3. A single evaluation.
  4. 2022–2024 only after a development verdict.

  No other data is used.
- **Reported:** bull and bear separately; prior-day against opening-range areas (descriptive); target-hit rate; MFE and MAE; time-exit share; results with and without the HTC daily context (descriptive only, not a filter).
- **Control:** random entries with the same instrument, year, direction, entry hour and R geometry.

## 9. Fixed constants (stated before any count; not fitted)

| Constant | Value |
|---|---|
| Break excursion | 0.05 ATR_d |
| Acceptance | 2 consecutive 5m closes beyond |
| Failure window | 12 bars (60 minutes) |
| Stop buffer | 0.05 ATR_d |
| Risk band | 0.15–0.50 ATR_d |
| Minimum room | 1.5R |
| Reachability | ≤ 0.60 ATR_d |
| Trigger window | 10:05–15:00 |
| Time exit | 15:55 |
| Recognition bars | 5m |
| Stop-adjustment bars | 15m (1/1 fractals) |

## 10. Main risks, stated in advance

- **Shorts.** Shorts have lost in every intraday implementation because of upward drift, so the bearish half carries that prior.
- **Overlap with failed fades.** If the break requirement is too small, FBR overlaps the touch-fade families that lost money. 0.05 ATR_d plus a confirmed control shift is the guard against that.
- **Frequency is not yet known.** DSC failed on frequency, and FBR should have far more candidates, because prior-day and opening-range breaks occur on most sessions. The outcome-blind gate will show whether it does.
- **Win rate.** With targets of at least 1.5R, a 65–75% win rate is unlikely. The 50% minimum and PF ≥ 1.75 are the binding tests.

## 11. Pre-freeze corrections (owner directive 2026-12-20; these supersede §3, §4, §6 and §9 where they differ)

The directive kept the premise (genuine failed breaks of significant prior-day and opening-range boundaries, observable 5m failure and control, natural structural invalidation, realistic intraday destinations, both directions, one entry per distinct opportunity, one position per instrument, simple structural management, the frozen execution contract). It asked for the following to be resolved before freezing.

**11.1 Reconciled geometry.** The §3 risk band (0.15–0.50 ATR_d), the 1.5R minimum room and the fixed 0.60 ATR_d reach conflicted: a stop at the natural excursion extreme with a wide range destination was frequently too wide for the band, and a narrow one too close for the reach. Replaced by:
- **risk floor only:** risk ≥ 0.10 ATR_d **and** the stressed round-trip cost ≤ 10% of risk (risk ≥ $0.40); no upper risk cap, because the stop is the natural invalidation and wide risk already fails the room/reach checks on its own;
- **room:** the first significant obstacle must be ≥ 1.5R from the fill;
- **reachability scaled to the time left:** target distance ≤ ATR_d · sqrt(minutes from the fill to the time exit / 390).
The stop is never moved to satisfy any of these.

**11.2 Destinations.** Significant obstacles above the fill (long form): PDH, PDL, prior-day midpoint, the session high so far, and ORH/ORL once the opening range is complete. The first obstacle is never bypassed (room_fail if inside 1.5R). Between 1.5R and that obstacle, the target may be a causally confirmed internal destination: a 15m 1/1 swing high of the session whose confirming bar closed at or before the trigger. The target is the nearest admissible destination.

**11.3 No confirmation delay.** The trigger is the first 5m close back inside the outermost broken level with a directional body (close above open for a long), evaluated from the break bar on. The §3 extra condition (close beyond the low/high of the extreme bar) is removed: it delayed entry, often until most of the return move was gone. Room and reachability are recomputed at the actual fill, so late entries fail naturally rather than by a fixed timeout.

**11.4 Distinct opportunities.** One episode per break: it starts at the first break of any available level and collects every level broken while it is open (e.g. PDL and ORL close together). Its reference is the outermost broken level; its extreme E is the furthest excursion. Whatever ends the episode (trigger in or out of window, acceptance, expiry) retires all of its levels for the session, so overlapping levels give one opportunity and a failed setup is never re-entered.

**11.5 Causality and execution.** Decisions at the 5m close using closed bars only; market order at the next 1m open + $0.02; cancelled if that open is at or beyond the stop; all qualification checks at the fill; the frozen contract for exits. Prior-day levels are used only if the session opened inside the prior range. Trigger window: trigger bar end 09:45–15:00 (early close: to 12:30); OR levels only from bars starting at or after 10:00.

**11.6 Complementary diagnostics (recorded only).** Relative volume, SPY/QQQ relative strength since the open, daily structure, 5m EMA9/EMA20 and daily EMA20 context. They are never entry requirements or configurations; the evaluation reports whether they carry incremental information for possible future setup grading.

**11.7 Evaluation additions.** A management-free directional-advantage test (forward moves after the executable entry against random entries), gross/base/stressed books, and the categories of the critical review (design, implementation, execution, management, insufficient directional advantage).

**11.8 Disclosure.** During implementation, one smoke run printed outcome-blind status counts for SPY only (bull: 363 triggers, 51 entry_ok; bear: 239 triggers, 42 entry_ok; the rest risk_floor/room/reach fails). No exit, R or P&L was computed, and nothing was changed after it.

Constants are in `fbr_contract.json`; the feasibility gate (≥ 150 executable setups, ≥ 15 per year) and the §8 objectives are unchanged.

**11.9 Implementation and verification before the freeze.** `fbr.py`, `fbr_eval.py`, `fbr_verify.py`, `test_fbr.py` (19 synthetic tests), `fbr_contract.json`. A pre-freeze causality fix: the opening range is computed only from bars that already exist and is recorded only once it is complete. Before the fix, a PD trigger before 10:00 carried OR values in its record, although no decision used them. Real-data verification (`evidence/verify/verification.json`, outcome-blind): 1,157 triggers, prefix invariance 1,157/1,157, stop identity, distinct opportunities and causality with zero violations. The evaluation code paths were dry-run on synthetic data only. Frozen by `fbr_freeze.sha256` before any feasibility count or outcome.
