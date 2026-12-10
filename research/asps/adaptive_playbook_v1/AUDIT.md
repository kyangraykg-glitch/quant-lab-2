# Adaptive Playbook V1: mandatory pre-implementation audit

Date: 2026-12-10. Branch `claude/asps-adaptive-playbook-v1-febmms`, isolated directory `research/asps/adaptive_playbook_v1/`.

**Status: audit complete, specification NOT frozen, no backtest run.** The audit found unresolved material decisions, listed in §5 with recommendations. By §3 of the owner specification, implementation and testing stop here until they are decided.

Data: SPY/QQQ/IWM 2016–2021 development minutes were re-downloaded and verified at the content level (`DATA_VERIFICATION.md`). No other data was accessed.

---

## 1. Reusable components

| Need (spec §) | Existing component | Location | Reuse status |
|---|---|---|---|
| Minute data loader and 5m/15m/1H/4H bars, ATR(14, Wilder) | `lab5.data.build_bars`, playbook loader | `source/lab5/data.py`, `playbook_review/load.py` | Reuse unchanged. It already covers SPY/QQQ/IWM and masks reserved sessions. |
| Causal 1H/4H swings and structure (ATR zigzag S2, 2×ATR confirmation) | `strategy.engine.context` (`st1h`, `st4h`, `hi1h`, `lo1h`, `hi4h`, `lo4h`) | `source/strategy/engine.py` | Reuse unchanged. |
| 15m internal swings (2-bar fractals, confirmed 2 bars later) | `engine_v2.context` (`fh_px`, `fh_i`, `fl_px`, `fl_i`) | `source/strategy/engine_v2.py` | Reuse unchanged. |
| 5m internal swings and a causal 5m close-beyond-pivot trigger | `playbook_review.detect.five_minute` and trigger `T2` | `playbook_review/detect.py` | Reuse the logic (§7 5m triggers). |
| Significant zones (1H/4H swings, PDH/PDL, PWH/PWL; 0.25 ATR merge; strength ≥ 2) | `engine_v2._zones` | engine_v2 | Reuse unchanged. |
| 1H trendlines (two falling highs or rising lows) | `engine_v2._trendlines` | engine_v2 | Reuse unchanged. |
| EMA5/9/20 on 5m, 15m, 1H; Lab 5 EMA classifier (aligned, established, weakening, consolidation) | `engine.context` (`al1h`, `ema1h`), `engine_v2.context` (`e5`, `e9`, `x5`, `st15`) | engine, engine_v2 | Reuse. **4H EMAs are not in the context.** They need one added computation with the same `_ema3` and classifier on 4H bars. |
| Breakout and retest lifecycle (Family A: 0.15 ATR break, 16 bars, 26-bar duplicate level, retest touch 0.25 ATR, 0.15 ATR failed-break invalidation) | `engine_v2.fam_a` | engine_v2 | Reuse recognition. Triggers and qualification change (§3). |
| Continuation lifecycle (Family B: 26-bar leg, 0.75–6 ATR correction, area within 0.35 ATR, 30 bars) | `engine_v2.fam_b` | engine_v2 | Partly reusable. See conflicts C3 and U3. |
| Area-rejection families C/D | `engine_v2.fam_cd` | engine_v2 | **Not** the spec's reversal (a protected-structure break). See U5. |
| Candle measures (body strength, close location, range expansion, adverse wick, acceptance) | `strategy.pa` | `source/strategy/pa.py` | Reuse for price-action observations. |
| Corrected execution: 1-minute latency, IOC at open + $0.02, $0.01 target trade-through, adverse stop gaps, stop-first, scheduled exits, base/stressed costs | `execution_foundation/model.py`, `contract.json` | execution_foundation | Reuse unchanged. It is long-only. |
| Capped entry (cap = close + 0.25ρ, ρ = close + 0.02 − stop; owner-clarified contract) | `capped_entry.capped_plan` | capped_entry, `EXECUTION_CONTRACT_NOTE.md` | Reuse. It is the spec's "max adverse entry extension 0.25R". |
| Side-normalised (long/short) execution, structural TP/runner, same-session and next-session horizons | `continuation_a/strategy_a.py`, `mpo/mpo.py` (`execute`, `leg_exit`, `horizon_end`, `same_session_end`) | continuation_a, mpo | Reuse for shorts and intraday. These are the only directed short adapters. Borrow and availability are unmodelled. |
| Setup book vs capacity-constrained portfolio (1 per instrument, 2 total, duplicate window, B-before-A priority) | `model.replay`, `strategy_a.replay`, `mpo.book` | — | Reuse. |
| Week-block bootstrap CI, drawdowns, streaks, matched random, prefix invariance | `run_a.py`, `run_mpo.py`, `check_prefix_*.py` | — | Reuse. |
| Corrected benchmark reproduction (201 / −21.2866R) | `execution_foundation/run.py` and `verify_handoff.py` | — | Reuse. |
| Historical 54 missed winners / 102 avoided losers | V2_6 → V3_D design-period comparison | `docs/strategy_v3_results.md` (line 64) | Comparable records only as row-level ledgers of V2_6/V3_D (`master_work`, `reconciled`). Historical fills, SPY/QQQ only. |

No component needs rebuilding. New code is limited to the pathway recognition/trigger layer, the scoring layer, the horizon classifier, the revised management and the reporting. All of it goes in `adaptive_playbook_v1/` and imports frozen code read-only.

## 2. Requirement → implementation mapping

| Spec § | Requirement | Implementation | Status |
|---|---|---|---|
| 2 | SPY/QQQ/IWM 2016–2021 only; reserved-session mask | `playbook_review/load.py` convention | Inherited |
| 4 | 4H context, 1H control, 15m recognition, 5m timing, 1m execution | Context arrays + 5m pivots + minute arrays | Inherited, plus 4H EMAs added |
| 4 | No distant 4H structure for intraday stops/targets | Destination sets per horizon (U7) | Unresolved |
| 5 | EMA roles; no mandatory fresh cross, perfect HTF alignment, LTF alignment or EMA20 displacement | Scoring only; the B1 displacement and EMA5>EMA9 trigger gates are removed in the candidate | Conflict C1 |
| 6 | Expansion, correction, resumption, consolidation, transition, deterioration | 1H S2 structure + 15m classifier states; no single "regime" field exists | Proposed (U2) |
| 7A–D | Pathway recognition, triggers, stops, destinations | §3 table | Partly unresolved (U3–U7) |
| 8 | Six mandatory requirements | §3 rows M1–M6 | M6 unresolved (U8) |
| 9 | 5 categories × 2 observations × 4 pathways; strength conditions; grades | §4 proposed definitions | Unresolved (U1) |
| 10 | States, reassessment, IDs, lineage, duplicate fills, breakout→retest, 16/30-bar windows | Inherited lifecycle (adaptive spec §2) on a 5m reassessment clock | Proposed (U9) |
| 11 | Stop buffer 0.05 ATR15; RR ≥ 1; cost ≤ 0.10R; extension ≤ 0.25R; limit preserves RR | `capped_plan` + RR cap | Proposed (U10, U11) |
| 12 | Intraday/swing classification; session clock | Inherited clock; classifier undefined | Unresolved (U8) |
| 13 | Underlying management controls; deterioration exits; runner states | MPO/Strategy A exit primitives | Unresolved (U12, U13) |
| 14 | Test sequence: benchmark, setups, A/B/C portfolio, D separate, grades, horizons, management comparison | Runner scripts | Proposed |
| 15 | Opportunity ledger with counterfactuals; missed-winner attribution | New ledger; counterfactual rule | Unresolved (U14) |
| 16–17 | Reporting and verification | Inherited reporting and checks | Inherited; gates unresolved (U15) |

## 3. Rule-resolution table

Status codes: **I** = inherited (source cited); **P** = new proposed rule, needs owner approval; **U** = unresolved (see §5).

| # | Rule | Resolution | Status |
|---|---|---|---|
| R1 | Instruments, period, reserved sessions | SPY, QQQ, IWM 2016-01-04 … 2021-12-31. No new entries in reserved sessions; positions may be managed there. | I (DATA_ALLOCATION; REPRODUCE) |
| R2 | Entry clock | Decisions on completed 5m or 15m closes, 09:45–15:30 ET, not the last bar of the session. Early closes are exchange-relative. | I (B1 Step 5) + P (5m clock) |
| R3 | Final review / intraday liquidation / swing horizon | Review at close − 6 min; flatten at close − 5 min; swing horizon is entry session + 2 (exit 5 min before the 3rd close). | I (execution contract; adaptive spec §4) |
| R4 | Swings | 1H/4H S2 zigzag; 15m and 5m 2-bar fractals confirmed 2 bars after the extreme. | I |
| R5 | Zones and trendlines | V3_D Part 0 (strength ≥ 2 significant; 6 nearest each side). | I |
| R6 | Breakout recognition (B) | Family A: 15m close beyond the near edge of a significant zone (known at the previous close) or a 1H trendline by ≥ 0.15 ATR15, after a close on the other side. Same edge within 26 bars is the same opportunity. Skip if 1H structure and 1H EMA alignment are both against. | I (rules_v2 A). The skip rule conflicts with §5 "no perfect HTF alignment": see C2. |
| R7 | Breakout invalidation / window | 15m close back through the edge by 0.15 ATR15; 16 15m bars. | I |
| R8 | Breakout 5m trigger | First completed 5m close beyond the breakout 15m candle's favourable extreme, after the breakout candle closes. | P (spec text, unambiguous) |
| R9 | Breakout 15m alternative | Inherited Step 1: first 15m close beyond T, close ≤ T + 0.5 ATR15. The inherited EMA5>EMA9 condition: see C1/U4. | I + U |
| R10 | Retest recognition (C) | Family A retest: after a valid break, a later 15m bar comes within 0.25 ATR15 of the edge and closes back beyond it. Same lineage ID, new arm. A failed immediate arm (unfilled or cancelled) may become a retest only through this event. | I |
| R11 | Retest 5m trigger | 5m close beyond the latest confirmed 5m fractal pivot formed after the retest extreme (playbook T2 logic). | P |
| R12 | Continuation recognition (A) | See U3: inherited Family B vs spec's "shallow, sideways" corrections. | U |
| R13 | Continuation 5m trigger | 5m close beyond the latest confirmed 5m fractal pivot inside the correction, formed after the correction extreme (T2 logic). | P |
| R14 | Continuation 15m alternative | 15m close beyond T (highest high since the correction extreme), inherited Family B T. | I |
| R15 | Reversal (D) | See U5. | U |
| R16 | Stop buffer | Structural point − 0.05 ATR15; never widened, never tightened. | I (V3_D Step 6) |
| R17 | Structural stop points | Per pathway and horizon: see U6. | U |
| R18 | Minimum-risk filters | B1 "natural risk > 1 ATR" removed (spec §11). Inherited max(0.4 ATR15, $0.20) floor and 2.5 ATR cap: see U10. | U |
| R19 | Entry anchor and cap | Anchor = decision close. ρ = (close + 0.02) − stop. Cap = close + 0.25ρ. IOC at the next minute's open + $0.02; cancel if above cap. | I (capped contract) |
| R20 | Limit preserves RR ≥ 1 | The fill (open + 0.02) must be ≤ min(close + 0.25ρ, (target + stop)/2). At (target + stop)/2, reward = risk. | P (spec text; formula needs approval, U11) |
| R21 | Cost check | Estimated round-trip cost / ρ ≤ 0.10. Cost definition: see U11. | I (Strategy A: 0.04/ρ < 10%) + U |
| R22 | Better-than-anchor fills | Keep the fill; stop and target unchanged; log the exception. | I (execution contract §5) |
| R23 | Target execution, stop gaps, stop-first | Corrected contract unchanged. No favourable gap credit beyond the resting target. | I |
| R24 | Costs reported | Base $0.02 and stressed $0.04 per share round trip, plus modelled slippage. | I |
| R25 | Sizing | Equal planned risk 1R per position. Intended option quantity (1 intraday / 2 swing) is recorded as a field only. | P (U16) |
| R26 | Portfolio | 1 position per instrument, 2 total. Fixed priority B → C → A (breakout primary), then timestamp, instrument, ID. Duplicate window 15 min, same instrument and direction. D is excluded from the integrated portfolio. | I (capacity) + P (priority order) |
| R27 | Opportunity ID | Symbol, direction, originating boundary/swing ID, originating break/impulse timestamp; pathway and arm version as fields. One fill per ID. | I (adaptive spec §2) |
| R28 | Rearm after a consumed attempt | T or I must move > 0.1 ATR15. | I |
| R29 | Shorts | Mirrored logic, side-normalised execution, reported separately as a discovery diagnostic (no borrow cost or availability model). | I (adaptive spec §1) |
| R30 | Grades | A+ 14–15, A 12–13, B+ 10–11, B 9, C 6–8, D 0–5, F = failed mandatory requirement. Pathway minimum: A 10, B 9, C 10, D 12. No observation-count filter. | Spec |
| R31 | Score observations | §4. | U1 |

## 4. Proposed observation definitions (long; mirror for short)

All are computed from completed bars at the decision time. "Strength" = the category's third point (the spec's conditions, made operational). Numbers marked **new** are not inherited; they need approval or replacement.

| Category | Pathway | Observation 1 | Observation 2 | Strength (3rd point) |
|---|---|---|---|---|
| Market context | A | 1H structure bullish (`st1h`) | 1H EMA5 > EMA9, or 1H classifier aligned/established | 4H structure bullish **and** 4H EMA5 > EMA9 |
| | B, C | 1H structure bullish, or 1H neutral with 4H bullish | 1H or 4H EMA5 > EMA9 | 1H and 4H structure both bullish |
| | D | Interaction within 0.25 ATR15 of a significant zone or a 1H/4H swing extreme | 15m or 1H EMA5 crossed above EMA9 since the prevailing extreme | 1H **and** 4H EMA no longer bearish loose-aligned |
| Structural quality | A | Impulse leg ≥ 1.5 ATR15 from its confirmed 15m swing origin (**new**) | Correction extreme within 0.35 ATR15 of a zone, a 1H swing or the 15m EMA20 (zone rule I; others **new**) | Correction holds above the last confirmed 1H swing low **and** its extreme touches a significant zone |
| | B | Boundary strength ≥ 3, or a 1H trendline | Confirmed 15m swing low within 1.0 ATR15 below the boundary, formed before the break (**new**) | Swing intact at the decision **and** boundary significant (strength ≥ 3) |
| | C | Parent breakout passed A2 (break candle body ≥ 0.3 range, closes in its upper half) | Retest extreme does not close beyond the boundary by more than 0.15 ATR15 (the invalidation) **and** stays above the pre-break swing | Retest extreme within 0.25 ATR15 of the edge (the inherited touch) |
| | D | 15m close below the last confirmed 15m swing low of the prevailing trend (failure) | New confirmed 15m higher low after the failure | Failure occurs at a significant zone or a 1H/4H swing extreme |
| Price action | A | Correction bars' mean body < impulse bars' mean body (**new**) | Trigger candle body ≥ 0.5 range, closing in its upper half (**new 0.5**) | Trigger body ≥ 60% of range and closes in its upper half (spec) |
| | B | Break candle body ≥ 0.3 range, closing in its upper half (A2, I) | Break candle upper wick ≤ 1/3 of range (**new**) | Break candle body ≥ 60% and closes in its upper half (spec) |
| | C | Retest bars' ranges ≤ 1 ATR15 each (controlled adverse movement, **new**) | Retest bar closes back beyond the edge in its upper half | Trigger body ≥ 60% and closes in its upper half (spec) |
| | D | 15m classifier "weakening" against the prior trend in the last 4 bars (C/D weakening, I) | A 15m bar since the extreme with range ≥ 1 ATR15 and body ≥ 0.5 range in the new direction (**new**) | Expansion bar body ≥ 60% and closes in its upper half (spec) |
| Entry quality | A, C | Trigger close in its upper half (A1, I) | Trigger within 12 15m bars of the correction/retest extreme (**new**) | Trigger close in its upper half **and** entry extension ≤ 0.25 planned R (spec) |
| | B | A second 15m close beyond the edge, or the trigger close ≥ 0.15 ATR15 beyond it (acceptance) | Trigger within 4 15m bars of the break (**new**) | as A |
| | D | Two consecutive 15m closes beyond the broken swing (Strategy A acceptance, I) | Trigger within 8 15m bars of the failure (**new**) | as A |
| Economic quality | all | Planned reward ≥ 1.25R (**new**) | A/B: trigger close within 0.25 ATR15 of T (efficient entry). C/D: ρ ≤ 1.5 ATR15 (efficient risk, **new**) | Reward ≥ 1.5R and estimated cost ≤ 0.05R (spec) |

Redundancy flags (spec §9: no double points for one event):
- B: entry-quality "acceptance" and price-action observations both read the break candle. Proposed fix: acceptance uses a later close only.
- All: entry extension appears in both mandatory M5 (≤ 0.25R) and the entry strength. As a strength condition it can never fail for a submitted order, so it adds a point to every qualified trade. Proposed fix: measure strength extension from T, not the cap.
- Economic O1 (≥ 1.25R) is nested in the strength (≥ 1.5R). That is intended by the spec's scoring scheme.

## 5. Unresolved material decisions (recommendations)

| # | Decision | Why material | Recommendation |
|---|---|---|---|
| **U1** | Approve, amend or replace the §4 observation definitions (40 observations, 20 strength conditions). | They decide every grade and, through the 9/10/12 minimums, which opportunities qualify. The spec leaves them to the audit, but inventing them silently is forbidden. | Approve §4, with every **new** number fixed once and no sweeps. |
| **U2** | Regime labels (expansion, correction, resumption, consolidation, transition, deterioration). | They are named as shared intelligence. No single field exists. | Record descriptively from existing fields: 1H S2 state, last protected swing broken or not, 15m classifier state. Use them in no gate beyond §4. |
| **U3** | Continuation recognition: keep inherited Family B (26-bar leg, correction ≥ 0.75 ATR15 and ≤ 6 ATR15, extreme within 0.35 ATR15 of an area, momentum-loss requirement, 30 bars), or relax per spec ("shallow, sideways corrections")? | Family B's 0.75 ATR minimum depth and momentum-loss requirement exclude shallow and sideways corrections. Strategy A (T3) used a different definition and failed. | Keep Family B's leg, invalidation and window. Drop the 0.75 ATR minimum depth and the momentum-loss requirement (they become scoring evidence). Keep the area proximity as observation A-S2, not as a gate. |
| **U4** | Inherited 15m alternative trigger: drop the EMA5 > EMA9 gate and the B1 displacement / A1 / A2 gates? | Spec §5 forbids mandatory lower-timeframe EMA alignment and EMA20 displacement in the candidate, yet calls the 15m trigger "inherited". | Candidate: close beyond T and ≤ T + 0.5 ATR15 only. A1/A2 become scoring observations. The unchanged B1 benchmark keeps all gates. |
| **U5** | Reversal definition: which "protected structure" must the 15m close break, and what is "acceptance"? | Inherited C/D are area-rejection detectors, not structure breaks. | Break = 15m close beyond the last confirmed 15m swing that originated the prevailing extreme (long: the higher low before the last high, mirrored), at a significant location. Acceptance = two closes beyond. Trigger = 5m close beyond the first confirmed 5m pivot after the break, or the second 15m close. Exploratory, reported separately, no portfolio. |
| **U6** | Structural stop points per pathway and horizon. | The spec lists supporting structures without exact pivots. B1's breakout stop is the level − 0.25 ATR, not a swing. | Intraday: A = correction extreme; B = lower of the breakout candle low and the last confirmed 5m swing low after the break; C = retest extreme; D = new-direction extreme. Swing: A/C/D = the latest confirmed 15m swing beyond the intraday point (the 1H swing if within the 2.5 ATR cap); B = the confirmed 15m pre-break swing. All are buffered by 0.05 ATR15. |
| **U7** | Destinations per horizon. | Spec: "previous impulse extreme or nearer obstacle" and "appropriate to the trading horizon"; no 4H structure for intraday. | Intraday: the nearest of {the significant zone near edge (15m/1H-sourced zones only), the 1H swing extreme, the previous impulse or breakout extreme for A/C, PDH}, beyond the entry. Swing: the same set including 4H swings and PWH. A missing destination = M4 fails. |
| **U8** | Intraday vs swing classification (mandatory M6). | Swing needs an "independent higher-timeframe thesis", "acceptable overnight exposure" and greater scrutiny in the last two hours. None is defined. | Swing if, at the decision: 1H structure in the direction **and** 4H not against **and** the swing stop and destination exist with RR ≥ 1 **and** swing ρ ≤ 2.5 ATR15. Otherwise intraday if an intraday plan exists and the remaining session ≥ 60 min (**new**). After 14:00 ET, swing additionally needs 1H EMA5 > EMA9 (the scrutiny step, **new**). Each opportunity gets one horizon, decided before submission. |
| **U9** | Reassessment cadence and windows on the 5m clock. | 5m triggers make every 5m close a decision. The windows are defined in 15m bars. "Meaningful correction" ends immediate status, but no threshold is given. | Reassess on every completed 5m bar using the latest completed 15m/1H/4H data. Windows stay 16/30 15m bars. Immediate status ends once price retraces to within the retest touch (0.25 ATR15) of the edge; from then on only the retest pathway applies. |
| **U10** | Keep the inherited risk floor max(0.4 ATR15, $0.20) and the 2.5 ATR15 cap? | Spec M5 ("acceptable financial risk") has no numbers. Removing B1's > 1 ATR rule is explicit; the others are not addressed. | Keep both (inherited V3_D) for both horizons. The 0.10R cost cap also binds small stops. |
| **U11** | Cost estimate for the 0.10R / 0.05R checks, and the RR-preserving cap formula. | Strategy A used 0.04/ρ (stressed fee only). The corrected contract also charges $0.02 entry and $0.02 market-exit slippage. The spec forbids double counting. | Estimated cost = $0.04 stressed round trip + $0.02 entry slippage = $0.06 per share, over ρ. Exit slippage is excluded (target exits have none). Fill cap = min(close + 0.25ρ, (target + stop)/2), as R20. |
| **U12** | Primary underlying management for each horizon (premium legs removed). | §13 intraday: full exit at the first of destination, deterioration, stop, session flatten. Swing: the +30% partial is untestable and the runner "Protect" state only drives a premium floor. | Intraday: as spec, minus premium. Swing: single position; exits at destination, structural exit (15m/1H rule below), stop, or horizon. "Protect" is logged, not acted on. Report separately: a swing 50% at +1R control, labelled "underlying 1R partial control, not equivalent to the +30% premium policy". |
| **U13** | "Failed favourable expansion" in the deterioration rules. | It is needed for both deterioration exits. | Since entry, price has not reached +0.5R (**new**) by the time of the completed 5m (intraday) or 15m (swing) break of the latest confirmed supporting swing formed after entry. The independent 15m (intraday) or 1H (swing) protected-swing break applies without that condition. |
| **U14** | Counterfactual execution and "winner" definition for the missed-opportunity ledger. | The spec forbids "eventually moved favourably" labels. | Winner = stressed net R > 0 under the same corrected execution and management. Rejected for score or capacity: simulate the planned order as submitted. Cancelled at the cap: a separately labelled uncapped counterfactual (fill at arrival open + 0.02). Failing M3 or M4 (no valid stop or destination): unassessable. |
| **U15** | Promotion and credibility criteria, and sample adequacy, to register before results. | The spec gives aspirational objectives, but no gates or minimum sample. | Gates, per pathway and for the A/B/C portfolio, all stressed: ≥ 150 fills, ≥ 30 per instrument, expectancy > 0 with week-block 95% lower bound > 0, PF ≥ 1.2, realised DD ≤ 15R, ≥ 4/6 positive years, positive on each instrument (Strategy A gate set). The spec objectives (WR 65–75%, +0.30R, PF 1.75–2.0) are reported as targets, not gates. |
| **U16** | Sizing in underlying research. | Intended options quantities are 1 (intraday) and 2 (swing). Doubling swing R would weight results. | Equal 1R per trade. Quantity is recorded only. |
| **U17** | Breakout skip rule (1H structure and 1H EMA both against). | It conflicts with "do not require perfect HTF alignment" only weakly (it is a both-against veto). | Keep it as inherited recognition. Context is otherwise scored. |

## 6. Differences between intended strategy and inherited implementations

- **C1.** B1 requires EMA5 > EMA9 at the trigger, displacement ≥ 0.5 ATR15 above the 15m EMA20 and a non-consolidation classifier. The spec removes these from the candidate (§5). They remain in the frozen benchmark.
- **C2.** B1 rejects natural risk ≤ 1 ATR15. The spec forbids widening a stop to meet it; the rule is removed in the candidate.
- **C3.** Family B continuation requires a 0.75 ATR15 minimum correction and momentum loss. The spec allows shallow and sideways corrections (U3).
- **C4.** The B1 target is a fixed +1R. The spec uses structural destinations with RR ≥ 1. The +1R full exit is kept as the "unchanged management control".
- **C5.** The corrected engine is long-only, SPY/QQQ only, and swing-only (3 sessions). The candidate adds IWM, shorts (side-normalised adapter from Strategy A/MPO), 5m decisions and intraday horizons.
- **C6.** The corrected engine has zero entry tolerance. The candidate uses the owner-clarified 0.25ρ cap (capped-entry contract), additionally capped for RR ≥ 1.
- **C7.** The options premium policy (+30% exits, 60% premium floor) cannot be tested. Every result is underlying-price research.
- **C8.** The historical 54/102 comparison (V2_6 → V3_D, historical fills, SPY/QQQ) is not like-for-like. It is reported as context only, beside the new matched comparison against the corrected benchmark.

## 7. Next step after decisions

1. Write `FROZEN_SPEC.md` + `freeze.json` (+ sha256) reflecting the decisions.
2. Implement under `adaptive_playbook_v1/`, importing frozen code read-only. Add unit tests, prefix invariance and the grade-calculation tests.
3. Reproduce the corrected benchmark (201 / −21.2866R).
4. Run the §14 sequence once.
