# SSS C2 historical evaluation — execution attempts (H1 authorization of 2026-12-11)

Authorization: Kyan Gray, 2026-12-11, recorded at commit d268301 (`hist/protocol.json` → `authorization`).
Command (all attempts, credential-free `env -i PATH HOME=<scratch>`):

```
python -W ignore -m sss.hist_eval --historical research/asps/sss_v1/evidence/hist_c2 \
    --dev research/asps/dev --authorized-by "Kyan Gray" --workers N
```

Every attempt passed the full preflight (authorization identity, frozen record of 25 files, 47 dependency
files identical to f7e822d, reserved list pinned and identical to both records, zero credential-like
variables, benchmark checksums, 18 DEV input files with the exact file set). `provenance.json` is
byte-identical across all four attempts.

| # | Start (UTC) | End (UTC) | Workers | Outcome | Cause |
|---|---|---|---|---|---|
| 1 | 2026-12-11 20:54:19 | 2026-12-11 22:56 | 4 | stopped by Claude after a worker was lost | container memory limit killed worker 1985 at 3.9 GB RSS (4 × ~3.9 GB > ~15 GB); `multiprocessing.Pool.map` never returns once a task is lost, so the run could not finish |
| 2 | 2026-12-11 22:56:27 | 2026-12-12 00:24 | 2 | stopped by Claude after a worker was lost | memory limit killed worker 2458 at 7.7 GB RSS; same `Pool.map` hang |
| 3 | 2026-12-12 00:24 | ~2026-12-12 01:28 | 1 | lost | container restart (uptime 0 at 01:29); last memory sample 01:28:45, 5.35 GB; no OOM |
| 4 | 2026-12-12 01:29:49 | 2026-12-12 02:18:39 | 1 | **intentionally terminated at the owner's request** (SIGTERM, process exited within the wait; no worker or evaluation process remained) | owner instruction; last memory sample 02:18:29, 4.61 GB |

Results produced or accessed: **none**. The runner writes ledgers, criteria, summaries and charts only
after all 16 runs return (`run_pipeline` → `execute` → writing loop). Each attempt left only
`protocol.json` and `provenance.json` (the preflight record; no performance content). Stdout/stderr logs are
empty. No run result was held in a readable form, inspected, compared or discarded; no relaunch was
motivated by any outcome.

Relaunch disclosure: attempts 2–4 were relaunched by Claude after infrastructure failures, with the worker
count reduced (4 → 2 → 1) to fit memory. The worker count is an execution parameter that does not affect
results (each run is computed independently); it departs from the `runtime.workers: 4` note in the
protocol. On 2026-12-12 the owner suspended the authorization; no fifth attempt is to be launched
(`hist/protocol.json` → `authorization_suspension`, `historical_evaluation_authorized: false`; the guard now
refuses).

Files per attempt (`attemptN/`): `hist_c2_partial/` (protocol.json, provenance.json as written by the
runner), start time, run log (empty), kill/termination time, kernel OOM lines (1, 2), process listing (1),
monitor output (2), per-minute RSS trace (3, 4), cause note (3), the pre-execution preflight log (1).
