# Lab 5 official replay: fitting-half review (Q81 step 1)

> **Redacted 2026-12-09 (protocol deviation PD1).** An earlier version of this file named the episodes in this half. They are removed here; the earlier version remains in the Git history and is not rewritten. Redaction does not restore the owner's blinding (see docs/lab5_replay_defects.md, PD1).

The owner approved this review on 2026-12-09, after all 20 official logs were stored.

Order of work (Q81):
1. This review covers the 10 fitting-half episodes only.
2. Candidate rules are written from this review and frozen with a hash.
3. Only then are the 10 held-out logs read, once, for the agreement evaluation.
4. A descriptive summary of all 20 episodes follows. It cannot change the frozen rules.

No held-out log was opened for this review. The held-out logs were seen only when they were received and checked for integrity. The test that guards this is `tests/test_lab5_replay_fit_review.py`.

Source and units:
- **Script:** `scripts/lab5_replay_fit_review.py`. Full output: `results/lab5_replay_fit_review.json`.
- **Prices** are on the episode scale, where the first price is 100. No date, symbol or identity was read.
- **Distances** are in ATR15 at the moment of the decision.
- **Results** are in R, where R is the gap between the fill and the stop.

**Sample size.** There are 10 episodes and 12 orders. Every figure below is anecdotal and has no inferential weight.

**Fitting half:** 10 episodes (identities withheld).

## How decisions were made

- **Checkpoints.** Of 120 checkpoints, the owner answered 14. "Play to end" passed the other 106.
- **When orders were placed.** 8 of the 12 orders were placed outside any checkpoint: 5 at the very start (D1 09:30) and 3 later on day 1. The usual pattern was one order at or near the open, then "Play to end".
- **Waiting.** Episodes without an early order show a few waits first, such as "waiting to hit key area". The order followed on day 1 (4 episodes).
- **Order types.** 6 stop orders, 4 limit orders and 2 market orders.
- **Direction.** 8 long and 4 short.
- **Drawings.** Mostly 4h horizontal lines, with 5 zones and 4 trendlines. 5 drawings were made on 1h; none on 5m or 15m.
- **Stated contexts.** Range breakout, continuation, potential reversal and countertrend correction.
- **Stated entry types.** Close beyond structure, break and retest, and "other".

## Plans

- **Typical stop and target:** median stop 6.0 ATR15, median target 9.7 ATR15, median planned reward to risk 1.8.
- **Wide stops.** Stops are wide for an intraday chart, ranging from 2.7 to 17.3 ATR15. They sit near drawn 4h levels in some trades, but not consistently.
- **Inverted plans.** Four intraday orders had a target closer than the stop, with planned reward to risk 0.31 to 0.57.
- **"Intraday" positions held overnight.** "Intraday" is only a label; the tool doesn't close the position at the session end. Four of the five positions labelled intraday that filled were held for 2 to 3 sessions under "Play to end".

## Outcomes

Of the 12 orders:
- **Unfilled:** 3.
- **Filled:** 9.

How the 9 filled orders ended:

| Ending | Orders | Results |
|---|---|---|
| Target | 3 | +1.73R, +0.31R, and 0.0R for the D4 order (see below) |
| Stop | 2 | −1.0R each |
| Manual exit | 1 | +0.42R |
| Still open at the episode end, valued at the last close | 3 | +0.72R, −0.24R, −0.46R |

The sum is +0.48R over 9 filled orders. Not every trade in this half lost.

**The D4 order.** It was a market order whose target was below its fill, so it closed at once at 0.0R. It is flagged in the output and should be treated as a tool artefact, not a decision outcome.

Excursions while each position was open (from 1m bars):
- median best point (MFE): +0.51R;
- median worst point (MAE): −0.40R.

## For the rule writing (step 2)

These are the patterns a candidate rule will need to reproduce. They are descriptions, not recommendations:
- one early order per episode, mostly at the open;
- 4h horizontal levels as the main structure;
- stop orders for breakouts and limit orders for retests or pullbacks;
- wide stops tied to 4h structure;
- an occasional inverted reward to risk on intraday orders.

The fitting half supports little more than these descriptions. Anything finer, such as a rule for when the owner waits instead of entering, rests on 14 answered checkpoints.
