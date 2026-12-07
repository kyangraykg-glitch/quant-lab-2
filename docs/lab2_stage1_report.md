# Lab 2 stage report: data, detector, checks (no performance numbers)

Date: 2026-12-07. Scope approved by the owner: TRAIN data and bars, the causality test, the
random-walk check, and 12 detector charts. **No exits, costs, returns or benchmarks have been
computed.** TEST minutes were never requested or loaded.

## 1. Data (TRAIN, 2016-01-04 to 2020-12-04)
Source: Alpaca SIP 1-minute bars, adjustment `all` (Q1). Report: `results/lab2_data_report.json`.

| | SPY | QQQ |
| --- | --- | --- |
| Sessions (NYSE calendar) | 1,241 (10 early closes) | 1,241 |
| Sessions with no data | 0 | 0 |
| Regular-session minutes missing | 65 of 482,190 | 115 of 482,190 |
| 15m bars | 32,146 | 32,144 (2 bars with no minutes at all) |
| 15m bars under half coverage (flagged) | 5 | 6 |
| 1h bars / 4h bars | 8,657 / 2,472 | same |

## 2. Checks
- **Unit tests** (`python -m pytest -q`): 14 pass. They cover session cuts (full day and
  early close, 1h and 4h boundaries), pre-market removal, a forming bar being invisible after
  truncation, pivot confirmation lag and ties, the TEST lock (flag and hash both required) and
  the loader never asking for TEST minutes, next-open fills, the short side being the exact
  mirror of the long side, causality on synthetic data, and a deliberately leaky detector
  (pivots usable without the N-bar lag) that the causality check must catch. It does.
- **Causality on real TRAIN data** (`scripts/causality_check.py`,
  `results/lab2_causality.json`): **PASS**, 500 checks (25 random cuts
  per symbol at arbitrary minute times, 5 entry variants, 2 directions, 2 symbols), 0 failures.
  Every per-bar state (1h and 4h trend, HL, S, T, setup state), every arm and every signal
  before the cut matched the full run exactly.
  The first run FAILED 6 of 500. Cause: a bug in my code, not in the rules. A trigger only fired
  if the next 15m bar already existed, so on the last bar before a cut the setup stayed
  "armed" while the full run had fired. Fixed (the signal now fires on the bar close; the entry
  is filled from the next bar when it exists), a regression test was added, and the whole check
  was rerun. Signal counts did not change, except one extra ABL long signal on the last TRAIN
  bar that has no next bar and so cannot be traded.
- **Random-walk check, detector part** (`scripts/random_walk_check.py`,
  `results/lab2_random_walk_detector.json`): synthetic minutes with volatility matched to SPY
  and QQQ by minute of session, same sessions, fixed seed. Bars, detector and causality run
  cleanly: 200 causality checks (10 cuts x 5 variants x 2 directions x 2 series), 0 failures.
  The **excess-R half of this check needs exits and the matched benchmark (stage 4) and has
  not been run.** It will run before any real result is computed.

## 3. Detector counts (descriptive, raw signals)
"Raw" means before the one-trade-at-a-time rule (Q6), which needs exits. "Tradable" removes
signals whose next open is already beyond the stop or the target, or that have no next bar. Pooled over SPY and QQQ.
Full table: `results/lab2_detector_counts.csv`.

| Variant | Long raw | Long tradable | Short raw | Short tradable | Q3 skips long | Q3 skips short |
| --- | --- | --- | --- | --- | --- | --- |
| E1 (N=2, wick) | 246 | 234 | 73 | 72 | 60 | 0 |
| E2 (N=2, close) | 251 | 239 | 74 | 73 | 60 | 0 |
| E3 (N=3, wick) | 190 | 183 | 53 | 51 | 81 | 0 |
| E4 default (N=3, close) | 197 | 190 | 53 | 51 | 81 | 0 |
| ABL (no trend filter) | 1,272 | 1,223 | 698 | 674 | 266 | 13 |


### Per symbol and direction (raw signals / tradable signals / Q3 skips)

| Variant | SPY long | QQQ long | SPY short | QQQ short |
| --- | --- | --- | --- | --- |
| E1 | 124 / 118 / 24 | 122 / 116 / 36 | 40 / 39 / 0 | 33 / 33 / 0 |
| E2 | 128 / 122 / 24 | 123 / 117 / 36 | 41 / 40 / 0 | 33 / 33 / 0 |
| E3 | 101 / 98 / 41 | 89 / 85 / 40 | 25 / 24 / 0 | 28 / 27 / 0 |
| E4 | 103 / 100 / 41 | 94 / 90 / 40 | 25 / 24 / 0 | 28 / 27 / 0 |
| ABL | 646 / 618 / 130 | 626 / 605 / 136 | 333 / 323 / 3 | 365 / 351 / 10 |

### Why setups were cancelled before a signal (E4 default, arms that did not trigger)

| Symbol | Direction | Arms | Signals | HL break | Trend lost | Levels changed | Expired |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SPY | long | 182 | 103 | 17 | 11 | 51 | 0 |
| SPY | short | 93 | 25 | 2 | 4 | 62 | 0 |
| QQQ | long | 157 | 94 | 19 | 8 | 36 | 0 |
| QQQ | short | 84 | 28 | 4 | 5 | 47 | 0 |

Q3 skips per symbol are also in the counts file; each skip is listed in `results/lab2_q3_skips.csv`.
Shorts have almost no Q3 skips because the target search looks back through all earlier
swing lows, and in a rising 2016-2020 market an older low below price nearly always exists.

On the random walk (no edge by construction) the E4 detector finds 136 long and 118 short
tradable signals (SPY-like plus QQQ-like series), against 190 and 51 on real data.

## 4. Things the owner should know before stage 4
1. **Short tests will have fewer than 100 trades.** Even before the one-trade-at-a-time rule,
   E1 to E4 and XB to XD shorts have 51 to 73 tradable signals pooled. Under the pre-registered
   bar (at least 100 trades) those 7 short tests cannot pass, whatever they show. Only the
   short ablation has enough. This is a fact about 2016-2020 (few periods where both 1h and
   4h made lower highs and lower lows), not a result.
2. **Targets are close.** The target is the most recent confirmed 1h swing high above price,
   which is often a minor high just overhead. For E4 tradable signals the target sits a median
   0.87R from the entry for longs (57 percent under 1R) and 0.34R for shorts (73 percent under
   1R). This is geometry known at entry, not an outcome, but it shapes what exits A to D can
   achieve. See charts 03, 09 and 10.
3. **Levels move while a setup waits.** Under the approved rule S and T are recomputed every
   bar, and a change cancels the setup. "Levels changed" is the most common cancel reason
   (about 60 percent of E4 cancels). Two causes: a new 1h pivot confirms while armed (73
   cases), or the close drops below a more recent minor swing high, which then becomes T (115
   cases). A config switch `detector.lock_levels_at_arm` exists (default `false`, the approved
   rule). Locking would change E4 tradable counts only slightly (long 190 to 194, short 51 to
   54). Not changed; owner's call.
4. **Entries come fast after arming.** Median time from arming (first trade below S) to the
   signal is 15 minutes for longs and the same bar for shorts (Q9 allows that). So many entries
   are a quick wick through the level rather than a slower retest.

## 5. Detector charts
`results/detector_check/01_...png` to `12_...png`, with `index.csv`. 12 random tradable E4
signals (seed 12) across SPY and QQQ, long and short. Each chart has a 1h panel (bars closed by
the signal, confirmed 1h pivots as black triangles, confirmed 4h pivots as orange circles, and
the S, T and HL lines) and a 15m panel (up to and including the entry bar, with support,
trigger, target, HL, stop, the arming bar, the signal bar and the entry arrow). The charts stop
at the entry bar on purpose, so no outcome is shown.

### Chart list

| Chart | Symbol | Direction | Signal (ET) | Support | Target | HL/LH | Stop | Target distance | Depth |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | QQQ | long | 2017-02-08 10:00 | 117.64 | 118.23 | 117.11 | 117.51 | 1.60R | 50-62 |
| 02 | QQQ | long | 2017-02-24 10:00 | 121.10 | 122.10 | 120.97 | 120.94 | 3.14R | 62-79 |
| 03 | SPY | long | 2017-05-16 12:30 | 208.15 | 208.36 | 206.90 | 207.96 | 0.66R | 38-50 |
| 04 | QQQ | short | 2017-08-18 16:00 | 132.96 | 132.03 | 133.49 | 133.24 | 0.86R | <38 |
| 05 | SPY | long | 2018-06-08 15:30 | 245.34 | 245.76 | 244.05 | 245.05 | 0.55R | 38-50 |
| 06 | SPY | long | 2018-06-11 14:30 | 246.37 | 246.65 | 244.05 | 246.14 | 0.88R | >100 |
| 07 | SPY | long | 2018-06-12 14:00 | 246.37 | 246.72 | 245.90 | 246.15 | 0.79R | <38 |
| 08 | SPY | long | 2018-08-28 15:00 | 256.02 | 256.48 | 252.11 | 255.82 | 1.63R | <38 |
| 09 | SPY | long | 2018-08-29 09:45 | 256.02 | 256.48 | 255.58 | 255.79 | 0.50R | <38 |
| 10 | QQQ | short | 2018-10-24 14:45 | 160.66 | 160.04 | 165.07 | 161.46 | 0.08R | 79-100 |
| 11 | SPY | short | 2019-05-08 09:45 | 258.14 | 257.74 | 262.88 | 258.94 | 0.09R | >100 |
| 12 | SPY | long | 2020-02-12 14:45 | 306.42 | 306.66 | 304.36 | 306.10 | 0.44R | <38 |

## 6. Next step (needs owner approval)
Owner reviews the charts and points 1 to 4. Detector fixes are allowed at this point (no
performance numbers exist yet); each fix would be committed and logged here. Then stage 4:
exits, costs, matched random benchmark, block bootstrap, Holm, MDE, and the excess-R half of
the random-walk check.
