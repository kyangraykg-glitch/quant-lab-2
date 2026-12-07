# Lab 3 findings (TRAIN only)

Date: 2026-12-07. Setups B (trend-line bounce) and C (break of the last lower high), rules v1.2
(`docs/rules_lab3.md`, hash-checked), plan revision 3. SPY, QQQ, IWM, DIA, regular-session
1-minute bars, 2016-01-04 to 2020-12-04. Cost 1 cent per share per side. **TEST not run; it stays
locked.** Running test count: 468 (456 + 12), plus Lab 2's one TEST run.

## Verdict
- **No edge was demonstrated.** Every interval on mean excess over matched random entries spans
  zero, and every Holm-adjusted p-value is 1.00.
- **Exploratory leads (prove nothing):** C long, exit A and exit B (91 trades, +0.14R per trade,
  +0.08 to +0.10R over random); B+C long, exit A (137 trades, +0.08R, +0.02R over random).
- **No edge found on TRAIN:** every B configuration (49 to 50 trades), every short configuration,
  and B+C long with exit B (excess -0.02R).
- **Shorts were bad:** C short and B+C short lost 0.35 to 0.37R per trade, and the interval on
  mean net R lies below zero. Shorts had a falling market in only a few of these years.
- **Inconclusive on sample size:** none; every configuration had 49 or more trades.

## Checks before the results
- Rules v1.2 re-hashed and committed before any performance number; stage 3 had been started
  once under v1.1 and stopped before it wrote any result.
- Causality on real TRAIN data: PASS, 400 of 400. Random-walk check, excess part: PASS (zero
  inside the 95% interval for all 12 configurations on synthetic data). Unit tests: 36 pass.

## Results (all four symbols pooled per direction)
Intervals: exact for win rate; week-block bootstrap, 10,000 resamples, for R. Holm over 12 is
information only. File: `results/lab3_train_summary.csv`, full detail in `results/lab3_train.json`.

| Config | Label | Trades (clusters) | Win rate [95% CI] | Mean net R [95% CI] | Random mean R | Excess R [95% CI] | p (Holm) | Pctile vs random |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B long, A | no edge found | 50 (44) | 40% [26, 55] | -0.01 [-0.44, +0.42] | +0.10 | -0.11 [-0.53, +0.31] | 0.69 (1.00) | 34 |
| B long, B | no edge found | 50 (44) | 40% [26, 55] | -0.09 [-0.56, +0.44] | +0.11 | -0.20 [-0.67, +0.33] | 0.78 (1.00) | 24 |
| B short, A | no edge found | 49 (35) | 35% [22, 50] | -0.23 [-0.78, +0.36] | -0.16 | -0.06 [-0.61, +0.51] | 0.57 (1.00) | 45 |
| B short, B | no edge found | 49 (35) | 35% [22, 50] | -0.21 [-0.80, +0.39] | -0.14 | -0.07 [-0.65, +0.53] | 0.57 (1.00) | 47 |
| **C long, A** | **exploratory lead** | 91 (66) | 44% [34, 55] | +0.14 [-0.14, +0.43] | +0.04 | +0.10 [-0.18, +0.39] | 0.25 (1.00) | 74 |
| **C long, B** | **exploratory lead** | 91 (66) | 44% [34, 55] | +0.14 [-0.14, +0.44] | +0.06 | +0.08 [-0.20, +0.37] | 0.29 (1.00) | 71 |
| C short, A | no edge found | 93 (64) | 29% [20, 39] | -0.36 [-0.64, -0.08] | -0.13 | -0.23 [-0.51, +0.05] | 0.94 (1.00) | 8 |
| C short, B | no edge found | 93 (64) | 29% [20, 39] | -0.37 [-0.66, -0.09] | -0.14 | -0.23 [-0.52, +0.05] | 0.95 (1.00) | 9 |
| **B+C long, A** | **exploratory lead** | 137 (92) | 43% [35, 52] | +0.08 [-0.19, +0.36] | +0.06 | +0.02 [-0.24, +0.30] | 0.45 (1.00) | 56 |
| B+C long, B | no edge found | 137 (92) | 43% [35, 52] | +0.06 [-0.22, +0.37] | +0.08 | -0.02 [-0.30, +0.29] | 0.53 (1.00) | 46 |
| B+C short, A | no edge found | 130 (78) | 30% [22, 39] | -0.35 [-0.64, -0.05] | -0.14 | -0.20 [-0.49, +0.08] | 0.92 (1.00) | 11 |
| B+C short, B | no edge found | 130 (78) | 30% [22, 39] | -0.36 [-0.66, -0.05] | -0.15 | -0.22 [-0.51, +0.09] | 0.92 (1.00) | 10 |

Smallest detectable effect (80% power, clusters): 0.42 to 0.89R per trade, loose to strict
Holm step. SD of net R: 1.3 to 1.8R.

## Descriptive (no tests, chooses nothing)
- **C long, exit A**, the best lead: 26 targets, 43 stops, 22 time stops; average win +1.56R,
  average loss -0.97R. Without its two largest winners the mean falls from +0.14R to +0.05R.
  By year: +0.62, -0.21, -0.22, +0.23, +0.29R (2016 to 2020), positive in 3 of 5. By symbol:
  QQQ +0.44, IWM +0.25, SPY -0.06, DIA -0.03R. Against the 4h trend (53 trades) +0.15R, with
  it (38) +0.12R.
- **B+C long, exit A** by 4h tag: with the 4h trend +0.23R (58 trades), against it -0.03R (79).
  A pattern to note, not a finding, and not a reason to re-add the 4h filter now.
- **Exits A and B** gave almost the same results on every configuration
  (`results/lab3_exits_side_by_side.csv`).
- **Buy-and-hold over TRAIN** (SPY +100%, QQQ +191%, IWM +81%, DIA +97%) beat every
  configuration. The best, C long, made +12.7% at 1% risk per trade without compounding.

## Notes
- The rules still fire less often than the owner trades: A+B+C give about 1.2 trades a week across
  four symbols under v1.2, against the owner's 2 to 3 (`docs/lab3_counts.md`, v1.2 rerun in
  `results/lab3_rate_vs_owner.csv`).
- Leads only make a configuration eligible to be proposed for a TEST run. TEST was already seen
  once (Lab 2, Setup A), and Setups B and C were partly inspired by the owner's trades inside
  TEST, so a TEST result here would be weaker evidence (plan section 2).
