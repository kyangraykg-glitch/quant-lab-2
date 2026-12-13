# B1 V3 Phase 2: breakout-only management, profit capture and holding period (frozen before outcomes)

Owner directive: "B1 V3 — Breakout-Only Strategy and Phase 2 Authorization". Foundation: the focused cycle (`7c91b95`).

**Data and scope**
- Development SPY/QQQ, 2016–2021.
- Reserved-session entry masks, long only.
- Corrected execution contract and capped entry.
- Portfolio rules unchanged: 1 position per instrument, 2 in total.

**Not accessed:** restricted validation, 2022–2024 or holdout data. The 4-session holding needs no data past 2021, because the existing entry mask already excludes the final three sessions of 2021. Holds may run through reserved sessions, as the 3-session baseline already does. Reserved sessions are masked for entries only.

## 1. Active strategy and pre-freeze review

### 1.1 Breakout only
- Continuation (setup B) is disabled in the active strategy: no recognition, no authorization, no execution.
  - `phase2.ACTIVE_SETUPS = ("A",)`.
  - Only `b1v2.intents_a` intents are replayed.
- All continuation code (`b1v2`, `cont.py`, `stage1.py`) and its evidence stay unchanged for reference. No further continuation research.
- **Kept unchanged:**
  - 4H/1H context;
  - original 15m breakout recognition and entry;
  - areas and trendlines;
  - the 5/9/20 EMA framework;
  - the original structural stop (I − 0.05·ATR15);
  - the capped plan;
  - consistent planned risk.
- **Entries:** A0 is the primary benchmark. A2 (room rejection removed) is a secondary comparison only. The 5m entries (E5, A1) are rejected.

### 1.2 Previous management and partial-profit experiments (reviewed)

| Experiment | Result | Lesson applied here |
|---|---|---|
| ASPS Strategy A (2026-12-10): 50% TP1 at the next area, structural runner | TP1 partial negative in both books; failed 8 of 9 gates | Entries were weak. Here, entries are fixed (A0), so only management changes. |
| MPO (2026-12-10): policy A full structural, B 50% +1R / runner, C pressure exit, on identical fills | All negative; B − A not significant | A partial cannot rescue a negative entry. Profit capture is judged on paired, identical fills. |
| B1 V3 Stage 1 (continuation): M2 1H protection | Identical to M1, because the protected low was always below the stop | Checked first for breakouts (§1.3): the same holds at entry. |
| Revised breakout spec (rev2–4) | "Destination" (nearest significant area) defined for room only, never a target | TP2 reuses the same decision-time area inventory, as a destination. |
| Phase 1 S1T0 diagnostic | Wider S1 stop plus the original absolute target: +5.80 R, 59.3% win, average win +0.84 R | The win-rate gain came from a target closer in R, not from a better stop. Stops are **not** widened here. The lesson for profit capture is that TP prices must stay explicit in price, not re-derived from a changed risk. TP1 is the original planned price (anchor + ρ); TP2 is an area price, not a multiple of R. |

### 1.3 Outcome-blind structure review
Produced by `phase2_structure.py`; output in `evidence/phase2_review/structure.txt`. It reads only the entry and plan columns.

| Measure | A0 setup fills (153) | A2-only setup fills (100) |
|---|---|---|
| Credible TP2 exists | 111 (73%) | 86 |
| TP2 distance from the fill, quartiles | 1.34 / 1.90 / 2.99 R | 1.28 / 1.61 / 2.37 R |
| Significant area inside the planned 1R (the room-rule area) | — | 99 of 100, median 0.33 R from the fill |
| Bullish 1H protection above the stop at entry | **0** (median protected price 10 ATR below the stop) | **0** |

**Consequence for the management test**
- At entry, genuine 1H invalidation is always beyond the stop. The stop therefore remains the binding exit.
- The 1H exit can only fire through protection newly assigned during the hold.
- In practice, the management arm tests the owner's principle of allowing normal lower-timeframe corrections: it removes the 15m EMA exit, with the 1H thesis exit kept. The count of 1H exits that actually fire is reported.

## 2. Exact rules

Every arm uses identical setup-book entries (A0 intents): fill, stop, ρ and TP1.

Exits use the frozen `model.evaluate_exit` unchanged:
- stop (with stop priority inside a minute), adverse stop gaps;
- conservative target fills (+$0.01 trade-through; gaps capped at the target);
- a discretionary −1 signal exiting at the next open after 1 minute of latency, less $0.02;
- a scheduled exit 5 minutes before the close of the last permitted session.

Each arm only changes the inputs:
- the signal array;
- the session count;
- the target, per leg.

### Factors

| Factor | Level 0 (original) | Level 1 |
|---|---|---|
| **Management** | `ema`: frozen 15m `al15` opposing-alignment exit | `h1`: −1 only at the 15m bar whose close equals a 1H close at which the bullish 1H protected structure is invalidated. This is `sss.structure.track` on B1's 1H bars and frozen 1H major swings (Stage 1 M2, unchanged). |
| **Profit capture** | Full position exits at TP1 = the planned target (anchor + ρ) | See below |
| **Holding** | 3 sessions | 4 sessions (entry session = day 1); scheduled exit 5 minutes before the 4th session's close |

**Management level 1 details**
- Protection assigned during the hold counts.
- No 15m EMA exit. Normal lower-timeframe corrections do not exit.

**Profit-capture level 1 details**
- **Split:** 50% at TP1. The other 50% is a runner with a limit at TP2.
- **Shared exits:** both halves keep the same stop, the same management signal and the same deadline.
- **Not allowed:** no break-even, no trailing, no stop change.
- **When TP2 is missing:** if no credible TP2 exists, the whole position uses TP1 (single target).

### TP2: the next credible structural destination, fixed before entry
TP2 is the near (lower) edge of the nearest **significant** area (strength ≥ 2) whose near edge lies **above TP1**. It is taken from the frozen decision-time area inventory `X["zones"][jd]`, the one the room rule uses:
- 1H/4H major swings, previous day, previous week;
- merged at 0.25 ATR;
- nearest 6 per side, live areas only.

TP2 is determined in `plan_for` from decision-time information alone and recorded in every order and trade. It has no R multiple, distance cap or fixed runner target. When no such area exists, there is a single target.

### Accounting
- Trade R = 0.5·R(TP1 half) + 0.5·R(runner half). This equals R at the blended exit price.
- Total initial risk is unchanged: same shares, same stop.
- Costs are per share, so the stressed round-trip cost is unchanged. In R: −$0.04/ρ.
- In the portfolio, a position occupies capacity until its last half exits.

### Arms
All arms run on identical A0 setup-book entries.

| Arm | Management | Profit capture | Sessions | Role |
|---|---|---|---|---|
| **G0** | ema | full TP1 | 3 | baseline; must reproduce the A0 ledgers exactly |
| **M** | h1 | full TP1 | 3 | management factor test |
| **T** | ema | 50/50 TP1/TP2 | 3 | profit-capture factor test |
| **H** | ema | full TP1 | 4 | holding factor test |
| MT, MH, TH, **MTH** | — | — | — | descriptive factorial cells for interactions; MTH is the planned full thesis set. No decision rests on them. |

### Combination
- **C\*** = G0 with each factor set to level 1 when its one-factor test is at least directionally supported. If no factor is supported, C\* = G0 and no combined arm exists.
- C\* is evaluated chronologically under the portfolio constraints:
  - on A0 entries vs the A0 portfolio (primary);
  - on A2 entries vs the A2 portfolio and vs C\* on A0 (secondary).
- MTH is also run in the portfolio book, descriptively.

## 3. Acceptance criteria (frozen; the Phase 1 §4 classes)

**One-factor tests**
- Setup book, paired on identical entries: Δ = difference of weekly net-R sums (stressed), against G0.
- 95% CI from a bootstrap of weeks: 2,000 resamples, seed 7.

| Class | Conditions |
|---|---|
| Supported | Δ > 0, CI lower bound > 0, and expectancy ≥ G0's |
| Directionally supported | Δ > 0 and expectancy ≥ G0's, with the CI including 0 |
| Not supported | otherwise |

**Combination**
- Same classes, portfolio book, C\* vs A0.
- Also reported as flags, without promoting anything:
  - realized drawdown not deeper than A0's;
  - both instruments with net R ≥ 0;
  - number of positive years vs A0.

No strategy is promoted, and nothing proceeds to live trading.

## 4. Measurements (every arm, setup and portfolio books where run)

**Per arm**
- Win rate; TP1 attainment; TP2 attainment.
- Average winner and loser; gross, base and stressed expectancy; PF; net R.
- Runner contribution: 0.5·Σ(runner R − TP1-half R).
- Exit distribution per leg; count of 1H invalidation exits.
- Premature exits, ex-post: a leg exited by a signal or the deadline, after which price traded through that leg's target before the stop within 4 sessions of entry.
- Stop-outs later followed by TP1 (ex-post).
- Profit giveback: MFE (capped at the achieved target) − realized R, for trades with MFE ≥ 1 R.
- MFE/MAE; hold time; overnight results and gap exposure.
- Realized and marked drawdown; by year and by instrument.

**Paired transitions:** per factor, the outcome changes against G0 on identical entries.

**Area diagnostic (ex-post, descriptive)**
- A2-only trades: share whose price reached the inside-1R area edge, and share that reached TP1.
- All trades with a TP2: share that reached TP2.
- This is how the question "should areas inform targets rather than reject" is answered here. No new target arm is added.

**Ledgers:** trades (with leg columns) and orders per arm and book; charts of equity and of example runner trades.

## 5. Verification

- G0 reproduces the Phase 1 A0 setup and portfolio ledgers. A2 G0 reproduces the focused A2 ledgers.
- All setup-book arms have identical entries: instrument, opp, e, fill, stop, target.
- TP2 > TP1, and TP2 equals `tp2_for` on `zones[jd]`, with the jd bar closed at or before the decision.
- Every `h1` signal exit coincides with a 1H invalidation close after the fill.
- Tracker prefix invariance: Stage 1 check, 3 cuts per instrument.
- Deadlines: no exit after the permitted session's scheduled minute; 4-session exits are within data.
- Synthetic tests for TP2 selection and leg accounting.
- Independent critical audit after testing.
