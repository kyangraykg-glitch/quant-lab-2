# HTC-A prospective paper observation: protocol (prepared, not started)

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
- refusal until approved;
- freeze verification.

## Decisions needed before the runner can start

`paper_observation.json` stays `"approved": false` until both decisions are made.

1. **Warm-up from holdout bars.** Recognition needs prior history: daily fractals, ATR and the swing structure back to the last confirmed high. The proposed warm-up starts on 2026-07-01, inside the 2025–2026 final holdout. The proposal is that the script uses those bars for recognition state only: no warm-up signal, trade or outcome is recorded or printed, and the holdout test remains defined on 2025–2026 trades. The alternative is to run the holdout evaluation first. The low trade count (about 12 trades) argues against that.
2. **Data allocation.** The observation bars (SPY/QQQ 30m SIP raw, from the warm-up start onwards) need an allocation record and a gate extension, committed before any request. The Basic plan covers this at no additional cost. Nothing has been requested.
