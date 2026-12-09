# Research findings: all labs (Labs 1–6 and Strategy V1), for independent analysis and audit

Compiled 2026-12-09 from the repository records: findings reports, results JSON, ledgers, rules and commit history. Nothing was rerun to write it.

- **Repository:** `kyangraykg-glitch/quant-lab-2`, branch `lab5` (mirrored to `claude/new-session-r8ckin`), at commit `b0aa936`.
- **Lab 1:** ran in an earlier repository (`kyangraykg-glitch/quant-lab`) and is summarised from `LESSONS.md`.
- **Reproduction:** every figure below can be traced to the file named next to it.

---

## 0. Executive summary

- **Objective:** a practical, statistically supported intraday or swing trading strategy on liquid US index ETFs, built from price action, market structure, levels and (later) EMA 5/9/20 momentum. Mainly SPY and QQQ; also IWM and DIA (Lab 2–3b), and TSLA, GLD, PLTR, AAPL and NVDA (Lab 4).
- **Overall result:** about 560 preregistered or allocated tests, a discovery panel and one practical strategy build. None established a tradable edge.

| Pattern | Evidence |
|---|---|
| Edges are an order of magnitude below what the tests could detect, and at or below one round-trip cost | Measured entry-selection effects against random or matched controls range from −0.08 to +0.10R. Minimum detectable effects are 0.10–1.9R. Round-trip costs are about 0.03–0.08 ATR15 intraday, or 0.07–0.13R at the stops used. |
| Positive long results are mostly market drift | Random long entries with the same exits earned +0.09 to +0.12R in Lab 4 (2016–2024). |
| Shorts lost consistently | −0.18 to −0.37R per trade (Labs 3, 3b, 4, and the Strategy V1 design). |
| Price features add nothing beyond the trailing-return baseline | Lab 6 ΔIC ≤ 0.009, every interval includes 0. |
| The only statistically supported confirmatory result is not tradable | Lab 5 A09: a 15m EMA transition is followed by a 1h swing confirmation 23 points more often than controls. This is a lead/lag between two summaries of the same price move. |
| The final practical strategy is not recommended | Strategy V1 (breakout-and-retest, long, swing), 2022–2024: +0.13R per trade at 2× cost, bootstrap lower bound −0.22, 76th percentile of matched random long entries. Win rate 39% against the owner's 65–75% target. |

---

## 1. Ground rules and safeguards (all labs)

1. **Research only.** No live or paper orders. Keys are read only from environment variables and are never printed or committed.
2. **No look-ahead.** Every feature and detector has a truncation causality test: cut the data at T, recompute, and require identical earlier rows. Higher-timeframe values are used only after their bar closes, and swings only from their confirmation time.
3. **Preregistration.** Plans, rules and configs are hashed before results. Scripts refuse to run on a hash mismatch (`results/rules_lab5.sha256`, `results/lab6_spec.sha256`, `results/strategy_v1_rules.sha256`). Confirmatory runs are guarded by ledgers that refuse a second run.
4. **Multiple testing.** Holm or Bonferroni within pre-declared families; Benjamini–Yekutieli for exploratory families. A running test count is kept across labs.
5. **Inference.** Week-block (or longer) bootstrap intervals for R, so SPY and QQQ observations in the same week share a block. Minimum detectable effects are reported, and so are random-entry or matched-control benchmarks.
6. **Data lock.** Nothing after 2024-12-31 16:00 ET may be loaded for Lab 5 onward (`lab5/safety.py`).
7. **Execution assumptions:**
   - fills at the next 1-minute open after the decision bar;
   - a gap through a stop or target fills at the open;
   - stop first when both are touched in one minute;
   - costs of 1¢ per share per side (base) and 2¢ (stress), plus 0.5× and 3× sensitivity in Strategy V1.
8. **Commit safeguard** (added in Lab 6): `scripts/test_then_commit.sh` commits only if the full test suite passes. It runs with pipefail.

## 2. Data inventory and holdout status

| Data | Source / adjustment | Used by | Status |
|---|---|---|---|
| SPY, QQQ 1m regular session, 2016-01-04 to 2020-12-04 | Alpaca SIP | Lab 1 TRAIN | development |
| SPY, QQQ, IWM, DIA 1m, 2016-01-04 to 2020-12-04, adjustment `all` | Alpaca SIP | Labs 2, 3, 3b TRAIN | development |
| **"TEST" 2020-12-05 to 2026-12-04** | Alpaca SIP | **Lab 2 ran it once** (Setup A, E4 long, exit A) | spent for Setup A (`results/test_ledger.json`) |
| TSLA, GLD, PLTR, AAPL, NVDA + the old four, 2016–2024 | Alpaca SIP | Lab 4 TRAIN | development |
| **Legacy holdout 2025-01-01 to 2026-12-04** | | never opened by Labs 4–6 or Strategy V1 | **locked**. Not untouched: Lab 2 loaded data in this window, and the owner's April–May 2026 trades that inspired Lab 3 setups fall inside it. |
| SPY, QQQ 1m, 2016-01-04 to 2024-12-31, adjustment `split` | Alpaca SIP | Labs 5, 6, Strategy V1 | development; examined repeatedly, so every later result is developmental |
| Replay-reserved sessions (385 sessions, about 17%) | sealed manifest | excluded from Lab 5 A2, Lab 6 and Strategy V1 | sealed (script access only, counts only) |
| Lab 5 sealed files: `answer_key.json`, `key_charts.pdf`, `selection_detail.json` | | never opened | hashes in `docs/lab5_stage1a_report.md` |

Lab 5 coverage (`docs/lab5_stage1a_report.md`): 2,264 sessions per symbol with none missing; 879,646 SPY and 879,605 QQQ 1m rows; 18 early closes.

---

## 3. Lab 1 (first repository): v2 baseline and Track R concepts

**Source:** `LESSONS.md`. Period: TRAIN 2016-01-04 to 2020-12-04, SPY and QQQ, 15m bars.

- **Tests:**
  - 440 counted: 405 Phase 1 configurations, 13 v2 configurations, 22 Track R concepts;
  - 238 diagnostic runs that selected nothing.
- **v2 baseline** (1h break, 15m trigger, 1 ATR stop and target):
  - +0.061R per trade gross and −0.028R at 2¢ per side;
  - breaks even at about 1.2¢ per side;
  - entries beat random entries (about the 98th percentile), but random entries also lose.
- **Tuning overfit:** on random-walk data the tuned TRAIN looked profitable (+0.07R) and the test period lost (−0.13R).
- **Failed or no better:**
  - sideways-only filter, hard and soft structure filters, overlapping levels, retests;
  - calls-only, wider stops, breakeven at 0.75R.
- **Track R (BOS, CHoCH, key areas, supply and demand, sweeps, breakout-retest, range edges):**
  - none survived Holm;
  - best lead: key-area sweeps, +0.111 ATR against baseline in all 5 years, still negative after costs.
- **Inconclusive:**
  - full ICC sequence (23 events);
  - supply and demand (too few events);
  - trend lines (about 35 signals);
  - news effects (CPI and jobs dates missing; FOMC groups under 30).
- **Main lesson:** at 15m horizons, costs of about 0.07–0.08 ATR per round trip exceed any edge found.
- **TEST was not run.**

## 4. Lab 2: Setup A, trend-filtered pullback (E1–E4 entries, XB–XD exits)

**Source:** `docs/lab2_findings.md`, `results/lab2_train.json`, `results/lab2_test.json`.

- **Data and design:**
  - SPY, QQQ, IWM, DIA; TRAIN 2016-01-04 to 2020-12-04; 1¢ per side;
  - 16 configurations; rules v1.2 frozen and hashed;
  - running test count after Lab 2: 456.
- **Checks:**
  - causality 1,000 of 1,000;
  - random-walk excess check passed, but only weakly (2 of 16 configurations had enough synthetic trades).
- **TRAIN results:**
  - every interval spans 0 and every Holm-adjusted p-value is 1.00;
  - best lead E2 long: 32 trades, +0.49R [−0.29, +1.29], excess over random +0.54R, depends on its two largest winners;
  - default E4 long: 30 trades, +0.07R, excess +0.03R (57th percentile against random);
  - ablation without the trend filter: 137 long trades −0.04R (excess −0.10R); 64 short trades −0.27R;
  - shorts under the trend filter: 3–5 trades;
  - minimum detectable effect 0.9–1.7R; standard deviation of R 1.7–2.2R.
- **TEST (run once, E4 long, exit A, 2020-12-05 to 2026-12-04):**
  - 24 trades, +0.05R [−0.62, +0.84];
  - excess +0.04R; 58th percentile against random;
  - minimum detectable effect about 1R;
  - verdict: inconclusive on sample size.
- **Context:** buy-and-hold beat every configuration (SPY +100%, QQQ +191% over TRAIN). The strategy was in the market under 1% of the time.
- **Verdict:** no edge was demonstrated.

## 5. Lab 3: Setups B (trend-line bounce) and C (break of the last lower high), 15m trigger

**Source:** `docs/lab3_findings.md`, `results/lab3_train.json`. Same TRAIN and symbols. 12 configurations; running count 468.

- **Leads (exploratory):**
  - C long, exits A and B: 91 trades, +0.14R [−0.14, +0.43], excess +0.08 to +0.10R, 74th percentile against random;
  - B+C long, exit A: 137 trades, +0.08R, excess +0.02R.
- **No edge:**
  - every B configuration;
  - C short and B+C short, −0.35 to −0.37R, with the interval below 0;
  - B+C long, exit B.
- **Power:** minimum detectable effect 0.42–0.89R.
- **Leans on outliers:** without its two largest winners, C long falls to +0.05R.

## 6. Lab 3b: the same setups with a 5m trigger and 5m runner exit

**Source:** `docs/lab3b_findings.md`. 6 primary tests; running count 474.

- **Leads:** C long, exit A: 126 trades, +0.13R [−0.10, +0.36], excess +0.04R. C long with the 5m runner: +0.15R, excess +0.04R.
- **Not cost-fragile:** at 2¢ the C leads earn +0.11 and +0.12R; break-even cost is 5.9–6.5¢ per side.
- **No edge:** B long, and B+C long (excess −0.00 and −0.03R).
- **Power:** minimum detectable effect 0.34–0.47R for C; the lead's excess is about a tenth of that.
- **Hindsight tag:** entries the 15m rule would never have taken lost −0.75R. The tag uses hindsight and cannot be a filter.
- **Shorts:** C short −0.34R [−0.59, −0.08].

## 7. Lab 4: Setups B and C on five new symbols, 2016–2024

**Source:** `docs/lab4_findings.md`. Primary symbols TSLA, GLD, PLTR, AAPL, NVDA, long only. 6 primary tests; running count 480.

- **Leads:**
  - C long, 15m: 229 trades, +0.13R, excess **+0.02R**;
  - C long, 5m: 311 trades, +0.14R, excess **+0.05R**.
- **Drift:** random long entries with the same exits made +0.09 to +0.12R, so most of C's return is market drift.
- **Concentration:** most of the excess comes from GLD. Without GLD it is −0.06R (15m) and +0.01R (5m).
- **No edge:** B long (excess −0.15 and −0.11R) and B+C long.
- **Years:** every primary configuration lost in 2021 and 2022.
- **Power:** minimum detectable effect 0.26–0.40R, about ten times the C lead's excess.
- **Holdout:** proposed (C long, 5m, new five), but not run.

## 8. Lab 5: structure detectors, chart review, behavioural replay, Amendment A2 outcome tests

**Sources:** `docs/rules_lab5.md` (sections 1–16), `results/lab5_plan.md`, `results/lab5_ledger.json`, `docs/lab5_stage0_report.md`, `docs/lab5_stage1a_report.md`, `docs/lab5_replay_report.md`, `docs/lab5_replay_defects.md`, `docs/lab5_a2_readiness.md`, `docs/lab5_a2_results.md`, `results/lab5_a2_results.json`. SPY and QQQ 1m, 2016–2024, split-adjusted.

### 8.1 Stages before the outcome tests
- **Stage 0:** rules v1.0, an 84-test plan (later replaced) and a data lock.
- **Stage 1A:** seven swing and structure detectors, S0 to S6 (fractal, N-bar fractal, ATR zigzag, prominence, Donchian rank, nested, leg-size rank), with confirmation-lag tables.
  - A blind 24-chart owner review was prepared.
  - It was superseded by Amendment A1: 13 annotated charts kept for qualitative discovery only, scoring disabled. The sealed answer files were never opened.
- **Behavioural replay:**
  - a custom 1m replay tool and 20 official episodes (sealed sample), split 10 fitting and 10 held-out;
  - defects D0–D8 logged (D4: the entry ticket accepted wrong-side stops);
  - **protocol deviation PD1:** the owner was told fitting-half membership after the replay and before the rules were frozen. The documents were redacted; redaction does not restore blinding.
- **Candidate rules C1r and C2r** (frozen, then evaluated once on the held-out half):
  - agreement 0.30 [0.17, 0.54] and 0.39 [0.23, 0.58];
  - balanced accuracy 0.38 and 0.29;
  - both below the "always wait" baseline of 0.45;
  - archived as evaluated (`results/lab5_candidate_rules_heldout.json`).
- **The replay sampled the owner's style:**
  - median stop 6.0 ATR15, median target 9.7 ATR15;
  - one early order, then "Play to end";
  - 14 of 120 checkpoints answered.

### 8.2 Amendment A2 design (`docs/rules_lab5.md` section 16)
- **Allocation:** 77 tests, revised from 101 by pooling support and resistance.
  - Ledger A (60-minute reaction, ATR15 units) and Ledger B (5-session first passage, R units), 2.5% each.
  - Holm split P 1.75% / I 0.75%; Tier 2 controlled by Benjamini–Yekutieli at q = 0.10.
- **Events:**
  - S2 1h/4h swing levels and zones (SW);
  - prior-day and prior-week highs and lows (REF);
  - structure events;
  - EMA states (5/9/20, loose and strict alignment, transition, weakening, established, aligned, consolidation).
- **Controls:** matched placebo levels and non-event bars, 20 per event, on instrument, time of day, 2-year band, 1h state, gap state and ATR bin.
- **Power gate:** 6 tests confirmatory; all others estimation only.
- **Null calibration** at the actual per-test α (0.58%) and for Holm (1.75%): rejection 0.55% in both the iid and clustered scenarios; Holm family error 1.4% and 1.7% (`results/lab5_a2_null_alpha.json`).

### 8.3 Confirmatory results (run once, 2026-12-09; intervals 99.42%)

| Test | n | Effect [CI] | Holm p | Verdict |
|---|---|---|---|---|
| A02 reference-level touch, 60 min (ATR15) | 3168 | +0.014 [−0.060, 0.090] | 0.97 | not supported (negligible) |
| A06 with-trend vs counter-trend, 60 min | 1631 / 1511 | +0.046 [−0.139, 0.232] | 0.97 | inconclusive |
| A09 EMA transition → 1h swing within 4 bars (risk difference) | 4095 | +0.231 [0.205, 0.258] | 0.0003 | **supported** (timing only, no trade) |
| B01 swing-zone touch, 5 sessions (R) | 960 | −0.084 [−0.285, 0.113] | 0.55 | inconclusive |
| B02 reference-level touch, 5 sessions (R) | 1993 | −0.021 [−0.167, 0.125] | 0.70 | not supported (negligible) |
| B05 with-trend vs counter-trend, 5 sessions (R) | 949 / 925 | +0.158 [−0.174, 0.492] | 0.55 | inconclusive |

**Estimates (not confirmatory):**
- A01 swing-level touch: −0.017.
- Structure-extreme touches: A03 +0.027, B03 +0.020.
- A04 BOS: −0.49 [−0.84, −0.16] (n 65).
- CHoCH: n 12.
- Q5, EMA added to structure: AUC +0.049 [0.017, 0.080].
- Walk-forward models M0–M3: every net expectancy negative.
  - Increments at 60 min are 0 or negative.
  - At 5 sessions, adding EMA (M2) gives +0.037R [−0.030, 0.113] against a 0.29R margin, and the sign flips between years.
- Net after costs: Ledger A events −0.07 to −0.11 ATR15; Ledger B −0.10 to −0.37R.
- Median favourable excursion stayed below median adverse excursion (MFE < MAE) in every Ledger B family.

**Lab 5 closed by the owner** (ledger `closed`).

## 9. Lab 6: price-only discovery panel (Phase D), exploratory

**Sources:** `docs/rules_lab6.md`, `config/lab6.yaml`, `docs/lab6_results.md`, `results/lab6_results.json`, `results/lab6_ledger.json`.

- **Panel:**
  - every 15m close of SPY and QQQ, 2016–2024: 91,088 rows;
  - walk-forward out-of-fold 2019–2024: 63,208 rows.
- **Baseline model (B):** trailing returns (1, 4, 26 and 130 bars), gap, volatility, ATR percentile, time of day, instrument, drift.
- **Full model (F):** B plus 12 features:
  - displacement, efficiency ratio, compression-then-expansion;
  - correction depth and duration;
  - internal and external structure breaks with decay;
  - failed break and reclaim at reference levels, level test count;
  - EMA separation, EMA slope change, 1h EMA alignment.
- **Labels:** entry at the next 1m open; exits at 60 minutes, the session close and 5 sessions (overnight gaps included). A one-bar-delay variant was also scored.
- **Gate (frozen before running), per horizon; all three parts required:**
  - (a) ΔIC interval at 98.33% above 0;
  - (b) ΔIC > 0 in at least 4 of 6 years and in both instruments;
  - (c) incremental decile spread at least 2× the stress cost.

| Horizon | ΔIC [CI] | Spread full / baseline (ATR15) | 2× stress cost | Gate |
|---|---|---|---|---|
| 60 min | +0.009 [−0.003, 0.022] | 0.033 / 0.029 | 0.104 | fail |
| Session close | +0.003 [−0.018, 0.023] | 0.020 / −0.030 | 0.108 | fail |
| 5 sessions | +0.003 [−0.015, 0.023] | 0.176 / 0.162 | 0.108 | fail |

- **Per feature:** 3 of 36 single-feature estimates exclude 0 (1.8 expected by chance), and two have the wrong sign.
- **One-bar delay:** results unchanged.
- **Baseline at 5 sessions:** IC 0.049 (not a hypothesis; recorded only).
- **Outcome:** Phase S not run, no candidate frozen.

## 10. Strategy V1: practical rule-based strategy (developmental)

**Sources:** `strategy/rules_v1.yaml`, `strategy/engine.py`, `scripts/strategy_v1.py`, `strategy/frozen_v1.json`, `docs/strategy_v1_results.md`, `docs/strategy_playbook.md`, `results/strategy_v1.json`, `results/strategy_v1_design.json`, `results/strategy_v1_random.json`, `results/strategy_ledger.json`.

- **Setups:**
  - A: trend continuation after a correction, using the EMAs;
  - B: rejection at an area plus a 15m structural transition;
  - C: breakout above the last 1h swing high, then a retest.
- **Design choices:**
  - structural stops with a 1.5 ATR15 cap (wider = skip) and a 0.5 ATR15 floor;
  - targets at the nearest opposing area, 1R minimum (closer area = skip), capped at 3R, 2R if no area ahead;
  - intraday (flat 15:55) and swing (3 sessions) modes;
  - optional EMA exit;
  - grades A and acceptable.
- **Protocol:**
  - design on 2016–2021 with K1–K4;
  - one refinement, K5 = K4 long only, targeting the shorts' −0.24R on 192 trades;
  - freeze by a declared rule;
  - single evaluation on 2022–2024.
- **Family outcomes:**
  - A negative (−0.23 to −0.58R): dropped;
  - B 2–6 trades: insufficiently tested;
  - C retained.
- **Frozen strategy:** K5, setup C, long only, swing, EMA exit, grades A and acceptable.

| | 2016–2021 (design, selection-biased) | 2022–2024 (evaluation) |
|---|---|---|
| Trades | 175 | 105 |
| Win rate | 36.6% | 39.0% [29.0, 50.2] |
| Net R, base | +0.204 | +0.165 [−0.191, 0.524] |
| Net R, 2× cost | +0.114 | +0.132 [−0.224, 0.492] |
| Profit factor | 1.29 | 1.24 |
| Max drawdown | 19.3R | 8.3R |
| Percentile vs matched random long entries (2× cost) | 96th | 76th |

- **By year (2022–2024):** 2022 −0.11R, 2023 +0.35R, 2024 +0.20R.
- **By instrument:** SPY +0.22R, QQQ +0.10R.
- **Recommendation rule (fixed in advance):**
  - expectancy, year and instrument criteria passed;
  - bootstrap lower bound **failed**;
  - verdict: **not recommended** for forward validation.
- **Sample restrictions (owner query, 2026-12-09).** There was no trade-frequency cap, and the one-position-per-instrument rule skipped 0 trades in design and 1 in evaluation. The low rate (about 2.9 trades a month) came from:
  - rare qualifying retests: about half of the long breakouts never produced one;
  - long-only, which removed about 45% of candidates;
  - the replay reservation (about 17%);
  - the entry window (about 15%);
  - dropping setups A and B; A lost most of its candidates to the stop cap.
  - MFE and MAE were not recorded in V1.
- **Owner requirement for future work:** evaluate every qualifying setup independently at the setup level, separately from portfolio-level executable results.

## 10b. Strategy V2 (added 2026-12-09): unified framework, developmental

**Sources:** `strategy/rules_v2.yaml`, `strategy/engine_v2.py`, `scripts/strategy_v2.py`, `docs/strategy_v2_results.md`, `docs/strategy_v2_playbook.md`, `results/strategy_v2*.json`.

- **Design:**
  - four families (A breakout, B continuation, C reversal, D countertrend), each run as an opportunity lifecycle;
  - a bounded area inventory, 15m or 5m confirmation, M_A/M_B/M_C management;
  - every qualifying setup evaluated at the setup level, with no frequency caps.
- **Budget:** 6 configurations (V2_1–V2_5 plus the refinement V2_6: early exit at +1R, one entry per opportunity). On 2016–2021 every configuration's all-cell total was flat to negative, and shorts lost again.
- **Frozen:** V2_6 with the long cells A and B. It was the only eligible configuration.

| V2_6 frozen, setup level | Trades | Win rate | 2× net [95% CI] | PF base | Max DD |
|---|---|---|---|---|---|
| 2016–2021 design (selection-biased) | 720 | 50.0% | +0.079R [−0.029, 0.197] | 1.27 | 31.3R |
| 2022–2024 single evaluation | 367 | 58.6% | +0.232R [+0.092, +0.408] | 1.66 | 10.1R |

- **Evaluation result:**
  - all six pre-declared criteria passed;
  - 100th percentile against matched random long entries with the same management;
  - portfolio level +0.16R at 2× cost.
- **Caveats:**
  - 2022–2024 had been seen in the V1 evaluation;
  - the refinement was chosen after the design runs;
  - the design-period interval includes 0;
  - 2016 and 2017 lost;
  - the win rate is below the 65–75% goal.
- **Look-ahead check:** the truncation rerun at 2023-06-15 reproduced 488 of 489 trades, outcomes included (`results/strategy_v2_truncation.json`).
- **Recommendation:** independent validation is justified; the strategy is not validated.

---

## 11. Cross-lab synthesis

| Component | Labs | Best measured effect | Status |
|---|---|---|---|
| Key-area sweeps | 1 | +0.111 ATR vs baseline; negative after costs | least bad, not an edge |
| Break of the last lower high / breakout-retest, long | 3, 3b, 4, V1 | +0.02 to +0.10R over random; V1 at the 76th percentile out of sample | least bad, mostly drift |
| Trend context at 5 sessions | 5 | +0.16R, inconclusive | least bad |
| EMA as a classifier | 5 | AUC +0.049 (estimate) | least bad |
| Level touches (swing, reference) | 1, 5 | negligible or negative | failed |
| Trend-line bounce | 3, 3b, 4 | −0.15 to 0 over random | failed |
| Structure confirmation (BOS, CHoCH) | 1, 5, 6 | BOS −0.49 (n 65) | failed or insufficient |
| Shorts | 2–4, V1 | −0.18 to −0.37R | failed |
| EMA pullback continuation (V1 setup A) | V1 | −0.23 to −0.58R | failed |
| Displacement, compression, correction, sequence and EMA features | 6 | ΔIC ≤ 0.009 | failed |
| Owner-behaviour rules (replay) | 5 | below the always-wait baseline | failed |
| Parameter tuning | 1 | overfit | failed |

## 12. Test count

| Lab | Counted tests | Notes |
|---|---|---|
| 1 | 440 | plus 238 diagnostics |
| 2 | 16 (456) | plus one TEST run |
| 3 | 12 (468) | |
| 3b | 6 (474) | |
| 4 | 6 (480) | |
| 5 | 77 allocated (557) | 6 confirmatory after the power gate |
| 6 | 3 gated horizons + 36 descriptive | exploratory |
| Strategy V1 | 5 configurations + 1 frozen evaluation | developmental |

---

## 13. Known limitations, deviations and disclosures (for the auditor)

1. **Data reuse:** 2016–2024 was examined by Labs 1–6, so every Lab 5+ result is developmental. The 2025–2026 window is locked but not untouched (Lab 2 TEST; the owner's 2026 trades inspired Lab 3 setups).
2. **PD1** (Lab 5 replay): the owner was unblinded to fitting and held-out membership before the rules were frozen. The held-out decisions themselves were made blind. Claude also saw the held-out logs at receipt.
3. **Replay tool defects D0–D8** (`docs/lab5_replay_defects.md`): D4 wrong-side stops; D6 an E01 restart, with the replacement log approved; D2 future bars sit in the page data; D7 frozen wall time.
4. **Lab 5 A2 run conventions** were recorded just before the lock opened (rules 16.11):
   - 2-week bootstrap blocks for Ledger B;
   - Q4 control matching;
   - Bonferroni-level verdict intervals;
   - risk measured from the fill.
   The null-alpha script first crashed on JSON serialisation and was rerun (2000 sims) before the lock.
5. **Lab 5 closing commit `8fa2472` was made with one failing test.** The test pipeline masked the exit code. The failing tests (which assumed the lock was still closed) were fixed in `4087464` and `b665768`; the `test_then_commit.sh` safeguard was added afterwards.
6. **Strategy V1 design:**
   - the K5 refinement was chosen after seeing K1–K4, which the protocol permitted (one cycle);
   - the selection function was corrected to score only retained families, as the declared rule requires, after the design runs and before the freeze;
   - the design-period figures are selection-biased;
   - V1 applied one position per instrument; a counts-only check found it skipped 0 and 1 trades.
7. **Lab 6 data:** 385 replay-reserved sessions were excluded (about 17%), and the inner cross-validation folds were not purged across year boundaries (negligible).
8. **Costs:** a flat 1¢ per share per side base and 2¢ stress, with no market-impact model. Results in R depend on stop size: small stops inflate the per-trade cost in R.
9. **Not tested anywhere:** options, futures (desk research only, `docs/lab5_futures_feasibility.md`), order-flow or volume data, real broker fills, daily or longer horizons as a primary design, and non-US markets.

## 14. Suggested audit checklist

- Re-derive one confirmatory test end to end from code (for example Lab 5 B02) and compare with `results/lab5_a2_results.json`.
- Verify the hashes:
  - `python scripts/lab5_hash.py`;
  - compare `results/lab6_spec.sha256` and `results/strategy_v1_rules.sha256` with `sha256sum` of the files they list.
- Run the full suite: `python -m pytest -q` (242 tests at `b0aa936`). The causality tests are in `tests/test_lab6.py`, `tests/test_strategy_v1.py` and the Lab 5 tests.
- Check that no loaded data passes the lock (`lab5/safety.py`), and that sealed files were never read: grep the scripts for their paths.
- Review the matching quality, the block length for multi-session overlap, and the null calibration (`results/lab5_a2_null_check.json`, `results/lab5_a2_null_alpha.json`).
- Re-examine Strategy V1 at the setup level without the one-position rule. This needs owner approval: the frozen evaluation must not be overwritten.

## 15. File index

| Area | Key files |
|---|---|
| Lab 1 | `LESSONS.md` |
| Lab 2 | `docs/rules.md`, `results/lab2_plan.md`, `docs/lab2_findings.md`, `results/lab2_train.json`, `results/lab2_test.json`, `results/test_ledger.json` |
| Lab 3 / 3b | `docs/rules_lab3.md`, `docs/rules_lab3b.md`, `docs/lab3_findings.md`, `docs/lab3b_findings.md`, `results/lab3_train.json`, `results/lab3b_train.json` |
| Lab 4 | `docs/rules_lab4.md`, `docs/lab4_findings.md`, `results/lab4_train.json` |
| Lab 5 | `docs/rules_lab5.md`, `results/lab5_plan.md`, `results/lab5_ledger.json`, `docs/lab5_*_report.md`, `docs/lab5_replay_*.md`, `docs/lab5_a2_results.md`, `results/lab5_a2_*.json`, `results/lab5_candidate_rules_heldout.json`, `lab5/` |
| Lab 6 | `docs/rules_lab6.md`, `config/lab6.yaml`, `docs/lab6_results.md`, `results/lab6_*.json`, `lab6/features.py`, `scripts/lab6_run.py` |
| Strategy V2 | `strategy/rules_v2.yaml`, `strategy/engine_v2.py`, `scripts/strategy_v2*.py`, `docs/strategy_v2_*.md`, `docs/playbook_v2/`, `results/strategy_v2*.json`, `tests/test_strategy_v2.py` |
| Strategy V1 | `strategy/`, `scripts/strategy_v1*.py`, `docs/strategy_v1_results.md`, `docs/strategy_playbook.md`, `docs/playbook/`, `results/strategy_v1*.json`, `results/strategy_ledger.json` |
| Key commits | Lab 5 lock `67bb5c0`, results `d48128b`; Lab 6 freeze `6beae3c`, run `1144c2a`; V1 freeze `c228c1b`, evaluation `b0aa936` |
