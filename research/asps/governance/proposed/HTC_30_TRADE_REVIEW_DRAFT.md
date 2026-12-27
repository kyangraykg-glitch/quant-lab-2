# HTC-A 30-trade review: proposed framework

> **Superseded draft, kept as a record.** The approved version, with the owner's clarifications, is [`htc/HTC_30_TRADE_REVIEW_FRAMEWORK.md`](../../htc/HTC_30_TRADE_REVIEW_FRAMEWORK.md).

## 1. What the review decides
The approved protocol requires an owner review at 30 closed trades but does not say what a given result means. This framework supplies that.

**Thirty trades never establish validation and never authorize live trading.** The review can end in only three ways:

| Outcome | Meaning |
|---|---|
| **Reject** | The new trades do not support HTC-A. Observation ends and the implementation closes |
| **Inconclusive** | The evidence does not settle it. The class stays REMAIN_CLOSED |
| **Consider further validation** | The new trades meet the standard. The owner *may* ask for a validation proposal |

## 2. What is counted
- **Trades:** closed HTC-A trades with a trigger on or after 2027-01-04, as the approved protocol defines and its script records: every qualifying setup. The one-position-per-instrument book is shown beside it.
- **Results:** in R, after stressed costs. Base cost is also shown.
- **New trades only.** The 2016–2026 trades are background. They are never added to reach 30.
- **HTC-B never counts,** if it is recorded at all.

## 3. Validity checks, before any result is read
1. Code checksums match the frozen version.
2. No integrity stop is unresolved, and there are no missing or partial bars around any counted trade.
3. No rule changed during observation.

If a check fails, results are not interpreted until it is resolved and logged.

## 4. The standard

**Source of each criterion:** *existing* = already in the governing objectives or HTC's frozen contract. *Proposed* = new here, needs approval. **Applying any criterion to this review is itself a proposal,** because no rule does so today.

| # | Measure | Needed for "consider further validation" | Source |
|---|---|---|---|
| 1 | Stressed expectancy | ≥ +0.30R | Existing objective |
| 2 | Stressed profit factor | ≥ 1.75 | Existing objective |
| 3 | Maximum drawdown | ≤ 15R | Existing: preferred objective; limit in HTC's contract |
| 4 | Win rate | ≥ 50%, **or** the owner explicitly accepts the actual figure | Existing minimum. The owner accepted about 50% for HTC on 2026-12-20 |
| 5 | Uncertainty | One-sided 90% lower bound of the average above 0R, by HTC's frozen method: resampling whole calendar months, 5,000 draws, seed 0 | Existing method and level (C6), but there on the account book. **Proposed** here on the counted setups |
| 6 | Concentration | Still positive without the best **three** trades | **Proposed.** HTC's contract used five of 41 trades; three of 30 is a similar share |
| 7 | Matched control | At least +0.10R better than comparable random entries | Existing in HTC's contract (C7). Needs separate approval to run: §6 |

**Two differences from HTC's frozen contract, to be accepted knowingly:**
- **Which trades.** The contract applied its main criteria to the one-position-per-instrument book. The approved observation counts every setup. This review uses the counted setups, and shows the same measures for the account book beside them.
- **What is left out.** The contract also required at least 5 of 6 years positive with none below −3R (C5), and at least 6 trades a year (C8). With about 30 trades, single years hold too few to judge, so both are **reported but not required**. HTC-A failed C5 in 2016–21.

**Reject:** the average is **0R or below**. **Proposed.**

**Inconclusive:** everything else.

**Reported, but not pass or fail:**
- **Recovery:** the longest time below a previous high, whether it has recovered, and trades since the high. HTC-A was about 890 days below its high when the historical data ended.
- **Large winners:** share of profit from the best one, three and five trades. Historically 11%, 31% and 49%.
- **Losses:** worst loss, and losses beyond 1.2R (gaps).
- **Clustering:** separate entry weeks. Historically 75 setups fell in 60 separate weeks, so trades are not fully independent.
- **Dividends:** none are credited in observation, but they were for 2016–2021. The comparison with history is slightly conservative.

## 5. Market conditions
Reported by calendar year, by instrument, and by whether SPY rose or fell that year. There will be too few trades in each group to test.

**Proposed flag:** if the total is not positive without its best calendar year, the report must say *"dependent on one period"*. The owner must then accept that explicitly before any validation proposal.

HTC-A is long only. A period without a falling market says nothing about how it handles one.

## 6. Benchmarks
| Comparison | What it answers | Status |
|---|---|---|
| Matched random entries, same management (HTC's frozen method) | Is the entry adding anything, or is it the market and the payoff shape? | The main comparison. **Needs approval** |
| Buy and hold SPY and QQQ over the same period | Would simply owning the market have done as well? | Context only. **Needs approval** |
| HTC-A's own history | Are the new trades consistent with the past? | Uses committed records |

The first two use bars already fetched, but the data permission covers HTC-A recording only. The control also needs to know the daily trend at each random entry, which may use the July to December 2026 warm-up bars. Those are restricted to HTC-A recognition, so approval must cover that too. **Proposed:** write and freeze the control method before the first observed trade closes. Run it once, at the review. If it is not approved, criterion 7 cannot be met and the best possible outcome is *inconclusive*.

## 7. How reliable is this rule?
Tested by resampling HTC-A's past results, shifted to different true averages. It covers criteria 1, 2, 3, 5 and 6 only. It treats trades as independent and uses a simple formula for criterion 5, not the month-by-month method. Real reliability will be lower.

| If the true average is | Reject | Inconclusive | Consider |
|---|---|---|---|
| 0R (worthless) | 50% | 41% | 8% |
| +0.15R | 34% | 49% | 16% |
| +0.30R (the objective) | 21% | 50% | 29% |
| +0.64R (as in history) | 3% | 26% | 71% |

**In plain terms:**
- A worthless strategy would pass about 1 time in 12 (working in section 11). That is why passing is not validation.
- A strategy that truly earns +0.30R would be rejected about 1 time in 5 and often end inconclusive. At HTC-A's spread, +0.30R usually comes with a profit factor below 1.75, so the two objectives pull apart.
- A win-rate cut-off is close to a coin toss for a strategy whose true rate is about 50%. That is why criterion 4 allows the owner to accept the figure.

The average of 30 trades is uncertain by about ±0.6R (90% range).

## 8. What happens next

| Outcome | Next step |
|---|---|
| **Reject** | Stop recording. Log the result. HTC-A closes as an implementation; the trading idea is not declared worthless. No variant follows |
| **Inconclusive** | No change to rules or class. Observation continues only while permission lasts. **Proposed:** at most one more review, after 30 *further* closed trades. It judges those 30 alone by the same standard, and shows all 60 beside them. This **needs a longer data permission**: at past rates there is almost no chance of 60 trades by the end of 2031. The owner may also simply stop |
| **Consider** | The owner may ask for a bounded validation proposal. It must pass the governing framework and the reserved-data conditions. Paper only |

**Before 30 trades:** counts and closed results only. No verdict, rule change or early stop for performance, as already approved.

## 9. The 2031 deadline
Permission to fetch the data ends **2031-12-31**.

| Trade rate | Time to 30 trades | Chance of 30 by the deadline |
|---|---|---|
| 2016–2026 average, 6.8 a year | 4.4 years | about 78% |
| 2025–26 rate, 4.6 a year | 6.5 years | about 9% |

**Proposed:**
1. **On 2031-06-30, look at the trade count only.** If 30 is unlikely by year-end, the owner decides whether to extend the permission at no cost. Deciding on the count, without considering the results, avoids extending only when things look good.
2. **If it ends with 12 to 29 trades,** hold a reduced review. The only outcome is *inconclusive*, with the figures shown. The owner can still choose to stop.
3. **If it ends with fewer than 12,** record *insufficient*. Twelve is the minimum HTC's contract used for its 2022–2024 check. Applying it here is proposed.

**This timetable governs HTC-A only.** It is not a waiting period for ASPS. Other development questions follow the governing document and the owner's decisions.

## 10. New items needing approval
1. Using criteria 1–5 and 7 for this review.
2. Criterion 6 (best three trades).
3. Rejecting at 0R or below.
4. The "dependent on one period" flag.
5. Freezing and running the matched control and buy-and-hold comparison, using bars already fetched.
6. At most one further review, on 30 new trades, needing a longer permission.
7. The 2031 rules: count-only check, reduced review, 12-trade minimum.
8. Judging the counted setups instead of the account book, and leaving out C5 and C8 as requirements.

## 11. Working behind "about 1 time in 12"

**Question:** if HTC-A truly earned nothing after costs, how often would 30 trades still meet the standard by luck?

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

**Files:** [`false_pass_check.py`](false_pass_check.py), [output](false_pass_check_output.txt).

---

**Source of the other figures:** [`review_odds.py`](review_odds.py), [output](review_odds_output.txt). Arithmetic on committed trade records. No market data was read and no strategy was run.
