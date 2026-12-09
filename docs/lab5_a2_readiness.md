# Lab 5 A2: pre-outcome readiness (2026-12-09)

No market outcome has been computed. The outcome guard is closed.

## Allocation and gate
- **Tests:** 77 inferential tests of the 144 ceiling.
  - Ledger A: 10 base tests, 42 inferential tests.
  - Ledger B: 8 base tests, 35 inferential tests.
  - Ledger budgets: 2.5% each, split P 1.75% / I 0.75% (Holm). Tier 2 uses BY at 10%.
  - Source: `lab5/allocation.py`, rules section 16.
- **Confirmatory after the power gate (6):**
  - A02 reference levels (60 min);
  - A06 context, with-trend minus counter-trend (1h);
  - A09 EMA Q4;
  - B01 swing levels (5 sessions);
  - B02 reference levels (5 sessions);
  - B05 context (4h).
- **Failed the gate (estimation only):**
  - A01 swing levels intraday: 1,667 events matched vs 1,899 needed.
  - A03 and B03, external vs internal break.
  - A04, A05 and B04, BOS and CHoCH: the near-miss control pools hold only 68 and 12 events.
  - A07, A08 and B06, the walk-forward model tests: about 3,400 events vs about 17,600 needed at 60 min (A07, A08), 2,621 vs 10,265 at 5 sessions (B06).
  - B07 EMA Q5: 2,617 vs 2,800.
  - All single-instrument tests.
- **Reserved:** A10 and B08, unnamed.
- **Spec:** `results/lab5_stage2_spec.json`, with its hash in `results/lab5_stage2_spec.sha256`.

## Checks
- **Detector equality:** the structure pass reproduces the frozen `state.timeline` exactly. Level events are identical when later bars are removed.
- **EMA:**
  - 35 synthetic tests: immediate, gradual, canceled and expired transitions, consolidation and overlap, each at k = 0, 2, 3, loose and strict.
  - Warm-up, invalid-bar, missing-session and no-look-ahead tests.
  - No outcome imports.
- **Null data, rejection at 0.05** (tolerance ±0.022):
  - week-block studentized bootstrap: 0.063 iid, 0.030 AR(1), 0.053 clustered;
  - within-day permutation: 0.048, 0.045, 0.048;
  - walk-forward policy permutation: 0.02 (±0.044, 100 simulations).
- **Full suite:** 227 passed.

## Behavioural agreement (held-out, read once, after the freeze)
| | C1r | C2r | Always wait | Majority | 1h trend |
|---|---|---|---|---|---|
| Agreement (33 decisions, 10 episodes) | 0.30 [0.17, 0.54] | 0.39 [0.23, 0.58] | 0.45 | 0.24 | 0.24 |
| Balanced accuracy | 0.38 [0.33, 0.63] | 0.29 [0.23, 0.50] | | | |

Neither rule beats "always wait". C1r matched 4 of 5 longs and 2 of 3 shorts, but its waits were poor (recall 0.13). C2r almost never entered. Levels: 8 of 38 owner levels matched (recall 0.21). Caveats are in the results file, including PD1.

## EMA census (loose, k = 2, SPY; QQQ similar)
- **Full-classifier coverage:** 0.88 on 15m and 1h, 0.82 on 4h. The first 250 sessions are unavailable by design.
- **15m transitions:** 1,967 bullish (1,311 confirmed, 602 canceled, 54 expired); 1,358 bearish (968, 380, 10).
- **Most common states:** "weakening" bullish is the largest single state (18–19%); consolidation 10–12%.

## Decisions made independently (all before any outcome)
- **Swing detector slots:** S2 primary, S0 and S1 robustness.
- **H3 lower-timeframe break:** uses the S0 15m swings, because S2's 15m swings occur too rarely.
- **Excluded touches:** a gap-through is not a touch. A touch bar closing beyond the level gives no Ledger B entry.
- **Support and resistance:** pooled within each level family; the split is descriptive.
- **Matching:** year uses 2-year bands (year SMD 0.007 or less).
- **Missing A2 Revision 2 text:** EMA triggers, weakening and consolidation follow written conventions in `lab5/ema/spec.py`.
- **Q5 outcome:** target-before-invalidation on level events.
- **Retired or merged:** H2, H3, H6, H8. H1 and H4 are merged and direction-normalised.

## Next
On approval of the pre-outcome gate:
1. Write the analysis runner and test it on synthetic data.
2. Hash it into the spec and open the guard.
3. Run the 6 confirmatory tests once, with all estimation-only figures reported as descriptive.
