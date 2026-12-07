# Lab 2 findings (TRAIN, plus one TEST run of E4 long with exit A)

Date: 2026-12-07. Data: SPY, QQQ, IWM and DIA, regular-session 1-minute bars, 2016-01-04 to
2020-12-04. Rules v1.2, frozen before any result (hash-checked). Plan revision 4 with section 17.
Costs: 1 cent per share per side. **TEST has been run once** (section 7), on the frozen spec E4 long
with exit A, after the owner reversed the earlier decline. The ledger refuses any further TEST run.

## Verdict (owner decisions, 2026-12-07)
- **TEST run once (owner approval, later the same day), E4 long with exit A:** 24 trades,
  label **inconclusive on sample size** (under 30). Mean net R +0.05 [-0.62, +0.84], excess over
  matched random +0.04 [-0.63, +0.87]. TEST neither supports nor weakens the lead in any
  meaningful way; it is about as flat as TRAIN was. Details in section 7. The entries below on
  "TEST declined" are the earlier decision, kept for the record.
- **TEST declined.** The rule-proposed spec (E4 long with exit A) was not frozen and TEST was
  not run. TEST (2020-12-05 to 2026-12-04) stays locked and unspent; the loader still refuses
  it without the flag and a frozen-spec hash.
- **The lab closes on TRAIN with these labels** (plan section 16.5):
  - Exploratory leads, unconfirmed: E2 long, E4 long, XB long, XC long, XD long. "Lead" means
    positive mean net R and positive excess over matched random entries on at least 30 trades.
    It proves nothing: every interval spans zero and every Holm-adjusted p-value is 1.00.
  - Inconclusive on sample size: E1 long and E3 long (27 trades each), and every short E, XB,
    XC and XD configuration (3 to 5 trades).
  - No edge found on TRAIN: the ablation without the trend filter, long (137 trades) and short
    (64 trades).
- **Overall: no edge was demonstrated.** The trend-filtered long setup is unproven, neither
  shown to work nor shown not to; the sample is too small to tell. The setup without the trend
  filter did not beat random entries.
- **Running test count:** 456 (440 from Lab 1 plus the 16 configurations here), plus the one
  TEST run of E4 long with exit A. TEST is now spent.
- **Skipped by the owner:** the check of the owner's own example trades.
- **Kept for later:** the review pipeline (data with the TEST lock, bars, detector, causality and
  random-walk checks, exits, matched benchmark, intervals, labels) and the trade journal
  (`journal/`), which records real trades against the checklist and reports them descriptively.
  Real journal trades are the main way to add evidence on this idea without spending TEST.

## The short version
- **Nothing here proves an edge, and nothing could.** The plan said so before the run, and the
  results agree: every interval is wide and spans zero, and every Holm-adjusted p-value is 1.00.
- **Labels (plan section 16.5):** five long configurations are "exploratory leads" (E2, E4, XB,
  XC, XD); E1 and E3 long are "inconclusive on sample size" (27 trades each); all short E, XB,
  XC, XD configurations are "inconclusive on sample size" (3 to 5 trades); both ablations (no
  trend filter) are "no edge found on TRAIN".
- **The leads are thin.** The best one, E2 long (N = 2), made +0.49R per trade over 32 trades,
  but the interval runs from -0.29 to +1.29R and the result leans on a few big winners. The
  default E4 long made +0.07R per trade, about the same as matched random entries (+0.05R).
- **The trend filter appears to matter, but only descriptively:** without it (ablation, 137 long
  trades) the setup lost -0.04R per trade and did worse than random entries (-0.10R excess).
- **Buy-and-hold beat everything** by a wide margin over this period (SPY +100%, QQQ +191%).

## 1. Checks before the results
- Causality test on real data: PASS, 1,000 of 1,000 (4 symbols, 25 cuts each, 5 entry variants,
  2 directions). Unit tests: 23 pass, including hand-made exit paths (stop, target, gap fills,
  stop-first in one minute, time stop, breakeven, runner trail, half-and-runner).
- Random-walk check, excess part: PASS, but weak. On synthetic data with no edge, zero was inside
  the 95% interval of mean excess for both configurations with at least 20 trades (the two
  ablations: +0.27R and +0.23R). The other 14 had too few synthetic trades to judge.

## 2. Results per configuration
All four symbols pooled per direction; one trade at a time per symbol and direction with the
real exits. Win = net R above 0. Intervals: exact for the win rate, week-block bootstrap for R
(10,000 resamples). The excess interval and p-value are shown only with 20+ trades (plan 16.4).
Holm over the 16 is information only.

| Config | Label | Trades | Clusters | Win rate [exact 95% CI] | Mean net R [95% CI] | Random mean R | Mean excess R [95% CI] | One-sided p (Holm, info) | Percentile vs random |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E1 long | inconclusive on sample size | 27 | 19 | 41% [22, 61] | +0.41 [-0.46, +1.32] | -0.06 | +0.47 [-0.41, +1.39] | 0.16 (1.00) | 92 |
| E1 short | inconclusive on sample size | 3 | 3 | 0% [0, 71] | -2.01 n/a | -0.11 | -1.90 n/a | n/a | 2 |
| E2 long | exploratory lead | 32 | 24 | 44% [26, 62] | +0.49 [-0.29, +1.29] | -0.04 | +0.54 [-0.25, +1.34] | 0.10 (1.00) | 96 |
| E2 short | inconclusive on sample size | 3 | 3 | 0% [0, 71] | -2.01 n/a | -0.14 | -1.86 n/a | n/a | 2 |
| E3 long | inconclusive on sample size | 27 | 24 | 33% [17, 54] | +0.11 [-0.58, +0.87] | +0.04 | +0.07 [-0.61, +0.83] | 0.40 (1.00) | 60 |
| E3 short | inconclusive on sample size | 5 | 5 | 20% [1, 72] | -1.21 n/a | -0.40 | -0.82 n/a | n/a | 16 |
| E4 long | exploratory lead | 30 | 26 | 33% [17, 53] | +0.07 [-0.54, +0.75] | +0.05 | +0.03 [-0.58, +0.70] | 0.45 (1.00) | 57 |
| E4 short | inconclusive on sample size | 5 | 5 | 20% [1, 72] | -1.21 n/a | -0.44 | -0.77 n/a | n/a | 17 |
| XB long | exploratory lead | 30 | 26 | 30% [15, 49] | +0.08 [-0.57, +0.81] | +0.05 | +0.03 [-0.60, +0.73] | 0.43 (1.00) | 55 |
| XB short | inconclusive on sample size | 5 | 5 | 20% [1, 72] | -1.05 n/a | -0.43 | -0.62 n/a | n/a | 25 |
| XC long | exploratory lead | 30 | 26 | 33% [17, 53] | +0.08 [-0.55, +0.78] | +0.02 | +0.05 [-0.57, +0.73] | 0.41 (1.00) | 57 |
| XC short | inconclusive on sample size | 5 | 5 | 20% [1, 72] | -1.13 n/a | -0.42 | -0.72 n/a | n/a | 22 |
| XD long | exploratory lead | 30 | 26 | 33% [17, 53] | +0.07 [-0.54, +0.75] | +0.03 | +0.05 [-0.56, +0.71] | 0.42 (1.00) | 58 |
| XD short | inconclusive on sample size | 5 | 5 | 20% [1, 72] | -1.21 n/a | -0.34 | -0.87 n/a | n/a | 14 |
| ABL long | no edge found on TRAIN | 137 | 87 | 34% [26, 43] | -0.04 [-0.33, +0.27] | +0.06 | -0.10 [-0.39, +0.20] | 0.75 (1.00) | 24 |
| ABL short | no edge found on TRAIN | 64 | 45 | 38% [26, 50] | -0.27 [-0.77, +0.25] | -0.18 | -0.08 [-0.56, +0.41] | 0.63 (1.00) | 35 |

Further metrics (configurations with 20+ trades):

| Config | Avg win R | Avg loss R | Profit factor | Max DD R | Losing streak | Avg hold (h) | MFE R | MAE R | Giveback R | Break-even slip (c/side) | MDE strict / loose (clusters) | SD of R |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E1 long | +2.74 | -1.19 | 1.59 | -8.2 | 6 | 16.9 | 1.54 | 0.88 | 1.06 | 7.0 | 1.93 / 1.34 | 2.17 |
| E2 long | +2.64 | -1.17 | 1.75 | -8.2 | 6 | 15.8 | 1.54 | 0.83 | 0.98 | 8.3 | 1.68 / 1.17 | 2.11 |
| E3 long | +2.48 | -1.08 | 1.15 | -6.0 | 5 | 14.7 | 1.07 | 0.82 | 0.90 | 2.7 | 1.41 / 0.98 | 1.80 |
| E4 long | +2.36 | -1.07 | 1.10 | -6.8 | 6 | 13.3 | 1.03 | 0.81 | 0.89 | 2.1 | 1.27 / 0.89 | 1.74 |
| XB long | +2.66 | -1.02 | 1.11 | -8.5 | 6 | 14.3 | 1.31 | 0.81 | 1.16 | 2.3 | 1.36 / 0.95 | 1.85 |
| XC long | +2.38 | -1.07 | 1.11 | -7.6 | 6 | 14.3 | 1.31 | 0.81 | 1.17 | 2.2 | 1.31 / 0.91 | 1.79 |
| XD long | +2.36 | -1.07 | 1.10 | -6.8 | 6 | 13.3 | 1.03 | 0.81 | 0.89 | 2.1 | 1.27 / 0.89 | 1.74 |
| ABL long | +2.08 | -1.14 | 0.95 | -38.7 | 9 | 12.7 | 1.05 | 0.85 | 1.03 | 0.3 | 0.69 / 0.48 | 1.74 |
| ABL short | +1.84 | -1.53 | 0.72 | -31.6 | 9 | 12.0 | 1.08 | 1.10 | 1.29 | -3.2 | 1.12 / 0.78 | 1.87 |

The MDE (smallest effect the sample could detect with 80% power, from the measured standard
error, scaled to clusters) is 0.9 to 1.7R for the leads. The measured SD of R is 1.7 to 2.2R,
higher than the 1.2R the plan assumed, so power is even lower than forecast.

The break-even slippage against random entries is not meaningful here (costs hit the strategy
and the random entries almost equally, so the formula divides by nearly zero); it is in the
JSON but should be ignored.

## 3. Exits A to D on the same E4 trades (side by side)
| Exit | Long (30 trades): mean net R, win rate, MFE, MAE, giveback | Short (5 trades): mean net R |
| --- | --- | --- |
| A fixed target | +0.07R, 33%, 1.03, 0.81, 0.89 | -1.21R |
| B runner | +0.08R, 30%, 1.31, 0.81, 1.16 | -1.05R |
| C half + runner | +0.08R, 33%, 1.31, 0.81, 1.17 | -1.13R |
| D breakeven at 1R | +0.07R, 33%, 1.03, 0.81, 0.89 | -1.21R |

D is identical to A in this sample: every trade that reached +1R went on to the target or the time
stop, so the breakeven stop never fired. The runner (B, C) captured more of the move (MFE 1.31
vs 1.03R) but gave more back, ending at about the same place. The differences are far below
the MDE.

## 4. By year, symbol and tags (descriptive only, no tests)
Year (trades / mean net R):
- E2 long: 2016: 4 / -1.33 | 2017: 6 / +0.38 | 2018: 10 / +1.08 | 2019: 8 / +0.88 | 2020: 4 / +0.24
- E4 long: 2016: 4 / -1.09 | 2017: 8 / -0.14 | 2018: 8 / +0.53 | 2019: 5 / +1.20 | 2020: 5 / -0.53
- ABL long: 2016: 23 / -0.38 | 2017: 35 / -0.48 | 2018: 28 / -0.31 | 2019: 33 / +0.95 | 2020: 18 / -0.13

E2 long had positive excess in 4 of 5 years, E4 long in 2 of 5. Per symbol, E4 long: DIA: 10 trades, +0.44R; IWM: 4 trades, +0.28R; QQQ: 11 trades, -0.53R; SPY: 5 trades, +0.50R.

**Entry position** (percent of HL-to-target distance already covered at entry):
- E4 long: 0-25: 1 trades, -1.07R; 25-50: 3 trades, +0.36R; 50-75: 23 trades, +0.23R; 75-100: 3 trades, -1.08R
- E2 long: 25-50: 7 trades, +1.13R; 50-75: 19 trades, +0.47R; 75-100: 6 trades, -0.17R
- ABL long: 0-25: 2 trades, -1.05R; 25-50: 21 trades, -0.13R; 50-75: 76 trades, -0.05R; 75-100: 38 trades, +0.10R

**Gap flag** (armed or triggered through an overnight gap):
- E4 long: False: 24 trades, -0.09R; True: 6 trades, +0.70R (armed through a gap 5, triggered through a gap 1)
- E2 long: False: 28 trades, +0.44R; True: 4 trades, +0.90R
- ABL long: False: 121 trades, -0.09R; True: 16 trades, +0.36R
- ABL short: False: 50 trades, -0.34R; True: 14 trades, +0.00R

Gap-flagged trades did better in every configuration shown, but there are only 4 to 16 of them,
so this is a pattern to note, not a finding. Depth tags are in the JSON (`by_depth`).

## 5. Buy-and-hold over TRAIN
| Symbol | Total return | Annualised | Max drawdown |
| --- | --- | --- | --- |
| SPY | 100% | 15.2% | -34% |
| QQQ | 191% | 24.3% | -28% |
| IWM | 81% | 12.9% | -41% |
| DIA | 97% | 14.8% | -37% |

| Config | Total return at 1% risk per trade, no compounding | Time in market (largest per-symbol book) |
| --- | --- | --- |
| E2 long | +15.8% | 0.43% |
| E4 long | +2.1% | 0.33% |
| XB long | +2.5% | 0.39% |
| XC long | +2.3% | 0.39% |
| ABL long | -5.2% | 1.50% |
| ABL short | -17.0% | 0.63% |

The strategy is in the market well under 1% of the time per symbol, so this is not a like-for-like
comparison; it shows the setup is not a substitute for holding the index.

## 6. What worked, what did not, what is unproven
- **Worked (as a method):** the pipeline is causal (tested), the benchmark is matched, and the
  pre-registered plan held: no rule changed after the results.
- **Did not work:** the setup without the trend filter (ablation) lost money and trailed random
  entries on 137 long and 64 short trades. Shorts in trend were too rare to judge (3 to 5).
- **Unproven:** whether the trend-filtered long setup has any edge. The leads are positive but
  within noise: E4 long is indistinguishable from random entries (57th percentile among random
  draw-sets), E2 long looks better (96th percentile, p = 0.10 before correction) but has 32
  trades, a wide interval and depends on its largest winners (without the best two trades its
  mean falls to +0.18R).
- **Fragility:** E4 long has exactly 30 trades, the threshold for a label. One fewer and it would
  be "inconclusive on sample size".

Files: `results/lab2_train.json` (Lab 1 shape), `results/lab2_train_summary.csv`,
`results/lab2_trades_train.csv` (438 trades with tags and random means),
`results/lab2_exits_side_by_side_E4.csv`, `results/lab2_random_walk_excess.json`.

## 7. The TEST run (E4 long, exit A, once)
Frozen spec: `results/frozen_spec.yaml` (hash in `results/frozen_spec.sha256`), committed before
any TEST bar was downloaded. It was revised once for YAML syntax only, after the download and
before any TEST detector or outcome was computed. Rules v1.2 hash checked before the run. TEST
= 2020-12-05 to 2026-12-04; TRAIN minutes used only as indicator warm-up; only trades signalled in
TEST count; the random pool is TEST bars only. Run recorded in `results/test_ledger.json`.

Checks: TEST data complete for all four symbols (1,506 sessions; 0 to 9 minutes missing for
SPY, QQQ and IWM; 1,584 for DIA, about 0.3%). Causality check on TEST: **PASS, 100 of 100**
(E4 long, 25 cuts per symbol inside TEST).

| Line | Trades | Clusters | Win rate [exact 95% CI] | Mean net R [95% CI] | Random mean R | Mean excess R [95% CI] | One-sided p (info) | Percentile vs random | MDE (trades / clusters) | Label |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **TEST** | 24 | 20 | 29% [13, 51] | +0.05 [-0.62, +0.84] | +0.01 | +0.04 [-0.63, +0.87] | 0.43 | 58 | 0.93 / 1.02 | **inconclusive on sample size** |
| *Secondary: TRAIN + TEST pooled (information only, not independent: TRAIN chose the spec)* | 54 | 46 | 31% [20, 46] | +0.06 [-0.40, +0.59] | +0.03 | +0.03 [-0.42, +0.56] | 0.43 | n/a | 0.63 / 0.68 | none |

- TEST: 7 targets, 17 stops; average win +2.73R, average loss -1.06R, profit factor 1.06, max
  drawdown -7.1R, longest losing streak 7, SD of R 1.90.
- By symbol (descriptive): QQQ 5 trades +1.46R, SPY 6 +0.71R, IWM 5 -0.45R, DIA 8 -1.02R (all
  eight DIA trades were stopped out).
- By year (descriptive): 2020 (December) 2 trades, 2021 5, 2022 none, 2023 1, 2024 7, 2025 5,
  2026 4. Excess was positive in 3 of the 6 years with trades.
- Reading: the result is in line with TRAIN (+0.07R, excess +0.03R). The setup is about as good
  as matched random entries in both periods, which are themselves near zero. The smallest effect
  TEST could have detected is about 1R per trade, so a real but small edge cannot be ruled out,
  but nothing here suggests one. **No edge was demonstrated, on TRAIN or on TEST.**

Files: `results/lab2_test.json`, `results/lab2_trades_test.csv`, `results/lab2_causality_test.json`,
`results/lab2_data_report_test.json`, `results/test_ledger.json`, `scripts/run_test.py`.
