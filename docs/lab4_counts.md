# Lab 4 stage 2: data, counts and checks (TRAIN only, no performance numbers)

Date: 2026-12-07. Rules v1.2 (Setups B and C), Lab 3b v1.1 (5m trigger), Lab 4 rules v1.1 and plan
revision 2, all hash-checked by code before every run. **TRAIN 2016-01-04 to 2024-12-31.** The
holdout 2025-01-01 to 2026-12-04 stays locked; nothing after the close of 2024-12-31 was requested.
**No exit was simulated and no outcome was computed.** Counts are one-trade-at-a-time **floors**
(every trade held to its 2-day time stop); the tradable count beside them is the upper bound.

## Checks
| Check | Result | File |
| --- | --- | --- |
| Rules hashes (Lab 3, Lab 3b, Lab 4) | match; scripts refuse on mismatch | `results/rules_lab4.sha256` |
| Holdout lock on the new window | unit tests: TRAIN close allowed, any later request refused, unlock refused without Lab 4's frozen spec | `tests/test_lab4.py` |
| Regression, old four, 2016-01-04 to 2020-12-04 | **PASS**: 283 of 283 Lab 3 trades (15m) and 383 of 383 Lab 3b trades (5m) identical in signal, entry, stop, target, exit and net R; cost per real share equals the flat 1 cent there (F = 1) | `results/lab4_regression.json` |
| Causality, new symbols | **PASS**, 1,125 of 1,125: 25 cuts per symbol, all inside a 5m bar; 500 checks 15m, 500 checks 5m, 125 earnings-gap tag | `results/lab4_causality.json` |
| Random-walk detector check | **PASS**: synthetic minutes matched to each new symbol (own sessions and start price) produce trades at rates similar to the real data; causality 0 failures | `results/lab4_random_walk_detector.json` |
| Unit tests | 50 pass | `tests/` |

The random-walk excess check (zero inside the interval) needs exits and the benchmark and runs at
stage 3, before any real performance number.

## Data coverage
All nine symbols: every calendar session present from the first session to 2024-12-31, regular-
session minute coverage 99.5 to 99.99 percent, no session missing. Sessions below the half-coverage
flag: PLTR 2, all others 0. DIA has the lowest coverage (99.5 percent, 5th-percentile session 97.7
percent). PLTR starts 2020-09-30 (1,070 sessions, about 214 weeks). `results/lab4_coverage.csv`.

**Splits found** (split factor F = real share / adjusted share, from raw and split-adjusted daily
bars), exactly the list in rules section 4: TSLA 15 to 3 (2020-08-31) to 1 (2022-08-25); AAPL 4 to 1
(2020-08-31); NVDA 40 to 10 (2021-07-20) to 1 (2024-06-10). All others F = 1 throughout.
Cost check (B+C long): median 1R is 3.6 dollars per real NVDA share (16 cents per adjusted share).
At 1 cent per real share the round trip is about 0.6 percent of 1R; a flat 1 cent per adjusted share
would have been about 12 percent. `results/lab4_cost_share.csv`.

## Counts (one-trade floor), TRAIN 2016 to 2024
| Trigger | Config | Dir | TSLA | GLD | PLTR | AAPL | NVDA | **New five** | SPY | QQQ | IWM | DIA | Old four | Nine |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 15m | B | long | 20 | 23 | 17 | 34 | 20 | **114** | 27 | 19 | 20 | 26 | 92 | 206 |
| 15m | C | long | 52 | 63 | 21 | 43 | 47 | **226** | 43 | 41 | 52 | 50 | 186 | 412 |
| 15m | B+C | long | 69 | 85 | 35 | 73 | 66 | **328** | 69 | 57 | 72 | 74 | 272 | 600 |
| 5m | B | long | 31 | 35 | 21 | 39 | 34 | **160** | 32 | 30 | 26 | 30 | 118 | 278 |
| 5m | C | long | 76 | 85 | 30 | 53 | 58 | **302** | 52 | 53 | 79 | 72 | 256 | 558 |
| 5m | B+C | long | 101 | 116 | 49 | 90 | 89 | **445** | 83 | 80 | 104 | 100 | 367 | 812 |
| 15m | B+C | short | 71 | 64 | 37 | 61 | 64 | 297 | 61 | 49 | 67 | 64 | 241 | 538 |
| 5m | B+C | short | 92 | 98 | 49 | 82 | 84 | 405 | 83 | 76 | 92 | 85 | 336 | 741 |

Bold = the six primary tests (new five, long). **Every primary configuration has well over 30 trades**
(smallest: B long 15m, 114), so all six can be labelled. Per setup and per direction for shorts:
`results/lab4_counts.csv`; attrition (pending, skipped and why, blocked by an open trade):
`results/lab4_attrition.csv`.

By year, B+C long on the new five (15m / 5m): 2016 25/34, 2017 32/47, 2018 25/33, 2019 30/43, 2020
32/43, 2021 44/66, 2022 50/61, 2023 37/51, 2024 53/67. More than half of the trades are in 2021 to
2024, the years added by revision 2 (PLTR included). `results/lab4_counts_by_year.csv`.

## Power at the real counts (MDE, 80 percent power, clusters, SD 1.3 to 1.8R)
Primary line, long: B 15m 0.42 to 0.44R per trade (102 clusters), C 15m 0.32 to 0.34R (178), B+C
15m 0.29 to 0.30R (216); B 5m 0.36 to 0.39R (134), C 5m 0.28 to 0.29R (232), B+C 5m 0.26 to 0.27R
(267). (Strict Holm step at SD 1.3 against loose step at SD 1.8.) The leads so far were +0.02 to
+0.10R over random, so TRAIN can detect only an effect about three times larger.
`results/lab4_episodes_mde.csv`.

## Rate against the owner (2 to 3 trades a week)
| What | Floor per week | Upper per week |
| --- | --- | --- |
| B+C both directions, nine symbols, 15m | **2.51** | 2.64 |
| B+C both directions, nine symbols, 5m | **3.43** | 3.79 |
| B+C long, nine symbols, 15m / 5m | 1.33 / 1.79 | 1.39 / 1.99 |
| B+C long, new five (primary), 15m / 5m | 0.72 / 0.98 | 0.77 / 1.09 |

Over nine symbols the rules now fire at about the owner's rate: 2.5 a week at 15m, 3.4 at 5m (both
directions, Setup A not included). Each symbol gives about 0.3 (15m) to 0.45 (5m) a week, much the
same across ETFs and single stocks. `results/lab4_rate_vs_owner.csv`, `results/lab4_rate_per_symbol.csv`.

## Earnings-gap proxy (tag)
The rule as frozen (overnight gap above 3 x ATR(14, daily) known at the previous close) flags very
few sessions: 4 to 7 per new symbol over nine years (TSLA 6, GLD 4, PLTR 6, AAPL 7, NVDA 7) and 1 to 3
per old ETF. TSLA alone reported about 36 quarterly earnings in that time, so **the proxy catches
only the largest earnings gaps.** No trade's entry session is a flagged session. At most 4 B+C long
trades on the new five (5m) have a flagged gap inside the time-stop window (an upper bound until
the real exits are known at stage 3). The split will be too small to say anything. Reported as
found; the rule is not changed. `results/lab4_gap_tags.csv`.

## Charts (owner review)
12 per setup, new symbols only, 6 from each trigger (seed 1405), stopping at the entry bar:
`results/lab4_detector_check_B/` and `results/lab4_detector_check_C/` (with `index.csv`). They
cover all five new symbols, longs and shorts, 2016 to 2024. Prices are split-adjusted (2017 NVDA
shows about 2.65 dollars). Tradable signals on the new symbols in the pools: B 219 (15m) and 320
(5m), C 476 (15m) and 655 (5m).

## Process note
Stage 2 under plan revision 1 (2016 to 2020 window) had produced its counts and charts when the
owner's revision 2 arrived. It was stopped, its outputs were discarded uncommitted and not
reported, and everything above was rerun on the revision 2 window. No exit was simulated in
either run.
