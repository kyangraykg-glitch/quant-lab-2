# Strategy v1 results (developmental)

SPY and QQQ shares, development data only, with the replay-reserved sessions excluded. The legacy holdout and the sealed files were not touched. Every period here was examined by earlier labs, so all results are developmental. Rules: `strategy/rules_v1.yaml`; frozen selection: `strategy/frozen_v1.json`; numbers: `results/strategy_v1.json`; ledger: `results/strategy_ledger.json`.

## Headline
The frozen strategy is the **breakout-and-retest (setup C), long only, swing mode (up to 3 sessions) with the EMA exit**.

- **Positive but not significant:** on 2022–2024 it made +0.16R per trade at base cost and +0.13R at 2× cost, but the bootstrap interval includes 0.
- **Win rate of 39%,** with an average target of 2.3R. The 65–75% target is not reached.
- **Not recommended for forward validation** under the rule fixed in advance.

## Lab 1–6 components (none is an edge)

| Component | Labs | Result | Status |
|---|---|---|---|
| Key-area sweeps (failed break of a key level) | 1 | +0.111 ATR vs baseline in all 5 years; lost after costs | least bad |
| Break of the last lower high, long | 3, 3b, 4 | +0.13R per trade, +0.02 to +0.10R over random; mostly drift | least bad |
| 5-session trend context | 5 | +0.16R, inconclusive | least bad |
| EMA as a classifier (5-session outcomes) | 5 | AUC +0.049, estimate only | least bad |
| 1h break with a 15m trigger | 1 | +0.061R gross, −0.028R net | failed after costs |
| Swing and reference level touches | 1, 5 | negligible or negative vs controls | failed |
| Trend-line bounce | 3, 3b, 4 | −0.15 to 0 over random | failed |
| Shorts | 3, 3b | −0.23 to −0.37R | failed |
| BOS / CHoCH confirmation | 1, 5 | BOS −0.49R (n 65); CHoCH n 12 | failed or insufficient |
| Parameter tuning | 1 | overfit | failed |
| Replay-fitted rules C1r / C2r | 5 | agreement 0.30 / 0.39, below the always-wait baseline (0.45) | failed |
| Lab 6 discovery features | 6 | ΔIC ≤ 0.009, intervals include 0 | failed |
| EMA transition followed by a 1h swing | 5 | supported, but timing only | not tradable |

## Configuration log (2016–2021, all three setups, A + acceptable grades)

| Config | Mode / management | Trades | Win rate | Net R (base) | Net R (2×) | By setup (n, net R) |
|---|---|---|---|---|---|---|
| K1 | intraday / base | 398 | 33% | −0.105 | −0.177 | A 61, −0.23; B 6; C 331, −0.09 |
| K2 | swing / base | 398 | 30% | −0.093 | −0.166 | A 61, −0.58; B 6; C 331, +0.005 |
| K3 | intraday / EMA exit | 404 | 32% | −0.107 | −0.179 | A 67, −0.24; B 6; C 331, −0.09 |
| K4 | swing / EMA exit | 404 | 30% | −0.079 | −0.150 | A 67, −0.54; B 6; C 331, +0.018 |
| K5 = K4, long only (the refinement) | swing / EMA exit | 212 | 34% | +0.074 | −0.012 | A 35, −0.53; B 2; C 175, +0.20 |

- **Refinement (one cycle):** the largest weakness in K1–K4 was the short side, −0.24R per trade on 192 K4 trades (longs +0.07R). This matches Labs 3 and 3b. K5 removes shorts and changes nothing else.
- **Family drops** (declared rule):
  - A is negative at base cost in every configuration: dropped.
  - B had 2 to 6 trades, so it is insufficiently tested, not shown to be ineffective. The 15m transition condition fires on only about 4% of touches.
  - C is kept.
- **Selection** (declared rule), scoring each configuration on C alone at 2× cost: K2 −0.070, K4 −0.057, K5 +0.114. K5 was chosen. A-only was not chosen, because its 2× expectancy (+0.103, n 114) was below A + acceptable (+0.114).
- **Rules frozen and hashed before the evaluation** (commit c228c1b).

## Frozen strategy: design vs evaluation

| | 2016–2021 (design, selection-biased) | 2022–2024 (single evaluation) |
|---|---|---|
| Trades (per month) | 175 (2.5) | 105 (2.9) |
| Win rate [95% CI] | 36.6% [29.6, 43.7] | 39.0% [29.0, 50.2] |
| Net expectancy, base [95% CI] | +0.204R [−0.065, 0.536] | +0.165R [−0.191, 0.524] |
| Net $ per share, base | +$0.039 | +$0.127 |
| Net expectancy at 2× [95% CI] | +0.114R | +0.132R [−0.224, 0.492] |
| Profit factor (base) | 1.29 | 1.24 |
| Average win / loss | +2.48R / −1.11R | +2.15R / −1.11R |
| Average target | 2.36R | 2.31R |
| Max drawdown | 19.3R | 8.3R |
| Longest losing streak | 6 | 7 |
| Cost: 0.5× / 1× / 2× / 3× | +0.25 / +0.20 / +0.11 / +0.02R | +0.18 / +0.16 / +0.13 / +0.10R |

**Splits for 2022–2024** (net R at base cost):

| Split | Trades | Net R (base) | Win rate |
|---|---|---|---|
| Grade A | 61 | +0.17 | 44% |
| Grade acceptable | 44 | +0.15 | 32% |
| SPY | 56 | +0.22 | |
| QQQ | 49 | +0.10 | |
| 2022 | 30 | −0.11 | |
| 2023 | 39 | +0.35 | |
| 2024 | 36 | +0.20 | |
| Condition: trend | 53 | +0.52 | |
| Condition: range | 16 | −0.08 | |
| Condition: transition | 36 | −0.25 | |

In 2016–2021, range was best (+0.47R) and transition +0.13R. The condition effect reverses between periods, so it is not evidence.

**Exits, 2022–2024:** 61 stops, 40 targets, 3 gap stops, 1 EMA exit.

**Random long entries, same month, same risk, target and exits** (`results/strategy_v1_random.json`), 2× cost:

| Period | Random mean | Strategy | Strategy percentile |
|---|---|---|---|
| 2016–2021 | −0.11R | +0.11R | 96th (after selection) |
| 2022–2024 | +0.02R | +0.13R | 76th |

In the evaluation the strategy is not distinguishable from random long entries.

## EMA role (5/9/20)
- **Direction:** the 1h alignment was a mandatory condition in A, a grade-A condition in C, and part of the market-condition label.
- **Correction and momentum realignment:** setup A's core (15m alignment lost, EMA20 touched, alignment restored). It was negative in every configuration.
- **Reversal confirmation:** used in setup B's grade A. Too few trades to judge.
- **Trade management:** the EMA exit changed expectancy by −0.002 to +0.014R. It fired on 32 of 404 trades, and on 1 of 105 trades in the frozen evaluation, because stops and targets come first.

No EMA role improved results enough to matter.

## Targets and recommendation
- **Win rate:** 39% at an average reward to risk of 2.3, so 65–75% is not reached. Reaching it would need targets well under 1R, which the rules forbid. With no measurable edge, that would only trade payoff for win rate.
- **Profit factor:** 1.24 in the evaluation, below the 1.3 preferred.
- **Recommendation rule** (fixed in advance): 2022–2024 at 2× cost.
  - Expectancy +0.132R: pass.
  - Positive in 2 of 3 years: pass.
  - Positive on both instruments: pass.
  - Bootstrap lower bound −0.224: **fail**.
  - **Verdict: not recommended for independent forward validation.**
- **Why it fails:** with 105 trades and a 39% win rate on 2.3R targets, the uncertainty is about ±0.36R. The evaluation is also only at the 76th percentile of matched random long entries.

The playbook is in `docs/strategy_playbook.md`. The 13 annotated charts and the sealed answer keys were not used: they stay sealed.
