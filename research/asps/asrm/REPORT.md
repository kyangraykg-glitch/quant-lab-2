# ASRM: outcome-blind feasibility report (2016–2021 SPY/QQQ development data)

**Result: stopped at feasibility.** There are 8 distinct qualified opportunities (SPY 3, QQQ 5), against ≥ 100 required (≥ 25 per ETF). As the pre-registration requires, no profitability, random benchmark or 2022–2024 reference was computed. No arrival, fill, exit, MFE/MAE or P&L was evaluated, and the configuration was not modified.

- Pre-registration: commit 503b54a (spec `freeze.json`, `asrm.py`, tests, prefix check, `feasibility.py`, `run_asrm.py`). It was committed before any count.
- Evidence: `evidence/feasibility/`. It contains `feasibility.json`, `interactions.csv.gz` (every interaction on both sides, with its lifecycle and diagnostics), `qualified.csv`, `prefix_invariance.txt` and `charts/`.
- One reporting-only fix was made after the pre-registration commit. `feasibility.py` cast float indices (from the DataFrame round-trip) to int in its `verify` and `chart` helpers. Recognition, context and plan code are unchanged; the `asrm.py` hash is recorded in `feasibility.json`.

## Lifecycle and attrition (bullish)

| Stage | Count |
|---|---|
| Interactions (armed approach into a significant support area) | 1,853 (SPY 936, QQQ 917) |
| …ended by a close through the area (lo − 0.25 ATR) | 1,329 (72%); median 1 bar after the start |
| …ended at the session's last bar | 373 |
| Interactions whose extreme became a confirmed 15m fractal low | 587 |
| Structural recovery (close above the local lower high) = decision | 151 |
| Context eligible | 68 |
| Ready (eligible session, 09:45–15:30, final 60 minutes) | 41 |
| **Qualified (plan passed)** | **8** |

Areas: 999 distinct frozen bullish areas. Strength 2 accounts for 734 interactions, strength ≥ 3 for 1,119. Reference kinds inside the areas: 1H low 1,718, 4H low 903, PDL 535, PWL 334.

There were no interactions ending for lack of a lower high (0). The bearish mirror, recognised only, had 2,599 interactions and 244 recoveries.

Rejection reasons among the 151 decisions:

| Reason | Count |
|---|---|
| Opposing 1H trend | 38 |
| Transition area strength < 3 | 32 |
| Planned risk > 2.5 ATR | 27 |
| Outside decision window or final 60 minutes | 15 |
| Ineligible (reserved) session | 12 |
| Area not at the defended range boundary | 7 |
| 1H and 4H both opposing | 4 |
| Cost ≥ 10% of ρ | 3 |
| No positive target distance | 2 |
| 4H strongly opposing | 2 |
| Target < 0.5R | 1 |

Contexts of the decisions:

| Context | Eligible | Rejected |
|---|---|---|
| Trend | 17 | 0 |
| Range | 9 | 7 (area not at the boundary) |
| Transition | 42 | 32 (strength < 3) |
| Excluded | – | 44 |

Qualified opportunities by context: transition 6 (QQQ 4, SPY 2), trend 2 (1 each), range 0.

By year: 2016 3, 2017 1, 2018 1, 2019 1, 2020 0, 2021 2.

## Confirmation delay and displacement (all 151 decisions; medians, p10–p90)

| Measure | Median | p10–p90 |
|---|---|---|
| Bars from interaction start to local low | 0 | 0–3 |
| Bars from local low to decision | 5 (75 min) | 2–16 |
| Bars from interaction start to decision | 6 | 2–17 |
| Lower-high height above the local low | 2.64 ATR | 1.48–4.39 |
| Displacement (decision close − local low) | 3.02 ATR | 1.87–5.04 |
| Decision close above area hi | 2.45 ATR | 1.66–4.11 |
| Decision close beyond the lower high | 0.32 ATR | – |
| Local low relative to area lo | −0.36 ATR (below area lo; p10 −1.02, p90 +0.11) | – |

The local low is found almost immediately (median 0 bars after entry). The trigger is not early, though: the last confirmed pivot high of the decline sits a median 2.6 ATR above the low. A close above it therefore needs a near-complete retracement of the final leg, and by then price is about 2.4 ATR above the area.

## Local stop, target room and cost (8 qualified)

| Measure | Median | Range |
|---|---|---|
| ρ | 2.21 ATR ($1.08) | 2.01–2.37 ATR |
| Decision close − stop | 2.18 ATR | – |
| Stop below area lo | 0.25 ATR | – |
| Target room | 0.87R (1.93 ATR) | 0.66–1.17R |
| Stressed cost / ρ | 3.9% | – |

Target sources: opposing area 7, hi1h 1. The geometric hit rate ρ/(ρ + D) averages 0.54.

The stop does belong to the rejection event. Because the decision comes after the lower-high recovery, however, ρ is about as wide as H2's (2.46 ATR median), and 27 of 151 decisions exceed the 2.5 ATR cap. No claim is made about stop stability or profitability.

## Diagnostics (descriptive only; 8 qualified)

| Diagnostic | Result |
|---|---|
| 15m EMA order at decision | bullish 6, mixed 2 |
| 5m EMA order at decision | bullish 8 |
| al15 at decision | +1 in 7; median 1 change during the interaction |
| Decision candle | body 0.66, close location 0.88, range 0.93 ATR |
| Local-low bar | rejection wick 0.39, close location 0.39 |

## Causal verification

- **Every one of the 151 bullish decisions was checked, with 0 failures.** The checks were:
  - the area is present in `Z[k−1]` below `close[k−1]` and contains a support reference alive at `k−1`;
  - the arming close is ≥ 1 ATR above the area within 26 bars before `k`;
  - the start bar enters the area;
  - `k ≤ i ≤ q − 2`;
  - the local low is the interaction's extreme and a 15m fractal;
  - the lower high is the latest fractal high in `[i − 26, i − 1]`;
  - confirmations come at or before the decision;
  - no earlier close above the lower high was missed;
  - the area was not broken before the decision;
  - stop = local low − 0.05 ATR.
- **Prefix invariance** (SPY 2016–2017, cut 2017-11-15): 710 interactions (65 decisions) are identical before the cut on every lifecycle, context, readiness and plan field.
- **Tests:** 9 synthetic unit tests in `test_asrm.py` cover the lifecycle, the end conditions, arming, truncation, context exclusions, the bearish mirror, plan/target hierarchy and capped execution through the frozen engine. The full suite passes (259 at the pre-registration commit).
- **Charts:** deterministic first-qualified decisions per ETF in 2016/2018/2020 where they exist: SPY 2016, QQQ 2016 and QQQ 2018. SPY 2018 and both 2020 cells had no qualified decision. Nothing after the decision bar is drawn.

## Reading (outcome-blind)

Recognition works as specified and is causal. The pathway fails on frequency, for three structural reasons visible in the attrition.

1. **Areas are usually accepted through.** 72% of interactions close through the area within about one bar.
2. **The recovery confirmation is late and wide.** A close above the last 15m pivot high of the decline needs about 3 ATR of displacement from the low. That recreates H2's wide ρ and leaves under 1R of room.
3. **The context gates remove more than half of what remains.** Most of it is the opposing 1H trend, plus the transition strength ≥ 3 requirement.

No change is proposed or made here. Stopped for owner review.
