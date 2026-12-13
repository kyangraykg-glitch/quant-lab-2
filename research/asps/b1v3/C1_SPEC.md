# B1 V3 Configuration 1: frozen rules and criteria (before outcomes)

**Basis**
- Owner directive: "B1 V3 — Evaluation Authorization and Entry-Quality Direction". Configuration 1 is authorized once.
- Proposal: `RESTORATION_REVIEW.md` (`914f9ab`) §2, §5 and §6.
- The later directive "Independent External Audit Amendment" requires C1 to be completed unchanged.

**Scope**
- SPY/QQQ 2016–2021 development data, reserved-session masks.
- Long breakouts only; continuation suspended.
- Corrected execution, stressed costs, three-session hold.
- Portfolio: 1 position per instrument, 2 in total.
- Single run; no sweeps.

## Configuration
| Arm | Entries | Management |
|---|---|---|
| **BASE** (A0 × R3) | `b1v2.intents_a` (original A0) | `rev.managed("R3")` as frozen at 560a421 |
| **C1** (C1 × R3) | `rev2.intents(..., keep_consolidation_gate=False)`: the A0 gates without the 15m EMA-classifier `st15 == consolidation` rejection | identical to BASE |

**C1 keeps every other A0 requirement:**
- the 1H combined structure-and-EMA rejection;
- EMA warm-up;
- 15m EMA5 > EMA9;
- the EMA20 displacement of ≥ 0.5 ATR15;
- extension ≤ 0.5 ATR;
- candle acceptance;
- the capped plan and the room rule;
- the original initial stop.

**Outcome-blind effect:** 34 new opportunities, and 4 A0 opportunities whose first intent moves to an earlier row. Both are included.

**R3 is unchanged.** No financial-floor stop, no EMA exit.

**Benchmarks, preserved:** the committed A0 × R1 and A0 × R0 ledgers in `evidence/revisions/`, reported side by side.

## Verification (before any comparison is used)
- `rev2.intents(..., True)` reproduces `b1v2.intents_a` exactly (`test_rev2.py`).
- BASE reproduces the committed `evidence/revisions/R3_{setup,portfolio}_trades.csv.gz` on instrument, opp, t, e, xi, fill, exit, why, R. If it does not, the run stops.
- Stop-event audits, as for the last cycle:
  - stop below the event-minute low;
  - stop strictly tighter;
  - protected net R > 0 after TP1, increasing after TP2;
  - portions sum to 1.
- Perturbation of the bars after t₀, **regenerating** the 15m fractals and 5m swings: the selected references must be unchanged (40 sampled events).
- Reserved sessions, duplicates, latency and fill ≤ limit.

## Trade attribution (C1 against BASE, each book)
| Class | Definition |
|---|---|
| **unchanged** | same (instrument, opp, entry minute) |
| **moved** | same opportunity, different entry minute; reported with the entry-time difference |
| **new** | opportunity absent from BASE |
| **lost** | BASE trade absent from C1, e.g. through portfolio capacity |

Every class is reported with net R, profitable %, by year and instrument, and MFE/MAE.

## Frozen selection criteria
**Retain C1 only if all of the following hold.**

Setup book, C1 vs BASE:
1. `phase1.weekly_diff` class is "supported" or "directionally supported" (week-block bootstrap, 2,000 resamples, seed 7).
2. Realized maximum drawdown is not deeper.
3. The number of positive years is not fewer.
4. The profitable-trade percentage is not lower.
5. The C1-only trades (new + moved, setup book) have aggregate net R > 0.

Portfolio book, C1 vs BASE: **no material deterioration**, defined as all of:
6. Δ net R ≥ 0.
7. Realized maximum drawdown no more than 1.0R deeper.
8. The number of positive years not fewer.
9. The profitable-trade percentage not more than 1.0 percentage point lower.

**Otherwise** C1 is rejected and A0 entries are kept.

**Governance**
- Nothing is promoted. The result is in-sample on development data and is not validation: 7 of the admitted trades were observed in the previous cycle.
- No other configuration is run.
