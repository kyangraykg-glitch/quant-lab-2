# B1 D5 (Direct 5m Breakout Entry): Single Evaluation, Critical Review and Recommendation

**Run context**
- **Frozen implementation:** `ce160a7`.
- **Evaluation script:** `b1d5_eval.py`, committed with its checksum in `e69c372` before any D5 outcome.
- **Run:** one, completed on the first attempt, with every integrity and in-run check passing:
  - frozen checksums;
  - A0 × R3 and N re-runs equal to their committed ledgers;
  - D5 execution timing, cap, reserved sessions, one trade per opportunity;
  - R3 runner-stop integrity.
- **Data:** SPY/QQQ 2016–2021 development data only.
- **Evidence:** `evidence/d5_eval/` (results, ledgers, execution record, `SHA256SUMS`); run log `evidence/d5_eval_run.log`.

## Decision: **REJECT D5.** Every pre-registered criterion fails in both books. No objective is met.

---

## 1. Results (stressed costs unless stated)

| | A0 × R3 setup | D5 setup | A0 × R3 portfolio | D5 portfolio |
|---|---|---|---|---|
| Trades | 153 | 244 | 146 | 243 |
| Gross / base / **stressed net R** | +24.37 / +19.51 / **+14.65** | +4.97 / −8.05 / **−21.07** | +25.15 / +20.62 / **+16.10** | +6.22 / −6.71 / **−19.64** |
| Expectancy | +0.096 | **−0.086** | +0.110 | −0.081 |
| PF | 1.19 | 0.84 | 1.22 | 0.85 |
| Win rate | 56.9% | **49.6%** | 57.5% | 49.8% |
| Max DD (R); longest underwater | 22.4; 1,709 d | 24.0; 1,247 d | 18.6 | 24.0 |
| Average win / loss | +1.08 / −1.20 | +0.91 / −1.06 | | |
| TP2 / TP3 rate | 21.6% / 13.3% | 4.5% / 0% | | |
| Costs (R) | 9.7 | **26.0** | 9.1 | 25.9 |
| Positive years | 3 | 2 | 5 | 2 |
| Ex-top-15 | −21.0 | −40.7 | −19.4 | −39.3 |
| SPY / QQQ | +9.35 / +5.30 | −15.01 / −6.05 | | |
| Intraday / overnight | −16.5 (85) / +31.1 (68) | −19.95 (242) / −1.12 (2) | | |

**Supporting statistics**
- Expectancy difference D5 − A0: **−0.18R**, bootstrap 95% CI [−0.43, +0.05].
- D5 by year (setup book):

  | Year | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
  |---|---|---|---|---|---|---|
  | Trades | 32 | 1 | 45 | 43 | 65 | 58 |
  | Net R | −6.8 | +0.8 | −3.3 | +4.6 | **−16.1** | −0.3 |

**Criteria (§8.6), setup and portfolio: all fail.**
- net R, expectancy, PF, drawdown;
- instruments, years, ex-top-15;
- net R of trades with cost < 10% of risk: −4.07 vs +32.0R;
- matched entries in ATR units: −0.17.

**Objectives (portfolio): none met.**

| Objective | D5 | Target |
|---|---|---|
| Win rate | 49.8% | ≥ 65% |
| Expectancy | −0.081R | ≥ +0.30R |
| PF | 0.85 | ≥ 1.75 |
| Max DD | 24.0R | ≤ 15R |

---

## 2. Owner questions (setup book; portfolio is equivalent)

### 2.1 Breakout validity (point 1)
**How validity was measured**
- Over the fixed three-session window, independent of exits:
  - follow-through = +1 ATR reached first;
  - structural failure = a 15m close ≤ edge − 0.15 ATR first (A0's own failed-breakout rule).
- The later 15m candle played no part in the entry.

| | Follow-through | Structural failure | Net R |
|---|---|---|---|
| A0 | 67% (+73.5R) | 32% (−58.9R) | +14.65 |
| D5 | **48%** (+80.4R) | **52%** (−101.4R) | −21.07 |

**Unconfirmed 5m breakouts** (the containing 15m bar closed back below the threshold; recorded after the fact)
- 73 trades, **−44.6R**, 21% win.
- 18 of them still followed through, so they are not all false.
- Confirmed breakouts: 171 trades, +23.6R, 62% win.

So the 15m close carries real information, but it arrives **after** the D5 entry. Using it would mean waiting for the 15m close: the A0 design, not D5.

### 2.2 Entry quality vs closer targets and smaller denominators (point 2)
**Geometry: D5 against A0**

| | D5 | A0 |
|---|---|---|
| Fill above the edge | 0.29 ATR | 1.12 ATR |
| Planned risk | 0.62 ATR | 1.47 ATR |
| TP1 distance | 0.66 ATR | 1.48 ATR |

**All trades, common units**
- 60-minute forward move: D5 **−0.08 ATR**, A0 +0.16 ATR.
- Session forward move: +0.11 vs +0.21 ATR.
- MFE/MAE at 60 minutes (median): 0.54 / 0.54 vs 0.59 / 0.61.
- On average, the earlier entry is **not** followed by better directional movement.

**Matched opportunities: 28 traded by both**

| Measure | D5 | A0 |
|---|---|---|
| Entry price | 0.61 ATR cheaper | — |
| Forward move at 60 min | 0.52 ATR | 0.10 ATR |
| MAE at 60 min | 0.20 ATR | 0.52 ATR |
| Net R | +18.3 | +12.1 |
| Win rate | 89% | 68% |
| **Realised net per share** | **0.42 ATR** | **0.59 ATR** (difference −0.17, CI [−0.86, +0.52]) |

- On good breakouts, D5's entry is genuinely better.
- But **18 of 28** D5 trades had already exited before A0 even filled. D5's TP1 is close and its runner is closed for lack of structure, so it banks less of the move per share.
- The higher matched win rate and R come from the nearer target and the smaller denominator, **not from capturing more of the move**.

### 2.3 Structural risk (point 3)
- The stop formula and every remaining risk rule are unchanged; the plan check was exact (`b1d5_verify.py`).
- Rejections:
  - the floor removed 232 decisions;
  - the room rule 115;
  - the limit-cap cancellation 67.

### 2.4 Transaction costs (point 4)

| Friction band | D5: n, gross R → net R | A0: n, gross R → net R |
|---|---|---|
| < 5% | 19, −0.05 → −0.79 | 72, +22.71 → +20.20 |
| 5–10% | 99, +4.40 → −3.28 | 58, +16.14 → +11.80 |
| ≥ 10% | **126**, +0.61 → **−16.99** | 23, −14.47 → −17.35 |

- Median cost share: 10.3% for D5 against 5.6% for A0.
- **Costs turn a barely positive gross result (+4.97R) into −21R.** D5 is not positive gross in any meaningful sense either: PF 1.04 before costs.

### 2.5 Market structure (point 5)

| Type | A0: n / net R / win | D5: n / net R / win |
|---|---|---|
| Transition | 42 / **+16.24** / 67% | 64 / −3.09 / 50% |
| Trend expansion | 48 / −0.58 / 54% | 82 / **−15.58** / 46% |
| Range expansion | 63 / −1.01 / 52% | 98 / −2.40 / 52% |

- **Earlier entry degrades the most promising context.**
- Within transition, D5 is positive only on the 4 opportunities A0 also traded (+3.8R). The 60 others lose −6.9R.
- In every type, the added opportunities are the lower-quality ones.

### 2.6 Attribution: timing vs natural-minimum eligibility (point 6)

**D5 trades grouped by their A0 counterpart (setup book)**

| Group | n | Net R | Win | 60-min forward (ATR) |
|---|---|---|---|---|
| M: A0 traded the same opportunity | 28 | **+18.27** | 89% | +0.31 |
| E: A0 rejected it on the natural minimum (eligibility-enabled) | 19 | **+3.54** | 68% | +0.32 |
| F: A0 had the opportunity but did not trade it | 182 | **−33.83** | 44% | −0.07 |
| ↳ A0 never produced a trigger: no later 15m close above the breakout high | 118 | **−62.94** | | |
| ↳ A0 intent blocked after an earlier terminal event | 51 | +28.67 | | |
| ↳ other A0 rejections | 13 | +0.44 | | |
| U: no A0 opportunity (15m never closed beyond) | 15 | −9.05 | 20% | −1.35 |
| L: A0 trades with no D5 trade | 125 | (A0 net +2.55) | 54% | |

- **Eligibility (the natural clause) is not the cause of the loss.**
  - The eligibility-enabled group is positive: +3.5R.
  - With eligibility held constant (D5 vs N, both without the clause), D5's timing changes realised per-share ATR P&L by −0.12 over 40 pairs, and by +0.003 over the 12 natural-enabled pairs.
  - Existing N evidence: N − A0 = +1.3R.
- **The loss comes from timing, through selection.**
  - D5 enters 133 breakouts that were never confirmed: the 118 in group F where A0's trigger never fired, plus the 15 in group U where the 15m chart never closed beyond. They lose −72.0R.
  - A0's trigger, a later 15m close above the breakout bar's high, is a follow-through confirmation. Removing it admits mostly failures.

---

## 3. Independent critical review: root causes

1. **Selection, not price, is what A0's delay buys.** Earlier entries are cheaper (−0.6 to −0.8 ATR). But A0's wait for a second 15m close above the breakout high filters out failed breakouts: the 118 opportunities that never triggered cost D5 −62.9R. The structural-failure rate rises from 32% to 52%. **Supported** (all D5 data, matched groups).
2. **The early entry removes the strategy's profit engine.**
   - Risk of 0.62 ATR puts TP1 0.66 ATR away, and TP1 trades are fully closed in a median 28 minutes.
   - At that point no confirmed 15m/5m structure exists for the runner stop, so R3 closes the runner: 90 of 121 TP1 trades.
   - Only 2 D5 trades are held overnight, against 68 for A0; A0's overnight trades carry +31R. TP3 is never reached.
   - D5 becomes a ~50% win-rate trade with +0.91R winners and −1.06R losers: negative before reaching the objectives' territory. This repeats N's finding at a larger scale. **Supported.**
3. **Costs dominate small-risk entries.** Costs are 26R against gross +5R; 52% of trades sit in the ≥ 10% band. **Supported**, as forecast before the test (§3 of the spec).
4. **Lower-timeframe noise.** Unconfirmed 5m breaks (30% of trades) lose −44.6R; the 60-minute MAE for U-group trades is 1.77 ATR. Consistent with APv1, E5 and A1. **Supported.**
5. **Inert mechanisms: none.** All gates activated; recognition matched the outcome-blind forecast exactly (311 window-eligible plans; 244 fills).
6. **A higher win rate was not obtained**, despite targets 55% nearer: 49.6% against 56.9%. The forecast of a higher win rate was wrong, because the structural-failure rate rose more than the target fell.
7. **Concentration** got worse: ex-top-15 is −40.7R. Two positive years.

**Limitations**
- In-sample development data; single run.
- The matched-pair CIs are wide; for example, the 28 M pairs have net-ATR CI [−0.86, +0.52].
- The attribution groups are post hoc descriptions and were not used for selection.
- The one reserved-session exit convention is unchanged.

---

## 4. Recommendation and status

**Decision**
- **Reject D5.** Do not promote; no validation.
- **B1 V3 (A0 × R3) stays the benchmark.**
- **No further revision is initiated**, as instructed.

**The direct 5m entry does not improve the underlying strategy.**
- It improves price only on the breakouts that would have succeeded anyway.
- Its losses come from admitting breakouts that A0's follow-through requirement correctly avoids.
- It structurally disables the runner exits that produce A0's profit.

**The entry-timing line is closed.** Five tests have now failed for consistent, identified reasons: APv1, E5, A1, N and D5.

**The development programme has not produced a sufficiently profitable strategy.** The best configuration, A0 × R3, achieves the following (stressed, portfolio):

| Measure | A0 × R3 | Objective |
|---|---|---|
| Expectancy | +0.110R | ≥ +0.30R |
| PF | 1.22 | ≥ 1.75 |
| Win rate | 57.5% | ≥ 65% |
| Max DD | 18.6R | ≤ 15R |

- Its result depends on about 15 overnight runners; without them it loses −19R.
- No measured pre-entry feature separates its winners from its fast failures.

**What the evidence does support (descriptive, not a proposal)**
- The 15m follow-through confirmation and the overnight runner hold are A0's genuine sources of edge.
- The transition context (+0.39R per trade, small sample) is the only promising context.
- Any future work would need a new hypothesis about **which breakouts follow through**, not about when to enter them. That decision is the owner's; nothing is started here.

**Governance:** continuation remains suspended; no validation, holdout or reserved data was accessed.
