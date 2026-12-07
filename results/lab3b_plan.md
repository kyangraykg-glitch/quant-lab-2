# Lab 3b pre-registered test plan

Revision 2, 2026-12-07. Revision 2 (owner, before any Lab 3b code was run and before any 5m bar
was built): the 4h-aligned test variants are removed; 6 primary tests, Holm over 6, running
total 474; the 4h trend is a tag and a descriptive split only (section 14). Revision 1 was the
draft. Once approved, results never change these criteria. The mechanical rules are in
`docs/rules_lab3b.md` (v1.1, hashed with `config/lab3b.yaml` block `trigger5m` in
`results/rules_lab3b.sha256`). Setups B and C stay on rules v1.2 (`docs/rules_lab3.md`, hash in
`results/rules_lab3.sha256`, unchanged and checked by code before every run).

## 1. Question
Does replacing the 15m trigger of Setups B and C with a 5m trigger (and, as a second exit, a 5m
runner) give long trades on SPY, QQQ, IWM and DIA that earn more per trade than matched random
entries with the same stops and exits, after costs, on TRAIN? Whether trades aligned with the 4h
trend do better is reported as a descriptive split only, not tested. "No edge found on TRAIN" and "inconclusive on
sample size" are acceptable answers. No options, no paper trading, no live trading, no purchases
or sign-ups.

Why: the owner reads structure on the 15m and 1h charts and uses the 5m chart to enter earlier and
to exit if needed. Lab 3 (15m trigger) found no edge; its best lead, C long, made +0.14R per trade
over 91 trades, excess over random +0.10R [-0.18, +0.39].

## 2. Data split and limitations (disclosed before any run)
- TRAIN = 2016-01-04 to 2020-12-04: all work in this plan.
- TEST = 2020-12-05 to 2026-12-04: locked behind the existing loader lock and ledger
  (`lab2/safety.py`, `results/test_ledger.json`), unchanged.
- **Limitation 1, TEST already used once.** Lab 2 ran TEST once, for Setup A (E4 long, exit A):
  24 trades, "inconclusive on sample size" (`docs/lab2_findings.md` section 7). TEST price data
  has been seen once. Lab 3 did not use TEST.
- **Limitation 2, ideas drawn from TEST.** The owner's own trades of April and May 2026, inside
  TEST, inspired Setups B and C. TEST is not independent of the design; a TEST result would be
  weaker evidence than a clean holdout and will be reported with this caveat.
- **Limitation 3, the 4h pattern came from TRAIN (why it is not tested).** In Lab 3 (15m entries, exit A, longs),
  trades with the 4h trend did better than those against it on B+C pooled (+0.23R on 58 trades
  vs -0.03R on 79). Split by setup the pattern is not consistent: B +0.44R aligned (20 trades) vs
  -0.32R (30); **C +0.12R aligned (38) vs +0.15R not aligned (53)**, so for C it does not hold.
  Because the pattern was found on TRAIN and the 5m trades share most of their setup episodes
  with the Lab 3 trades, a TRAIN test of it would mostly re-read the same data. Revision 2
  (owner): **the 4h alignment is a tag on every trade and a descriptive split only**; it is not a
  counted test, not a filter and cannot be a finding here.
- **Limitation 4, the same setups were already tested.** Lab 3's 12 tests used the same B and C
  structure on the same TRAIN data. Lab 3b changes the entry bar and one exit only. Its results
  are correlated with Lab 3's and are not independent confirmation of anything.

## 3. Test budget
- Counted tests before this lab: **468** (440 Lab 1 + 16 Lab 2 + 12 Lab 3), plus the one Lab 2
  TEST run (Setup A).
- New primary tests: **6** (revision 2; the cap was 12). All **long only**, all with the 5m
  trigger, no 4h requirement:

| # | Setup | Exit |
| --- | --- | --- |
| 1-2 | B | A fixed, B5 (5m runner) |
| 3-4 | C | A, B5 |
| 5-6 | B+C pooled (union, Q10) | A, B5 |

- **Running total after this lab: 468 + 6 = 474.**
- Each test pools SPY, QQQ, IWM and DIA. Per-symbol, per-year and tag results are descriptive.
- Holm-Bonferroni over this family of 6, family-wise alpha 0.05, one-sided, printed beside the
  labels (information). The running total of 474 is printed beside it.
- The 4h trend (aligned or not at the 5m signal close) is a tag on every trade, longs and
  shorts, and is reported as a descriptive split of each configuration (trades, mean net R,
  excess against each trade's own 1h-matched draws). No p-value, no label, not counted.
- Shorts (B, C, B+C, both exits) are run and reported **descriptively only**:
  no p-value, no label, not counted. Lab 3 shorts lost money in a mostly rising market and are
  too few to label usefully.
- The 2-cent cost run is a sensitivity analysis of the same 6 configurations, not a new test
  (section 5).
- The comparison of 5m with Lab 3's 15m results on the same setups is descriptive, not a test.
- No parameter grids: every number in rules section 8 is a single value.

## 4. Primary statistic, benchmark and bootstrap (as Lab 3, on 5m bars)
- Per trade i: net R_i at 1 cent per side.
- **Matched random benchmark**: 1,000 random signal bars per trade from the **5m** bars with a next
  bar, matched on symbol, direction, hour-of-session bucket, calendar year and the 1h trend in the
  trade's direction (the filter the trades use); no 4h matching **[Q6, owner v1.1]**. Each random
  entry fills at
  the next 5m open, takes the same stop distance in atr15 units and the same target distance in R
  as trade i, the same exit (A or B5), the same time stop, skip rules and costs. RM_i = mean net R
  of the 1,000 draws. Seed 46.
- **Excess** x_i = R_i - RM_i; primary statistic = mean excess.
- **p-value**: one-sided, H1 mean excess > 0, week-block bootstrap (whole calendar weeks of the
  signal, all four symbols together), 10,000 resamples, centred null, seed 6. Percentile
  intervals. The excess interval and p-value are shown only with 20 or more trades.
- Also reported: the percentile of the strategy's mean R among 1,000 random draw-sets.
- Pooled configurations: each trade keeps its own matched draws.

## 5. Costs
- **Base case: 1 cent per share per side.** Labels, p-values and Holm use this case only.
- **Sensitivity: 2 cents per share per side** on the same trades, with the random entries also at
  2 cents. Reported beside the base case: mean net R, excess and its interval, and the cost as a
  share of 1R (median and 90th percentile, in cents of 1R).
- Pre-registered reading: a lead whose mean net R or excess is at or below 0 at 2 cents is flagged
  **cost-fragile** in the findings. The flag does not change the label; it does make the
  configuration ineligible as a TEST proposal (section 8).
- Break-even cost per side (where mean net R crosses 0) is reported for every configuration.

## 6. Labels and closure rule (as Lab 3)
Each configuration gets one label, in this order:
1. **Inconclusive on sample size**: fewer than **30 trades**.
2. **No edge found on TRAIN**: at least 30 trades, and mean net R at 1 cent is at or below 0, or
   mean excess over matched random is at or below 0.
3. **Exploratory lead**: at least 30 trades, mean net R > 0 and mean excess > 0. This proves
   nothing on its own. Its Holm-adjusted p-value is printed beside it.

Closure:
- **If nothing beats matched random after costs, the lab closes as "no edge found on TRAIN"**
  (with "inconclusive on sample size" for configurations under 30 trades). No rescue tuning: no
  new trigger buffers, timeframes, filters, exits or loosened thresholds, and no TEST run.
- Any idea suggested by the descriptive splits is logged for a future, separately counted plan.

## 7. Power: minimum detectable effect
Lab 3 measured an SD of net R of **1.3 to 1.8R** (1.47R over all long exit-A trades). The 5m
trigger enters closer to the stop on many trades (smaller 1R), which may widen the spread of R,
so the table also shows 2.0R. MDE = (z_alpha + z_0.80) x SD / sqrt(N), z sums 3.24 at the
strictest Holm step (alpha 0.05/6, one-sided; revision 2) and 2.49 at the loosest (alpha 0.05). Before
clustering:

| Trades N | MDE at SD 1.5R (strict / loose) | MDE at SD 2.0R (strict / loose) |
| --- | --- | --- |
| 20 | 1.09 / 0.83 | 1.45 / 1.11 |
| 30 | 0.89 / 0.68 | 1.18 / 0.91 |
| 50 | 0.69 / 0.53 | 0.92 / 0.70 |
| 90 | 0.51 / 0.39 | 0.68 / 0.52 |
| 140 | 0.41 / 0.32 | 0.55 / 0.42 |
| 200 | 0.34 / 0.26 | 0.46 / 0.35 |

For orientation only: at 15m, Lab 3 had 50 B long, 91 C long and 137 B+C long trades. If the 5m
counts are similar, the smallest detectable effects are about 0.4 to 0.9R per trade, several times Lab 3's best lead (+0.14R). Stage 2 prints the MDE at the
real counts (trades and clusters) with the SD measured in Lab 3; stage 3 prints it from the
measured SD and block-bootstrap standard error. A "not significant" result will be reported with
its MDE and will not be read as "no effect".

**Pass bar for any TRAIN label: at least 30 trades per configuration.**

## 8. TEST (at most one run, only with the owner's written approval)
- TEST may be run **at most once in Lab 3b**, on **one** frozen specification (setup, exit,
  cost case, direction long), written to its own frozen-spec file and hashed
  **before** any TEST bar is loaded, and only after the owner approves it in writing. The ledger
  records the run and refuses a second one.
- The specification is chosen **before the owner sees any TEST result**, from TRAIN results only.
  Proposal rule (default, owner may change it before stage 3): among the exploratory leads that
  are not cost-fragile, the one with the most clusters; ties go to exit A. With no eligible lead there is no TEST run. The owner
  may decline TEST in any case.
- Disclosed with any TEST result: TEST was used once before (Lab 2, Setup A); the owner's April
  and May 2026 trades inside TEST inspired Setups B and C. Nothing is retuned after a TEST run.

## 9. Checks that must pass before any result counts
1. **Rules hashes**: v1.2 (`results/rules_lab3.sha256`) and Lab 3b (`results/rules_lab3b.sha256`)
   checked by code before every run.
2. **Causality test** (no look-ahead on 5m bars): full pipeline on TRAIN, then 25 random cut
   times per symbol at arbitrary minutes (seed 20261209), so that cuts fall inside 5m and 15m
   bars; rerun on data truncated at the cut; every 5m bar, atr5, armed state, trigger level,
   signal, stop, target and entry before the cut must be identical, and no partial 5m bar may be
   used. Unit tests on hand-made bars: a 5m bar is invisible until its last minute closes; a 5m
   bar starting before the pending 15m close cannot trigger; shared-close order (Q2); fills at the
   next 5m open; runner exit on a 5m close below the previous low; time stop at the 5m bar.
3. **Random-walk check**: synthetic minutes (Lab 2's generator) through the pipeline: counts at
   stage 2, full pipeline with the benchmark at stage 3; for every configuration with 20 or more
   trades, zero must lie inside the 95 percent interval of mean excess. Not a counted test.
4. **Detector check** (owner review, a stop point): 12 random charts per setup (seed 1304), 5m
   candles with the 15m levels (trend line for B, R or L, 1h HL), the armed time, the trigger
   bar, the entry, stop and target, stopping at the entry bar. Detector fixes are allowed only
   here, before any performance number; each fix is committed, logged and re-hashed.

## 10. Reported per configuration (stage 3, TRAIN only)
Every trade with tags; win rate with exact 95 percent interval; mean, median and total net and
gross R; average win and loss; profit factor; max drawdown in R; losing streak; hold time; MFE,
MAE, giveback; break-even cost; exits A and B5 side by side on the same trades; matched random
mean, excess, interval, percentile and p-value (raw and Holm); MDE with trades and clusters; SD of
R; label; the 2-cent sensitivity (section 5). Descriptive only: by year, symbol, setup, 4h tag,
entry timing versus the 15m trigger (minutes earlier, `no 15m trigger` share), gap flag, entry
position, time of day, consolidation tag; shorts; and a side-by-side with Lab 3's 15m results
for the same setup, exit and direction. Buy-and-hold over TRAIN beside total return at 1 percent
risk per trade. Low-sample warning under 100 trades. No filter or variant is chosen from the
descriptive splits.

## 11. Expected frequency (measured at stage 2)
The owner takes 2 to 3 trades a week with three setups (about 490 to 740 over the 4.9 TRAIN
years, roughly 257 weeks). Under v1.2 at 15m, A+B+C gave about 1.2 trades a week across four
symbols and both directions. Stage 2 reports, for the 5m trigger, signals and tradable trades
per year and per week for B, C and B+C (long; shorts beside), per symbol, with the attrition
(armed, triggered, skipped and why, blocked by an open trade), the count of setups the 15m rule
would have triggered but the 5m rule did not (Q9), and the comparison with the owner's rate. A
low rate is a finding about the rules, not a reason to loosen them.

## 12. Stages (each committed, tests run, then a stop)
1. `docs/rules_lab3b.md`, this plan, `config/lab3b.yaml`, rules hash. **Stop for approval.**
2. 5m bars, atr5, the 5m trigger on the v1.2 state machine, the 5m runner, causality and
   random-walk checks, counts per configuration, weekly rate against the owner's 2 to 3, 12
   charts per setup. **Stop before any performance number.**
3. After chart approval: exits A and B5, costs at 1 and 2 cents, matched benchmark, bootstrap,
   Holm, MDE, labels on TRAIN only, plain-language summary. **Stop at the results.**
4. Journal template gets an `entry_tf` column (5m or 15m); findings with the verdict at the top;
   pull request.

## 13. Approval
- [x] Owner settled Q1 to Q12 of `docs/rules_lab3b.md` (2026-12-07): defaults accepted except Q5
  and Q6 (4h a tag only, no 4h matching), rules v1.1.
- [x] Owner set the primary tests to 6, long only, Holm over 6, running total 474 (revision 2,
  section 3).
- [x] Owner approved stage 2 on TRAIN only (2026-12-07). Stop before any performance number.
- [ ] TEST proposal rule and disclosures (section 8): to confirm before any TEST decision.
- [x] Stage 2 run on TRAIN only (2026-12-07): `docs/lab3b_counts.md`. Causality PASS 400 of 400
  (all cuts inside a 5m bar); regression against Lab 3's detector identical; random-walk
  detector check PASS; 45 unit tests pass. Smallest primary configuration: B long, 57 trades
  (floor). No exit simulated, no performance number. **Stop for owner review of the counts and
  the 24 charts.**
- [x] Owner approved the 24 charts and stage 3 on TRAIN only (2026-12-07). Random-walk excess check
  PASS (12 of 12). Stage 3 run once on TRAIN; no detector change after the results. Findings in
  `docs/lab3b_findings.md`: no edge demonstrated; C long (exits A and B5) exploratory leads, not
  cost-fragile; B long and B+C long no edge found. **Stop at the results.** TEST locked.

## 14. Revision 2 (owner, 2026-12-07)
Set before any Lab 3b code was run, any 5m bar was built or any data was loaded for Lab 3b.
1. The 4h-aligned test variants are removed. Primary tests: long only, B, C and B+C, exits A and
   B5: **6 tests**, Holm over 6, running total **474**.
2. The 4h trend stays a tag on every trade and is reported as a descriptive split only (rules
   v1.1, Q5). Random entries are matched on the 1h trend only, as in Lab 3 (Q6).
3. Everything else in revision 1 is unchanged. Rules re-hashed in `results/rules_lab3b.sha256`.
