# Lab 3b findings (TRAIN only)

Date: 2026-12-07. Setups B and C, rules v1.2 (`docs/rules_lab3.md`, hash-checked), with the Lab 3b
5m trigger and 5m runner, rules v1.1 (`docs/rules_lab3b.md`, hash-checked), plan revision 2.
SPY, QQQ, IWM, DIA, regular-session 1-minute bars, 2016-01-04 to 2020-12-04. **TEST not run; it
stays locked.** Running test count: **474** (468 + 6), plus Lab 2's one TEST run.

## Verdict
- **No edge was demonstrated.** Every interval on mean excess over matched random entries spans
  zero, and every Holm-adjusted p-value is 1.00.
- **Exploratory leads (prove nothing):** C long, exit A (126 trades, +0.13R per trade, +0.04R
  over random) and C long, 5m runner (126 trades, +0.15R, +0.04R over random). **Neither is
  cost-fragile**: at 2 cents per side they make +0.11R and +0.12R, still +0.04R over random.
- **No edge found on TRAIN:** B long with either exit, and B+C long with either exit (excess
  -0.00R and -0.03R; B+C long exit A was a lead in Lab 3 at +0.02R).
- **Inconclusive on sample size:** none; the smallest primary configuration had 61 trades.
- **Against Lab 3 (15m trigger), the 5m trigger made no material difference.** It adds about a
  third more trades, but the per-trade results are about the same, and C long's excess over
  random fell from +0.10R to +0.04R.
- **Shorts (descriptive):** C short and B+C short lost 0.23 to 0.34R per trade; for C short the
  interval on mean net R lies below zero.

## Checks before the results
- Rules v1.2 and Lab 3b v1.1 hash-checked before the run. No detector change after any result.
- Causality on real TRAIN data: PASS, 400 of 400 (stage 2). Random-walk excess check: **PASS**,
  zero inside the 95% interval for all 12 configurations on synthetic data
  (`results/lab3b_random_walk_excess.json`). Unit tests: 45 pass.
- Fixed before the real run, after an error in the synthetic check: the trade records had dropped
  the `line_touches` tag (bookkeeping in `lab3b/backtest.py`, not the detector).

## Results: the 6 primary tests (long), 1 cent per side
Intervals: exact for win rate; week-block bootstrap, 10,000 resamples, for R. Holm over the 6 is
information only. File: `results/lab3b_train_summary.csv`, full detail in `results/lab3b_train.json`.

| Config | Label | Trades (clusters) | Win rate [95% CI] | Mean net R [95% CI] | Random mean R | Excess R [95% CI] | p (Holm) | Pctile vs random |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B long, A | no edge found | 61 (47) | 38% [26, 51] | +0.02 [-0.36, +0.43] | +0.11 | -0.09 [-0.47, +0.31] | 0.68 (1.00) | 36 |
| B long, B5 | no edge found | 61 (47) | 38% [26, 51] | -0.08 [-0.43, +0.28] | +0.10 | -0.18 [-0.52, +0.17] | 0.85 (1.00) | 24 |
| **C long, A** | **exploratory lead** | 126 (92) | 47% [38, 56] | +0.13 [-0.10, +0.36] | +0.10 | +0.04 [-0.20, +0.26] | 0.37 (1.00) | 61 |
| **C long, B5** | **exploratory lead** | 126 (92) | 47% [38, 56] | +0.15 [-0.09, +0.39] | +0.11 | +0.04 [-0.20, +0.29] | 0.36 (1.00) | 62 |
| B+C long, A | no edge found | 184 (112) | 44% [37, 52] | +0.10 [-0.12, +0.32] | +0.10 | -0.00 [-0.22, +0.21] | 0.51 (1.00) | 50 |
| B+C long, B5 | no edge found | 184 (112) | 44% [37, 52] | +0.07 [-0.14, +0.29] | +0.10 | -0.03 [-0.24, +0.19] | 0.60 (1.00) | 42 |

## Costs: 2 cents per side (sensitivity)
| Config | Mean net R at 2c [95% CI] | Excess at 2c [95% CI] | Break-even cost per side | Cost-fragile |
| --- | --- | --- | --- | --- |
| B long, A | -0.02 [-0.41, +0.39] | -0.09 [-0.47, +0.31] | 1.5c | n/a (no lead) |
| B long, B5 | -0.13 [-0.48, +0.23] | -0.18 [-0.52, +0.17] | below 0 | n/a |
| C long, A | +0.11 [-0.12, +0.33] | +0.04 [-0.20, +0.26] | 5.9c | **no** |
| C long, B5 | +0.12 [-0.12, +0.36] | +0.04 [-0.20, +0.29] | 6.5c | **no** |
| B+C long, A | +0.06 [-0.15, +0.28] | -0.00 [-0.22, +0.21] | 3.9c | n/a |
| B+C long, B5 | +0.04 [-0.17, +0.26] | -0.03 [-0.24, +0.19] | 3.2c | n/a |

Costs hit the trades and the random entries alike, so the excess barely moves. A second cent
costs B about 0.05R per trade and C about 0.03R.

## Power
SD of net R 1.3 to 1.8R (long). Smallest detectable effect (80% power, clusters, Holm's strict and
loose steps): C long 0.34 to 0.47R, B+C long 0.35 to 0.46R, B long 0.51 to 0.74R. The C lead's
excess (+0.04R) is about a tenth of that.

## Descriptive (no tests, chooses nothing)
- **C long, exit A**: 41 targets, 60 stops, 25 time stops; average win +1.41R, average loss
  -0.99R, profit factor 1.25, max drawdown -14.1R. Without its two largest winners the mean falls
  from +0.13R to +0.08R. By year: +0.51, -0.22, -0.30, +0.43, +0.09R (2016 to 2020), positive in 3
  of 5; excess positive in 2 of 5. By symbol: QQQ +0.37, SPY +0.15, DIA +0.10, IWM -0.04R.
- **Exits A and B5** gave almost the same results (`results/lab3b_exits_side_by_side.csv`). The 5m
  runner helped C by +0.02R and hurt B by 0.10R.
- **4h split (tag only, same TRAIN data that suggested it):** B+C long exit A, aligned +0.22R (82
  trades) vs not aligned -0.00R (102). B long: +0.54R (25) vs -0.34R (36). **C long: aligned
  +0.08R (57) vs not aligned +0.17R (69), the opposite way.** The same pattern as Lab 3, on mostly
  the same setups, so it adds no independent support.
- **Entry timing against the 15m trigger (Q12 tag), B+C long exit A:** entries 5 to 25 minutes
  earlier than the 15m rule +0.28R (140 trades); the same bar -0.08R (18); setups the 15m rule
  would never have triggered -0.75R (26 trades, excess -0.85R). **This tag is computed with
  hindsight** (whether the 15m rule would trigger later is unknown at the 5m entry), so it cannot
  be used as a filter. It does say that the extra trades the 5m trigger adds were the bad ones.
- **Gap flag** (B+C long A): 22 trades, -0.03R; others +0.11R. Consolidation tag: no difference.
- **Files:** `results/lab3b_trades_train.csv` (every trade with tags, both
  exits, random means at 1 and 2 cents), `results/lab3b_vs_lab3.csv` (side by side with Lab 3).
- **Shorts:** B short -0.03R (A) and +0.03R (B5), excess +0.10 and +0.15R on 65 trades with
  intervals from about -0.4 to +0.7R; C short -0.34R [-0.59, -0.08]; B+C short -0.25R and -0.23R.
- **Buy-and-hold over TRAIN** (SPY +100%, QQQ +191%, IWM +81%, DIA +97%) beat every
  configuration. The best, C long B5, made +18.7% at 1% risk per trade without compounding, in the
  market under 3% of the time.

## What the plan says happens next
- Closure rule (plan section 6): two configurations are labelled leads, so the lab does not close
  as "no edge found on TRAIN" by the letter of the rule, but nothing is demonstrated.
- TEST proposal rule (plan section 8): among leads that are not cost-fragile, the most clusters,
  ties to exit A: **C long, exit A** (92 clusters) would be the proposal. It is the owner's
  decision; TEST may also be declined. Any TEST result carries the disclosures in plan section 8
  (TEST used once in Lab 2; Setups B and C inspired by the owner's April and May 2026 trades inside
  TEST), and TEST could detect only an effect several times the TRAIN lead.
