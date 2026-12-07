# Lab 2 stage report, rules v1.2 (no performance numbers)

Date: 2026-12-07. Plan revision 3 / rules v1.2 (`results/lab2_plan.md` section 15,
`docs/rules.md` section 5 and 13). **No exits, costs, returns, R outcomes, win rates or
benchmarks have been computed.** TEST minutes were never requested or loaded. The v1.1 stage
report stays in `docs/lab2_stage1_report.md`; v1.1 outputs were kept with a `_v1_1` suffix.

## 1. What changed in v1.2 (owner detector review)
1. A setup **arms only after price trades at least 1.0 x ATR(14, 15m) below S** (above S for
   shorts). Implemented as a new DIP state: the dip starts on the first trade below S after a
   close above S (the old arm rule, which also starts the 52-bar Q8 clock); it arms on the
   first bar whose low reaches S - 1.0 x atr15 of that bar; a dip that closes back above S
   before reaching that depth ends ("shallow dip").
2. A trade is **skipped if its target is under 1.0R** from the entry open (raw open, before
   costs).
3. **Episodes**: tradable signals with the same symbol, direction and support level within 2
   sessions of the episode's first signal are one episode. **Clusters** join SPY and QQQ
   episodes of the same direction within 2 sessions. Single values, no grids.

## 2. Checks
- Unit tests: 17 pass (3 new: the arm depth and 1R minimum hold on every signal; episode and
  cluster grouping on a hand-made case; the time-stop calendar, including Thanksgiving and an
  early close).
- **Causality on real TRAIN data**: **PASS**, 500 checks (25 random cuts per symbol at
  arbitrary minutes, 5 entry variants, 2 directions, 2 symbols), 0 failures, including the new
  dip and arm states. File: `results/lab2_causality.json`.
- **Random-walk check, detector part**: Synthetic minutes (volatility matched to SPY and QQQ), same
  sessions, fixed seed: bars, detector and 200 causality checks run cleanly, 0 failures. On the
  random walk the v1.2 E4 detector finds 5 long and 8 short tradable signals. File:
  `results/lab2_random_walk_detector.json`. The excess-R half still needs stage 4.

## 3. Counts (pooled SPY + QQQ, raw = before the one-trade-at-a-time rule)
| Variant | Direction | v1.1 tradable | v1.2 dips | v1.2 armed (1 ATR deep) | v1.2 raw signals | skipped: target under 1R | other skips | **v1.2 tradable** | episodes | SPY/QQQ clusters |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E1 | long | 234 | 548 | 159 | 41 | 20 | 1 | **20** | 15 | 13 |
| E1 | short | 72 | 222 | 55 | 7 | 5 | 0 | **2** | 2 | 2 |
| E2 | long | 239 | 548 | 169 | 45 | 21 | 1 | **23** | 18 | 16 |
| E2 | short | 73 | 222 | 57 | 8 | 6 | 0 | **2** | 2 | 2 |
| E3 | long | 183 | 392 | 111 | 36 | 20 | 1 | **15** | 13 | 11 |
| E3 | short | 51 | 199 | 54 | 6 | 2 | 0 | **4** | 4 | 4 |
| E4 | long | 190 | 391 | 119 | 41 | 21 | 1 | **19** | 16 | 14 |
| E4 | short | 51 | 199 | 54 | 6 | 2 | 0 | **4** | 4 | 4 |
| ABL | long | 1223 | 2530 | 774 | 233 | 142 | 4 | **87** | 65 | 59 |
| ABL | short | 674 | 1830 | 579 | 105 | 69 | 4 | **32** | 28 | 23 |

Per symbol: raw signals / tradable / episodes / Q3 skips (no swing high above price). Q3 skips
are unchanged from v1.1 because the dip-start rule is the old arm rule.

| Variant | SPY long | QQQ long | SPY short | QQQ short |
| --- | --- | --- | --- | --- |
| E1 | 20 / 9 / 7 / 24 | 21 / 11 / 8 / 36 | 3 / 2 / 2 / 0 | 4 / 0 / 0 / 0 |
| E2 | 23 / 11 / 9 / 24 | 22 / 12 / 9 / 36 | 4 / 2 / 2 / 0 | 4 / 0 / 0 / 0 |
| E3 | 18 / 4 / 4 / 41 | 18 / 11 / 9 / 40 | 4 / 3 / 3 / 0 | 2 / 1 / 1 / 0 |
| E4 | 20 / 5 / 5 / 41 | 21 / 14 / 11 / 40 | 4 / 3 / 3 / 0 | 2 / 1 / 1 / 0 |
| ABL | 114 / 43 / 33 / 130 | 119 / 44 / 32 / 136 | 49 / 13 / 12 / 3 | 56 / 19 / 16 / 10 |

Why dips ended without a signal (E4 default):

| Symbol | Direction | Dips | Shallow dip (never 1 ATR deep) | HL break | Trend lost | Levels changed | Expired | Signals |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPY | long | 207 | 114 | 17 | 9 | 47 | 0 | 20 |
| SPY | short | 105 | 49 | 2 | 4 | 46 | 0 | 4 |
| QQQ | long | 184 | 105 | 19 | 7 | 32 | 0 | 21 |
| QQQ | short | 94 | 43 | 4 | 5 | 40 | 0 | 2 |

Files: `results/lab2_detector_counts.csv`, `results/lab2_episodes.csv`,
`results/lab2_signals_train.csv` (every tradable signal with its episode and cluster, entry
levels only, no outcomes), `results/lab2_q3_skips.csv`.

## 4. What this means for the pre-registered tests (counts only)
1. **No primary test can reach the 100-trade bar.** The largest E-variant sample is 23
   tradable long signals (E2); shorts have 2 to 4. Only the ablation (no trend filter) is
   larger: 87 long and 32 short. All of these are before the one-trade-at-a-time rule, which can
   only lower them. Under plan section 5, item 2, all 16 tests would fail on sample size
   whatever their returns.
2. **The effective sample is smaller still.** E4 long: 19 signals, 16 episodes, 14 SPY/QQQ
   clusters. E4 short: 4, 4, 4. Ablation long: 87, 65, 59.
3. **Power, illustrative only** (using the plan's pre-run assumption of SD 1.2R per trade, not
   a measured value): with 14 independent clusters the standard error of mean R is about 0.32R,
   so the minimum detectable effect is about 1.15R at the strictest Holm threshold and 0.80R at
   the loosest. With the ablation's 59 long clusters it is about 0.56R and 0.39R. Lab 1's best
   edges were about 0.06R.
4. **Where the setups go.** For E4 long, 391 dips: 219 never get 1 ATR deep and end when
   price closes back above S; the rest are mostly cancelled by level changes, HL breaks or
   trend loss; 41 trigger; 21 of those have a target under 1R and are skipped.
5. The 12 new charts come from a pool of only 23 tradable E4 signals, so they show about half
   of the whole default-entry sample.

These are facts about the rule set, known before any outcome. What to do about them is the
owner's decision; nothing has been changed in response.

## 5. Detector charts (v1.2)
`results/detector_check/01_...png` to `12_...png` plus `index.csv`: 12 random tradable E4
signals, seed 1202 (the v1.1 set used seed 12 and is kept in `results/detector_check_v1_1/`).
New on the 15m panel: the dip start, the arming bar, and the arm-depth line
(S - 1.0 x atr15 at the arming bar). The episode number is in the title. Charts still stop at
the entry bar, so no outcome is shown.

| Chart | Symbol | Direction | Signal (ET) | Target distance | Depth tag | Episode |
| --- | --- | --- | --- | --- | --- | --- |
| 01 | SPY | short | 2016-01-21 09:45 | 3.30R | 79-100 | 0 |
| 02 | QQQ | long | 2016-08-12 11:30 | 1.25R | 50-62 | 2 |
| 03 | QQQ | long | 2016-09-27 10:15 | 3.45R | 79-100 | 5 |
| 04 | QQQ | long | 2016-09-27 11:30 | 3.06R | 79-100 | 5 |
| 05 | SPY | long | 2017-02-02 11:00 | 1.05R | 62-79 | 6 |
| 06 | QQQ | long | 2017-02-24 10:45 | 3.97R | 62-79 | 7 |
| 07 | QQQ | long | 2017-05-17 09:45 | 1.70R | 79-100 | 9 |
| 08 | SPY | long | 2018-07-16 12:30 | 1.13R | <38 | 10 |
| 09 | SPY | short | 2018-08-13 11:15 | 1.04R | 38-50 | 12 |
| 10 | QQQ | long | 2019-11-11 10:30 | 2.59R | 62-79 | 16 |
| 11 | SPY | long | 2019-11-11 10:30 | 3.25R | 62-79 | 17 |
| 12 | QQQ | long | 2020-01-23 12:15 | 2.51R | 79-100 | 18 |

## 7. Attrition table (owner request) and minimum detectable effect

Each column applies one more filter, in order. Counts only; no exit was simulated and no outcome
computed. File: `results/lab2_attrition_v1_2.csv`.
- **Raw**: signals under the v1.1 rules (no dip depth, no target minimum, no position limit).
- **After 1.0 ATR dip**: v1.2 detector, all signals.
- **After fill checks**: removes signals whose next open is already beyond the stop or the
  target, or that have no next bar (these existed in v1.1 too).
- **After 1.0R minimum target**: the v1.2 tradable signals.
- **After one-trade-at-a-time (floor)**: the detector rerun with each trade holding its book
  until its time stop (2 trading days, Q10), the longest any exit variant can hold. Real exits
  end sooner, so the true count lies between this column and the one before it. It is a floor
  and needs no exit simulation.
- **Episodes**: same-level signals within 2 sessions grouped, on the floor list.

| Variant | Symbol | Direction | Raw (v1.1 rules) | After 1.0 ATR dip | After fill checks | After 1.0R min target | After one-trade-at-a-time (floor) | Episodes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E1 | SPY | long | 124 | 20 | 20 | 9 | 7 | 7 |
| E1 | SPY | short | 40 | 3 | 3 | 2 | 2 | 2 |
| E1 | QQQ | long | 122 | 21 | 20 | 11 | 7 | 7 |
| E1 | QQQ | short | 33 | 4 | 4 | 0 | 0 | 0 |
| E2 | SPY | long | 128 | 23 | 23 | 11 | 9 | 9 |
| E2 | SPY | short | 41 | 4 | 4 | 2 | 2 | 2 |
| E2 | QQQ | long | 123 | 22 | 21 | 12 | 8 | 8 |
| E2 | QQQ | short | 33 | 4 | 4 | 0 | 0 | 0 |
| E3 | SPY | long | 101 | 18 | 17 | 4 | 4 | 4 |
| E3 | SPY | short | 25 | 4 | 4 | 3 | 3 | 3 |
| E3 | QQQ | long | 89 | 18 | 18 | 11 | 8 | 8 |
| E3 | QQQ | short | 28 | 2 | 2 | 1 | 1 | 1 |
| E4 | SPY | long | 103 | 20 | 19 | 5 | 5 | 5 |
| E4 | SPY | short | 25 | 4 | 4 | 3 | 3 | 3 |
| E4 | QQQ | long | 94 | 21 | 21 | 14 | 10 | 10 |
| E4 | QQQ | short | 28 | 2 | 2 | 1 | 1 | 1 |
| ABL | SPY | long | 646 | 114 | 111 | 43 | 33 | 33 |
| ABL | SPY | short | 333 | 49 | 46 | 13 | 12 | 12 |
| ABL | QQQ | long | 626 | 119 | 118 | 44 | 32 | 31 |
| ABL | QQQ | short | 365 | 56 | 55 | 19 | 16 | 16 |

**Minimum detectable effect per pre-registered test** (tests pool SPY and QQQ), one-sided, 80
percent power. Strict = the first Holm step (alpha 0.05 / 16, z sum 3.58); loose = the last Holm
step (alpha 0.05, z sum 2.49). Shown with the cluster count as the sample size, the most
conservative of the three counts. In SD units no assumption is needed. The R column uses the
plan's pre-run assumption of SD = 1.2R per trade, **not a measured value**. Exits B, C and D
use the E4 signals, so their sample is the E4 row. File: `results/lab2_mde_v1_2.csv` (also has
the MDE with the trade count as n).

| Test entry | Direction | Trades (floor) | Episodes | SPY/QQQ clusters | MDE in SD units, strict / loose | MDE in R if SD = 1.2R, strict / loose |
| --- | --- | --- | --- | --- | --- | --- |
| ABL | long | 65 | 64 | 59 | 0.37 / 0.47 | 0.32 / 0.56 |
| ABL | short | 28 | 28 | 23 | 0.56 / 0.75 | 0.52 / 0.89 |
| E1 | long | 14 | 14 | 13 | 0.80 / 0.99 | 0.69 / 1.19 |
| E1 | short | 2 | 2 | 2 | 2.11 / 2.53 | 1.76 / 3.03 |
| E2 | long | 17 | 17 | 16 | 0.72 / 0.89 | 0.62 / 1.07 |
| E2 | short | 2 | 2 | 2 | 2.11 / 2.53 | 1.76 / 3.03 |
| E3 | long | 12 | 12 | 11 | 0.86 / 1.08 | 0.75 / 1.29 |
| E3 | short | 4 | 4 | 4 | 1.49 / 1.79 | 1.24 / 2.15 |
| E4 | long | 15 | 15 | 14 | 0.77 / 0.96 | 0.66 / 1.15 |
| E4 | short | 4 | 4 | 4 | 1.49 / 1.79 | 1.24 / 2.15 |

For scale: Lab 1's best edges were about 0.06R, and a 1.2R SD means an effect of 1.0R would be
roughly 0.8 SD. Even the ablation long (the largest sample) could only detect about 0.4 to 0.6R.

## 8. Next step (needs the owner)
Stage 4 (exits, costs, matched benchmark, bootstrap, Holm, MDE, random-walk excess R) is not
started. Given section 4, the owner decides whether to run it as pre-registered (all tests
would be reported but none can pass the 100-trade bar), to revise the plan again before any
performance number, or to close the lab on sample size.
