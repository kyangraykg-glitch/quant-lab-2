# B1 V3: natural-risk evaluation (Configuration N), profit-concentration audit and blind chart review

**Basis:** owner directive "B1 V3 — Profit Concentration and Natural-Risk Evaluation Amendment".

**Scope**
- SPY/QQQ 2016–2021 development data; reserved-session entry masks.
- Long setup A breakouts only; continuation suspended.
- No validation, reference or holdout data; no sealed chart material; no credentials.

**One historical evaluation run (Configuration N).** Everything else is read-only on the A0 × R3 ledgers. A0 × R3 was re-run only to recover portion legs, and was checked identical to the committed ledgers.

| Item | Code | Evidence |
|---|---|---|
| N rules, criteria, tiers, diagnostics (**frozen and pushed at `ff4af97`, before the run**) | `N_SPEC.md`, `n_spec.json`, `natrisk.py`, `test_natrisk.py` | `n_spec.sha256` |
| N run | `n_run.py`, `tradefeat.py` | `evidence/n/` |
| Concentration and decomposition audit | `conc_audit.py`, `tradefeat.py` | `evidence/concentration/` |
| Blind chart set | `chart_blind.py` | `evidence/chart_review_blind/` (for the reviewer), `evidence/chart_review_key/` (kept apart) |

**Status:** nothing is promoted. All results are in-sample development evidence.

---

## 1. Configuration N: natural-risk clause removed

### 1.1 The change (frozen)
For setup A immediate rows, the plan rejects only if `close − stop < max(0.4·ATR15, $0.20)`. The `close − stop ≤ ATR15` clause is deleted.

Nothing else changes:
- A0 entries and EMA gates;
- stop, floor, swing cap, room rule, 0.25R cap;
- R3, costs, portfolio limits.

No replacement threshold and no cost filter. The frozen modules (`model.py`, `capped.py`, `b1v2.py`, `rev.py`) are untouched: `git diff ff4af97` is empty for them.

### 1.2 Verification: all passed
- The wrapper reproduces the frozen plans exactly with the clause kept (synthetic grid and every A0 decision row).
- Plans differ from BASE **only** on rows BASE rejected for natural risk.
- BASE reproduces the committed A0 × R3 ledgers in both books.
- Stop events: below the event-minute low, tighter, protected R > 0 after TP1 and increasing after TP2; portions sum to 1.
- Perturbation with regeneration of the 15m and 5m structure: 40/40 unchanged.
- No reserved-session entries or duplicates; latency 1 minute; fill ≤ limit.

### 1.3 Results

| Book | Arm | Trades | Net R (stressed) | Expectancy | PF | Profitable | Max DD | Positive years |
|---|---|---|---|---|---|---|---|---|
| Setup | A0 × R3 (BASE) | 153 | +14.65 | +0.096 | 1.19 | 56.9% | 22.45R | 3 |
| Setup | **N** | 189 | **+15.93** | **+0.084** | 1.17 | 57.7% | **24.38R** | 3 |
| Portfolio | A0 × R3 (BASE) | 146 | +16.10 | +0.110 | 1.22 | 57.5% | 18.64R | 5 |
| Portfolio | **N** | 176 | **+16.62** | **+0.094** | 1.19 | 58.0% | **20.01R** | **4** (2017: +0.69 → −0.31) |

| Comparison | Δ net R | Week-block 95% CI | Class |
|---|---|---|---|
| Setup | +1.28 | [−8.89, +11.90] | **not supported** (expectancy lower) |
| Portfolio | +0.52 | [−8.79, +9.75] | not supported |

Benchmarks are unchanged:
- A0 × R1: +8.22 / +10.38R (setup / portfolio);
- A0 × R0: +5.86 / +8.02R.

**Attribution**
- Setup: 36 new trades (+1.28R, 61.1% profitable). 0 moved, 0 lost.
- Portfolio: 30 new (+0.52R); 6 new setup trades did not fit capacity. 0 lost.
- Decision funnel (setup ledger):
  - 40 decision rows were newly admitted: 36 filled, 2 canceled at arrival, 2 duplicate submissions.
  - 42 former natural rejections stay rejected: 26 by the room rule, 16 by the unchanged floor.
- The plan-level check counts **45** newly qualifying A0 intent rows. The extra 5 are later rows that BASE never priced, because a natural rejection is terminal there.

### 1.4 Frozen acceptance criteria

| # | Criterion | Value | Result |
|---|---|---|---|
| 1 | Setup class supported or directionally supported | not supported | **fail** |
| 2 | Setup drawdown not deeper | 24.38 vs 22.45R | **fail** |
| 3 | Setup positive years not fewer | 3 vs 3 | pass |
| 4 | Setup profitable % not lower | 57.7 vs 56.9% | pass |
| 5 | Setup expectancy not lower | +0.084 vs +0.096 | **fail** |
| 6 | N-only stressed net R > 0 | +1.28R | pass |
| 7 | Portfolio Δ ≥ 0 | +0.52R | pass |
| 8 | Portfolio drawdown ≤ 1.0R deeper | +1.38R deeper | **fail** |
| 9 | Portfolio positive years not fewer | 4 vs 5 | **fail** |
| 10 | Portfolio profitable % within 1 point | 58.0 vs 57.5% | pass |

### 1.5 Result tiers (frozen rules, `N_SPEC.md` §5)

| Tier | Outcome |
|---|---|
| A. Qualifies for benchmark promotion | **No**: five criteria fail. A0 × R3 stays the development benchmark |
| B. Statistically supported improvement | **No** |
| C. Hypothesis status | **Inconclusive.** Net R rose and the N-only trades are net positive, but expectancy per trade fell, so the class is "not supported". It is neither a directionally useful finding nor rejected |
| D. Quality of the added exposure | **Positive but lower quality:** N-only expectancy +0.036R vs BASE +0.096R |

**Answer to the directive's question.** Removing the restriction did **not** improve per-trade directional performance. It added a batch of trades with:
- a slightly better hit rate;
- smaller wins;
- roughly 60% higher friction relative to risk.

The aggregate is about break-even after stressed costs. Gross +4.39R becomes +1.28R net; 3.11R of the gross was friction. It diluted expectancy and deepened drawdown in both books. **No guard is relaxed.**

### 1.6 Pre-registered diagnostics (setup book; portfolio in `evidence/n/results.json`)

| Measure | N-only (36) | BASE (153) |
|---|---|---|
| Gross / base-cost / stressed net R | +4.39 / +2.83 / **+1.28** | +24.37 / +19.51 / +14.65 |
| Expectancy gross / stressed | +0.122 / **+0.036** | +0.159 / +0.096 |
| Profitable; PF | 61.1%; 1.09 | 56.9%; 1.19 |
| Average win / loss | **+0.72** / −1.04 | +1.08 / −1.20 |
| TP1 reached | 61.1% | 56.2% |
| Never reached +0.25R / +0.5R | 13.9% / 30.6% | 19.6% / 31.4% |
| Initial stop-outs | 38.9% (14) | 43.1% (66) |
| Of which structural failure / ordinary correction | 10 / 4 (all 4 later traded through TP1) | 48 / 18 (12 later traded through TP1) |
| Breakout close / trigger close / fill above the broken edge (ATR, median) | 0.26 / **0.58** / 0.56 | 0.59 / 1.11 / 1.12 |
| Planned risk (ATR, median) | **0.93** | 1.47 |
| Actual / planned risk (median) | 0.94 | 1.00 |
| Net R on actual fill-to-stop risk | +0.72 | +14.78 |
| Stressed friction / planned risk (median) | **8.9%** | 5.6% |
| Holding time (median) | 72 min | 223 min |
| Post-TP1 overnight runners | 1 (+0.02R) | 15 (+29.08R) |

**Friction bands** (stressed round-trip cost / planned risk)

| Band | N-only: n, gross, stressed net, expectancy | BASE: n, gross, stressed net, expectancy |
|---|---|---|
| < 5% | 8, +2.34, +2.06, +0.257 | 72, +22.71, +20.20, +0.281 |
| 5% to < 10% | 17, +4.25, +2.86, +0.169 | 58, +16.14, +11.80, +0.203 |
| ≥ 10% | 11, **−2.20**, −3.65, −0.331 | 23, **−14.48**, −17.35, −0.754 (TP1 21.7%, initial stops 78%) |

**By instrument:** QQQ 19 trades, +0.58R; SPY 17, +0.69R. In the portfolio book: QQQ +2.92R, SPY −2.40R.

**By year:**

| Year | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|
| Trades | 2 | 2 | 6 | 9 | 9 | 8 |
| Net R | −1.32 | −0.67 | −0.97 | +2.64 | +1.06 | +0.54 |

**By outcome category**
- 13 pre-TP1 same-session failures: −13.27R.
- 21 trades reached TP1: 5 single-target, **10 closed at TP1 for lack of a valid structural runner stop**, 6 runner closed in the TP1 session.
- 1 overnight runner.

**Reading (descriptive, not a filter)**
- The earlier entries do what the hypothesis predicted on the entry side: closer to the edge, smaller risk, slightly fewer quick failures.
- On the exit side they lose: at TP1 the move is still young, so R3 usually finds no protective structure and closes the runner.
- **The ≥ 10% friction band is negative before costs in both arms.** In BASE, 18 of those 23 trades are in 2016–2017, and 15 sit in the lowest ATR/price tercile. So this band is confounded with the 2016–2017 / low-volatility problem, not just with costs.
- **No cost threshold is proposed** (directive §1, §4).

---

## 2. Profit concentration: the 15 post-TP1 overnight runners (A0 × R3)

| Book | Runners | Other trades |
|---|---|---|
| Setup | 15: gross +29.91, **net +29.08R**, all profitable | 138: gross −5.54, **net −14.43R**, 52.2% profitable |
| Portfolio | the same 15, +29.08R | 131: −12.99R |

**The 15 trades** (full table in `evidence/concentration/runners15.csv`)

| Dimension | Breakdown |
|---|---|
| Instrument | QQQ 9, SPY 6 |
| Year | 2016 1, 2017 0, 2018 5, 2019 4, 2020 2, 2021 3 |
| Breakout | 14 horizontal, 1 trendline |
| 1H structure | bullish 6, neutral 5, bearish 4 |
| Position | 13 internal; 8 fresh, 7 previously violated |
| Targets | 10 reached TP2, 4 reached TP3 |

Their gain is **not mainly overnight drift**. Measured against a market exit at the TP1-session close, holding the runner overnight added **+9.98R**; the remaining ~19R was earned by TP1 and the intraday runner path.

### 2.1 Structural cohorts, including and excluding the 15 (setup book; portfolio in `results.json`)

| Cohort | Including runners: n, gross, net, exp, profitable | Excluding: n, gross, net, exp, profitable | Runners in cohort (share of cohort net) | Expectancy gap vs complement: incl → excl [95% CI excl] |
|---|---|---|---|---|
| **Bearish 1H** | 44, +18.66, **+15.61**, +0.355, 65.9% | 40, +9.39, **+6.51**, +0.163, 62.5% | 4 (58%) | +0.364 → **+0.376** [−0.04, +0.81] |
| Internal breakout (> 2 ATR below the 30-session high) | 107, +21.82, +15.40, +0.144, 57.0% | 94, −6.11, **−11.88**, −0.126, 51.1% | 13 (177%) | +0.160 → **−0.068** [−0.45, +0.30] |
| Fresh area | 75, +17.65, +12.67, +0.169, 60.0% | 67, +0.24, **−4.34**, −0.065, 55.2% | 8 (134%) | +0.144 → +0.077 [−0.31, +0.44] |
| Previously violated area | 78, +6.72, +1.98, +0.025, 53.8% | 71, −5.78, −10.10, −0.142, 49.3% | 7 (610%) | −0.144 → −0.077 [−0.43, +0.28] |

**Other dimensions** (net R including → excluding runners)

| Dimension | Breakdown |
|---|---|
| Breakout type | horizontal 145: +14.70 → −10.94; trendline 8: −0.05 → −3.50 |
| Instrument | QQQ 74: +5.30 → −10.62; SPY 79: +9.35 → −3.82 |
| Year | 2016 −13.45 → −13.68; 2017 −0.57 → −0.57; 2018 −0.15 → −6.96; 2019 +10.66 → +1.31; 2020 +11.42 → +4.07; 2021 +6.74 → +1.41 |
| Market condition: 4H structure | neutral +11.45 → −3.68; bullish +4.44 → −5.92; bearish −1.24 → −4.84 |
| Market condition: 15m EMA classifier | aligned +11.91 → +0.71; established +8.36 → −0.36; transition +5.29 → +0.76; weakening +1.06 → −3.36; unavailable (= 2016) −13.45 → −13.68 |
| Market condition: volatility (ATR/price tercile) | high +10.09 → +0.21; mid +9.55 → −0.19; **low −5.00 → −14.45** |

### 2.2 Independent observations or the same trades?
- **Bearish 1H is largely independent of the runners.**
  - Only 4 of the 15 runners are in the cohort (φ = −0.02).
  - Without them it is still +6.51R over 40 trades, against −20.94R for the other 98 non-runner trades.
  - Its advantage is unchanged (+0.38R per trade). The CI just includes zero.
  - It is the only cohort whose advantage survives.
- **The internal-breakout advantage is entirely runner-driven.** 13 of the 15 runners are internal; without them the cohort is −11.88R and the gap reverses.
- **The fresh-vs-violated difference is mostly runner-driven.** The gap halves to +0.08R per trade and the CI is wide. Both groups are negative without the runners.
- **Internal and fresh are not independent of each other:** φ = −0.41, so internal levels are rarely fresh. Bearish 1H is only weakly related to either (φ 0.10, 0.13).
- **In the joint cells** (`cohort_cells_setup.csv`), every bearish-1H cell stays non-negative without runners: +0.73, +2.19, +2.45, +1.14. Without runners, every non-bearish cell is negative: −2.68, −2.79, −10.59, −4.88.
- **None of these cohorts is converted into an entry filter.** Their retrospective nature, the small samples and the CIs crossing zero are the reasons. The bearish-1H observation goes to the chart review as a hypothesis.

---

## 3. Remaining trades: mutually exclusive categories (A0 × R3 setup; every trade in exactly one)

| Category | n | Gross | Base net | Stressed net | Exp. | Avg win / loss | TP1 | MFE / MAE (median R) | Initial stops (structural / ordinary) | Hold (median min) | Overnight incremental R | Adverse gaps (R) | Stressed friction (R) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 Pre-TP1 failure, same session | 45 | −45.83 | −47.48 | **−49.14** | −1.092 | – / −1.09 | 0% | 0.22 / 1.07 | 45 (37 / 8) | 76 | −0.50 | 0.04 | 3.30 |
| 2 Pre-TP1, held overnight, no TP1 | 22 | −28.40 | −29.13 | **−29.86** | −1.357 | +0.04 / −1.42 | 0% | 0.47 / 1.16 | 21 (11 / 10) | 1,368 | **−27.60** | **6.68** | 1.46 |
| 3 TP1 only (no TP2 area, single target) | 22 | +22.26 | +21.59 | +20.92 | +0.951 | +0.95 / – | 100% | 0.99 / 0.30 | 0 | 184 | +6.71 | 0 | 1.34 |
| 4 TP1, remainder closed: no valid structural stop | 22 | +20.81 | +20.13 | +19.46 | +0.884 | +0.88 / – | 100% | 0.97 / 0.52 | 0 | 72 | +6.10 | 0 | 1.35 |
| 5 TP1, runner closed in the TP1 session | 27 | +25.63 | +24.90 | +24.18 | +0.896 | +0.90 / – | 100% | 1.00 / 0.40 | 0 | 1,380 | +17.61 | 0 | 1.45 |
| 6 TP1, runner held overnight after TP1 (the 15) | 15 | +29.91 | +29.50 | +29.08 | +1.939 | +1.94 / – | 100% | 0.99 / 0.33 | 0 | 2,582 | +15.74 (post-TP1 +9.98) | 0.80 | 0.83 |
| 7 Other (fill beyond stop) | 0 | | | | | | | | | | | | |

**Reconciliation:** −49.14 − 29.86 + 20.92 + 19.46 + 24.18 = **−14.43R** (categories 1–5) + 29.08R (category 6) = **+14.65R**. Checked in code. The portfolio book reconciles the same way: −12.99 + 29.08 = +16.10R.

**Overlapping management events (not exclusive)**

| Event | Trades | Net R |
|---|---|---|
| Held overnight before TP1 | 56 | +10.21 |
| Held overnight at any point | 68 | +31.10 |
| Adverse stop gap | 15 | −21.47 (7.52R beyond the stop) |
| Scheduled three-session exit portion | 6 | +13.14 |
| TP2 reached | 24 | +42.11 |
| TP3 reached | 11 | +17.89 |
| Runner stopped, TP later traded (premature) | 23 | −18.75 |
| Initial stop, structural failure | 48 | −58.06 |
| Initial stop, ordinary correction | 18 | −20.98 |

**Whole-trade vs incremental overnight**
- The 68 trades held overnight are +31.10R as whole trades.
- Their incremental P&L versus flattening at the entry-session close is +18.06R:
  - −27.60R in category 2 and −0.50R in category 1;
  - +46.16R in categories 3–6.
- Overnight exposure helps winners and hurts losers in roughly equal measure. Category 2 carries 6.68R of the 7.52R lost to adverse stop gaps.

**Where the −14.43R comes from**
- Two failure categories cost **−79.0R**:
  - 67 trades;
  - 48 of their 66 initial stops are structural failures (a 15m close back below the broken edge).
- The three TP1 categories without an overnight runner earn **+64.6R** at about +0.9R each.
- **The core problem is the 44% pre-TP1 failure rate, not the runner logic.** Stressed friction (9.72R in total) is a secondary drag concentrated in 2016–2017.

---

## 4. Independent chart review (blind set)

| Folder | Contents | Audience |
|---|---|---|
| `evidence/chart_review_blind/` | `charts/B01–B45.png`, `GUIDE.md`, `decision_info.csv`, `REVIEW_FORM.csv` | the reviewer |
| `evidence/chart_review_key/` | `KEY.csv` (blind id → example, category, opportunity, outcome chart) and the fixed comparison plan | kept apart |

**What the reviewer gets**
- The same 45 decision-time charts.
- Neutral titles, in a seeded random order (seed 20261213).
- No category, no opportunity id and no natural-risk figure; the latter would have flagged the five non-executed examples.
- Only bars completed at the decision.

**Kept apart:** `../chart_package/` (labelled decision charts, outcome charts, outcome ledger).

**Verification:** the regenerated package's decision ledger equals the committed one.

**For the reviewer**
- The guide explains the rule, the panels and the lines.
- It asks per-chart questions: boundary type, structural progression, entry timing, expected quality, evidence, confidence.
- It asks the four overall questions, including whether structural differences can be recognised **before entry**.
- No owner labelling is needed.

**Limitations, stated in the guide**
- Dates and prices are visible.
- Some EMA readings hint at a rule variant.

---

## 5. Governance, reserved sessions, recurring problems and regressions

### Governance
- C1's frozen rejection stands.
- R3 is unchanged.
- No new overnight exits, structural filters, EMA changes or lower-timeframe rules.
- Continuation remains suspended.
- N was the only historical evaluation.

### Reserved-session exits (reported separately; contract unchanged)
- One exit falls on a reserved session in every arm and book: SPY A+1:17272 (entered 2018-08-24, TP1 gap fill at the 2018-08-27 open, single-target category, **+0.97R**).

| Arm | Setup net excluding it | Portfolio net excluding it |
|---|---|---|
| BASE | +13.68R | +15.13R |
| N | +14.96R | +15.65R |

The comparison is unaffected: the same trade is in both arms.

### Recurring problems

| Problem | Status after this cycle |
|---|---|
| Profit concentration | **Confirmed.** 15 trades = +29.08R; the other 138 = −14.43R. Most structural "advantages" fall away without them; only bearish-1H survives (CI crosses zero) |
| Pre-TP1 failures | **Primary loss source:** 67 trades, −79.0R; 48 of 66 initial stops structural. Unresolved |
| 2016 (and 2017) | −13.45R / −0.57R. No classifier (by spec); high friction share; the ≥ 10% friction band is mostly 2016–2017 and gross-negative. Unresolved |
| Natural-risk clause | Tested once. Removing it adds about break-even trades and dilutes expectancy. **Inconclusive; not promoted** |
| Drawdown | 18.6–24.4R across arms; objective ≤ 15R. Unresolved |
| Objectives (A0 × R3 portfolio) | 57.5% / +0.110R / PF 1.22 / DD 18.6R, against 65–75% / +0.30R / 1.75–2.0 / ≤ 15R. **Not met** |

### Regression checks
- Frozen modules unchanged since `ff4af97`.
- BASE reproduces the committed ledgers.
- Benchmarks preserved.
- Test suites:
  - `run_tests.sh`: 56 passed plus 26 offline;
  - b1v2 / b1v3 / sss_v1 with data tests: **227 passed**, including `test_natrisk` and `test_rev2`.
- No checksum record was overwritten. The new evidence folders have their own `SHA256SUMS`.
- Market data stays gitignored.

---

## 6. For independent review
1. **N:** not promoted, by the frozen criteria. The hypothesis stays **inconclusive**: the added trades are positive but of lower quality, mainly because earlier entries rarely keep a runner under R3. Should the natural-risk question be closed for now, or revisited only after the exit-side interaction is understood?
2. **The ≥ 10% friction band** is gross-negative in both arms and confounded with 2016–2017 and low volatility. It is reported as an observation only. No cost threshold is proposed.
3. **Bearish 1H** is the only structural cohort whose advantage does not depend on the 15 runners (+0.38R per trade, CI [−0.04, +0.81]). Should it be a primary hypothesis for the blind chart review?
4. **Failure-side focus:** the remaining-trade loss is driven by pre-TP1 structural failures (−79R). Should the next investigation target recognition of failing breakouts at decision time, once the chart review returns, rather than further entry-geometry or exit changes?
5. **Reserved-session exits** are now reported separately. Should the contract stay as is?
