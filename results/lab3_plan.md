# Lab 3 pre-registered test plan

Revision 3, 2026-12-07. Revision 3 records the owner's rules v1.2 (section 12), set after the
stage 2 counts and charts and before any performance number. Revision 2 was approved by the owner
(section 11). Revision 1 was the draft. Written before any Lab 3 data was loaded or
any Lab 3 code was run. Once approved, results never change these criteria. The mechanical
rules are in `docs/rules_lab3.md` (v1.1, hashed in `results/rules_lab3.sha256`); its open
questions Q1 to Q12 were settled by the owner before approval.

## 1. Question
Do the owner's Setup B (trend-line bounce) and Setup C (break of the last lower high), with the
1h trend filter (rules v1.2; the 4h is a tag), on SPY, QQQ, IWM and DIA, long and short, earn more per trade than
matched random entries with the same stops and exits, after costs, on TRAIN? "No edge found" and
"inconclusive on sample size" are acceptable answers. No options, no paper trading, no live
trading, no purchases or sign-ups.

Why: Lab 2's Setup A fired about 5 times a year across the four symbols and behaved like random
entries. The owner takes 2 to 3 trades a week with three setups. Lab 3 defines the other two as
rules and tests them on a larger sample. Setup A is not re-tested.

## 2. Data split and limitations (disclosed before any run)
- TRAIN = 2016-01-04 to 2020-12-04: all work in this plan.
- TEST = 2020-12-05 to 2026-12-04: locked behind the existing loader lock (`--unlock-test` plus a
  matching frozen-spec hash) and the ledger (`results/test_ledger.json`), unchanged from Lab 2.
- **Limitation 1, prior use of TEST (confirmed by the owner).** TEST was used **once**, in Lab 2,
  for **Setup A** (E4 long with exit A, rules v1.2): 24 trades, label "inconclusive on sample
  size". The run is recorded in `results/test_ledger.json` and `docs/lab2_findings.md` section
  7, merged into this branch from `claude/lab2-test-e4-long-exit-a-ncpp6d`. The earlier
  "TEST declined" record was superseded the same day. TEST data has therefore been seen once,
  for Setup A only, and this plan treats TEST as not fully clean. The ledger refuses a second
  run of the Setup A spec; a Lab 3 spec would need its own frozen spec and the owner's approval.
- **Limitation 2, ideas drawn from TEST.** The owner's own trades of April and May 2026 (inside
  TEST; some are in `journal/trades.csv`, e.g. a "trend line bounce" on 2026-04-20) inspired
  Setups B and C. So TEST is not independent of the design: the setups were shaped by price
  action the TEST run would later judge. A TEST result is therefore weaker evidence than a clean
  holdout and will be reported with this caveat.
- **Limitation 3, related ideas already tested.** Lab 1 tested trend lines (about 35 SPY signals
  in 11 years, inconclusive) and break-of-structure ideas (Track R, none survived Holm). Lab 3's
  definitions differ (15m lines, 1h and 4h trend filter, 1h targets), but the same broad ideas
  have been searched before, and the running test count reflects that.
- **At most one TEST run per frozen setup**, only after the owner approves each one in writing.
  Nothing is retuned after any TEST run.

## 3. Test budget
- Counted tests before this lab: **456** (440 Lab 1 + 16 Lab 2), plus the one Lab 2 TEST run
  (Setup A).
- New primary tests: **12**, the cap:

| # | Setup | Direction | Exit |
| --- | --- | --- | --- |
| 1-4 | B | long, short | A fixed, B runner |
| 5-8 | C | long, short | A fixed, B runner |
| 9-12 | B and C pooled (union, Q12) | long, short | A fixed, B runner |

- **Running total after this lab: 456 + 12 = 468.**
- Each test pools SPY, QQQ, IWM and DIA. Per-symbol, per-year and tag results are descriptive.
- Holm-Bonferroni over this family of 12, family-wise alpha 0.05, one-sided. The running total
  of 468 is printed beside it so a reader can judge the whole search.
- No parameter grids: every number in rules section 8 is a single value.

## 4. Primary statistic, benchmark and bootstrap (exactly as Lab 2, plan sections 4 and 17)
- Per trade i: net R_i at 1 cent per side.
- **Matched random benchmark**: 1,000 random signal bars per trade from the 15m bars with a next
  bar, matched on symbol, direction, hour-of-session bucket, calendar year and trend state (rules
  v1.2: the 1h trend in the trade's direction, the same filter the trades use). Each random entry fills at the next 15m open, takes the
  same stop distance in atr15 units and the same target distance in R as trade i, the same exit
  (A or B), the same time stop, skip rules and costs. RM_i = mean net R of the 1,000 draws.
  Seed 45.
- **Excess** x_i = R_i - RM_i; primary statistic = mean excess.
- **p-value**: one-sided, H1 mean excess > 0, week-block bootstrap (whole calendar weeks of the
  signal, all four symbols together), 10,000 resamples, centred null, seed 5. Percentile
  intervals. The excess interval and p-value are shown only with 20 or more trades.
- Also reported: the percentile of the strategy's mean R among 1,000 random draw-sets.
- For the pooled tests (9-12) each trade keeps its own matched draws; a random draw is not
  shared between a B trade and a C trade.

## 5. Labels and closure rule (Lab 2 section 16.5, unchanged)
Each configuration gets one label, in this order:
1. **Inconclusive on sample size**: fewer than **30 trades** after one-trade-at-a-time.
2. **No edge found on TRAIN**: at least 30 trades, and mean net R at 1 cent is at or below 0, or
   mean excess over matched random is at or below 0.
3. **Exploratory lead**: at least 30 trades, mean net R > 0 and mean excess > 0. This proves
   nothing on its own. Its Holm-adjusted p-value is printed beside it; a lead with a
   Holm-adjusted p below 0.05 is reported as such but keeps the same label.

Closure:
- **If no configuration beats matched random after costs, the lab closes as "no edge found on
  TRAIN"** (with "inconclusive on sample size" for configurations under 30 trades). No rescue
  tuning, no new variants, no loosened thresholds, no TEST run.
- If there are leads, the owner may freeze one setup (B or C, one direction, one exit) per TEST
  run, written to `results/frozen_spec.yaml` and hashed; TEST runs once per frozen setup, only
  with the owner's approval. The proposal is the lead with the most clusters; ties go to exit A.
  The owner may decline TEST.

## 6. Power: minimum detectable effect
Lab 2 measured an SD of R of **1.7 to 2.2R** (higher than the 1.2R it assumed). MDE =
(z_alpha + z_0.80) x SD / sqrt(N), with z sums 3.48 at the strictest Holm step (alpha 0.05/12,
one-sided) and 2.49 at the loosest (alpha 0.05). Before clustering:

| Trades N | MDE at SD 1.7R (strict / loose) | MDE at SD 2.2R (strict / loose) |
| --- | --- | --- |
| 30 | 1.08 / 0.77 | 1.40 / 1.00 |
| 60 | 0.76 / 0.55 | 0.99 / 0.71 |
| 100 | 0.59 / 0.42 | 0.77 / 0.55 |
| 250 | 0.37 / 0.27 | 0.48 / 0.35 |
| 500 | 0.26 / 0.19 | 0.34 / 0.24 |

Clustering across the four correlated ETFs makes these larger. Stage 2 prints the MDE at the
actual signal counts (trades and clusters); stage 3 prints it from the measured block-bootstrap
standard error. Lab 1's best edges were about 0.06R, so even 500 trades could detect only an edge
4 times that size. A "not significant" result will be reported with its MDE and will not be
read as "no effect".

**Pass bar for any TRAIN label: at least 30 trades per configuration.**

## 7. Expected frequency (to be measured at stage 2)
The owner takes 2 to 3 trades a week, about 100 to 150 a year, or roughly 490 to 740 over the
4.9 TRAIN years, across all three setups. Stage 2 reports signals and tradable trades per year
for B and C per symbol and direction and compares them with that rate. If the rules fire far
less often, they do not capture what the owner trades; that is a finding about the rules, not a
reason to loosen them after the fact (a loosening would need a new plan revision before any
performance number, as in Lab 2 revision 3).

## 8. Checks that must pass before any result counts
1. **Causality test**: full detectors on TRAIN, then 25 random cut times (seed 20261208) per
   symbol, rerun on data truncated at the cut; every pivot, line, touch, R, L, pullback low,
   setup state, signal and entry before the cut must be identical. Unit tests on hand-made bars:
   a 15m pivot is invisible until 3 more bars close; a line is unusable until L2 is confirmed; a
   dropped line never returns; touch and trigger edge cases; fills at the next open.
2. **Random-walk check**: synthetic minutes (Lab 2's generator) through the detectors at stage 2
   (counts only) and the full pipeline at stage 3; for every configuration with 20 or more
   trades, zero must lie inside the 95 percent interval of mean excess. Not a counted test.
3. **Detector check** (owner review, a stop point): 12 random charts per setup (seed 1303), 15m
   candles with the trend line (B), R or L, entry, stop and target marked, stopping at the entry
   bar. Detector fixes are allowed at this point because no performance number exists yet; each
   fix is committed, logged and re-hashed.

## 9. Reported per configuration (stage 3, TRAIN only)
Every trade with tags; win rate with exact 95 percent interval; mean, median and total net and
gross R; average win and loss; profit factor; max drawdown in R; losing streak; hold time; MFE,
MAE, giveback; break-even slippage; exits A and B side by side on the same trades; matched
random mean, excess, interval, percentile and p-value (raw and Holm); MDE with trades and
clusters; label. Descriptive only: by year, symbol, setup, entry position, gap flag, trend-line
touches, time of day, consolidation tag. Buy-and-hold over TRAIN beside total return at 1
percent risk per trade. Low-sample warning under 100 trades. No filter or variant is chosen from
the descriptive splits; any idea they suggest is logged for a future, separately counted plan.

## 10. Stages (each committed, tests run, then a stop)
1. `docs/rules_lab3.md`, this plan, `config/lab3.yaml`, rules hash. **Stop for approval.**
2. TRAIN data (re-download into the git-ignored cache if absent; keys from the environment),
   detectors for B and C on the Lab 2 loader and bars, causality and random-walk checks, counts
   per setup, direction and symbol, attrition table, episodes and clusters, expected trades per
   year against the owner's 2 to 3 a week, 12 charts per setup. **Stop before any performance
   number.**
3. After chart approval: exits A and B, costs, matched benchmark, bootstrap, Holm, MDE, labels on
   TRAIN only. **Stop at the results.**
4. Journal template gets a `setup` column (A, B or C); findings with a plain-language verdict at
   the top; pull request.

## 11. Approval
- [x] Owner confirmed (2026-12-07): TEST was used once in Lab 2, for Setup A (E4 long, exit A).
  Branch merged; ledger and findings present (section 2, limitation 1).
- [x] Owner settled Q1 to Q12 (2026-12-07): Q2, Q9, Q12 and all other defaults accepted; **Q4
  changed** to one rule for both setups (cancel on a 15m close below the 1h HL). Rules v1.1,
  re-hashed in `results/rules_lab3.sha256`.
- [x] Owner approved stage 2 on TRAIN only (2026-12-07). Stop at the counts, the comparison with
  the owner's 2 to 3 trades a week and the 12 charts per setup, before any performance number.
- [x] Stage 2 run on TRAIN only (2026-12-07): counts, attrition, episodes, clusters, MDE, the
  comparison with the owner's rate and 12 charts per setup in `docs/lab3_counts.md`. Causality
  PASS (400 of 400), random-walk detector check PASS. No exit simulated, no performance number.
  **Stop for owner review of the counts and the 24 charts.**

## 12. Revision 3: rules v1.2 (owner, 2026-12-07)
Set after the stage 2 counts and the 24 detector charts. **No performance number on real data had
been computed**: stage 3 had been started once and was stopped by the owner before it wrote any
result; no result file existed and none was read. A random-walk excess check (synthetic data, no
edge by construction) had been run under v1.1; it is discarded and rerun under v1.2.
1. **Trend filter on the 1h only.** `trend_long` = 1h uptrend (shorts: 1h downtrend). The 4h
   trend at the signal is recorded as a tag and reported descriptively.
2. **Setup C**: the pullback low must be confirmed at least one 15m bar before the trigger bar
   (the confirming bar cannot trigger).
Consequences: the matched random benchmark matches on the 1h trend state (the filter the trades
use). Rules re-hashed in `results/rules_lab3.sha256`; causality check and stage 2 counts rerun.
Owner's go condition for stage 3: no setup under 10 trades and no errors. After any stage 3
result, no detector change. The 12 tests, labels, Holm and the running total (468) are
unchanged. TEST stays locked.
- [x] Owner set rules v1.2 (section 12) and approved stage 3 on TRAIN only (2026-12-07). v1.2
  counts: smallest configuration 49 trades; causality PASS 400 of 400; random-walk excess check
  PASS. Stage 3 run once on TRAIN; no detector change after the results. Findings in
  `docs/lab3_findings.md`. **Stop at the results.** TEST locked.
