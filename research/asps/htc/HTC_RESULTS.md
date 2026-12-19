# HTC v1: feasibility, evaluation, critical review and recommendation

**Date:** 2026-12-19.

**Sequence:**

| Step | Commit |
|---|---|
| Owner-approved specification with three corrections, frozen | `1c88fd5` (`htc_freeze.sha256`; evaluation script included) |
| Feasibility | `87796b1` |
| Single evaluation (V30 only) | this commit |

**Data:** development 2016–2021 only. No validation, reclassified, large-cap, 2022+ or holdout data was accessed.

## 1. Feasibility (outcome-blind)
| Configuration | Executable setups | SPY + QQQ | Clusters | Minimum per year | Gate |
|---|---|---|---|---|---|
| **Primary (1h trigger)** | 104 (need ≥ 150) | 22 (need ≥ 40) | 64 | 13 | **INFEASIBLE**: not evaluated, nothing loosened |
| **V30 (30m trigger)** | 217 | 44 | 101 | 27 | PASS |

**Where setups were lost** (primary, of about 540 recognised triggers):
- **room < 1R: 306**;
- reserved sessions: 107;
- failed the recheck at the fill: 24;
- risk bounds: 2.

The tension flagged in the review is real. By the time a 1h close confirms renewed control, the remaining distance to the prior high is usually below 1R. The 30m trigger confirms earlier and keeps more room. That is the design question V30 was included to answer, and it settled it: on feasibility, not on outcomes.

## 2. V30 results (stressed costs)
| Book | Trades | Win | Expectancy | PF | Net | Max DD | Positive years | Worst year | Without top 5 | Bootstrap 90% lower bound |
|---|---|---|---|---|---|---|---|---|---|---|
| **Portfolio (primary book)** | 191 | 39.8% | +0.136R | 1.20 | +26.0R | 22.7R | 3 of 6 | −13.3R | +3.2R | −0.047 |
| Setup book (no caps) | 217 | 41.5% | +0.180R | 1.27 | +39.0R | 20.9R | 3 of 6 | −11.4R | +15.7R | −0.015 |
| SPY + QQQ portfolio | 41 | 51.2% | +0.652R | 2.25 | +26.7R | 6.1R | 4 of 6 | −2.6R | +5.3R | — |
| Matched random-entry control (4,340) | — | 41.3% | +0.025R | — | — | — | — | — | — | — |

**Portfolio by year:**

| 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|
| −13.3R | +6.2R | −3.3R | +28.7R | +12.1R | −4.4R |

**Base costs:** +0.166R, PF 1.25.

| Criterion | A1 win ≥ 65% | A2 ≥ +0.30R | A3 PF ≥ 1.75 | A4 DD ≤ 15R | A5 years | A6 without top 5 | A6 bootstrap | A7 excess ≥ +0.10R | A8 frequency | A9 SPY + QQQ |
|---|---|---|---|---|---|---|---|---|---|---|
| Result | ✗ 39.8% | ✗ +0.136 | ✗ 1.20 | ✗ 22.7 | ✗ 3 of 6 | ✓ +3.2 | ✗ −0.047 | ✓ +0.155 | ✓ 31.8 / 6.8 a year | ✗ win 51% (expectancy and PF pass) |

**Verdict (frozen tiers): V30 UNSUCCESSFUL.**
- It misses PROMISING on PF (1.20 < 1.35), win rate (< 55%), positive years (3 < 4) and drawdown (22.7 > 20R).
- It meets the PROMISING conditions on excess over control (+0.155R), positive without the top 5, and SPY + QQQ expectancy > 0.
- Per the frozen rules this implementation is closed. The concept is not retired.

### Pre-registered descriptives (they cannot change rules)
| Item | Value |
|---|---|
| T1 (prior high) reached | **41.9%**. Geometric random-walk baseline for the median room of 1.46R: 1/(1 + 1.46) ≈ 41% |
| Exit reasons (setup book) | Stop 108, gap-through stop 23, T2 47, runner structural stop 33, time 6 |
| T1 leg / runner leg | T1 leg +0.35R on average. Runner leg **+1.17R when T1 was reached.** |
| Full exit at T1 instead (equivalent) | **≈ +0.01R**: all value came from the runner beyond the prior high |
| Overnight / intraday R | **+0.20R / +0.01R** per trade |
| MFE / MAE median | +1.06R / −1.02R |
| Holding time | median 4 sessions |
| Gap-through stops | 23 (11%) |
| Ambiguous bars | 0% |
| Dividends | +6.0R in total |
| Cost per trade in R | SPY 0.02, QQQ 0.02, IWM 0.03, XLY 0.04, XLV 0.05, XLI 0.06, XLU 0.07, XLB 0.08, XLP 0.09, **XLF 0.15** |
| By instrument (expectancy, n) | **QQQ +1.02 (21)**, XLP +0.49 (20), XLB +0.37 (18), SPY +0.36 (23), XLV +0.22 (26), IWM +0.11 (20), XLF +0.09 (22), XLU −0.05 (25), XLY −0.21 (21), **XLI −0.53 (21)** |
| Area tag | With area confluence +0.07R (182); without +0.74R (35). Opposite to the premise; small sample. |
| 30m EMA5 > 9 > 20 at the trigger | +0.42R (17) vs +0.16R (200); small sample |
| Clusters | 101; per-cluster mean +0.19R |
| Portfolio maximum concurrent positions | 5 |

## 3. Interpretation
1. **The pullback-to-prior-high race shows no edge.** Price returned to the prior high before the correction low 42% of the time, which is what pure geometry predicts. The control, with identical geometry, won 41%. Seven years of labs said the same at intraday scale. It now holds at swing scale with structural stops: **trend structure, correction depth and renewed control do not tilt the race to the prior high.**
2. **The structural cause of the win-rate shortfall:**
   - With a structural stop at the correction low and a structural target at the prior high, room has to be at least 1R for the payoff to work.
   - Without a tilted race, the hit rate is then at most about 50%.
   - A 65–75% win rate would need targets *nearer* than stops (about 0.5R) **and** a race tilted to about 67%. No evidence in this programme shows such a tilt.
   - **The win-rate objective, combined with structural stops, is the binding constraint, not a tunable detail.**
3. **What did carry value is continuation beyond the prior high.**
   - The runner earned +1.17R when T1 was reached, and the strategy beat its matched control by +0.155R per trade.
   - That is consistent with trend persistence after a new high, a momentum profile: a low-to-mid win rate with large winners.
   - Its statistical support is weak: the bootstrap lower bound is below zero and only 3 of 6 years were positive.
4. **SPY and QQQ behaved differently from the sector ETFs.**
   - The pre-registered SPY + QQQ book: +0.65R, PF 2.25, DD 6.1R, 4 of 6 years positive, but n = 41 and a 51% win rate.
   - QQQ (+1.02R) dominates, during QQQ's strongest bull market. Drift cannot be excluded: the control was not computed per instrument.
   - **The sector ETFs added frequency but lost value.** Five of eight were ≤ +0.11R, and costs on XLF ate 0.15R a trade. This matches the diversity finding: correlated exposure, not independent opportunity.
5. **Profit is overnight** (+0.20R overnight against +0.01R intraday), as in Protocols R and T. A swing design captures it; an intraday design cannot.

## 4. Independent critical review
- **Correctness:**
  - 16 synthetic tests (recognition oracle, causality, execution edge cases, profit protection, portfolio caps).
  - Real-data verification: 1,297 independent re-derivations, first-trigger, prefix and perturbation checks, entry mechanics, all clean.
  - Freeze verified before both runs; single run; no rule touched after the freeze.
  - Recognition counts were seen during verification before the freeze, as disclosed. No change was made.
- **Conservatism:**
  - stop-first ambiguity (0% of bars actually ambiguous);
  - gap-through losses counted beyond 1R (23 trades);
  - T1 gaps filled at H, not the better open;
  - stressed costs.
  - Results under base costs are only slightly better (+0.166R).
- **What the verdict does not show:**
  - It does not show that trend continuation is unprofitable. The runner and the excess over control are positive.
  - It shows that *this* implementation, and in particular a high-win-rate structure built on a prior-high target, does not meet the objectives on development data.
- **Risks in reading the positives:**
  - The SPY + QQQ and runner results are descriptive.
  - Any design built on them would be fitted to observations from these same data. It would need confirmation on data not yet used for HTC: SPY/QQQ 2022–2024, examined by other strategies but not by HTC; the untouched sector ETFs 2022–2024; then the holdout.
  - QQQ's 2016–2021 drift is the main confounder.
- **Primary infeasibility** is a property of the confirmation scale, not a failure of the idea: the 1h trigger arrives after most of the room is gone.
- **Recurring problems:**
  - avoided: infeasibility through stacking (only the room rule bound, as designed), execution artefacts, look-ahead, concentration (without the top 5 still positive);
  - repeated: win rate from geometry, and value from drift and overnight holding.

## 5. Recommended next step
The result clarifies the central obstacle. On these instruments, with structural stops, **a 65–75% win rate is not reachable without a predictive tilt to the race that no test has found.** Expectancy, profit factor and drawdown targets may be reachable with a trend-persistence profile at a 45–55% win rate.

**The owner's decision, before any further cycle, is one of two options.**

**(A) Recommended: re-weight the objectives toward expectancy and risk.**
- Proposed objectives: stressed expectancy ≥ +0.30R, PF ≥ 1.75, maximum drawdown ≤ 15R, consistency, and practical frequency, **with a win-rate floor of about 45–50%** instead of 65–75%.
- Then run **one** SPY/QQQ-focused cycle:
  - Context, correction and the 30m renewed-control trigger as in V30, but **without the prior-high partial exit**.
  - Management built for continuation: the structural stop until a confirmed 4h higher low, the measured-move objective, and the time limit.
  - Sector ETFs used only as breadth context, not traded.
- Confirmation on SPY/QQQ 2022–2024 (unseen by HTC) before anything else.
- This is the shortest path from the evidence to a strategy that can meet profitability objectives. It is still a hypothesis.

**(B) Keep the 65–75% win-rate requirement.**
- The evidence gathered here gives no design that is likely to meet it.
- I would recommend not starting another construction cycle under that constraint, and treating HTC as closed.

**Nothing further will run until the owner chooses.** The frozen HTC result stands as recorded.
