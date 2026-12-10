# MPO frozen initial strategy test: results

2026-12-10. Development only: SPY, QQQ, IWM 2016–2021. One entry hypothesis, with three exit policies fixed in advance.

| Item | Reference |
|---|---|
| Pre-registration | 654fa52 |
| Feasibility | a07ff87 |
| Run outputs | `evidence/run/` |
| freeze.json sha256 | in `results.json` |

Sealed validation, SPY/QQQ 2022–2024 and the 2025–2026 holdout were not touched. No sweeps, variants or revisions were made.

## Verdict: NOT PROMOTED. All three policies fail.

Every policy has negative stressed expectancy, about −0.16 to −0.20R per trade. The whole confidence interval is below zero, including the multiplicity-adjusted one. Expectancy is negative **before costs** as well: gross −0.10 to −0.14R. No year is positive under any policy. Only policy C beats its matched random benchmark, and that comparison is between two negative expectancies. Under the frozen selection rule, no policy is selected.

## Geometry screen (reproduced before the strategy)

The screen from `interactions.csv` reproduces exactly: 1,244 interactions (SPY 476, QQQ 422, IWM 346; long 685, short 559).

| Measure | Value |
|---|---|
| Median reward | 2.51R |
| Median risk | $0.61 |
| Median risk distance | 0.85 ATR |
| Median stressed cost | 6.6% of risk |
| Same-session excursion reaching 1R | 64.4% |
| Same-session excursion reaching the opposing area | 27.5% |

The implementation's geometry pass is the identical id set. The established decision window removes 114, leaving **1,130 qualified** setups.

## Entry: planned vs realized

| | Value |
|---|---|
| Qualified setups | 1,130 |
| Filled | **736** |
| Cancelled above the cap (1R-room / 0.25ρ cap) | 215 |
| Cancelled below the cost floor (realized risk ≤ $0.40) | 179 |
| Planned risk, median | $0.68 (0.94 ATR); ρ $0.70 |
| Planned room to T, median | 2.40R |
| Realized risk, median | $0.66 |
| Realized reward:risk, median (min) | 2.57 (1.001: the cap held) |
| Price sacrifice vs the close, mean | −$0.022 (−0.015R; −0.043R vs the anchor, i.e. fills were slightly better than planned) |
| Realized stressed cost, median | 6.0% of risk |

35% of qualified setups did not fill. The floor cancels entries whose arrival open came in favourably, because that shrinks risk below $0.40. This is a consequence of the frozen rule, and the effect of removing it was not tested. Gross expectancy is −0.14R (policy A), so the cancellations cannot explain the result.

## Results: setup book (every filled setup, identical fills across policies)

| | A: full structural | B: 50% +1R / runner | C: pressure exit |
|---|---|---|---|
| Trades | 736 | 736 | 736 |
| Net win rate (95% CI) | 32.3% [29.0, 35.7] | 38.2% [34.8, 41.6] | 33.3% [30.0, 37.1] |
| Avg net win / loss | +1.41 / −0.97R | +1.01 / −0.89R | +1.08 / −0.80R |
| Observed break-even win rate (policy) | 40.7% | 46.9% | 42.4% |
| Geometric break-even per trade, full T (mean) | 30.1% | n/a (multi-leg) | 30.1% (if held to T) |
| Expectancy: gross / base / stressed | −0.142 / −0.170 / **−0.198R** | −0.109 / −0.137 / **−0.165R** | −0.113 / −0.140 / **−0.168R** |
| Cost (base / stressed), R total | 20.6 / 41.2 | 20.6 / 41.2 | 20.6 / 41.2 |
| Profit factor | 0.70 | 0.70 | 0.68 |
| Net R | −145.8 | −121.6 | −124.0 |
| Week-block CI 95% | [−0.283, −0.104] | [−0.235, −0.093] | [−0.240, −0.093] |
| Adjusted CI (98.33%) | [−0.302, −0.080] | [−0.248, −0.076] | [−0.254, −0.076] |
| Realized / marked DD | 146.7 / 147.5R | 121.9 / 122.7R | 124.1 / 124.6R |
| Longest losing streak | 11 | 10 | 11 |
| Underwater | entire period, never recovered (2,137 days) | same | same (2,177 days) |
| Median holding | 44 min | 44.5 min | 39 min |
| Median session MFE / MAE from fill | 1.29R / 1.34R | same | same |

The geometric break-even (about 30%) is the rate needed if every trade ends at either T or the stop. The realized win rates are 32–38%, but 24% of policy A trades end at the session close rather than at T or the stop. Losses at the stop (60% of trades) outweigh the 15% that reach T.

**Target and stop sequencing:**
- **A:** stop 445, stop gap 2, horizon 176, target 113. Gross R by exit: stop −0.98, horizon +0.63, target +1.97.
- **B:**
  - stop on both legs: 373;
  - +1R then the runner at its target: 109 (plus 3 where +1R gapped through);
  - +1R then the runner at the horizon: 111 (plus 1 gapped);
  - +1R then the runner stopped: 72;
  - horizon on both legs: 65;
  - stop gap: 2.

  The +1R leg filled on 296 of 736 (40%).
- **C:** pressure exit 315, stop 284, target 82, horizon 54, stop gap 1.

## Matched-entry management differences (setup book, same fills, paired, week-block)

| Difference | Mean | 95% CI | Adjusted CI | Better / worse share |
|---|---|---|---|---|
| B − A | +0.033R | [−0.002, +0.065] | [−0.011, +0.072] | 19% / 21% |
| C − A | +0.030R | [−0.032, +0.080] | [−0.045, +0.091] | 28% / 15% |
| C − B | −0.003R | | [−0.057, +0.047] | |

Neither management change is distinguishable from A after the three-policy adjustment. On the 315 pressure exits, C realized −0.029R against −0.098R for A on the same trades. So the pressure exit cut losses, but it cannot rescue a negative entry.

## Matched random-entry benchmark (setup book, per policy)

**Pool:** for each setup, other readiness-passing 15m closes of the same symbol, side and session within ±60 minutes (median 5 candidates). Each uses the setup's own risk distance, target, +1R, runner, cap and floor offsets, with identical execution and policy. 729 setups were compared; 7 had no filled candidate. There were 2,000 replications.

| Policy | MPO | Random mean | Random p95 / p98.33 | p (one-sided) | Pass (adjusted) |
|---|---|---|---|---|---|
| A | −0.198R | −0.209R | −0.156 / −0.143 | 0.34 | no |
| B | −0.166R | −0.183R | −0.140 / −0.129 | 0.26 | no |
| C | −0.170R | −0.229R | −0.186 / −0.174 | 0.011 | yes (both negative) |

Under A and B, entering at the area interaction is **no better than entering at a random nearby bar** with the same geometry.

**Comparability limits:**
- random entries are not at an area, which is the point of the test;
- their time to the close differs by up to ±60 minutes;
- the pools are small (median 5).

The +0.127R timing advantage of Strategy A's T3 entry does **not** transfer to this early entry.

## Portfolio (capacity-aware, per policy)

| | A | B | C |
|---|---|---|---|
| Trades (capacity-blocked) | 702 (50) | 702 (50) | 718 (30) |
| Win rate | 32.6% | 38.6% | 33.4% |
| Stressed expectancy | −0.194R | −0.158R | −0.166R |
| PF | 0.70 | 0.71 | 0.69 |
| Adjusted CI | [−0.300, −0.079] | [−0.242, −0.071] | [−0.253, −0.072] |
| Realized / marked DD | 138.2 / 139.0R | 112.7 / 113.5R | 119.5 / 120.0R |
| Positive years | 0 of 6 | 0 of 6 | 0 of 6 |

## Gates (each policy; α = 0.05/3)

| Gate | A | B | C |
|---|---|---|---|
| Portfolio ≥ 150 trades, ≥ 30 per symbol | pass | pass | pass |
| Portfolio expectancy > 0, pooled and on 2 of 3 symbols | fail | fail | fail |
| Setup book > 0 | fail | fail | fail |
| Adjusted lower CI > 0 (portfolio, setup) | fail | fail | fail |
| Beats matched random (adjusted) | fail | fail | pass |
| DD ≤ 15R realized, ≤ 18R marked | fail | fail | fail |
| ≥ 4 of 6 positive years | fail | fail | fail |

Selected policy: **none**.

Aspirational targets (65–75% win rate, +0.30R, PF 1.75–2.00): every policy is far below them (win rate 33–39%, −0.16 to −0.20R, PF about 0.70).

## Breakdowns (stressed expectancy per trade)

**Setup book by symbol:**

| Symbol | A | B | C |
|---|---|---|---|
| SPY (273) | −0.176 | −0.161 | −0.172 |
| QQQ (243) | −0.175 | −0.144 | −0.103 |
| IWM (220) | −0.252 | −0.194 | −0.237 |

**Setup book by year:**

| Year | n | A | B | C |
|---|---|---|---|---|
| 2016 | 47 | −0.115 | −0.063 | −0.120 |
| 2017 | 17 | −0.174 | −0.160 | −0.364 |
| 2018 | 126 | −0.195 | −0.196 | −0.177 |
| 2019 | 97 | −0.214 | −0.189 | −0.097 |
| 2020 | 213 | −0.153 | −0.154 | −0.153 |
| 2021 | 236 | −0.252 | −0.170 | −0.203 |

**By side (setup book, A):** long −0.233 (n = 417), short −0.153 (n = 319).

- **Portfolio A by symbol and side:**
  - SPY: long −0.230, short −0.155;
  - QQQ: long −0.245, short −0.015;
  - IWM: long −0.217, short −0.266.
- **Shorts** were modelled as executable (intraday, liquid ETFs). Locate failures and short-sale-restriction days were not modelled. Shorts are negative under every policy, so treating them as diagnostic only changes nothing.

## Pressure and context (descriptive only; setup book, policy A; not filters, not to be used post hoc)

No grouping is positive.

| Grouping | Stressed expectancy |
|---|---|
| Close location: low / mid / high tercile | −0.080 / −0.278 / −0.237 |
| Approach speed: low / mid / high | −0.239 / −0.148 / −0.207 |
| Router: range / transition / trend | −0.152 / −0.170 / −0.244 |
| 1H: with side / not | −0.116 / −0.240 |
| 4H: with side / not | −0.249 / −0.174 |
| 15m EMA: with / mixed / against | −0.253 / −0.143 / −0.183 |
| 5m EMA: with / mixed / against | −0.307 / −0.002 (n = 107) / −0.202 |

## Checks

- Feasibility:
  - screen and id identity exact;
  - prefix invariance on 1,503 interactions;
  - time-masked charts inspected.
- Run-time assertions, all passed:
  - fill ≤ cap and > floor;
  - realized room ≥ 1R;
  - realized cost < 10%;
  - stop = extreme − 0.05 ATR;
  - ρ identity;
  - R = ½R1 + ½R2;
  - same-session exits;
  - target exits at the target;
  - portfolio capacity respected.

## Practical trading rules

**Do not trade MPO in this form.** The frozen rules, as tested, are:

1. Detect the significant-area interaction.
2. On the 15m close beyond the near edge, plan a stop 0.05 ATR beyond the candle's extreme, with risk above $0.40 and at least 1R of room to the next opposing area.
3. Enter one minute later inside the cap and floor.
4. Exit by policy A, B or C, flat by the session close.

These rules lost about 0.17–0.20R per trade after stressed costs and 0.10–0.14R before costs. The entry location carried no information beyond a random nearby bar with the same geometry.

The evaluation is complete. Per the directive, no design cycle follows.
