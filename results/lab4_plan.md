# Lab 4 pre-registered test plan

Revision 2, 2026-12-07 (owner): TRAIN 2016-01-04 to 2024-12-31, holdout 2025-01-01 to 2026-12-04
locked (section 14). Revision 1 was approved by the owner on 2026-12-07; it was written before any
Lab 4 data was downloaded or any Lab 4 code was run. Once approved, results never change these criteria. The mechanical rules are in
`docs/rules_lab4.md` (v1.1), hashed with `config/lab4.yaml` block `lab4` and this plan in
`results/rules_lab4.sha256`. Setups B and C stay on rules v1.2 (`results/rules_lab3.sha256`) and
the 5m trigger on Lab 3b v1.1 (`results/rules_lab3b.sha256`); both are checked by code before
every run.

## 1. Question
Do Setups B and C, long, with the rules frozen exactly as in Lab 3 (15m trigger) and Lab 3b (5m
trigger), exit A, earn more per trade than matched random entries with the same stops, targets,
time stop and costs, **on TSLA, GLD, PLTR, AAPL and NVDA**, instruments the rules were never
examined on, on TRAIN (2016-01-04 to 2024-12-31)? "No edge found on TRAIN" and "inconclusive on sample size" are acceptable
answers. No rule is loosened or tuned. No options, no paper trading, no live trading, no
purchases or sign-ups.

Why: Labs 2, 3 and 3b found no detectable edge on SPY, QQQ, IWM and DIA, with samples that could
only detect effects of about 0.3 to 0.9R per trade (2016 to 2020 only). New instruments add trades and, more
importantly, a test the rules were not shaped on.

## 2. Data split and limitations (disclosed before any run)
- **TRAIN = 2016-01-04 to 2024-12-31** (revision 2): all work in this plan.
- **Holdout ("TEST" in the code) = 2025-01-01 to 2026-12-04, locked.** Lab 2's lock code
  (`lab2/safety.py`) with Lab 4's window and its own frozen-spec files (`config/lab4.yaml` block
  `lab4`, hashed): any request ending after the close of 2024-12-31 is refused unless the unlock
  flag is set, `results/lab4_frozen_spec.yaml` matches its hash and the ledger
  (`results/test_ledger.json`, which records the new windows) has no run for that spec.
- **Disclosure 1, Lab 2 used the old TEST period once.** Lab 2 ran 2020-12-05 to 2026-12-04 once,
  for **Setup A only** (E4 long, exit A, SPY, QQQ, IWM, DIA): 24 trades, "inconclusive on sample
  size". Of that period, 2020-12-05 to 2024-12-31 is now Lab 4 TRAIN, and 2025-01-01 to 2026-12-04
  is the holdout. So the holdout's price data on the old four was seen once, through Setup A. The
  new symbols' data after 2020-12-04 had never been loaded by any lab.
- **Disclosure 2, no B or C detector had seen data after 2020-12-04** before this revision. Labs 3
  and 3b ran on 2016-01-04 to 2020-12-04 only, and Lab 4 stage 2 under revision 1 used that window
  too (its outputs were discarded, section 14).
- **Disclosure 3, ideas drawn from the holdout.** The owner's own trades of April and May 2026
  inspired Setups B and C, and they **fall inside the holdout**. They may have been on the new
  symbols (they are on the owner's watchlist). "Never examined" means never examined by any lab;
  it does not mean the owner never looked at these charts. A holdout result would be weaker
  evidence than a clean holdout and will be reported with this caveat.
- **Disclosure 4, the old TEST years are now TRAIN.** Moving 2020-12-05 to 2024-12-31 into TRAIN is
  the owner's decision, made after Labs 2 to 3b closed with no edge and before any B or C detector
  ran on those years. The holdout is shorter (about 23 months, about 485 sessions) and can detect
  only large effects; see section 7.
- **Limitation 3, the instruments were chosen by the owner**, not at random. NVDA, TSLA and AAPL
  rose very strongly in 2016 to 2020. Long-only trend rules will look good on such symbols in
  absolute terms; that is why the primary statistic is the excess over random long entries
  matched on symbol, year, hour and the 1h trend, which take the same drift.
- **Limitation 4, PLTR** listed on 2020-09-30, so it has about four years of TRAIN (revision 2),
  against about nine for the others.
- **Limitation 5, the two triggers are not independent.** The 15m and 5m lines share most of
  their setup episodes, so 6 tests are really about 3 questions asked twice. Holm treats them as
  6, which is conservative.
- **Limitation 6, costs on split-adjusted prices.** Charged per real share at the time of the
  trade (rules section 4, Q1), otherwise pre-split NVDA, TSLA and AAPL trades would pay many
  times the real cost.

## 3. Test budget
- Counted tests before this lab: **474** (440 Lab 1 + 16 Lab 2 + 12 Lab 3 + 6 Lab 3b), plus the
  one Lab 2 TEST run (Setup A).
- New primary tests: **6**, all **long**, **exit A**, cost 1 cent per real share per side, on the
  **new instruments only** (TSLA, GLD, PLTR, AAPL, NVDA pooled):

| # | Setup | Trigger |
| --- | --- | --- |
| 1-2 | B | 15m (v1.2), 5m (3b v1.1) |
| 3-4 | C | 15m, 5m |
| 5-6 | B+C pooled (union, shared entry bar counted once as B) | 15m, 5m |

- **Running total after this lab: 474 + 6 = 480.**
- Holm-Bonferroni over these 6, family-wise alpha 0.05, one-sided, printed beside the labels.
  The running total of 480 is printed beside it.
- **Secondary, descriptive (no p-value in the family, no label, not counted):** the same 6
  configurations on all nine symbols pooled, and on the old four (SPY, QQQ, IWM, DIA). The old
  four line repeats Lab 3 and Lab 3b exit A and is not new evidence.
- **Descriptive only:** per symbol; ETF (GLD) against single stocks (TSLA, PLTR, AAPL, NVDA) in
  the new group; by year; by tag (4h alignment, earnings-gap proxy, gap flag, entry position,
  time of day, consolidation, entry timing for 5m trades); leave-one-symbol-out for the primary
  line; shorts (B, C, B+C, both triggers, exit A).
- The 2-cent run is a sensitivity analysis of the same configurations, not a new test.
- No parameter grids: every number is a single value (rules section 7).

## 4. Primary statistic, benchmark and bootstrap (as Lab 3b)
- Per trade i: net R_i at 1 cent per real share per side.
- **Matched random benchmark**: 1,000 random signal bars per trade from the trigger's own bars
  (15m bars for the 15m line, 5m bars for the 5m line) with a next bar, matched on **symbol**,
  direction, hour-of-session bucket, calendar year and the 1h trend in the trade's direction; no
  4h matching. Each random entry fills at the next bar's open, takes the same stop distance in
  atr15 units and the same target distance in R as trade i, exit A, the same time stop, skip rules
  and cost per real share. RM_i = mean net R of the 1,000 draws. Seed 47 (15m) and 48 (5m).
- **Excess** x_i = R_i - RM_i; primary statistic = mean excess.
- **p-value**: one-sided, H1 mean excess > 0, week-block bootstrap (whole calendar weeks of the
  signal, all symbols of the line together **[Q4]**), 10,000 resamples, centred null, seed 7.
  Percentile intervals. The excess interval and p-value are shown only with 20 or more trades.
- Also reported: the percentile of the strategy's mean R among 1,000 random draw-sets.
- Pooled configurations: each trade keeps its own matched draws.

## 5. Costs
- **Base case: 1 cent per real share per side.** Labels, p-values and Holm use this case only.
- **Sensitivity: 2 cents per real share per side**, random entries also at 2 cents. Reported
  beside the base case: mean net R, excess and interval, cost as a share of 1R (median and 90th
  percentile).
- **Break-even cost per side**, in cents per real share, for every configuration and **per
  symbol**.
- A lead whose mean net R or excess is at or below 0 at 2 cents is flagged **cost-fragile**. The
  flag does not change the label; it makes the configuration ineligible as a TEST proposal.

## 6. Labels and closure rule (as Lab 3b)
Each primary configuration gets one label, in this order:
1. **Inconclusive on sample size**: fewer than **30 trades**.
2. **No edge found on TRAIN**: at least 30 trades, and mean net R at 1 cent is at or below 0, or
   mean excess over matched random is at or below 0.
3. **Exploratory lead**: at least 30 trades, mean net R > 0 and mean excess > 0. This proves
   nothing on its own. Its Holm-adjusted p-value is printed beside it.

An edge counts as **demonstrated on TRAIN** only for an exploratory lead whose Holm-adjusted
p-value is below 0.05. Even then it stays exploratory until it holds on data it was not found on.

Closure:
- **If no primary configuration on the new instruments is an exploratory lead (nothing beats
  matched random after costs), the lab closes as "no edge found on TRAIN"** (with "inconclusive
  on sample size" for configurations under 30 trades).
- No rescue tuning: no new triggers, timeframes, filters, exits or thresholds. **No symbol
  selection after seeing results**: no symbol is added to or dropped from any line, and no
  per-symbol or ETF-versus-stock result is promoted to a test. Ideas from the descriptive splits
  are logged for a future, separately counted plan.

## 7. Power: minimum detectable effect
SD of net R measured on long exit A: Lab 3 (15m) 1.45 to 1.52R, Lab 3b (5m) 1.32 to 1.79R. MDE =
(z_alpha + z_0.80) x SD / sqrt(N); z sums 3.24 at the strictest Holm step (alpha 0.05/6,
one-sided) and 2.49 at the loosest (alpha 0.05). Before clustering:

| Trades N | SD 1.3R (strict / loose) | SD 1.5R | SD 1.8R |
| --- | --- | --- | --- |
| 30 | 0.77 / 0.59 | 0.89 / 0.68 | 1.06 / 0.82 |
| 50 | 0.59 / 0.46 | 0.69 / 0.53 | 0.82 / 0.63 |
| 100 | 0.42 / 0.32 | 0.49 / 0.37 | 0.58 / 0.45 |
| 140 | 0.36 / 0.27 | 0.41 / 0.32 | 0.49 / 0.38 |
| 180 | 0.31 / 0.24 | 0.36 / 0.28 | 0.43 / 0.33 |
| 250 | 0.27 / 0.20 | 0.31 / 0.24 | 0.37 / 0.28 |
| 350 | 0.22 / 0.17 | 0.26 / 0.20 | 0.31 / 0.24 |

**Plain expectation (revision 2, stated before any count on the new window):** TRAIN is now
about 9 years for four new symbols and about 4 for PLTR, about 40 symbol-years against Lab 3b's
about 20 (four ETFs over 4.9 years). If single stocks fire at the ETFs' rate (Lab 3: about 7 B+C
long trades per symbol-year at 15m; Lab 3b: about 9 at 5m), expect roughly 280 (15m) to 380 (5m)
B+C long trades on the new symbols, and an MDE of about 0.2 to 0.3R per trade. The leads so far
were +0.02 to +0.10R over random. **Lab 4 on TRAIN can still detect only an effect two to three
times larger than anything seen so far.**
Its main value is the out-of-sample direction check: does the sign of the excess hold on symbols
the rules never saw. Stage 2 prints the MDE at the real counts (trades and clusters) with the
measured SD; stage 3 prints it from the new trades' SD.

**Pass bar for any TRAIN label: at least 30 trades per configuration.**

## 8. Holdout (at most one run, only with the owner's written approval)
"TEST" below means the locked holdout, 2025-01-01 to 2026-12-04 (revision 2).
- TEST stays locked. At most **one** TEST run in Lab 4, on **one** frozen specification (setup,
  trigger, exit A, cost case, long, symbols = the five new instruments), written to
  `results/lab4_frozen_spec.yaml` and hashed in `results/lab4_frozen_spec.sha256` **before** any
  holdout bar is loaded, and only after the owner
  approves it in writing. The ledger records the run and refuses a second one.
- The specification is chosen **before the owner sees any TEST result**, from TRAIN results
  only. Proposal rule (default, owner may change it before stage 3): among the primary
  exploratory leads that are not cost-fragile, the one with the most clusters; ties go to the
  15m trigger. With no eligible lead there is no TEST run. The owner may decline TEST in any case.
- Disclosed with any TEST result: Lab 2 used 2020-12-05 to 2026-12-04 once, for Setup A only; no
  B or C detector had loaded data after 2020-12-04 before revision 2; the owner's April and May 2026
  trades inspired Setups B and C and fall inside the holdout (section 2).
- Power: about 485 holdout sessions. At the TRAIN trade rate, a single configuration would have
  very roughly 60 to 90 holdout trades on the new symbols, so the holdout could detect only an
  effect of about 0.4 to 0.6R per trade. Stage 3 prints this from the real TRAIN rate.

## 9. Checks that must pass before any result counts
1. **Rules hashes**: Lab 3 v1.2, Lab 3b v1.1 and Lab 4 (this plan, the rules, the config block)
   checked by code before every run; any mismatch refuses the run.
2. **Data coverage** per symbol and session (rules section 3), split factors and the splits found
   (rules section 4).
3. **Regression** on the old four against Lab 3 and Lab 3b trade lists, on their own window
   2016-01-04 to 2020-12-04 (rules section 6).
4. **Causality** on the new symbols' TRAIN data: 25 random cut times per new symbol at arbitrary
   minutes (seed in config), both triggers; every bar, level, armed state, signal, stop, target,
   entry and the earnings-gap tag before the cut must be identical after truncation.
5. **Random-walk check**: synthetic minutes (Lab 2's generator) for five synthetic symbols
   started at each new symbol's first TRAIN adjusted price, through the pipeline: counts at stage
   2; full pipeline with the benchmark at stage 3; for every configuration with 20 or more trades,
   zero must lie inside the 95 percent interval of mean excess. Not a counted test.
6. **Detector check** (owner review, a stop point): 12 random charts per setup on the new
   symbols, 6 from each trigger **[Q3]**, drawn by seed; candles with the levels, armed time,
   trigger bar, entry, stop and target, stopping at the entry bar. Detector fixes are allowed only
   here, before any performance number, and would be logged and re-hashed. The detector code is
   shared with Labs 3 and 3b, so a fix would also be re-checked against section 9.3.

## 10. Reported per primary configuration (stage 3, TRAIN only)
Trades and clusters; win rate with exact 95 percent interval; mean, median and total net and gross
R; average win and loss; profit factor; max drawdown in R; losing streak; hold time; MFE, MAE,
giveback; matched random mean, excess, interval, percentile and p-value (raw and Holm); MDE with
trades and clusters; SD of R; label; the 2-cent sensitivity; break-even cost overall and per
symbol. Secondary lines (nine symbols, old four) with the same columns, marked descriptive.
Descriptive splits as listed in section 3. Buy-and-hold per symbol over TRAIN beside total return
at 1 percent risk per trade. Low-sample warning under 100 trades.

## 11. Expected frequency (measured at stage 2)
The owner takes 2 to 3 trades a week. Lab 3 (15m) gave about 1.2 A+B+C trades a week on the old
four. Stage 2 reports signals and tradable trades for B, C and B+C, long and short, both
triggers, per symbol and per year, with attrition (armed, triggered, skipped and why, blocked by
an open trade), and the **weekly rate across all nine symbols** over TRAIN 2016 to 2024 against the owner's 2 to 3 (PLTR
counted over its own weeks). A low or high rate is a finding about the rules, not a reason to
change them.

## 12. Stages (each committed, tests run, then a stop)
1. `docs/rules_lab4.md`, this plan, `config/lab4.yaml`, hashes. **Stop for approval.**
2. Download TRAIN minutes 2016-01-04 to 2024-12-31 for all nine symbols (PLTR from its listing)
   and daily bars raw and split-adjusted for the split factors; run both detectors on all nine. Report coverage,
   split factors, counts per setup, trigger, symbol and direction, weekly rate against the owner,
   regression, causality and random-walk checks, MDE at the real counts, and 12 charts per setup
   on the new symbols. **Stop before any performance number.**
3. After chart approval: exit A, costs at 1 and 2 cents per real share, matched benchmark,
   bootstrap, Holm, labels on TRAIN only, plain-language summary. **Stop at the results.**
4. `docs/lab4_findings.md` with the verdict at the top; pull request.

## 13. Approval
- [x] Owner settled Q1 to Q6 of `docs/rules_lab4.md` (2026-12-07): all defaults accepted, Q1 cost per
  real share at the time of the trade.
- [x] Owner approved this plan (6 primary tests on the new instruments, Holm over 6, running
  total 480) and stage 2 on TRAIN only (2026-12-07): charts 12 per setup, new symbols only, 6 per
  trigger. Stop before any performance number.
- [x] Owner revision 2 (2026-12-07): TRAIN 2016-01-04 to 2024-12-31, holdout 2025-01-01 to
  2026-12-04 locked, regression on 2016-01-04 to 2020-12-04, disclosures in section 2; rules stay
  frozen; re-hash, commit, then stage 2 on the new TRAIN window. Stop before any performance number.
- [x] Stage 2 run on TRAIN 2016-01-04 to 2024-12-31 (2026-12-07): `docs/lab4_counts.md`.
  Regression on the old four PASS (283 of 283 and 383 of 383); causality PASS 1,125 of 1,125;
  random-walk detector check PASS; 50 unit tests pass. Smallest primary configuration: B long 15m,
  114 trades (floor). No exit simulated, no performance number. **Stop for owner review of the
  counts and the 24 charts.**
- [x] Owner approved the 24 charts and stage 3 on TRAIN only (2026-12-07), with conditions: all six
  primary tests reported with their labels whatever they show; the 2-cent run with the
  cost-fragile flag; no rule or test changed after results (anything else is a new, separate plan);
  the 2025-2026 holdout not touched; stop at the results, no pull request yet.
- [x] Stage 3 run once on TRAIN 2016-01-04 to 2024-12-31 (2026-12-07). Random-walk excess check PASS
  (12 of 12) before the real run. Findings in `docs/lab4_findings.md`: no edge demonstrated (Holm
  1.00 on all six); C long 15m and C long 5m exploratory leads, not cost-fragile; B long and B+C
  long no edge found. No rule, test or symbol changed after the results. Holdout not requested.
  **Stop at the results; no pull request yet.**
- [ ] TEST proposal rule and disclosures (section 8): to confirm before any TEST decision.

## 14. Revision 2 (owner, 2026-12-07)
1. TRAIN becomes 2016-01-04 to 2024-12-31 for all nine symbols (PLTR from its listing); the locked
   holdout becomes 2025-01-01 to 2026-12-04. The lock refuses any request after the close of
   2024-12-31 without the unlock flag and Lab 4's own frozen spec; the ledger records the windows.
2. The old-four regression check stays on 2016-01-04 to 2020-12-04 against Lab 3 and Lab 3b.
3. Rules for Setups B and C, both triggers, exit A, tags, costs, the 6 primary tests, Holm over 6,
   the running total of 480, labels and the closure rule are unchanged. Rules file v1.1 changes
   only the windows.
4. State at the time of the revision: stage 2 under revision 1 (2016 to 2020 window) had finished
   its detector counts and 24 charts, and its causality, random-walk and regression checks were
   still running. They were stopped. No exit was simulated and no performance number computed.
   Its outputs were discarded uncommitted and not reported; the owner had not seen them. The code
   is reused unchanged except for the window settings.
