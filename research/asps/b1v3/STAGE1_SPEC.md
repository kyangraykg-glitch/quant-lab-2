# Revised B1 V3 Stage 1: paired continuation management evaluation (frozen before outcomes)

## Fills (identical in every model)

The 40 Setup B fills of Revised B1 V2: `research/asps/b1v2/evidence/run/primary/B_setup/trades.csv.gz`. Its content sha256 is recorded in `stage1_spec.json`.

For every model, these stay unchanged:
- entry minute `e` and fill;
- stop, ρ (`risk`) and target;
- instrument, decision time and session.

No new entries are made, no fills are removed, and nothing is re-sized.

## Models

All three models call the frozen `execution_foundation/model.evaluate_exit` unchanged. Its frozen mechanics:
- **Stop:** minute low, executed at the stop − $0.02. A gap through the stop at the open exits at the open − $0.02.
- **Target:** filled only on a trade-through of the target + $0.01, at the target. A gap above it fills at the target.
- **Unresolved order within a minute:** the stop takes priority.
- **Deadline:** 5 minutes before the close of the 3rd session.

The models differ only in the array of 15m signals that the function reads as its discretionary exit (`X["cx"]["al15"]`). It exits at the first −1 signal after the fill, at the open of the minute that is 1 minute after that 15m close, less $0.02.

| Model | Discretionary exit signal | Exits possible |
|---|---|---|
| **M0** (original) | Frozen `al15` (first opposing 15m EMA alignment) | stop, stop gap, target, target gap, EMA, deadline |
| **M1** | None (all 0) | stop, stop gap, target, target gap, deadline |
| **M2** | −1 exactly at the 15m bar whose close equals the close of a 1H bar at which the bullish 1H protected structure is invalidated (below) | stop, stop gap, target, target gap, **1H protected invalidation**, deadline |

**Validation gate.** M0 must reproduce the V2 ledger's `xi`, `exit` and `why` for all 40 trades exactly. If it does not, Stage 1 stops.

## 1H protected structure (M2): reused audited primitive, no new definition

**Primitive.** `sss_v1/sss/structure.track`, imported unchanged. This primitive was audited through SSS C1/C2/H2. Per completed 1H bar, in order:
1. Invalidation of the current protected reference: a 1H **close strictly through** it, with tick-tolerant `lt`. No buffer; a wick is not invalidation.
2. Break of the latest swing confirmed strictly before this close.
3. Replacement by the latest opposite swing of the advancing leg that has not been closed through.

Invalidation is processed before replacement.

**Inputs.** B1's own 1H bars and B1's own frozen 1H major swings (`X["raw"]["major"]`), mapped as:

| Swing field | Source |
|---|---|
| `side` | `type` |
| `price` | `price` |
| `ext_idx` | `ext_idx` (index into the 1H bars) |
| `avail_ns` | `c` (confirmation time) |
| `id` | row index |

These come from the Lab 5 S2 ATR zigzag, k = 2.0, the same detector and k that SSS uses for its 1H swings. B1 already uses them for its 1H state and trendlines.

**Relevant protected structure.** The bullish (d = +1) protection intact at each completed 1H close after the fill, including any protection assigned during the trade. The exit event is that tracker's `protection_invalidated` transition for d = +1 at a 1H close later than the fill minute. If no bullish protection exists, nothing can be invalidated, and the trade continues under its stop, target and deadline.

**Causality.** The tracker uses only completed 1H closes and swings confirmed by their `c` time. The run also checks prefix invariance of the tracker on real data, at three cut points per instrument.

**Execution.** 1H closes coincide with 15m closes (verified: every 1H bar end is a 15m bar end), so the frozen exit path applies exactly. The exit is at the open of the minute 1 minute after that 1H close, less $0.02. The stop and target stay executable every minute, before and after that close.

**Recorded, not used for decisions.** For each trade: whether bullish protection existed at the entry, its price, and its distance from the stop in ATR.

## Metrics (directive §14, as applicable to identical fills)

**For each model**
- Win rate; gross, base ($0.02) and stressed ($0.04) expectancy; profit factor; total net R.
- Average winner and loser; realized reward/risk; break-even win rate.
- Realized and marked drawdown, its duration and recovery (`run.summarize`).
- Consecutive losses; week-block CI.
- Exit distribution; holding duration; same-session vs overnight results; overnight gap R; deadline exits.
- MFE and MAE recomputed over each model's own holding window.
- By year and by instrument.

**Paired comparisons**
- Δ net R for M1 − M0, M2 − M0 and M2 − M1, with week-block bootstrap 95% CIs (2,000 resamples, seed 7, grouped by the entry week).
- Trade-level transitions: which outcome each M0 trade becomes under M1 and M2.

**Reconciliation**
- For each of the 17 M0 EMA-exited trades: exits under M1 and M2, R, hold, MFE and MAE, `al15` at the decision, 1H protection at entry.
- Whether the target, stop or deadline was reached later.

**Stop quality**
- Stop-outs under M1 / M2 that later regained the target price within the original deadline window. This is ex-post path information, labelled as such.

**Capacity**
- The number of overlapping same-instrument holds, and the moments with more than 2 concurrent positions, under each model's holding windows.
- Fills stay identical. This is a diagnostic for the portfolio book only.

## Interpretation fixed in advance (no promotion)

**Removing the 15m EMA exit**
- **Supported** if Δ(M1 − M0) or Δ(M2 − M0) > 0 with CI lower bound > 0.
- **Directionally supported** if Δ > 0 and the CI includes 0.
- **Not supported** if Δ ≤ 0.

**Choosing M2 over M1**
- M2 stays the proposed thesis management unless it is worse than M1 with its CI upper bound < 0.
- If M2 and M1 are indistinguishable, the simpler M1 is noted as an equally supported alternative for review.

Stage 1 changes only the exits of 40 trades. Whatever the result, no strategy is promoted, and Setup A is not included. After Stage 1: stop for independent review.
