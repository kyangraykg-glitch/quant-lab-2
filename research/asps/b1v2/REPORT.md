# Revised B1 V2: historical evaluation report (SPY/QQQ 2016–2021, development data)

## Summary

The continuation pathway (Setup B) did not show positive incremental value, so configuration C is not promoted.

| | |
|---|---|
| Authorization | Owner instruction "Revised B1 V2 – Implementation and Historical Evaluation Authorization", 2026-12-13 |
| Branch | `claude/asps-adaptive-playbook-v1-febmms` |
| Frozen specification | `spec.json` / `FROZEN_SPEC.md` (`9acc6f8`) |
| Pre-run review | `REVIEW.md` |
| Implementation | `b59b5f7` (`IMPLEMENTATION.md`, `IMPLEMENTATION.sha256`) |
| Runner correction | `26f199f`: determinism comparison only |
| Evidence | `evidence/run/` |

Headline results, portfolio book (1 per instrument, 2 total), stressed costs ($0.04 per share round trip):

| | Setup A: breakout only | Setup B: continuation only | Setup C: combined |
|---|---|---|---|
| Trades | 146 | 40 | 183 (A 146 + B 37) |
| Net R | **+3.22** | **−3.35** | **+2.87** |
| Expectancy, 95% week-block CI | +0.022 [−0.153, +0.174] | −0.084 [−0.354, +0.193] | +0.016 [−0.122, +0.149] |
| Profit factor | 1.04 | 0.78 | 1.03 |
| Gates | fail | fail | fail |

- **Incremental value of continuation (C − A, portfolio):** Δ = **−0.34 R**, 95% CI [−9.60, +9.85]. Class: **not_positive**.
- **Breakout foundation inside C:** unchanged. 146 / 146 identical fills, +3.22 R, 0 displaced, 0 new.
- **Promotion:** none (`spec.json` `assessment.promotion`).

Every gate failure is listed in §2. Setup A is the frozen capped immediate breakout reproduced on its own. It is positive in point estimate, but its confidence interval spans zero and its profit factor is about 1.04, so it is not a demonstrated edge. Setup B is negative after costs and roughly flat before costs (+0.012 R gross). The previous APv1 continuation was clearly negative (−0.208 R); Setup B is less so.

Stopped here for independent review. No strategy revision, optimization, restricted-data access or live trading followed.

## 1. Integrity and execution record

| Item | Result |
|---|---|
| Preflight (per job) | Spec hashes match `spec.sha256`. All 12 SPY/QQQ files match `REDOWNLOAD_GZ_SHA256SUMS`; IWM was not opened. Reserved list sha256 `441175a1…` matches `dev/SHA256SUMS`. No credential variables in the environment. Tracked tree clean at `b59b5f7`. |
| Jobs | 6 primary (A/B/C × setup/portfolio) plus 6 determinism re-runs, each in a credential-free subprocess (`env -i`, `PYTHONHASHSEED=0`), 17–18 s each. Each was written to `*.tmp` and renamed. `job.json` records input and output sha256; `job.seal` records the sha256 of `job.json`. |
| Attempt 1 | All 12 jobs completed and sealed. The determinism step compared gzip **file** bytes, which embed a write timestamp, and reported a mismatch. Decompressed contents and `metrics.json` were identical for all 30 outputs. The comparison was corrected to decompressed content (`26f199f`), and the run was resumed: all 12 sealed jobs were kept, not re-executed. **Determinism: 6 / 6 identical** (`determinism.json`). `ATTEMPTS.jsonl` hash chain verified. |
| Configuration C integrity | The mixed A+B replay (with the B-only P0 room rule neutralized) is **identical to the frozen capped engine** fed the same intents, in both books. |
| Per-trade invariants | `run_capped.checks`, both books, all configurations: no reserved session, one fill per opportunity, fill at decision + 1 minute, fill ≤ cap, decision-time stop/ρ/target arithmetic, target exits at the target, portfolio capacity ≤ 2 and 1 per instrument. All pass. |
| Setup A reproduction (before outcomes) | `evidence/setup_a_reproduction.json` and `IMPLEMENTATION.md`. Frozen capped evidence reproduced byte for byte. A-only replay byte-identical to the frozen engine. All differences from the saved capped immediate rows are attributed to cross-family interactions; 0 unattributed. |
| Tests and regression | `test_b1v2.py` 41 passed (independent oracle, prefix invariance, lifecycle, replay identity). Regression: execution_foundation 11, capped_entry 3, cross-package 64, SSS 159, revised_breakout 133, all passed. `verify_frozen.py`: all manifests mismatch=0. Its isolation line lists new directories, by design. |
| Report code | `report_b1v2.py` was committed with the implementation. One presentation fix after the run: string-valued features are grouped by value in `bucket()`. It computes nothing new. |

## 2. Performance (stressed net R unless stated)

### 2.1 Headline table

**Portfolio book** (1 per instrument, 2 total)

| Metric | A breakout | B continuation | C combined |
|---|---|---|---|
| Trades | 146 | 40 | 183 (A 146 + B 37) |
| Unique trading days | 138 | 38 | 171 |
| Win rate (95% CI) | 56.2% [48.8, 63.4] | 37.5% [21.0, 57.6] | 53.0% [46.0, 59.9] |
| Expectancy: gross / base / stressed | +0.084 / +0.053 / **+0.022** | +0.012 / −0.036 / **−0.084** | +0.084 / +0.050 / **+0.016** |
| Week-block 95% CI (stressed) | [−0.153, +0.174] | [−0.354, +0.193] | [−0.122, +0.149] |
| Profit factor: stressed (base) | 1.04 (1.11) | 0.78 (0.90) | 1.03 (1.11) |
| Total net R: stressed (base) | +3.22 (+7.75) | −3.35 (−1.43) | +2.87 (+9.13) |
| Average win / average loss | +0.93 / −1.14 | +0.81 / −0.62 | +0.91 / −0.99 |
| Realized max drawdown | 17.5 R | 10.8 R | 19.8 R |
| Marked max drawdown (RTH close) | 18.7 R | 11.6 R | 20.5 R |
| Longest underwater (realized) | 2,128 days (peak 2016-03-01, recovered 2021-12-28) | 2,038 days (not recovered) | 2,128 days (recovered 2021-12-28) |
| Max consecutive losses | 9 | 8 | 11 |
| MFE: median / p10 / p90 | 0.89 / 0.10 / 1.08 | 0.24 / 0.06 / 1.07 | 0.86 / 0.06 / 1.08 |
| MAE median | 0.73 | 0.43 | 0.67 |
| Never moved (MFE < 0.25 R) | 18.5% | 52.5% | 24.6% |
| Entry sacrifice vs anchor (R): mean / p10 / p90 | +0.002 / −0.11 / +0.12 | −0.021 / −0.15 / +0.08 | −0.003 / −0.12 / +0.12 |
| Entry sacrifice vs decision close ($): median | 0.02 | 0.02 | 0.02 |
| Realized reward/risk: mean (p10–p90) | 1.01 (0.79–1.25) | 1.07 (0.84–1.35) | 1.02 (0.79–1.27) |

**Setup book** (no capacity limit)

| Metric | A | B | C |
|---|---|---|---|
| Trades | 153 | 40 | 193 |
| Expectancy (CI) | +0.008 [−0.170, +0.164] | −0.084 [−0.354, +0.193] | −0.011 [−0.159, +0.127] |
| Profit factor | 1.02 | 0.78 | 0.98 |
| Net R | +1.26 | −3.35 | −2.09 |
| Realized / marked drawdown | 21.4 / 22.5 R | 10.8 / 11.6 R | 26.8 / 27.9 R |

The Setup B setup and portfolio books are identical: no two B positions ever overlapped.

### 2.2 Year, instrument and holding split

**Net R by year (portfolio)**

| Year | A | B | C |
|---|---|---|---|
| 2016 | −11.43 (28 trades) | +1.82 (8) | −8.97 (35) |
| 2017 | +1.22 (11) | −3.63 (9) | −1.09 (19) |
| 2018 | +1.07 (28) | −0.94 (2) | +1.18 (29) |
| 2019 | −0.66 (23) | −1.72 (6) | −2.38 (29) |
| 2020 | +5.75 (20) | −3.30 (9) | +2.45 (29) |
| 2021 | +7.27 (36) | +4.42 (6) | +11.69 (42) |
| **Positive years** | **4 / 6** | **2 / 6** | **3 / 6** |

**Net R by instrument (portfolio)**

| Instrument | A | B | C |
|---|---|---|---|
| SPY | −0.12 (76 trades; −0.002 per trade) | −0.95 (21; −0.045) | −1.07 (97) |
| QQQ | +3.34 (70; +0.048) | −2.40 (19; −0.126) | +3.95 (86) |

**Intraday vs overnight (portfolio)**

| Holding | A | B | C |
|---|---|---|---|
| Intraday | 94 trades, −1.40 R | 34 trades, −8.81 R (win 26%) | 125 trades, −7.20 R |
| Overnight | 52 trades, +4.61 R | 6 trades, +5.46 R (6 / 6 wins) | 58 trades, +10.08 R |
| Overnight gap contribution | +26.1 R | +8.2 R | +34.3 R |

All of the positive result in every configuration comes from positions held overnight. Intraday, every configuration is negative after stressed costs. This repeats a known feature of the B1 family: its edge is carried by overnight gaps (`capped_entry/REPORT.md`).

### 2.3 Gates (portfolio, stress; `spec.json` assessment)

| Gate | A | B | C |
|---|---|---|---|
| ≥ 100 trades | pass | **fail** (40) | pass |
| ≥ 25 per ETF | pass | **fail** | pass |
| SPY positive | **fail** (−0.002) | **fail** | **fail** |
| QQQ positive | pass | **fail** | pass |
| Pooled positive | pass | **fail** | pass |
| PF ≥ 1.20 | **fail** (1.04) | **fail** | **fail** (1.03) |
| ≥ 4 / 6 positive years | pass (4) | **fail** (2) | **fail** (3) |
| CI lower bound > 0 | **fail** | **fail** | **fail** |
| **All pass** | **no** | **no** | **no** |

### 2.4 Orders, rejections and cancellations

| Setup | Decisions | Filled | Rejected at qualification | Cancelled (cap) | Other states |
|---|---|---|---|---|---|
| A | 749 | 146 portfolio / 153 setup | 292: risk at or under minimum 83, risk over cap 98, significant area inside 1R 111 | 7 | Stale arm 143, outside window 32, already filled 112, capacity 13, duplicate 4 |
| B | 636 | 40 | 269: previous impulse high inside 1R 88, area 61, risk at or under minimum 60, risk over cap 60 | 2 | Stale arm 199, outside window 93 (72 of them after 15:30), already filled 33; capacity in C 5 |

The cap rarely binds: entry-price sacrifice is centred on 0 R and lies within ±0.15 R from p10 to p90.

## 3. Combined configuration: incremental value and the breakout foundation

| Measure | Portfolio | Setup book (reported) |
|---|---|---|
| Δ net R (C − A) | **−0.34** | −3.35 |
| 95% week-block CI of Δ (129 weeks, seed 7) | [−9.60, +9.85] | [−13.34, +7.20] |
| Class | **not_positive** | not_positive |
| Breakout pathway in C vs A | 146 / 146 fills, net R identical, **not material** | 153 / 153, identical |
| Breakout opportunities displaced by continuation | **0** | 0 |
| Continuation fills in C | 37 (−0.34 R) | 40 (−3.35 R) |

Why nothing was displaced:
- B decisions are at 5m closes, which rarely fall in the same 15-minute window as an A decision.
- Within C the order states of the A pathway are identical, state by state, to standalone A.
- The capacity limit removed 3 B fills in C. That is why C's B leg is −0.34 R against −3.35 R standalone: the removed fills were losers.

The degradation test is therefore passed trivially. The continuation pathway did not harm the breakout foundation, and it did not add to it.

## 4. Comparison with existing evidence (not re-run)

| System (source) | Trades | Stressed net per trade | Net R | Note |
|---|---|---|---|---|
| Original B1 (`PROJECT_STATUS.md`) | 366 | — | +88.38 | Pre-correction execution: fill at signal close; not executable |
| V3_D (same) | 491 | — | +74.51 | Same execution caveat |
| Corrected B1, all families (`capped_entry/evidence/run/results.json` control) | 201 portfolio | −0.106 | −21.29 | Corrected contract, uncapped |
| Capped B1, all families (same, capped) | 338 portfolio | −0.053 | −18.07 | Immediate slice: 136 trades, +0.033 per trade, +4.44 R |
| Capped B1 continuation (Family B) slices (same) | 25 portfolio / 38 setup | −0.072 / −0.214 | — | Mandatory area touch, 0.75–6 ATR depth |
| APv1 continuation (`adaptive_playbook_v1/REPORT.md`) | 74 | −0.208 | −15.4 | 5m pivot trigger, additive scoring |
| **V2 Setup A** | 146 portfolio / 153 setup | +0.022 / +0.008 | +3.22 / +1.26 | Capped immediate breakout alone |
| **V2 Setup B** | 40 | −0.084 | −3.35 | Gross +0.012 |
| **V2 Setup C** | 183 portfolio | +0.016 | +2.87 | |

Comparing Setup A with the capped immediate slice: running it alone recovers 10 fills (portfolio) that Family B or retest positions had blocked. The per-trade result is lower (+0.022 vs +0.033) because those 10 net slightly negative.

Comparing Setup B with the earlier continuation versions: it has about the same sample size as B1's Family B, a less negative per-trade result than capped Family B (setup book −0.084 vs −0.214) and APv1 (−0.208), and positive gross expectancy (+0.012). It is still negative after costs, and its CI is wide.

## 5. Continuation diagnostics (Setup B, setup book, 40 fills unless stated)

**Funnel**

| Stage | Count |
|---|---|
| Identified 15m legs | 1,055 |
| Legs with ≥ 1 reference crossing | 500 |
| Legs with ≥ 1 eligible decision | 331 |
| Filled | 40 |

How opportunities ended:

| Ending | Count |
|---|---|
| Completed (15m close above P0) | 569 |
| Superseded | 196 |
| Invalidated: impulse origin broken | 159 |
| Expired | 96 |
| Invalidated: 1H structure | 32 |
| Invalidated: 1H swing low | 3 |

Crossings blocked before qualification:

| Block | Count |
|---|---|
| 4H bearish | 152 |
| Extended more than 0.5 ATR beyond the reference | 150 |
| Reserved session | 5 |

**Exit mix**

| Exit | Trades | Net R | Mean | Median MFE | Median hold |
|---|---|---|---|---|---|
| 15m EMA opposing exit (`ema_open`) | 17 | −4.35 | −0.256 | 0.16 | **10 min** |
| Stop | 10 | −11.01 | −1.101 | 0.15 | 52 min |
| Target | 13 | +12.01 | +0.92 | 1.03 | 85 min (target) / overnight (gap) |

**Finding: the original B1 management exit conflicts with entering inside a correction (confirmed).**

| 15m EMA alignment at the decision | Trades | EMA-exit trades | Net R |
|---|---|---|---|
| Opposing (−1) | 16 | 15 | −1.76 |
| Neutral (0) | 7 | 2 | +0.74 |
| Bullish (+1) | 17 | 0 | −2.33 (9 stops) |

The frozen exit closes at the first 15m bar after the fill whose alignment opposes the trade. A continuation entry is taken *during* a correction, when the 15m alignment is often already opposing. Those trades are therefore closed at the next 15m close, 88% within 30 minutes, before the thesis can play out. This is a mechanical interaction between two frozen rules, and it is visible in the charts (`B_time_or_ema_exit_*`).

The trades entered with bullish alignment did not avoid the exit problem by doing better: they lose through stops instead. Whether B would be positive under a different exit is **an untested hypothesis**. Testing it would be an unauthorized variant, so it was not run.

**Feature buckets (terciles; n ≈ 13 each, all CIs very wide; descriptive only)**

| Feature | Pattern (stressed per-trade result) |
|---|---|
| Healthy vs weakening correction (B1's own `weak` predicate) | Healthy 8 trades, −0.054; weakening 32, −0.091. Few corrections stay healthy; no clear separation. |
| Impulse size (ATR) | 4.3–6.7: +0.256; 6.7–8.1: −0.264; > 8.1: −0.232 |
| Correction depth (ATR) | < 2.8: +0.143; 2.8–4.0: −0.390; > 4.0: −0.010 |
| Retracement fraction | < 0.33: +0.005; 0.33–0.54: −0.305; > 0.54: +0.066 |
| Correction duration (5m bars) | 7–17: −0.175; 17–36: +0.033; > 36: −0.092 |
| Reference height (ATR) | 0.73–1.04: +0.050; 1.04–1.27: −0.437; > 1.27: +0.126 |
| Reference age (5m bars) | 3–5: −0.154; 5–10: −0.361; > 10: +0.322 |
| Entry position in the extreme-to-P0 range ("lateness") | < 0.37: −0.087; 0.37–0.46: −0.291; > 0.46: +0.143 (median MFE 1.0) |
| Room to P0 (R) | < 1.05: +0.143; 1.05–1.48: −0.319; > 1.48: −0.076 |
| Stop distance ρ (ATR) | 1.09–1.30: +0.112; 1.30–1.63: −0.364; > 1.63: −0.039 |
| Support at the extreme: area touch | yes 17, −0.132; no 23, −0.048 |
| Support at the extreme: 15m EMA20 | yes 3 trades |
| Support at the extreme: 1H trendline | yes 1 trade |
| 5m EMA stacked at the trigger | yes −0.052; no −0.116 |
| 15m close above EMA20 | yes −0.185; no +0.040 |
| Trigger candle | all 40 bullish; close location shows no monotone pattern |

None of these is monotone across all three buckets, and none was used to select anything. They are recorded for review, not as candidate filters. Selecting on any of them would be post-hoc optimization.

**Reference selection and 5m noise.** The 0.5·ATR15 rule suppressed fresh crossings of smaller pivots in only 3 of 1,055 opportunities: the meaningful-reference rule rarely chose a different pivot than "latest pivot". The median reference was 1.15 ATR above the extreme and 4–10 bars old. Minor-noise triggers were not the failure mode. The failure mode is the post-entry path: 52.5% of fills never moved 0.25 R in favour.

**Premature entries.** Of the 10 stopped trades:
- 4 belonged to opportunities whose 15m price later closed above P0 within the lifecycle;
- 2 saw the reference broken again after the stop.

**Delayed entries.** Entries late in the correction (position > 0.46) did best: +0.143, 8 of 13 wins. There is no evidence that lateness hurt.

**Previous impulse high as an obstacle.**
- 88 decisions were rejected because P0 lay inside the planned 1R.
- Their counterfactual (no qualification, uncapped fill, frozen exit) is −0.339 per trade, 46% wins.
- Among fills, the median room to P0 was 1.27 R.
- Fills with less room (< 1.05 R, including entries already above P0) did best.

**Stop distance.** Median ρ = 1.42·ATR15 (p10 1.21, p90 1.86). Stops are structural (the correction extreme minus 0.05·ATR). None was widened artificially; the frozen 1·ATR minimum and 2.5·ATR cap apply.

**Missed winners and rejected opportunities.** Counterfactual for the first decision of each never-filled B opportunity, 291 measurable:

| Group | Counterfactual per trade | Win rate |
|---|---|---|
| All never-filled B opportunities | −0.271 | 43% |
| Rejected: area inside 1R | −0.036 | — |
| Rejected: risk at or under minimum | −0.232 | — |
| Rejected: risk over cap | −0.215 | — |
| Rejected: P0 inside 1R | −0.339 | — |
| Outside decision window | −0.568 | — |

The qualification rules did not reject a population of missed winners.

**EMA recovery behaviour.** Recorded only, as the authorization requires. Entries without a 5m or 15m EMA recovery did no worse than entries with one; see the bucket table.

## 6. Critical audit (authorization §9)

Status uses the authorization's terms. *Confirmed* means shown directly by this run's ledgers. *Hypothesis* means suggested but not tested.

| Problem | Status | Evidence |
|---|---|---|
| Excessive restrictions | **Partially resolved** | B removed the area touch, depth band, momentum-loss requirement, EMA confirmation and scoring, and produced 1,055 legs and 331 decision-bearing opportunities. Fills are still only 40, because of the qualification rules (269 rejections) and the decision window (93). Counterfactuals show those rejections were not winners (−0.27 R). Confirmed. |
| Missed winners | **Resolved for B in this sample** | Rejected and never-filled opportunities' counterfactual: −0.271 per trade. For A, cancellations (7) would have been +0.33 counterfactual (n tiny), and qualification rejections −0.02. Confirmed, small samples. |
| Late entries | **Resolved (not observed)** | The cap bounded the entry price (sacrifice median 0, p90 +0.08 R for B). The latest-in-correction tercile had the best result. Confirmed. |
| Premature entries | **Recurring** | 52.5% of B fills never moved 0.25 R. 4 of 10 stopped trades' legs later exceeded P0. Confirmed. |
| False signals / LTF noise | **Resolved as a cause** | Only 3 opportunities had suppressed minor breaks; references are 1.15 ATR on median. The losses are not noise triggers. Confirmed. |
| Tight or wide stops | **Unverified / neutral** | Median ρ 1.42 ATR with frozen floor and cap. Stopped trades show median MFE 0.15, so they failed outright rather than being shaken out. Confirmed descriptively; no alternative tested. |
| Premature exits | **Recurring: newly confirmed cause** | 17 / 40 B trades exited via the frozen 15m EMA opposing exit, median 10 minutes after entry, mostly when entered with opposing alignment (15 / 16). A mechanical rule interaction. Confirmed. Effect of a different exit: hypothesis. |
| Profit giveback | **Not material** | Break-even and trailing are disabled; full +1 R target. Only 4% of B losers had MFE ≥ 0.5 R (A: 30%). Confirmed. |
| Weak directional advantage | **Recurring** | B gross +0.012 R per trade, A gross +0.084. After stressed costs: A +0.022 (CI spans 0), B −0.084, C +0.016. Confirmed. |
| Redundant confirmation | **Resolved** | B has no EMA, candle or score confirmations; the diagnostics show none would have helped. Confirmed. |
| Complexity | **Partially resolved** | B is defined deterministically, with one reference rule and one trigger. Combined lifecycle and arbitration add complexity without adding value (Δ −0.34 R). Confirmed. |
| Inconsistent instrument or market-condition performance | **Recurring** | A: SPY −0.002 vs QQQ +0.048; 2016 −11.4 R vs 2020–21 +13.0 R. B: 2 / 6 positive years. All gains come from overnight holds; intraday is negative in every configuration. Confirmed. |
| Unrealistic execution | **Resolved** | Corrected contract with capped entry; next-minute arrival; conservative targets; gap stops; base and stress costs. 9 cap cancellations in total. Frozen-engine identity proven. Confirmed. |
| Incorrect swing selection | **Resolved (verified)** | The independent oracle reproduces every crossing in random worlds. The P0 5m bar is exact for every real opportunity. Charts show T and the correction extreme placed as specified. Confirmed. |
| Stale entry authorization | **Resolved** | Fresh-crossing rule plus lifecycle terminals, with stale arms tracked (199 B stale-arm states). Example: SPY 2019-02-04, where an extended 09:50 crossing was blocked and a fresh 10:15 crossing decided. Confirmed. |

## 7. Independent assessment

1. **Setup B does not add value.** It is negative after costs in both books (−0.084 R per trade), fails every gate, and is positive in only 2 of 6 years. In the combined portfolio it contributes −0.34 R, CI [−9.6, +9.9]. It is not demonstrated, and its point estimate is not positive.
2. **The breakout foundation is preserved but weak.** Setup A reproduces the capped immediate breakout exactly. It is not harmed in C: 0 displaced, identical fills. On its own it is +3.22 R on 146 trades. Its CI spans zero, its PF is 1.04, SPY is flat, and it took nearly 6 years to recover the 2016 drawdown. It fails three of the eight gates. It is the least-refuted component, not a validated one.
3. **The main defect found in B is structural, not parametric.** Inherited B1 management exits continuation trades at the first opposing 15m alignment. That alignment is common at the moment a continuation entry is made inside a correction. Under this evaluation's own terms, keeping "original B1 management" was a requirement, so this is a finding about the requirement, not an implementation error.
4. **Do not read the feature buckets as filters.** At n ≈ 13 per bucket, with non-monotone patterns and CIs spanning zero, they are hypotheses at most.
5. **Not promoted.** "More trades" does not favour C: it has 37 more trades and slightly less net R than A.

## 8. Deliverables

| Item | Location |
|---|---|
| Frozen specification | `spec.json`, `FROZEN_SPEC.md`, `spec.sha256` (`9acc6f8`) |
| Pre-run review (source-level comparison, definitions, decisions D1–D14) | `REVIEW.md` |
| Implementation and its record | `b1v2.py`, `run_b1v2.py`, `report_b1v2.py`, `IMPLEMENTATION.md`, `IMPLEMENTATION.sha256` (`b59b5f7`) |
| Tests and checks | `test_b1v2.py`, `check_setup_a.py`, `evidence/setup_a_reproduction.json` |
| Trade, order and opportunity ledgers | `evidence/run/primary/{A,B,C}_{setup,portfolio}/`: `trades.csv.gz` (with diagnostics and B features), `orders.csv.gz` (every decision and its state, B features `f_*`), `counterfactual.csv.gz`, `b_opportunities.csv.gz`, `b_crossings.csv.gz`, `metrics.json`, `job.json`, `job.seal` |
| Determinism and provenance | `evidence/run/rerun/`, `determinism.json`, `ATTEMPTS.jsonl` |
| Aggregates | `evidence/run/summary.json` |
| Charts | `evidence/run/charts/`: `equity.png`, plus 30 trade charts (`B_target`, `B_stopped`, `B_never_moved`, `B_time_or_ema_exit`, `A_breakout`), indexed in `index.csv` |
| Evidence checksums | `evidence/SHA256SUMS` |
