# LESSONS.md: starting the new lab

Carried over from the first repo (kyangraykg-glitch/quant-lab, branch claude/relaxed-meitner-nxfwg1, pull request #2). Read this first. Do not write code until a plan is approved.

## 0. Ground rules (unchanged)
1. Research and simulation only. No live orders, ever. No paper trading for now (owner decision). If a trading client is ever added later, it must refuse any endpoint except paper-api.alpaca.markets.
2. Never print, log, commit or hard-code API keys. Read ALPACA_API_KEY and ALPACA_API_SECRET from environment variables. Print lengths only when checking.
3. No look-ahead. Every feature and signal may use only bars that had closed. Every feature module needs a causality test: cut the bars after time T, recompute, and require every earlier row to be identical.
4. Everything tunable lives in a config file. No magic numbers in code.
5. Write the plan first, commit it, show the owner the diff, and wait for approval before building or running anything. Plans are pre-registered: results never change the criteria.
6. Build in stages, run tests after each stage, commit each stage, and stop for review.

## 1. What the first lab found (TRAIN 2016-01-04 to 2020-12-04, SPY and QQQ, shares only, 15-minute bars)
- 440 tests were counted: 405 Phase 1 configurations, 13 v2 configurations and 22 Track R concept tests. A further 238 diagnostic runs chose nothing.
- Nothing passed the robustness bar. Nothing has been proven to work. TEST was never run.
- The v2 baseline (1hr break, 15-minute trigger, 1 ATR stop and target) made +0.061R per trade before costs and -0.028R at 2 cents per share per side. It breaks even at about 1.2 cents per side.
- Entries beat random entries (about the 98th percentile) but random entries lose too, so the levels pick slightly better spots without making money.
- Tuning was unstable across years and overfit. On random-walk data, tuned TRAIN looked profitable (+0.07R) and the test period fell apart (-0.13R).
- Failed or no better: sideways-only, hard and soft structure filters, overlapping levels, retests, calls-only, wider stops, breakeven at 0.75R.
- Track R (break of structure, change of character, key areas, supply and demand, sweeps, breakout-retest, range edges, conditioning splits): none survived Holm-Bonferroni. The best lead was key-area sweeps (+0.111 ATR vs baseline in all 5 years) but it still lost after costs.
- Inconclusive: the full ICC sequence (23 events), supply and demand (too few events), trend lines (about 35 SPY signals in 11 years), news effects (CPI and jobs dates missing; FOMC groups under 30 trades).
- Not tested: options and Greeks, real fills, the owner's discretionary judgment, slower timeframes, other markets.
- Main lesson: at 15-minute horizons, costs of about 0.07 to 0.08 ATR per round trip exceed any edge found.

## 2. Test budget and data status (carry forward)
- Running test count entering the new lab: 440. Any new selection test must be corrected for the total.
- TEST period 2020-12-05 to 2026-12-04 has NEVER been run for any strategy. It can be used once, for a single frozen candidate. Treat it as unspent.
- Alpaca SIP history starts 2016-01-04 for SPY and QQQ. SPY/QQQ before 2016 are NOT available from Alpaca. IWM and DIA are available for 2016 to 2020.
- Longer daily history (before 2016) would need another source. Do not sign up for or download from any source without asking the owner.

## 3. Method rules that worked
- Event study first: forward returns after costs at fixed horizons against a baseline matched on instrument, time of day, volatility, regime and year. Resample whole sessions for confidence intervals.
- Report the minimum detectable effect for every test so "not significant" is not read as "no effect".
- Multiple-testing correction (Holm-Bonferroni) across a pre-declared set of primary tests. A survivor also needs at least 100 events, the same sign in at least 4 of 5 years and a positive return after costs. Survivors are still labelled exploratory until validated on data they were not found on.
- Always report break-even cost, the number of configurations tried, results by year, and a random-entry benchmark with the same exits and costs.
- Cap variants per idea at 10. Never retune after seeing a holdout. If nothing survives, the track closes as "no edge found" and the bar is not loosened.
- Ideas from Reddit, YouTube or TikTok are idea sources only. Log the source of every idea. Evidence comes only from tests.

## 4. Reusable pieces from the first repo (review before copying)
Data download and parquet cache with request_end() 30-minute delay cap; market calendar with DST and early closes; 1hr and 4hr bars anchored at 09:30; swing and structure code with confirmation lag; the causality test pattern; matched-baseline event study; Holm correction; session bootstrap; the TEST ledger guard that refuses a second run.

## 5. Environment notes
- Cloud environment quant-lab-paper holds ALPACA_API_KEY and ALPACA_API_SECRET (paper keys). Allowed domains: data.alpaca.markets and paper-api.alpaca.markets. Env variables load only when a session starts, so start a new session after any change.
- The setup script refers to a quant-lab/ folder. Update it for the new repository name.
- YAML trap: an unquoted off is read as false. Quote it.
- pandas 3 can store datetimes in microseconds. Route all timestamp conversions through one helper that forces nanoseconds.

## 6. What the new lab will study
Owner wants a fresh start with these directions, but not paper trading:
1. A new plan on slower timeframes (4-hour, daily, multi-day holds), where costs are a smaller share of each trade. Warning: fewer events, so lower statistical power. The plan must state the minimum detectable effect and how many instruments or years are needed.
2. A clean repository and structure built from the lessons above.
3. A new idea the owner will describe. Do not assume what it is.
