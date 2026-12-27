# Benchmark methods for the HTC-A 30-trade review

> **Drafted and fixed on 2026-12-27 under decision A-12, before any observation. Not run.** Running needs a data permission approved for the review: the current one covers only recording HTC-A and HTC-B. It must also cover reading the July to December 2026 warm-up bars to work out the daily trend.

Both methods run **once**, at the review, on bars already saved. No new request.

## 1. Matched random entries (criterion 7)

**Question:** does HTC-A's entry add anything beyond being long in an uptrend with the same payoff shape?

**Function:** `htc2_eval.control(insts, trades, "A", reps=20, seed=0)`, frozen in `htc2_freeze.sha256` and used unchanged.

| Item | Rule |
|---|---|
| Trades matched | Every counted closed HTC-A trade (setup book) |
| Random entries | 20 for each trade, drawn with replacement: same instrument, same calendar year, at the end of a complete 30-minute bar, on a day whose previous day was in a daily uptrend by the frozen definition |
| Entry | The next 30-minute open plus $0.02, as HTC-A |
| Stop, first target, final target | The same distances as the matched trade: risk in daily ATR, and both targets in R |
| Management and costs | HTC-A's (`htc.simulate`), stressed |
| Excluded sessions | Those before 2027-01-04, and the last 31 sessions before the review date, passed as reserved dates. This keeps out the warm-up period and random trades that could not finish. HTC-A trades last 30 sessions at most |
| Trades with no eligible session that year | Left out of the control. Their number is reported. If they exceed 10% of trades, criterion 7 is *inconclusive* |

**Result:** average R of the counted trades minus average R of the random entries. **Criterion 7 needs at least +0.10R.** Also shown: the 90% range of the difference, resampling entry months (5,000 draws, seed 0). The range is reported, not required.

**Limits:** years are partial, both instruments move together, and 30 trades cannot measure a +0.10R difference reliably. At HTC-A's past spread the difference is uncertain by at least ±0.6R.

## 2. Buy and hold (context only, no pass or fail)

**Question:** would simply owning the market have done as well?

| Item | Rule |
|---|---|
| Position | Half in SPY and half in QQQ, bought at the 09:30 open on 2027-01-04, never rebalanced, valued at the close of the review date |
| Prices and costs | The saved raw bars, less $0.04 a share for the round trip. No dividends, as for HTC-A. Buy and hold loses more from this, so its true return would be higher; the report must say so |
| HTC-A beside it | The portfolio book with 1% of current equity at risk on each trade, updated at each exit. *An illustration for comparison, not a sizing rule* |
| Shown | Total return, yearly return, largest fall on daily closes for buy and hold and on closed trades for HTC-A, and share of sessions HTC-A held a position |

The two take very different risk, so a higher return on one side does not settle which is better.

## 3. Changes
None after the first observed trade closes. An error found later is reported beside the original method, not silently fixed.
