# Options contract-selection review for a $500 account

**Date:** 2026-12-20.

**Data:** allocation amendment 5, using `data_expansion/options_review.py`.
- 120 requests on the existing Alpaca Basic plan; zero cost; no permission errors.
- Aggregates are in `data_expansion/evidence/options_review.json`.

**Scope:** availability, cost, liquidity and structural risk of call contracts. It is **not** a strategy result: no edge is assumed.

## Sample (fixed by rule before any request)

- **Dates:** the first session of Feb, May, Aug and Nov in 2024–2026 (12 dates).
- **Underlyings:** SPY and QQQ, so 24 date–underlying cases.
- **Strikes per case:** ATM, about 2% OTM and about 2% ITM.
- **Expirations:**
  - E1: next listed, about 1 day;
  - F7: first Friday ≥ 7 days;
  - F14: first Friday ≥ 14 days;
  - F45: first Friday ≥ 45 days.
- **Prices:** the daily bar close on the sample date, i.e. the last trade, not a quote. Bid/ask spreads are not observable with this data.

## Results (median across 24 cases)

| Contract | Bar coverage | Cost per contract | Affordable at $500 | Premium as % of underlying | Daily volume |
|---|---|---|---|---|---|
| 1-day ATM | 100% | $276 | 96% | 0.49% | 26,750 |
| 1-day +2% OTM | 100% | $6 | 100% | 0.01% | 8,799 |
| 7-day ATM | 100% | $702 | 8% | 1.32% | 2,122 |
| 7-day +2% OTM | 100% | $217 | 96% | 0.39% | 1,328 |
| 14-day ATM | 96% | $907 | 0% | 1.68% | 1,143 |
| 14-day +2% OTM | 96% | $397 | 78% | 0.62% | 1,230 |
| 45-day ATM (the HTC-A rule) | 83% | $1,686 | 0% | 2.75% | 257 |
| 45-day +2% OTM | 83% | $975 | 5% | 1.74% | 311 |
| Any ITM 2% | 75–96% | $1,295–2,582 | 0% | | 26–194 |

**ATM / +2% call debit spreads** (long ATM, short about 2% OTM):

| Expiry | Median debit | Affordable at $500 |
|---|---|---|
| 1-day | $264 | 96% |
| 7-day | $510 | 42% |
| 14-day | $572 | 30% |
| 45-day | $737 | 11% |

Narrower spreads (for example $3–5 wide) would cost less, but were not sampled.

**Provider coverage:**
- Near-dated SPY/QQQ calls are fully covered.
- Coverage thins with expiry: 75–83% at 45 days.
- Far-dated non-Friday expirations may have no bars at all, as found for HTC-A (amendment 4a).

## Assessment: cheaper is not better

| Choice | Fits $500 | Risks |
|---|---|---|
| 45-day ATM call (the tested HTC-A rule) | No | Matches HTC-A's 1–30 day holds, but a single contract costs 2–6× the account |
| **1-day ATM call** | Yes, liquid | Expires before a 3-session hold, so it only suits a next-session idea. Theta consumes most of the premium within a day. A −20% stop is touched by noise. P-MR3 found no next-session edge to use it on. |
| 1–7 day +2% OTM calls | Yes | Cheap because they usually expire worthless. They need a > 2% move within days. Lottery-like payoff, high variance, low win rate. **Not suitable** for "controlled losses". |
| 14-day +2% OTM call | Mostly | Same probability problem, less extreme. It still needs the underlying to move about 2% plus the premium before expiry. |
| **7–14 day ATM call debit spread (narrow width)** | Partly at a 2% width; likely at $3–5 widths | **The most balanced structure.** Defined maximum loss equals the debit, and part of the theta and volatility exposure is offset. It caps the upside. Costs: two legs (double spread cost); possibly a higher brokerage options level; whole-contract sizing still makes one trade a large share of $500. |
| Underlying shares (fractional) | Yes | No leverage, so dollar results are small (see ACCOUNT_RESULTS) |

## Constraints that remain whatever the contract

1. **Position size.**
   - With $500 and one contract, a single trade puts 50–100% of the account at risk (premium or debit).
   - Even a −20% stop on a $276 contract risks $55, which is 11% of the account. The usual 1–2% per-trade risk is impossible with options at this account size.
   - Gaps through the stop on 1-day contracts make the realized loss larger than −20%.
2. **No edge to lever.**
   - Options change payoff shape, not expectancy, before costs.
   - None of the strategy families tested so far shows an edge that options would amplify, with one exception: HTC-A, whose holding period needs 14–45 day contracts that $500 cannot buy outright.
3. **Data limits.** Daily last-trade prices only. True spreads and fills need quote data, which this review did not use.

## Recommendation

- **If an options vehicle is wanted for a $500 account:** pre-specify a narrow-width 7–14 day call debit spread, sized at one spread, with total debit at most 20–25% of equity.
- **Test it only after a strategy shows an edge on the underlying.** Do not choose the contract by cheapness.
- **HTC-A through options:** keep it on the underlying. Its multi-week holds conflict with affordable expirations.
