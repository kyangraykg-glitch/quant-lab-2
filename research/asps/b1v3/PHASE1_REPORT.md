# B1 V3 Phase 1: entries and stops (consolidated report)

**Frozen rules:** `PHASE1_SPEC.md`, `phase1_spec.json`, `phase1_spec.sha256`, committed and pushed in `8c5bc2d` before any Phase 1 outcome was computed.

**Code**
- `phase1.py`: the arms, matching, counterfactuals and charts;
- `p1_evidence.py`: the pre-freeze evidence review;
- `test_phase1.py`: 8 synthetic tests.

**Evidence**
- `evidence/phase1/` and `evidence/phase1_review/` (each has `SHA256SUMS`);
- trade ledgers: `*_trades.csv.gz`;
- order and funnel ledgers: `*_orders.csv.gz`;
- 5m decision ledger: `e5_decisions.csv.gz`;
- matching: `match_*`;
- stop-out classes: `stopouts_*.csv`;
- missed-winner counterfactuals: `counterfactual_*`;
- charts: `charts/`.

**Scope:**
- Setup A, long only;
- SPY and QQQ 2016–2021 development data, reserved sessions masked;
- original management, +1R target and 3-session holding throughout;
- one run, credential-free.

No restricted data was accessed. Phase 2 was not started.

## 1. Bottom line

**Neither Phase 1 revision is supported.**
- The 5m entry (E5) and the breakout-candle stop (S1) each reduce stressed net R and expectancy. Their combination is worse still.
- The original 15m breakout entry and the original stop stay the reference for Phase 2.

The review did surface three evidence-backed hypotheses for reviewer decision (§6). None of them is adopted here.

## 2. Implementation changes and exact rules (as frozen)

**E5: 5m entry**
- **Recognition is unchanged:** frozen `fam_a` (significant zone or 1H trendline, 0.15 ATR15 break, duplicate and 1H veto), plus the breakout-candle acceptance (body ≥ 0.3, close in the upper half).
- **Decision:** the first of the three 5m bars inside the next 15m bar whose close is strictly above the breakout-candle high T, and that also satisfies:
  - extension: close − T ≤ 0.5·ATR15;
  - 15m EMA5 > EMA9;
  - displacement: 5m close − EMA20₁₅ ≥ 0.5·ATR15, and the 15m state is not consolidation.
  These are evaluated on the last *completed* 15m bar. A bar that fails one check passes to the next 5m bar. No fourth bar is used, and no later 15m bar.
- **Dropped:** the 15m trigger-candle upper-half rule, because that candle is incomplete at a 5m decision.
- **Not added:** any 5m EMA or 5m candle condition.
- **Plan and execution:** frozen capped plan, contract and portfolio rules.

**S1: breakout-candle stop**
- Structural reference I′ = min(broken level − 0.25·ATR15, breakout-candle low).
- Stop = I′ − 0.05·ATR15.
- Never tighter than the original, never moved, risk-normalized. The +1R target follows the new risk.

**Unchanged and reviewed**
- the 0.05 ATR buffer;
- the natural minimum of > 1 ATR15;
- the 2.5 ATR15 cap;
- the significant-area room rule.

The reasons are in `PHASE1_SPEC.md` §1.4.

## 3. Verification

| Check | Result |
|---|---|
| A0 reproduces the V2 Setup A ledgers exactly (setup 153, portfolio 146): instrument, opp, t, e, xi, fill, exit, why, R | pass, both books |
| E5 decision strictly inside the next 15m bar, (t15[k], t15[k+1]] | pass (all) |
| E5 trigger close > T | pass (all) |
| E5 future-data perturbation: every 5m and 15m value after the decision corrupted; decision unchanged | 60 / 60 |
| S1 stop never tighter than the original, in matched and all trades | pass |
| Synthetic tests (`test_phase1.py` 8, `test_stage1.py` 4) | 12 / 12 pass |
| Execution asserts in every arm: latency 1 min, fill ≤ limit, no reserved sessions, one fill per opportunity | pass |

## 4. Results (stressed $0.04; R per trade unless stated)

### 4.1 Portfolio book (the primary comparison)

| Arm | n | Win | Gross E | Stressed E (CI) | PF | Net R | Avg W / L | Target hit | Realized DD / underwater |
|---|---|---|---|---|---|---|---|---|---|
| **A0** original | 146 | 56.2% | +0.084 | +0.022 [−0.153, +0.174] | 1.04 | **+3.22** | +0.93 / −1.14 | 56.2% | 17.5 R / 2,128 d |
| E5 5m entry | 157 | 53.5% | +0.063 | −0.006 [−0.171, +0.157] | 0.99 | −0.90 | +0.91 / −1.06 | 53.5% | 16.1 R / 2,118 d |
| S1 candle stop | 149 | 57.7% | +0.052 | −0.009 [−0.246, +0.174] | 0.98 | −1.33 | +0.93 / −1.30 | 57.7% | 21.4 R / 2,175 d |
| E5S1 | 182 | 51.6% | −0.008 | −0.074 [−0.255, +0.094] | 0.87 | −13.55 | +0.92 / −1.14 | 51.6% | 20.5 R / 1,219 d |
| *A0f (diag.: first bar only)* | 98 | 58.2% | +0.124 | +0.063 [−0.165, +0.256] | 1.13 | +6.14 | +0.93 / −1.14 | 58.2% | 14.0 R / 1,810 d |
| *S1T0 (diag.: S1, original target)* | 150 | 59.3% | +0.099 | +0.039 [−0.118, +0.183] | 1.08 | +5.80 | +0.84 / −1.13 | 59.3% | 15.5 R / 2,089 d |
| *E5S1T0 (diag.)* | 183 | 56.8% | +0.054 | −0.012 | 0.97 | −2.22 | +0.78 / −1.05 | 56.8% | 13.6 R / 2,118 d |

**Classification (frozen §4).** Each Δ is the difference in weekly net-R sums, with a week-block 95% CI.

| Comparison | Δ net R | 95% CI | Class |
|---|---|---|---|
| E5 vs A0 | −4.12 | [−24.9, +16.1] | **not supported** |
| S1 vs A0 | −4.55 | [−30.5, +17.9] | **not supported** |
| E5S1 vs E5 | −12.65 | [−36.3, +8.6] | **not supported** |
| E5S1 vs S1 | −12.22 | [−38.9, +18.9] | **not supported** |
| E5S1 vs A0 | −16.77 | [−43.6, +8.7] | **not supported** |
| A0f vs A0 (diagnostic) | +2.93 | [−10.8, +17.5] | directionally supported (diagnostic only) |

The setup book gives the same classes. Its figures: A0 +1.26 (153), E5 −2.02 (160), S1 −2.38 (159), E5S1 −14.98 (187), A0f +2.33 (101).

### 4.2 Entry quality (setup book)

| | A0 | E5 |
|---|---|---|
| Median fill above T | 0.34 ATR15 | 0.25 ATR15 |
| Median minutes from breakout close to fill | 16 | 6 |
| Win rate | 55.6% | 53.1% |
| Median MFE / MAE (R) | 0.89 / 0.74 | 0.88 / 0.70 |
| MFE < 0.25 R | 30 | 38 |
| Stop-outs: genuine / stop placement / ordinary / premature | 25 / 18 / 13 / 6 | 27 / 24 / 8 / 8 |

**Opportunities filled by both (96)**
- E5 filled a median 5 minutes earlier, at about the same price (median 0.00 ATR, mean −0.04).
- ΔR is +1.84 in total.

**Lost by E5 (57 A0 trades, +3.79 R, 33 winners)**

| Reason | Trades | Of which winners |
|---|---|---|
| Natural-minimum rejection | 19 | 12 |
| No 5m close above T within three bars (these were A0's delayed entries) | 20 | 10 |
| Room rule | 7 | 5 |
| Duplicate-window rule | 5 | 2 |
| Extended or no displacement | 6 | 4 |

**New with E5:** 64 trades, −1.33 R, 50% win.

**Main mechanism.** Earlier, lower 5m entries sit closer to the broken level. Natural-minimum rejections rise from 82 to 197.
- Counterfactually, those 197 rejected decisions would have lost −27.0 R at 51% win, so the inherited minimum is protecting E5.
- Among E5 fills, the third 5m bar (the same moment as the 15m decision) did worst: 32 trades, −5.99 R. This is an observation, not a selection.

### 4.3 Stop effect

**On the 136 opportunities filled by both A0 and S1**, S1 improved ΔR by +4.38.

**What lost it**
- 23 S1-only trades (−7.76 R). The wider stop admits entries that A0's natural-minimum rule had rejected.
- Longer holds: median 206 vs 157 minutes.
- More overnight exposure: S1 overnight −6.47 R on 64 trades vs A0 +4.36 R on 54. Stop gaps cost −29.5 R vs −19.8 R.
- Average loss deepened to −1.30 R.

**With S1's wider stop and the original absolute target (S1T0)**
- Win rate rises to 59.3% and net R to +5.80.
- The +1R-of-a-wider-risk target (a farther target) and the longer exposure are what hurt S1, not the stop location.
- This is a diagnostic. S1T0 has a reward below 1R (avg win +0.84), and it was not a frozen candidate.

### 4.4 Missed winners: counterfactuals of rejected decisions

Fill at the arrival open + $0.02 ignoring the cap, frozen exit, setup book, one per opportunity. None of these opportunities was filled later.

| Rejection | A0 | E5 | S1 |
|---|---|---|---|
| Significant opposing area inside 1R (room rule) | 111: **62% win, +13.4 R** | 124: 57%, +2.3 R | 125: **67%, +31.3 R** |
| Natural minimum (≤ 1 ATR) | 82: 55%, −3.8 R | 197: 51%, −27.0 R | 47: 60%, +1.9 R |
| Swing cap (> 2.5 ATR) | 98: 38%, −17.0 R | 66: 33%, −15.8 R | 115: 41%, −12.6 R |
| Opening price outside the cap | 7: 86%, +2.3 R | 3: 100%, +1.7 R | 5: 80%, +1.2 R |

**Reading the table**
- The 2.5 ATR cap removes losers consistently.
- The natural minimum removes losers for 5m entries and is about neutral for 15m.
- The **room rule removes winners** in every arm. These are ex-post counterfactuals without portfolio constraints, so they are not results.

### 4.5 Drawdown and consistency (A0 portfolio)

**Drawdown:** max realized 17.5 R. Underwater from 2016-03-01 for 2,128 days, recovered only in late 2021.

**Net R by year**

| 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|
| −11.4 | +1.2 | +1.1 | −0.7 | +5.7 | +7.3 |

The 2016 loss alone explains most of the drawdown depth. No arm fixed it: 2016 is negative in every arm, and E5 and S1 deepen it.

**Costs:** friction is 9.1 R across 146 trades, which is the gap between gross (+0.084) and stressed (+0.022) expectancy.

**Same-session vs overnight (setup book):** −3.1 R vs +4.4 R.

### 4.6 Charts

**`charts/equity_portfolio.png`:** the four portfolio equity curves.

**`charts/entry_*.png`** (5m bars with the breakout high, both arms' fills, stops and targets):

| Examples | Selection |
|---|---|
| 3 opportunities filled by both | the largest A0–E5 timing differences |
| 3 A0 winners missed by E5 | the earliest such cases |
| 2 E5-only trades | the earliest such cases |

The owner does not need to review them; the conclusions above do not rely on chart reading.

## 5. Continuation (Setup B): reviewed, not re-run

| Stage 1 M1 stop-out class | Trades |
|---|---|
| Premature entry | 11 |
| Genuine invalidation | 6 |
| Ordinary penetration | 1 |
| Stop placement | 0 |

- **Premature entry** means the correction low failed on a closing basis and price reached the old target only later, from a lower low.
- **Stop placement (0):** no correction extreme lay inside a significant zone, so the zone-edge stop would change nothing.
- **Conclusion:** B's 12 later-winning stop-outs are an **entry-quality problem** (entering before the correction completed), not stop placement.
- **Recognition review warranted.** A correction-completion rule would be a new structural definition, so it is not invented here (§6.4).

## 6. Remaining weaknesses and hypotheses (not validated)

1. **Delayed breakout entries.**
   - Removing entries after the first 15m bar (A0f) is directionally positive in every view: V2 ledger +2.33 vs −1.07 R; portfolio +6.14 R; drawdown 14.0 R; underwater 1,810 days.
   - It is consistent with the earlier V3 and V2 lessons.
   - Its CI includes 0 and it is in-sample. It is a **simplification** (one fewer rule path), for reviewer decision.
2. **Room rule.**
   - The "significant opposing area inside 1R" rejections would have won 62–67% of the time.
   - This is the largest missed-winner source in every arm. It is untested as a change, ex-post, and portfolio-unconstrained.
3. **Target and stop coupling.**
   - S1 failed through its farther +1R target and longer, overnight exposure.
   - S1T0 is better, but it changes the target construction, which is a Phase 2 matter.
4. **B entry timing.** 11 of 18 stop-outs were premature entries. A recognition revision needs a defined, non-arbitrary correction-completion rule.
5. **2016 and drawdown duration.** A0 2016 is −11.4 R. Underwater about 5.8 years. Family A's regime dependence remains unexplained.
6. **Weak edge.**
   - A0 is +0.022 R per trade, with a CI spanning about ±0.16.
   - Win rate is 56%, against the 65–75% aim.
   - Costs consume about 75% of the gross edge.

## 7. Critical audit

**Excessive restrictions / redundant confirmation**
- The 15m EMA and displacement conditions bind about a third of breakouts each, so they are not redundant.
- The trigger-candle rule conflicts with 5m timing and was dropped there.
- The natural minimum turns out to protect against 5m noise.
- The room rule looks excessive (§4.4). Not changed.

**Missed winners / delayed entries**
- Measured directly: E5 lost 33 A0 winners, mostly to the natural minimum and to its 3-bar window.
- Delayed 15m entries are net negative. A0f is the evidence.

**Premature entries / lower-timeframe noise**
- E5 has more trades that never moved 0.25 R (38 vs 30) and a lower win rate.
- Third-bar E5 entries were worst.
- The 5m entry confirmed the APv1 finding that 5m triggers are no better. **Recurring.**

**Inappropriate structural stops**
- The S1 stop location helped the trades A0 also took (+4.38 R).
- Its +1R-target coupling and extra admitted trades hurt.
- The pre-break swing stop is geometrically infeasible (median 4.7 ATR).

**Premature exits / giveback.** Not addressed in Phase 1 (management frozen).

**Weak directional advantage.** Unresolved: the best arm is +0.06 R per trade, with a CI including 0.

**Extended drawdown.** Unresolved. 2016 dominates. A0f reaches 14 R, but its duration is still about 5 years.

**Unrealistic execution.** None introduced:
- frozen contract;
- 1-minute latency after the 5m close;
- capped limit;
- stop gaps adverse;
- verification passed.

**Unnecessary complexity.** E5 adds a timeframe and no benefit. S1 adds a reference and no benefit. Both are rejected, so the strategy stays simpler.

**Validated vs hypothesis**

| Validated (frozen comparisons, this data) | Hypotheses (ex-post or diagnostic, in-sample) |
|---|---|
| E5 not supported | A0f |
| S1 not supported | the room rule |
| E5S1 not supported | S1T0 |
| A0 reproduction exact | B premature entries |

**Recurring problems**

| Problem | Status |
|---|---|
| Removing confirmation admits losers | **recurring** (E5) |
| Delayed entries worse | **recurring** (confirmed again) |
| Stop widening ineffective | **recurring** (S1 with a +1R target) |
| More trades did not help | **recurring** (E5S1 had the most trades and was worst) |
| Overnight gaps | **recurring** (S1 overnight −6.5 R) |
| Complexity did not help | **recurring** |
| Break-even and trailing | not used |

## 8. Recommended next action

1. **Stop here for independent review**, as authorized.
2. **Keep the original 15m breakout entry and the original stop** as the Phase 2 base, with Setup B on the Stage 1 M1 management.
3. **Reviewer decisions before Phase 2:**
   - (a) whether to adopt "first 15m bar only" (A0f) as a simplification;
   - (b) whether the room rule should be re-examined as a single frozen comparison;
   - (c) whether a B correction-completion rule should be specified for a later entry review.

   Each would be a frozen, single-change comparison.
4. **Phase 2 as planned** (1H thesis management, two-target runner, four sessions), on matched entries.

The S1T0 observation, where the wider stop helped once the target was held at the original price, bears directly on the TP1/TP2 design. Phase 2 should keep the TP1 price construction explicit when stops differ.
