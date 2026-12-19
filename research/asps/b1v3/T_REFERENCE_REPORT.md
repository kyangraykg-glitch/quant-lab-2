# B1 T: 2022–2024 reference-period confirmation, results

**What this is:** a reference-period confirmation, not independent validation.

**What was run:** the frozen candidate at `f01b54b` (B1 V3, A0 × R3, restricted to the existing transition label), with criteria S1–S8 from `b1t_contract.json` (evaluation script checksum committed in `84f7ebf`). SPY and QQQ, entries 2022–2024, with 125 replay-reserved sessions excluded. All costs are stressed.

**Predetermined verdict: INCONCLUSIVE.** S4 fails: net R without the 3 largest winners is −1.08R.

**Recommendation: close the transition opportunity. Do not promote it to independent validation.**

## 1. Execution attempts

These were two technical attempts and one completed strategy evaluation.

| Attempt | Authorisation | Outcome |
|---|---|---|
| 1 | `48744b3` | Failed at the first request (SPY 2022): TLS verification failed because the `env -i` launch dropped the proxy CA settings. No bars were received, no cache file was written, no outcome was computed (`evidence/t_ref/execution_record.jsonl`). |
| 2 | Retry authorisation `d83c96c` (technical recovery) | Completed. Integrity checks passed before data access: 17 of 17 frozen checksums, the script checksum, an unmodified script, the authorisation, and the freeze commit as an ancestor. All in-run checks passed: no reserved-session entries, fills 1 minute after the decision at or below the limit, entries inside the period, runner integrity. Results are in `evidence/t_ref_attempt2/`. |

Attempt 2 ran with certificate verification on and the proxy settings passed through. The API keys came from the environment and were never printed. Nothing about the strategy, its parameters or the criteria changed between the attempts.

## 2. Results (stressed cost; the portfolio book is primary)

| | Portfolio | Setup | Development portfolio (2016–21) |
|---|---|---|---|
| Trades (per year) | 16 (5.3) | 16 | 39 (6.5) |
| Win rate [95% CI] | 68.8% [44, 86] | 68.8% | 69.2% |
| Net R: gross / base / stressed | +4.37 / +4.11 / **+3.86** | +4.70 / +4.44 / +4.18 | +17.75 (stressed) |
| Expectancy [95% CI] | **+0.241R** [−0.39, +0.82] | +0.261R | +0.455R [+0.07, +0.85] |
| Profit factor | 1.53 | 1.57 | 2.29 |
| Average win / loss | +1.02 / −1.46R | +1.05 / −1.46R | +1.17 / −1.14R |
| Max drawdown / longest underwater | 2.5R / 389 days | same | 3.6R / 643 days |
| Without top 1 / 3 / 5 winners | +1.76 / **−1.08** / −3.21R | +1.76 / −1.08 / −3.21R | +14.8 / +9.4 / +5.1R |
| Top-3 share of net R | 128% | 126% | 47% |
| Costs | 0.51R | 0.52R | 2.57R |

The setup and portfolio books hold the same 16 trades. Capacity was never binding, and their small R differences come from position sizing.

**By year** (portfolio):

| Year | Trades | Net R | Market |
|---|---|---|---|
| 2022 | 3 | +2.38 | bear: SPY −19.7%, QQQ −33.3% |
| 2023 | 11 | +2.27 | PF 1.42 |
| 2024 | 2 | −0.79 | — |

**By instrument:**

| Instrument | Trades | Net R | PF | Win |
|---|---|---|---|---|
| SPY | 8 | +3.00 | 2.47 | 75% |
| QQQ | 8 | +0.86 | 1.16 | 62.5% |

**Validity:**
- Follow-through: 13 trades, +7.03R.
- Structural failure: 3 trades, −3.17R.

**Frequency:** 95 transition intents gave 16 trades (17%); in development it was 22%.

## 3. Criteria

| Test | Requirement | Reference | Result |
|---|---|---|---|
| n | ≥ 15 | 16 | pass (barely) |
| S1 | expectancy ≥ +0.20R | +0.241 | pass |
| S2 | PF ≥ 1.30 | 1.53 | pass |
| S3 | DD ≤ 15R | 2.5 | pass |
| S4 | without top 3 > 0 | **−1.08** | **fail** |
| S5 | drift-adjusted net R > 0 | +3.51 | pass |
| S6 | mean excess return to session flat > 0 ATR | +0.39 [−0.22, +0.95] | pass (the CI includes 0) |
| S7 | ≥ 2 of 3 years non-negative | 2 | pass |
| S8 | both instruments non-negative | SPY +3.00, QQQ +0.86 | pass |
| CONTRADICTS rule | expectancy ≤ 0 or PF ≤ 1.0 | no | — |

**Verdict: INCONCLUSIVE.**

**The owner's ultimate objectives** (reported, not gated):

| Objective | Target | Reference | Met? |
|---|---|---|---|
| Win rate | 65–75%+ | 68.8% | yes |
| Expectancy | ≥ +0.30R | +0.241R | **no** |
| Profit factor | ≥ 1.75 | 1.53 | **no** |
| Drawdown | ≤ 15R | 2.5R | yes |
| Consistent profitability | — | one of 3 years negative; QQQ is near breakeven; 3 trades carry the result | **no** |

**Owner's acknowledgement on record:** moving excess-gap dependence from a mandatory test to a conditional verdict label relaxed eligibility for consideration. It did not make the overall selection criteria tougher. In this run the label was not reached, because S4 failed first.

## 4. The five questions

1. **Does the directional advantage persist?** Only weakly, and it is not statistically established.
   - Excess return to session flat: +0.39 ATR (development +0.53), with a CI that includes zero.
   - At +60 min: +0.17 ATR. At next open: +1.21 ATR.
   - Over 3 sessions: **−0.76 ATR** (development +2.23).
   - The short-horizon sign repeats, but the multi-session continuation that development relied on did not.
2. **Is overnight follow-through profitable beyond passive drift?** Marginally, on a small sample.
   - The 9 overnight trades made +3.39R; the 7 intraday trades made +0.47R.
   - Overnight gap R held was +2.47R, against drift of +0.34R. Drift-adjusted net is +3.51R and net without excess gaps is +1.73R, so this sample is not gap-dependent.
   - The two largest losses, though, were overnight gaps against the position: −2.20R (QQQ 2023-04-13) and −1.63R (QQQ 2024-05-07). The overnight exposure cuts both ways. Development's +25.6R gap contribution was not repeated.
3. **Does profit survive removing the largest winners?** No.
   - Removing the single best trade leaves +1.76R. Removing the top 3 leaves −1.08R, and the top 5 −3.21R.
   - The top 3 trades exceed the total net result.
4. **Is it consistent across instruments and conditions?** Not convincingly.
   - SPY carries the result; QQQ is near breakeven (PF 1.16).
   - 2023 holds 11 of the 16 trades. 2022 (+2.38R from 3 trades) and 2024 (−0.79R from 2 trades) are too thin to say anything about market regimes.
5. **Does it meet the ultimate objectives?** No.
   - Expectancy (+0.24R) and PF (1.53) fall short.
   - Win rate (68.8%) and drawdown (2.5R) are met, but with a lower bound of 44% on the win rate and only 16 trades.

## 5. Independent critical review

- **Shrinkage, as predicted.** Expectancy fell from +0.455R to +0.241R, about half. The spec's S1 threshold anticipated exactly this, and the observed value barely clears it. The reference CI [−0.39, +0.82] is consistent with zero edge and with the development estimate alike. 16 trades cannot tell those apart.
- **The defining development feature did not replicate.**
  - In development the cohort's profit came entirely from runners held overnight that collected above-average gaps (net without excess gaps −4.07R).
  - In the reference period gaps were small and two-sided, and the 3-session excess return turned negative.
  - What remains is a small, concentrated profit with no explained source.
- **Concentration is decisive.** Three trades (two in QQQ 2023, one in SPY 2022) make more than the whole result. A pre-registered robustness test (S4) fails, so the verdict is not a near-miss on a technicality. It reflects the same dependence on a few winners already seen in development (development without top 15: −6.2R).
- **The bear-market test was not informative.** 2022 had only 3 trades. They were profitable, but they cannot show robustness in a falling market.
- **Usefulness, independent of significance.** At about 5–6 trades a year and +0.24R per trade, the candidate makes roughly +1.3R a year. Even if the effect were real, it is far below the owner's objectives, and too small to justify a validation cycle on frequency grounds.
- **Data governance.**
  - The two attempts are reported separately; attempt 1 received nothing.
  - No validation instruments, holdout data, sealed chart-review materials or manifest contents were accessed. The manifest was used by script, for counts only.
  - The period had been examined in earlier project cycles, so even a SUPPORTS verdict would have been weaker than an unseen-data pass. With INCONCLUSIVE, that caveat no longer matters to the decision.
- **What would overturn this?** Only fresh, unseen data with far more trades. With roughly 5 trades a year, independent validation would need many years to reach adequate power. That is a further reason not to spend the sealed validation data on this candidate.

## 6. Recommendation

The predetermined verdict is **INCONCLUSIVE**. Under the frozen decision mapping that means the effect is not established, and the line closes without an optimisation cycle.

**My recommendation is definitive: close the structural-transition opportunity as a standalone strategy, and do not promote it to independent validation.**

- The reference result is positive but small.
- It is carried by three trades.
- It misses the expectancy and PF objectives.
- It does not reproduce the overnight-continuation mechanism behind the development result.

B1 V3 (A0 × R3) remains the development benchmark. All results are preserved. No strategy change, new configuration or further cycle is proposed. Continuation remains suspended.
