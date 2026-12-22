# Next development direction and minimum practical capital

**Date:** 2026-12-22. Owner directive of 2026-12-22.

**Inputs:** existing records only. No backtest, no new data request.

**Unchanged:**
- HTC-A and HTC-B (frozen; HTC-A paper observation from 2027-01-04).
- P-MR3 classified CLOSED, with its +0.21 ATR matched-control advantage retained as swing evidence.
- Pine V2 deferred.

## 1. Recommendation

**Test one new opportunity pathway: session-flow continuation (intraday momentum).** Does the direction of the early-session move (prior close → 10:00 ET) predict the direction of the final half hour (15:30 → 16:00) on SPY/QQQ, long and short?

Run it as a premise-first event study; build a strategy only if the premise passes.

### Why this is the strongest next step

| Requirement | How this pathway meets it | What earlier work showed |
|---|---|---|
| Frequency | One decision per session per instrument: up to 10 a week, well above the 2–3 target, so the account cap (≤ 3 a week) can bind without starving the schedule | Every swing premise gave 0.1–0.6 a week |
| Materially different evidence | Published, replicated outside this project (market intraday momentum: first half-hour return predicts last half-hour return on SPY; reported stronger on volatile and high-volume days). It is a time-of-day order-flow effect, not a chart pattern, structure, area or EMA rule. | Never tested here (review D4). All failed intraday work was structure- or breakout-based. |
| Intraday directional advantage, not overnight | Entry and exit are inside one session, with no overnight exposure | P-MR3's gain was about 88% overnight; this pathway isolates the intraday question |
| No context requirement | The signal is the session's own early move. Context is reported, never required. | HTC structure did not improve pullbacks (Candidate B, P-MR3) |
| Simplicity and manual reproducibility | Two clock times, one comparison, one exit time | |
| Realistic costs | Stressed $0.04/share round trip is about 1 bp of SPY, against an average last-half-hour move I estimate at 15–25 bp (to be measured in step 2) | |
| Options fit | A 30-minute hold suits 0–1-day contracts, the only ATM options that fit a small account ($250–370 median). Theta over 30 minutes is small relative to a full-day hold. | 45-day contracts were unaffordable for HTC-A |
| Unified framework | Same principle as HTC's daily continuation (follow established directional control), measured at session scale by time-of-day flow instead of price structure. This is not a rescaled HTC. | |

### Evidence against, stated in advance

- **Small effect.** The literature effect is a few basis points per day, with hit rates around 52–55%. It **cannot meet the 65–75% win-rate preference**. Any value would come from expectancy and frequency.
- **Possible decay.** Published anomalies often weaken after publication, and the effect is reported to concentrate in volatile periods. 2016–2021 includes only one such regime (2020).
- **Track record.** Every intraday price-based premise in this project failed after costs. This test may fail too; the premise stage is designed to show that cheaply.
- **Options costs unmeasured.** Bid/ask spreads on 0–1-day options are not visible in our data (daily last-trade bars). Profitability through options is untested until a quote check is done.

### Why not the alternatives

| Alternative | Reason not chosen |
|---|---|
| More P-MR work | Owner decision; low frequency; overnight-dependent |
| Opening-range breakout or other intraday breakout rules | Too close to the failed B1/D5/FBR breakout families without new evidence |
| HTC on more instruments | HTC V30: sector ETFs diluted results (+0.136R, PF 1.20) |
| Options premium selling (credit spreads; high win rates) | Genuinely different, and would fit the win-rate preference. But it needs quote-level options data we do not have, margin approval and tail-risk controls. Consider it only as a separately authorized study, after an options-data decision. |
| Volatility-regime or macro data | No free volatility-index data. Only as one pre-declared condition after a premise passes (review D5). |

### Complementary pathways (each must pass on its own)

| Pathway | Scale | Status | Frequency |
|---|---|---|---|
| Session-flow continuation | Intraday | **To test** | Up to 5 a week per instrument |
| HTC-A | Swing | Frozen; paper from 2027-01-04 | About 0.13 a week |
| P-MR3 short-term reversal tilt | Swing (overnight) | Evidence on file; not developed | About 0.64 a week |

Combining only happens after each pathway passes independently. The account rule of one position at a time then decides priority, using a rule frozen in advance.

## 2. Implementation plan (one focused cycle per step; each stops on failure)

| Step | Work | Data | Decision |
|---|---|---|---|
| 0 | Owner: authorize step 1; choose account type and starting capital (§3) | — | — |
| 1 | **Premise spec, frozen before outcomes.** See the spec outline below. | SPY/QQQ 30-minute bars: dx 2016–2021; 2022–2026 built from cached 1-minute bars. Allocation amendment 6, a reclassification only with zero new requests. | — |
| 2 | **Development run 2016–2021.** Outcome-blind counts first (trivially ~250 a year), then a single run. | | SUPPORTED → step 3; otherwise close |
| 3 | **Confirmation run 2022-01-03..2026-12-18**, single, with the same frozen gates. Never used for this premise. | | CONFIRMED → step 4; otherwise close |
| 4 | **Simplest executable rule.** Decide at 10:00; enter at the 15:30 open + $0.02 in the signal direction; exit at the 15:59 close or market-on-close − $0.02. No stop in version 1 (any stop must come from step-2 MAE, frozen before step 3). **Setup level:** every session. **Account level:** separately, with the owner's rules (≤ 3 a week, one position, weekly and monthly goals, two-loss stop, equity-supported sizing). | Same data | Report both books separately |
| 5 | **Options feasibility**, only if step 4 holds on the underlying. A small zero-cost probe for 0–1-day option quotes or trades around 15:30. If quotes are unavailable, report underlying results and a clearly labelled hypothetical only. | Amendment 7 | Vehicle choice (§3) |
| 6 | **Prospective paper observation** from the first session after the freeze, alongside HTC-A. No live trading. | Sessions after 2026-12-18 | Owner |

**Step 1 spec outline**
- **Signal:** r1 = (price at 10:00 − prior close, dividend-adjusted on the ex-date)/prior close.
- **Outcome:** r_last = (16:00 close − 15:30 open)/15:30 open.
- **Directional return:** sign(r1) × r_last, net of the stressed $0.04 round trip.
- **Controls:**
  - unconditional last-half-hour drift;
  - random-sign baseline;
  - long-only last half hour.
- **Gates** (thresholds fixed at freeze):
  - mean net directional return ≥ 2× cost, and month-block q05 > 0;
  - positive in ≥ 4 of 6 years and on each instrument;
  - long and short reported separately.
- **Descriptive only:**
  - |r1| terciles;
  - daily-volatility terciles;
  - the 15:00–15:30 half hour;
  - context state;
  - MAE/MFE inside the 30-minute hold.
- **No subset may be selected after results.**

**Budget:** steps 1–4 need no paid data. Steps 2 and 3 are single runs. Total: about one session each.

## 3. Minimum practical starting capital

**Method**
- Option costs are from the amendment-5 sample: 2024–2026, 24 date × underlying cases, daily last-trade prices. Medians and 90th percentiles per contract (×100).
- Equity must satisfy both:
  - **(a) Cash reserve:** a 90th-percentile contract costs ≤ 25% of equity (≥ 75% held in reserve);
  - **(b) Risk per trade:** the realistic loss is ≤ 5% of equity (10% shown as an upper bound).
- **Realistic loss assumptions:**
  - long option with a −20% stop: −35% for 0–1-day contracts (fast decay, gaps) and −30% for 7–45 days;
  - debit spread: −60% with a −50% stop.

| Vehicle | Cost p50 / p90 | Equity for (a) | Equity for (b) at 5% risk | (b) at 10% risk | Minimum (5% risk) |
|---|---|---|---|---|---|
| **0–1-day ATM call/put** (intraday pathway) | $276 / $370 | $1,480 | $2,590 | $1,300 | **≈ $2,600** |
| 0–1-day ATM/+2% debit spread | $264 / $345 | $1,380 | $4,140 | $2,070 | ≈ $4,100 |
| 7-day ATM call | $702 / $1,038 | $4,150 | $6,230 | $3,110 | ≈ $6,200 |
| 7-day ATM/+2% debit spread | $510 / $636 | $2,540 | $7,630 | $3,820 | ≈ $7,600 |
| 45-day ATM call (HTC-A holding period) | $1,686 / $2,143 | $8,570 | $12,860 | $6,430 | ≈ $12,900 |
| 45-day ATM/+2% debit spread | $737 / $868 | $3,470 | $10,420 | $5,210 | ≈ $10,400 |
| Underlying shares (fractional) | — | — | Any size | — | No minimum |

**Practical recommendation**
- **$500:** only underlying shares. Any options trade would put 50–100% of the account in one contract.
- **About $2,500: the floor** for the intraday pathway with single 0–1-day ATM contracts, at about 5% realistic risk per trade.
- **About $5,000: practical.** Each realistic 0–1-day loss is about 2.6% of equity (p90 contract), so a week stopped by two losses costs about 5%. The account can absorb several such weeks while still affording a 90th-percentile contract.
- **About $10,000–13,000** for HTC-A through options. HTC-A on shares has no minimum.
- **Schedule:** the owner's schedule should start from the chosen equity, with designated capital per trade equal to the contract cost actually used. The weekly 60% goal stays an evaluation benchmark and is not assumed achievable.

**Account-type constraints (verify with the broker; rules change)**
- **Pattern day trader rule.** In a US margin account under $25,000, more than 3 day trades in any rolling 5 business days triggers PDT restrictions.
  - A cap of 3 trades per calendar week can still exceed 3 in a rolling 5-day window (for example Thu, Fri, Mon, Tue).
  - An intraday pathway in a sub-$25,000 margin account therefore needs a rolling-window cap.
- **Cash account.** It avoids PDT, but trades are limited to settled funds; options settle T+1, which is workable with one position at a time. Most brokers do not allow spreads in cash accounts, so cash accounts mean single long options.
- **Options approval levels** are broker-specific. Spreads usually need a higher level than long calls and puts.
