# SSS C2 historical evaluation: final results (H3)

Authorized by Kyan Gray on 2026-12-12. The evaluation used H2 infrastructure 745d0ec, with the operational corrections at 942d9e6 and the authorization recorded at 26507e0. The frozen candidate is 3a21ff9 (C2).

This is one complete historical evaluation. All 16 predefined jobs ran on the authorized 2016–2021 development data. Each job ran exactly once, and none was recomputed. Aggregation ran once, after all jobs were sealed. Nothing was optimized and no strategy change was made.

This document reports results; it does not interpret them for a decision. That decision is reserved for the independent performance review.

## 1. Primary result

The primary result applies to the primary group (SPY and QQQ), the contextual interpretation, the portfolio book with management M1, and the metric R_alloc_stress. Criteria and thresholds are as frozen in `protocol.json` before execution.

| Criterion | Rule | Value | Result |
|---|---|---|---|
| C1 | primary portfolio trades ≥ 150 | 815 | PASS |
| C2 | SPY trades ≥ 30 | 429 | PASS |
| C3 | QQQ trades ≥ 30 | 386 | PASS |
| C4 | mean R_alloc_stress > 0 | −0.1288 | FAIL |
| C5 | 95% week-block bootstrap lower bound of mean > 0 | −0.1807 | FAIL |
| C6 | profit factor ≥ 1.20 | 0.676 | FAIL |
| C7 | chronological marked drawdown ≤ 15 R | 107.0 | FAIL |
| C8 | ≥ 4 of 6 calendar years positive | 0 | FAIL |
| C9 | SPY mean > 0 | −0.1485 | FAIL |
| C10 | QQQ mean > 0 | −0.1069 | FAIL |

**all_pass = false.** The sample-size criteria (C1–C3) pass, and every performance criterion (C4–C10) fails.

Totals by calendar year (R_alloc_stress, primary result):

| Year | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|
| Total R | −26.19 | −30.61 | −5.05 | −20.78 | −1.96 | −20.35 |

Aspirational objectives (not gates) were all missed:

| Objective | Value | Target |
|---|---|---|
| Win rate | 0.325 | 0.65 |
| Expectancy | −0.129 R | 0.30 R |
| Profit factor | 0.676 | 1.75 |
| Maximum drawdown | 107.0 R | below 15 R |

### Sensitivities (they never replace the primary criteria)

- **Intraminute adverse drawdown:** 107.06 R, so C7 would still fail.
- **Unresolved trades:** 0, so the assessment is unaffected.
- **Reserved-session exposure:** 3 trades were exposed. Excluding them gives 812 trades and a mean of −0.1293. The pass/fail outcome of every criterion is unchanged.
- **Execution audit:** all 16 runs pass, with 0 violations.
- **Sampled online equivalence assertions:** 0 mismatches.

## 2. All 16 runs (as reported in `out/REPORT.md`)

Each row gives the stressed allocated R. The gross (pre-cost) expectancy is shown in the last column.

| Run | Management | n | Win rate | Expectancy (R) | PF | Total (R) | Gross expectancy (R) |
|---|---|---|---|---|---|---|---|
| primary/contextual/setup | M0 / M1 / M2 | 1106 | 0.339 / 0.339 / 0.342 | −0.1345 / −0.1345 / −0.1328 | 0.648 / 0.648 / 0.652 | −148.7 / −148.7 / −146.8 | −0.061 / −0.061 / −0.060 |
| primary/contextual/portfolio_M0 | M0 | 815 | 0.325 | −0.1288 | 0.676 | −104.9 | −0.050 |
| primary/contextual/portfolio_M1 **(primary)** | M1 | 815 | 0.325 | −0.1288 | 0.676 | −104.9 | −0.050 |
| primary/contextual/portfolio_M2 | M2 | 817 | 0.329 | −0.1250 | 0.684 | −102.1 | −0.046 |
| primary/structural_baseline/setup | M0 / M1 / M2 | 1338 | 0.324 / 0.324 / 0.326 | −0.1463 / −0.1463 / −0.1448 | 0.632 / 0.632 / 0.635 | −195.7 / −195.8 / −193.8 | −0.070 / −0.070 / −0.068 |
| primary/structural_baseline/portfolio_M0 | M0 | 994 | 0.309 | −0.1452 | 0.648 | −144.3 | −0.062 |
| primary/structural_baseline/portfolio_M1 | M1 | 994 | 0.309 | −0.1453 | 0.648 | −144.4 | −0.062 |
| primary/structural_baseline/portfolio_M2 | M2 | 997 | 0.312 | −0.1425 | 0.653 | −142.1 | −0.060 |
| secondary/contextual/setup | M0 / M1 / M2 | 300 | 0.333 / 0.333 / 0.337 | −0.1159 / −0.1158 / −0.1194 | 0.694 / 0.694 / 0.685 | −34.8 / −34.7 / −35.8 | −0.040 / −0.040 / −0.044 |
| secondary/contextual/portfolio_M0 | M0 | 219 | 0.315 | −0.1300 | 0.677 | −28.5 | −0.045 |
| secondary/contextual/portfolio_M1 | M1 | 219 | 0.315 | −0.1297 | 0.678 | −28.4 | −0.045 |
| secondary/contextual/portfolio_M2 | M2 | 219 | 0.315 | −0.1296 | 0.678 | −28.4 | −0.045 |
| secondary/structural_baseline/setup | M0 / M1 / M2 | 371 | 0.310 / 0.310 / 0.313 | −0.1314 / −0.1312 / −0.1342 | 0.667 / 0.668 / 0.660 | −48.7 / −48.7 / −49.8 | −0.048 / −0.048 / −0.051 |
| secondary/structural_baseline/portfolio_M0 | M0 | 274 | 0.296 | −0.1490 | 0.648 | −40.8 | −0.055 |
| secondary/structural_baseline/portfolio_M1 | M1 | 274 | 0.296 | −0.1488 | 0.648 | −40.8 | −0.055 |
| secondary/structural_baseline/portfolio_M2 | M2 | 274 | 0.296 | −0.1487 | 0.648 | −40.7 | −0.055 |

### Factual observations (no causal claims; not investigated further, per the stop instruction)

- **Negative everywhere.** Every run and every management variant has negative expectancy at all three cost levels: gross, base and stress. In every case the stressed bootstrap CI95 lies entirely below zero.
- **Negative before costs.** Results are already negative gross, for example −0.050 R per trade in the primary configuration. Costs widen the loss and do not create it.
- **Contextual vs. structural baseline.** In both groups, the contextual interpretation is slightly less negative than the structural baseline (primary portfolio M1: −0.129 vs. −0.145). Both remain strongly negative.
- **Paired comparison on identical fills.** On the setup book, primary M0, 1035 paired trades have a difference of exactly 0. The trades taken only by the contextual interpretation (71, −0.212 R) and only by the baseline (303, −0.205 R) are both negative. Details are in `out/REPORT.md` under "Comparisons".
- **M0 and M1 are identical in the primary contextual runs.** In the primary group, management M1 gives results identical to M0 to the reported precision, in both the setup and portfolio contextual runs. M2 differs slightly. This is reported as observed; it was not diagnosed.

## 3. Evaluation integrity

All of these checks were re-run on a fresh clone of the remote branch at 04663e5:

- **Attempt log:** the hash chain over 37 lines is intact.
- **Job seals:** all 16 jobs have exactly one completion record, sealing the `job.json` present.
- **Job artifacts:** every listed artifact of every job verifies against its `job.json`.
- **Manifest fingerprints:** they equal the current code, protocol, frozen record and dependencies (`check_manifest_current`).
- **Store state:** no pending jobs and no unpublished `.tmp` directories.
- **Rebuild from Git:** `rebuild-output` from committed content restored 144 run files and verified all 222 lines of `out/SHA256SUMS`.
  - The rebuilt `out/` tree is byte-identical to the live tree: 223 files compared by SHA-256.
  - `SHA256SUMS` has sha256 `76cb8e45…0e2640`, matching the `aggregated` attempt-log record.
- **Frozen checksums:** `hist/FROZEN_H0_SHA256SUMS` (sha256 `d1f3d3f6…5566`) verifies all 26 files OK. No file outside `hist/c2_run/` changed between the authorization commit 26507e0 and the end of execution.
- **Run provenance:**
  - authorized_by: Kyan Gray, with the 2026-12-12 authorization text;
  - implementation commit: 26507e0;
  - data bounds: 2016-01-01 to 2022-01-01, with 18 authorized input files;
  - reserved list: identical to the pinned list;
  - 260 reserved sessions masked for entries;
  - credential-free process environment.
- **Determinism:** job and aggregation processes ran with `PYTHONHASHSEED=0` and hash randomization off; they refuse to run otherwise.
- **Restricted data:** no reserved validation instruments, 2022–2024 reference data, 2025–2026 holdout data or sealed chart-review materials were accessed. No paid data was requested, and market data stayed gitignored.

## 4. Execution and resource measurements

- **Timeline:** execution started at 2026-12-12T14:15:33Z. All jobs were complete at 22:09:19Z and aggregation finished at 22:11:41Z, about 7 h 56 min wall time. Summed job time was 847 min.
- **Events:** 16 job_started and 16 job_completed. There was one `resumed` event: the planned handover from preflight into the orchestrator process.
- **No failures, no memory preemptions, no concurrency reductions.**
- **Concurrency:** the first job ran alone. A second worker was admitted only after that real-data measurement (peak RSS 2.96 GiB, container 2.86 GiB). From then on two workers ran, within a 13 GB budget against 16.47 GB of VM memory.
- **Peak memory:** the container peaked at 4.90 GiB (attempt-log maximum); the 30-second `memory.tsv` samples peaked at 4.77 GiB. Aggregation peaked at 1.44 GiB.

| Job | Wall time (min) | Peak RSS (GiB) | Container peak during job (GiB) |
|---|---|---|---|
| primary/contextual/setup | 91.7 | 2.96 | 2.86 (alone) |
| primary/contextual/portfolio_M0 | 94.8 | 2.98 | 4.90 |
| primary/contextual/portfolio_M1 | 95.4 | 3.01 | 4.90 |
| primary/contextual/portfolio_M2 | 98.6 | 2.98 | 4.37 |
| primary/structural_baseline/setup | 78.1 | 3.03 | 4.37 |
| primary/structural_baseline/portfolio_M0 | 74.4 | 3.07 | 4.40 |
| primary/structural_baseline/portfolio_M1 | 73.3 | 3.04 | 4.40 |
| primary/structural_baseline/portfolio_M2 | 69.8 | 3.08 | 4.34 |
| secondary/contextual/setup | 21.5 | 1.54 | 3.15 |
| secondary/contextual/portfolio_M0 | 21.2 | 1.54 | 3.35 |
| secondary/contextual/portfolio_M1 | 22.5 | 1.54 | 3.65 |
| secondary/contextual/portfolio_M2 | 22.6 | 1.54 | 2.58 |
| secondary/structural_baseline/setup | 21.4 | 1.61 | 2.67 |
| secondary/structural_baseline/portfolio_M0 | 21.0 | 1.59 | 2.67 |
| secondary/structural_baseline/portfolio_M1 | 20.5 | 1.59 | 2.64 |
| secondary/structural_baseline/portfolio_M2 | 20.4 | 1.59 | 2.64 |

**Storage:**
- the job store is 1.9 GB on disk, and the evidence package `out/` is 1.9 GB including `runs/`;
- `out/runs/` is excluded from Git and rebuilt exactly from the committed job ledgers;
- no file outside `runs/` exceeded the 45 MiB part size, so no out-parts were needed.

**Checkpoints:**
- one verified checkpoint after every job completion, plus a final one with `--out` at 04663e5;
- every checkpoint was confirmed on the remote by `ls-remote` (`store/logs/sync.jsonl`).

## 5. Evidence package (all in Git on `claude/sss-v1-implementation`)

The evidence package is under `research/asps/sss_v1/hist/c2_run/`:

- **Job store** (`store/`):
  - `MANIFEST.json`: jobs and fingerprints;
  - `ATTEMPTS.jsonl`: the hash-chained attempt log;
  - `jobs/<id>/`: sealed job ledgers and `job.json` per job;
  - `logs/memory.tsv`: 30-second container and per-job RSS;
  - `logs/sync.jsonl`: verified checkpoints.
- **Evidence package** (`out/`):
  - `REPORT.md`: full per-run tables, comparisons, saved benchmarks and chart-review sample manifest;
  - `criteria.json`, `summary.json`, `provenance.json`, `protocol.json`;
  - `equity/`: 12 portfolio equity curves;
  - `chart_review/`: sampled charts and manifest, not reviewed here;
  - `SHA256SUMS`.

Reconstruct `out/runs/` with:

```
python -m sss.hist_jobs rebuild-output hist/c2_run/store hist/c2_run/out
```

## 6. Limitations

1. **Development data only.** These are development-stage minimum-credibility criteria on 2016–2021 data that informed the strategy's design. This is not validation, and the results are not a live authorization.
2. **Reserved sessions are not unseen.** They are masked for entries only, and their prices were visible to the owner. Three primary trades had reserved-session exposure; excluding them changes no criterion.
3. **Units.** Results are in underlying-price R multiples, not options-premium returns. Costs are modelled (base and stress), not observed fills.
4. **Missed-opportunity scope.** Missed-opportunity diagnostics see only opportunities that at least one interpretation acted on.
5. **No causal attribution.** Diagnostics and comparisons are associations, and bundled rule differences imply no individual-rule causality. I did not investigate the M0 = M1 equality or any other pattern, as instructed.
6. **Preemption path untested at scale.** The memory-preemption and concurrency-reduction path was exercised only in targeted synthetic tests; it was never triggered in this run.
7. **Memory measurement.** Memory was measured as VM-level `MemTotal − MemAvailable` (no cgroup counter is available), sampled every 30 s for the log and at each scheduler poll for the peaks.
8. **Operator error during checkpointing.** Two manual checkpoint pushes I ran under `env -i` failed. That environment strips the network proxy settings git needs. Sync correctly reported them as not confirmed, and they were retried with the normal environment. The automatic checkpoint loop was unaffected, and no job or evidence file was affected.
9. **Single execution.** Each job was executed once. Determinism was established before execution: the synthetic job-isolated run was byte-identical to the in-memory runs, and the hash-seed tests passed. It was not re-verified by re-running historical jobs.

Execution stops here for the independent performance review. No strategy revision, optimization or new iteration has been started.
