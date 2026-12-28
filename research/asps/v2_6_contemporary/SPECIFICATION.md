# V2_6 contemporary evaluation: frozen specification

**Authority:** owner approval of 2026-12-28. **One run.** Frozen by checksum before any data request. `protocol.json` holds the exact values; this file explains them.

## Purpose
Decide whether the original V2_6 is worth keeping as a candidate alongside HTC, judged mainly on 2025 to 2026-12-18. HTC-A/B are unchanged and only their committed trade records are read.

## Data
- SPY and QQQ, 1-minute, split-adjusted SIP bars, 2016-01-04 to 2026-12-18 (22 files; allocation amendment 11).
- **2016–2018 is warm-up only.** Every entry before 2019-01-02 is blocked and no result is calculated for those years. Their earlier findings stand.
- **Replay-reserved sessions:** no entry on them (117 in 2019–21, 125 in 2022–24, 5 in 2025–26). Their bars feed the indicators and can price a trade already open.
- Nothing after 2026-12-18 is requested. Raw bars stay git-ignored and are deleted after the run.

## Strategy and execution
Original V2_6 (`strategy/rules_v2.yaml`, `strategy/engine_v2.py`), long breakouts and continuations, run through `consolidated/v3x.py` with an **empty** list of V3 changes. Only fills are corrected:
- entry at the open one minute after the signal, plus $0.02;
- stop, risk and target fixed from the signal close plus $0.02;
- +1R filled at +1R only, after price trades $0.01 beyond it, never in the entry minute;
- stops, momentum exits and time exits $0.02 worse; momentum exit one minute later; stop first if both are touched;
- no entry on the bar that ends a setup.

Stressed cost: $0.04 a share, round trip.

## Conflicts with current risk requirements (disclosed, not changed)
| Requirement | V2_6 |
|---|---|
| No artificial stop widening | Widens stops tighter than 0.4 ATR15 or $0.20. Tagged and reported separately |
| Keep more of a good move; a runner beat early exits elsewhere | Sells everything at +1R |
| One position per instrument, no more than 3R open in total | Its own book complies. Beside HTC, V2_6 is skipped when HTC holds the instrument, but HTC may enter while V2_6 is open. Times with two positions in one instrument, or more than 3R open, are counted |
| Overnight gaps can exceed the planned loss | Holds up to three sessions. Losses beyond 1.1R are counted |

## Checks before any corrected or 2025–26 result
1. File checksums for 2016–21 (saved list). If only the file format differs, checks 2 and 3 decide.
2. Original fills reproduce the saved 2019–21 trades one for one (setups identified from 2019-01-02).
3. Original fills reproduce 2022–24: 367 setups, total +85.21R; portfolio 336 trades, total +54.32R.
4. In 2022–26, opening prices match every V3_D entry price in the committed trade records.

Any failure of 2, 3 or 4 stops the work.

## Retention standard: all nine must pass
Portfolio book, corrected fills, stressed costs.

| # | Test | Mark |
|---|---|---|
| 1 | Contemporary expectancy, 2025–26 | At least +0.10R on at least 100 trades |
| 2 | Contemporary profit factor, 2025–26 | At least 1.20 |
| 3 | Earlier periods | Above zero in 2019–21 and in 2022–24 |
| 4 | **Reliable profitability**, 2022–26 | Lower bound above zero (defined below) |
| 5 | Consistency, 2019–26 | At least 6 of 8 years with positive total R, and both instruments positive |
| 6 | Maximum drawdown, 2019–26 | **15R or less** |
| 7 | Win rate, 2019–26 | **At least 50%** |
| 8 | Matched entries | At least +0.10R better and above the 95th percentile, 2019–26; also better in 2025–26 |
| 9 | **Improvement over HTC-A**, 2019–26 | Both parts below |

**Reliable profitability.** Take the 60 calendar months from January 2022 to December 2026, including months without trades. Draw 60 months with replacement 5,000 times (seed 0) and calculate the average stressed R per trade each time. The 5th percentile of those averages must be above zero.

**Improvement over HTC-A.** Add up stressed R by exit month for the 96 months from January 2019 to December 2026; months without exits count as zero.
- (a) The correlation between V2_6's and HTC-A's monthly R is 0.30 or less.
- (b) The combined book's average monthly R divided by its standard deviation is higher than HTC-A's own. The combined book is HTC-A's committed portfolio trades plus V2_6's portfolio after skipping any V2_6 signal that arrives while HTC-A holds the same instrument. Each trade risks 1R.

**Win rate.** The owner's 50% is applied to the whole 2019–26 book. The 2025–26 figure is also shown.

**Matched entries.** 100 draws per trade (seed 20261228): a random eligible 15-minute close in the same instrument and month, not on a reserved date, with the same risk in ATR15, target in R, exits and corrected fills. The average of the draws is the benchmark, and the percentile is the share of the 100 draw-books that V2_6 beats.

## Original objectives (reported separately; they do not decide retention)
Expectancy +0.30R; win rate 50%, preferably 65–75%; PF 1.75, preferably 2.0; drawdown 15R; two-thirds of years positive and neither instrument losing; at least 6 trades a year.

## Reported but not decisive
Setup book; each year; breakout and continuation; same-session and overnight (known only afterward); SPY and QQQ; widened and normal stops; and one sensitivity in which gaps through +1R fill at the open less $0.02. Groups under 100 trades are marked. No split can rescue a failed total.

## Decision
- Any test fails: V2_6 is closed definitively. No repair, variant or follow-up.
- All pass: kept as a candidate only. Nothing further is authorized.
- A technical crash may be rerun unchanged and is disclosed. No value here changes after the freeze.

## Known beforehand
V3_D, a filtered version of V2_6, lost 0.164R a trade in 2025–26 with corrected fills (183 trades). 2025–26 is new for V2_6 but not independent.
