# Lab 2 pre-registered test plan

Revision 4 (rules v1.2, frozen), 2026-12-07. Revision 2 was approved by the owner; revision 3
records the owner's detector-review clarifications (section 15); revision 4 is set by the owner
(section 16) and **replaces sections 5 and 6**. All revisions were made before any
performance number was computed. Written before any data was downloaded or any code was
run. Once approved, results never change these criteria. The mechanical rules are in
`docs/rules.md`; the open questions there (Q1 to Q10) are settled before approval.

## 1. Question
Does the owner's multi-timeframe pullback-to-support setup (1h and 4h trend, 15m entry) on
SPY and QQQ underlying, long and short, earn more per trade than matched random entries with
the same stops and exits, after costs, on TRAIN? "No edge found" is an acceptable answer.
No options, no paper trading, no live trading.

## 2. Data split
- TRAIN = 2016-01-04 to 2020-12-04. All tests in this plan use TRAIN only.
- TEST = 2020-12-05 to 2026-12-04: locked (rules.md section 9). Never run for any strategy so
  far. At most one TEST run, for one frozen spec, only with the owner's written approval.

## 3. Test budget
- Counted tests before this lab: **440** (LESSONS.md).
- New primary tests: **16** (8 per direction), under the cap of 18:

| # | Name | Swing N | HL cancel | Trend filter | Exit | Directions |
| --- | --- | --- | --- | --- | --- | --- |
| 1-2 | E1 | 2 | wick | on | A | long, short |
| 3-4 | E2 | 2 | close | on | A | long, short |
| 5-6 | E3 | 3 | wick | on | A | long, short |
| 7-8 | E4 (default) | 3 | close | on | A | long, short |
| 9-10 | XB | 3 | close | on | B runner | long, short |
| 11-12 | XC | 3 | close | on | C half + runner | long, short |
| 13-14 | XD | 3 | close | on | D breakeven at 1R | long, short |
| 15-16 | ABL | 3 | close | off | A | long, short |

  The cap allowed 9 per direction; the listed design has 8. The 2 unused slots are **not**
  reserved and will not be filled after results are seen.
- **Running total after this lab: 440 + 16 = 456.**
- Each test pools SPY and QQQ for one direction. Per-symbol results are descriptive.
- Holm-Bonferroni over this family of 16 at family-wise alpha 0.05 (one-sided). The
  correction is over the new family; the running total of 456 is reported next to it so a
  reader can judge the full search.

## 4. Primary statistic and p-value
- For every strategy trade i: net R_i at 1 cent per side.
- **Matched random benchmark**, per trade i: 1,000 random signal bars drawn from the pool of
  15m bars with the same symbol, the same direction, the same hour-of-session bucket (7
  buckets, 09:30, 10:30, ... 15:30), the same calendar year, and the same trend state
  (`trend_long` or `trend_short` true for tests 1-14; for the ablation, the same trend state
  the strategy trade had). Each random entry fills at the next 15m open, takes the same stop
  distance in atr15 units as trade i, the same target distance in R as trade i, the same exit
  variant (A, B, C or D), the same time stop, the same skip rules and the same costs.
  RM_i = mean net R of trade i's 1,000 random matches.
- **Excess** x_i = R_i - RM_i. Primary statistic = mean excess.
- **p-value**: one-sided, H1: mean excess > 0, from a **block bootstrap** of trades grouped by
  calendar week of the signal (whole weeks resampled, both symbols together), 10,000
  resamples, null imposed by centring. Weeks are used because holds last up to 2 days and SPY
  and QQQ signals often fall on the same day, so trades are not independent.
- Also reported (not used for the decision): the percentile of the strategy's mean R among
  1,000 random draw-sets (one random match per trade per set), the Lab 1 style statistic.

## 5. Pass bar (SUPERSEDED by revision 4, section 16; kept for the record)
A test **survives** only if all of these hold on TRAIN:
1. Holm-adjusted p < 0.05 for mean excess > 0.
2. At least 100 trades.
3. Mean net R > 0 at the base cost of 1 cent per side.
4. Mean excess > 0 in at least 4 of the 5 TRAIN years (2016, 2017, 2018, 2019, 2020 to Dec 4).
5. The causality test and the random-walk check (section 7) pass.

Even a survivor is labelled **exploratory** until a TEST run confirms it.

## 6. Closure rule (SUPERSEDED by revision 4, section 16; kept for the record)
- If no test survives: the lab closes as **"no edge found on TRAIN"**. No rescue tuning, no
  new variants, no loosened bar, no TEST run. The pipeline stays for future ideas.
- If one or more survive: the frozen spec is the survivor with the smallest Holm-adjusted
  p-value (ties go to the default entry E4, then exit A). It is written to
  `results/frozen_spec.yaml` and hashed. The owner approves it before any TEST run. TEST is
  run once; it passes if mean excess > 0 with one-sided p < 0.05 (block bootstrap as above)
  and mean net R > 0. Whatever TEST shows, nothing is retuned.

## 7. Checks that must pass before any result counts
1. **Causality test**: run the full detector on TRAIN; then for 25 cut times (random 15m bar
   closes, seed fixed) rerun on data truncated at the cut. Every pivot, trend state, level
   (S, T, HL), setup state, signal and entry before the cut must be identical. Plus targeted
   unit tests on hand-made bars: a pivot is invisible until N more bars close; a 1h or 4h bar
   is invisible until its `end`; a signal on bar t fills at bar t+1's open; a gap through the
   stop fills at the open.
2. **Random-walk check**: synthetic minute data (random walk, volatility matched to SPY by
   time of day, 5 years, fixed seed) through the whole pipeline. Mean excess must be within
   its 95 percent interval of zero. This catches look-ahead and benchmark bias. It is not a
   counted test.
3. **Detector check** (owner review, a stop point): PNG charts of 12 random detected setups
   (seed fixed): 15m candles with the 1h S, T, HL, stop and entry marked, plus the 1h and 4h
   pivots. The owner judges them on an iPad. Fixes to the detector are allowed at this point
   because no performance numbers have been computed yet; each fix is committed and logged.
   The owner's own example trades, when sent, are only checked for "found or not found" and
   are never used to tune anything.

## 8. Minimum detectable effect (power)
Printed for every test from its actual trade count, its standard deviation and its block
bootstrap standard error SE: MDE = (z_alpha + z_0.80) x SE, at the strictest Holm threshold
(alpha = 0.05 / 16, one-sided, z = 2.73) and at the loosest (alpha = 0.05, z = 1.645).
Rough expectation before the run, assuming 200 trades, SD 1.2R and a design effect of 1.5
from clustering: SE about 0.10R, so MDE about 0.37R (strictest) to 0.26R (loosest). Lab 1's
best edges were about 0.06R. So this lab can detect only large edges; a "not significant"
result does not show the edge is zero, and the report will say so with the MDE beside it.
SPY and QQQ are highly correlated, so pooling them adds less than double the information.

## 9. Benchmarks reported for every test
- Matched random entries (section 4).
- Buy-and-hold of the same instrument over TRAIN: total and annualised return, max drawdown;
  set beside the strategy's total return at a fixed 1 percent risk per trade (no compounding)
  and its time in the market.
- Block-bootstrap 95 percent intervals for mean R, mean excess and win rate.
- Break-even slippage per side in cents (rules.md section 10), for net R = 0 and for
  excess = 0.

## 10. Metrics reported per test
Trades, win rate, expectancy in R (gross and net), average win and loss, profit factor, max
drawdown in R, longest losing streak, average hold time, MFE and MAE, giveback (MFE minus exit
R), exit reasons, results by year, by symbol, by depth tag, and with versus without the trend
filter (test 7-8 versus 15-16, side by side). Low-sample warning under 100 trades.

## 11. Descriptive only (not tests, choose nothing)
Depth-bucket tags, weekday, time of day, MFE/MAE, per-symbol and per-year splits,
distance-to-target buckets, and the count of Q3 skips (no swing high above price) per symbol,
direction and entry variant. No filter or variant is chosen from these. Any idea they suggest
is logged for a future, separately counted plan.

## 12. Outputs
- `docs/rules.md` and this plan.
- `results/lab2_train.json` and `results/lab2_trades_train.csv`, with the same keys and
  columns as Lab 1's `train_v2.json` and `v2_trades_train.csv` (`note`, `header`, `plan`,
  `profile`, `bar`, `configurations_tried`, `results` -> `overall` / `by_year` / `random`,
  `verdict`), with new fields only added, never renamed, so the dashboard can load them.
- `results/detector_check/*.png` (12 charts).
- `journal/trades_template.csv` (date, symbol, direction, entry, stop, target, planned exit,
  actual exit, reason, rule followed yes/no) and `journal/report.py` (win rate, expectancy in
  R, rule-followed versus rule-broken).
- `docs/lab2_findings.md` in plain language: what worked, what did not, what is unproven.
- News and events: not built in this phase.

## 13. Build stages (each committed, tests run, then a stop for review)
1. Config, data download (TRAIN only, TEST guard), calendar, 15m/1h/4h bars, data report.
2. Pivots, trend, levels, setup state machine, causality test, unit tests.
3. Detector check PNGs. **Stop for owner review.**
4. Exits A to D, costs, matched random benchmark, block bootstrap, Holm, MDE, random-walk check.
5. Run the 16 TRAIN tests once, write results and findings, open a PR.
The journal module can be built at any stage; it touches no market data.

## 14. Approval
- [x] Owner accepted defaults for Q1, Q2, Q4, Q8, the 16-test family, the detector-chart stop
  point and the random-walk check (2026-12-07).
- [x] Owner accepted Q3, Q5, Q6, Q7, Q9, Q10 as proposed, and asked for a descriptive count
  of Q3 skips per symbol and direction (2026-12-07).
- [x] Owner approved revision 2 of this plan (2026-12-07). Approved to run: stage 1 (TRAIN data and bars),
  the causality test, the random-walk check, and the 12 detector charts. Stop there, before any
  performance number.
- [x] Detector review done (2026-12-07); revision 3 / rules v1.2 recorded (section 15).
- [x] Owner reviewed the v1.2 counts, attrition table and MDE (2026-12-07) and set revision 4.
- [x] Owner reviewed the four-symbol counts and accepted both [PROPOSED] thresholds in section
  16 (30 trades for a TRAIN label, 20 trades for the matched-benchmark interval), 2026-12-07.
- [x] Owner added two descriptive tags (section 17) and approved stage 4 on TRAIN only,
  2026-12-07. Stop at the results; no rule changes after seeing them.
- [x] Stage 4 run on TRAIN once; no rule changed after the results (2026-12-07).
- [x] Owner declined TEST (2026-12-07). TEST stays locked and unspent. The lab closes with the
  TRAIN labels in the Verdict section at the top of `docs/lab2_findings.md`. The example-trade check was skipped by the
  owner.
- [x] Owner approved one TEST run of E4 long with exit A (2026-12-07, section 18). Run once:
  24 trades, inconclusive on sample size. No rule, parameter or exit changed after it.

## 15. Revision 3: detector-review clarifications (rules v1.2)
Set by the owner on 2026-12-07 after reviewing 12 detector charts and the signal counts.
**No performance number (no exit, return, R, win rate or benchmark) had been computed.** The
charts stopped at the entry bar.
1. A setup arms only after price trades at least 1.0 x ATR(14, 15m) below S (above S for
   shorts). Single value, not a variant.
2. A trade is skipped when its target is less than 1.0R from the entry. Single value, not a
   variant.
3. Signals sharing the same level within 2 sessions are grouped into episodes; episode counts,
   SPY/QQQ clusters and the effective sample size are reported (rules section 5.1).

Effect on the plan:
- The 16 primary tests, the pass bar, Holm over 16 and the closure rule are unchanged. These
  are rule clarifications applied to every test, not new tests. Running total stays **456**.
- The matched random benchmark applies the same skip rules, and its target distance is copied
  from the strategy trade, so it is at least 1.0R too.
- The minimum detectable effect (section 8) is also printed with the cluster count as the
  sample size, beside the trade count, so the power statement does not overstate the sample.
- Stage 4 still needs the owner's go after this revision's counts, causality check and 12 new
  charts are reviewed.

## 16. Revision 4: exploratory design (set by the owner, 2026-12-07)
Set after the v1.2 attrition table and minimum detectable effect were reported. **No
performance number had been computed**: no exit was simulated and no outcome was seen.

### 16.1 Plain statement
**No test in this lab can prove an edge at this sample size.** Under rules v1.2 the default
entry has about 15 long and 4 short trades on SPY and QQQ in TRAIN, and even the largest
configuration could only detect an effect of roughly 0.4 to 0.6R. Everything this lab reports
on TRAIN is exploratory and descriptive. A positive number would be a lead to examine, not
evidence; a negative or flat number would not show the idea is worthless.

### 16.2 What stays fixed
1. **Rules v1.2 are frozen.** `docs/rules.md` and the `detector` block of `config/lab2.yaml`
   are hashed in `results/rules_v1_2.sha256` at this revision. Any change to them after this
   point would need a new plan revision and would be recorded as such.
2. **The 16 configurations** of section 3 are unchanged (4 entry variants with exit A; exits
   B, C, D on E4; the ablation; each long and short). They are now exploratory analyses, not
   hypothesis tests with a pass bar. They still count toward the running total: **456**.
3. **The TEST lock** stays (rules section 9): the loader refuses TEST without the flag and a
   matching frozen-spec hash; the ledger refuses a second run. A TEST run happens **only once,
   on one frozen spec, and only after the owner approves it.**
4. Costs (1 cent per side base case, break-even slippage reported), the matched random
   benchmark design (section 4), the causality and random-walk checks (section 7), and the
   descriptive tags (section 11) are unchanged.

### 16.3 Universe
- **IWM and DIA are added** (Alpaca SIP, 1-minute, adjustment `all`, TRAIN period only), with
  exactly the same rules, sessions and bars. LESSONS.md: IWM and DIA are available for 2016 to
  2020.
- **Counts come first**: data report, detector counts, attrition table, episodes, clusters and
  MDE for all four symbols are reported and reviewed before stage 4 starts.
- Each configuration pools all four symbols for one direction; per-symbol results are
  descriptive. Clusters join episodes of the same direction across all four symbols (they are
  strongly correlated), and the cluster count is the conservative sample size.
- The causality check is rerun on IWM and DIA (25 cuts each, all variants, both directions).
- The 1-cent cost is kept for IWM and DIA as the base case. DIA trades fewer shares than SPY,
  so its real spread may be wider; the break-even slippage per symbol is reported.

### 16.4 What is reported per configuration (stage 4)
1. **Every trade**: symbol, direction, times, entry, stop, target, exit, exit reason, net R at
   1 cent, gross R, MFE, MAE, giveback (MFE minus exit R), hold time, tags, episode and
   cluster. One-trade-at-a-time applies with the real exits.
2. **Win rate** with an exact (Clopper-Pearson) 95 percent confidence interval.
3. **R**: mean net and gross R, median, total, average win and loss, profit factor, max
   drawdown in R, break-even slippage.
4. **MFE, MAE and giveback** for each of exits A, B, C and D, on the same E4 trades, side by
   side.
5. **Matched random benchmark where the sample allows** [ACCEPTED by owner]: for every
   configuration with at least **20 trades**, the mean excess R over matched random entries,
   its 95 percent block-bootstrap interval (whole weeks resampled, all symbols together) and
   the percentile among random draw-sets. Below 20 trades, the trade list, win-rate interval
   and the random entries' mean R are shown, with no interval on the excess.
6. Holm-adjusted p-values are printed beside the excess as information only. They decide
   nothing.
7. The MDE is printed beside every interval, with trades and with clusters as the sample size.
8. Results by year, by symbol and by depth tag, all descriptive.

### 16.5 Closure outcomes (replaces section 6)
Each configuration gets exactly one label, by these rules in order:
1. **Inconclusive on sample size** [ACCEPTED by owner]: fewer than **30 trades** after
   one-trade-at-a-time. This is a valid outcome, not a failure of the method.
2. **No edge found on TRAIN**: at least 30 trades, and mean net R at 1 cent is at or below 0,
   or mean excess over matched random is at or below 0.
3. **Exploratory lead**: at least 30 trades, mean net R > 0 and mean excess > 0. This proves
   nothing; it only makes the configuration eligible to be proposed as the frozen spec.

Lab verdict:
- If any configuration is an exploratory lead, the owner may pick one as the frozen spec
  (written to `results/frozen_spec.yaml`, hashed, then a TEST run only with the owner's
  approval, once). If several are leads, the proposal is the one with the most clusters, ties
  going to E4 with exit A. The owner may also decline TEST.
- Otherwise, if any configuration reached 30 trades and none is a lead, the lab closes as
  **"no edge found on TRAIN"** for those configurations and **"inconclusive on sample size"**
  for the rest.
- If no configuration reaches 30 trades, the lab closes as **"inconclusive on sample size"**.
- No rescue tuning after results, no new variants, no loosened thresholds.

### 16.6 TEST, if it ever runs
The frozen spec is run once on TEST (2020-12-05 to 2026-12-04) and reported in the same
exploratory way. TEST is about as long as TRAIN, so it will also have a small sample: a TEST
result can support or weaken a lead, and the report will state its MDE; it cannot prove an edge
either.

## 17. Stage 4 run specification (written before the run, 2026-12-07)
Owner decisions: both revision-4 thresholds accepted; two descriptive tags added; stage 4
approved on TRAIN only. Rules v1.2 stay frozen (hash checked by a unit test). The tags below
are reporting fields, not rules, and change no trade.

### 17.1 New descriptive tags (no extra tests)
- **Entry position**: percent of the distance from HL to the target already covered at the
  entry open: 100 x (entry open - HL) / (T - HL) for longs, mirrored for shorts (HL = the
  invalidation level at the signal). Buckets: 0-25, 25-50, 50-75, 75-100 percent.
- **Gap flag**: true if the setup armed or triggered through an overnight gap. Armed through a
  gap = the arming bar is the first 15m bar of its session and its open is already at or below
  the arm depth (S - 1.0 x atr15 of that bar). Triggered through a gap = the signal bar is the
  first 15m bar of its session and its open is already at or above the trigger level (S + 0.15
  x atr15). Shorts mirror. The two parts are also reported separately.
Results by both tags are descriptive only: no p-values, no intervals used for decisions.

### 17.2 Fixed details of the run
- Configurations: the 16 of section 3, each pooling SPY, QQQ, IWM and DIA for one direction,
  with one-trade-at-a-time per symbol and direction using the real exits.
- A **win** is a trade with net R > 0 at 1 cent per side. Win-rate interval: exact
  Clopper-Pearson, 95 percent.
- Block bootstrap: whole calendar weeks of the signal time, all four symbols together, 10,000
  resamples, seed 4. Intervals are percentile intervals. The one-sided p-value for mean excess
  > 0 uses the centred bootstrap; Holm over the 16 is printed for information only.
- Matched random benchmark: 1,000 draws per trade as in section 4, the pool being 15m bars with
  a next bar, matched on symbol, direction, hour-of-session bucket, calendar year and trend
  state (both 1h and 4h in the trade's direction, for configurations with the trend filter; the
  trade's own trend state for the ablation). Seed 44. The interval on excess and its p-value
  are shown only with 20 or more trades; the random mean R is shown for all.
- MDE: from the measured block-bootstrap standard error of mean net R, with the z sums of the
  strictest and loosest Holm steps (3.58 and 2.49), and scaled to the cluster count.
- Buy-and-hold per symbol over TRAIN: first 09:30 open to last 16:00 close, daily-close max
  drawdown. Strategy: total net R x 1 percent risk per trade, no compounding, and time in the
  market as the share of TRAIN regular-session minutes with a position open, per book.
- Max drawdown in R is on the cumulative net R ordered by exit time.
- Random-walk check (section 7.2), excess part: the same pipeline (all 16 configurations) on the
  two synthetic series of `scripts/random_walk_check.py`; it passes if, for every configuration
  with 20 or more trades, zero lies inside the 95 percent interval of mean excess. If it fails,
  the real results are reported but marked as not counting, as section 7 requires.


## 18. TEST run (owner approval, 2026-12-07)
The owner reversed the earlier decline in writing: one TEST run, on the frozen spec E4 long with
exit A, rules v1.2 as hashed in `results/rules_v1_2.sha256`. The spec and the scoring of the
TEST run are fixed in `results/frozen_spec.yaml`, hashed in `results/frozen_spec.sha256`, and
committed before any TEST bar was downloaded. Order: verify the rules hash, download TEST data
(2020-12-05 to 2026-12-04) through the TEST lock, run the causality check on TEST, then run the
spec once (recorded in `results/test_ledger.json`, which refuses a second run). No rule,
parameter or exit changes after the results; no other configuration is run on TEST. TRAIN and
TEST pooled is a secondary line only. Running test count: 456 plus this one TEST run.
