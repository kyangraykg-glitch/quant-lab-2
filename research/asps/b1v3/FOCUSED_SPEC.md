# B1 V3 Focused Entry Improvement Evaluation (frozen before outcomes)

## Basis and controls

**Foundation:** Phase 1 `2624d59`.

**Constant across every arm**
- Corrected execution contract and capped plan.
- 1-minute latency.
- Portfolio rules: 1 position per instrument, 2 in total; one submission per instrument per 15 minutes; stale-arm rule; one fill per opportunity.
- Costs: $0.02 base and $0.04 stressed, round trip.
- Single +1R target; three-session holding.

**Data and scope:** SPY and QQQ, 2016–2021 development data, with reserved sessions masked. Long only.

**Management**
- Setup A keeps its original management (frozen `evaluate_exit`).
- Setup B uses Stage 1 M1 in both arms: stop, target and deadline only (`al15 := 0`).

## 1. Pre-freeze review

### 1.1 Earlier 5m and continuation experiments

| Experiment | Result |
|---|---|
| APv1 5m pivot trigger | Worse than 15m: −0.217 vs −0.187. The pivot was an arbitrary minor 5m fractal. |
| V2 Setup B (latest 5m fractal high ≥ 0.5 ATR above the running low, fresh crossing) | 40 fills, −3.35 R; Stage 1 M1: −0.02 R |
| Phase 1 E5 | −4.12 R vs A0. It omitted the favourable-half confirmation candle, and natural-minimum rejections rose from 82 to 197. |

**Room rule.** The counterfactual (Phase 1 §4.4) is ex-post and ignores the cap and the portfolio, so it must now be tested under realistic execution.

### 1.2 Existing continuation trigger vs the intended definition

Measured outcome-blind, at the intent level: no orders, no exits. Script: `cont.py` plus the comparison in this cycle's evidence.

**What the existing trigger uses**
- The latest confirmed 5m fractal high before the running correction low, standing ≥ 0.5 ATR15 above it.
- It does **not** require that this high produced a close-confirmed lower low.
- It accepts any minor pivot that clears the height test.

**Against the definition**
- Of 636 existing intents, only 258 had a bearish controlling lower high of the correction known at the bar before the trigger. Only **142** closed above it.
- So **78% of existing triggers do not meet the intended definition.** The existing implementation does **not** already satisfy it.

**How the revision changes selection**

| Measure | Existing | Revised |
|---|---|---|
| Intents | 636 | 230 |
| Opportunities with an intent | 331 | 201 |

- Shared opportunities: 172. Removed: 159. Added: 30.
- On the shared opportunities, the first trigger falls on the same bar in 121 of 172, and on the same reference in 107.
- The revision mainly **removes** opportunities that never formed a close-confirmed lower-high/lower-low structure. It shifts timing in a minority.

## 2. Exact rules

### A1: corrected 5m breakout entry

It is Phase 1 E5 (frozen `phase1.e5_decide`) plus one requirement. In each of the next three completed 5m bars, in order, the bar must satisfy:
- close strictly above T, the breakout-candle high;
- **(C5 − L5)/(H5 − L5) > 0.5**: the confirmation candle closes in its upper half, the same comparison as the original A1 `close_loc > 0.5`. A zero-range bar counts as 0.5, so it fails;
- extension ≤ 0.5·ATR15;
- 15m EMA5 > EMA9;
- displacement (5m close − EMA20₁₅ ≥ 0.5·ATR15, and the 15m state is not consolidation), all on the last completed 15m bar.

The first bar that passes is the decision. A bar that fails one check passes to the next bar. No fourth bar is used.

Unchanged: recognition, breakout-candle acceptance, masks, capped plan, natural minimum, cap, room rule. No other pattern or EMA condition is added.

### A2: room rule removed

The original 15m breakout intents (frozen `intents_a`) with the plan built without the significant-opposing-area-inside-1R rejection. The zones are passed as empty to the frozen `capped_plan`, whose only use of zones is that check.

Everything else in the plan is unchanged: natural minimum, 2.5 ATR cap, cap = close + 0.25ρ, +1R target.

For each filled trade the run records whether a significant area lay inside its 1R. Significant areas remain recorded for interpretation and future targets.

### A12: combined breakout

Run **only if** A1 and A2 are each at least directionally supported against A0 in the portfolio book under §3. Otherwise it is reported as "not evaluated (criterion not met)".

### B1: continuation with a mandatory change in structure

**Identification and lifecycle are unchanged** (`b1v2.recognize_b`, `decide_b`):
- 1H bullish and not EMA-against;
- the 26-bar impulse to P0, then the correction;
- 30-bar window;
- completion, supersession and invalidation (impulse origin or 1H swing low);
- decisions only after c0;
- masks, extension ≤ 0.5·ATR15 from the reference, the 1H and 4H context blocks.

**Controlling structural reference.** The bearish (d = −1) protected reference of the audited `sss.structure.track`, unchanged:
- **Bars:** B1's 5m bars from the impulse origin's 5m bar to the end of the lifecycle window.
- **Swings:** B1's n = 2 5m fractals, both highs and lows, available at the close of bar ext + 2.
- **Assignment:** the protected high is assigned when a completed 5m close breaks strictly below the latest preknown swing low, a close-confirmed lower low. It is the latest confirmed swing high of that breaking leg not closed through since.
- **Update:** it is replaced only on a newer close-confirmed lower low.
- **Consumption:** it is consumed when a close goes strictly above it (tick-exact), so a stale reference cannot authorize again.

**Trigger.** A completed 5m bar b ≥ the first bar after c0 at which the tracker invalidates the bearish protected high, that is, a close strictly above it. The reference must:
- be known after bar b − 1;
- have its extreme after the impulse-high bar (a lower high of this correction);
- stand below P0.

A wick through it is not a trigger, and neither is a break of any other swing. T = that reference price.

**Stop.** Unchanged methodology: I = the running correction low through bar b; stop = I − 0.05·ATR15; frozen plan and checks.

**Not required:** no retest, new higher low, additional BOS, 15m confirmation, EMA crossover or height threshold. The tracker's close-confirmed lower-low structure replaces the 0.5 ATR height test.

### Arms

| Arm | Description | Source |
|---|---|---|
| A0 | original breakout | re-run; must equal Phase 1 A0 and V2 |
| E5 | Phase 1 5m entry | reference; re-run for matching |
| A1 | corrected 5m entry | new |
| A2 | room rule removed | new |
| A12 | combined | conditional |
| B0 | original continuation intents with M1 management | setup book must reproduce the Stage 1 M1 ledger exactly |
| B1 | revised continuation with M1 management | new |

Each arm is run as a setup book and a chronological portfolio book. A and B are evaluated in separate books, as in Phase 1 and Stage 1.

## 3. Acceptance criteria (as Phase 1 §4)

**Primary:** portfolio book, stressed. Δ net R is the difference of weekly sums over the union of entry weeks, with a 95% week-block CI (2,000 resamples, seed 7).

| Class | Conditions |
|---|---|
| Supported | Δ > 0, CI lower bound > 0, and stressed expectancy per trade ≥ the baseline's |
| Directionally supported | Δ > 0, CI includes 0, and expectancy per trade ≥ the baseline's |
| Not supported | anything else |

**Pairs**
- A1 vs A0 and A1 vs E5;
- A2 vs A0;
- B1 vs B0;
- (A12 vs A1, A12 vs A2, A12 vs A0, if run).

**Recommendation.** A change is recommended for the next phase only if it is at least directionally supported in the portfolio book and not "not supported" in the setup book. Nothing is promoted.

**A2 excess-loss check, reported:**
- the trades admitted by A2 that A0 lacks: count, win rate and net R;
- their realized result under portfolio constraints, against the Phase 1 counterfactual.

## 4. Measurements

**Per arm and book**
- n; trades per year; win rate; gross, base and stressed expectancy; profit factor; net R; average win and loss; friction.
- Realized and marked drawdown, depth and duration; longest losing streak.
- Exits; target attainment; hold time; overnight split; by year and instrument.

**Excursions**
- Lifetime MFE and MAE (R).
- Fixed windows: MFE and MAE over the first 30, 60 and 120 minutes from the fill minute, whatever the exit.

**Entry quality**
- Fill above T (ATR15 and R).
- Minutes from the breakout close (A) or the 5m bars from the first original intent (B).

**Matched by opportunity against the baseline**
- both filled: Δ entry price, Δ time, ΔR;
- baseline-only: reasons and winners;
- arm-only: count, winners, net R.

**Stop-out classification** (Phase 1 §1.3).

**B: the 18 B0 stop-outs individually**
- whether B1 traded the opportunity, with its delay, entry price and outcome;
- whether the original decision close was above the controlling lower high known at b − 1 (information available then);
- B0 winners excluded by B1, and late B1 entries.

**Checks before results are read**
1. A0 and B0 reproduce their earlier ledgers exactly.
2. A1 and B1 decisions are unchanged under future-data perturbation (sampled).
3. Every A1 decision bar has close > T and an upper-half close.
4. Every B1 trigger close is strictly above a reference whose availability time is before the bar.
5. Synthetic tests of the A1 candle rule and the B1 tracker trigger.
