# Lab 3 stage 2: counts, rate against the owner's trading, detector charts (TRAIN only)

Date: 2026-12-07. Rules v1.1 (`docs/rules_lab3.md`, hashed in `results/rules_lab3.sha256`; the
scripts refuse to run on a mismatch and a unit test fails). TRAIN = 2016-01-04 to 2020-12-04,
SPY, QQQ, IWM, DIA, Alpaca SIP 1-minute bars (same cache and loader as Lab 2; TEST was not
requested). **No exit was simulated and no performance number was computed.** This is a stop
point: the owner reviews the counts and the 24 charts before stage 3.

## Short version
- **The rules fire far less often than the owner trades.** Setups B and C together give about
  **97 trades in 4.9 years** across all four symbols and both directions (about 20 a year, 0.4
  a week). With Setup A from Lab 2 (34), the three setups give about **0.5 trades a week**. The
  owner takes **2 to 3 a week**. So the rules capture roughly a fifth to a quarter of the owner's
  rate, even pooled over four symbols. They do not describe most of what the owner trades.
- **Sample sizes for stage 3:** C long (39), B+C long (56) and B+C short (41) reach the 30-trade
  bar for a label; B long (20), B short (16) and C short (28) do not, and would be
  "inconclusive on sample size". The smallest effect stage 3 could detect is about 0.6 to 1.2R
  per trade for the pooled tests (clusters, SD 1.7 to 2.2R), far above Lab 1's best edges
  (about 0.06R).
- **Checks:** causality on real TRAIN data PASS, 400 of 400; random-walk detector check and
  its causality PASS. Unit tests: 35 pass.
- **The same patterns fire about as often on a random walk** (synthetic data with no edge) as
  on real prices: 43 B and 88 C tradable signals on synthetic data against 39 and 68 on real data.
  That is expected for mechanical chart patterns and says nothing yet about outcomes, but it
  shows that the patterns occur by chance at about this rate.

## 1. Data
The Lab 2 TRAIN data report applies (`results/lab2_data_report.json`): all 1,241 sessions for all
four symbols. The cache was rebuilt in this session from Alpaca and matches that report
minute for minute.

## 2. Checks
- **Causality on real TRAIN data**: 25 random cuts per symbol (seed 20261208 + symbol index),
  Setups B and C, both directions: **PASS, 400 of 400** (0 failures). File: `results/lab3_causality.json`.
- **Random-walk check, detector part**: synthetic minutes with each symbol's TRAIN volatility
  profile (Lab 2's generator, seed 7 + symbol index), counts below, causality on 10 cuts per
  series: 0 failures. File: `results/lab3_random_walk_detector.json`. The excess-R part needs
  exits and runs at stage 3.
- **Unit tests** (`tests/test_lab3.py`, 8 new): the rules hash; Q4 is one close rule for both
  setups; a 15m pivot is invisible until 3 more bars close; a hand-made trend-line touch and
  trigger fill at the next open with R and the stop as defined; a dropped line is dead at once
  and never fires (with a control that fires when the line is alive); fills at the next open,
  levels and trend on synthetic data; shorts are the exact mirror of longs; causality on
  synthetic data.

## 3. Attrition (all four symbols)
"One-trade (floor)" holds every trade to its 2-day time stop, the longest any exit can hold, so
the count after real exits will be at or above it (it is at or below the tradable count in every
row). File: `results/lab3_attrition.csv` (per symbol, with every cancel and skip reason).

| Setup | Direction | Setups pending | Raw signals | No 1h target | Open beyond stop/target | Target under 1.0R | Tradable | One-trade (floor) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B | long | 366 | 64 | 21 | 3 | 17 | 23 | 20 |
| B | short | 260 | 33 | 0 | 1 | 16 | 16 | 16 |
| C | long | 630 | 254 | 44 | 7 | 163 | 40 | 39 |
| C | short | 269 | 113 | 0 | 1 | 84 | 28 | 28 |

Per symbol (one-trade floor), B long / B short / C long / C short: SPY 4 / 5 / 8 / 6; QQQ 5 / 6 /
7 / 4; IWM 5 / 4 / 8 / 10; DIA 6 / 1 / 16 / 8.

How pending setups ended: B: 244 replaced by a later touch on the same line (Q7), 230 line drops,
37 trend lost, 18 HL breaks, 97 signals. C: 401 replaced by a newer 15m swing high (Q10), 76 HL
breaks, 55 trend lost, 367 signals. No setup reached the 52-bar expiry.

What removes most candidates:
- **B: the trend filter.** 4,898 bars touched a live trend line while the 1h and 4h trend was
  not in the trade's direction (or price was beyond the HL) and were ignored; 1,131 touching bars
  had no 15m swing high above the close (Q6). These count bars, not distinct lines.
- **C: the 1.0R minimum target.** 247 of 367 C signals were skipped because the nearest 1h swing
  high was less than 1.0R away: by the time the lower high breaks, the stop (lowest low since the
  previous high, minus 0.25 ATR) is wide (median 3.2 x atr15 among tradable C trades) and the 1h target is near.

## 4. Episodes, clusters and power
Levels for episodes are R (B) and L (C); clusters join same-direction episodes across the four
symbols within 2 sessions, as in Lab 2. MDE: one-sided, 80 percent power, strict = alpha 0.05/12,
loose = alpha 0.05, with Lab 2's measured SD of 1.7R and 2.2R. File: `results/lab3_episodes_mde.csv`.

| Config | Direction | Trades (floor) | Clusters | Can get a label (30+) | MDE by clusters, SD 1.7R (strict / loose) | MDE by clusters, SD 2.2R (strict / loose) |
| --- | --- | --- | --- | --- | --- | --- |
| B | long | 20 | 18 | no | 1.39 / 1.00 | 1.80 / 1.29 |
| B | short | 16 | 11 | no | 1.78 / 1.27 | 2.31 / 1.65 |
| C | long | 39 | 32 | yes | 1.05 / 0.75 | 1.35 / 0.97 |
| C | short | 28 | 23 | no | 1.23 / 0.88 | 1.60 / 1.14 |
| B+C (Q12) | long | 56 | 43 | yes | 0.90 / 0.64 | 1.17 / 0.83 |
| B+C (Q12) | short | 41 | 28 | yes | 1.12 / 0.80 | 1.45 / 1.03 |

Six B and C trades share an entry bar and are counted once, as B, in the pooled lines (Q12).

By year (one-trade floor, B+C): long 8 / 14 / 7 / 14 / 13, short 5 / 6 / 13 / 8 / 9 for 2016 to
2020. File: `results/lab3_counts_by_year.csv`.

## 5. Comparison with the owner's 2 to 3 trades a week
TRAIN has 1,241 sessions (about 248 weeks, 4.9 years). File: `results/lab3_rate_vs_owner.csv`.

| Setup | Trades (floor), 4 symbols, both directions | Per year | Per week |
| --- | --- | --- | --- |
| A (Lab 2, E4, v1.2) | 34 | 6.9 | 0.14 |
| B | 36 | 7.3 | 0.15 |
| C | 67 | 13.6 | 0.27 |
| B+C (union) | 97 | 19.7 | 0.39 |
| **A+B+C** | **131** | **26.6** | **0.53** |
| **Owner** | **496 to 745** | **104 to 156** | **2 to 3** |

Even pooled over four ETFs, the three rule sets fire at about a fifth to a quarter of the owner's
rate. If the owner trades fewer symbols, the gap per symbol is larger. Plan section 7 applies:
this is a finding about the rules (the written rules are much stricter than the owner's own
judgment, or the owner trades setups the rules do not cover), **not a reason to loosen them now**.
A loosening would need a new plan revision before any performance number.

## 6. Detector charts (owner review)
12 random tradable signals per setup (seed 1303), all symbols and directions, stopping at the
entry bar: `results/lab3_detector_check_B/` and `results/lab3_detector_check_C/`, each with an
`index.csv`. Top panel: 1h bars with confirmed 1h pivots, HL and the target. Bottom panel: 15m
bars with confirmed 15m pivots; for B the trend line through L1 and L2 (circles), the touch (star)
and R; for C the previous high and L (circles) and the pullback pivot (star); trigger, stop,
target, the bar where the setup became pending, the signal and the entry at the next open.

Points for the owner to look at on the charts (the rules allow each of them; none was changed):
1. **C often triggers on the bar the pullback low is confirmed** (177 of 367 C signals). The
   pullback low is confirmed 3 bars after it forms; by then price is often already above L, so
   the setup becomes pending and triggers on the same bar. The entry is then a late chase of a
   break that already happened.
2. **C stops are wide**: the lowest low since the previous high, often the whole swing (median
   3.2 x atr15 against 1.9 for B, among tradable trades), which is why most C signals fail the 1.0R target rule.
3. **B stops can be tight** when the touch is just under R (the touch low minus 0.25 ATR sits close
   to R), e.g. chart B-04.
4. **B touches on a different line while a setup is pending are ignored** (Q7 replaces only on the
   same line); 19 such touches in TRAIN.
5. The 1h target can lie off the left edge of the 1h panel when it is an old swing high.

Detector fixes are allowed at this point, before any performance number, as plan section 8.3
says; each would be committed, logged in the rules' revision table and re-hashed.

## 7. Files
`results/lab3_attrition.csv`, `results/lab3_episodes_mde.csv`, `results/lab3_counts_by_year.csv`,
`results/lab3_rate_vs_owner.csv`, `results/lab3_signals_train.csv` (one-trade floor list with
tags), `results/lab3_setups_train.csv` (every pending setup and how it ended),
`results/lab3_stage2_extra.json`, `results/lab3_causality.json`,
`results/lab3_random_walk_detector.json`, `results/lab3_detector_check_B/`,
`results/lab3_detector_check_C/`. Code: `lab3/`, `scripts/lab3_stage2.py`,
`scripts/lab3_causality.py`, `scripts/lab3_random_walk.py`, `tests/test_lab3.py`.
