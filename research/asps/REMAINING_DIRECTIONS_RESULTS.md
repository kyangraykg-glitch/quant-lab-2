# Protocols R and S: results, critical review and recommendations

**Date:** 2026-12-19.

**Frozen specification:** `SWING_R_S_FREEZE.md` at `979be9b`, with evaluation-script checksums committed in `0fe2eba` before any outcome.

**Governance:**
- Each protocol step ran once.
- No sealed validation instrument and no 2025–2026 data were accessed.
- Nothing was downloaded.
- No rule, parameter or criterion changed.

| Protocol | Verdict | Meaning |
|---|---|---|
| **S** (daily swing premise P-S) | **INFEASIBLE** | 31 events against ≥ 90 required. The evaluation was not run, so no forward return was computed. This closes this premise and definition only. It is not evidence for or against the premise. |
| **R** (unchanged B1 V3, 2020–2024) | **NOT MATERIALLY DIFFERENT** | 2022–2024 is positive but marginal and concentrated, and statistically indistinguishable from development. The B1 line stays closed, and B1 V3 stays a historical benchmark. |

---

## Protocol S: feasibility (outcome-blind; `swing/evidence/feasibility/`)

**Events with a full 10-session window:** 31 in total, against ≥ 90 required. Of these, 16 were SPY, 4 QQQ and 11 IWM (≥ 25 per instrument required). Every year had events, so the years requirement passed.

| Year | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|
| Events | 4 | 6 | 3 | 6 | 9 | 3 |

**Recognition funnel** (distinct corrections; `ps_funnel.py`, counts only):

| Step | SPY | QQQ | IWM | Total |
|---|---|---|---|---|
| New 20-session highs (correction candidates) | 170 | 161 | 107 | 438 |
| Bullish daily structure (HH/HL) | 96 | 92 | 57 | 245 |
| EMA9 > EMA20 | 92 | 87 | 57 | 236 |
| Pullback ≥ 1.5 daily ATR | 39 | 44 | 31 | 114 |
| Structure intact | 27 | 30 | 24 | 81 |
| Reached a significant daily area | 22 | 21 | 23 | 66 |
| Rejection trigger within 3 sessions | 17 | 6 | 12 | 35 |
| Events (reserved sessions and first-trigger rule applied) | 16 | 4 | 11 | 31 |

**Reading:**
- The limit is mainly the *scale of the opportunity*, not one excessive rule.
- Only 81 corrections in six years across three ETFs were deep (≥ 1.5 daily ATR) and left the structure intact. That is about 4–5 per instrument per year.
- So even the bare "buy any qualifying uptrend pullback" (C2-type) opportunity would have failed the 90-event gate before any area or trigger condition.
- The EMA condition removed almost nothing (245 → 236), which confirms it was largely redundant with structure.
- QQQ's trigger step was the steepest (21 → 6).

None of this says anything about returns.

## Protocol R: results (`b1v3/evidence/r_run/`)

**Checks.** All passed:
- frozen checksums;
- development re-run identical to the committed A0 ledgers in both books;
- runner integrity;
- no reserved-session entries;
- fills one minute after the decision, at or below the limit;
- 125 reference sessions reserved.

### Headline (stressed cost; portfolio book primary)

| Portfolio | 2016–2019 | 2020–2021 (in-sample) | **2022–2024 (reference)** | 2020–2024 combined | 2016–2021 development |
|---|---|---|---|---|---|
| Trades | 90 | 56 | **76** (25 per year) | 132 | 146 |
| Net R | −2.23 | +18.33 | **+9.11** | +27.44 | +16.10 |
| Expectancy [95% CI] | −0.025 | +0.327 | **+0.120 [−0.15, +0.40]** | +0.208 [−0.01, +0.42] | +0.110 [−0.10, +0.32] |
| Profit factor | 0.96 | 1.83 | **1.25** | 1.47 | 1.22 |
| Win rate | 52.2% | 66.1% | **56.6% [45, 67]** | 60.6% | 57.5% |
| Max drawdown | — | — | **6.5R** (512 days underwater) | 6.5R | 18.6R |
| Without top 1 / 3 / 5 trades | — | — | **+5.7 / +0.1 / −3.7R** | +23.0 / +16.4 / +10.9R | +11.7 / +5.3 / −0.1R |

The setup book is very close: 2022–2024 had 77 trades, +10.62R, +0.138R, PF 1.29. For 2020–2024 it was 135 trades, +28.78R, +0.213R, CI [+0.01, +0.42].

**By year** (portfolio):

| Year | Trades | Net R | Expectancy |
|---|---|---|---|
| 2016 | 28 | −12.18 | |
| 2017 | 11 | +0.69 | |
| 2018 | 28 | +1.13 | |
| 2019 | 23 | +8.13 | |
| 2020 | 20 | +10.53 | |
| 2021 | 36 | +7.80 | |
| 2022 | 24 | −1.09 | −0.045 |
| 2023 | 26 | +7.83 | +0.301 |
| 2024 | 26 | +2.37 | +0.091 |

**By instrument, 2022–2024:** QQQ 40 trades, +5.53R, PF 1.30; SPY 36 trades, +3.57R, PF 1.19.

**Change against development:**
- Against 2016–2021: +0.010R per trade [−0.33, +0.35].
- Against 2019–2021: −0.215R per trade [−0.61, +0.18].

**Context types, 2022–2024 (descriptive):**

| Type | Trades | Net R | PF |
|---|---|---|---|
| Trend expansion | 34 | +5.28 | 1.34 |
| Transition | 16 | +3.86 | 1.53 |
| Range expansion | 26 | −0.04 | 1.00 |

### Criteria (2022–2024 portfolio)

| Test | Result |
|---|---|
| Expectancy ≥ +0.20R | **fail** (+0.120) |
| PF ≥ 1.30 | **fail** (1.25) |
| DD ≤ 15R | pass (6.5) |
| Positive without the top 5 | **fail** (−3.7) |
| At least 2 of 3 years ≥ 0 | pass |
| Both instruments ≥ 0 | pass |
| Drift-adjusted net R > 0 | pass (+6.43) |
| Net R excluding excess gaps > 0 | pass (+5.71) |
| FAILS rule (expectancy ≤ 0 or PF ≤ 1.0) | not met |

**Verdict: NOT MATERIALLY DIFFERENT.**

**The owner's ultimate objectives** (2022–2024 portfolio):

| Objective | Target | Result | Met? |
|---|---|---|---|
| Win rate | ≥ 65% | 56.6% | no |
| Expectancy | ≥ +0.30R | +0.120R | no |
| Profit factor | ≥ 1.75 | 1.25 | no |
| Drawdown | ≤ 15R | 6.5R | yes |

### Where the differences come from (portfolio segments)

| Driver | 2016–2019 | 2020–2021 | 2022–2024 | Reading |
|---|---|---|---|---|
| **Costs:** cost R per trade (median cost share) | 0.078 (7.0%) | 0.037 (3.6%) | 0.032 (2.8%) | Costs are a fixed amount per share, so as prices and dollar risk grew they halved in R. This explains about 0.045R of the improvement after 2019, and none of the 2020–21 vs 2022–24 difference. |
| **Volatility:** median ATR as % of price | 0.19 | 0.22 | 0.24 | Higher volatility after 2019, with similar risk in ATR (about 1.4–1.5). It goes with better results in 2020–21 and 2023, but 2022 was the most volatile year (0.31) and lost. |
| **Gross expectancy** | +0.053 | +0.364 | +0.151 | The edge before costs varies by regime |
| **Direction:** excess return at +60 min / session flat / next open (ATR) | +0.15 / −0.04 / +0.24 | +0.16 / +0.49 / +0.91 | **−0.06 / +0.18 / +0.23** | The early directional push seen in development was **absent** in 2022–2024 (forward 60-minute return −0.03 ATR). |
| **Overnight:** overnight-held trades net R vs intraday net R | +15.1 vs −17.3 | +15.7 vs +2.6 | +17.5 vs **−8.4** | Intraday trades are negative in every segment except 2020–21. The profit is overnight-held runners. |
| **Overnight beyond drift:** gap R held / drift / drift-adjusted / excluding excess gaps | 19.0 / 5.8 / −8.1 / −15.4 | 14.7 / 5.1 / +13.2 / +8.7 | 6.1 / 2.7 / +6.4 / +5.7 | In 2022–2024 the overnight profit was not mainly gap luck: positions trended across sessions (net excluding all gaps +3.0R). |
| **Management:** TP1 / TP2 / TP3 rates, MFE / MAE medians (R) | 52 / 18 / 9%, 0.85 / 0.88 | 64 / 13 / 4%, 0.93 / 0.58 | 59 / 13 / 5%, 0.91 / 0.60 | The median trade reaches about 0.9R in favour. Results depend on whether runners are held overnight in trending markets. |

---

## Independent critical review

### Protocol S
1. **INFEASIBLE was not a technicality.**
   - Deep daily corrections in index ETFs are rare: about 4–5 per instrument per year.
   - Any daily swing premise on SPY, QQQ and IWM over 2016–2021 would face the same sample limit.
   - With correlated instruments, even 81 opportunities would leave the statistics too weak to establish a modest edge.
2. **What it does and does not show.** It shows that this definition cannot be tested on the available data. It shows nothing about direction.
   - The owner's correction is upheld: broader swing concepts remain unproven.
   - But a practical constraint is now established. **Testing any daily-scale concept needs a materially larger sample**: more instruments or more history.
   - Current governance excludes both. The data gate refuses anything before 2016. GLD, TLT, XLE and IWM 2022–2024 are sealed. 2025–2026 is the holdout.
3. **Practical usefulness, if it were real:** about 5 trades a year across three ETFs. That is far below what the owner's objectives imply for a primary strategy.
4. **Recurring problem:** like the transition cohort (about 7 a year), the swing pullback is a *rare* opportunity. Rarity combined with weak per-event evidence is a pattern across the project.

### Protocol R
1. **The recent improvement is mostly in-sample and regime-driven.**
   - 2020–2024 combined looks better (+0.21R, PF 1.47) only because it includes 2020–21, which were part of B1 V3's development period.
   - The genuinely new years (2022–2024) give +0.12R, CI [−0.15, +0.40], which is indistinguishable from the full development estimate (+0.11R).
2. **Regime dependence is the clearest finding.** B1 V3 earned in strongly trending up years (2019, 2020, 2021, 2023) and lost or stalled in 2016, 2017, 2018, 2022 and 2024.
   - In 2024 SPY rose 24%, yet the strategy made +2.4R and −1.6R after drift adjustment.
   - The strategy is a long-only breakout whose value comes from runners held overnight in trending markets. It has no rule that identifies those regimes in advance, and adding one would be a new configuration.
3. **Concentration persists.** Without its 5 best trades, 2022–2024 is −3.7R, and the top 3 trades make 98% of the net result.
4. **Direction did not repeat.** The first-hour excess return turned negative in 2022–2024. The modest profit came from overnight holding of positions that trended, not from an immediate breakout push.
5. **Costs are not the problem in recent years.** At about 3% of R they are minor. The 2016–2019 losses were partly cost-driven (7%).
6. **Prior exposure, disclosed:** 16 of the 76 reference trades (transition) were already known; V3_D was evaluated on 2022–2024; 2020–21 is in-sample.
7. **Progress toward the objectives:** none of win rate, expectancy or PF is met.

### Recurring themes across the project
- Edges, where they exist, are **regime-dependent**: concentrated in 2019–2021 and 2023.
- They are **overnight-runner dependent**: intraday trades are negative almost everywhere.
- They are **carried by a few large winners.**
- The new information in these two protocols adds two more:
  - **Sample size** is now a binding constraint for slower-scale ideas.
  - **Cost drag fell** as prices rose. That flatters recent years without revealing any new edge.

---

## Recommendations

1. **Protocol R: keep the B1 breakout line closed.**
   - B1 V3 remains a historical benchmark. It is not retired, because it did not FAIL: it is positive but marginal.
   - Do not seek further validation. NOT MATERIALLY DIFFERENT does not permit it, and the strategy falls well short of the owner's objectives.
   - Do not spend the 2025–2026 holdout on it.
2. **Protocol S: close premise P-S as defined, without loosening it.**
   - The swing concept itself remains unproven.
   - Any future swing-scale work is **only testable with a larger opportunity sample.** That needs an owner decision on data scope (for example, more liquid instruments or longer history) before any premise is written.
   - Without such a change, I see no swing-scale test on the current data that could reach a decisive conclusion.
3. **On the overall objective.** Neither direction produced evidence that justifies a new development cycle.
   - The decision that remains is the owner's: change the data scope, so that slower-scale concepts become testable, or conclude the program.
   - I do not recommend starting strategy construction, optimisation or validation on the present evidence.

Nothing further has been started.
