# Lab 4 findings (TRAIN only)

Date: 2026-12-07. Setups B and C, rules v1.2, 15m trigger (Lab 3) and 5m trigger (Lab 3b v1.1),
exit A, unchanged and hash-checked. Lab 4 rules v1.1, plan revision 2. **TRAIN 2016-01-04 to
2024-12-31. The holdout 2025-01-01 to 2026-12-04 was not requested and stays locked.** Primary
line: TSLA, GLD, PLTR, AAPL, NVDA, long, never examined by any lab before. Cost 1 cent per real
share per side. Running test count: **480** (474 + 6), plus Lab 2's one run on 2020-12-05 to
2026-12-04 (Setup A only).

## Verdict
- **No edge was demonstrated.** All six primary tests have a Holm-adjusted p-value of 1.00, and
  every interval on mean excess over matched random entries spans zero.
- **Exploratory leads (prove nothing):** C long, 15m trigger (229 trades, +0.13R per trade,
  **+0.02R** over random) and C long, 5m trigger (311 trades, +0.14R, **+0.05R** over random).
  **Neither is cost-fragile**: at 2 cents per side they make +0.11R and +0.12R, still +0.01R and
  +0.05R over random.
- **No edge found on TRAIN:** B long with both triggers (excess -0.15R and -0.11R), and B+C long
  with both triggers (excess -0.03R and -0.00R).
- **Inconclusive on sample size:** none; the smallest primary configuration had 117 trades.
- **What the new symbols say:** C long's excess over random stays positive on symbols the rules
  never saw, as in Labs 3 and 3b on the ETFs, but it is small, it is about a tenth of what the test
  can detect (0.26 to 0.40R), and most of it comes from GLD. Most of C long's +0.13R per trade is
  market drift: random long entries with the same stops and targets made +0.09 to +0.12R.
- **Closure rule (plan section 6):** two primary configurations are exploratory leads, so by the
  letter of the rule the lab does not close as "no edge found on TRAIN". Nothing is demonstrated.
  No rule, test or symbol was changed after the results.

## Checks before the results
- Rules hashes (Lab 3 v1.2, Lab 3b v1.1, Lab 4 v1.1 and the plan) checked by code before the run.
- Stage 2 checks: old-four regression against Labs 3 and 3b PASS, causality PASS 1,125 of 1,125,
  random-walk detector check PASS (`docs/lab4_counts.md`).
- Stage 3 code committed before the real run (`dbf93f2`). With the split factor at 1, the Lab 4
  benchmark reproduces Lab 2's and Lab 3b's random draws draw for draw.
- **Random-walk excess check: PASS**: zero inside the 95% interval for all 12 configurations on
  synthetic data matched to the five new symbols (`results/lab4_random_walk_excess.json`).
- Every trade count lies between stage 2's one-trade floor and its tradable count. 50 unit tests pass.

## The six primary tests (new five, long, exit A, 1 cent per real share)
Intervals: exact for win rate; week-block bootstrap (all five symbols together), 10,000
resamples, for R. File: `results/lab4_train_summary.csv`, full detail in `results/lab4_train.json`.

| # | Config | Label | Trades (clusters) | Win rate | Mean net R [95% CI] | Random mean R | Excess R [95% CI] | p (Holm over 6) | Pctile vs random |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | B long, 15m | no edge found | 117 (102) | 36% | -0.06 [-0.46, +0.35] | +0.08 | -0.15 [-0.53, +0.27] | 0.76 (1.00) | 24 |
| 2 | B long, 5m | no edge found | 162 (134) | 35% | -0.02 [-0.40, +0.36] | +0.09 | -0.11 [-0.48, +0.28] | 0.71 (1.00) | 33 |
| 3 | **C long, 15m** | **exploratory lead** | 229 (179) | 45% | +0.13 [-0.07, +0.35] | +0.12 | +0.02 [-0.19, +0.23] | 0.44 (1.00) | 58 |
| 4 | **C long, 5m** | **exploratory lead** | 311 (230) | 47% | +0.14 [-0.04, +0.32] | +0.09 | +0.05 [-0.13, +0.22] | 0.29 (1.00) | 70 |
| 5 | B+C long, 15m | no edge found | 333 (216) | 42% | +0.07 [-0.14, +0.28] | +0.10 | -0.03 [-0.24, +0.17] | 0.62 (1.00) | 38 |
| 6 | B+C long, 5m | no edge found | 455 (265) | 43% | +0.09 [-0.10, +0.28] | +0.09 | -0.00 [-0.19, +0.19] | 0.51 (1.00) | 52 |

## Costs: 2 cents per real share per side (sensitivity)
| Config | Mean net R at 2c | Excess at 2c [95% CI] | Break-even cost per side | Median cost, share of 1R (1c) | Cost-fragile |
| --- | --- | --- | --- | --- | --- |
| B long, 15m | -0.11 | -0.15 [-0.53, +0.27] | below 0 (gross loss) | 2.2% | n/a (no lead) |
| B long, 5m | -0.07 | -0.11 [-0.48, +0.27] | 0.6c | 2.4% | n/a |
| C long, 15m | +0.11 | +0.01 [-0.19, +0.23] | 7.6c | 1.0% | **no** |
| C long, 5m | +0.12 | +0.05 [-0.13, +0.22] | 7.9c | 1.1% | **no** |
| B+C long, 15m | +0.04 | -0.04 [-0.24, +0.17] | 3.4c | 1.3% | n/a |
| B+C long, 5m | +0.06 | -0.00 [-0.19, +0.18] | 4.0c | 1.3% | n/a |

Charged per real share, costs are small on these symbols: a second cent costs 0.02 to 0.05R per
trade and hits the random entries the same way, so the excess barely moves.

## Power
SD of net R on the primary line: 1.6 to 2.5R, more than the 1.3 to 1.8R assumed. Smallest
detectable effect at the real counts (80% power, clusters, Holm's loose and strict steps): C long
0.26 to 0.40R, B+C long 0.32 to 0.43R, B long 0.53 to 0.72R. The C leads' excess (+0.02 and
+0.05R) is about a tenth of that. A real effect of that size could not be found on TRAIN.

## Descriptive (no tests, chooses nothing)
**Per symbol, C long (excess over random), 15m / 5m:** GLD +0.21 / +0.15, TSLA +0.10 / -0.05,
NVDA -0.10 / +0.09, AAPL -0.04 / +0.12, PLTR -0.41 / -0.17. **Leave one symbol out:** without
GLD the excess falls to -0.06R (15m) and +0.01R (5m); dropping any other symbol leaves it between
-0.01 and +0.08R. The lead rests mostly on GLD.

**ETF against single stocks (new five), excess:** C long, GLD +0.21 / +0.15 against stocks -0.06 /
+0.01. B long the other way: GLD -0.61 / -0.47 against stocks -0.02 / -0.00. B+C: about the same
(-0.03 to +0.02).

**By year, C long 5m, mean net R:** +0.13, +0.60, +0.22, -0.01, +0.52, -0.11, -0.23, +0.36, +0.08
(2016 to 2024), positive in 6 of 9; excess positive in 5 of 9. C long 15m: positive in 4 of 9, excess
in 3 of 9. Every primary configuration lost in 2021 and 2022.

**Secondary lines (descriptive), excess over random, C long 15m / 5m:** old four +0.06 / -0.00
(2016 to 2024; Lab 3 and 3b had +0.10 / +0.04 on 2016 to 2020 alone); nine symbols +0.03 / +0.02.
B+C long, nine symbols: -0.05 / -0.02. B long, nine symbols: -0.24 / -0.13.

**4h trend (tag):** C long aligned +0.19 / +0.23R excess (72 / 99 trades) against not aligned
-0.06 / -0.04R. B long the opposite: aligned -0.62 / -0.60 against +0.15 / +0.13. In Lab 3 it was the
other way round (B helped by alignment, C not). The pattern flips between setups and labs.

**Entry timing against the 15m trigger (5m trades, hindsight tag):** B+C long 5m, entries the 15m
rule would never have taken lost -0.67R (84 trades, excess -0.77R), earlier entries +0.25R (315).
Same as Lab 3b. The tag needs hindsight and cannot be a filter.

**Earnings-gap proxy:** one primary trade in total held through a flagged gap (C long 5m, -1.70R).
The proxy as frozen catches too few gaps to say anything (`docs/lab4_counts.md`).

**Gap flag** (triggered through an overnight gap), B+C long 15m: 35 trades +0.40R against +0.03R
for the rest. Small sample; descriptive only.

**C long, exit A, shape:** 15m: 69 targets, 109 stops, 51 time stops; average win +1.57R, average
loss -1.06R, profit factor 1.23, max drawdown -17.9R; without the two largest winners +0.07R.
5m: 103 / 148 / 60; +1.56R / -1.13R; profit factor 1.24; drawdown -19.3R; without the two largest
+0.09R.

**Shorts (descriptive):** C short lost -0.27R (15m) and -0.18R (5m) per trade, intervals below zero;
B+C short -0.26R and -0.12R. B short -0.10R and +0.04R on about 100 trades with wide intervals.

**Buy-and-hold over TRAIN (adjusted):** NVDA +16,947%, TSLA +2,524%, AAPL +977%, PLTR +656%
(from 2020-09-30), GLD +135%; SPY +238%. The best primary configuration, C long 5m, made about
+44% over nine years at 1% risk per trade without compounding (+44R in total).

## Process notes
- Stage 3 ran once on real TRAIN data; no detector, rule, symbol or test was changed after it.
- Stage 2 under plan revision 1 (2016 to 2020 window) was stopped when revision 2 arrived; its
  outputs were discarded uncommitted (`results/lab4_plan.md` section 14).

## What the plan says happens next
- **Holdout proposal rule (plan section 8)**: among leads that are not cost-fragile, the most
  clusters, ties to the 15m trigger: **C long, 5m trigger, exit A, 1 cent, new five** (230
  clusters) would be the proposal. It is the owner's decision. The holdout may also be declined.
  It has not been touched.
- Any holdout result would carry the disclosures in plan section 2: Lab 2 used 2020-12-05 to
  2026-12-04 once, for Setup A only; no B or C detector had loaded data after 2020-12-04 before
  revision 2; the owner's April and May 2026 trades inspired B and C and fall inside the holdout.
- Holdout power: about 485 sessions, roughly 60 to 70 C long trades at the TRAIN rate, so it could
  detect only an effect of about 0.5 to 0.7R per trade, more than ten times the TRAIN excess.
- Ideas from the descriptive splits (GLD and ETFs for C, the 4h tag for C, a wider earnings-gap
  proxy) are logged only. Any of them needs a new, separately counted plan.
