# B1 V3: Configuration 1 result, external-audit findings, chart evidence and proposed correction

**Basis.** Owner directives:
- "B1 V3 — Evaluation Authorization and Entry-Quality Direction" (C1 authorized once).
- "B1 V3 — Independent External Audit Amendment".

**Scope**
- SPY/QQQ 2016–2021 development data, reserved-session masks.
- Long breakouts only; continuation suspended.
- No validation, reference or holdout data; no sealed chart-review material; no credentials.

**One historical evaluation run (C1). Everything else is read-only**, from:
- outcome-blind decision rows;
- the existing executed ledgers (A0 × R3 re-run only to recover portion exit minutes, identical on every compared column).

**Code and evidence**

| Item | Code | Evidence |
|---|---|---|
| C1 | `c1_run.py`, `rev2.py` | `evidence/c1/` |
| Audit | `ea_audit.py` | `evidence/ea_audit/` (`audit.txt`, geometry, paths, structure, decomposition) |
| Chart package | `chart_pkg.py` | `evidence/chart_package/` |

**Status.** Nothing is promoted. All results are in-sample development evidence, not validation.

---

## 1. Configuration 1: result (rules frozen at `ba71f3f`, before outcomes)
C1 = original A0 entries without the 15m EMA-classifier consolidation gate, with R3 management.

**Checks, all passed:**
- with the gate kept, `rev2` reproduces A0 intents exactly;
- BASE (A0 × R3) reproduces the committed R3 setup and portfolio ledgers;
- stop-event audits;
- perturbation **with regeneration** of the 15m fractals and 5m swings: 40/40 unchanged;
- reserved sessions, duplicates, latency and fill limits.

| Book | BASE A0 × R3 | C1 × R3 | Δ (95% CI) | Class |
|---|---|---|---|---|
| Setup | 153 trades, +14.65R, exp +0.096, PF 1.19, 56.9% profitable, DD 22.45R, 3 positive years | 161, +17.24R, +0.107, 1.21, 57.1%, **DD 23.35R**, 3 | +2.59 [−3.51, +9.42] | directionally supported |
| Portfolio | 146, +16.10R, +0.110, 1.22, 57.5%, DD 18.64R, 5 | 154, +18.69R, +0.121, 1.24, 57.8%, DD 19.53R, 5 | +2.59 [−3.51, +9.42] | directionally supported |

Benchmarks are preserved: A0 × R1 +8.22 / +10.38R and A0 × R0 +5.86 / +8.02R (setup / portfolio).

**Attribution (setup = portfolio; no capacity changes)**

| Class | Trades | Net R | Notes |
|---|---|---|---|
| Unchanged | 152 | | |
| **Moved earlier** | 1 | +1.04 | QQQ 2020, 120 min earlier; +1.07 in BASE |
| **New** | 8 | +2.62 | 62.5% profitable. 2018 −1.04, 2019 +3.13, 2020 +0.13, 2021 +0.40; SPY +4.60, QQQ −1.99 |
| Lost | 0 | | |

- 39 opportunities produced decision rows absent from BASE: the 34 new ones plus moved rows. 9 filled (8 new, 1 moved).
- 25 were rejected by the plan: 11 by the room rule, **8 by the natural minimum**, 6 by the cap.
- 5 ended as duplicate submissions, outside the decision window, or stale.
- The other moved A0 opportunities kept their original fills.

**Frozen decision: REJECT C1, keep A0 entries.**
- Criterion 2 failed: setup drawdown 23.35R vs 22.45R. The one new 2018 QQQ loss (−1.04R) falls inside the 2016–2019 drawdown.
- Criteria 1, 3, 4 and 5 passed, and all four portfolio no-deterioration criteria (6–9) passed.
- The rejection is narrow (0.90R) and the gain is in-sample, 2.6R across 9 trades. Neither direction is strong evidence.

---

## 2. Entry geometry: the natural-risk minimum (priority root cause)

### 2.1 The interaction, verified against the implementation
- **Plan rule** (`model.price_plan`): reject if `close − stop ≤ ATR_q` or `close − stop < max(0.4·ATR_q, $0.20)`.
- **Stop:** `I − 0.05·ATR_q`.
- **Invalidation for immediate rows** (`engine_v2.fam_a`): `I = edge − 0.25·ATR_k`, where ATR_k is the ATR at the breakout bar. This held on all 451 A0 rows that reached the plan, for horizontal areas and 1H trendlines alike: the trendline edge is the projected trendline value at the breakout bar.
- **Therefore:** `close > edge + 0.95·ATR_q − 0.25·ATR_k`. The required trigger close is **0.694 ATR above the broken edge** (median; IQR 0.689–0.699).
- **Price allowance:** the plan tests the decision **close**, not the limit, so the $0.02 allowance does not enter the natural test. It enters the cap and room tests.
- **Engine agreement:** the recomputed flag matches the engine's reason on every row (82 natural rejections).
- **With the other entry rules:**
  - the breakout close needs only ≥ edge + 0.15 ATR;
  - the trigger close must exceed T (the breakout-bar high) by at most 0.5 ATR.
  - So the natural rule is what sets the entry distance. Executed A0 trades fill a median **1.12 ATR above the edge**, while their breakout bar closed only 0.59 ATR above it.

### 2.2 The audit questions

| Question | Finding |
|---|---|
| Why introduced | B1 step 11 (`strategy_steps/B1_STEPS.md`): reject if natural risk ≤ 1 ATR15, measured historically at the next-open **fill**. The corrected contract moved the test to the decision close because the fill is unknown at decision (`b1v2/REVIEW.md`). The step document records no reason. In the historical sequence it was the last rule added (A2 → B1) |
| Did its historical benefit come from retests? | **Yes.** A2 → B1 removed 116 trades: **37 immediate, +3.77R** (historical prices; +3.77R target-capped too, since the cap only reprices gap targets, which affected retest and continuation exits), 69 retest (−3.19R; −7.46R capped) and 10 continuation (−0.13; −3.04R capped). Book Δ was −0.32R historical and +2.86R capped. All of the capped "benefit" came from retest and continuation removals. **Verified** against `rule_attribution/evidence/attribution.json` |
| Did it benefit immediate breakouts on its own? | **No evidence that it did.** Historically it removed net-positive immediate trades (+3.77R). Under corrected execution, the rejected rows have **no executable outcome**, so its corrected effect is **unknown**. The +3.77R must not be read as corrected executable profit: historical fills, a different stop measurement point, and the pre-cap entry |
| How many valid immediate opportunities it rejects | 82 of 451 A0 opportunities that reached the plan (18%). **54 fail on the natural minimum alone**: no cap or room failure. 2016 10, 2017 7, 2018 9, 2019 10, 2020 9, 2021 9; 51 zones, 3 trendlines |
| Did it delay entries that later qualified? | **No: it kills them.** A natural rejection is **terminal**. The rearm rule needs T or I to move by more than 0.1 ATR, and immediate rows never move either. 0 of 153 filled trades had an earlier natural rejection, and all 82 rejected opportunities never filled. 51 of the 54 natural-only rejections were the first bar after the breakout, the same timing as 101 of the 153 filled trades |
| Did it undermine earlier-entry experiments? | **Yes, mechanically.** Focused-cycle A1 (5m earlier entry): **182** natural rejections vs 82 for A0; E5: 197. The focused report recorded 15 A1 opportunities lost because "the earlier entry sat too close to the stop". Earlier entries are closer to the edge, so this rule removes them by construction. The negative A1 result (−6.09R) is confounded with this |
| Overlap with displacement and trigger confirmation | Little overlap with displacement: of 148 candle-accepted rows failing the natural rule, **102 pass displacement** (natural-only rejections sit a median **2.0 ATR** above EMA20). Momentum: 109 of 148 pass. Against the trigger and extension rules it is a **conflict**: the extension cap limits how far above T the close may be, and the natural rule demands distance from the edge. A breakout bar whose high is less than about 0.2 ATR above the edge can qualify only via a close at the top of the extension window. 2 of 451 rows were outright impossible |
| Untradeable or structurally invalid risk if removed | **Structurally valid:** the stop stays 0.30 ATR beyond the broken edge, on the far side of the boundary. **Economically, partly marginal.** The 54 natural-only rows have planned risk median **0.94 ATR ($0.41)**, minimum 0.67 ATR. **14** of them still fail the existing $0.20 / 0.4 ATR floor, which would stay. **27** would carry stressed cost ≥ 10% of risk: costs already run 8–12.5% of risk for executed trades in 2016–2017 |

### 2.3 Descriptive association
Among executed trades, distance above the edge does **not** separate fast failures from the rest:

| | Fast failures | Others |
|---|---|---|
| Trigger close above edge | 1.09 ATR | 1.11 ATR |
| Breakout close above edge | 0.54 ATR | 0.60 ATR |

The lowest fill-distance tercile made +5.95R against +12.41R for the middle tercile and −3.71R for the top. That is a descriptive association, not a causal one.

---

## 3. Structural recognition
Descriptive; A0 × R3 setup book, 153 trades. Every subgroup here is small.

| Dimension | Findings |
|---|---|
| Zone polarity (swings inside the broken zone) | H (resistance from swing highs) 102, **+13.04R**; mixed HL 28, +3.37; **L (zone built from swing lows) 15, −1.71**; trendline 8, −0.05 |
| Previously violated level (any 15m close above it in the prior 5 sessions) | **78 trades, +1.98R, 20 fast failures** vs fresh 75, **+12.67R**, 10 fast failures |
| Zone sources | 1h + 4h swing zones **43, −5.55R (12 fast failures)**; 1h + PD 17, +5.73; PW 6, +4.41 |
| Range boundary vs internal (vs the 30-session 1h controlling high) | Breakouts at or above the high 33, −0.60R; within 2 ATR below 13, −0.16; **more than 2 ATR below (internal) 107, +15.40R**. Contrary to a "range-boundary is better" prior |
| Overhead room (next significant area) | < 1 ATR 40, +4.12R; 1–2 ATR 12, +3.47; > 2 ATR or none 101, +7.06. No clear gradient |
| **Bearish-1H cohort, verified in both books** | Setup 44 trades, **+15.61R**; portfolio 40, **+15.61R**. Bullish −0.85 / +0.43; neutral −0.11 / +0.05 |
| Causal confirmation delay | 1h major swings are confirmed a median 1,118 minutes after their extreme, overnight included. So the "1H structure" state at decision often reflects swings from the prior session or earlier, which may explain bearish-1H breakouts being early transitions |
| Zone merging | Areas within 0.25 ATR merge, and strength sums source weights. Merged 1h + 4h zones are the weakest group above. Chart review is needed to see whether merging joins levels of different polarity |

**Not proposed, per the directive:**
- no mandatory bullish alignment: the bearish-1H cohort is the strongest;
- no zone-age rule;
- no resistance-only rule.

The violated/reclaimed and polarity associations are **hypotheses for the chart review**.

---

## 4. Read-only trade decomposition (A0 × R3)

| | Setup | Portfolio |
|---|---|---|
| Gross R | +24.37 | +25.15 |
| Base costs (R) | 4.86 | 4.53 |
| Stressed costs (R) | **9.72** | 9.05 |
| Net R, planned risk | +14.65 | +16.10 |
| Net R on actual fill-to-stop risk | +14.78 | +15.74 |

**Entry distances (median)**

| Measure | Median |
|---|---|
| Breakout close above the edge | 0.59 ATR |
| Trigger close above the edge | 1.11 ATR |
| Fill above the edge | 1.12 ATR |
| Trigger close minus EMA20 | 2.48 ATR |
| Breakout close to fill | 16 min (most trades trigger on the next 15m bar) |

**Risk:** planned risk median 1.47 ATR; actual / planned median 1.00 (min 0.73); fill-to-TP1 reward : risk median 1.00.

**Overnight exposure (setup)**
- Trades held overnight **before TP1**: 56, +10.21R; not held: 97, +4.44R.
- Trades holding a runner overnight **after TP1**: 15, **+29.08R**. All other trades: 138, −14.43R.
- **The strategy's net result depends on a few overnight runners.**

**Adverse gaps:** 7.52R lost beyond the stop on 15 trades, through stop gaps.

**Initial-stop exits (66)**
- 48 lost the broken boundary on a 15m close before the stop, i.e. structural invalidation.
- 18 were stopped while the boundary held on closes. **12** of those reached the TP1 price later in the window: ordinary corrections.

**Fast failures (30, MFE < 0.25R)**
- Decision-time medians are indistinguishable from the rest: edge distances, EMA20 distance, timing and planned risk are all within a few hundredths of an ATR.
- By year: 2016 10, 2018 7, 2021 9.

**Portfolio capacity:** 7 setup trades excluded, −1.45R (2016 −1.28, 2017 −1.26, 2018 −1.28, 2019 +2.53, 2020 +0.89, 2021 −1.06). No portfolio-only trades.

**2016:** gross −10.75R before costs (2.71R), 34.5% TP1, 10 of 29 fast failures. **Costs do not explain 2016.**

---

## 5. Implementation and accounting audit

| Item | Finding |
|---|---|
| Planned vs actual risk and sizing | One planned-risk unit per trade. Planned ρ = anchor limit (close + $0.02) − stop; the fill may sit up to the cap (close + 0.25ρ). Actual / planned median 1.00, min 0.73. Both R bases are reported (§4); they differ by 0.13R (setup) and 0.36R (portfolio). **No defect** |
| 2016 indicators and classifier | Data starts 2016-01-04 (no earlier history in the development archive). The 15m EMA warm-up ends 2016-01-07. The EMA classifier's first classified state is **2016-12-29 (SPY) / 2016-12-30 (QQQ)**, set by its specified 250-session trailing percentile window (`lab5/ema/spec.py` rule 10: "no shortened window, no backfill"). **Specified behaviour, not a software defect** |
| 2016 zone and structure history | Significant areas per 15m bar: 2016Q1 3.9 (SPY) / 4.2 (QQQ), rising to 5.0–7.1 by 2016Q2–Q4; 2017+ mean 5.4 / 5.1. The inventory is **thinner only in Q1 2016**, because the 1h/4h swing sources live 30/60 sessions. A partial initialization effect; it does not explain all of 2016 |
| Fixed-dollar friction relative to planned risk | Stressed cost / ρ, mean, QQQ / SPY: 2016 10.4% / 8.4%; 2017 12.6 / 9.1; 2018 7.1 / 5.9; 2019 7.9 / 5.6; 2020 2.8 / 4.2; 2021 3.7 / 4.1. A structural headwind in early years: 2017 is gross +0.76R but net −0.57R |
| Causal swing, trendline and zone confirmation | Zones use swing confirmation times (`raw.c`) and live windows. Runner references require confirmation ≤ t₀, and perturbation with structure regeneration leaves them unchanged (40/40). Earlier prefix tests on 1H/15m structure (Stage 1, Phase 2) also stand |
| Decision-time snapshots | `plan_for` receives `X['zones'][jd]` (`b1v2.replay`); `targets_for` uses the same snapshot |
| Reserved sessions and overnight exits | 0 entries on reserved sessions (asserted in every run). **1 exit on a reserved session**: SPY A+1:17272, entered 2018-08-24, target-gap fill at the 2018-08-27 open. Under the owner's 2026-12-09 development-data decision, reserved sessions are skipped **for entries only** and stay in the minute data. **Within the contract, not a defect.** It is flagged for awareness |
| Runner-stop activation | New stops apply from the minute after the target fill. Each sits strictly below that minute's low and is confirmed at t₀ (verified for every stop event in R2/R3/C1) |
| Execution contract | **Unchanged.** No defect demonstrated |

---

## 6. Chart evidence (`evidence/chart_package/`, see its README)
- **45 examples**, 9 predetermined categories × 5, chronologically spaced: successful, fast failure, ordinary stop, 2016 failure, bearish 1H, delayed entry, early entry, natural-rejected (not executed), EMA-excluded winners.
- 27 examples belong to more than one category; all memberships are listed.
- Each example has two charts:
  - a decision-time chart (4H/1H/15m/5m, completed bars only, with areas, trendline, EMAs, edge, T, I, stop, anchor and TP1–3);
  - a separate outcome chart.
- Decision and outcome ledgers are kept apart.
- No owner labelling is required.

---

## 7. Recurring problems and regressions

| Problem | Status |
|---|---|
| Entry failures | Unresolved: 30 fast failures, indistinguishable at decision time on every measured feature |
| 2016 | Unresolved: gross −10.75R, sparse Q1 area history, no classifier (specified), high friction share |
| Drawdown 2016–2019 | 18.6–23.4R; objective ≤ 15R |
| Dependence on overnight runners | 15 trades produce +29R. A concentration risk; also a reason not to flatten before TP1 (not proposed) |
| C1 | Rejected narrowly; A0 entries kept |
| Objectives | A0 × R3 portfolio: 57.5% / +0.110R / PF 1.22 / DD 18.6R, against 65–75% / +0.30 / 1.75–2.0 / ≤ 15R |

---

## 8. Proposed next evaluation: one structural correction

### Remove the "close − stop ≤ 1 ATR" clause of the natural-risk minimum for immediate breakouts (Configuration N)

**Root cause.** For immediate breakouts the invalidation is fixed at edge − 0.25 ATR. The ≤ 1 ATR clause therefore:
- forces every entry to trigger at least ~0.70 ATR above the broken boundary;
- rejects 18% of A0 opportunities that reach the plan (54 on this rule alone, 51 on the first bar after the breakout);
- **ends those opportunities permanently** (no rearm);
- mechanically defeated the earlier-entry experiments (182 rejections in focused A1).

Its historical benefit came from retest and continuation trades, which are now disabled. The immediate trades it removed historically were net positive (+3.77R, historical pricing).

**Exact correction**
- In the plan for setup A immediate rows, **reject only if `close − stop < max(0.4·ATR_q, $0.20)`**. That clause already exists in `price_plan`.
- Delete only the `close − stop ≤ ATR_q` clause.
- Everything else is unchanged:
  - A0 recognition and EMA gates, extension, candle acceptance;
  - the original stop (I − 0.05 ATR);
  - the 2.5 ATR cap, the room rule, the cap of close + 0.25ρ;
  - R3, costs, three sessions, portfolio limits.
- Implement it as a `plan_for` wrapper in a new module (as `rev2` did for entries), leaving `model.price_plan` and the frozen contract untouched.
- **No replacement threshold** is introduced.

**Expected effects** (outcome-blind; to be measured)

| Effect | Expectation |
|---|---|
| Opportunities | Up to **40 more**: 54 natural-only, minus 14 still below the existing floor. The 28 natural rejections that also fail the room rule stay rejected |
| Entry timing | Earlier: these rows trigger a median 0.59 ATR above the edge, against 1.11 ATR for executed trades |
| Risk | Smaller: median 0.94 ATR ($0.41) vs 1.47 ATR. The same R target is a shorter price move. TP2/TP3 are farther away in R terms |
| Missed winners | Recovered only if early breakouts follow through. Historically the removed immediate trades were positive; corrected evidence does not exist |
| False signals | Possibly more ordinary-correction stop-outs, with the stop 0.30 ATR beyond the edge. 18 of 66 current initial stop-outs happened with the boundary intact |
| Friction | **About half** of the newly admitted rows (27 of 54) would carry stressed cost ≥ 10% of risk |

**Potential regressions**
- cost drag in 2016–2017;
- more noise stop-outs;
- portfolio capacity taken by earlier entries;
- 2016 unaffected or worse (10 of the 54 are in 2016).

**Why previous similar attempts failed.** The earlier-entry tests (focused A1 5m entry, E5) moved the entry closer to the edge **while keeping this rule**, so they lost more opportunities to it than they gained. No test has ever removed the clause for immediate breakouts under corrected execution.

**Simpler alternatives considered**

| Alternative | Why not |
|---|---|
| Keep A0 unchanged | The baseline |
| Allow a rearm after a natural rejection | Would delay entries further, the opposite of the hypothesis |
| A smaller ATR multiple | A replacement threshold, excluded by the directive |

**Predetermined criteria** (to freeze before the run if authorized). N vs A0 × R3, setup book; retain only if **all** hold:
1. Class at least directionally supported.
2. Realized drawdown not deeper.
3. Positive years not fewer.
4. Profitable-trade percentage not lower.
5. Net expectancy per trade not lower.
6. The N-only trades have aggregate net R > 0 **after stressed costs**.

Plus **no material portfolio deterioration**, as defined for C1:
7. Δ net R ≥ 0.
8. Drawdown no more than 1.0R deeper.
9. Positive years not fewer.
10. Profitable-trade percentage no more than 1 point lower.

**Reporting:** N-only trades by year and instrument, cost / ρ, MFE/MAE, the boundary-held and boundary-lost classes for stop-outs, actual-risk R, and the matched opportunity table.

**Single change; nothing bundled.** If authorized, it is evaluated once on the development data, against A0 × R3 (primary) and A0 × R1 (benchmark).

---

## 9. Unresolved questions for review
1. **C1's narrow rejection** (0.90R of drawdown): should it stand as frozen? The recommendation is yes; it is not re-tested.
2. **Configuration N's cost exposure:** about half of the admitted rows have stressed cost ≥ 10% of risk. Accept as part of the test, or treat it as a reason not to run?
3. **Chart-review hypotheses** (polarity, previously violated levels, merged 1h + 4h zones, the bearish-1H transitions): kept as hypotheses, with no filter until the chart review reports.
4. **The one exit on a reserved session** is within the 2026-12-09 contract. Should exits on reserved sessions be excluded or reported separately in future runs? That would be a contract question, so no change was made.
