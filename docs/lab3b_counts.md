# Lab 3b stage 2: counts, checks and detector charts (TRAIN only, no performance numbers)

Date: 2026-12-07. Rules: Lab 3 v1.2 (hash checked) with the Lab 3b 5m trigger, rules v1.1 (hash
checked). Plan revision 2: 6 primary tests (long B, C, B+C × exits A and B5), running total 474.
TRAIN 2016-01-04 to 2020-12-04, SPY, QQQ, IWM, DIA. **No exit was simulated and no outcome was
computed.** TEST stays locked.

## Checks
- **Rules hashes:** v1.2 (`results/rules_lab3.sha256`) and Lab 3b v1.1 (`results/rules_lab3b.sha256`)
  checked by code before every run.
- **Regression:** with the v1.2 15m trigger (`trigger="15m"`), the Lab 3b module reproduces
  `lab3.detector` exactly on all 16 symbol × setup × direction runs: per-bar state, every setup
  and its fate, every signal.
- **Causality on real TRAIN data: PASS, 400 of 400** (25 cuts per symbol × B, C × long, short).
  All 100 cuts fall inside a 5m bar (random minute and second), so partial 5m and 15m bars are
  exercised. Compared before each cut: 5m bars, atr5, the armed level per 5m bar, the 15m
  state, setups, signals (`results/lab3b_causality.json`).
  - This check found one bug, fixed before any count was taken: in a
    run cut inside a 15m bar, the completed 5m bars of that unfinished 15m bar were not
    checked (a live detector would check them). Now they are, against the state at the last
    15m close.
- **Random-walk detector check: PASS.** Synthetic minutes, volatility matched per symbol: every
  setup type fires, causality 0 of 40 failed (`results/lab3b_random_walk_detector.json`).
  The excess part runs at stage 3.
- **Unit tests: 45 pass** (36 earlier + 9 new in `tests/test_lab3b.py`). New: both rule hashes;
  15m mode equals Lab 3; 5m signals fill at the next 5m open and only from armed bars (Q1); stop
  uses atr15 of the last completed 15m bar (Q3); C's P runs through the 5m signal bar (Q4);
  long/short mirror; no partial 5m bar after a mid-bar cut; causality on synthetic data; time
  stop on the 5m bar at the entry's time two sessions later (Q7); the 5m runner exits at the next
  5m open after a 5m close below the previous 5m low (Q8).

## Attrition (all four symbols)
| | B long | B short | C long | C short |
| --- | --- | --- | --- | --- |
| Setups pending | 879 | 795 | 1,488 | 1,112 |
| Ended: line drop / new swing high | 329 | 278 | 616 | 497 |
| Ended: replaced (B) | 319 | 314 | n/a | n/a |
| Ended: HL break / trend lost | 19 / 32 | 22 / 39 | 130 / 76 | 114 / 64 |
| 5m signals | 180 | 142 | 666 | 437 |
| of which inside a 15m bar / at a 15m close | 136 / 44 | 110 / 32 | 576 / 90 | 369 / 68 |
| 15m trigger without a 5m trigger (Q9) | 0 | 0 | 0 | 0 |
| Skipped: under 1.0R to target | 63 | 62 | 442 | 296 |
| Skipped: no target / other | 42 / 3 | 5 / 3 | 84 / 8 | 0 / 2 |
| Tradable (upper bound) | 72 | 72 | 132 | 139 |
| One trade at a time, floor | 57 | 63 | 123 | 124 |

The 1.0R minimum removes most C signals (442 of 666 long): the 5m trigger fires earlier, but T
often stays less than 1R away because C's stop sits far below (median 3.0 atr15).

## Counts per configuration (floor; the true count lies between floor and upper bound)
| Config | Primary test | Trades floor (upper) | Episodes | Clusters | 4h aligned / not (tag) | Lab 3 at 15m: trades (clusters) | MDE at SD 1.3R, strict / loose (clusters) | MDE at SD 1.8R, strict / loose (clusters) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B long | yes | 57 (72) | 57 | 47 | 25 / 32 | 49 (44) | 0.61 / 0.47 | 0.85 / 0.65 |
| C long | yes | 123 (132) | 123 | 94 | 57 / 66 | 91 (66) | 0.43 / 0.33 | 0.60 / 0.46 |
| B+C long | yes | 177 (201) | 174 | 114 | 82 / 95 | 136 (92) | 0.39 / 0.30 | 0.55 / 0.42 |
| B short | descriptive | 63 (72) | 63 | 44 | 21 / 42 | 49 (35) | 0.63 / 0.49 | 0.88 / 0.67 |
| C short | descriptive | 124 (139) | 124 | 82 | 25 / 99 | 90 (64) | 0.46 / 0.36 | 0.64 / 0.50 |
| B+C short | descriptive | 175 (197) | 175 | 97 | 42 / 133 | 129 (78) | 0.43 / 0.33 | 0.60 / 0.46 |

Strict = Holm's first step over 6 (alpha 0.05/6), loose = alpha 0.05, one-sided, 80% power; SD is
Lab 3's measured range. **Every primary configuration clears the 30-trade bar.** The smallest
detectable effect is still 0.3 to 0.85R per trade, 2 to 6 times Lab 3's best lead (+0.14R).
By year (floor, long): B 9/12/6/12/18, C 28/24/19/26/26, B+C 37/35/25/37/43 (2016 to 2020).
Files: `results/lab3b_attrition.csv`, `results/lab3b_episodes_mde.csv`, `results/lab3b_counts_by_year.csv`.

## Entry timing against the v1.2 15m trigger, and cost as a share of 1R
| Config | Earlier | Same bar | No 15m trigger at all | Median minutes earlier (IQR) | Median 1R, 5m (Lab 3 15m) | Cost share of 1R at 1c / 2c, median (p90) |
| --- | --- | --- | --- | --- | --- | --- |
| B long | 60% | 16% | 25% | 10 (5-10) | 54c (67c) | 3.7% (10.7%) / 7.4% (21.5%) |
| C long | 85% | 5% | 11% | 10 (10-10) | 84c (93c) | 2.4% (4.6%) / 4.8% (9.2%) |
| B+C long | 77% | 9% | 15% | 10 (5-10) | 72c (82c) | 2.8% (6.5%) / 5.5% (12.9%) |
| B+C short | 67% | 14% | 19% | 10 (5-20) | 89c (101c) | 2.3% (5.4%) / 4.5% (10.8%) |

- The 5m entry is never later than the 15m entry would have been, and usually 5 to 10 minutes
  earlier. 11% to 25% of the 5m trades are setups the 15m rule would never have triggered (the
  setup was cancelled, replaced or expired first), so Lab 3b is partly a different set of trades.
- 1R is about 12% smaller than at 15m. Costs remain small at the median, but on B the worst tenth
  of trades pay over 10% of 1R at 1 cent and over 20% at 2 cents: the 2-cent run matters for B.
- File: `results/lab3b_timing_and_cost_share.csv`. Price difference between the two entries is
  held back for stage 3.

## Rate against the owner's 2 to 3 trades a week
| Rules | Floor trades | Per year | Per week |
| --- | --- | --- | --- |
| B+C long (5m), the primary tests | 177 | 36.0 | 0.71 |
| B+C both directions (5m) | 352 | 71.6 | 1.42 |
| A (Lab 2, 15m) + B+C (5m), both directions | 386 | 78.5 | 1.56 |
| Lab 3 A+B+C at 15m, for comparison | 299 | 60.8 | 1.20 |
| Owner | 496-745 | 104-156 | 2-3 |

The 5m trigger raises the rate by about 30% but stays below the owner's 2 to 3 a week (about
half to three quarters of it across both directions; about a quarter to a third on the long-only
tests). As before, that is a finding about the rules, not a reason to loosen them.

## Detector charts (owner review)
`results/lab3b_detector_check_B/` and `results/lab3b_detector_check_C/`: 12 random tradable
signals per setup (seed 1304), each with an `index.csv`. Top panel: the 15m bars closed at the
5m signal (pivots, line or L, pending marker). Bottom panel: 5m bars up to the entry bar, the
armed time, the 5m trigger bar, R or L, the trigger line (+0.15 × atr5), stop, target, HL, and
the entry arrow. Nothing after the entry bar is drawn.

**Stop: no exit simulated, no performance number. Stage 3 waits for the owner's approval of the
charts.**
