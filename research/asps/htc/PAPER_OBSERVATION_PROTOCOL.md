# HTC-A prospective paper observation: protocol (approved 2026-12-20; first run after 2027-01-04)

## Owner decision, 2026-12-20

- HTC management A is the leading frozen swing-continuation candidate.
- Its classification is **PROMISING**. It has not been independently validated.
- The 65–75% win rate stays the preferred objective. HTC's win rate of about 50% is accepted for continued observation, given its expectancy, profit factor and drawdown.
- No rule changes and no optimisation.
- Strategy development continues while observation runs.

## Frozen candidate

The candidate is HTC v1 V30 recognition, entry and initial stop, with management A (`htc.simulate`), on SPY and QQQ. The code is frozen at `aad73ba` (`htc2_freeze.sha256`). The runner checks `htc.py` against that checksum on every run and refuses to run if it differs.

## Bar-source consistency (completed)

The question was whether 30-minute bars built from 1-minute SIP data are equivalent to Alpaca's native 30-minute SIP bars. The comparison used 2016–2021 for SPY and QQQ (`bar_source_check.py`, `evidence/bar_source_check/`).

The two sources are **identical**:

| Level | SPY | QQQ |
|---|---|---|
| Regular-session 30m bars matched | 19,571 of 19,571 | 19,570 of 19,570 |
| OHLC difference | 0 | 0 |
| Daily closes and ATR | identical | identical |

- **Recognition:** the same 54 signals, with identical status counts.
- **Execution:** the same 44 trades, with identical exit reasons and R values. The portfolio book is identical: 41 trades, +0.652R.

The construction used for the 2022–2024 reference run is therefore consistent with development, and so is any observation runner that builds bars from minute data.

## Observation design

| Item | Rule |
|---|---|
| Start | first session on or after 2027-01-04 (after the 2025–2026 final holdout) |
| Counted trades | V30 signals whose trigger session is on or after the start |
| Management | A, unchanged; stressed and base costs as frozen; no dividend credit |
| Ledger | `evidence/paper/observations.csv`, append-only; a closed trade may never change; `run_log.jsonl` holds each run's ledger hash |
| Cadence | after each session close, on the bars available up to then |
| Target | 30 closed trades (about 4 years at the historical rate of 7 a year), then owner review; nothing is changed earlier |
| Interim reporting | counts and closed-trade R only; no rule changes, no early stop for performance |
| Orders | none; paper only |

Tests: `test_paper_observe.py` (6 tests) covers:
- the window guard;
- append-only merging;
- the integrity stop when a closed trade or a fixed field changes;
- refusal of any as-of date before the observation start;
- freeze verification.

## Approval and data allocation (2026-12-20)

**What was approved.** The owner approved the paper-observation allocation at zero additional cost, including restricted warm-up access solely for initialising frozen recognition state. HTC-A is not modified.

**Allocation.** The allocation is `data_expansion/allocation_amendment_2.json`, checksum in `allocation_amendment_2.sha256`. It was committed before any request.
- The gate (`gate.check_paper_bars`, 1 test) allows only SPY and QQQ, 30Min raw SIP bars, starting from 2026-07-01.
- It refuses any request before the close of 2027-01-04.
- It refuses any end time later than the request time minus 16 minutes.
- The allocation expires on 2031-12-31.

**Fetcher.** `data_expansion/fetch_paper.py` fetches incrementally and writes one file per request to the gitignored cache. It never overwrites a file and never prints bars or credentials.

**Runner.** `paper_observe.py` refuses any as-of date before the observation start.

## Warm-up exposure (documented)

| Item | Value |
|---|---|
| Holdout bars accessed | SPY and QQQ 30m raw, 2026-07-01 to 2026-12-31 (about 125 sessions each) |
| Holdout bars never requested | 2025-01-01 to 2026-06-30, and every other instrument |
| Who reads them | `paper_observe.py` only, to build daily ATR, fractals and swing structure for frozen HTC-A recognition |
| What is never produced from them | any recorded, printed, charted or evaluated bar, signal, trade or outcome; warm-up signals are filtered out before any trade is simulated |
| Residual exposure | observation trades can reference levels formed during the warm-up (for example H, or a correction low). This is inherent in initialising recognition. |
| Holdout status | the 2025–2026 holdout evaluation stays defined on 2025–2026 trades. Its outcomes remain unread. The second half of 2026 for SPY and QQQ is recorded as *bars processed by script for warm-up, outcomes unread*. |

## Operation

Run after each session close, from 2027-01-04 onwards:

```
cd research/asps/data_expansion && python fetch_paper.py     # Alpaca keys from the environment, never printed
cd ../htc && python paper_observe.py YYYY-MM-DD              # as-of session
```
