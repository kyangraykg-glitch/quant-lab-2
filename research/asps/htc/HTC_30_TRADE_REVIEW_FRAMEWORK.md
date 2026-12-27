# HTC-A 30-trade review framework

> **Approved by the owner 2026-12-27, with clarifications (decision A-12).** It changes no HTC rule, frozen criterion or class, and does not amend HTC-A's approved protocol.

## 1. What the review decides
The approved protocol requires an owner review at 30 closed trades but does not say what a given result means. This framework supplies that.

**Thirty trades never establish validation and never authorize live trading.** The review can end in only three ways:

| Outcome | Meaning |
|---|---|
| **Discontinue** | The average is 0R or below. Observation ends and the implementation closes. *This is an operating decision, not proof that the true average is negative* |
| **Inconclusive** | The evidence does not settle it. The class stays REMAIN_CLOSED |
| **Consider further validation** | The new trades meet the standard. The owner *may* ask for a validation proposal |

## 2. What is counted
- **Trades:** closed HTC-A trades with a trigger on or after 2027-01-04, as the approved protocol defines and its script records: every qualifying setup (the *setup book*). The executable account, one position per instrument and at most 3R open (the *portfolio book*), is always reported beside it on every measure in section 4.
- **Results:** in R, after stressed costs. Base cost is also shown.
- **New trades only.** The 2016–2026 trades are background. They are never added to reach 30.
- **HTC-B never counts.** It is a comparison on the same entries.

## 3. Validity checks, before any result is read
1. Code checksums match the frozen version.
2. No integrity stop is unresolved, and there are no missing or partial bars around any counted trade.
3. No rule changed during observation.

If a check fails, results are not interpreted until it is resolved and logged.

## 4. The standard

**Source of each criterion:** *existing* = already in the governing objectives or HTC's frozen contract. *New* = introduced for this review. The owner approved applying them all here.

| # | Measure | Needed for "consider further validation" | Source |
|---|---|---|---|
| 1 | Stressed expectancy | ≥ +0.30R | Existing objective |
| 2 | Stressed profit factor | ≥ 1.75 | Existing objective |
| 3 | Maximum drawdown | ≤ 15R | Existing: preferred objective; limit in HTC's contract |
| 4 | Win rate | ≥ 50%, **or** the owner explicitly accepts the actual figure | Existing minimum. The owner accepted about 50% for HTC on 2026-12-20 |
| 5 | Uncertainty | One-sided 90% lower bound of the average above 0R, by HTC's frozen method: resampling whole calendar months, 5,000 draws, seed 0 | Existing method and level (C6), but there on the portfolio book. New here on the counted setups |
| 6 | Concentration | Still positive without the best **three** trades | New. HTC's contract used five of 41 trades; three of 30 is a similar share |
| 7 | Matched control | At least +0.10R better than comparable random entries | Existing in HTC's contract (C7). Data permission still needed to run it: §6 |

**Why a confidence bound is used here (criterion 5).** It is a single, fixed test for this review, not a general ASPS rule. About 30 trades can average well above zero by luck, so the size of the average alone is not enough. Whole months are resampled because nearby trades move together. It is one-sided at 90% because a small sample could rarely meet a stricter level. It is still a weak test at this size.

**The portfolio book can hold back the recommendation** (definition approved by the owner, 2026-12-27). *Material underperformance* means the portfolio book has any of:
- stressed expectancy below +0.30R;
- stressed profit factor below 1.75;
- maximum drawdown above 15R, unless the owner has explicitly accepted it.

Then the outcome can be at most **"consider, qualified"**: the report names the shortfall first, and the owner must accept it explicitly before any validation proposal.

**Falling short of the objectives is not the same as being unprofitable.** For each book, the report states three separate things:

| Statement | Possible wording |
|---|---|
| **What was observed** | *Meets the ASPS objectives* · *Profitable after costs, below the ASPS objectives* · *Not profitable after costs* |
| **What can be concluded statistically** | The average with its 90% range, and whether the range includes zero. Thirty trades prove neither profit nor loss |
| **What is decided** | Discontinue, inconclusive, or consider further validation. None of them is validation |

**Two differences from HTC's frozen contract:**
- **Which trades.** The contract applied its main criteria to the portfolio book. The approved observation counts every setup, so this review does too, with the rule above as the safeguard.
- **What is left out.** The contract also required at least 5 of 6 years positive with none below −3R (C5), and at least 6 trades a year (C8). With about 30 trades, single years hold too few to judge, so both are **reported but not required**. HTC-A failed C5 in 2016–21. **Yearly consistency and the frequency goal stay unresolved ASPS objectives.** Passing this review does not settle either.

**Discontinue:** the average is **0R or below**. A strategy with a truly positive average can still land here by bad luck: about 1 time in 5 if it truly earns +0.30R (section 7). The report must show the uncertainty range and say this.

**Inconclusive:** everything else.

**Reported, but not pass or fail:**
- **Recovery:** the longest time below a previous high, whether it has recovered, and trades since the high. HTC-A was about 890 days below its high when the historical data ended.
- **Large winners:** share of profit from the best one, three and five trades. Historically 11%, 31% and 49%.
- **Losses:** worst loss, and losses beyond 1.2R (gaps).
- **Clustering:** separate entry weeks. Historically 75 setups fell in 60 separate weeks, so trades are not fully independent.
- **Dividends:** none are credited in observation, but they were for 2016–2021. The comparison with history is slightly conservative.

## 5. Market conditions
Reported by calendar year, by instrument, and by whether SPY rose or fell that year. There will be too few trades in each group to test.

**Flag:** if the total is not positive without its best calendar year, the report must say *"dependent on one period"*. The owner must then accept that explicitly before any validation proposal.

HTC-A is long only. A period without a falling market says nothing about how it handles one.

## 6. Benchmarks
| Comparison | What it answers | Status |
|---|---|---|
| Matched random entries, same management (HTC's frozen method) | Is the entry adding anything, or is it the market and the payoff shape? | The main comparison. **Method frozen; run only at the review** |
| Buy and hold SPY and QQQ over the same period | Would simply owning the market have done as well? | Context only. **Method frozen; run only at the review** |
| HTC-A's own history | Are the new trades consistent with the past? | Uses committed records |

The first two use bars already fetched, but the data permission covers recording HTC-A and the HTC-B comparison only. The control also needs to know the daily trend at each random entry, which may use the July to December 2026 warm-up bars. Those are restricted to HTC-A recognition, so the permission must cover that too. The method is fixed now in [`HTC_REVIEW_BENCHMARK_METHODS.md`](HTC_REVIEW_BENCHMARK_METHODS.md). It is run once, at the review, **after the owner grants that data permission**. Without it, criterion 7 cannot be met and the best possible outcome is *inconclusive*.

## 7. How reliable is this rule?
Tested by resampling HTC-A's past results, shifted to different true averages. It covers criteria 1, 2, 3, 5 and 6 only. It treats trades as independent and uses a simple formula for criterion 5, not the month-by-month method. Real reliability will be lower.

| If the true average is | Discontinue | Inconclusive | Consider |
|---|---|---|---|
| 0R (worthless) | 50% | 41% | 8% |
| +0.15R | 34% | 49% | 16% |
| +0.30R (the objective) | 21% | 50% | 29% |
| +0.64R (as in history) | 3% | 26% | 71% |

**In plain terms:**
- **Illustrative simulation only:** under the assumptions in section 11, a worthless strategy met five of the seven criteria about 1 time in 12. This is *not* the calibrated false-pass rate of the whole review. It leaves out the win rate, the matched control, the portfolio-book rule and changes in market behavior.
- A strategy that truly earns +0.30R would be discontinued about 1 time in 5 and often end inconclusive. At HTC-A's spread, +0.30R usually comes with a profit factor below 1.75, so the two objectives pull apart.
- A win-rate cut-off is close to a coin toss for a strategy whose true rate is about 50%. That is why criterion 4 allows the owner to accept the figure.

The average of 30 trades is uncertain by about ±0.6R (90% range).

## 8. What happens next

| Outcome | Next step |
|---|---|
| **Discontinue** | Stop recording. Log the result. HTC-A closes as an implementation; the trading idea is not declared worthless. No variant follows |
| **Inconclusive** | No change to rules or class. Observation continues only while permission lasts. At most one more review, after 30 *further* closed trades. It judges those 30 alone by the same standard, and shows all 60 beside them. This **needs a separate, longer data permission**: at past rates there is almost no chance of 60 trades by the end of 2031. The owner may also simply stop |
| **Consider** | The owner may ask for a bounded validation proposal. It must pass the governing framework and the reserved-data conditions. Paper only. **This does not validate HTC or authorize live trading** |

**Before 30 trades:** counts and closed results only. No verdict, rule change or early stop for performance, as already approved.

## 9. The 2031 deadline
Permission to fetch the data ends **2031-12-31**.

| Trade rate | Time to 30 trades | Chance of 30 by the deadline |
|---|---|---|
| 2016–2026 average, 6.8 a year | 4.4 years | about 78% |
| 2025–26 rate, 4.6 a year | 6.5 years | about 9% |

**Rules:**
1. **On 2031-06-30, look at the trade count only.** If 30 is unlikely by year-end, the owner decides whether to extend the permission at no cost. Deciding on the count, without considering the results, avoids extending only when things look good.
2. **If it ends with 12 to 29 trades,** hold a reduced review. The only outcome is *inconclusive*, with the figures shown. The owner can still choose to stop.
3. **If it ends with fewer than 12,** record *insufficient*. Twelve is the minimum HTC's contract used for its 2022–2024 check.

**This timetable governs HTC-A only.** It is not a waiting period for ASPS. Other development questions follow the governing document and the owner's decisions.

## 10. What the owner approved, 2026-12-27
1. The main criteria (1–5 and 7), and the best-three-trades check (6).
2. Discontinuing at 0R or below, as an operating decision rather than statistical proof.
3. The "dependent on one period" flag.
4. Drafting and freezing the matched-control and buy-and-hold methods. Running them is limited to the review, under a data permission approved for it.
5. At most one further 30-trade review, with separate permission for any data extension.
6. The 2031 rules.
7. Reporting both books, with material portfolio underperformance preventing an unqualified recommendation.

## 11. Working behind "about 1 time in 12"

**This is an illustrative simulation of criteria 1, 2, 3, 5 and 6 under the assumptions below. It is not a calibrated error rate for the review.**

**Question:** if HTC-A truly earned nothing after costs, how often would 30 trades still meet these five criteria by luck?

**Method**
1. Take HTC-A's 75 past setups, after stressed costs: average +0.644R, spread 1.96R.
2. Subtract 0.644R from every trade. The average is now exactly 0R, with the same spread and large winners.
3. Draw 30 of these at random, with repeats allowed. Do this 20,000 times.
4. Count how often a set of 30 meets criteria 1, 2, 3, 5 and 6 together.

| Test | Met alone | Met with all tests above it |
|---|---|---|
| Average ≥ +0.30R | 19.8% | 19.8% |
| Profit factor ≥ 1.75 | 7.9% | 7.9% |
| Drawdown ≤ 15R | 78.6% | 7.9% |
| Positive without the best three | 13.2% | 7.9% |
| 90% lower bound above 0 | 8.8% | **7.9%** |

**7.9% is 1 in 12.6.** The profit factor does almost all the work. The last three tests removed no further cases here.

**Check by hand for the first line:** the average of 30 trades has an uncertainty of 1.96 ÷ √30 = 0.36R. A result of +0.30R is 0.84 of that away from zero, which happens by luck about 20% of the time.

**Assumptions, and what they do**

| Assumption | Effect |
|---|---|
| Future trades have the same spread as the 75 past ones | Unknown. If they differ, so does the figure |
| Trades are independent | **Makes it look too low.** Keeping trades from the same week together gives 10.3%, or 1 in 10 |
| "Worthless" means every trade is 0.644R worse | Shrinking only the winners instead gives 7.2%, or 1 in 14; with weeks kept together, 9.3%, or 1 in 11 |
| Criterion 5 uses a simple formula, not the month-by-month method | Small here, because it removed no cases |
| Criterion 4 (win rate) is left out | The owner may accept the figure, so it cannot be simulated |
| Criterion 7 (matched control) is left out | It can only lower the pass rate. It needs market bars, so the size is unknown |

**What the figure does not cover.** "Worthless" here means an average of 0R. A strategy that merely rides a rising market can average above 0R with no skill, and would pass more often. At +0.15R it passes about 16% of the time. Only criterion 7 guards against that.

**A fair summary: roughly 1 in 10 to 1 in 14, most likely nearer 1 in 10 to 1 in 11 because trades cluster.** It is an estimate from 75 trades, not a guarantee.

**Files:** [`false_pass_check.py`](../governance/proposed/false_pass_check.py), [output](../governance/proposed/false_pass_check_output.txt).

---

**Source of the other figures:** [`review_odds.py`](../governance/proposed/review_odds.py), [output](../governance/proposed/review_odds_output.txt). Arithmetic on committed trade records. No market data was read and no strategy was run.
