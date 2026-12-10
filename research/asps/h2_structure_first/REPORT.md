# H2 structure-first range recognition: feasibility report (outcome-blind, SPY/QQQ 2016–2021)

The definition was frozen before any count (1263a41).
- SHA-256 of `h2.py`: 9302ceb8…; of `freeze.json`: c4b42f6e….
- No arrival price, fill, exit, MFE, MAE or P&L was computed. No profitability backtest was run.
- No reference, holdout or sealed data was accessed. H1 is unchanged.

## Headline
- **The new engine recognizes range boundaries, not interior zones.**
  - Qualified probes sit at a median **0.10** of the range height (p90 0.22). H1's rejection zones sat at a median 0.50.
  - The significant zone at the band sits at a median 0.004 of the range height.
  - 15 of 16 qualified decisions still have a significant zone in the band at decision time.
- **Under the frozen definition there are 16 qualified opportunities** (QQQ 10, SPY 6). That is far below the ≥ 100 / ≥ 25-per-ETF sample H1's gates require. A profitability test of this exact definition would be underpowered. This report makes no claim about profitability.

## Structure labels (each change of the confirmed alternated 1H swing set)

| | Transition | Trend up | Trend down | Correction in trend | Range | Too narrow / immature |
|---|---|---|---|---|---|---|
| SPY | 701 | 201 | 115 | 54 | 129 | 0 / 4 |
| QQQ | 710 | 213 | 118 | 47 | 116 | 1 / 1 |

## Established ranges: 163

| | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|
| SPY | 19 | 16 | 13 | 8 | 11 | 14 |
| QQQ | 19 | 19 | 11 | 14 | 5 | 14 |

- **Width:** median 7.75 ATR (p10 5.4, p90 11.9). That is 1.45% of price, or $3.18.
- **Duration:** median 2 sessions, or 24 15m bars (p10 4 bars, p90 74 bars).
- **End:** 149 by a close beyond a boundary, 14 by a new swing beyond a boundary, none by the 30-session expiry.
- **Significant boundaries:** lower 132 of 163, upper 146 of 163.

## Interactions, rejections and attrition (lower side, eligible sessions)

| Stage | Count |
|---|---|
| Lower boundary interactions | 113 |
| Rejection and recovery | 85 (25 interactions ended by range invalidation, 3 expired) |
| − boundary not significant | 16 |
| − outside decision window / final 60 minutes | 9 |
| Ready | 60 |
| − planned risk above 2.5 ATR (stop beyond min(boundary, probe)) | 30 |
| − target under 0.5R | 12 |
| − stressed cost ≥ 10% of ρ | 2 |
| **Qualified** | **16** |

- By year and ETF: SPY 2016: 2, 2019: 3, 2020: 1; QQQ 2018: 2, 2019: 2, 2020: 1, 2021: 5.
- Upper side (bearish mirror, recognition only): 129 interactions and 88 rejections.

## Qualified opportunities (decision-time quantities)

| Quantity | Median | p10 | p90 |
|---|---|---|---|
| Structural invalidation distance ρ (ATR) | 2.02 | 1.49 | 2.18 |
| Structural invalidation distance ρ ($) | 0.90 | 0.57 | 1.88 |
| Planned target room (R) | 0.74 | 0.57 | 1.23 |
| Stressed cost (R) | 0.045 | 0.021 | 0.070 |
| Stressed cost (bp of price) | 1.4 | – | – |

Target source: midpoint 12, zone 4.

**Boundary verification (all lower rejections, 100 including ineligible sessions):**
- Probe position median 0.135 of range height (p90 0.23). Rejection-close position median 0.29.
- All qualified probes lie inside the lower quarter plus tolerance.
- The latest 1H swing low sits a median 1.05 ATR above the structure-first boundary. The boundary is the older, lower test, not the most recent swing. This is why H1's `lo1h`-based location rarely matched.

**What binds** (reported for review; nothing was changed):
- **Ranges are short-lived.** The median life is 2 sessions, and 91% end on a close beyond a boundary.
- **The structural stop beyond the boundary and the probe often exceeds 2.5 ATR** (30 of 60 ready decisions).
- **Midpoint targets are often < 0.5R from the decision close** (12 of 60). The rejection close sits a median 0.29 of the way up the range.

## Verification
- **`test_h2.py` (5/5):** hand-built ranges check every label, the establishment bar (the 4th swing's confirmation), interaction, rejection, no rejection without a recovery close, close-based invalidation, and the plan geometry.
- **`check_prefix_h2.py`:** on SPY 2016–2017, 393 structure labels, 34 ranges and 58 interactions are identical between full and truncated data before the cut.
- **Regression suites:** the repository's 259 tests pass. The ASPS suites run in `run_tests.sh`.
- **Charts** (`evidence/feasibility/charts`), chosen deterministically as the first qualified opportunity per ETF in 2016, 2018 and 2020: SPY 2016-04-07, SPY 2020-02-18, QQQ 2018-05-23 and QQQ 2020-11-23. SPY 2018 and QQQ 2016 have no qualified opportunity. Each chart shows the four swings with their confirmation bars, the establishment bar, the bands, the midpoint, the interaction, the rejection close and the planned stop and target. Nothing after the decision is drawn.
- **One reporting-script fix after the first feasibility run:** an integer cast of a pandas index plus a copy warning. It does not affect any recognition definition, and the recognition code hash is unchanged from 1263a41.

## Open item for review
The allowance was inherited verbatim from H1's frozen rule: cancel if open + 0.02 > close + 0.25 × the planned target distance. The directive's wording, "0.25R capped entry", could mean 0.25 ρ instead. This doesn't affect recognition or feasibility.

Stopped here for review. No profitability backtest was run.
