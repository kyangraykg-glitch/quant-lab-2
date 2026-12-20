# HCR: Higher-timeframe Correction Recovery (intraday): strategy specification for review

- **Status:** proposal for owner review. Nothing is implemented, frozen or evaluated, and no data was read to prepare it.
- **Sources:** existing records only. HTC/HTC2, DSC, FBR, B1, APv1, SSS, the continuation and lab reports, and `PROJECT_STATUS.md`.
- **Instruments:** SPY and QQQ.
- **Directions:** bullish and bearish, reported separately.
- **Holding period:** intraday; the position is flat by the close.

## 1. The strategy in one paragraph

HCR trades only while the **daily** chart shows an established trend that is in a **meaningful daily correction**. This is HTC-A's frozen context, used unchanged. Inside such a session, it waits for the session's own **structural correction**, one deep enough to matter at daily scale (≥ 0.40 ATR_d from the session high). It buys when a **5-minute close retakes the correction's latest 15-minute lower high**, the observable sign that buyers have regained control.
- The stop goes below the correction low: its natural invalidation.
- Half the position is taken at the **first realistic destination**: the nearest significant level, at most the correction's origin (the session high).
- The rest is held toward the next **higher-timeframe destination** under a structural stop, and is closed by the session end.
- The bearish case is the exact mirror, in daily downtrends undergoing a daily rally correction.

## 2. Evidence base: what the project has established

| # | Finding | Source |
|---|---|---|
| E1 | The daily trend plus meaningful-correction context is the **only** configuration in the programme with objective-level results on SPY/QQQ in both periods: +0.65R, PF 2.25 (2016–2021); +0.88R, PF 2.72 (2022–2024); +0.56R over matched control. | HTC2 |
| E2 | Inside that context, the **intraday** part of HTC-A's trades was positive in both periods: +0.14R per trade (2016–2021) and +0.49R (2022–2024), with the rest overnight. No other source in the programme shows positive intraday directional value. | HTC2 `results.json` |
| E3 | Intraday context taken from intraday EMA or 1h structure, or no context at all, never tilted outcomes. The excursion race stayed near 50/50 (AUC 0.49–0.55). Every implementation built on it was negative before costs. | Labs 2–6, playbook review, B1, APv1 (gross −0.071R), SSS (gross −0.050R), MPO, continuation_a (setup −0.020R), FBR (gross −0.09R) |
| E4 | At a prior-high-type target, the hit rate equals geometry: about 1/(1 + room). A partial at the first destination sets the win rate (HTC-A: every trade that reached H won). The value came from **continuation beyond** the first destination: the runner earned +1.17R when T1 was reached. | HTC v1, HTC2 A vs B |
| E5 | Stacking context layers (session momentum, held opening range, daily-reference targets with a fixed reach) made DSC infeasible: 6 setups in 6 years. | DSC |
| E6 | A fixed-dollar cost-share risk floor makes frequency regime-dependent: it removed 60–96% of 2016–2017 triggers and none in 2022–2024. | FBR |
| E7 | Stops of about 0.17 ATR_d below a few-minute excursion are noise-dominated. Area touches, area strength and EMA alignment carry no stable information; their effects flip sign between periods. | FBR, HTC tags, B1, Labs |
| E8 | Shorts lost wherever they fought the daily drift. The bearish case has no positive evidence yet; HTC never traded it. | Labs, B1, FBR, DSC |
| E9 | **Contrary evidence:** in FBR, daily-structure alignment was −0.32R worse than opposition in 2016–2021 and +0.41R better in 2022–2024. Daily context does not automatically help an arbitrary intraday entry. | FBR |

**Design consequence.** The direction must come from the daily layer (E1–E3), not from intraday indicators. The intraday layer only has to locate and time an entry, with risk and destinations at a scale costs cannot swamp (E6, E7). The design must stay lean enough to trade (E5), and it must be built for continuation after renewed control, not for a high-probability race to a nearby level (E4).

## 3. Definitions (all causal; long form; the bearish case mirrors every price)

| Term | Definition |
|---|---|
| Bars | Regular-session 1m bars aggregated to 5m and 15m bars, anchored at 09:30 (XNYS calendar, early closes), plus daily bars. A bar is usable only after it ends. |
| ATR_d | Wilder ATR(14) of daily bars, as of the last completed session |
| Daily swings | HTC's 2/2 daily fractals, confirmed when bar i+2 has closed. SH1/SH0 and SL1/SL0 are the two most recent confirmed swing highs and lows. |
| Daily H and L_d | HTC-A definitions: H = highest high since SL1's bar; L_d = lowest low since H |
| **Daily context** (prior close) | Same as HTC-A, all at the prior close: D1 (SH1 > SH0 and SL1 > SL0); C1 (H − L_d ≥ 1.0 ATR_d); C2 (no daily close below SL1 since H); C3 (H formed 1–20 sessions earlier). The context ends at the first daily close above H (correction complete), a close below SL1, or age > 20. Bearish: the exact mirror. If both contexts hold, the session is not traded. |
| Session high P | Highest high of the session's completed 5m bars, updated as bars complete. A new P starts a new intraday correction. |
| Correction low Lc | Lowest low after P's bar, over completed bars |
| Intraday correction | Genuine when P − Lc ≥ **0.40 ATR_d**. This is about half a typical SPY/QQQ session range: a daily-scale move, not 5-minute noise. |
| K | The most recent confirmed 15m swing high (1/1, confirmed when the next 15m bar has closed) formed after P's bar, with K < P: the correction's latest lower high |
| Significant levels | P; prior-day high and low (PDH, PDL); opening-range high and low (first 30 minutes; usable from 10:00); daily H. These are the obstacles and destinations. |
| Reach | ATR_d × sqrt(minutes from the fill to the time exit / 390): realistic remaining movement for the session (as in FBR §11) |

## 4. Opportunity recognition and entry qualification

| Step | Rule | Why |
|---|---|---|
| R0 Context | The daily context (§3) holds at the prior close. It sets the only allowed direction for the session. | E1–E3: the only demonstrated directional layer |
| R1 Correction | A genuine intraday correction exists: P − Lc ≥ 0.40 ATR_d, and K exists | A daily-scale correction, not fluctuation (E7). K is the structure whose break shows renewed control. |
| R2 Trigger | **The first completed 5m bar that closes above K** after the correction became genuine. Structure is read on 15m; timing on 5m, so the entry comes early in the recovery. | Renewed directional control. The 5m close avoids the confirmation lag that consumed HTC's room at 1h (HTC v1) and DSC's at 15m. |
| R3 Window | The trigger bar ends between 10:00 and 15:00 (early close: 12:30) | Leaves an opening range and remaining session time. Late triggers fail reach naturally (R6). |
| R4 Risk | Stop = Lc − 0.05 ATR_d. Risk (fill − stop) ≥ 0.15 ATR_d. No dollar floor and no upper cap. | Natural invalidation. The ATR floor rejects degenerate noise stops without making frequency depend on price level (E6). Costs are charged in full in R and reported by year. |
| R5 Room | T1 (§6) is at least **1.0R** above the fill. The first significant obstacle is never bypassed. | HTC-A's room rule: it makes the partial plus structural stop non-negative after T1, before costs |
| R6 Reach | T1 − fill ≤ reach | The first destination must be reachable within the session |
| R7 Single use | One trigger per intraday correction, whether traded, failed or out of window. A new opportunity needs a new session high P (bearish: a new low). One open position per instrument; a trigger during an open position is consumed. | One entry per distinct opportunity; no repeated entries into the same failed setup |

There are no EMA, volume, area-confluence, session-momentum or opening-range gates.

## 5. Execution

- **Entry:** decision at the trigger bar's close; market order at the next 1m open + $0.02.
- **Recheck at the fill:** every check (R4–R6, and T1/T2) is recomputed at the actual fill.
- **Cancellations:**
  - if the next 1m open is at or below the stop, or at or above T1;
  - if no entry minute exists before the time exit.
- **Exits** follow the frozen execution contract:
  - stop-first on an ambiguous minute;
  - gap-through stop at the open − $0.02;
  - limit targets need a $0.01 trade-through, also on a gap open;
  - time exit at the open of the minute five minutes before the close, − $0.02;
  - stressed round-trip cost $0.04 (base $0.02).
- **Sizing:** 1R = fill − stop. Results are in R.

## 6. Profit destinations and position management

| Element | Rule | Why |
|---|---|---|
| T1 | 50% at the **nearest significant level above the fill**, at most P (the correction origin). Candidate levels are P, ORH/ORL, PDH/PDL and daily H, whichever lies between the fill and P. | A realistic first destination that is never bypassed. The partial sets the win rate (E4, HTC-A). |
| T2 (runner) | The next significant level above T1 (PDH, daily H, or P if T1 < P), if it lies within reach of the fill. Otherwise the runner has no limit and ends by stop or time exit. | Captures continuation after renewed control, where HTC's value came from (E4), without a premature exit at an arbitrary multiple |
| Stop before T1 | The structural stop (Lc − 0.05 ATR_d), unchanged | No artificial tightening |
| Stop after T1 | The runner keeps the structural stop. It moves only to a **confirmed 15m higher low** formed after entry, once a later 15m bar closes above the highest high since entry through that low. The new stop is that low − 0.05 ATR_d, and it never moves down. No breakeven rule and no mechanical trailing. | Accommodates ordinary corrections (HTC-A / DSC §13 principle). With room ≥ 1R, the trade cannot lose after T1, before costs and gaps. |
| Time exit | Everything still open at the time exit | Intraday strategy |

## 7. No-trade conditions

- No daily context, a conflicting context, or the context ended.
- Reserved replay sessions, incomplete sessions, and the first 60 sessions of data, so the daily swings and ATR can form.
- No genuine correction (depth < 0.40 ATR_d), or no K.
- Trigger outside the window.
- Risk < 0.15 ATR_d.
- T1 inside 1.0R; T1 beyond reach.
- Gap at the entry beyond the stop or T1.
- A position already open in the instrument.
- The opportunity already consumed.

## 8. Complementary information (recorded, never required)

Recorded at the trigger: 5m and daily 5/9/20 EMA order, Lc within 0.10 ATR_d of a significant level (PDL, ORL, SL1, daily EMA20), relative volume, SPY/QQQ relative strength, correction depth, daily correction phase (before or after HTC's daily K), and time of day. EMAs and areas are **not** gates because their effects have flipped sign between periods (E7, E9). They are reported to show whether any carries stable incremental information for later setup grading.

## 9. Critical comparison with previous implementations

| Implementation | What it was | Why it failed or what it showed | How HCR differs |
|---|---|---|---|
| **HTC-A** (retained) | Daily trend + daily correction; 30m close above the 1h lower high; multi-day hold; partial at H | Positive; most value overnight in development; about 7 trades a year | Reuses only HTC-A's **context**, as a location filter. The trade itself is a separate intraday correction, entered on its own 5m/15m structure and closed the same day, so HCR trades many sessions per daily correction rather than one trigger. It is not HTC rescaled: HTC's correction is the daily pullback, while HCR's is the session's own correction inside it. |
| **DSC** | Daily context + session momentum + pullback held above the opening range + 15m trigger; targets at daily references, fixed reach | Infeasible (6 setups): stacked layers and unreachable or too-close daily targets | HCR trades a different phase: the session's counter-move during a **daily correction**, not a shallow pullback inside a strong with-trend session. It has no session-momentum or opening-range condition, nearest-level destinations, time-scaled reach, and an ATR risk floor. |
| **Continuation / continuation_a / MPO / Labs** | Intraday pullback continuation, context from intraday EMA or 1h structure | Gross ≤ 0; entry location no better than random; TP1 partial negative | The direction comes from the daily layer, which these never had (E3). Corrections are measured in daily ATR, and the runner is kept for continuation. |
| **B1 (all versions), D5** | Intraday breakout continuation with EMA stacks; IOC execution | Execution destroyed the edge; earlier entry was rejected; transition cohort inconclusive | No breakout of the day's range and no EMA gates. Market entries at the next minute, with all checks at the fill. |
| **APv1 / adaptive cycles** | Multi-pathway adaptive playbook with grading | −0.099R, gross −0.071R; grades did not order outcomes | One pathway with lean rules; no grading or routing |
| **SSS** | Contextual structural system with many pathways and authorizations | Negative everywhere, also gross (−0.050R) | No zone or authorization machinery. It reads structure only at two fixed scales (daily context, intraday correction). |
| **FBR** | Failed-break reversal at prior-day and opening-range levels, no trend context | No directional advantage (forward moves equal random); win 31% | Not a level-break reversal. The trade direction is fixed by the daily trend, and the entry needs a daily-scale correction and recovery, not a 0.05 ATR excursion through a line. The stop sits below a 0.40 ATR_d correction, not below a few-minute wick. |

## 10. Why it has a reasonable prospect, and what could defeat it

**For:**
- It combines the one directional layer with demonstrated value (E1) with the one place intraday value was observed: inside that context (E2).
- It removes the failure causes recorded elsewhere:
  - intraday context (E3);
  - stacked layers (E5);
  - dollar floors (E6);
  - noise stops (E7);
  - breakouts and execution artefacts (B1).
- Its payoff follows HTC-A: a partial at a realistic destination for the win rate, and a runner for continuation.

**Against, stated in advance:**
1. **E9.** Daily alignment did not help FBR's intraday entries in 2016–2021. HCR's premise is narrower (corrections inside a daily correction), but the same failure is possible.
2. **E2 is small and borrowed.** HTC-A's intraday value was measured on its own entries, about 63 trades. HCR enters on different sessions.
3. **Win rate.** By geometry, T1 at ≥ 1R gives about 45–50% unless the race is tilted, which no test has shown (E4). 65–75% is not expected. The binding objectives are expectancy, PF and the control excess.
4. **Bearish side.** No positive evidence. In 2016–2021 few daily downtrends qualify, so the bearish book may be thin.
5. **Frequency.** Uncertain, estimated at about 15–35 trades a year (SPY+QQQ). Context sessions are perhaps a quarter to a third of all sessions; a genuine correction with recovery in maybe a third of those; room and reach about half. DSC's estimate was badly optimistic, so the outcome-blind gate decides.
6. **Costs in 2016–2017.** Without a dollar floor, a 0.15 ATR_d stop costs up to about 0.2R. This is charged and reported.

## 11. Fixed constants and provenance (no fitting)

| Constant | Value | Provenance |
|---|---|---|
| Daily context D1, C1 1.0 ATR_d, C2, C3 1–20 sessions, 2/2 daily fractals | as HTC-A | Frozen HTC-A, unchanged |
| Intraday correction depth | 0.40 ATR_d | Judgement: about half a typical session range (median day range ≈ 0.8 ATR_d) |
| Structure / trigger | 15m 1/1 lower high / 5m close | V30 principle (structure one scale above the trigger); judgement |
| Stop buffer | 0.05 ATR_d | As DSC/FBR |
| Risk floor | 0.15 ATR_d | Judgement: above FBR's noise-scale median (0.17) for the minimum case; no dollar floor (E6) |
| Room to T1 | ≥ 1.0R | HTC-A |
| Partial | 50% at T1 | HTC-A |
| Window | 10:00–15:00 (early close 12:30) | Judgement |
| Reach | ATR_d·sqrt(remaining/390) | FBR §11 |
| Execution and costs | Frozen contract | Unchanged |

## 12. Evaluation plan (after approval only)

1. **Implement, test, verify, freeze:**
   - synthetic tests;
   - a real-data context oracle against HTC's frozen daily definitions;
   - prefix invariance and causality checks;
   - single-use opportunity checks.
2. **Outcome-blind feasibility,** separately for 2016–2021 and 2022–2024 (≥ 15 executable setups each year; ≥ 150 and ≥ 75 in total), plus 2016–2024 combined. Each period's classification is recorded and kept, as for FBR.
3. **One consolidated evaluation:** 2016–2021, 2022–2024 and 2016–2024, with:
   - setup and portfolio books (one position per instrument), gross, base and stressed;
   - the objectives unchanged: win ≥ 50% (65–75% preferred), expectancy ≥ +0.30R, PF ≥ 1.75, DD ≤ 15R, positive years pro rata, positive without the top 5, bootstrap bound, control excess ≥ +0.10R, ≥ 15 trades a year;
   - the tiers as before;
   - bull/bear and SPY/QQQ;
   - annual results;
   - environment (price, ATR, natural risk, cost share);
   - MFE/MAE, exits, T1 and runner legs.
4. **Controls and diagnostics** (descriptive, not configurations):
   - matched random entries (same instrument, year, direction, hour, geometry and management);
   - management-free forward moves against random entries;
   - **context contribution:** identical intraday rules on sessions without the daily context.

   A positive result with no excess over these controls would be read as shape or drift, not edge.
5. **Data:** existing local SPY/QQQ 1m 2016–2024 only, with no download.
   - 2022–2024 has already been examined by B1T, HTC2 and FBR, so it is a contemporary reference, not independent validation.
   - The 2025–present holdout stays sealed until a candidate qualifies for final validation.
   - HTC-A and its paper-observation protocol are unchanged.
6. **If the premise fails,** it is reported as failed without proposing adjustments.

## 13. Owner clarifications before implementation (approval 2026-12-20); these supersede §§3–12 where they differ

**13.1 Distinct structural events.**
- The **daily correction** is a multi-session retracement of the daily trend: H − L_d ≥ 1.0 ATR_d, measured at the prior close. It is fixed before the session opens and locates the session within the higher-timeframe structure.
- The **intraday correction** is the session's own move against that trend: at least 0.40 ATR_d from the session high, with a 15m lower high. It can occur on any session, with or without a daily correction.
- Neither is derived from the other. One is a location in the daily structure; the other is an event inside the session.
- Their combined effect is reported in the outcome-blind feasibility funnel. It covers sessions with the daily trend only, sessions with the full daily context, and sessions with a genuine intraday correction, both in all sessions and in context sessions. Triggers and executable setups are also counted with and without the daily context.

**13.2 Destinations and reachability.**
- **Significant levels:** P, ORH/ORL from 10:00, PDH, PDL, and daily H (context sessions only). All are known at the decision.
- **T1:** the nearest such level above the decision reference and no higher than P. It must be ≥ 1.0R away and within the session's reach, measured from the decision time.
- **T2:** the next significant level above T1. It is used **only if** it lies within that same reach. Otherwise there is no runner and the whole position exits at T1.
- Only T1 must satisfy room and reach, and there is no risk band or upper cap. The risk, room and reach constraints therefore cannot conflict the way they did in DSC (risk band against room against fixed reach). A trade either has a reachable first destination ≥ 1R away or it is not taken.

**13.3 Causal execution.**
- Every qualification check is made at the **decision**, on the closed trigger bar, using the reference price ref = trigger close + $0.02. Position size is fixed by the planned risk Rp = ref − stop.
- The market order at the next 1m open is **always executed**. Nothing is cancelled after the executed price is seen.
- If that open is already through the stop, the stop exits at once (gap-through). If it is above a target, the target fills at the target.
- R = (exit − fill − costs)/Rp.
- This replaces the fill-recheck cancellation used in HTC, DSC and FBR. The decision-to-fill slippage is reported (fill_slip_R).

**13.4 Objectives (unchanged).**
- Preferred win rate 65–75%.
- Minimum 50%, conditional on strong expectancy (≥ +0.30R), PF (≥ 1.75), drawdown (≤ 15R) and consistency.
- Plus the bootstrap, concentration, control and frequency criteria.
- The break-even win rate implied by the realized reward-to-risk is reported as arithmetic, not as an estimate of the probability of winning.

**13.5 Evidence status and directions.**
- HTC-A's positive intraday component supports the **hypothesis** that the daily context carries intraday value. It does not validate HCR's entry method.
- The matched random controls (same context sessions) test the entry. The no-context comparison tests the context.
- Bullish and bearish setups are evaluated **independently**, each with its own criteria and tier, in every period.

**13.6 Frozen protocol.** Feasibility and evaluation criteria are fixed in `hcr_contract.json` and committed **before** any real-data count is observed.
- 2016–2021 must reach ≥ 150 executable setups and ≥ 15 in each year. A failure there is a historical frequency limitation.
- 2022–2024 must reach ≥ 75 and ≥ 15 in each year. This is the test of contemporary practical viability.
- The single evaluation (2016–2021, 2022–2024 and 2016–2024) runs if at least one period passes. Every classification is retained.
- The context's incremental advantage counts as meaningful if aligned minus non-aligned stressed expectancy is ≥ +0.10R, with a 90% bootstrap lower bound > 0.
- No filters, configurations or optimization are added.

**13.7 Implementation and verification before the code freeze.**
- **Files:** `hcr.py`, `hcr_eval.py`, `hcr_verify.py`, `test_hcr.py` (17 synthetic tests) and `hcr_contract.json`. The criteria were committed first (`83cd822`).
- **Reuse:** HTC's frozen `context`/`fractals` and FBR's frozen instrument construction and metrics helpers, imported read-only.
- **Real-data verification** (`evidence/verify/verification.json`; outcome-blind; run after the criteria freeze):
  - context oracle: 5,964 session checks against HTC-A's definitions on HTC's native 30m instruments, with 0 mismatches and identical ATR;
  - prefix invariance: 557/557 triggers (2016–2024) reproduce;
  - 0 violations of stop identity, single use and causality.
- **Disclosure:** the verification output shows the total trigger count (557). Feasibility counts by period, year and status had not been computed.
- **Dry run:** the evaluation code paths were dry-run on synthetic data only.
