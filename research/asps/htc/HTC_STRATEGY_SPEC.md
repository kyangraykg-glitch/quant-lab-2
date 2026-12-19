# HTC v1: Higher-Timeframe Trend Continuation (proposed strategy specification)

**Date:** 2026-12-19.

**Status: PROPOSAL FOR APPROVAL.**
- Not frozen, not implemented, not evaluated.
- No strategy outcome has been computed on any data.
- Nothing here inherits Protocol S's or B1's qualification stack.

**Data foundation:** `data_expansion/` (allocation `994f893`, amendment 1 `b92deeb`, dividend reconciliation `93c1a15`).

**Objectives (from the owner):**
- win rate 65–75% or higher;
- stressed expectancy at least +0.30R;
- profit factor at least 1.75, preferably 2.00;
- maximum drawdown no more than 15R;
- consistent net profitability;
- practical frequency;
- manual reproducibility, then automation.

---

## 1. The strategy in one paragraph
In an instrument whose **daily structure is making higher highs and higher lows**, wait for a **meaningful correction**: at least 1 daily ATR from the trend's latest high, without a daily close below the last higher low. Buy when a completed **1-hour bar closes above the correction's most recent lower high**, the objective form of a broken correction trendline. Enter at the next 30-minute open. The **stop goes below the correction low**, its structural invalidation. Take **half at the trend's prior high** (the nearest structural destination). Move the rest to breakeven and trail it under confirmed 4-hour higher lows toward a measured-move objective. Exit anything still open at a time limit. Trade it only when the **prior high is at least 1R away**.

**Instruments:**
- **Primary:** SPY, QQQ.
- **Secondary** (only if validated): IWM, XLF, XLV, XLI, XLY, XLP, XLU, XLB.

**Direction:** long only (§3, rule 0).

## 2. Definitions (all causal)
| Term | Definition |
|---|---|
| Bars | Regular-session bars from `data_expansion/bars.py`: 30m, then 1h, 4h (09:30–13:30, 13:30–16:00) and daily, anchored at the open (XNYS calendar, early closes). A bar is usable only after its `end`, and only if complete. |
| Prices | **Recognition** uses raw prices, what a trader sees on a standard chart (identical to split-adjusted for these ETFs in 2016–2021). **Execution** uses raw prices. Dividends are cash flows, not price adjustments. |
| ATR_d | Wilder ATR(14) of daily bars, as of the **last completed session** |
| Swing high / low (any timeframe) | 2/2 fractal: high_i > high_{i−1}, high_{i−2} and high_i ≥ high_{i+1}, high_{i+2} (mirror for lows). **Confirmed only when bar i+2 has closed.** |
| SH1, SH0 / SL1, SL0 | The two most recent confirmed daily swing highs / lows, as of the last completed session |
| H | The highest high since the bar of SL1, over completed daily bars plus the current session's completed 1h bars. A new H resets the correction. |
| L | The lowest low since H, over completed bars, up to the decision time |
| K (trigger level) | The high of the most recent **confirmed 1h swing high** formed after H's bar, with high < H: the correction's latest lower high |

## 3. Decision rules
Every rule is listed with its purpose, supporting evidence, contradictory evidence and practical justification. **Mandatory rules are few by design**, so the infeasibility seen in Protocol S (31 events; 438 → 31 through 7 filters) is not repeated.

### Rule 0: long only (mandatory)
- **Purpose:** trade with the instruments' long-run drift.
- **Support:**
  - Every lab found long-side returns to be positive, mostly from drift: random long entries with the same exits gave +0.09 to +0.12R (Lab 4).
  - Swing holding captures overnight drift. Protocol R in 2022–24: intraday −8.4R, overnight +17.5R.
- **Contradictory:** drift is not edge; the strategy could be profitable only because 2016–2021 rose. This is addressed by acceptance criterion A7 (excess over a matched random-entry control).
- **Practical justification:**
  - Shorts lost in every lab (−0.18 to −0.37R) and in B1.
  - 2016–2021 holds too few established daily downtrends to evaluate a short side.
  - A short mirror is not evaluated in this cycle; that would need a separate decision.

### Rule D1: established daily uptrend (mandatory)
**Rule:** SH1 > SH0 and SL1 > SL0 (higher high and higher low on confirmed daily swings).
- **Purpose:** define "established directional structure" objectively, at the timeframe at which the trade is held.
- **Support:**
  - It is the textbook definition, and manually reproducible.
  - Protocol S's funnel shows it is not excessively restrictive: 245 of 438 twenty-session highs qualified.
- **Contradictory:**
  - Structure labels lag price.
  - Intraday, 1h/4h structure did not separate outcomes (AUC 0.49–0.55).
  - At swing scale this is untested.
- **Justification:** without a trend definition, "continuation" has no meaning. One objective test is the minimum.

### Rule C1: meaningful correction (mandatory)
**Rule:** H − L ≥ 1.0 × ATR_d.
- **Purpose:** trade real pullbacks, not noise, and create room between entry and the prior high.
- **Support:** a depth of 1 ATR_d puts the structural stop and target at swing scale. That is where costs fall below 2% of R for SPY/QQQ, and where the owner's own replay showed decisions (median stop about 6 ATR15).
- **Contradictory:**
  - Protocol S used 1.5 ATR, and that filter halved candidates (236 → 114).
  - A shallower depth admits weaker corrections and less room.
- **Justification:** 1.0 is the natural unit. Rule R2 (room ≥ 1R) already rejects shallow corrections that lack geometry, so depth does not need to be tight as well.

### Rule C2: trend intact (mandatory)
**Rule:** no daily close below SL1 between H and the trigger. Intraday undercuts are allowed.
- **Purpose:** a correction that closes below the last higher low has broken the trend; the setup is no longer continuation.
- **Support:** it is the structural definition of trend failure. Using closes, not wicks, follows how traders judge acceptance and avoids stop-hunt artefacts.
- **Contradictory:** intraday breaks below SL1 often fail in either direction; some valid continuations will close briefly below SL1 and be missed.
- **Justification:** this is invalidation, not a quality filter.

### Rule C3: correction age (mandatory)
**Rule:** the trigger occurs at least 1 full session after H's session and at most 20 sessions after it.
- **Purpose:**
  - Exclude same-day reversals, which are intraday noise.
  - Exclude stale corrections that have become ranges or regime changes, where H is no longer a realistic destination.
- **Support:** 20 sessions is about one month, the horizon of a daily correction.
- **Contradictory:** the limits are judgement, not evidence.
- **Justification:** they bound the definition of "a correction within a trend". They are fixed, not tuned.

### Rule T: renewed directional control, 1h trigger (mandatory)
**Rule:** a completed 1h bar closes above K. Only the first trigger per correction counts.
- **Purpose:**
  - Price-action evidence that buyers have retaken control: the correction's latest lower high is broken.
  - This is the objective, automatable form of "breaking the correction trendline", and is identical in manual and automated use.
- **Support:**
  - It is the standard continuation trigger.
  - It confirms the correction has paused, avoiding "catching a falling knife".
  - In earlier labs, decision-time price action did predict the next few bars.
- **Contradictory:**
  - The same evidence says triggers do **not** change the ±1 ATR excursion race (P(adverse first) 0.45–0.54 for all triggers).
  - Breakout-style triggers failed intraday (B1). The trigger may add little beyond the context.
- **Justification:**
  - Some objective entry moment is required.
  - The trigger's real job here is timing and geometry: it fixes a reproducible entry and a structural stop (L) already formed.
  - Whether 1h confirmation is the right scale is the variant's design question (§5).

### Rule R1: risk sanity (mandatory)
**Rule:** 0.4 ATR_d ≤ (trigger close − stop) ≤ 2.5 ATR_d.
- **Purpose:**
  - Reject stops so tight that 30m noise and costs dominate.
  - Reject stops so wide that the setup is no longer a correction entry.
- **Support:** intraday-scale stops (about 0.25 ATR_d) were noise-dominated in every lab, with costs at 5–10% of R.
- **Contradictory:** the bounds are judgement; a few valid setups fall outside.
- **Justification:** the stop stays structural (rule S); this only declines trades where structure gives a degenerate risk.

### Rule R2: room to the destination (mandatory)
**Rule:** (H − trigger close) ≥ 1.0 × (trigger close − stop).
- **Purpose:** make the objectives arithmetically possible. With win rate p and average win and loss W and Lo, PF = pW/((1−p)Lo).
  - PF 1.75 at p = 0.65 needs W/Lo ≥ 0.94.
  - With half the position taken at H, W ≈ 0.5 × room + 0.5 × runner.
  - With room ≥ 1.0R and a runner averaging about +0.5R, W ≈ 0.8–1.0R.
  - At room 0.8, PF would fall to about 1.4 at a 65% win rate.
- **Support:** high win rates in this project came from payoff shape (63% V3_D, 69% transition). The shape must be engineered deliberately, not hoped for.
- **Contradictory:**
  - Requiring room rejects late triggers. These are the most confirmed setups, so there is a tension between confirmation and geometry.
  - The filter also reduces frequency.
- **Justification:** derived from the objectives, not from outcomes.

### Rule S: structural stop (mandatory)
**Rule:** stop = L − 0.10 × ATR_d.
- **Purpose:** invalidation at the correction low. If it breaks, the continuation premise is wrong.
- **Support:** this is the owner's stated approach (no artificially tight or widened stops). The 0.10 ATR buffer clears tick-level undercuts at swing scale.
- **Contradictory:** obvious lows attract stop runs. A deeper buffer would be safer but would worsen the room ratio.
- **Justification:** this is the structural definition. The buffer is minimal and fixed.

### Rule A: significant horizontal areas (NOT a requirement; recorded)
**Tag:** L lies within 0.5 ATR_d of one of:
- a prior confirmed daily swing high below H in the last 120 sessions (role reversal);
- SL1;
- the daily EMA20.
- **Purpose:** test, descriptively, whether area confluence matters at swing scale.
- **Why not mandatory:**
  - Intraday, area touches, area strength, age and touches carried no information (+0.014 ATR; AUC 0.49–0.55).
  - 60% of detected "zones" were single lines.
  - In Protocol S the area rule removed only 19% of candidates.
  - Making it mandatory would add a subjective definition and cut frequency without evidence.
- **Use:** reported as a pre-registered split. It **cannot** change rules in this cycle.

### Trendlines (NOT a separate rule)
- Rule T's break of the correction's latest lower high is the objective equivalent of a correction-trendline break.
- Drawing geometric trendlines needs anchor choices that are not reproducible between traders and are hard to automate. No separate trendline rule is added.

### Rule M: 5/9/20 EMA momentum (NOT a requirement; recorded)
**Tags at the trigger:** 1h EMA5 > EMA9 > EMA20; daily close > daily EMA20; daily EMA20 rising over 5 sessions.
- **Why not mandatory:**
  - EMA conditions were timing descriptions, not edge.
  - Their effects flipped sign between periods.
  - Five mandatory EMA dependencies in B1 changed results only within noise.
  - In Protocol S, EMA alignment overlapped 96% with HH/HL structure (245 → 236).
- **Use:** pre-registered descriptive split only.

### Execution and management (mandatory)
| Element | Rule | Purpose and justification |
|---|---|---|
| Entry | Market order at the **open of the next 30m bar** after the trigger 1h bar ends. If the trigger is the session's last 1h bar, enter at the next session's open. **Cancel** if that open is ≥ H or ≤ stop. | A marketable order avoids the IOC failure that cancelled the trades carrying B1's edge. Cancelling on gaps beyond the stop or target keeps the plan valid. |
| Size | 1R = the risk unit, using the **actual** fill: R = fill − stop | All results in R. Gap-adjusted risk is honest. |
| Target 1 | Sell **50% at H** (limit) | H is the realistic structural destination: a retest of the trend high. It produces the high win rate by design. |
| After T1 | Move the remaining stop to the entry price. Trail it to (confirmed 4h swing low − 0.10 ATR_d) whenever a new 4h swing low confirms above the current stop. | Accommodates ordinary corrections (4h scale, not 30m) while protecting profit. |
| Target 2 | Limit sell the runner at H + (H − L) | A measured move: the correction's size projected from the prior high. It is a defined, reproducible destination. |
| Time stops | If T1 has not filled within **15 sessions** of entry, exit everything at the close of the 15th session. The runner exits by session 30. | A continuation that has not resumed within about three weeks has failed. Limits capital lock-up and exposure to shared market risk. |
| Dividends | Long positions held through an ex-date receive **verified** dividends only (reconciled record) | Conservative for longs |

## 4. Execution assumptions (30m data, conservative)
- **Costs:** stressed $0.04/share round trip for commission and fees (base $0.02).
  - Entry slippage $0.02/share.
  - Market or stop exit slippage $0.02/share.
  - A limit exit fills only if the 30m high trades **at least $0.01 through** the limit, filled at the limit.
  - These are the frozen execution contract's values, applied per share at each instrument's price. Cost share in R is reported per instrument; it is material for XLF at about $25.
- **Stop:** triggered when a 30m low ≤ stop. Fill = min(stop, bar open) − slippage. **Gap-through losses exceed 1R** and are recorded as such.
- **Same-bar ambiguity:**
  - If one 30m bar reaches both the stop and a limit, **the stop fills first**.
  - Exception: the bar **opens** beyond one level, in which case that level fills at the open.
  - The entry bar is included: if the entry bar hits the stop, the trade loses.
  - The share of ambiguous bars is reported.
- **30m limits acknowledged:**
  - Intrabar order within 30 minutes is unknown; the stop-first rule makes it conservative.
  - No limit-entry modelling is used.
  - SPY, QQQ and IWM could be re-checked on 1-minute data as a diagnostic, but that is **not** part of acceptance.
- **Holding:** overnight and multi-day, with gaps applied at the next open.
- **Data rules:**
  - No trigger on a **reserved session**. The correction is then consumed, which keeps the rule deterministic. Holding through reserved sessions is allowed.
  - No XLF setup whose structure window (SL0 to trigger) spans **2016-09-19**.

## 5. The one variant: 30m confirmation (distinct design question)
**V30:** identical to the primary except rule T uses **30m bars**: K = the most recent confirmed 30m swing high after H below H, triggered by a 30m close above it.

**Design question:** does earlier, lighter confirmation improve the room ratio (rule R2) and frequency enough to offset weaker confirmation?
- The owner named both 30m and 1h confirmation.
- No prior evidence favours either at swing scale.
- Geometry (rule R2) is the binding constraint on the objectives, and trigger timing is what sets it.

**Not a variant (pre-registered attribution within the primary):**
- full exit at T1 versus partial with runner: the T1 leg and the runner leg are reported separately;
- area and EMA tags;
- per-instrument results.

## 6. Correlated signals, simultaneous positions and shared risk
- **Setup book:** every qualifying setup traded independently, with no caps (project rule: evaluate every setup).
- **Portfolio book (primary for acceptance):**
  - at most 1 open position per instrument;
  - **total open risk at most 3R**;
  - a runner at breakeven or better counts 0R;
  - when the cap binds, priority goes to SPY, then QQQ, then secondary instruments by signal time, then alphabetically.
- **Primary-instrument book:** SPY + QQQ only, with the same rules.
- **Effective sample:**
  - setups grouped into **market-event clusters** (entries within 5 sessions across instruments form one cluster);
  - per-cluster mean R reported;
  - the bootstrap resamples **calendar-month blocks** across all instruments jointly.
- **Shared market risk:** maximum concurrent positions, worst single-day open-trade loss across positions, and the drawdown of the portfolio book by exit date are all reported.

## 7. Evaluation protocol (after approval only)
1. **Implement** `htc/htc.py` with tests:
   - synthetic fractal confirmation lag and prefix invariance on 1h, 4h and daily;
   - future-perturbation invariance;
   - every execution edge case: gaps through the stop or target, ambiguity, partial exits, trailing, time stops, reserved sessions, the XLF exclusion, dividends;
   - portfolio caps;
   - a hand-worked oracle example.
2. **Outcome-blind real-data verification:** counts, causality, and no lookups beyond each decision time.
3. **Freeze:** contract JSON, SHA-256 and this specification. Commit and push before any outcome.
4. **Feasibility (outcome-blind; first step after freeze):** setups and clusters by instrument and year, risk and room distributions, concurrency.
   - **Gate:** at least 150 primary setups across 10 instruments; at least 40 on SPY + QQQ; at least 60 clusters; at least 10 setups in every year.
   - If it fails: **INFEASIBLE**. Stop, nothing loosened, report.
5. **Evaluation script committed with a checksum**, then **one run**: primary and V30, development 2016–2021 only.
6. **Report and independent review.** No validation or holdout access. Confirmation needs separate approval.

### Acceptance criteria (primary, portfolio book, stressed costs, 2016–2021)
| # | Criterion |
|---|---|
| A1 | Win rate ≥ 65% (a win is a trade with net R > 0) |
| A2 | Expectancy ≥ +0.30R |
| A3 | Profit factor ≥ 1.75 |
| A4 | Maximum drawdown ≤ 15R (closed-trade equity) |
| A5 | Net positive in ≥ 5 of 6 years; no year below −3R |
| A6 | Net positive without the 5 best trades; month-block bootstrap 90% lower bound of expectancy > 0 |
| A7 | Expectancy exceeds a **matched random-entry control** by ≥ +0.10R (point estimate) |
| A8 | Frequency ≥ 20 trades a year (portfolio) and ≥ 6 a year (SPY + QQQ) |
| A9 | SPY + QQQ book: expectancy ≥ +0.15R, PF ≥ 1.40, win ≥ 60% (the primary instruments must carry the strategy) |

**The A7 control:**
- same instruments and years;
- sessions where D1 holds;
- entries at random completed 1h closes;
- stop and T1 at the ATR_d distances of a randomly paired actual setup;
- identical management;
- 20 replications.

It separates any edge from drift and payoff shape.

**Verdicts:**
- **PASS:** all criteria met.
- **INCONCLUSIVE:** every point criterion met but A6's bootstrap bound or A8 missed.
- **FAIL:** otherwise.
- V30 is judged on the same criteria. If only V30 passes, or both do, the choice is the owner's; there is no automatic promotion. Two configurations were tested; this is disclosed.

**Pre-registered descriptive reporting** (cannot change rules):
- by year, instrument and cluster;
- T1-leg versus runner-leg attribution;
- overnight versus intraday R;
- MFE and MAE;
- holding time;
- cost share;
- ambiguous-bar share;
- gap-through stops;
- dividend effect;
- area and EMA tag splits;
- setup book against portfolio book.

**Confirmation sequence (each step needs separate approval):**
1. Untouched sector ETFs 2022–2024 (clean).
2. SPY/QQQ 2022–2024 (reference only; examined).
3. XLE and TLT 2016–2024 (sealed; a generality check).
4. The 2025–2026 holdout, once, last.

## 8. Expected frequency (estimate, before feasibility)
**Basis (descriptive):**
- About 14 broad pullback states per instrument-year at 1.5 ATR, more at 1.0 ATR.
- About 56% of trend highs have HH/HL context (Protocol S funnel).
- Trigger, intactness and room rules are guessed to pass about half.

**Estimate:**

| Measure | Estimate |
|---|---|
| Setups per instrument-year | about 4–6 |
| Development setups (10 instruments, 6 years) | about 250–350 |
| SPY + QQQ setups | about 50–70 (8–12 a year) |
| Portfolio book after caps | about 25–40 trades a year |
| Clusters | about 100–150 |

These are guesses. The feasibility gate measures them before any outcome.

## 9. Manual reproducibility checklist (daily routine, about 10 minutes)
1. **After the close:** for each instrument, are the last two daily swing highs and lows rising? (D1)
2. **Note H and SL1.** Has price pulled back at least 1 ATR from H without a daily close below SL1, within 20 sessions? (C1–C3)
3. **Mark K,** the latest 1h lower high, and the stop at L − 0.1 ATR. Is H at least 1R above the expected trigger? (R1, R2)
4. **During the session:** a 1h close above K → buy at the next 30m open. Place the stop, and a 50% limit at H.
5. **After T1:** stop to entry; trail under confirmed 4h higher lows; runner limit at H + (H − L). Time exits at 15 and 30 sessions.
6. **Open risk at most 3R.** SPY first, then QQQ.

Every element is objective, so automation follows the same definitions.

## 10. Parameter provenance (all fixed by judgement; none tuned on outcomes)
| Parameter | Value | Source |
|---|---|---|
| Fractal | 2/2 | Project standard |
| ATR | Wilder 14 daily | Project standard |
| Correction depth | 1.0 ATR_d | The natural unit (rule C1) |
| Correction age | 1–20 sessions | One month (rule C3) |
| Stop buffer | 0.10 ATR_d | Minimal fixed buffer, as in prior designs |
| Risk bounds | 0.4–2.5 ATR_d | Noise floor and correction ceiling (rule R1) |
| Room | ≥ 1.0R | Derived from the objectives (rule R2) |
| Partial | 50% at H | Win-rate and payoff balance |
| Runner | Breakeven, 4h trail, T2 = measured move | Structural management |
| Time stops | 15 / 30 sessions | About 3 / 6 weeks |
| Open-risk cap | 3R | Shared risk of correlated long equity exposure |

---

## Independent pre-implementation critical review
### A. Recurring problems from previous development, and how this design treats them
| # | Recurring problem | Where it occurred | Treatment in HTC v1 | Residual risk |
|---|---|---|---|---|
| 1 | Qualification stacks so restrictive the setup was infeasible | Protocol S (31 events), H1 (1 opportunity), A0 natural-risk rule (54 of 451 rejected) | 5 recognition rules, each justified; areas and EMA recorded, not required; feasibility gate first | Rule R2 may cut more than expected |
| 2 | High win rate from payoff shape, not prediction | V3_D 63%, transition 69% | Accepted openly: the shape is engineered (T1 at H, room ≥ 1R). A7 tests for edge beyond shape and drift. | A pass on A1–A3 with a failure on A7 means shape plus drift, not edge |
| 3 | Gains were drift | Lab 4 random long +0.09 to +0.12R; Protocol R overnight | A7 matched random-entry control; overnight versus intraday attribution | 2016–2021 was a strong bull market; drift may still dominate |
| 4 | Execution destroyed historical edge (IOC cancellations, unfillable gap targets −71.6R) | B1, V3_D | Market entries; stop-first ambiguity; trade-through on limits; gap cancellation; gap-through losses beyond 1R | 30m bars cannot show intrabar order; the conservative rule may understate results |
| 5 | Costs the same size as the edge | Intraday (5–10% of R) | Swing-scale risk: about 1–2% of R for SPY/QQQ | XLF and XLB at low prices: higher cost share, reported |
| 6 | Look-ahead through fractal confirmation and bar timing | Earlier audits | Confirmation 2 bars after; bars usable at `end`; prefix and perturbation tests required before freeze | Implementation errors; mitigated by tests and an oracle |
| 7 | Profit concentrated in a few trades | B1 T (without the top 3: −1.08R), R (without the top 5: −3.7R) | A6 requires a positive result without the top 5 | — |
| 8 | Correlated signals inflating N | Sector ETFs ρ about 0.75; pullback concurrency 64% | Clusters, month-block bootstrap, portfolio caps, SPY + QQQ book | Effective N is about 100–150 even if feasible |
| 9 | Multiple testing and forking paths | 480+ tests across labs | Two configurations; no sweeps; ledger count | The project's cumulative search still biases toward false positives |
| 10 | Structure and area information absent intraday | Labs 5–6, playbook review | Used only at daily scale for context and invalidation; areas not required | Daily structure may also be uninformative; untested |
| 11 | EMA effects unstable | B1, Labs | Recorded only | — |
| 12 | Shorts lost everywhere | All labs | Long only | Strategy unusable in bear markets: by design it stops trading when D1 fails |
| 13 | Scale mismatch with the owner's process | Reassessment §3.4 | Swing scale by construction | The owner's process is still not shown to be codifiable |
| 14 | Corporate-action data errors | XLF/XLRE −18%, dividends | XLF exclusion; conservative dividend usage; raw executable prices | A minor residual from unverified records |
| 15 | Development data already examined | SPY/QQQ/IWM 2016–2021 heavily used | The 7 sector ETFs are fresh for outcomes; results by instrument group reported | SPY/QQQ judgement may be shaped by past viewing |
| 16 | Subjective classifications | Chart review | None used | — |
| 17 | Regime dependence | 2018 and 2020 shocks | A5 requires 5 of 6 positive years | Only one bear phase (2020) in development |
| 18 | Frequency too low to be practical | Protocol S, B1 T (16 trades) | A8 frequency criteria; secondary instruments | SPY + QQQ alone may give only about 8–12 trades a year |

### B. Weaknesses of this specific design
1. **The evidence for continuation pullbacks is negative at intraday scale.** "Continuation pullbacks measured zero or negative before management." Swing scale is untested; this cycle *is* that test. A failure should be read as evidence against this implementation at swing scale, not as proof the concept is wrong.
2. **The objectives may be jointly infeasible with structural stops.**
   - At a 65% win rate, PF 1.75 needs W/Lo ≥ 0.94. The arithmetic in rule R2 makes this possible, not likely.
   - The likely failure mode is a 60–70% win rate with PF 1.3–1.6.
   - The owner should decide in advance whether a strategy at, for example, a 68% win rate, PF 1.6 and +0.25R would be considered. The criteria above say **no**.
3. **Rule R2 conflicts with rule T.** Better-confirmed triggers occur later and have less room. V30 addresses part of this.
4. **The trigger may be informationally empty** (prior evidence). The design's value then rests on context, geometry and management.
5. **The 4h trail and T2 are untested** on these data. They are reported separately so the T1-only alternative can be seen.
6. **Secondary instruments** add frequency but little independence. Same-day signals across 6–8 ETFs are one market bet, which is why the 3R cap exists.
7. **Judgement-set parameters** (depth, room, age, time stops) are disclosed. Any later change would require a new cycle with fresh confirmation.
8. **Only one bear phase in development.** The long-only design will mostly be flat in downtrends. Drawdown in a 2022-like regime is unknown until confirmation.

### C. Governance check
- No data beyond the development allocation will be accessed.
- Rules and criteria are frozen before outcomes.
- One run.
- The variant is justified by a distinct design question.
- No inheritance from Protocol S or B1.
- B1 is not reopened.
- No validation or holdout access.
- Evaluation awaits approval.

---

## 11. Owner's corrections (approval 2026-12-19); these supersede the sections above where they differ
1. **Structural profit protection replaces automatic breakeven and mechanical trailing.**
   - Before T1, the stop stays at the structural level (L − 0.10 ATR_d).
   - After T1, the runner keeps that stop. It moves only when a **4h swing low formed after entry** is confirmed as a **higher low**: a later 4h close above the highest 4h high between the entry bar and that low. The stop then goes to that low − 0.10 ATR_d. It never moves down.
   - Ordinary corrections that have not produced a confirmed higher low leave the stop alone.
   - Realised profit is protected structurally: with room ≥ 1R at the fill, the T1 half (≥ +0.5R) covers a runner stop at the structural level (−0.5R) before costs and gaps.
2. **Reward-to-risk rechecked at the executable entry:**
   - R1 (0.4–2.5 ATR_d) and R2 (room ≥ 1.0R) are recomputed at the actual fill (next 30m open + $0.02).
   - Failure cancels the trade ("cancel_recheck_at_fill").
3. **Verdict tiers.** The strict objectives (A1–A9) still govern advancement to validation.
   - **PASS:** A1–A9 met; may proceed to validation.
   - **INCONCLUSIVE:** A1–A5, A7, A9 and the ex-top-5 part of A6 met, but the A6 bootstrap bound or A8 missed. Retained.
   - **PROMISING:** short of the objectives but meaningful progress. All of: expectancy ≥ +0.15R, PF ≥ 1.35, win ≥ 55%, excess over control ≥ +0.05R, positive without the top 5, ≥ 4 of 6 years positive, maximum drawdown ≤ 20R, SPY + QQQ expectancy > 0. **Retained for one targeted refinement cycle**, not validated.
   - **UNSUCCESSFUL:** otherwise. This implementation is closed; the concept is not retired.

**Clarifications fixed before outcomes:**
- A7 compares the **setup book** with the control (like for like, no caps). The portfolio-minus-control difference is also reported.
- A gap above H at the next open fills T1 at H (conservative).
- The feasibility gate counts **executable** setups (after the recheck at the fill), for each configuration separately.
- Positions are closed at the close before a recorded discontinuity, and at the last 2021 bar (flagged).

**Disclosure:** implementation smoke runs and outcome-blind verification displayed recognition counts before this freeze. No rule or parameter was changed after seeing them. No exit, R or P&L on real data was computed before the freeze.
