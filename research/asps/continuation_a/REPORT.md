# ASPS Strategy A (directional continuation): standalone result

2026-12-10. Development data only: SPY, QQQ, IWM 2016–2021. One frozen configuration.

| Item | Reference |
|---|---|
| Pre-registration | 711274b |
| Feasibility | d7b3a88 |
| Outputs | `evidence/standalone/` |
| freeze.json sha256 | `5eb35caa…675c4` |
| strategy_a.py sha256 | `0f260086…3499f` |

Validation, holdout and the 2022–2024 data were not touched.

## Verdict: FAIL. Stopped for review.

Eight of the nine gates pass. The lower bound of the 95% week-block expectancy CI is **−0.080R**, and the gate requires it to be above 0. Under the pre-registration, Strategy A may not initiate trades. No variant was run and no second strategy was started.

Also material, though not a gate: the **setup book is negative**. Every qualified, filled setup, without capacity, gives −0.020R per trade stressed (PF 0.96, 303 trades). The positive portfolio figure therefore depends on which overlapping setups the capacity and duplicate rules happened to admit. It is not a property of the setup.

## Gates (portfolio book, stressed net R)

| Gate | Value | Result |
|---|---|---|
| ≥ 150 trades | 251 | pass |
| ≥ 30 per symbol | IWM 93, QQQ 83, SPY 75 | pass |
| Positive stressed expectancy, pooled | +0.0574R | pass |
| Positive on ≥ 2 of 3 symbols | SPY +0.178, QQQ +0.049, IWM −0.032 | pass |
| Lower 95% week-block CI > 0 | [−0.080, +0.221] | **FAIL** |
| Beats matched random > p95 | +0.057 vs p95 +0.013 (random mean −0.070; p = 0.006) | pass |
| Realized DD ≤ 15R | 12.5R | pass |
| Marked DD ≤ 18R | 13.1R | pass |
| ≥ 4 of 6 years profitable | 4 (2016 and 2020 negative) | pass |

## Matched random entries

The comparison covers 251 trades, each with a pool of other readiness-passing bars from the same interaction (median pool size 25). Each random entry uses the trade's own stop distance, TP1/runner offsets, cap, execution and costs; there were 2,000 replications.

| Entry | Mean stressed expectancy | Mean win rate |
|---|---|---|
| Random | −0.070R | 49.1% |
| Strategy | +0.057R | 53.8% |

So **T3 timing beats other entry bars within the same interaction**. However, the absolute edge cannot be distinguished from zero, and the setup book is below zero.

## Summary statistics

| | Setup book (every setup) | Portfolio (decides) |
|---|---|---|
| Trades | 303 (112 same-bar duplicates flagged, 71 cancelled at the cap) | 251 (68 capacity-blocked, 63 cancelled) |
| Win rate (CI) | 50.8% [45.0, 56.4] | 53.8% [48.2, 59.2] |
| Avg win / avg loss (net) | +0.889 / −0.967R | +0.895 / −0.925R |
| Break-even win rate | 52.1% | 50.8% |
| Expectancy gross / base / stressed | +0.013 / −0.004 / −0.020R | +0.091 / +0.074 / +0.057R |
| Profit factor | 0.96 | 1.14 |
| Net R (stressed) | −6.2R (cost 10.0R) | +14.4R (cost 8.4R) |
| Week-block CI | [−0.162, +0.142] | [−0.080, +0.221] |
| Realized / marked DD | 17.4 / 18.8R (above the gate limits if applied) | 12.5 / 13.1R |

Planned geometry (portfolio medians):
- ρ is 2.79 ATR.
- TP1 is 0.56R.
- Runner is 1.35R; 15% of trades had no runner target.

## Partial vs runner, and management controls on the same fills

| | Setup | Portfolio |
|---|---|---|
| TP1 leg contribution (net) | −6.41R | +1.61R |
| Runner leg contribution (net) | +0.25R | +12.81R |
| All at TP1 (control) | −0.042R/trade | +0.013R/trade |
| 50/50, frozen | −0.020R/trade | +0.057R/trade |
| All runner (control) | +0.002R/trade | +0.102R/trade |

The TP1 partial lowers expectancy in both books. TP1 sits about 0.56R away against a full 1R stop, so the TP1 leg needs about a 64% hit rate. Portfolio TP1 leg exits: target 130, target gap 22, stop 61, stop gap 13, horizon 25.

## Per symbol (portfolio)

| Symbol | n | Net R | Exp | Win | Partial R | Runner R |
|---|---|---|---|---|---|---|
| IWM | 93 | −3.01 | −0.032 | 48.4% | −4.80 | +1.78 |
| QQQ | 83 | +4.10 | +0.049 | 53.0% | +4.05 | +0.05 |
| SPY | 75 | +13.33 | +0.178 | 61.3% | +2.36 | +10.97 |

Setup book: IWM −0.017, QQQ **−0.089**, SPY +0.053.

## Per year (portfolio; setup book in the last column)

| Year | n | Net R | Exp | Win | Setup exp |
|---|---|---|---|---|---|
| 2016 | 31 | −2.96 | −0.096 | 48.4% | −0.137 |
| 2017 | 22 | +0.91 | +0.041 | 54.5% | −0.120 |
| 2018 | 53 | +14.29 | +0.270 | 60.4% | +0.177 |
| 2019 | 52 | +4.08 | +0.078 | 57.7% | +0.047 |
| 2020 | 47 | −8.70 | −0.185 | 42.6% | −0.240 |
| 2021 | 46 | +6.79 | +0.148 | 56.5% | +0.043 |

Most of the net comes from 2018. 2020 alone (IWM −10.1R on 20 trades) accounts for the whole drawdown. The setup book is positive in only 3 of 6 years.

## By side (portfolio)

| Side | n | Exp | Win |
|---|---|---|---|
| Long | 110 | +0.049 | 54.5% |
| Short | 141 | +0.064 | 53.2% |

Setup book: long +0.003, short −0.037.

Symbol × year tables for both books are in `evidence/standalone/results.json`.

## Aspirational targets (not gates)

| Metric | Target | Result |
|---|---|---|
| Win rate | 65–75% | 53.8% |
| Expectancy | +0.30R | +0.057R |
| PF | 1.75–2.00 | 1.14 |

All three are far from target.

## Detector and implementation checks

- **Feasibility** (`evidence/feasibility/`):
  - interactions identical to the playbook review;
  - T3 identical wherever it fires;
  - all 1,124 evidence-only T3s follow an acceptance (the pre-registered search stops there);
  - prefix invariance holds on 1,503 interactions;
  - time-masked first-qualified charts per symbol for 2017 and 2020 were inspected and match the rules.
- **Run-time checks:**
  - every fill is ≤ cap;
  - the stop, ρ, cost, TP1-beyond-anchor and R = ½R1 + ½R2 identities hold;
  - exits fall within the entry session + 1;
  - target exits are at the target;
  - portfolio capacity is respected.

## What this means

- The review's best cell (with-trend T3, about 0.44 adverse-first) does turn into better-than-random **timing** within an interaction.
- After a 0.04/share stressed cost, a ~2.8 ATR structural stop and a near TP1, the setup-level expectancy is about zero.
- The prior is unchanged: continuation has now been non-positive at setup level in every test, this one included.
- Per the directive, there is no second strategy and no decision engine. Candidates B and C have no supporting committed evidence. The system objective is therefore not reachable from the current candidate set without new evidence. That is a decision for review.
