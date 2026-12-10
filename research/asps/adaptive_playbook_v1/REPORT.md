# Adaptive Playbook V1 (APv1): initial controlled results

This is the single controlled run of the frozen APv1 specification on the SPY, QQQ and IWM development minutes for 2016–2021. The configuration was not modified or re-run. No sweeps or variants were made.

## Verdict

**No reliable profitable foundation was established.**

| | |
|---|---|
| A/B/C portfolio | 431 fills, stressed net **−0.099 R** per trade, PF 0.68, week-block 95% CI **[−0.166, −0.032]** (entirely below zero), realised drawdown 48.0 R |
| Positive years | 2 of 6 |
| Instruments | none positive |
| Credibility gates passed | 2 of 8: sample size and per-instrument count |

- **Gross** expectancy is already negative (−0.071 R), so costs are not the cause.
- **Setup B** (breakout, the primary pathway): −0.042 R, CI spans zero. It fails the criteria.
- **Setup C** (retest): −0.128 R, CI below zero. It fails.
- **Setup A** (continuation): 74 fills, −0.208 R. Inconclusive on sample size, but every point estimate is clearly negative.
- **Setup D** (reversal, exploratory): 1 fill. Not assessable.

## Provenance

| Item | Commit / hash |
|---|---|
| Base branch `asps-development` | 9c23a27 |
| Data re-download and content verification | a110085 (`DATA_VERIFICATION.md`) |
| Pre-implementation audit | 956d52b (`AUDIT.md`) |
| Frozen specification, before any result | fc1e8a2 |
| Implementation, tests, prefix check, errata E1–E2 (pre-run) | 4795846 |
| `FROZEN_SPEC.md` sha256 | 1e339115eb44c51625f17b2caaeb11325bf08d80d08508ed8ecbcef70f9420f2 |
| `freeze.json` sha256 | be31a2bf9e24248731a7f05ed187b5030f858e47feadecf791960cb2002f5376 |
| `apv1.py` sha256 (as run) | 9c6672a367a949f7954fd82e6cd1806fb3c384e5393456a0e0226c3ed04984b8 |
| `run_apv1.py` sha256 (as run) | fc0ee102e42400f1abd1406ddf15f2dca75bb0ee47f693c21230c4552a5362ba |

All four hashes are also recorded inside `evidence/run/results.json` by the run itself. The results commit is the one that adds this file.

## Verification

| Check | Result | Record |
|---|---|---|
| Data: 18 annual files, content vs recorded prices/ATRs | 7,296 prices and 14,635 ATRs identical. The gzip byte checksums differ only through gzip header/serialisation, documented and not overwritten. | `DATA_VERIFICATION.md` |
| Unit tests (scoring, grades, stop-first, gaps, scheduled exit, trade-through, short mirror, ceiling) | 8/8 pass | `evidence/verification/pytest.log` |
| Prefix invariance (SPY, cut 2018-06-29) | 28,628 decision rows identical in every column | `evidence/verification/prefix_check.log` |
| In-run ledger assertions (causality at emission, fill ≥ decision + 1 min, lineage, capacity, duplicate window, priority) | passed | `results.json` `checks` |
| Corrected zero-tolerance benchmark reproduced | All ledgers content-identical. Portfolio: 201 trades, 3,607 orders. | `evidence/verification/benchmark_reproduction.log` |
| Capped-entry benchmark reproduced | All ledgers and `results.json` identical. Classification research_foundation_improvement, −0.0534 R. | same |
| Benchmark bar-index alignment | The run reported `bar_index_alignment_ok: false`. This was a defect **in the self-check only**: it compared `t15[j]`, but the benchmark's `t` is the trigger time at bar `jd = j+1`. The corrected check passes: 109/109 SPY and 92/92 QQQ rows have `t15[jd] == t` and `jd == j+1`. The lineage keys use the same 15m index space, so the comparison below is valid. No strategy number is affected. | `check_bench_alignment.py`, `evidence/verification/bench_alignment.log` |

## 1. Setup and portfolio performance (stressed net R; fee $0.04/share round trip)

| Book | Fills | Win | Gross/tr | Net/tr | PF | Net R | DD (R) | Week-block 95% CI | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| Setup A | 74 | 24.3% | −0.177 | −0.208 | 0.46 | −15.4 | 16.7 | [−0.352, −0.041] | inconclusive (sample) |
| Setup B | 311 | 41.2% | −0.017 | −0.042 | 0.83 | −13.0 | 18.9 | [−0.121, +0.054] | fails |
| Setup C | 183 | 36.6% | — | −0.128 | 0.65 | −23.5 | 29.1 | [−0.238, −0.024] | fails (4/6 years positive) |
| Setup D | 1 | 100% | — | +0.525 | — | +0.5 | 0 | — | inconclusive |
| Setup A/B/C | 550 | 37.8% | −0.066 | −0.093 | 0.69 | −51.1 | 60.0 | [−0.155, −0.028] | fails |
| **Portfolio A/B/C** | **431** | **38.1%** | **−0.071** | **−0.099** | **0.68** | **−42.6** | **48.0** | **[−0.166, −0.032]** | **fails** |

Portfolio detail:
- Base-net (fee $0.02): −0.085 R per trade.
- Average win +0.557 R, average loss −0.501 R.
- Longest losing streak 13; median hold 111 min; mean MFE 0.54 R, mean MAE 0.47 R.
- Overnight contribution −2.19 R.
- Marked (RTH-close) drawdown 48.9 R, from 2016-02-09 to 2021-10-18. It never recovered.

Original targets for reference: win rate 65–75%+, +0.30 R, PF 1.75–2.0+, drawdown < 15R. All are missed by a wide margin.

**Exit reasons (portfolio):**

| Exit | n | Mean net R | Mean MFE |
|---|---|---|---|
| failed expansion | 288 | +0.042 | 0.56 |
| protected break | 54 | −0.315 | 0.33 |
| stop | 65 | −1.016 | 0.25 |
| stop gap | 3 | −1.337 | 0.24 |
| target | 21 | +1.545 | 1.69 |

**Orders:**

| | Filled | Lineage already filled | Capacity-blocked | Duplicate window | Cancelled above ceiling | Stale pair |
|---|---|---|---|---|---|---|
| Portfolio | 431 | 840 | 241 | 87 | 49 | 30 |
| Setup A/B/C | 550 | — | — | — | 53 | 43 |

**Portfolio by pathway:**

| Pathway | n | Win | Net/tr | PF | Net R | CI |
|---|---|---|---|---|---|---|
| A | 49 | 27% | −0.226 | 0.46 | −11.1 | [−0.421, +0.042] |
| B | 253 | 41% | −0.041 | 0.84 | −10.4 | [−0.116, +0.048] |
| C | 129 | 37% | −0.163 | 0.58 | −21.1 | [−0.294, −0.024] |

**By direction.** Shorts are discovery diagnostics only; no borrow model.

| Book | Long n / net/tr | Short n / net/tr |
|---|---|---|
| Portfolio | 215 / −0.076 (CI [−0.165, +0.030]) | 216 / −0.122 (CI [−0.222, −0.021]) |
| Setup B | 152 / −0.036 | 159 / −0.047 |
| Setup C | 89 / −0.076 | 94 / −0.178 |
| Setup A | 32 / −0.174 | 42 / −0.234 |

Portfolio side × pathway:

| | A | B | C |
|---|---|---|---|
| Long | −0.250 (22) | −0.039 (124) | −0.086 (69) |
| Short | −0.207 (27) | −0.043 (129) | −0.252 (60) |

**By instrument** (net/tr, n):

| Book | SPY | QQQ | IWM |
|---|---|---|---|
| Portfolio | −0.135 (140) | −0.022 (150) | −0.144 (141) |
| Setup B | −0.113 (95) | +0.067 (110) | −0.090 (106) |
| Setup C | −0.187 (64) | +0.008 (63) | −0.215 (56) |
| Setup A | −0.230 (20) | −0.194 (26) | −0.206 (28) |

**By year** (net/tr, n):

| Book | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|
| Portfolio | −0.112 (32) | +0.034 (19) | −0.099 (77) | +0.041 (69) | −0.159 (107) | −0.141 (127) |
| Setup B | −0.135 (30) | +0.093 (23) | −0.107 (65) | +0.087 (56) | −0.101 (65) | −0.034 (72) |
| Setup C | +0.057 (7) | +0.155 (4) | +0.023 (26) | +0.009 (25) | −0.232 (48) | −0.195 (73) |

**By horizon** (net/tr, n):

| Book | Intraday | Swing |
|---|---|---|
| Portfolio | −0.093 (410) | −0.204 (21) |
| Setup B | −0.024 (294) | −0.352 (17) |
| Setup C | −0.146 (174) | +0.212 (9) |
| Setup A | −0.236 (67) | +0.058 (7) |

## 2. Grade-level performance

| Grade (score) | Portfolio n / net/tr | Setup A/B/C n / net/tr |
|---|---|---|
| A+ (14–15) | 1 / −0.385 | 2 / −0.198 |
| A (12–13) | 27 / +0.063 (CI [−0.286, +0.627]) | 41 / +0.003 |
| B+ (10–11) | 273 / −0.132 (CI [−0.212, −0.049]) | 351 / −0.123 |
| B (9; B pathway only) | 130 / −0.061 | 156 / −0.048 |

Portfolio by raw score:

| Score | 9 | 10 | 11 | 12 | 13 | 15 |
|---|---|---|---|---|---|---|
| n | 130 | 190 | 83 | 21 | 6 | 1 |
| Net/tr | −0.061 | −0.133 | −0.130 | +0.072 | +0.033 | −0.385 |

The correlation of score with net R is 0.002.

Executed plus executable counterfactuals, by grade:

| Pathway | A/A+ | B+ | B | C (rejected) | D (rejected) | F (rejected) |
|---|---|---|---|---|---|---|
| B | +0.078 (17); A+ −0.385 (1) | −0.047 (137) | −0.048 (156) | −0.085 (280) | −0.084 (76) | −0.197 (272) |
| C | +0.012 (18); A+ −0.515 (1) | −0.141 (164) | −0.181 (87, cf) | **−0.026 (426)** | −0.082 (77) | **−0.428 (443)** |
| A | −0.317 (11) | −0.192 (62) | −0.274 (31) | −0.092 (91) | −0.098 (14) | −0.182 (143) |

**Reading.**
- Grades above F are not ordered by outcome.
  - In C and A, the **rejected** grade-C decisions did better than the admitted B+.
  - Only grade A shows a positive point estimate, on 27–41 fills with CIs that span zero.
- The only discriminating gate is the **mandatory economic requirement** (F = M4/M5/M6 failure). It removed decisions that were clearly worse, especially in C (−0.428 R).

## 3. Missed-opportunity attribution (one counterfactual per opportunity ID; identical execution and management)

| Pathway | Opportunities | Executed | Winners captured | Losers admitted | Executable missed winners | Non-winners avoided | Missed cf net R | Score-rejected cf (n / exp) | Economics-rejected cf (n / exp) |
|---|---|---|---|---|---|---|---|---|---|
| A | 2,714 | 74 | 18 | 56 | 96 | 183 | −44.3 | 136 / −0.134 | 143 / −0.182 |
| B | 12,731 | 311 | 128 | 183 | 228 | 400 | −83.9 | 356 / −0.085 | 272 / −0.197 |
| C | 12,731 (B lineages) | 183 | 67 | 116 | 376 | 657 | −222.8 | 590 / −0.056 | 443 / −0.428 |
| D | 564 | 1 | 1 | 0 | 28 | 30 | −0.4 | 48 / +0.018 | 10 / −0.127 |

Outcome classes:

| Pathway | Executed | Score-rejected | Economics-rejected | Outside eligible clock | Never triggered / invalidated / expired | Cancelled | Unassessable (ATH/ATL) | Other |
|---|---|---|---|---|---|---|---|---|
| B | 311 | 423 | 4,154 | 1,468 | 6,214 | 31 | 130 | — |
| C | 183 | 685 | 2,787 | 929 | 2,978 | 17 | 20 | no retest recognised 5,132 |
| A | 74 | 155 | 1,502 | 556 | 373 | 2 | 52 | — |
| D | 1 | 55 | 362 | 91 | 53 | — | 2 | — |

**Economics rejections by requirement** (cf n / expectancy; a decision can fail several):

| Requirement | A | B | C | D |
|---|---|---|---|---|
| M4 RR ≥ 1 | 41 / −0.098 | 59 / −0.178 | 102 / −0.366 | 4 / −0.378 |
| M5 cost ≤ 0.10R | 143 / −0.182 | 255 / −0.210 | 432 / −0.433 | 9 / −0.130 |
| M6 horizon | 0 | 31 / −0.152 | 26 / −0.493 | 4 / −0.142 |

**Score rejections by failed observation** (n, cf expectancy):
- No failed observation identifies a group of missed trades that is profitable at a credible sample size.
- The largest positive cells:
  - B `pa_o1_break_body0.3`: 66, +0.048;
  - C `pa_o2_retest_recovery_close`: 91, +0.039;
  - C `ent_o2_timely`: 12, +0.188;
  - D cells of 6–42.

**Execution-caused misses** (cap cancellations, uncapped diagnostic, never combined):

| Pathway | n | Winners | Net R |
|---|---|---|---|
| A | 2 | 0 | −0.1 |
| B | 31 | 12 | −5.3 |
| C | 17 | 7 | +3.0 |

**B → C recovered lineages.** Of the 165 C fills in the A/B/C book, 65 followed an eligible B decision on the same lineage. All C fills in that book total −22.7 R.

**Comparison with the corrected benchmark** (SPY/QQQ long; lineage match only, not causal):

| | Portfolio | Setup A/B/C |
|---|---|---|
| APv1 fills / net R | 144 / −7.8 | 175 / −4.1 |
| Benchmark fills / net R | 201 / −21.3 | 201 / −21.3 |
| Matched lineages | 20 | 27 |
| Additional (APv1 only): winners / losers / net R | 53 / 71 / −3.2 | 66 / 82 / −1.0 |
| Displaced benchmark: winners / losers / net R | 85 / 96 / −20.6 | 82 / 92 / −19.4 |

The two strategies trade mostly different lineages (20 of 201 matched). Historical 54/102 (V2_6 → V3_D) is context only.

## 4. Entry, stop and management diagnostics (portfolio unless stated)

**Entry**
- Fill vs decision close: mean +0.006 R, median 0.000, p10–p90 −0.086 to +0.102.
- Fill risk: median 0.99 R. Room to target at fill: median 1.56 R.
- Estimated cost: mean 0.055 R; the realised stressed fee is 0.028 R.
- Entries were fillable and close to plan. 49 portfolio orders cancelled above the ceiling.
- Trigger timeframe (net/tr):

| Book | 5m trigger | 15m alternative |
|---|---|---|
| Portfolio | −0.101 (396) | −0.072 (35) |
| Setup C | −0.166 (154) | +0.074 (29) |
| Setup A | −0.217 (52) | −0.187 (22) |

**Stops**

By stop source (setup A/B/C):

| Stop source | n | Net/tr |
|---|---|---|
| B pre-break 15m swing | 238 | **−0.002** (CI [−0.086, +0.096]) |
| B breakout candle extreme (fallback) | 56 | −0.117 |
| C retest extreme | 159 | −0.149 |
| A correction extreme | 67 | −0.236 |
| Swing protected 1H swing | 30 | −0.155 |

By stop distance ρ/ATR:

| ρ/ATR | ≤ 1 | 1–2.5 | 2.5–5 | 5–10 | > 10 |
|---|---|---|---|---|---|
| Portfolio n / net | 26 / −0.549 | 220 / −0.094 | 130 / −0.056 | 53 / −0.018 | 2 / +0.307 |
| Setup A/B/C n / net | 30 / −0.524 | 275 / −0.116 | 165 / −0.051 | 76 / +0.049 | 4 / +0.320 |

By natural risk (setup A/B/C):

| Natural risk | ≤ 1 ATR | 1–2.5 | 2.5–5 | > 5 |
|---|---|---|---|---|
| n / net/tr | 32 / −0.425 | 276 / −0.126 | 163 / −0.047 | 79 / +0.064 |

Inherited-filter flags (recorded only):
- Natural risk > 1 ATR: −0.076 (403) vs −0.434 (28) for ≤ 1 ATR.
- Risk ≤ 2.5 ATR cap: inside −0.142 (246) vs outside −0.041 (185).
- The floor flag is true for every fill, because M5 implies ρ ≥ $0.80.

Stops were hit in only 16% of trades (68/431).

**Targets**
- Only 21/431 trades (5%) reached the structural destination, despite a median planned RR of 1.56.
- Higher RR did not raise target frequency: 0% of trades with RR ≥ 3 hit their target.

**Management** (identical fills, diagnostics):

| Book | Primary | CTRL_UNCHANGED (+1R / 15m alignment exit) | CTRL_PARTIAL_1R | Primary − unchanged, 95% CI |
|---|---|---|---|---|
| Setup A/B/C | −0.093 | −0.034 | −0.083 | [−0.120, −0.011] |
| Setup B | −0.042 | −0.017 | −0.048 | [−0.075, +0.030] |
| Setup C | −0.128 | −0.041 | −0.088 | [−0.199, −0.001] |
| Setup A | −0.208 | −0.114 | −0.208 | [−0.233, +0.034] |
| Portfolio | −0.099 | −0.063 | −0.093 | [−0.084, +0.013] |

- 79% of portfolio trades left by the deterioration rule.
- 142 of the 342 deterioration exits had already reached MFE ≥ 0.5 R.
- The 1R partial is **not** equivalent to the +30% options premium policy.

**Decision stages** (5m decision rows; one opportunity has many rows):

| Pathway | Mandatory failed | Outside eligible clock | Below threshold | Qualified |
|---|---|---|---|---|
| B | 80,180 | 24,529 | 2,222 | 1,198 |
| C | 53,073 | 18,269 | 4,045 | 383 |
| A | 11,921 | 4,804 | 346 | 97 |
| D | 4,538 | 1,446 | 197 | 2 |

**Missing observations** (share of evaluated plans):
- C `pa_o1_controlled_return` is unassessable in **45%** of C plans.
- `eco_o1_rr1.25` and the economic-strength observation are missing in exactly the same rows (B 6.0%, C 4.4%, A 3.6%, D 2.8%).

## 5. Independent critical assessment

1. **Did the revised strategy improve realistic profitability?** No.
   - The portfolio loses 0.099 R per trade after stressed costs (CI entirely negative). Gross is −0.071 R.
   - Per trade, this is about level with the corrected benchmark (−0.106 R) and worse than the capped-entry benchmark (−0.053 R).
   - The scopes differ: APv1 trades three instruments and both sides; the benchmarks trade SPY/QQQ long. On the comparable SPY/QQQ-long slice, APv1 is −0.054 R per trade on 144 fills. That is level with capped entry, not better, and no difference here is attributable to a single rule.

2. **Did it reduce unnecessary missed winners?**
   - The executable missed-winner counts are large: B 228, C 376, A 96.
   - But the rejected opportunities as a group were losers. Counterfactual net R was −84 (B), −223 (C) and −44 (A).
   - The rejections mostly avoided losses rather than missing profit. Against the benchmark, APv1 did not systematically recover its winners: 20 of 201 lineages matched, and 85 benchmark winners were displaced.

3. **Were additionally admitted opportunities profitable?** No.
   - Against the corrected benchmark (SPY/QQQ long), the 124 APv1-only fills netted −3.2 R (53 winners / 71 losers).
   - Overall, the admitted universe is broader (431 portfolio fills) but negative in every pathway.

4. **Which pathways showed credible evidence?** None.
   - B is the least negative (−0.042 R; CI spans zero; QQQ +0.067 R; 2 positive years).
   - C fails with a CI below zero. A is negative on a small sample.
   - D cannot be assessed: 1 fill from 564 opportunities, because M5 and the 12-point threshold bind.

5. **Did higher grades outperform lower grades?** No.
   - The score is uncorrelated with outcome (r ≈ 0).
   - B+ underperforms B in the portfolio. In C and A, rejected grade-C decisions beat admitted B+.
   - Grade A is the only positive cell (+0.063 R, n = 27, CI [−0.29, +0.63]) and is not evidence.
   - The five-category score did not discriminate. The mandatory economic gate (F) did.

6. **Which parameters appear redundant or unnecessarily restrictive?** These are observations only, and no change is proposed.
   - `eco_o1_rr1.25` and the economic-strength observation are missing on identical rows and largely duplicate M4's RR.
   - C's `pa_o1_controlled_return` cannot be assessed on 45% of plans.
   - The $0.08 / ρ ≤ 0.10 cost rule (ρ ≥ $0.80) eliminates most A and D opportunities (A 1,502, D 362 economics-rejected). Their counterfactuals were negative, so it is restrictive without demonstrably costing profit.
   - The eligible-clock limit removed 1,468 B and 929 C opportunities. Their outcomes were not simulated.
   - The scoring layer as a whole adds rejections without discrimination.

7. **Did earlier entries improve results or introduce false signals?**
   - Entries fill close to plan (median slippage 0 R), so entry *price* is not the problem.
   - The 5m trigger is the large majority and performed worse than the 15m alternative (portfolio −0.101 vs −0.072; C −0.166 vs +0.074 on 29). That is consistent with more false signals from earlier triggering, though the 15m samples are small.
   - Mean MFE is only 0.54 R, and 60% of trades never reach a 0.5 R MFE. The signals themselves have little follow-through.

8. **Did structural stops improve outcomes?** Not demonstrably.
   - Stops were hit in only 16% of trades, so management, not the stop, decided most outcomes.
   - Wider structural stops did better: ρ > 5 ATR about flat, ≤ 1 ATR −0.55 R. The B pre-break swing stop was breakeven (−0.002 R, n = 238), the best cell.
   - Stop type is confounded with pathway, so this is not a causal stop effect.

9. **Did intraday and swing performance differ materially?** Swing was worse in the portfolio (−0.204 vs −0.093). Swing has only 21–30 fills, mostly where no intraday plan qualified (swing is prioritised only in the final two hours), so the difference is not established.

10. **What remains unverified without options data?**
    - All option outcomes: premium paths, delta/gamma, implied volatility, bid-ask spreads, theta over swing holds, and fill availability.
    - The +30% premium exit policy. CTRL_PARTIAL_1R is an underlying proxy only.
    - The contract quantities (`options_qty`, 1–2 contracts at equal 1R) are recorded but not priced.
    - No options profitability is claimed.

11. **Is the strategy aligned with the original objectives?**
    - In structure, yes: structure-first recognition, structural stops and destinations, graded setups, earlier entries and broad opportunity coverage.
    - In outcome, no. The objectives are a 65–75%+ win rate, +0.30 R and PF 1.75–2.0+; APv1 delivers 38%, −0.10 R and PF 0.68.
    - The primary deterioration management is significantly worse than the simple inherited +1R control in the setup A/B/C book (difference CI [−0.120, −0.011]). It exits trades that had already moved favourably.

**Conclusion.** Under the frozen rules, APv1 does not establish a reliable profitable foundation on the 2016–2021 development data. The result should not be followed by an automatic redesign. Per instructions, work stops here pending the owner's decision.

## Deliverables

| # | Deliverable | Location |
|---|---|---|
| 1 | Rule resolution and implementation mapping | `AUDIT.md`, `FROZEN_SPEC.md` (U1–U17, errata) |
| 2 | Frozen specification | `FROZEN_SPEC.md`, `freeze.json`, `freeze.sha256` |
| 3 | Source code and configuration | `apv1.py`, `run_apv1.py`, `test_apv1.py`, `check_prefix_apv1.py`, `check_bench_alignment.py`; the contract is unchanged (`../execution_foundation/contract.json`) |
| 4 | Regression and causality verification | `evidence/verification/`, `DATA_VERIFICATION.md`, `data_verification/` |
| 5–8 | Tables and diagnostics | this report; full machine-readable tables in `evidence/run/results.json` |
| 9 | Ledgers | `evidence/run/*_trades.csv.gz`, `*_orders.csv.gz`, `opportunities.csv.gz`, `decisions/` (split by symbol/side; see `REASSEMBLE.txt`) |
| 10–11 | Report and critical assessment | this file |
| 12 | Reproduction | below |

## Reproduction

The Python 3.12 environment uses the repository's pinned constraints. The market data are in `research/asps/dev/data/cache/lab5/` (gitignored). Run from `research/asps/source` with:

```
export PYTHONPATH=.:..:../execution_foundation:../playbook_review:../adaptive_playbook_v1
python ../adaptive_playbook_v1/run_apv1.py ../dev OUT_DIR CACHE_DIR                       # the single controlled run (~minutes)
python -m pytest -q ../adaptive_playbook_v1/test_apv1.py
python ../adaptive_playbook_v1/check_prefix_apv1.py ../dev CACHE_DIR
python ../adaptive_playbook_v1/check_bench_alignment.py ../dev CACHE_DIR
python ../execution_foundation/run.py ../dev ../continuation BENCH_OUT                     # corrected benchmark
python ../capped_entry/run_capped.py ../dev CAPPED_OUT                                      # capped-entry benchmark
```

`OUT_DIR` must not already exist.

## Limitations and disclosures

- **Self-check defect.** The benchmark alignment self-check was defective (§ Verification). It was corrected by a separate post-run script, not by editing the run code. All strategy numbers come from the code with the hashes above.
- **The decision ledger** (12 MB) is committed split into six parts, each under 5 MB. They reassemble byte-identically (uncompressed content sha256 92c2f519…).
- **Shorts** carry no borrow cost or availability model.
- **Bootstrap CIs** are week-block. No multiple-testing adjustment is applied to the many sub-tables; the sub-tables are descriptive.
