# B1 V3 Focused Entry Improvement Evaluation: consolidated report

**Frozen rules and criteria:** `FOCUSED_SPEC.md`, `focused_spec.json`, `focused_spec.sha256`. They were committed and pushed in `cf27242` before any outcome was computed.

**Code**
- `focused.py`: the arms, checks, matching and charts;
- `cont.py`: the revised continuation trigger;
- `focused_structure_compare.py`: the outcome-blind pre-freeze comparison;
- tests in `test_phase1.py`: 14 in total with `test_stage1.py`.

**Evidence:** `evidence/focused/` and `evidence/focused_review/`, each with `SHA256SUMS`.
- trade and order ledgers per arm and book;
- `a1_decisions.csv.gz`;
- `match_*`;
- `stopouts_*`;
- `B0_stopouts_vs_B1.csv`;
- `charts/`.

**Scope:** SPY and QQQ 2016–2021 development data, reserved sessions masked, long only. Corrected execution and portfolio rules; single +1R target; three sessions. One credential-free run. No restricted data was accessed.

## 1. Bottom line

| Revision | Result vs baseline (portfolio, stressed) | Class (frozen) |
|---|---|---|
| **A1** corrected 5m entry (with upper-half confirmation candle) | −9.31 R vs A0; −5.19 R vs Phase 1 E5 | **not supported** |
| **A2** room rule removed | +3.45 R vs A0, CI [−17.4, +23.9]; expectancy +0.029 vs +0.022 | **directionally supported** (setup book: +8.60 R, also directional) |
| **A12** combined | not run: the frozen criterion requires A1 to be supported | — |
| **B1** continuation with a mandatory change in structure | −7.29 R vs B0, CI [−24.4, +7.2] | **not supported** |

**What carries forward**
- Only A2 meets the frozen carry-forward criterion. It comes with material caveats (§4.2): a deeper drawdown, and a gain concentrated in 2021.
- The original 15m breakout entry stays the breakout entry.
- The original continuation trigger with M1 management stays the continuation baseline. B1's structure rule did remove premature entries, but the trades it kept were worse.

## 2. Exact rules (as frozen)

**A1: corrected 5m breakout entry**
- **Recognition and acceptance are the original:** the `fam_a` breakout of a significant zone or 1H trendline by 0.15 ATR15; breakout candle with body ≥ 0.3 and an upper-half close.
- **Window:** the next three completed 5m bars after the 15m breakout candle completes, in order.
- **Decision:** the first bar that passes all of:
  1. close strictly above the breakout-candle high;
  2. (close − low)/(high − low) > 0.5;
  3. extension ≤ 0.5·ATR15;
  4. 15m EMA5 > EMA9;
  5. displacement: 5m close − EMA20₁₅ ≥ 0.5·ATR15 and the 15m state is not consolidation, all on the last *completed* 15m bar.
- A bar that fails one check passes to the next bar. No fourth bar is used.
- **Plan and execution:** the frozen capped plan and contract.

**A2: room rule removed.** The original 15m breakout intents, with the frozen capped plan, minus only the rejection "significant opposing area inside the planned 1R". Unchanged:
- natural minimum (risk > 1 ATR);
- 2.5 ATR cap;
- cap = close + 0.25ρ;
- the +1R target;
- portfolio rules.

Significant areas are still recorded: all 93 admitted portfolio trades had one inside 1R.

**B1: continuation with a mandatory change in structure.** Identification, lifecycle, invalidation, extension, masks and 1H/4H context are V2 `decide_b`, unchanged.

**Trigger.** A completed 5m close strictly (tick-exact) above the **controlling lower high**. This is the bearish protected reference of the audited `sss.structure.track`, unchanged.
- It runs on B1's 5m bars from the impulse origin, with B1's n = 2 5m fractal swings (available at bar ext + 2).
- **Assignment:** only when a 5m close breaks below the latest confirmed swing low, that is, a close-confirmed lower low. It is the latest swing high of that breaking leg not closed through since.
- **Update:** replaced only on a newer close-confirmed lower low.
- **Consumption:** consumed by the close above it, so a stale reference cannot re-authorize.
- **Eligibility:** the reference must be known after bar b − 1, formed after the impulse-high bar, and stand below P0.

**What is not a trigger:** a wick, or a break of any other swing. The 0.5 ATR height test is replaced by the structure rule; no retest, HL, BOS, 15m candle or EMA gate is added.

**Stop and management**
- Stop methodology unchanged: running correction low − 0.05 ATR15.
- B0 and B1 both use Stage 1 M1 management.

**Comparison criteria (Phase 1 §4)**
- Δ = difference of weekly net-R sums, with a 95% week-block CI.
- **Supported:** Δ > 0, CI lower bound > 0, and expectancy per trade ≥ the baseline's.
- **Directionally supported:** Δ > 0 and expectancy per trade ≥ the baseline's, with the CI including 0.
- **Not supported:** otherwise.

## 3. Verification

| Check | Result |
|---|---|
| A0 equals the Phase 1 and V2 ledgers (setup 153, portfolio 146) | pass |
| E5 equals Phase 1 (160 / 157) | pass |
| B0 setup book equals the Stage 1 M1 ledger: 40 trades, fills, exits, reasons, net R | pass |
| A1: every decision has close > T and an upper-half close | pass |
| A1: future-data perturbation, decision unchanged | 60 / 60 |
| B1: every trigger close is strictly above its reference; the reference was available before the trigger bar | pass |
| B1: future-data perturbation (5m data after the trigger corrupted, fractals recomputed) | 40 / 40 |
| Synthetic tests: A1 candle rule; B1 trigger (a wick through the lower high is not a trigger, the close is) | 14 / 14 |
| Execution asserts per arm: 1-minute latency, fill ≤ limit, no reserved sessions, one fill per opportunity | pass |

## 4. Breakout results

### 4.1 Portfolio and setup books (stressed)

| Arm | Book | n | Win | Gross E | Stressed E | PF | Net R | Target hit | Realized DD | Underwater |
|---|---|---|---|---|---|---|---|---|---|---|
| A0 | portfolio | 146 | 56.2% | +0.084 | +0.022 | 1.04 | +3.22 | 56.2% | 17.5 R | 2,128 d |
| E5 | portfolio | 157 | 53.5% | +0.063 | −0.006 | 0.99 | −0.90 | 53.5% | 16.1 R | 2,118 d |
| **A1** | portfolio | 140 | 52.1% | +0.027 | −0.043 | 0.92 | **−6.09** | 52.1% | 16.4 R | 2,118 d |
| **A2** | portfolio | 234 | 56.8% | +0.092 | +0.029 | 1.06 | **+6.67** | 56.4% | **25.4 R** | 2,089 d |
| A0 | setup | 153 | 55.6% | +0.072 | +0.008 | 1.02 | +1.26 | 55.6% | 21.4 R | — |
| A1 | setup | 143 | 51.7% | +0.021 | −0.050 | 0.90 | −7.21 | 51.7% | 17.7 R | — |
| A2 | setup | 253 | 57.3% | +0.102 | +0.039 | 1.08 | +9.86 | 56.9% | 26.3 R | — |

**Trades per year (portfolio, 2016–2021)**

| Arm | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|
| A0 | 28 | 11 | 28 | 23 | 20 | 36 |
| A1 | 29 | 18 | 25 | 19 | 19 | 30 |
| A2 | 50 | 21 | 46 | 41 | 28 | 48 |

**Friction (stressed R):** A0 9.1, A1 9.9, A2 14.8.

**Excursions** (setup book, median R; fixed windows from the fill minute, whatever the exit)

| | 30 min MFE / MAE | 60 min | 120 min | Lifetime | MFE₆₀ ≥ 0.5 R | Never 0.25 R |
|---|---|---|---|---|---|---|
| A0 | 0.26 / 0.26 | 0.41 / 0.43 | 0.61 / 0.52 | 0.89 / 0.74 | 42.5% | 30 |
| A1 | 0.28 / **0.42** | 0.46 / 0.51 | 0.70 / 0.61 | 0.86 / 0.73 | 46.2% | 35 |
| A2 | 0.24 / 0.29 | 0.39 / 0.40 | 0.58 / 0.53 | 0.90 / 0.73 | 41.1% | 52 |

### 4.2 Matched analysis

**A1 vs E5: what the confirmation candle did**
- 141 opportunities are shared (ΔR +0.08, same fills).
- It removed 19 E5 trades, which were **+3.10 R, 11 winners**, and added 2 losers (−2.16 R).
- The rule removed winners rather than losers.

**A1 vs A0**
- 89 shared opportunities: median fill 5 minutes earlier at the same price; ΔR +1.88.
- **Lost:** 64 A0 trades worth **+9.22 R, 39 winners**:
  - 20 had no 5m close above T in three bars;
  - 15 had no upper-half 5m confirmation;
  - 3 failed displacement and 1 failed extension;
  - 15 were rejected by the natural minimum, because the earlier entry sat too close to the stop;
  - 7 by the room rule;
  - 3 as duplicates.
- **New:** 54 trades (−1.13 R, 50% win).
- **Entry quality**
  - 30-minute adverse excursion is larger: 0.42 vs 0.26 R.
  - 60-minute favourable excursion is slightly higher.
  - The win rate fell to 51.7%.
  - Stop-out classes: 8 premature (vs 6) and 9 ordinary penetrations (vs 13).
- **Conclusion:** the earlier 5m entry takes on more short-term adverse noise and loses more good entries than it gains.

**A2 vs A0**
- All 153 A0 setup trades are retained.
- **Admitted:** 100 setup trades, +8.60 R, 60% win. In the portfolio, 93 admitted trades, +4.23 R, 58.1% win; 5 A0 trades were displaced.
- The Phase 1 counterfactual was +13.4 R. About two thirds of it disappears under realistic capped execution and portfolio constraints.
- **Admitted trades by year (portfolio):**

| | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|
| Trades | 24 | 10 | 18 | 18 | 8 | 15 |
| Net R | −3.66 | +2.44 | +0.81 | −2.93 | −0.31 | **+7.88** |

  Outside 2021 they net −3.65 R.
- **Excess-loss check**
  - Realized drawdown deepens from 17.5 to **25.4 R**, above the 15 R aim.
  - 2016 worsens from −11.4 to −15.0 R.
  - Stop-outs rise from 62 to 99 (setup book).
- The win rate and expectancy per trade hold, so the room rule removes trades of roughly average quality, not its stated "insufficient room" losers.

## 5. Continuation results

| Arm (setup = portfolio) | n | Win | Stressed E | PF | Net R | Avg W / L | Median stop | Median hold | Realized DD |
|---|---|---|---|---|---|---|---|---|---|
| B0 (M1) | 40 | 55.0% | −0.000 | 1.00 | −0.02 | +0.93 / −1.13 | 1.40 ATR | 143 min | 11.1 R |
| **B1** (M1) | **17** | 41.2% | −0.430 | 0.47 | **−7.31** | +0.94 / −1.39 | 1.72 ATR | 1,109 min | 10.1 R |

Excursions, median R:

| | MFE / MAE, 60 min | MFE / MAE, 120 min | Lifetime MFE / MAE |
|---|---|---|---|
| B0 | 0.39 / 0.45 | 0.54 / 0.71 | 0.86 / 0.83 |
| B1 | 0.28 / 0.36 | 0.31 / 0.72 | 0.56 / 1.03 |

**Frequency:** B1 fills 17 times in six years, against B0's 40. No 2018 trades.

**Structural selection (outcome-blind, pre-freeze)**
- 78% of the original triggers did not close above a controlling lower high.
- B1 removed 159 of the 331 opportunities with a trigger and added 30.
- After the replay's plan and portfolio checks, 10 opportunities were filled by both arms: same entries, ΔR −0.15.
- **B0-only:** 30 trades, +1.13 R, **17 winners excluded**.
- **B1-only:** 7 trades, **−6.02 R**, 2 winners.

**The 18 B0 stop-outs, one by one** (`B0_stopouts_vs_B1.csv`; charts `charts/B_*.png`)
- At the original decision, using only information available then, **3 of 18** closes were above the controlling lower high. The revised rule would have blocked the other 15 at that moment.
- B1 traded 5 of the 18:

| B1 entry | Trades | Phase 1 class | B1 outcome |
|---|---|---|---|
| Same bar | 3 | 2 premature, 1 genuine | all stopped |
| 31 bars later | 1 | genuine | stopped |
| One bar earlier | 1 | genuine | stopped |

- **Premature entries avoided: 9 of 11.** Genuine invalidations: 3 of 6 still taken.
- B1's own 10 stop-outs classify as 8 genuine invalidations and 2 premature. Premature entries fell from 11 to 2.
- **But** the trades B1 keeps fail as genuine reversals:
  - stops are wider (1.72 vs 1.40 ATR) after deeper structures;
  - average loss is −1.39 R, including two correlated QQQ/SPY stop gaps from the same 2019-02-06 setup, −2.16 and −2.49 R;
  - median lifetime MFE is only 0.56 R.

**Interpretation**
- A correction that has already printed close-confirmed lower highs and lower lows on 5m is frequently a change of direction, not a pause.
- Requiring that structure removes premature entries, but selects corrections that are more likely to keep falling.
- It also discards most of B0's winners, which entered before any 5m bearish structure formed.
- This is a retrospective observation on 17 trades, not a validated mechanism.

## 6. Remaining weaknesses

- **Breakout edge is still thin.** The best arm, A2, is +0.029 R per trade (95% CI −0.12 to +0.16), with a 56.8% win rate (aim: 65–75%).
- **Drawdown.** 17.5–25 R, with underwater periods of about 5.7–5.8 years. 2016 is negative in every arm.
- **A2's gain is concentrated in 2021,** and it raises friction and drawdown.
- **5m breakout timing** has failed three times now: APv1, E5 and A1.
- **Continuation.** Neither the original trigger (break-even under M1) nor the structural trigger (−7.3 R on 17 trades) has an edge. The sample is too small to separate rules.

## 7. Independent critical audit

**Previous failures reviewed (pre-freeze)**
- APv1 5m pivots, V2 B, Phase 1 E5 and the room-rule counterfactual.
- A1 adds exactly the omitted candle rule. B1 uses the audited tracker rather than an arbitrary pivot.

**Causal reference selection**
- B1 references are confirmed (ext + 2) before the trigger bar.
- Protection is read at b − 1; perturbation is 40/40.
- A1 uses only completed 5m and 15m bars; perturbation is 60/60.

**Redundant confirmation**
- A1's candle rule proved harmful rather than protective: it removed 11 of 19 winners.
- B1 adds no gate beyond the structure rule, and it replaces the height test.

**Premature entries replaced by late entries?**
- A1 is earlier, not later: a median 5 minutes on shared trades.
- B1's shared entries are the same bar. Of the 5 B1 entries on the 18 stop-out opportunities, one was 31 bars later and lost.
- Premature entries were not replaced by late entries. They were removed, with many winners alongside them.

**Excessive restrictions excluding valid opportunities**
- Yes for A1: 39 A0 winners lost.
- Yes for B1: 17 B0 winners lost.
- A2 removes a restriction that was excluding average-quality trades.

**Consistent risk and realistic execution**
- Risk is normalized per trade (R).
- Frozen contract: capped limit, 1-minute latency, adverse stop gaps, stressed costs, portfolio limits.

**Retrospective vs actionable**

| Retrospective | Actionable and causal |
|---|---|
| Phase 1 stop-out classes | the "3 of 18 above the controlling lower high at the decision" count |
| "Premature avoided" | the rules themselves |
| A2's year concentration | |

The Phase 1 room counterfactual was retrospective. A2 now measures it realistically, at about a third of its size.

**Recurring problems**

| Problem | Status |
|---|---|
| Removing confirmation admits losers | not observed in A2 (quality held); observed in A1 |
| Lower-timeframe noise | **recurring** (A1 30-minute MAE) |
| More trades did not help | **partially recurring**: A2 helps net R but deepens drawdown |
| Restrictive confirmations exclude winners | **recurring** (A1, B1) |
| Extended drawdown | **recurring** |

## 8. Recommended next action

1. **Stop for independent review.**
2. **Breakout (A).** Keep the original 15m entry. Treat A2 (no room rejection) as the only candidate carried forward, under the frozen criterion. The reviewer should weigh:
   - its deeper drawdown (25 R);
   - its gain concentrated in 2021;
   - whether significant areas inside 1R should instead inform the structural TP1/TP2 placement in the management phase. Areas are still recorded per trade.
3. **Continuation (B).** Neither trigger has an edge. Do not adopt B1. The structural evidence suggests that the problem is what kind of correction is being entered (corrections that turn into reversals), not trigger timing. Re-specifying B is a design decision for the owner, not a parameter change.
4. **Then the management phase,** on matched entries: 1H thesis management, two targets with a structural runner, four sessions. Use A0 (and A2 if approved) and B0 with M1.
