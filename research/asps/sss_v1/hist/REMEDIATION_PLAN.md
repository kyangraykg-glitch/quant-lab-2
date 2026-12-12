# SSS C2 historical evaluation — computational remediation plan (for review; not implemented)

> **H2 status note (2026-12-12, added; the plan below is preserved as reviewed).** The owner approved the
> direction with requirements. It is now implemented as H2: job isolation, atomic job checkpoints with sealed
> completion records, streaming events, guarded zone eviction, memory-aware scheduling and durable storage.
> Intra-job checkpointing was not implemented, as justified in `hist/H2_VERIFICATION.md` §2. Evidence:
> `hist/H2_VERIFICATION.md`. Historical execution remains suspended.

Status: proposal only. Nothing below has been implemented. The strategy, configuration
(`config/sss_v1.json`, sha256 `9839e552…c9ec7`), data boundaries, reserved-session policy, the 16 runs and
the ten criteria are unchanged and out of scope. The execution authorization is suspended
(`hist/protocol.json` → `authorization_suspension`). All measurements below come from synthetic worlds
(`hist_eval.synthetic_markets`, no market data) and from the memory traces of the four failed attempts
(`hist/attempts/`).

## 1. Findings

### F1. The runner cannot finish in this container, whatever the worker count

`execute()` keeps all 16 run results in memory: in-process with 1 worker, or pickled back to the parent
from `Pool.map`. Nothing is written until all 16 have returned. Each result carries the full `events`
and `decisions` lists. So memory accumulates across runs, a single lost process loses all completed work,
and a restart after a crash starts from zero.

`multiprocessing.Pool.map` never returns once a worker is killed. The pool replaces the worker, but the
lost task's result never arrives. Attempts 1 and 2 hung this way.

### F2. Per-run memory is dominated by one ledger that grows quadratically

Synthetic, SPY+QQQ, portfolio_M1, contextual:

| Sessions | Run time (s) | Peak RSS (MB) | Events | Decisions | Inventory zone-cache entries |
|---|---|---|---|---|---|
| 40 | 1.5 | 252 | 7,542 | 1,880 | 1,406 |
| 80 | 4.6 | 303 | 30,906 | 4,875 | 2,941 |
| 160 | 17.6 | 430 | 122,378 | 11,508 | 6,072 |
| 320 | 70.0 | 697 | 359,551 | 23,601 | — |
| 1512 (≈6 years) | 1,870 | 3,472 | 3,296,760 | 128,175 | 58,402 |

- **Events (`Engine.events`): about 78% of events are `failed_crossing`.** For a consumed breakout lineage
  whose boundary is lost, `_update_end` emits `failed_crossing` on every later bar that closes below the
  edge (`engine.py:257–266`). The lineage stays in the active/consumed set for good, so the event count
  grows superlinearly. This is recorded behaviour of the frozen engine and must stay identical in the
  events ledger.
- **Inventory zone cache (`references.py:82–108`).** The zone list of every bar is retained for the whole
  run: about 75 MB at 160 sessions for two instruments, growing linearly. The cache also guards a side
  effect: `_log` writes the zone-version lineage exactly once per bar, so it is not a pure memo.
  Instrumentation at 320 sessions shows every `zones(j)` call was made at the current bar (68,079 calls,
  lag 0).
- **Decisions rows** carry stringified `plan_log`, `alternatives`, `warning` and `warning_history`. They
  grow roughly linearly: 24 MB pickled at 160 sessions.
- **Ledger writing** builds a full pandas DataFrame per ledger (`run_pipeline`), which roughly doubles the
  peak at write time.
- **Real-data traces.** One single-worker run reached 4.6 GB after 48 minutes and 5.35 GB after 64
  minutes, still inside the first run. In the multi-worker attempts, workers were killed at 3.9 GB and
  7.7 GB.

### F3. CPU time grows quadratically with history length

Doubling the sessions multiplies run time by about 4. Hot paths at 160 sessions (cProfile, 41 s total):

- `plan.Destinations.choose` / `make_plan`: 19 s. It iterates every own-side swing ever published, plus
  zones and protected references, on every plan, and calls `rejection_then_advance` about 1.3 million
  times.
- Tick comparison helpers (`types.lt`/`ge`/`gt`/`ticks`): about 30 million calls, ~13 s.
- `engine.breakout_stop`: 4.7 s.
- `_update_end` over the growing set of consumed lineages.

Real data is denser than the synthetic worlds. In attempts 3 and 4, the first run had not finished after
48–64 minutes on one core.

### F4. The environment

- 4 cores.
- About 15 GB memory cgroup, with no swap. OOM kills were recorded at a 4 × 3.9 GB total.
- About 59 GB free disk.
- No paid infrastructure.
- The container can restart without warning. The one observed restart, at 01:28 UTC, killed every process
  but kept the working tree and the scratch directory.
- Background tool monitors are limited to 2 hours and do not survive restarts.

### F5. Output size

At full scale the events ledger reaches millions of rows per run, across 16 runs. GitHub refuses files
over 100 MB, so the committed evidence needs a policy for large ledgers (§3.6).

## 2. Recommended solution

A **job-isolated, resumable, sealed runner** with **bounded-memory sinks**. It is implemented in the
runner layer only (`hist_eval` / `hist_data` plus a new job module). It does not modify the frozen strategy
modules (`engine`, `plan`, `references`, `book`, `execution`, `perception`, `structure`, `types`), and every
infrastructure change is proven byte-identical to the frozen runner.

### 2.1 Job isolation and checkpointing at job granularity (primary)

- **Fixed job list.** The 16 job IDs come from `protocol.json` (`jobs(groups)`, unchanged order). They are
  written once to `jobs/MANIFEST.json`, with the frozen-record sha, dependency-record sha, input sha256s
  and `PYTHONHASHSEED=0`.
- **One fresh subprocess per job.** The command is `python -I -m sss.hist_job <job_id>`. Its outputs (raw
  ledgers, reach, equivalence counters) are written to `jobs/<id>.tmp/`. They are then fsynced and moved
  into place with an atomic rename to `jobs/<id>/`, together with `job.json`, which records the sha256 of
  every artifact, the code and input fingerprints, the start and end times, peak RSS and the exit status.
  A job is complete only once that rename has happened.
- **Orchestrator.** It replaces `Pool.map`. It runs pending jobs with `subprocess.Popen` under a memory
  budget, using the measured per-job peak and a 1–3 job concurrency limit. It checks each exit code. A
  killed job leaves only a `.tmp` folder, which is removed and recomputed; since the computation is
  deterministic, nothing is lost or selected. Every start, finish, failure and resume is appended to
  `jobs/ATTEMPTS.jsonl`.
- **Resume.** `--resume` re-verifies the fingerprints of the manifest and of every completed job, then runs
  only the missing jobs. A completed job is never recomputed in normal operation. It may be recomputed
  only in a verification mode that requires a byte-identical result; a mismatch is a hard failure, with
  both copies kept.

### 2.2 Restart recovery

- The orchestrator is the only long-lived process and is idempotent. After a container restart it is
  started again with `--resume`.
- Resumption after an infrastructure failure must be defined in the protocol as continuation of the same
  single authorized execution, not a new attempt. That needs the owner's written approval with the new
  authorization.
- Completed jobs survive on disk, as observed. Optionally, completed job folders can be committed as
  encrypted-at-rest or sealed archives (§3.6), so that a full container replacement loses at most the jobs
  in flight.
- **Optional intra-job checkpoints**, only if a job still takes over about 60–90 minutes after §2.3–2.4.
  These would pickle the engine, shared and book state at session boundaries every N sessions, with market
  arrays excluded and re-linked by `persistent_id`. This is more intricate: Python objects with sets are
  involved, and `PYTHONHASHSEED=0` must be pinned. It is only acceptable with the resume-equivalence tests
  in §4.

### 2.3 Memory-efficient processing (no change to recorded behaviour)

- **Event spill sink.** Before `book.run`, a runner-level wrapper replaces each engine's `events` list with
  an append-only list-like object. This uses the same technique as the H1 equivalence wrappers; no
  engine file is edited. The object writes fixed-size chunks (for example 100,000 events) to disk in
  emission order. The engine only ever calls `append` on `self.events` (`engine.py:62,137`), and
  `book.run` reads it once at the end, so this is behaviour-neutral. The events ledger is then assembled
  by streaming the chunks.
- **Zone-cache eviction with a fail-loud guard.** A runner-level wrapper of `Inventory.zones` keeps entries
  only for bars at or after the current step's bar minus K (K=1 by default; observed lag 0). If a call ever
  asks for an evicted bar, the run aborts. It never silently recomputes, because recomputing would repeat
  the `_log` side effect. Exactness is guaranteed by construction, or the job fails visibly.
- **Streaming ledger writers.** Ledgers are written in chunks with the same CSV formatting and column order,
  so there is no full-ledger DataFrame. Derived ledgers (`rejections`, `cancellations`,
  `authorization_history`) are produced in the same streaming pass.
- **Small aggregation.** The aggregation step loads only trades, orders and the small ledgers it needs for
  criteria, diagnostics and charts. It does not load events.
- **Decisions.** These grow linearly and are left in memory initially. If measurement shows a need, they get
  a spill sink at the `book.run` call site, which requires a one-line, default-off change to the frozen
  `book.py` and its own equivalence proof.

### 2.4 Runtime without changing trading behaviour

1. **Parallelism under the memory bound.** Once §2.3 caps a job at a few GB, 3 concurrent jobs fit on the 4
   cores, leaving one core for the orchestrator and I/O. This gives about 3× throughput.
2. **Drop sampled equivalence wrappers.** They currently add about 15% during the run. The proposal replaces
   them with the full offline proofs in §4; sampled assertions remain available for a verification job.
3. **Optional exact accelerations, each a separate reviewed change with its own proof:**
   - incremental, sorted own-side swing arrays in `Destinations.barriers`, with the same order and content;
   - vectorized tick comparisons in `choose`, with the same tick and epsilon semantics as `types.lt`/`ge`;
   - memoized `rejection_then_advance` keyed per barrier, extending the existing memo.

   These touch frozen modules. They are proposed only if §2.1–2.3 plus parallelism do not bring the full
   execution under about 24 hours.

### 2.5 Preventing missing, duplicated or selectively discarded jobs

- The job set is fixed in the manifest before any job runs. Aggregation refuses unless:
  - exactly the 16 manifest IDs are present, each exactly once;
  - every artifact hash matches its `job.json`;
  - all fingerprints are equal.
- `ATTEMPTS.jsonl` is append-only. Each entry is hash-chained to the previous one, so deleting or editing
  history is detectable. Failures are recorded, never removed.
- **Sealing.** Until aggregation, nothing reads performance values. The orchestrator and job logs contain
  only IDs, durations, RSS, exit codes and hashes; job folders contain raw ledgers but no summary,
  criteria or report. Aggregation runs once, automatically, when all 16 jobs are complete, and its output
  is committed whatever it shows.
- **No reruns of completed jobs**, except the byte-identical verification mode. No job can be dropped:
  aggregation needs all 16.

## 3. Estimated resource requirements

Based on synthetic scaling and the attempt traces; to be confirmed by the full-scale synthetic dry run in
§4 (V8).

| Item | Estimate |
|---|---|
| Peak memory per job, with sinks and eviction | about 1–3 GB (engine and lineage state, decisions, 1-minute arrays); without them, more than 8 GB on real data |
| Concurrent jobs | 3, within about 15 GB with margin |
| CPU per job (real data, current code) | synthetic 6-year job 31 min; real data at least about 2× (first real job unfinished at 64 min), so roughly 1–3 h on one core (§5) |
| Total wall time, 16 jobs at 3-way concurrency | about 6–16 h (16–48 core-hours) without the §2.4.3 accelerations; confirmed by V8 |
| Disk | events ledger likely hundreds of MB to a few GB compressed across 16 runs; well within 59 GB free |
| Paid infrastructure | none |

### 3.6 Durable storage of evidence

Ledgers under 50 MB per file are committed as before. Larger ledgers are split into deterministic,
numbered chunks under 50 MB, each listed in `SHA256SUMS`. If the total is too large for the repository,
only their sha256 and row counts are committed, with the files kept on local disk. That last option is
weaker, because the files are lost if the container is replaced, so it needs the owner's decision.

## 4. Implementation plan and verification requirements

### Implementation plan

1. Write `hist/REMEDIATION_PROTOCOL` additions: the job manifest, resume semantics, the sealing rule and the
   resume-is-not-a-new-attempt definition. These need the owner's approval.
2. Write the job module and orchestrator: manifest, atomic job outputs, `ATTEMPTS.jsonl`, resume and
   memory-budgeted concurrency. This is in the runner layer only.
3. Write the event spill sink and the zone-cache eviction guard as runner-level wrappers, plus the
   streaming writers.
4. Run the verification suite V1–V9.
5. Re-freeze: a new frozen record and dependency record, keeping the existing records in git history; a
   ledger row; commit.
6. A new written authorization from the owner, then execute.

### Verification requirements (all on synthetic data, no market data)

- **V1, end-to-end equivalence.** For at least 3 seeds and lengths of 60, 160 and 320 sessions, every
  ledger, `summary.json`, `criteria.json`, the chart manifest and `REPORT.md` from the new runner must be
  byte-identical to the frozen runner at d268301.
- **V2, resume equivalence.** Send SIGKILL to jobs and the orchestrator at at least 10 random points,
  including during a write and during a rename. The resumed output must be byte-identical to an
  uninterrupted run, and no `.tmp` folder may be promoted.
- **V3, concurrency invariance.** One and three concurrent jobs must give byte-identical outputs.
- **V4, eviction guard.** The access-to-evicted counter must be 0 on all V1 runs. A unit test must show that
  such an access aborts.
- **V5, sink equivalence.** The events ledger sha256 must be identical with and without the sink, and the
  emission order preserved.
- **V6, manifest integrity.** Aggregation must refuse a missing job, a duplicated job, an extra job, a
  tampered artifact, a fingerprint mismatch or an edited `ATTEMPTS.jsonl`. A completed job's rerun must be
  refused, or must match byte for byte in verification mode.
- **V7, existing suites.** 143 SSS tests (also with `SSS_VERIFY_FAST=1`), 64 regression tests, 133
  revised-breakout tests, `verify_frozen` (mismatch=0), the C2 reproduction (497/497) and the H1 synthetic
  runner (byte-identical) must all still pass.
- **V8, full-scale dry run.** On synthetic worlds of 1512 sessions × 3 instruments, run all 16 jobs through
  the new runner with a forced restart mid-run. This measures peak RSS, per-job time and total wall time,
  and confirms recovery at scale.
- **V9, guards.** The suspended authorization must still refuse. The new runner must refuse without a new
  authorization and must keep every H1 integrity check.

## 5. Full-scale synthetic measurement (≈6 years, one job)

Single portfolio_M1 job, contextual interpretation, SPY+QQQ synthetic worlds of 1512 sessions (39,168
15-minute bars per instrument), current frozen code, one core, no market data:

| Run time | Peak RSS | Events | Decisions | Orders | Trades | Zone-cache entries |
|---|---|---|---|---|---|---|
| 1,870 s (31 min) | 3.47 GB | 3,296,760 | 128,175 | 1,402 | 207 | 58,402 |

From 320 to 1512 sessions (×4.7), run time grows ×26.7 (exponent ≈2.1), events ×9.2 (≈1.4) and decisions
×5.4. Real data is heavier than the synthetic world. In attempts 3 and 4 the first real job had not
finished after 64 minutes and was already at 5.35 GB, so a real job is at least about 2× the synthetic
cost: roughly 1–3 hours and 6–12 GB peak in the current form. With 16 such jobs held together in one
process, as the frozen runner does, an out-of-memory failure is certain.

Implications for §3:
- The total is roughly 16–48 core-hours of CPU, which is about 6–16 hours of wall time at 3-way
  concurrency.
- Bounding memory (§2.3) is the precondition for any parallelism.
- At 1–3 hours per job, job-level checkpointing loses at most the jobs in flight on a restart.
- Intra-job checkpoints (§2.2, optional) become worthwhile if a container restart every few hours is
  typical.
