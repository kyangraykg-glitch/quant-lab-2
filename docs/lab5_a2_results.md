# Lab 5 A2: development outcome results (2016–2024)

Run once on 2026-12-09 under the frozen spec (`results/lab5_stage2_spec.json`; guard spec sha
`bcfcf241…`). Full numbers: `results/lab5_a2_results.json`. The legacy 2025–2026 holdout and the
sealed files stayed locked. 2016–2024 has been used for design work across earlier labs, so
these are development results, not a clean holdout.

**Pre-lock checks, all passed:**
- Decision-time causality covers level events, EMA and structure.
- Entries fill at the next 1m open, never at the touch price.
- Lower-timeframe transitions are scored from their confirmation time t1.
- Week blocks cover SPY/QQQ dependence; Ledger B uses 2-week blocks for 5-session overlap.
- Matching keys are known at t, and costs are applied once.
- Null size holds at the per-test α 0.58%: rejection rate 0.55% in both the iid and clustered scenarios.
- Holm family error holds at 1.75%: 1.4% (iid) and 1.7% (clustered).
- Run conventions are recorded in rules §16.11.

## Confirmatory tests

Holm is applied within each ledger over its 3 tests; a test passes at an adjusted p below 1.75%. Intervals are at 99.42% (Bonferroni). For the 4 level tests, Δ = event − matched control (20 controls per event). For the 2 trend-context tests, Δ = with-trend − counter-trend. Net V is the event mean after base costs; V2x is after 2× costs.

| Test | Hypothesis / outcome | n events | Δ [CI] | p raw / Holm | Margin / MDE | Gross / net V / V2x | Verdict |
|---|---|---|---|---|---|---|---|
| A02-LVL-REF | PDH/PDL/PWH/PWL touch → 60-min reaction (ATR15) | 3168 | +0.014 [−0.060, 0.090] | 0.61 / 0.97 | 0.165 / 0.098 | −0.026 / −0.068 / −0.109 | not supported (negligible) |
| A06-CTX-TREND | with-trend vs counter-trend touch, 60 min | 1631 / 1511 | +0.046 [−0.139, 0.232] | 0.49 / 0.97 | 0.162 / 0.241 | +0.039 vs −0.007 | inconclusive |
| A09-EMA-Q4 | 15m EMA initial transition → confirmed 1h swing in its direction within 4 1h bars (risk difference) | 4095 | **+0.231 [0.205, 0.258]** | 0.0001 / 0.0003 | 0.05 / 0.034 | hit rate 47.0% vs 23.9%; no trade defined | **supported** |
| B01-LVL-SW | swing-zone touch → 5-session first passage (R) | 960 | −0.084 [−0.285, 0.113] | 0.23 / 0.55 | 0.273 / 0.253 | −0.229 / −0.297 / −0.365 | inconclusive |
| B02-LVL-REF | reference-level touch → 5-session first passage (R) | 1993 | −0.021 [−0.167, 0.125] | 0.70 / 0.70 | 0.263 / 0.193 | −0.035 / −0.101 / −0.167 | not supported (negligible) |
| B05-CTX-TREND | with-trend vs counter-trend, 5-session (R) | 949 / 925 | +0.158 [−0.174, 0.492] | 0.18 / 0.55 | 0.261 / 0.428 | +0.095 vs −0.064 | inconclusive |

**Tier 2.** The robust1, robust2 and regime variants of A02, B01 and B02 had no pass after Benjamini–Yekutieli correction (q = 0.10). The B02 regime variant (raw p 0.048, Δ −0.32 R) is a sign of weakness, not a finding.

**A09 is a structural-timing result, not a trading one.** Both the EMA transition and the 1h swing confirmation respond to the same recent price move. The effect is largely a lead/lag between two summaries of that move: it holds every year from 2017 to 2024 (+0.22 to +0.25), in both instruments and in both directions. In 2016 it was −0.15, a year affected by the EMA warm-up. New extremes were only 5.6% of event hits. It defines no entry, so no economic effect was estimated.

## Nonconfirmatory estimates (95% intervals; none promoted)

| Estimate | Result |
|---|---|
| A01-LVL-SW, 60 min | Δ −0.017 [−0.093, 0.067]; net −0.21 ATR15 |
| A03 / B03 structure-extreme touch | Δ +0.027 [−0.063, 0.117] ATR15 and +0.020 [−0.089, 0.149] R; net ≈ 0 before 2× costs, negative after |
| A04-STR-BOS (n 65) | Δ −0.49 [−0.84, −0.16]; small n, opposite to the hypothesis |
| A05 / B04 CHoCH (n 12) | too few to read |
| B07-EMA-Q5, does EMA add classification value on top of structure (Ledger B)? | AUC 0.538 → 0.587, ΔAUC +0.049 [0.017, 0.080] vs margin 0.03; target rate 36%. Half the events were unresolved or ambiguous and excluded |

Walk-forward ridge, test years 2019–2024. M0 = level only, M1 = + structure, M2 = + EMA, M3 = all.

| Ledger | Net per event, M0 / M1 / M2 / M3 | Increment over M0 | Margin |
|---|---|---|---|
| A, 60 min (ATR15) | −0.007 / −0.018 / −0.021 / −0.026 | every CI includes 0 or is negative | 0.051 |
| B, 5 sessions (R) | −0.065 / −0.077 / −0.028 / −0.033 | M2 +0.037 [−0.030, 0.113], M3 +0.031 [−0.036, 0.107] | 0.288 |

The Ledger B fold signs flip (2019–21 positive, 2022–23 negative).

## Descriptive splits

- **SPY vs QQQ:** no instrument difference in any test. A09 is +0.228 vs +0.234; the level-test deltas are within ±0.09 of each other with overlapping CIs.
- **Bullish vs bearish:**
  - A02 is +0.079 bullish vs −0.051 bearish; both CIs cross 0.
  - B01 is +0.011 vs −0.170.
  - A09 is +0.19 vs +0.29.
- **Swing vs reference levels:** neither beats matched controls.
  - At 60 min: swing −0.017, reference +0.014.
  - At 5 sessions: swing −0.084 R, reference −0.021 R.
  - Swing-zone touches are worse after costs: net −0.30 R.
- **Intraday vs multi-session:** both horizons are net negative after costs. The multi-session horizon has wider uncertainty.
- **MFE / MAE (median R):**
  - B01: 0.81 / 1.09.
  - B02: 0.97 / 1.07.
  - B03: 0.99 / 1.02.
  - The adverse move exceeds the favourable one in each.
- **Level-only vs structure- vs EMA-enhanced:** see the walk-forward table above.
- **Fold stability:** the level deltas change sign from year to year (A02 −0.12 to +0.15; B02 −0.25 to +0.33). Only A09 is stable.

**C1r / C2r (archived as evaluated):** held-out agreement 0.30 and 0.39, below the always-wait baseline of 0.45. Not revised or replayed again.

## Decision

1. **Statistically and economically meaningful:** none. A09 is statistically supported but describes structural timing only. It has no executable payoff, and it partly restates the move that produced the transition.
2. **Promising but inconclusive:**
   - EMA as a classifier of Ledger B outcomes (Q5: ΔAUC +0.049, lower bound below the margin; not confirmatory).
   - Trend context (B05 +0.16 R, A06 +0.05 ATR15; both below power and not significant).
   - Neither translates into net profit: the M2 increment is +0.037 R against a 0.29 R margin, and fold signs are unstable.
3. **Remove or defer:**
   - Remove level touches as a standalone edge: swing and reference, both horizons. They are negligible or negative against controls and net negative after costs.
   - Remove structure-extreme touches, and BOS/CHoCH confirmation (A04 points the wrong way; CHoCH n 12).
   - Defer EMA beyond a supporting classifier.
4. **Evidence for a minimal prototype:** no. Every executable variant has negative net expectancy at base costs, and no model increment clears its cost margin. Predictive information (A09; Q5 as an estimate) is not executable profitability.
5. **Single most efficient next step:** stop building on level touches. If the work continues, use one preregistered test: does the frozen M2 (level + structure + EMA) Ledger B filter give a positive net expectancy? Run it on a data segment that the owner authorizes as fresh, at the margin above. That needs an owner decision on data, because the legacy holdout cannot be called untouched. No rescue optimization was run.

**Closed 2026-12-09 (owner).** Results accepted as run; no revision or rerun. 2016–2024 is now exploratory data for any new hypothesis; the legacy holdout stays locked.
