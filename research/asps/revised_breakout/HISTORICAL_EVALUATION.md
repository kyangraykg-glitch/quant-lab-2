# Revised immediate breakout (B) — frozen development evaluation (revision 4)

**Authority:** ASPS Revision 3 Final Approval and Historical Testing Authorization (baseline 14352d5).
**Implementation commit:** c9827aa. **Frozen spec:** `spec_rev4.sha256` = `c433da1f…e272`.
**Evidence:** `research/asps/revised_breakout/evidence/hist_rev4/` (gzip CSV ledgers, `summary.json`, `analysis.json`, `REPORT.md`, `HISTORICAL_REPORT.md`, `provenance.json`, `logs/`, `SHA256SUMS`).
**Pre-run verification:** `evidence/rev4/pre_run/`. This shows 133 synthetic tests, 16 safeguard tests, 64 regression tests, verify_frozen PASS and a synthetic end-to-end run with exit 0.

## Verdict

**The frozen revised breakout is not credible on 2016–2021 development data.** It meets the sample-size criteria but fails every performance criterion. Under both setup-book managements and in both portfolios, expectancy is negative after costs. No rule was changed after the results, and no filter is proposed here.

| Criterion (portfolio, stressed) | Value | Result |
|---|---|---|
| ≥150 portfolio fills | 616 | pass |
| ≥30 SPY / QQQ fills | 207 / 211 | pass |
| Positive stressed expectancy | −0.104 R | **fail** |
| Week-block 95% CI lower bound > 0 | [−0.161, −0.053] | **fail** |
| PF ≥ 1.20 | 0.63 | **fail** |
| Drawdown ≤ 15 R | 67.8 realized / 68.4 chronological minute-close | **fail** |
| ≥4 of 6 profitable years | 0 of 6 | **fail** |
| SPY and QQQ each positive | −20.0 R / −17.2 R | **fail** |

The ultimate objectives are not approached and are not discussed further.

## Books (stressed net R per trade; week-block 95% CI)

The books are reported separately and are not added together. Setup books overlap in time.

| Book | n | Win | Gross E | Net E | PF | Total R | Realized DD | CI |
|---|---|---|---|---|---|---|---|---|
| Setup intraday | 830 | 0.45 | −0.050 | −0.073 | 0.69 | −60.7 | 64.8 | [−0.117, −0.028] |
| Setup swing | 264 | 0.53 | −0.067 | −0.088 | 0.82 | −23.3 | 36.5 | [−0.256, +0.069] |
| Portfolio (structural) | 616 | 0.45 | −0.080 | −0.104 | 0.63 | −64.3 | 67.8 | [−0.161, −0.053] |
| Portfolio (benchmark management) | 634 | 0.43 | −0.070 | −0.094 | 0.63 | −59.8 | 62.2 | [−0.143, −0.047] |

**Drawdown labels (§3), portfolio, planned R:**

| Measure | Value |
|---|---|
| Realized | 67.8 |
| Chronological minute-close | 68.4 |
| Approximate adverse intraminute | 68.5 |
| Chronological, max-entry-risk units | 57.4 |

The intraminute measure uses minute lows and highs and is not a guaranteed worst case.

Gross expectancy is negative before costs in every book, so cost drag alone does not explain the result.

## Comparisons (§7)

### Comparison 1: frozen benchmark, read and not rerun

The benchmark `results.json` matches sha `ee0b24bf…` and all 16 keys. Its trade CSVs were hashed into `analysis.json`.

| Group | n | Net E | PF | CI |
|---|---|---|---|---|
| Benchmark portfolio, all | 338 | −0.053 | 0.90 | [−0.172, +0.068] |
| Benchmark portfolio, immediate-breakout subgroup (fam A `immediate`) | 136 | +0.033 | 1.07 | [−0.135, +0.196] |
| Revised portfolio, matched SPY/QQQ long | 275 | −0.067 | 0.72 | [−0.144, +0.000] |
| Revised setup swing, matched SPY/QQQ long | 124 | +0.047 | 1.12 | [−0.176, +0.260] |
| Revised setup intraday, matched SPY/QQQ long | 354 | −0.022 | 0.88 | [−0.079, +0.038] |

Disclosed differences:
- The benchmark is long-only and swing-mode. It uses al15 EMA management and a single plan.
- Recognition, stops, caps, horizons and instruments all differ.
- Benchmark net R is recomputed from its saved gross R using the frozen cost convention.

None of the intervals above excludes zero except the revised portfolio's, which barely touches it. The comparison is descriptive; no ranking is claimed.

### Comparison 2: revised entries with benchmark management

| Book | n | Net E | PF | CI |
|---|---|---|---|---|
| Setup intraday | 830 | −0.060 | 0.72 | [−0.101, −0.020] |
| Setup swing | 264 | −0.104 | 0.71 | [−0.232, +0.022] |

### Comparison 3: structural minus benchmark management, paired on identical setup-book fills

| Book | Mean paired difference | Week-block CI |
|---|---|---|
| Intraday | −0.013 R | [−0.029, +0.003] |
| Swing | +0.016 R | [−0.083, +0.106] |

Neither difference is distinguishable from zero.

The portfolio books differ in their fills (616 vs 634), because management changes when capacity frees up. They are not paired, and no causal claim is made about management.

## Principal breakdowns (portfolio, stressed net E)

Full tables for all books are in `HISTORICAL_REPORT.md` and `analysis.json`.

| Dimension | Group | n | Net E |
|---|---|---|---|
| Instrument | SPY | 207 | −0.097 |
| | QQQ | 211 | −0.082 |
| | IWM (secondary) | 198 | −0.137 |
| Direction | Long | 384 | −0.069 |
| | Short | 232 | −0.163 |
| Horizon | Intraday | 572 | −0.070 |
| | Swing | 44 | −0.552 |
| Breakout | Initial | 272 | −0.025 |
| | Subsequent | 344 | −0.167 |
| Stop source | Latest intact | 556 | −0.102 |
| | Older leg origin | 50 | −0.133 |
| | Protected 1H | 10 | small sample |
| Actual RR | (0.75, 1] | 322 | −0.074 |
| | (1, 1.25] | 277 | −0.134 |
| Half | 2016–18 | 262 | −0.051 |
| | 2019–21 | 354 | −0.144 |

Net R by year:

| Year | Net R |
|---|---|
| 2016 | −1.7 |
| 2017 | −7.4 |
| 2018 | −4.4 |
| 2019 | −4.9 |
| 2020 | −17.3 |
| 2021 | −28.7 |

Attempt 2 had only 9 fills (small sample). Grade is diagnostic only: no grade bucket with n ≥ 30 is positive.

## Recurring-problem diagnostics and classification (§9, §11)

| Problem | Evidence | Classification |
|---|---|---|
| Too few qualifying setups / over-filtering | 616 portfolio fills and 830 + 264 setup fills; funnel 18,837 recognised → 1,618 qualified → 616 filled | **Resolved** (sample size) |
| Implied $0.80 minimum risk | 967 economics rejections; 4,355 decision rows had planned risk below $0.80 | **Recurring** (by design); reported, not changed |
| Structural obstacles inside 1R | 11,269 rejections, the largest specific veto after non-confirmation | **Recurring** filter load; its counterfactual effect is **unverified** (none computed) |
| Missing or invalid stops | 1,595 unassessable decisions | **Partially resolved** |
| Retest transitions | 8,877 lineages end as retests, 2,638 on a candle that also closes beyond the breakout extreme; retests are not executed | **Unverified** (retest execution not authorized) |
| Entry timing / extension | Median entry extension +0.012 R; 51% of fills have actual RR < 1 (would have failed the former cap) | **Recurring**: RR below 1 is common |
| Stop quality | Median stop 1.8 USD / 3.9 ATR(1m); stops within 1–2 ATR returned −0.44 R (n = 54) | **Recurring** weakness |
| Management, holding to the deadline | 476 of 616 exits are deadline exits; target attainment is 8.6%; 134 trades reached MFE ≥ 0.5 R without a target; losing trades' median MFE is 0.16 R | **Recurring**: targets rarely reached, so moves are too small or targets too far |
| Swing horizon | Portfolio swing net −0.55 R (n = 44); the setup-swing book is less negative | **Recurring**; capacity-driven selection is confounded |
| Re-break churn | 7,494 new breakouts after a prior lineage; subsequent breakouts −0.167 vs initial −0.025 | **Recurring** weakness |
| Shorts | −0.163 vs longs −0.069 | Performance weakness |
| Concentration / time decay | Losses concentrate in 2020–2021 (−46 R of −64 R); the second half is worse than the first | **Recurring** |
| Older-leg-origin stop (A-R3-1) | 50 fills at −0.133; **no** filled trade used an older reference after a post-break failure of the latest one (`latest_failed_after_break` subgroup n = 0 in fills) | **Resolved** as a rule question; the subgroup's performance is **unverified** (no fills) |

### Separation of findings

- **Implementation defects:** none found in this evaluation. The context invariants were empty, provenance is complete and the output checksums are recorded.
- **Performance weaknesses:**
  - negative gross edge;
  - shorts;
  - subsequent breakouts;
  - the swing horizon in the portfolio;
  - tight stops;
  - low target attainment;
  - deterioration in 2020–2021.
- **Reporting limitations:**
  - the intraminute drawdown is approximate;
  - setup books overlap in time;
  - the portfolio comparison is confounded by capacity;
  - comparison 1 mixes a different strategy, a single direction and a different horizon;
  - no counterfactual is computed for rejected setups.
- **Statistical uncertainty:**
  - the setup-swing CI includes zero;
  - the paired management differences include zero;
  - several subgroups are small: attempt 2 (n = 9), protected 1H (n = 10), RR > 1.25 (n = 13), grade A+ / D.
- **Hypotheses only (not tested, not adopted):** the more stable subgroups — initial breakouts, longs, and SPY/QQQ long swing setups — may contain the residual edge, if there is one. Testing that would require a new pre-registered revision and separate approval.

## Operational record

- **Launch attempt 0** (21:25:31 UTC) failed with exit 127 before Python started, because `/usr/bin/time` is not installed in the container.
  - No data was opened, and no output or cache directory was created.
  - The log is kept at `evidence/hist_rev4/logs/launch_attempt0_exit127.log`.
  - It was relaunched once without the wrapper. This was not a rerun of the evaluation.
- **Evaluation:** 21:25:43–21:37:32 UTC, exit 0; the log is `logs/historical_run_console.log`.
  - The preflight passed: 18 files verified, the file set was exact, and the cache was fresh.
  - The spec record, the benchmark checksum with its 16 keys, and a clean tree at c9827aa were all verified.
  - All 6 context invariants passed, and the cache was deleted afterwards.
- `analyze_hist.py` read the saved ledgers only, with exit 0.
- Not accessed:
  - reserved validation, 2022–2024, the 2025–2026 holdout, sealed material or options;
  - anything that required a download or credentials.

## Reproduction

From `research/asps/revised_breakout/`:

```
python run_rb.py --historical <new-dir> --dev ../dev --cache <fresh-empty-dir> --authorized-by "<authority>"
python analyze_hist.py <new-dir>
```

The run requires the committed tree at c9827aa (or a descendant with an unchanged package and spec), the 18 development files with matching checksums, and a new output directory. **A rerun is not authorized.** This command is recorded for reproducibility only.

## Stop

The evaluation and reporting are complete. Further strategy revisions or validation testing require separate approval.
