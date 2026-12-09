# Lab 5 pre-registered plan: market structure and price action discovery

Plan v1.0, 2026-12-08, **approved by the owner with five revised Q defaults (Stage 0 revision 2); Q45 to Q49 approved and Stage 1A go-ahead given (2026-12-08)**. Structure definitions from proposal Revision 1 (Stage 0 revision 1). Written before any Lab 5 data
was downloaded or loaded, before any detector existed and before any outcome was computed. Design:
`docs/lab5_proposal_rev2.md` (Revision 2). Rules: `docs/rules_lab5.md` v1.0, with gaps Q1 to Q49 (Q1 and Q2
resolved, Q4, Q5, Q26, Q27, Q31 revised by the owner) and their defaults in its section 14. Numbers: `config/lab5.yaml`. The three files are hashed in
`results/rules_lab5.sha256` by `scripts/lab5_hash.py`; every Lab 5 script checks the hash and
refuses to run on a mismatch. Ledger: `results/lab5_ledger.json` (the running ledger
`results/test_ledger.json` is not edited).

## 1. Question
Which parts of market structure (major versus internal swings, significant swings, protected
levels, breaks of structure, broken-level retests, trend corrections) predict price behavior over
the next 60 trading minutes better than a pre-registered matched control, on SPY and QQQ 15m
decisions in 2016-01-04 to 2024-12-31, and is any such effect large enough to trade after costs?
Lab 5 tests parts; it builds no strategy. "No conclusion" (underpowered) is an acceptable answer
and is never reported as "no edge". Research only: no live or paper trading, no purchases,
accounts or sign-ups, no options.

## 2. Decisions recorded (owner defaults from the Stage 0 prompt)
1. **Primary horizon 60 elapsed trading minutes.** Secondary 15, 30, 180 minutes: intervals only,
   no tests.
2. **Earlier tests not added to Lab 5's correction.** The 480 counted tests of Labs 1 to 4 stay in
   the running ledger (564 after Lab 5); overlapping ideas are flagged as repeats (H4, and H6 under
   rules Q28). **Unselected alternative, recorded:** add Lab 1's 22 Track R tests to family P, so its
   Holm denominator is 36 instead of 14 (about 15% more events needed for the same power).
3. **Error budget.** Tier 1 family-wise 5%: family P (14 pooled tests) 3.5%, family I (28
   single-instrument tests) 1.5%, Holm within each. Tier 2: Benjamini-Yekutieli false discovery
   rate 10% over 42 tests. Max-T only for a "best of three definitions" claim.
4. **Walk-forward is a yearly stability check.** Tier 1 uses 2016-01-04 to 2024-12-31 as one
   sample, because no definition or threshold is tuned on outcomes. If any parameter is ever tuned
   on outcomes, strict walk-forward is reinstated for it.
5. **Instruments.** SPY and QQQ primary; IWM and DIA descriptive evidence only; futures free-sample
   feasibility only, no futures tests.
6. **Chart review:** 24 charts in three strata by the vote of the seven default definitions: 10
   where a majority (4 of 7) reads bullish, 10 where it reads bearish and 4 with no majority (owner
   review, 2026-12-08; rules Q27). **The 4 no-majority charts are reported separately from the 20
   clear ones**; the pass thresholds are evaluated on the 20 clear charts (rules Q47). Suggested
   thresholds as in the proposal (rules section 11). Stage 1A compares the **seven structure definitions of proposal
   Revision 1 (S0 to S6) at their defaults only** (S0 N = 3; S1 N = 5; S2 k = 2; S3 k = 1, window
   20; S4 L = 50; S5 1h/15m; S6 top quartile by size), and the three trend readings (last two pivots,
   last three pivots, dominant leg; default last two pivots). Grid values are used only if a
   definition is revised once (v2) after the review, on 12 new charts.
7. **Prospective layers P1 and P2 and the analysis-date rule** as in the proposal (rules section
   12). Nothing is scheduled.

## 3. Disclosures (before any run)
- **D1. The development sample was seen by Labs 1 to 4.** Lab 1 used SPY and QQQ 15m bars over
  2016-01-04 to 2020-12-04 (440 tests, including 22 Track R structure tests); Labs 2, 3 and 3b used
  SPY, QQQ, IWM and DIA over 2016-01-04 to 2020-12-04; Lab 4 used 2016-01-04 to 2024-12-31 on nine
  symbols including the same four. Lab 5's ideas are not new to this data. "Prospectively
  confirmed" therefore requires P1.
- **D2. Lab 2's single TEST run saw 2025 and 2026.** On 2026-12-07 Lab 2 ran Setup A (E4 long,
  exit A) once on 2020-12-05 to 2026-12-04 for SPY, QQQ, IWM and DIA (24 trades, "inconclusive on
  sample size"). The legacy holdout 2025-01-01 to 2026-12-04 was therefore seen once, through Setup
  A. It stays locked and is not opened in Lab 5.
- **D3. Setups B and C were inspired by the owner's 2026 trades** (April and May 2026, inside the
  legacy holdout). The owner's chart reading, which the Stage 1 review uses as the reference, was
  formed partly on 2026 charts.
- **D4. Repeats.** H4 repeats Lab 1 Track R (break of structure, change of character); H6 overlaps
  Lab 1's breakout-retest and retest variants (rules Q28). H1-UP shares events with H4-BOSU (rules
  Q12). Repeats are flagged in every report line.
- **D5. The structure definitions come from proposal Revision 1**, which the owner reviewed and
  approved; Revision 1 itself is not in the repository, and its seven rows are recorded verbatim in
  rules section 4 from the owner's Stage 0 revision prompt (2026-12-08). Details the rows leave open
  are rules Q36 to Q44.
- **D6. The H6 control does not follow a break** (rules Q14, recorded by the owner's review on
  2026-12-08, default unchanged). H6's level-free control is a pullback after a new 24-bar extreme,
  of the same depth, with its low away from every known level; it is not required to follow a level
  break. It therefore answers "does touching the broken level matter compared with an ordinary
  pullback of the same depth", which is the intended question, and not "does a pullback after a
  break differ from one without a break".

## 4. Test budget
| Item | Count |
| --- | --- |
| Counted tests before Lab 5 (Lab 1 440, Lab 2 16, Lab 3 12, Lab 3b 6, Lab 4 6) | 480 |
| Lab 5 Tier 1, family P (pooled SPY + QQQ) | 14 |
| Lab 5 Tier 1, family I (SPY and QQQ separately) | 28 |
| Lab 5 Tier 2, definition robustness (two other definitions x 14 pooled tests) | 28 |
| Lab 5 Tier 2, regime interaction (200-day up minus down, 14 pooled tests) | 14 |
| **Lab 5 total** | **84** |
| Running total after Lab 5 | 564 |

The list below is final for counting: no test is added, dropped or split after it is hashed at the
end of Stage 2. Before that hash, Tier 1 tests that fail the power gate move to estimation-only and
the Holm denominators shrink to match (their IDs and slots stay, with the label). After the hash, a
test that fails the balance check is reported as "not testable: controls not balanced" and keeps its
slot. Secondary horizons, delay curves, bucket splits, IWM and DIA, the SPY-versus-QQQ comparison
and lags are descriptive (intervals, no tests). Any new test needs a new, separately counted plan.

## 5. The 84 tests (RETIRED by Amendment A2: see rules section 16 and lab5/allocation.py)
Every test: horizon 60 elapsed trading minutes; statistic Delta = mean over events of (event
outcome minus the mean of its 20 matched controls), outcome O(60) = d x (P(t + 60) - P(t)) /
ATR15(t); two-sided p-value from the week-block bootstrap of the studentized statistic (10,000
resamples). Definition slot "primary", "robust1" and "robust2" are filled per hypothesis at gate G1
(rules Q3), from chart agreement and lag only: each slot holds one of S0 to S6 at its default (or
its v2 value if revised), with one trend reading per hypothesis. The test IDs do not depend on
which definitions fill the slots. Neutral-state events are never tested.

| # | Test ID | Tier | Family | Hypothesis | Event | d | Definition slot | Instrument group | Horizon | Primary control | Statistic |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | T1P-H1-UP | 1 | P | H1: major break beats internal break | upward break of a major swing high | +1 | primary | SPY+QQQ | 60 min | matched internal breaks | Delta |
| 2 | T1P-H1-DN | 1 | P | H1: major break beats internal break | downward break of a major swing low | -1 | primary | SPY+QQQ | 60 min | matched internal breaks | Delta |
| 3 | T1P-H2-RES | 1 | P | H2: real swing beats placebo level | first touch of a major swing high (resistance) | -1 | primary | SPY+QQQ | 60 min | placebo level touches | Delta |
| 4 | T1P-H2-SUP | 1 | P | H2: real swing beats placebo level | first touch of a major swing low (support) | +1 | primary | SPY+QQQ | 60 min | placebo level touches | Delta |
| 5 | T1P-H3-PL | 1 | P | H3: protected level beats non-protected swing | first touch of the protected low, bullish state | +1 | primary | SPY+QQQ | 60 min | matched non-protected swing touches | Delta |
| 6 | T1P-H3-PH | 1 | P | H3: protected level beats non-protected swing | first touch of the protected high, bearish state | -1 | primary | SPY+QQQ | 60 min | matched non-protected swing touches | Delta |
| 7 | T1P-H4-BOSU | 1 | P | H4: break beats near-miss | BOS up, bullish state | +1 | primary | SPY+QQQ | 60 min | near-misses | Delta |
| 8 | T1P-H4-BOSD | 1 | P | H4: break beats near-miss | BOS down, bearish state | -1 | primary | SPY+QQQ | 60 min | near-misses | Delta |
| 9 | T1P-H4-CHU | 1 | P | H4: break beats near-miss | CHoCH up, bearish state | +1 | primary | SPY+QQQ | 60 min | near-misses | Delta |
| 10 | T1P-H4-CHD | 1 | P | H4: break beats near-miss | CHoCH down, bullish state | -1 | primary | SPY+QQQ | 60 min | near-misses | Delta |
| 11 | T1P-H6-UP | 1 | P | H6: retest beats level-free pullback | retest of a level broken upward | +1 | primary | SPY+QQQ | 60 min | level-free pullbacks | Delta |
| 12 | T1P-H6-DN | 1 | P | H6: retest beats level-free pullback | retest of a level broken downward | -1 | primary | SPY+QQQ | 60 min | level-free pullbacks | Delta |
| 13 | T1P-H8-UP | 1 | P | H8: correction beats no-correction trend time | 25% correction in a bullish leg | +1 | primary | SPY+QQQ | 60 min | matched trend-state times with no correction | Delta |
| 14 | T1P-H8-DN | 1 | P | H8: correction beats no-correction trend time | 25% correction in a bearish leg | -1 | primary | SPY+QQQ | 60 min | matched trend-state times with no correction | Delta |
| 15 | T1I-H1-UP-SPY | 1 | I | H1: major break beats internal break | upward break of a major swing high | +1 | primary | SPY | 60 min | matched internal breaks | Delta |
| 16 | T1I-H1-UP-QQQ | 1 | I | H1: major break beats internal break | upward break of a major swing high | +1 | primary | QQQ | 60 min | matched internal breaks | Delta |
| 17 | T1I-H1-DN-SPY | 1 | I | H1: major break beats internal break | downward break of a major swing low | -1 | primary | SPY | 60 min | matched internal breaks | Delta |
| 18 | T1I-H1-DN-QQQ | 1 | I | H1: major break beats internal break | downward break of a major swing low | -1 | primary | QQQ | 60 min | matched internal breaks | Delta |
| 19 | T1I-H2-RES-SPY | 1 | I | H2: real swing beats placebo level | first touch of a major swing high (resistance) | -1 | primary | SPY | 60 min | placebo level touches | Delta |
| 20 | T1I-H2-RES-QQQ | 1 | I | H2: real swing beats placebo level | first touch of a major swing high (resistance) | -1 | primary | QQQ | 60 min | placebo level touches | Delta |
| 21 | T1I-H2-SUP-SPY | 1 | I | H2: real swing beats placebo level | first touch of a major swing low (support) | +1 | primary | SPY | 60 min | placebo level touches | Delta |
| 22 | T1I-H2-SUP-QQQ | 1 | I | H2: real swing beats placebo level | first touch of a major swing low (support) | +1 | primary | QQQ | 60 min | placebo level touches | Delta |
| 23 | T1I-H3-PL-SPY | 1 | I | H3: protected level beats non-protected swing | first touch of the protected low, bullish state | +1 | primary | SPY | 60 min | matched non-protected swing touches | Delta |
| 24 | T1I-H3-PL-QQQ | 1 | I | H3: protected level beats non-protected swing | first touch of the protected low, bullish state | +1 | primary | QQQ | 60 min | matched non-protected swing touches | Delta |
| 25 | T1I-H3-PH-SPY | 1 | I | H3: protected level beats non-protected swing | first touch of the protected high, bearish state | -1 | primary | SPY | 60 min | matched non-protected swing touches | Delta |
| 26 | T1I-H3-PH-QQQ | 1 | I | H3: protected level beats non-protected swing | first touch of the protected high, bearish state | -1 | primary | QQQ | 60 min | matched non-protected swing touches | Delta |
| 27 | T1I-H4-BOSU-SPY | 1 | I | H4: break beats near-miss | BOS up, bullish state | +1 | primary | SPY | 60 min | near-misses | Delta |
| 28 | T1I-H4-BOSU-QQQ | 1 | I | H4: break beats near-miss | BOS up, bullish state | +1 | primary | QQQ | 60 min | near-misses | Delta |
| 29 | T1I-H4-BOSD-SPY | 1 | I | H4: break beats near-miss | BOS down, bearish state | -1 | primary | SPY | 60 min | near-misses | Delta |
| 30 | T1I-H4-BOSD-QQQ | 1 | I | H4: break beats near-miss | BOS down, bearish state | -1 | primary | QQQ | 60 min | near-misses | Delta |
| 31 | T1I-H4-CHU-SPY | 1 | I | H4: break beats near-miss | CHoCH up, bearish state | +1 | primary | SPY | 60 min | near-misses | Delta |
| 32 | T1I-H4-CHU-QQQ | 1 | I | H4: break beats near-miss | CHoCH up, bearish state | +1 | primary | QQQ | 60 min | near-misses | Delta |
| 33 | T1I-H4-CHD-SPY | 1 | I | H4: break beats near-miss | CHoCH down, bullish state | -1 | primary | SPY | 60 min | near-misses | Delta |
| 34 | T1I-H4-CHD-QQQ | 1 | I | H4: break beats near-miss | CHoCH down, bullish state | -1 | primary | QQQ | 60 min | near-misses | Delta |
| 35 | T1I-H6-UP-SPY | 1 | I | H6: retest beats level-free pullback | retest of a level broken upward | +1 | primary | SPY | 60 min | level-free pullbacks | Delta |
| 36 | T1I-H6-UP-QQQ | 1 | I | H6: retest beats level-free pullback | retest of a level broken upward | +1 | primary | QQQ | 60 min | level-free pullbacks | Delta |
| 37 | T1I-H6-DN-SPY | 1 | I | H6: retest beats level-free pullback | retest of a level broken downward | -1 | primary | SPY | 60 min | level-free pullbacks | Delta |
| 38 | T1I-H6-DN-QQQ | 1 | I | H6: retest beats level-free pullback | retest of a level broken downward | -1 | primary | QQQ | 60 min | level-free pullbacks | Delta |
| 39 | T1I-H8-UP-SPY | 1 | I | H8: correction beats no-correction trend time | 25% correction in a bullish leg | +1 | primary | SPY | 60 min | matched trend-state times with no correction | Delta |
| 40 | T1I-H8-UP-QQQ | 1 | I | H8: correction beats no-correction trend time | 25% correction in a bullish leg | +1 | primary | QQQ | 60 min | matched trend-state times with no correction | Delta |
| 41 | T1I-H8-DN-SPY | 1 | I | H8: correction beats no-correction trend time | 25% correction in a bearish leg | -1 | primary | SPY | 60 min | matched trend-state times with no correction | Delta |
| 42 | T1I-H8-DN-QQQ | 1 | I | H8: correction beats no-correction trend time | 25% correction in a bearish leg | -1 | primary | QQQ | 60 min | matched trend-state times with no correction | Delta |
| 43 | T2D-H1-UP-ROBUST1 | 2 | D | H1: major break beats internal break | upward break of a major swing high | +1 | robust1 | SPY+QQQ | 60 min | matched internal breaks | Delta |
| 44 | T2D-H1-UP-ROBUST2 | 2 | D | H1: major break beats internal break | upward break of a major swing high | +1 | robust2 | SPY+QQQ | 60 min | matched internal breaks | Delta |
| 45 | T2D-H1-DN-ROBUST1 | 2 | D | H1: major break beats internal break | downward break of a major swing low | -1 | robust1 | SPY+QQQ | 60 min | matched internal breaks | Delta |
| 46 | T2D-H1-DN-ROBUST2 | 2 | D | H1: major break beats internal break | downward break of a major swing low | -1 | robust2 | SPY+QQQ | 60 min | matched internal breaks | Delta |
| 47 | T2D-H2-RES-ROBUST1 | 2 | D | H2: real swing beats placebo level | first touch of a major swing high (resistance) | -1 | robust1 | SPY+QQQ | 60 min | placebo level touches | Delta |
| 48 | T2D-H2-RES-ROBUST2 | 2 | D | H2: real swing beats placebo level | first touch of a major swing high (resistance) | -1 | robust2 | SPY+QQQ | 60 min | placebo level touches | Delta |
| 49 | T2D-H2-SUP-ROBUST1 | 2 | D | H2: real swing beats placebo level | first touch of a major swing low (support) | +1 | robust1 | SPY+QQQ | 60 min | placebo level touches | Delta |
| 50 | T2D-H2-SUP-ROBUST2 | 2 | D | H2: real swing beats placebo level | first touch of a major swing low (support) | +1 | robust2 | SPY+QQQ | 60 min | placebo level touches | Delta |
| 51 | T2D-H3-PL-ROBUST1 | 2 | D | H3: protected level beats non-protected swing | first touch of the protected low, bullish state | +1 | robust1 | SPY+QQQ | 60 min | matched non-protected swing touches | Delta |
| 52 | T2D-H3-PL-ROBUST2 | 2 | D | H3: protected level beats non-protected swing | first touch of the protected low, bullish state | +1 | robust2 | SPY+QQQ | 60 min | matched non-protected swing touches | Delta |
| 53 | T2D-H3-PH-ROBUST1 | 2 | D | H3: protected level beats non-protected swing | first touch of the protected high, bearish state | -1 | robust1 | SPY+QQQ | 60 min | matched non-protected swing touches | Delta |
| 54 | T2D-H3-PH-ROBUST2 | 2 | D | H3: protected level beats non-protected swing | first touch of the protected high, bearish state | -1 | robust2 | SPY+QQQ | 60 min | matched non-protected swing touches | Delta |
| 55 | T2D-H4-BOSU-ROBUST1 | 2 | D | H4: break beats near-miss | BOS up, bullish state | +1 | robust1 | SPY+QQQ | 60 min | near-misses | Delta |
| 56 | T2D-H4-BOSU-ROBUST2 | 2 | D | H4: break beats near-miss | BOS up, bullish state | +1 | robust2 | SPY+QQQ | 60 min | near-misses | Delta |
| 57 | T2D-H4-BOSD-ROBUST1 | 2 | D | H4: break beats near-miss | BOS down, bearish state | -1 | robust1 | SPY+QQQ | 60 min | near-misses | Delta |
| 58 | T2D-H4-BOSD-ROBUST2 | 2 | D | H4: break beats near-miss | BOS down, bearish state | -1 | robust2 | SPY+QQQ | 60 min | near-misses | Delta |
| 59 | T2D-H4-CHU-ROBUST1 | 2 | D | H4: break beats near-miss | CHoCH up, bearish state | +1 | robust1 | SPY+QQQ | 60 min | near-misses | Delta |
| 60 | T2D-H4-CHU-ROBUST2 | 2 | D | H4: break beats near-miss | CHoCH up, bearish state | +1 | robust2 | SPY+QQQ | 60 min | near-misses | Delta |
| 61 | T2D-H4-CHD-ROBUST1 | 2 | D | H4: break beats near-miss | CHoCH down, bullish state | -1 | robust1 | SPY+QQQ | 60 min | near-misses | Delta |
| 62 | T2D-H4-CHD-ROBUST2 | 2 | D | H4: break beats near-miss | CHoCH down, bullish state | -1 | robust2 | SPY+QQQ | 60 min | near-misses | Delta |
| 63 | T2D-H6-UP-ROBUST1 | 2 | D | H6: retest beats level-free pullback | retest of a level broken upward | +1 | robust1 | SPY+QQQ | 60 min | level-free pullbacks | Delta |
| 64 | T2D-H6-UP-ROBUST2 | 2 | D | H6: retest beats level-free pullback | retest of a level broken upward | +1 | robust2 | SPY+QQQ | 60 min | level-free pullbacks | Delta |
| 65 | T2D-H6-DN-ROBUST1 | 2 | D | H6: retest beats level-free pullback | retest of a level broken downward | -1 | robust1 | SPY+QQQ | 60 min | level-free pullbacks | Delta |
| 66 | T2D-H6-DN-ROBUST2 | 2 | D | H6: retest beats level-free pullback | retest of a level broken downward | -1 | robust2 | SPY+QQQ | 60 min | level-free pullbacks | Delta |
| 67 | T2D-H8-UP-ROBUST1 | 2 | D | H8: correction beats no-correction trend time | 25% correction in a bullish leg | +1 | robust1 | SPY+QQQ | 60 min | matched trend-state times with no correction | Delta |
| 68 | T2D-H8-UP-ROBUST2 | 2 | D | H8: correction beats no-correction trend time | 25% correction in a bullish leg | +1 | robust2 | SPY+QQQ | 60 min | matched trend-state times with no correction | Delta |
| 69 | T2D-H8-DN-ROBUST1 | 2 | D | H8: correction beats no-correction trend time | 25% correction in a bearish leg | -1 | robust1 | SPY+QQQ | 60 min | matched trend-state times with no correction | Delta |
| 70 | T2D-H8-DN-ROBUST2 | 2 | D | H8: correction beats no-correction trend time | 25% correction in a bearish leg | -1 | robust2 | SPY+QQQ | 60 min | matched trend-state times with no correction | Delta |
| 71 | T2R-H1-UP | 2 | R | H1: major break beats internal break | upward break of a major swing high | +1 | primary | SPY+QQQ | 60 min | matched internal breaks | Delta(200d up) - Delta(200d down) |
| 72 | T2R-H1-DN | 2 | R | H1: major break beats internal break | downward break of a major swing low | -1 | primary | SPY+QQQ | 60 min | matched internal breaks | Delta(200d up) - Delta(200d down) |
| 73 | T2R-H2-RES | 2 | R | H2: real swing beats placebo level | first touch of a major swing high (resistance) | -1 | primary | SPY+QQQ | 60 min | placebo level touches | Delta(200d up) - Delta(200d down) |
| 74 | T2R-H2-SUP | 2 | R | H2: real swing beats placebo level | first touch of a major swing low (support) | +1 | primary | SPY+QQQ | 60 min | placebo level touches | Delta(200d up) - Delta(200d down) |
| 75 | T2R-H3-PL | 2 | R | H3: protected level beats non-protected swing | first touch of the protected low, bullish state | +1 | primary | SPY+QQQ | 60 min | matched non-protected swing touches | Delta(200d up) - Delta(200d down) |
| 76 | T2R-H3-PH | 2 | R | H3: protected level beats non-protected swing | first touch of the protected high, bearish state | -1 | primary | SPY+QQQ | 60 min | matched non-protected swing touches | Delta(200d up) - Delta(200d down) |
| 77 | T2R-H4-BOSU | 2 | R | H4: break beats near-miss | BOS up, bullish state | +1 | primary | SPY+QQQ | 60 min | near-misses | Delta(200d up) - Delta(200d down) |
| 78 | T2R-H4-BOSD | 2 | R | H4: break beats near-miss | BOS down, bearish state | -1 | primary | SPY+QQQ | 60 min | near-misses | Delta(200d up) - Delta(200d down) |
| 79 | T2R-H4-CHU | 2 | R | H4: break beats near-miss | CHoCH up, bearish state | +1 | primary | SPY+QQQ | 60 min | near-misses | Delta(200d up) - Delta(200d down) |
| 80 | T2R-H4-CHD | 2 | R | H4: break beats near-miss | CHoCH down, bullish state | -1 | primary | SPY+QQQ | 60 min | near-misses | Delta(200d up) - Delta(200d down) |
| 81 | T2R-H6-UP | 2 | R | H6: retest beats level-free pullback | retest of a level broken upward | +1 | primary | SPY+QQQ | 60 min | level-free pullbacks | Delta(200d up) - Delta(200d down) |
| 82 | T2R-H6-DN | 2 | R | H6: retest beats level-free pullback | retest of a level broken downward | -1 | primary | SPY+QQQ | 60 min | level-free pullbacks | Delta(200d up) - Delta(200d down) |
| 83 | T2R-H8-UP | 2 | R | H8: correction beats no-correction trend time | 25% correction in a bullish leg | +1 | primary | SPY+QQQ | 60 min | matched trend-state times with no correction | Delta(200d up) - Delta(200d down) |
| 84 | T2R-H8-DN | 2 | R | H8: correction beats no-correction trend time | 25% correction in a bearish leg | -1 | primary | SPY+QQQ | 60 min | matched trend-state times with no correction | Delta(200d up) - Delta(200d down) |

## 6. Decision rules
- **Predictive gate (Tier 1):** Delta > 0 with a Holm-adjusted p-value below the family's alpha
  (P: 0.035 over its confirmatory tests; I: 0.015 over its confirmatory tests).
- **Economic gate:** V = mean event outcome minus one round-trip cost, reported at the base cost and
  at twice it; the 2x value must stay positive, and Delta > 0. A positive V with Delta near zero is
  drift and does not count. **Costs with units** (rules section 6, Q26): cost per side 1 cent (base)
  or 2 cents (stress) per real share; round trip 2 sides x 1 cent = 2 cents (base) and 2 sides x 2
  cents = 4 cents (stress) per real share; one event's cost in ATR15 units = round-trip cents / (F x
  ATR15(t) in cents), F the split factor at the trade time; "twice the cost" = twice the base = the
  stress round trip (4 cents); delta (Q24) = 2 x the mean stress round-trip cost in ATR15 units over
  the Stage 2 events. Example: ATR15 = 0.60 (60 cents), F = 1: stress 4/60 = 0.0667 ATR15, base 2/60
  = 0.0333 ATR15.
- **Reverse sign:** a significantly negative Delta is reported as a reverse-sign finding; the
  economic gate then uses -d.
- **Stability:** same sign as the full-sample Delta in at least two thirds of the eligible years
  2018 to 2024 (rules Q25).
- **Tier 2:** Benjamini-Yekutieli at 10% over the 42 Tier 2 tests; passing results are
  "exploratory" whatever their size and never become Tier 1 inside Lab 5.
- **Max-T** only for a quoted "best of three definitions" result.

## 7. Label ladder (each step needs the one before it)
1. **Estimation-only:** failed the power gate (or underpowered); "no conclusion", never "no edge".
2. **Supported in the development sample:** Tier 1 pass, yearly stability and the economic gate.
3. **Prospectively confirmed:** consistent in P1, analysed once on the pre-registered date.
4. **Strategy-validated:** a Lab 6 result on P2.

Side labels: "not testable: controls not balanced"; "exploratory" (Tier 2 pass); "reverse-sign";
"repeat of an earlier lab" (H4, H6).

## 8. Power gate (Stage 2, counts and blind variances only)
delta = 2 x the measured stress round-trip cost (planning 0.15 ATR15); DEFF and sigma measured on
the control pool without event labels (planning 1.3 and 1.5 ATR15). A Tier 1 test is confirmatory
only if N >= DEFF x ((z(1 - a/2) + z(0.80)) x sigma / delta)^2 at a = 0.035/14 (P) or 0.015/28 (I).
Planning values: about 1,900 pooled events, about 2,400 single-instrument events. Details in rules
section 9.

## 9. Gates
| Gate | Stage | Passes when | Who |
| --- | --- | --- | --- |
| G0 | Stage 0: pre-registration | The owner approves this plan, the rules, the Q defaults (or changes them) and the chart-review thresholds. Re-hash after any change. **Approved 2026-12-08 with five revisions; Q45 to Q49 approved and Stage 1A go-ahead given (2026-12-08)** | Owner |
| G1 | **Superseded by Amendment A1 (Q63): replaced by by-eye overlay notes and the sequential replay; no thresholds applied.** Stage 1A: detectors for S0 to S6 at their defaults and 24-chart review (no outcomes) | The owner picks the primary and two robustness definitions and the trend reading per hypothesis from chart agreement and lag; failing definitions dropped; each may be revised once (v2, a grid value) on 12 new charts. Re-hash with the choices | Owner |
| G2 | Stage 1B: event infrastructure and null calibration (no outcomes) | Unit, causality (cut and recompute) and lock tests pass; random-walk and date-shuffled runs show false-positive rates near nominal; futures sample audited if one is available | Checks |
| G3 | Stage 2: counts, power, balance (no outcomes) | Counts, blind sigma and DEFF, measured delta, balance feasibility, power gate, 12 event charts per hypothesis. **The final 84-test list and labels are hashed. Nothing changes after this hash** | Owner |
| G4 | Stage 3: the single analysis run on 2016 to 2024 | Tier 1 and Tier 2 results, gross and net, Delta and V separately, intervals, stability, delay curves and lags; verdict first; independent review | Owner and reviewer |
| G5 | Stage 4: prospective plan | P1 analysis date applied to supported tests only; snapshot collection only with the owner's approval; nothing in P1 opened before the date | Owner |

Stage 5 (synthesis) follows G5: a separate Lab 6 proposal only if a behavior is prospectively
confirmed; otherwise Lab 5 closes with what it learned.

## 10. Freeze rule
After the Stage 2 hash (gate G3) **nothing changes**: no test, definition, control, covariate,
tolerance, horizon, cost, alpha, label rule or event rule. The analysis runs once. A mistake found
after the hash is reported with the result and fixed only in a new, separately counted plan. Before
G3, every change is logged with its reason, made without outcomes, and re-hashed.

## 11. What is not in Lab 5
H5, H7, H9 to H12; swing holds of days; futures tests; options; any request after 2024-12-31 16:00
ET; any scheduled task; any purchase or sign-up.

**Changed by the owner's Revision 3 decisions (2026-12-08, rules section 11):** multi-session holds
are now in scope as a second confirmatory ledger (Ledger B, proposed 1% of the 5% family-wise
budget; Ledger A, intraday, 4%), not restricted to countertrend corrections. Futures stay out of
Lab 5's tests but on the roadmap (data availability investigated from public documents only). The
84-test list below is unchanged; 144 is a ceiling, not a target. A sequential replay (20 official
episodes, 2 practice) comes before any new detector.

## 12. Approval
- [x] Owner approved rules v1.0 and every Q default except Q4, Q5, Q26, Q27 and Q31, which were
  revised (2026-12-08, Stage 0 revision 2); Q14 recorded unchanged.
- [x] Owner approved this plan, the 84-test list and the error budget (2026-12-08).
- [x] Owner approved the chart-review pass thresholds (2026-12-08).
- [x] Owner approved the defaults of the new gaps Q45 to Q49 as proposed (2026-12-08).
- [x] Owner supplied Revision 1's seven structure definitions (2026-12-08); Q1 and Q2 resolved; rules section 4 replaced (Stage 0 revision 1).
- [x] Stage 1A go-ahead (2026-12-08): structure detectors and chart packet, outcome-blind; stop at gate G1A.
- [ ] ~~Owner's marked chart form returned; scoring run once (gate G1).~~ Superseded by Amendment
  A1 (Q63, 2026-12-08): the review was not completed as specified; the thresholds stay on record,
  unused; the scorer refuses to run; the sealed files stay closed.
- [x] Amendment A1 (Q63) approved (2026-12-08).
- [x] Revision 3 approved as the roadmap, with the owner's decisions in rules section 11 (2026-12-08).
- [x] Replay tool development approved; Stage 1B may continue (2026-12-08).
- [ ] Owner tests the practice replay build and approves the interface (gate G-R1). The official
  replay does not start before this.
- [x] Amendment A2 (2026-12-09): allocation of 101 tests, ledgers 2.5% / 2.5% (rules section 16).
