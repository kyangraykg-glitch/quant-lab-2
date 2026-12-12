# SSS H2 — computational remediation: verification record

Scope: how the 16 predefined jobs are executed, checkpointed, recovered and stored. Only synthetic data was
used (`hist_eval.synthetic_markets`). No market data was read. Historical execution remains suspended
(`hist/protocol.json` → `authorization_suspension`), and no fifth attempt was launched. Design: `PROTOCOL.md`
section 15 and `protocol.json` → `execution_h2`.

Each statement below is marked **[verified]** (measured or tested here) or **[estimate]** (inferred and not
measured).

## 1. What changed and what did not

- **[verified] Unchanged.** Every strategy file has the same sha256 as at c981ba2 and 3a21ff9: `engine.py`,
  `plan.py`, `references.py`, `book.py`, `execution.py`, `perception.py`, `structure.py`, `types.py`, the
  configuration (`config/sss_v1.json`, equal to the C2 record), the 16 jobs, the criteria and the reserved
  list. The H2 diff of `hist/FROZEN_H0_SHA256SUMS` changes only these lines: `sss/hist_data.py`,
  `sss/hist_eval.py`, `sss/hist_jobs.py` (new), `hist/protocol.json` (new `execution_h2` block) and
  `hist/PROTOCOL.md` (new section 15).
- **Changed files.**
  - `hist_eval.py`: `run_pipeline` is split into `write_run`, `aggregate` and a streaming `write_events`;
    `--historical` now refuses and points to `hist_jobs`.
  - `hist_data.py`: on resume, the dirty-tree check ignores the job store.
  - `hist_jobs.py` (new): job store, orchestrator, recovery and durable storage.
  - Tests: `tests/test_hist_jobs.py` (new, 11 tests). The stale authorization test in `tests/test_hist.py`
    now asserts the historical record (Kyan Gray, 2026-12-11) and the suspension.

## 2. Review conclusions (before implementation)

| Question | Finding |
|---|---|
| Do repeated `failed_crossing` events influence trading? | No **[verified]**. The engine only appends to `self.events` (`engine.py:62,137`), and nothing reads the list back. Events feed only `events.csv.gz`, `authorization_history.csv.gz` and the `authorization_events` counts. They are kept in full and in order. |
| Are streaming events plus job isolation sufficient? | No **[verified]**. At 640 sessions, above a 392 MB base, events were about 411 MB (44%), the zone cache about 348 MB (38%) and the rest about 170 MB. In the frozen writer, the DataFrame and CSV string of the write phase add to the peak. Isolation stops accumulation across jobs but not within a job. |
| Is zone eviction necessary, or a risk? | Necessary **[verified]**: it is 38% of the growth. The risk is controlled. Callers only ask for the current bar (0 lag over 68,079 instrumented calls). An earlier-bar request aborts the job; it is never recomputed, so lineage logging cannot repeat. Tested in `test_zone_eviction_aborts_instead_of_recomputing`. |
| Is there a simpler solution? | Rejected alternatives: a bigger worker count (memory grows anyway); dropping repeated events (forbidden, and it changes the evidence); intra-job checkpointing (not needed, §4). |
| Is job-level checkpointing sufficient? | Yes **[verified on synthetic, estimate for real data]**. Full-scale synthetic jobs take 17–45 min. The estimate for real data is 1–3 h per primary job. One restart was observed in about 5.5 h of earlier runtime, so losing at most the running jobs is acceptable. |

## 3. Equivalence with the frozen implementation

Reference: the frozen runner from `git archive c981ba2`, with the current `protocol.json` copied in.

| Check | Result |
|---|---|
| Whole pipeline, 40 sessions, no charts: frozen `hist_eval --synthetic` vs `hist_jobs run` | **[verified]** all 163 files byte-identical |
| Whole pipeline, 60 sessions, with charts | **[verified]** all 207 files byte-identical |
| Whole pipeline, 160 sessions, with charts | **[verified]** all 223 files byte-identical |
| Full scale (1512 sessions), job `primary/contextual/portfolio_M1`: frozen `_job` + frozen writer vs job store | **[verified]** 9/9 ledgers byte-identical (3,296,760 events) |
| Full scale, job `primary/contextual/setup` | **[verified]** 9/9 ledgers byte-identical (4,434,090 events) |
| Final code: in-memory vs job-isolated, and in-memory twice, 40 sessions | **[verified]** byte-identical (`verification/hist_eval_synthetic_h2.log`) |
| Streaming writer vs frozen writer (columns, dtypes, JSON cells, gzip header, authorization counts, empty input) | **[verified]** `test_streaming_event_writer_byte_identical` |

The three whole-pipeline comparisons were made before the last H2 edits, which were all to storage only: the
completion seal, `rebuild-runs` and the `sync` ignore rules. None of them touches a ledger or a statistic.
The final code is covered by the 40-session check and the test suite.

## 4. Resources (synthetic, full scale: 1512 sessions, 16 jobs, 3 concurrent)

| Measure | Frozen runner | H2 job runner |
|---|---|---|
| Peak RSS, `primary/contextual/portfolio_M1` | 5.16 GB **[verified]** | 2.40 GB **[verified]** |
| Peak RSS, `primary/contextual/setup` | 6.14 GB **[verified]** | 2.43 GB **[verified]** |
| Peak RSS, primary jobs (8) | — | 2.40–2.56 GB **[verified]** |
| Peak RSS, secondary jobs (8) | — | 1.25–1.28 GB **[verified]** |
| Runtime per job, 3 concurrent | 2,499 / 2,576 s (run alongside 3 jobs) | primary 2,413–2,686 s; secondary 992–1,084 s **[verified]** |
| Whole container, 3 concurrent jobs | all 16 results held in one process (attempts 1–4 failed) | 5.8 GB peak **[verified]** (10.1 GB while a frozen reference job also ran) |
| Wall time, 16 jobs + aggregation | did not complete | 3 h 16 min, including a forced orchestrator kill that lost 2 jobs' partial work (about 41 min each) **[verified]** |
| Storage, job store | — | 1.0 GB, about 92 MB per primary job and 36 MB per secondary job **[verified]** |
| Storage, output | — | 1.0 GB, of which `runs/` 996 MB (byte copies, not committed) and 6.9 MB committed **[verified]** |

- **Safe concurrency [verified].** Three jobs ran together at 5.8 GB of the 15 GB limit, with no swap. The
  admission rule and the RSS preemption bound the total.
- **Real data [estimate].** The first real job under the frozen runner was still unfinished at 64 min and
  5.35 GB, so real data costs at least about 2× synthetic. The expected H2 peak is roughly 3–5 GB per primary
  job; this is not measured.
  - The default `--job-estimate-gb 6` admits 2 concurrent jobs. The estimate then rises to the largest
    observed peak, and preemption guards against the rest.
  - Estimated wall time is 8–16 h. Committed storage is estimated at 2–3 GB.

## 5. Recovery and integrity tests

**[verified]**: `tests/test_hist_jobs.py`, 11 tests, plus the full-scale stress run.

- **Killed orchestrator, full scale.** The orchestrator process group was killed (SIGKILL) after 4 completed
  jobs, and no `hist_jobs` process survived.
  - The resume discarded and logged the 2 unpublished `.tmp` directories.
  - None of the 4 completed jobs was started again; each job started once, except the 3 that were
    interrupted, which started twice.
  - It aggregated once (`ATTEMPTS.jsonl`: 16 `job_completed`, 1 `aggregated`, hash chain intact).
- **Killed orchestrator, interrupted writes, interrupted aggregation (40 sessions).** The test plants a junk
  `.tmp` and an `aggregate.tmp`. After resume, the output is byte-identical to the uninterrupted run, and no
  completed job was recomputed.
- **Killed job.** The job is retried and the output is byte-identical.
- **Duplication, omission, selective discard.** Aggregation refuses a tampered artifact, an unlisted file, a
  `job.json` naming another job, a non-manifest job directory, a missing job and an edited attempt log. A
  `job.json` rewritten consistently with its files, or a recomputed job, no longer matches its single
  completion record and is refused. An intact store reproduces the output exactly.
- **Never recomputed; changed implementation refused.** `job` on a completed job refuses, and so does a
  changed fingerprint on resume.
- **One orchestrator per store.** A second orchestrator is refused.
- **Publication before logging.** A job published before its completion was logged is recorded on resume as
  `job_completed_recovered`, then aggregated.
- **Files over 45 MiB.** These are stored as byte parts, reassembled exactly at aggregation, and restored by
  `rebuild-runs`, verified against `SHA256SUMS`.
- **Durable storage, throwaway git repository.** `sync --out` commits the manifest, log, logs and the 16 job
  directories plus the output without `runs/`. The tree is clean afterwards, and `rebuild-runs` restores all
  144 run files, matching `SHA256SUMS`.

## 6. Durable storage policy

- **Development branch, via `hist_jobs sync STORE [--out OUT] --push`:**
  - `MANIFEST.json`, `ATTEMPTS.jsonl` and the job stderr logs;
  - every published job directory, with files over 45 MiB as byte parts;
  - after aggregation, the evidence package without `runs/` (restorable with `rebuild-runs`).
- **Never committed:** market data, `locks/`, `.tmp` directories and credentials. Commit messages carry
  counts only.
- **When to sync:** after each completed batch of jobs, so a container loss costs at most the running jobs
  and each push stays well below GitHub's per-push limit.
- **Sealing:** `status` and `sync` report counts only. No performance value is read before the single final
  aggregation.

## 7. Verification runs with the final code

| Run | Result |
|---|---|
| SSS suite (`pytest tests`) | **[verified]** 154 passed (`verification/sss_tests_h2.log`) |
| SSS suite with `SSS_VERIFY_FAST=1` | **[verified]** 154 passed (`verification/sss_tests_h2_verify_fast.log`) |
| Synthetic runner determinism and job/in-memory identity | **[verified]** both byte-identical, 197 files OK (`verification/hist_eval_synthetic_h2.log`) |
| Revised-breakout regression 64, revised-breakout suite 133, C2 reproduction 497/497 | `verification/*_h2.log` (strategy files unchanged since) |
| `verify_frozen.py` | **[verified]** every manifest mismatch=0; RESULT FAIL only on the by-design isolation check, as at H1 (`verification/verify_frozen_h2.log`) |
| `verify_frozen_record`, `verify_dependencies` | 26 files verified, configuration equals C2; 47 dependency files identical to f7e822d |

## 8. Self-review

- **Bottlenecks addressed?** Yes:
  - per-job memory is cut by 53–60% at full scale;
  - results no longer accumulate across jobs;
  - there is no `Pool.map` hang;
  - completed work survives kills and restarts.
- **Unnecessary complexity?** Some items were deliberately left out: intra-job checkpoints, a database, a job
  queue service and parallelism within a job. The remaining pieces each answer a measured failure or a stated
  requirement.
- **Could trading behaviour change?** Not through this code. The engine files are untouched, the wrappers
  only redirect storage, every guard aborts rather than altering behaviour, and the output is byte-identical
  at 40, 60 and 160 sessions and for two full-scale jobs.
- **Simpler and more reliable than before?** Each job is an independent process with an atomic result, so a
  failure costs one job, not the whole evaluation.
- **Protected against memory exhaustion and restarts?** Memory: bounded per job, with admission and
  preemption. Restarts: the operator runs `resume` (§9).
- **Flaws corrected during self-review:**
  - surviving jobs could have raced a resume; fixed with PDEATHSIG, an orchestrator lock and per-job locks;
  - a full stderr pipe could block a job;
  - manifest serialization had to match `provenance.json`;
  - `job.json` was not sealed by the attempt log;
  - `sync` would have committed the 1 GB `runs/` copies twice;
  - lock directories were left untracked;
  - `run_job` left its wrappers installed after the job, which was harmless in a job subprocess but caught
    when 3 scenario tests failed after an in-process test; the wrappers are now removed in `finally`, and the
    test asserts the restoration.

## 9. Remaining limitations

- **[estimate]** Real-data runtime, memory and storage are inferred from synthetic data and the failed
  attempts; they are not measured. Synthetic density differs from real markets.
- Recovery after a container restart is manual. The operator runs `hist_jobs resume` and `sync`; nothing
  restarts automatically.
- Committed storage of about 2–3 GB (estimated) enlarges the repository. Pushes are split by syncing after
  each batch.
- A job interrupted mid-run restarts from its beginning. Interrupted primary jobs would lose up to about
  1–3 h each (estimate).
- The equivalence assertions are sampled (H1 limitation, unchanged).
